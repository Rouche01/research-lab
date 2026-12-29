# log

## 2026-12-16

- Thread opened from Claude chat extract (Go/Rust/PHP/JS → AOT vs JIT vs host runtimes; Deno/Bun clarified as engine wrappers).
- Captured two pet projects in [plan.md](./plan.md): cross-runtime benchmark ladder; mini Rust+V8 host.
- Next: small path of project A (same kernel + `hyperfine` + `--jitless` + intentional deopt), or B steps 1–2 if Rust itch is stronger.

## 2026-12-27

- Set up study workflow: [notes/study-guide.md](./notes/study-guide.md) (concepts, Q&A log, glossary, checklists), [notes/results.md](./notes/results.md) (measurement tables), `notes/traces/` for saved trace snippets.
- Environment noted in results.md: Go 1.27.4, rustc 1.99.1, Node v24.22.1, Python 3.14.5; missing hyperfine, bun, deno, pypy3.
- Next: start small path (steps 1 / 3 / 5) — pick kernel, install hyperfine if step 1 starts first.
- Sharpened §1 of [notes/study-guide.md](./notes/study-guide.md): split compilation into *when* (AOT vs JIT) and *what* (bytecode vs machine code); Rust/Go AOT, V8 bytecode + JIT, `bun/deno compile` not AOT JS.
- Q&A added: AOT removes the *external* runtime, but Go embeds its own runtime (scheduler, GC) in each binary; Rust links std/libc; each binary targets one OS+CPU ABI (cross-compile per target).
- Q&A added: why one artifact can't span architectures (fat binary = several slices; otherwise bytecode+VM, install-time AOT, or build-on-target); single file ≠ universal file.
- Added §1 "Runtime support" subsection: Go's built-in scheduler/GC vs Rust's minimal std + library-provided async/allocator; external runtime vs linked-in support; both still use OS syscalls/libc/VM.
- Added §1 "Execution strategy map" (tree-walker → bytecode VM → AOT → tiered/tracing JIT → install-time AOT → binary translation → transpile → native image → embedded VM) + glossary entries for AST, IR, deopt, self-hosting; mapped to the two axes (when vs what).
- Glossary now carries plain-language versions alongside the precise definitions (AST, IR, bytecode/interpreter, deopt, self-hosting).
- Added §8 "Plain-language explainers" with the long-form chat explanations (AST, IR, deopt, self-hosting, what "interpreted language" actually means).
- Added §1 "Which rows solve multi-arch?" — portability table (portable target, fat binary, translate foreign binary, build on target) separating execution model from distribution strategy.
- Q&A added: Rosetta-style binary translation is a bridge, not a multi-arch default — wrong problem when source exists; same-OS/platform-owner/time-boxed (Apple limits Rosetta from macOS 28).
- Q&A added: pure-Rust JS engines (Boa/Nova/quickjs-pure, Ladybird LibJS Rust+JIT) — GC/JIT are the hard parts; Boa chosen for embedding/security/startup, no JIT; corrected "nobody shipped" (Cranelift prototypes exist; Ladybird JIT Oct 2026).
- Added Project C to [plan.md](./plan.md): pure-Rust stack — own Rust host + embedded Boa + Cranelift JIT tier for hot paths (steps 0–7 incl. spike, host, interpreter baseline, JIT path decision, restricted numeric tier, traces, measurement, stretch); updated README open threads/start-here and success criteria.

## 2026-12-28

