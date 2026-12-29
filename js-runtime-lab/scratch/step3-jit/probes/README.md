# Probes — bisecting the cit-js sieve fallback

Run any probe with: `scratch/step3-jit/cit-trial/target/release/cit-trial runfile <path>`
(stats print on stderr: `compiled_functions`, `native_calls`, `tier1`, `tier2`, `fallbacks`).
Result write-up: [../../../../notes/cit-js-jit-limits.md](../../../../notes/cit-js-jit-limits.md).

## Isolated constructs (all JIT — `tier1=1, fallbacks=0`)

| File | Construct tested |
|---|---|
| `p1_dyn_typed.js` | `new Uint8Array(n)` with parameter length |
| `p2_alloc_in_loop.js` | typed-array allocation inside a loop |
| `p3_math.js` | `Math.floor` / `Math.sqrt` / `Math.min` in a loop |
| `p4_sieve_small.js` | small sieve (control — known to JIT) |
| `p5_floor_div.js` | `Math.floor((lo + p - 1) / p) * p` |
| `p6_dyn_alloc_loop.js` | dynamic typed-array allocation inside a loop |

## Bisect of the segmented sieve

| File | What | Outcome |
|---|---|---|
| `b1_base.js` | base prime sieve only (no segment loop) | **fallback** — found the area |
| `b2_segloop.js` | segment loop only (constant limit) | JIT |
| `b3_segloop_varstep.js` | same, n=100000 | JIT |
| `m1_sqrt_typed.js` | `Math.floor(Math.sqrt(n)) + 1` used as typed-array length | **fallback** — culprit |
| `m1b_sqrt_typed_i32.js` | same with `(Math.sqrt(n) | 0) + 1` | JIT — fix |
| `m1c_sqrt_typed_bitand.js` | same with `(Math.sqrt(n) | 0) + 1` | JIT |
| `m2_sqrt_loop.js` | `Math.floor(Math.sqrt(n))` in a loop (not as length) | JIT |
| `m3_const_limit_sieve.js` | sieve with constant limit | JIT |
| `v1_seg_nomark.js` | segmented, no marking loop, float limit | fallback |
| `v2_seg_mark.js` | full segmented sieve, float limit | fallback |
| `v3_seg_fixed.js` | full segmented sieve with `(Math.sqrt(n) | 0) + 1` | **JIT** — single call 0.9256 s |
| `v4_seg_fixed_twice.js` | v3 called twice | `tier1=1 tier2=1`, total 0.9736 s |
| `v5_seg_fixed_six.js` | v3 called six times | `tier1=1 tier2=5`, total 1.1181 s → steady ≈ 38.5 ms/call |
