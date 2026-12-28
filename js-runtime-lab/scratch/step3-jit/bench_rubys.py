#!/usr/bin/env python3
"""Time rubys' Boa fork (Cranelift JIT) on our kernels; compare with cit-js and plain Boa."""
import json
import statistics
import subprocess
import time
from pathlib import Path

HERE = Path("scratch/step3-jit")
BOA = HERE / "rubys-boa/target/release/boa"
CIT = json.loads(Path("scratch/bench/results-step3-cit-js.json").read_text())
PLAIN = json.loads(Path("scratch/bench/results-boa-spike.json").read_text())

SCRIPTS = {
    "hello": 'console.log("hello");',
    "fib35": (
        "function fib(n) { return n < 2 ? n : fib(n - 1) + fib(n - 2); }\n"
        "console.log(fib(35));"
    ),
    "sieve5M": (
        "function sieveCount(n) {\n"
        "  const s = new Uint8Array(n + 1);\n"
        "  s.fill(1); s[0] = 0; s[1] = 0;\n"
        "  for (let i = 2; i * i <= n; i++) {\n"
        "    if (s[i]) for (let j = i * i; j <= n; j += i) s[j] = 0;\n"
        "  }\n"
        "  let c = 0;\n"
        "  for (let i = 2; i <= n; i++) c += s[i];\n"
        "  return c;\n"
        "}\n"
        "console.log(sieveCount(5000000));"
    ),
}
(HERE / "scripts").mkdir(exist_ok=True)
for name, src in SCRIPTS.items():
    (HERE / "scripts" / f"{name}.js").write_text(src)


def time_boa(name, runs, warmup):
    script = str(HERE / "scripts" / f"{name}.js")
    for _ in range(warmup):
        subprocess.run([str(BOA), script], check=True, capture_output=True)
    ts, out, err = [], "", ""
    for _ in range(runs):
        t0 = time.perf_counter()
        p = subprocess.run([str(BOA), script], check=True, capture_output=True, text=True)
        ts.append(time.perf_counter() - t0)
        out, err = p.stdout.strip(), p.stderr.strip()
    return {"median_s": round(statistics.median(ts), 4), "output": out, "stderr": err[-300:]}


res = {"engine": "rubys/boa cranelift-jit (Boa ~1.0.0-dev, CLI + jit feature)"}
res["hello"] = time_boa("hello", 10, 2)
res["fib35"] = time_boa("fib35", 3, 1)
res["sieve5M"] = time_boa("sieve5M", 3, 1)

print(f"{'mode':10} {'rubys-jit':>10} {'cit-js':>10} {'plain Boa':>10} {'vs Boa':>8}")
for key, label in (("hello", "hello"), ("fib35", "fib(35)"), ("sieve5M", "sieve5M")):
    r = res[key]["median_s"]
    c = CIT[key]["median_s"]
    b = PLAIN[key]["median_s"]
    print(f"{label:10} {r:10.4f} {c:10.4f} {b:10.4f} {b / r:7.2f}x")
    print("   output:", res[key]["output"], "| stderr:", res[key]["stderr"][-120:] or "(empty)")

Path("scratch/bench/results-step3-rubys.json").write_text(json.dumps(res, indent=2) + "\n")