- Project A small path started: `scratch/bench/{rust,go,js,py}` naive `fib(35)` kernel + `scratch/bench/run.py` stdlib timing harness (hyperfine/bun/deno/pypy3 still missing).
- Step 1: Rust 0.031 s, Go 0.037 s, Node 0.122 s, CPython 1.022 s (median of 3, includes startup). Step 3: Node 0.122 s vs `--jitless` 0.907 s — JIT ~7.4× on this kernel, jitless lands next to CPython.
- Step 5: intentional deopt via `scratch/bench/js/deopt.js`; trace confirms `add` Maglev deopt (`not a Number or Oddball`) but phase2/phase1 ≈ 0.99 — one off-path string call costs ~0.04 ms and does not slow the hot loop (caller `run` stayed TurboFan OSR). Recorded in [notes/results.md](./notes/results.md) + study-guide §4; trace in `scratch/bench/deopt-trace.txt`.
- Study-guide §4 gained a "Kernel choice — why naive `fib(35)`?" note (CPU-bound/pure, deterministic, recursion stresses JIT, sized for CPython, limits: no memory/float coverage).
- Step 2 (hello-world startup, `scratch/bench/startup.py`): Rust 3.96 ms, Go 5.09 ms, CPython 23.85 ms, Node 34.04 ms, `node --jitless` 36.94 ms. Subtracting startup: Node fib compute ≈ 88 ms, CPython ≈ 998 ms.
- Step 6 (`node --print-bytecode --print-bytecode-filter=fib`): `fib` = 42 bytes Ignition bytecode, recursive call via `CallUndefinedReceiver1` (no inlining in bytecode); saved to `notes/traces/step6-fib-bytecode.txt`.
- Study-guide §4 gained "Findings so far (distilled)" (7 points: JIT ~7.4×, startup subtraction, --jitless ≈ CPython, cheap JIT init, bytecode tier does no cleverness, one off-path deopt is cheap, caveats) + 3 misconception corrections in §5.
- Installed Bun 1.4.5 + Deno 2.9.10; wired auto-detected optional targets into `run.py`/`startup.py` and re-ran: fib(35) Bun 0.059 s, Deno 0.116 s, Node 0.124 s; startup Bun 10.97 ms, Deno 17.89 ms, Node 34.31 ms (Bun ~2× Node on both). PyPy still missing.
- Step 7 done: Go binary 2.3 MB; `bun build --compile` 83 MB; `deno compile` 68 MB (compiled from /tmp copy after cwd scan hang); all print 9227465. Single file ≠ AOT. Results + study-guide §4/§5 + log updated; `scratch/bench/step7/` ignored.
- Removed stray `~/package.json` (Corepack yarn 1.22.22 stub) after safe check: `yarn --version` still 1.22.22 from Corepack default; `deno compile` now works directly from `scratch/bench` in ~0.75 s (no `~/Projects` scan, no relay-os symlink warnings). Rebuilt `step7/deno-fib` from bench; results.md note updated.
- Added second kernel — prime sieve (n=5,000,000) — `{rust,go,js,py}` implementations + `--kernel` switch in `run.py`. Results: Rust 0.011 s, Go 0.015 s, Bun 0.025 s, Deno 0.042 s, Node 0.052 s, `node --jitless` 0.286 s, CPython 0.567 s (all 348513). Bun's 2× fib lead narrows to ~1.3× compute on sieve; native-vs-JS compute lead ~2.5×; JIT total ~5.5×. Recorded in `results.md`, study-guide §4 findings #7–9.
- Study-guide §4 gained "Kernel 1 vs kernel 2 — what each stresses" table (recursion/call-heavy vs loops/memory-bound; what each exposes: Bun kernel-specific, native lead narrows, CPython worse on arrays, Deno host-only, natives unchanged).
- Project C step 0 (Boa spike): new crate `scratch/pure-rust-host/` (`boa_engine 0.22.0`, `console.log` via `NativeFunction`, `hello|fib 35|sieve 5000000` modes). Results: startup 4.9 ms, fib(35) 3.803 s, sieve 5M 1.637 s (outputs 9227465 / 348513), binary 8.7 MB. Pure-Rust engine starts near native but computes 3.7×/2.9× slower than CPython, ~31× slower than Node — baseline for the Cranelift JIT tier. Recorded in `results.md` + study-guide §4/§5; JSON `scratch/bench/results-boa-spike.json`.
- Study-guide §3 Q&A: "Why is Boa so slow on our kernels?" (generic interpreter, no JIT/specialization, call-frame overhead on fib, typed-array access on sieve, CPython/V8 comparisons, what it means for Project C).
- Project C step 3 (JIT path decision) done: built `cit-js` trial (`scratch/step3-jit/cit-trial/`) — fib(35) 0.1475 s (25.8× vs Boa, Tier-1 native, no fallback), sieve 5M fallback (1.69 s ≈ Boa; loop-init n=1000 JITs, n=5M falls back); built `rubys/boa` cranelift-jit fork (ignored clone) — no win on our kernels (fib 5.57 s, sieve 1.68 s). Decision: take `cit-js` for step 4, first task = lift sieve fallback. Note: [notes/step3-jit-decision.md](./notes/step3-jit-decision.md); results in `results.md` + `scratch/bench/results-step3-*.json`; study-guide §4 finding #10.
- Step 4 diagnosis of cit-js sieve fallback: cutoff exact — Uint8Array length ≤ 16,384 JITs, 16,385 falls back (n=16,383 passes / 16,384 fails); root cause `lower_new_typed_array_len` in cit-js caps `new TypedArray(len)` at `MAX_NEW_ARRAY_LEN = 16_384` (then `force_i32_narrowing_deopt` → Boa interpreter). `.fill()` unsupported at any size. Segmented-sieve workaround (`sieve3`, 16,384 blocks) still falls back at compile time (2.81 s, correct output). Recorded in results.md + study-guide finding #10.
- Bisect (via new `runfile` mode + `probes/`): compile-time blocker was a float (`Math.floor(Math.sqrt(n))`) used as `new Uint8Array(length)`; `(Math.sqrt(n) | 0) + 1` fixes it. Segmented sieve now JITs: single call 0.9256 s (Tier-1; compile+run), 6 calls → 1.1181 s with `tier2=5` → steady ≈ 38.5 ms/call (≈42× Boa; Node 52 ms). cit-js covers both kernels with: no `.fill()`, i32 lengths, arrays ≤16,384. Updated results.md, study-guide #10.
- Added [notes/cit-js-jit-limits.md](./notes/cit-js-jit-limits.md): observed limits (fill, float lengths, 16,384 cap, why the cap exists — no-GC/nursery + fail-closed design), cit-js-friendly JS rules + numbers, and what a proper JIT fix would need (ToIndex lowering, runtime-allocated large arrays, built-in coverage).
- Project C step 4 done: `scratch/pure-rust-host/` switched to `cit-js` 0.1.0 (Boa 0.22 + JIT), segmented/i32 sieve. Results (`bench_step4.py`): hello 5.7 ms, fib(35) 0.1875 s (20.3× vs Boa), sieve 5M single 0.9259 s (1.77×, Tier-1 compile), x6 1.1229 s → steady ≈ 39.4 ms/call (42× Boa, Tier-2); stats native, fallbacks=0; binary 14 MB. Updated results.md, study-guide §4/§7, probes/README.
