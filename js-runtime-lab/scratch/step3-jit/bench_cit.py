#!/usr/bin/env python3
"""Time the cit-js trial on hello / fib(35) / sieve(5M) and compare with Boa."""
import json
import statistics
import subprocess
import time
from pathlib import Path

BIN = Path("scratch/step3-jit/cit-trial/target/release/cit-trial")
BOA = json.loads(Path("scratch/bench/results-boa-spike.json").read_text())


def run(args, runs, warmup):
    for _ in range(warmup):
        subprocess.run([str(BIN), *args], check=True, capture_output=True)
    ts, out, err = [], "", ""
    for _ in range(runs):
        t0 = time.perf_counter()
        p = subprocess.run([str(BIN), *args], check=True, capture_output=True, text=True)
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
    "engine": "cit-js 0.1.0 (Boa 0.22 + JIT, thresholds 1/2)",
    "hello": run(["hello"], 10, 2),
    "fib35": run(["fib", "35"], 3, 1),
    "sieve5M": run(["sieve", "5000000"], 3, 1),
}

print(f"{'mode':10} {'cit-js':>10} {'plain Boa':>10} {'speedup':>8}")
for key, label in (("hello", "hello"), ("fib35", "fib(35)"), ("sieve5M", "sieve5M")):
    c = res[key]["median_s"]
    b = BOA[key]["median_s"]
    print(f"{label:10} {c:10.4f} {b:10.4f} {b / c:7.2f}x")
    print("   stats:", res[key]["stats"])

Path("scratch/bench/results-step3-cit-js.json").write_text(json.dumps(res, indent=2) + "\n")
