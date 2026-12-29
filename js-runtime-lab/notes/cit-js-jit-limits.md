# cit-js 0.1.0 — limits found on our kernels, and what a proper fix needs

Context: Project C step 3/4. `cit-js 0.1.0` (JIT add-on for `boa_engine 0.22`).
All evidence from `scratch/step3-jit/cit-trial/` and probes in `scratch/step3-jit/probes/`;
numbers in [results.md](./results.md).

## Observed limits (with evidence)

1. **`TypedArray.prototype.fill` is not in the native subset.** Our original sieve
   (`sieve.fill(1)`) falls back at *every* n, even n = 1000 — `compiled_functions=0, fallbacks=1`.
2. **Typed-array lengths must be integer-typed.** `const limit = Math.floor(Math.sqrt(n)) + 1;
   const small = new Uint8Array(limit + 1)` makes cit-js decline the whole function
   (`compiled_functions=0`) because `Math.floor` yields an `f64`. Coercing with `| 0` fixes it:
   `(Math.sqrt(n) | 0) + 1`. A hand-written cast should not be required — JS's ToIndex conversion
   accepts any number (truncates, NaN→0, negative→RangeError).
3. **`new TypedArray(len)` is capped at 16,384 elements.** Exact cutoff: array length 16,384 passes,
   16,385 fails (sieve `n = 16,383` works, `n = 16,384` does not). Root cause in cit-js:
   `src/jit/ir_lower/calls_and_inlining/mod.rs` → `lower_new_typed_array_len` computes
   `max_elems = min(MAX_NEW_ARRAY_LEN = 16_384, MAX_NATIVE_ALLOC_ELEMS = 1<<20)` and emits
   `too_big → force_i32_narrowing_deopt`. Function compiles (`compiled_functions=1`) then bails at
   run time (`native_calls=0, fallbacks=1`).
4. **Why the cap exists (deliberate, not a bug):** the JIT does no GC mid-run — fixed 2 MiB nursery
   and a 65,536 live-object ceiling (`src/value/heap/nursery.rs`; `MAX_FAST_NURSERY_SLOTS = 16_384`,
   comment: "so `count * 16` and `u32` header fields never overflow and a single allocation never
   exhausts the entire Eden chunk"). Sibling caps also keep generated code bounded
   (`MAX_ARRAY_LITERAL_ELEMS = 256`, `MAX_OBJECT_LITERAL_PROPS = 64`: "fail closed (deopt) rather
   than emit an unbounded store run"). Fail-closed is the design: unsupported → run on Boa (correct,
   just slower). The crate is v0.1.0 with a 20-workload micro-bench suite; big arrays aren't its
   target yet.
5. **The gap is coverage, not semantics.** Fail-closed means unsupported JS still runs correctly on
   Boa — you lose speed, never correctness.

## Workarounds used for our two kernels (cit-js-friendly JS rules)

1. No `.fill()` — initialise with a loop.
2. Force typed-array lengths to i32 with `| 0`.
3. Keep each typed array ≤ 16,384 elements — segment the work (segmented sieve, blocks of 16,384).

Result with those rules:

| Kernel | First call | Steady (warm) | Compare |
|---|---:|---:|---|
| fib(35) | 0.1475 s | — (single call, Tier-1) | plain Boa 3.803 s → 25.8× |
| sieve 5M (segmented) | 0.9256 s (Tier-1 compile+run) | **≈ 38.5 ms/call** (Tier-2) | plain Boa 1.637 s → ~42×; Node 52 ms; Rust 11 ms |

## What a proper fix in the JIT would require

1. **Lower JS number→length conversion (ToIndex), not reject floats at compile time.** Emit a runtime
   conversion + range check (truncate toward zero, NaN→0, negative / ≥2^53-ish → RangeError) with a
   bailout on the edge cases — instead of asking users to write `| 0`.
2. **Support large typed arrays.** Hand allocations above the nursery cap to Boa's heap (or a runtime
   allocator), track dynamic length/bounds guards in JITed code, and extend the deopt story so a
   no-GC tier can still run long-lived large arrays safely. This is the hard one — memory safety and
   bailout correctness.
3. **Lower the common built-ins that currently bail the whole function** — starting with
   `TypedArray.prototype.fill`, then the `Array`/`TypedArray` methods users actually call in hot
   paths.

Scope decision for this lab: these workarounds are acceptable for measuring the JIT lever (step 4);
a proper fix means forking/contributing to cit-js or building our own tier with these semantics
designed in. That belongs to the graduation question (own tool/repo), not to this lab milestone.
