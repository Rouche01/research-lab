# Step 3 — JIT path decision (2026-12-28)

Candidates evaluated against the Project C baseline (plain Boa in `scratch/pure-rust-host/`):
- **cit-js 0.1.0** — Boa 0.22 + multi-tier JIT (copy-and-patch + Cranelift); trial crate in `scratch/step3-jit/cit-trial/`
- **rubys/boa @ cranelift-jit** — Boa ~1.0.0-dev fork with Cranelift JIT behind `boa_engine/jit`; clone in `scratch/step3-jit/rubys-boa/`

## Measured (median, same machine, whole-process wall time)

| Mode | Plain Boa | cit-js | cit-js speedup | rubys-jit | rubys speedup | cit-js stats (tail) |
|---|---:|---:|---:|---:|---:|---|
| hello (startup) | 0.0049 s | 0.0048 s | 1.02× | 0.0078 s | 0.63× | stats: compiled_functions=1 native_calls=0 tier1=0 tier2=0 fallbacks=0 |
| fib(35) | 3.8031 s | 0.1475 s | 25.78× | 5.5694 s | 0.68× | stats: compiled_functions=1 native_calls=1 tier1=1 tier2=0 fallbacks=0 |
| sieve 5M | 1.6372 s | 1.6949 s | 0.97× | 1.6817 s | 0.97× | stats: compiled_functions=0 native_calls=0 tier1=0 tier2=0 fallbacks=1 |

Speedup = plain Boa ÷ candidate (> 1 means candidate faster). Outputs checked correct (`9227465`, `348513`).
Raw JSON: `scratch/bench/results-boa-spike.json`, `results-step3-cit-js.json`, `results-step3-rubys.json`.

Extra probe: cit-js sieve with loop-initialised `Uint8Array` (no `.fill`) — `sieve2 1000` prints `168`,
stats `compiled_functions=1 native_calls=1 tier1=1` (JIT engaged); `sieve2 5000000` prints `348513`,
median **1.8951 s**, stats `fallbacks=1` (JIT declined at large n).
See `scratch/bench/results-step3-cit-js-sieve2-probe.json`.

## Decision rule (pre-registered)

- Any candidate ≥ 2× faster than plain Boa on either compute kernel → take that path for step 4.
- Otherwise → build our own restricted numeric tier, using `rubys`' fork as a map for hook points.

## Suggested verdict

**Take `cit-js` as the JIT path for step 4.** It gives a 25.8× win on fib(35) (`tier1` native call, no fallback) and integrates cleanly with Boa 0.22. Its sieve 5M run falls back to the interpreter (`fallbacks=1`; also fails with a loop-initialised Uint8Array — the small-n variant JITs, so a size/runtime guard is likely), so step 4's first job is to see whether that fallback can be lifted. `rubys`' fork is a useful code reference but does not speed up our kernels (fib slower than plain Boa, sieve ≈ Boa).

## Notes / caveats

- `cit-js` pins Boa 0.22 (same as our spike); `rubys`' fork is Boa ~1.0.0-dev — version/API gap, branch-only.
- `hello` times include each wrapper's startup (our bare Boa spike was 4.9 ms; Boa CLI 7.8 ms; cit-trial 4.8 ms).
- cit-js compiled `fib` at Tier-1 (threshold 1) and ran it natively; only 1 wrapper call needed — recursion inside the native code is not re-counted.
- cit-js sieve 5M fallback means its timing is plain-Boa-like by definition (1.69 s vs 1.64 s).
- A build that fails / a fork that drifts is a finding in itself; keep the raw JSON.

## Step 4 target

Implement the chosen path in (or beside) `scratch/pure-rust-host/` and beat **3.803 s** fib(35) /
**1.637 s** sieve(5M). With cit-js the fib bar is already **0.1475 s**; the open question is sieve.
