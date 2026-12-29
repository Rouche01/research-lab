#!/usr/bin/env python3
"""Project C step 4 — time pure-rust-host (Boa 0.22 + cit-js JIT) on our kernels."""
import json
import statistics
import subprocess
import time
from pathlib import Path

BIN = Path("scratch/pure-rust-host/target/release/pure-rust-host")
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
    "engine": "cit-js 0.1.0 (Boa 0.22 + JIT tiers 1/2) in scratch/pure-rust-host",
    "hello": run(["hello"], 10, 2),
    "fib35": run(["fib", "35"], 3, 1),
    "sieve5M": run(["sieve", "5000000"], 3, 1),
    "sieve5M_warm6": run(["sieve-warm", "5000000"], 3, 1),
}

plain_hello = BOA["hello"]["median_s"]
plain_fib = BOA["fib35"]["median_s"]
plain_sieve = BOA["sieve5M"]["median_s"]

print(f"hello        {res['hello']['median_s']:.4f} s  (plain Boa {plain_hello:.4f} s)  {res['hello']['stats']}")
print(f"fib(35)      {res['fib35']['median_s']:.4f} s  (plain Boa {plain_fib:.4f} s)  {plain_fib / res['fib35']['median_s']:.1f}x  {res['fib35']['stats']}")
print(f"sieve 5M     {res['sieve5M']['median_s']:.4f} s  (plain Boa {plain_sieve:.4f} s)  {plain_sieve / res['sieve5M']['median_s']:.2f}x  {res['sieve5M']['stats']}")
warm = res["sieve5M_warm6"]["median_s"]
first = res["sieve5M"]["median_s"]
print(f"sieve 5M x6  {warm:.4f} s total  {res['sieve5M_warm6']['stats']}")
print(f"  steady ≈ {(warm - first) / 5 * 1000:.1f} ms/call  ({plain_sieve / ((warm - first) / 5):.0f}x Boa)")

Path("scratch/bench/results-project-c-step4.json").write_text(json.dumps(res, indent=2) + "\n")
