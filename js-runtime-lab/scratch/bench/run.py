#!/usr/bin/env python3
"""Step 1/3 benchmark harness: naive fib(n) across targets, no external deps.

Usage:
  python3 scratch/bench/run.py --n 35 --runs 5 --warmup 1 --json scratch/bench/results-step1-3.json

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


def sh(cmd: list[str], cwd: Path | None = None) -> None:
    subprocess.run(cmd, cwd=cwd, check=True, capture_output=True)


def build() -> dict[str, Path]:
    bins: dict[str, Path] = {}

    rust_dir = HERE / "rust"
    if not (rust_dir / "target" / "release" / "fib").exists():
        print("[build] cargo build --release ...", file=sys.stderr)
        sh(["cargo", "build", "--release"], cwd=rust_dir)
    bins["rust"] = rust_dir / "target" / "release" / "fib"

    go_dir = HERE / "go"
    go_bin = go_dir / "fib"
    if not go_bin.exists():
        print("[build] go build ...", file=sys.stderr)
        sh(["go", "build", "-o", str(go_bin), "main.go"], cwd=go_dir)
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
    ap.add_argument("--n", type=int, default=35)
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--warmup", type=int, default=1)
    ap.add_argument("--json", type=Path, default=None)
    args = ap.parse_args()

    bins = build()
    node = shutil.which("node") or "node"
    targets = {
        "rust": [str(bins["rust"])],
        "go": [str(bins["go"])],
        "node": [node, str(HERE / "js" / "fib.js")],
        "node --jitless": [node, "--jitless", str(HERE / "js" / "fib.js")],
        "cpython": [sys.executable, str(HERE / "py" / "fib.py")],
    }
    for optional, cmd in (
        ("bun", lambda p: [p, str(HERE / "js" / "fib.js")]),
        ("deno", lambda p: [p, "run", str(HERE / "js" / "fib.js")]),
        ("pypy3", lambda p: [p, str(HERE / "py" / "fib.py")]),
    ):
        path = shutil.which(optional)
        if path:
            targets[optional] = cmd(path)

    results = {
        "machine": f"{platform.machine()} / {platform.system()} {platform.release()}",
        "python": platform.python_version(),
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
