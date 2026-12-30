#!/usr/bin/env python3
"""Project C step 1 — time the host features (console/readFile/timers/modules) + confirm kernels."""
import json
import statistics
import subprocess
import time
from pathlib import Path

BIN = Path("scratch/pure-rust-host/target/release/pure-rust-host").resolve()
ROOT = Path("scratch/pure-rust-host").resolve()


def run(args, runs, warmup):
    for _ in range(warmup):
        subprocess.run([str(BIN), *args], check=True, capture_output=True, cwd=ROOT)
    ts, out, err = [], "", ""
    for _ in range(runs):
        t0 = time.perf_counter()
        p = subprocess.run([str(BIN), *args], check=True, capture_output=True, text=True, cwd=ROOT)
        ts.append(time.perf_counter() - t0)
        out, err = p.stdout.strip(), p.stderr.strip()
    return {
        "cmd": " ".join(args),
        "median_s": round(statistics.median(ts), 4),
        "min_s": round(min(ts), 4),
        "max_s": round(max(ts), 4),
        "output": out,
        "stats": err,
    }


res = {
    "engine": "cit-js 0.1.0 + host features (console, readFile, setTimeout loop, modules)",
    "hello": run(["hello"], 10, 2),
    "readFile": run(["eval", 'readFile("Cargo.toml").length'], 5, 1),
    "timer50": run(["eval", 'setTimeout(() => console.log("tick"), 50)'], 5, 1),
    "fib35": run(["fib", "35"], 3, 1),
    "sieve5M": run(["sieve", "5000000"], 3, 1),
    "sieve5M_warm6": run(["sieve-warm", "5000000"], 3, 1),
    "module": run(["module", "modules-example/main.mjs"], 5, 1),
}

for k, v in res.items():
    if isinstance(v, dict):
        print(f"{k:14} {v['median_s']:.4f} s  out={v['output'][:40]!r}  {v['stats'][:70]}")

Path("scratch/bench/results-project-c-step1.json").write_text(json.dumps(res, indent=2) + "\n")
