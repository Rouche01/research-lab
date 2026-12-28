#!/usr/bin/env python3
"""Benchmark harness: CPU-bound kernels (fib / sieve) across targets, no external deps.

Usage:
  python3 scratch/bench/run.py --kernel fib --n 35 --runs 5 --warmup 1 --json scratch/bench/results-step1-3.json
  python3 scratch/bench/run.py --kernel sieve --n 5000000 --runs 3 --warmup 1 --json scratch/bench/results-sieve.json

Builds Rust (cargo --release) and Go once, then times each command with
time.perf_counter via subprocess. Reports median per target.
"""

from __future__ import annotations

import argparse
import json
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent

KERNELS = {
    "fib": {
        "default_n": 35,
        "rust_bin": "fib",
        "go_src": "main.go",
        "js": "fib.js",
        "py": "fib.py",
    },
    "sieve": {
        "default_n": 5_000_000,
        "rust_bin": "sieve",
        "go_src": "sieve.go",
        "js": "sieve.js",
        "py": "sieve.py",
    },
}


def sh(cmd: list[str], cwd: Path | None = None) -> None:
    subprocess.run(cmd, cwd=cwd, check=True, capture_output=True)


def build(kernel: str) -> dict[str, Path]:
    spec = KERNELS[kernel]
    bins: dict[str, Path] = {}

    rust_dir = HERE / "rust"
    rust_bin = rust_dir / "target" / "release" / spec["rust_bin"]
    if not rust_bin.exists():
        print(f"[build] cargo build --release --bin {spec['rust_bin']} ...", file=sys.stderr)
        sh(["cargo", "build", "--release", "--bin", spec["rust_bin"]], cwd=rust_dir)
    bins["rust"] = rust_bin

    go_dir = HERE / "go"
    go_bin = go_dir / kernel
    if not go_bin.exists():
        print(f"[build] go build {spec['go_src']} ...", file=sys.stderr)
        sh(["go", "build", "-o", str(go_bin), spec["go_src"]], cwd=go_dir)
    bins["go"] = go_bin
    return bins


def time_cmd(cmd: list[str], n: int, runs: int, warmup: int) -> dict:
    for _ in range(warmup):
        subprocess.run(cmd + [str(n)], check=True, capture_output=True)
    times = []
    out = ""
    for _ in range(runs):
        t0 = time.perf_counter()
        p = subprocess.run(cmd + [str(n)], check=True, capture_output=True, text=True)
        dt = time.perf_counter() - t0
        times.append(dt)
        out = p.stdout.strip()
    times_sorted = sorted(times)
    median = times_sorted[len(times_sorted) // 2]
    return {
        "cmd": " ".join(cmd + [str(n)]),
        "median_s": round(median, 4),
        "min_s": round(min(times), 4),
        "max_s": round(max(times), 4),
        "times_s": [round(t, 4) for t in times],
        "output": out,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kernel", choices=sorted(KERNELS), default="fib")
    ap.add_argument("--n", type=int, default=None)
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--warmup", type=int, default=1)
    ap.add_argument("--json", type=Path, default=None)
    args = ap.parse_args()
    spec = KERNELS[args.kernel]
    if args.n is None:
        args.n = spec["default_n"]

    bins = build(args.kernel)
    node = shutil.which("node") or "node"
    js_file = str(HERE / "js" / spec["js"])
    py_file = str(HERE / "py" / spec["py"])
    targets = {
        "rust": [str(bins["rust"])],
        "go": [str(bins["go"])],
        "node": [node, js_file],
        "node --jitless": [node, "--jitless", js_file],
        "cpython": [sys.executable, py_file],
    }
    for optional, cmd in (
        ("bun", lambda p: [p, js_file]),
        ("deno", lambda p: [p, "run", js_file]),
        ("pypy3", lambda p: [p, py_file]),
    ):
        path = shutil.which(optional)
        if path:
            targets[optional] = cmd(path)

    results = {
        "machine": f"{platform.machine()} / {platform.system()} {platform.release()}",
        "python": platform.python_version(),
        "kernel": args.kernel,
        "n": args.n,
        "runs": args.runs,
        "warmup": args.warmup,
        "targets": {},
    }
    for name, cmd in targets.items():
        print(f"[run] {name} ...", file=sys.stderr)
        results["targets"][name] = time_cmd(cmd, args.n, args.runs, args.warmup)

    rows = []
    for name, r in results["targets"].items():
        rows.append(f"{name:16s} median={r['median_s']:.3f}s  min={r['min_s']:.3f}s  max={r['max_s']:.3f}s  out={r['output']}")
    print("\n".join(rows))

    if args.json:
        args.json.write_text(json.dumps(results, indent=2) + "\n")
        print(f"[saved] {args.json}", file=sys.stderr)


if __name__ == "__main__":
    main()
