#!/usr/bin/env python3
"""Step 2 — hello-world startup timing across targets.

Usage:
  python3 scratch/bench/startup.py --runs 10 --warmup 2 --json scratch/bench/results-step2.json

Measures process wall time for the smallest possible program (print "hello"),
so compute is negligible and the number is engine/runtime startup.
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
    rust_hello = rust_dir / "target" / "release" / "hello"
    if not rust_hello.exists():
        print("[build] cargo build --release --bin hello ...", file=sys.stderr)
        sh(["cargo", "build", "--release", "--bin", "hello"], cwd=rust_dir)
    bins["rust"] = rust_hello

    go_dir = HERE / "go"
    go_hello = go_dir / "hello"
    if not go_hello.exists():
        print("[build] go build hello.go ...", file=sys.stderr)
        sh(["go", "build", "-o", str(go_hello), "hello.go"], cwd=go_dir)
    bins["go"] = go_hello
    return bins


def time_cmd(cmd: list[str], runs: int, warmup: int) -> dict:
    for _ in range(warmup):
        subprocess.run(cmd, check=True, capture_output=True)
    times = []
    out = ""
    for _ in range(runs):
        t0 = time.perf_counter()
        p = subprocess.run(cmd, check=True, capture_output=True, text=True)
        dt = time.perf_counter() - t0
        times.append(dt)
        out = p.stdout.strip()
    times_sorted = sorted(times)
    median = times_sorted[len(times_sorted) // 2]
    return {
        "cmd": " ".join(cmd),
        "median_ms": round(median * 1000, 2),
        "min_ms": round(min(times) * 1000, 2),
        "max_ms": round(max(times) * 1000, 2),
        "output": out,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=10)
    ap.add_argument("--warmup", type=int, default=2)
    ap.add_argument("--json", type=Path, default=None)
    args = ap.parse_args()

    bins = build()
    node = shutil.which("node") or "node"
    targets = {
        "rust": [str(bins["rust"])],
        "go": [str(bins["go"])],
        "node": [node, str(HERE / "js" / "hello.js")],
        "node --jitless": [node, "--jitless", str(HERE / "js" / "hello.js")],
        "cpython": [sys.executable, str(HERE / "py" / "hello.py")],
    }
    for optional, cmd in (
        ("bun", lambda p: [p, str(HERE / "js" / "hello.js")]),
        ("deno", lambda p: [p, "run", str(HERE / "js" / "hello.js")]),
        ("pypy3", lambda p: [p, str(HERE / "py" / "hello.py")]),
    ):
        path = shutil.which(optional)
        if path:
            targets[optional] = cmd(path)

    results = {
        "machine": f"{platform.machine()} / {platform.system()} {platform.release()}",
        "python": platform.python_version(),
        "runs": args.runs,
        "warmup": args.warmup,
        "targets": {},
    }
    for name, cmd in targets.items():
        print(f"[run] {name} ...", file=sys.stderr)
        results["targets"][name] = time_cmd(cmd, args.runs, args.warmup)

    rows = [
        f"{name:16s} median={r['median_ms']:.2f} ms  min={r['min_ms']:.2f}  max={r['max_ms']:.2f}  out={r['output']}"
        for name, r in results["targets"].items()
    ]
    print("\n".join(rows))

    if args.json:
        args.json.write_text(json.dumps(results, indent=2) + "\n")
        print(f"[saved] {args.json}", file=sys.stderr)


if __name__ == "__main__":
    main()
