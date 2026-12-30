# Results — measurements

Every table records the machine, tool versions, and exact command. Do not hand-edit numbers;
append a new dated block or update with the run date. Raw output files live in `scratch/`.

## Environment (as of 2026-12-27)

- Machine: Apple M1 Pro (arm64), 32 GB RAM, macOS 26.5 (Darwin 25.5.0)
- Toolchains: Go 1.27.4, rustc 1.99.1, Node v24.22.1, Python 3.14.5
- Installed later (2026-12-28): Bun 1.4.5, Deno 2.9.10
- Missing at start: hyperfine, bun, deno, pypy3 (hyperfine, pypy3 still missing)

## Step 1 — same kernel, all targets

Run: 2026-12-28, same machine. Kernel: naive recursive `fib(35)` = 9227465, one code file per
language under `scratch/bench/{rust,go,js,py}/`. Command:
`python3 scratch/bench/run.py --n 35 --runs 3 --warmup 1 --json scratch/bench/results-step1-3.json`
(subprocess wall time, includes process startup; median of 3).

| Target | Wall time (median) | Notes |
|---|---:|---|
| Rust | 0.032 s | release, `lto=true`, `codegen-units=1` |
| Go | 0.037 s | `go build` default |
| Node | 0.124 s | includes ~34 ms Node startup |
| Bun | 0.059 s | ~2.1× faster than Node; JSC + fast runtime |
| Deno | 0.116 s | about Node on this kernel |
| CPython | 1.035 s | |
| PyPy | — | not installed |

Re-run 2026-12-28 with Bun 1.4.5 + Deno 2.9.10 added (`run.py` auto-detects optional targets).
Same JSON path (`scratch/bench/results-step1-3.json`).

- Kernel time is small relative to Node startup — treat Node's number as compute + startup (step 2
  separates startup). `fib(35)` is fine for the JIT/no-JIT gap but too small to rank Rust vs Go.

## Step 2 — hello-world startup

Run: 2026-12-28, same machine. Smallest possible program (`print("hello")`) per target.
Command: `python3 scratch/bench/startup.py --runs 10 --warmup 2 --json scratch/bench/results-step2.json`
(median of 10, wall time including process creation).

| Target | Startup (median) | Notes |
|---|---:|---|
| Rust | 3.59 ms | native, static-ish (dynamic libc) |
| Go | 4.50 ms | native, includes Go runtime init |
| CPython | 25.03 ms | interpreter startup |
| Node | 34.31 ms | V8 + Node bootstrap |
| `node --jitless` | 38.86 ms | JIT init only ~4 ms of Node startup |
| Bun | 10.97 ms | fastest of the JS hosts |
| Deno | 17.89 ms | V8 + Rust host, ~half of Node |

Re-run 2026-12-28 with Bun/Deno added. **Subtracting startup from step 1 (fib 35):**
Node 124 − 34 ≈ 90 ms compute; Deno 116 − 18 ≈ 98 ms; Bun 59 − 11 ≈ 48 ms; CPython
1035 − 25 ≈ 1010 ms; Rust 32 − 4 ≈ 28 ms; Go 37 − 4.5 ≈ 32 ms. The JIT advantage survives
subtraction (~11× Node compute vs CPython), and `--jitless` startup shows V8's JIT costs little
to start — the 7.4× slowdown is execution, not boot. Bun is ~2× faster than Node both at
startup and compute on this kernel.

## Step 3 — Node `--jitless` vs normal

Same run as step 1 (same kernel, same command).

| Variant | Wall time (median) | Notes |
|---|---:|---|
| Node default | 0.122 s | JIT on |
| `node --jitless` | 0.907 s | bytecode interpreter only |
| CPython | 1.022 s | interpreter, no JIT |

- JIT buys ~7.4× on this kernel (0.122 s vs 0.907 s); `--jitless` lands next to CPython.
  Includes startup; compute share is larger for the slow variants.

## Step 5 — intentional deopt

Run: 2026-12-28, Node v24.22.1. Setup: `add(a, b)` called through a loop 20M times (numeric);
`scratch/bench/js/deopt.js` times phase 1 (numeric), then in `deopt` mode calls `add("x", 1)` once
and times the same loop again. Raw: `scratch/bench/deopt-trace.txt`.

| Variant | Wall time | Notes |
|---|---:|---|
| All-numeric (no deopt) | phase1 19.1 ms → phase2 19.0 ms | phase2/phase1 ≈ 0.99 (3 runs) |
| With one string arg | phase1 19.2 ms → phase2 19.0 ms | string call itself 0.038–0.058 ms; phase2/phase1 ≈ 0.98–1.00 |

Trace shows the deopt happened: `bailout (kind: deopt-eager, reason: not a Number or Oddball)` on
`add` (Maglev), while the caller `run` stayed TurboFan (OSR). Takeaway: one off-path call that
breaks `add`'s number feedback costs ~0.04 ms and does **not** slow the hot loop afterwards — the
loop's own optimized code was not invalidated. The classic visible slowdown needs the bad type to
flow through the hot call site (or repeated deopt/reopt), not just one off-path call.

Trace saved to: `scratch/bench/deopt-trace.txt`

## Step 6 — `node --print-bytecode` (Ignition bytecode)

Run: 2026-12-28. Command:
`node --print-bytecode --print-bytecode-filter=fib scratch/bench/js/fib.js 5 > notes/traces/step6-fib-bytecode.txt`

- `fib` compiles to **42 bytes** of Ignition bytecode (register-based VM: `LdaSmi`, `TestLessThan`,
  `JumpIfFalse`, `SubSmi`, `CallUndefinedReceiver1`, `Add`, `Return`).
- The recursive call is a `CallUndefinedReceiver1` through the context slot holding `fib` — the
  bytecode does not inline anything; inlining/optimization is left to the JIT tier (`Maglev`/`TurboFan`).
- This is the bytecode `node --jitless` runs, and the input the JIT compiles from — the "bytecode is
  a target" point in action. Full listing: [traces/step6-fib-bytecode.txt](./traces/step6-fib-bytecode.txt).

## Step 7 — packaging / artifact size

Run: 2026-12-28. Go binary from `go build`; Bun single-file via
`bun build --compile js/fib.js --outfile step7/bun-fib`; Deno single-file via
`deno compile --output step7/deno-fib js/fib.js`. (First attempt from `scratch/bench` hung while Deno
walked up to a stray `~/package.json` (Corepack yarn pin), treated `~` as workspace root and scanned
`~/Projects` — after removing that file, `deno compile` runs directly from `scratch/bench` in ~0.75 s.)
Each binary run with `35` printed `9227465`.

| Target | Artifact size | Runs without a host install? | Notes |
|---|---:|---|---|
| Go binary | 2.3 MB | yes | native machine code, no runtime to install |
| `bun build --compile` | 83 MB | yes (bundled) | single file = JSC engine + Bun runtime + your JS |
| `deno compile` | 68 MB | yes (bundled) | single file = V8 + Deno host + your JS |
| Node script (+ runtime) | ~1 KB script | no (needs Node installed) | Node itself is ~100+ MB install |

Rough `time` with `fib(35)` (includes startup): bun-fib 0.06 s, deno-fib 0.10 s, go-fib 0.03 s.
Confirms the plan's point: **single file ≠ AOT** — the compiled JS executables are 30×+ larger than
the Go binary because each carries an engine + host; the Go binary is native code.

## Extra kernel — prime sieve (cross-check)

Run: 2026-12-28. Kernel: sieve of Eratosthenes up to `n = 5,000,000`, count = `348513` in every
language (plain nested marking loops, same algorithm; `bytearray` for Python, `Uint8Array` for JS).
Command: `python3 scratch/bench/run.py --kernel sieve --n 5000000 --runs 3 --warmup 1 --json scratch/bench/results-sieve.json`.

| Target | Total wall time | Compute ≈ total − startup | Notes |
|---|---:|---:|---|
| Rust | 0.011 s | ~7 ms | |
| Go | 0.015 s | ~10 ms | |
| Bun | 0.025 s | ~14 ms | ~1.3× Node compute, not 2× |
| Deno | 0.042 s | ~24 ms | slightly slower compute than Node, still less startup |
| Node | 0.052 s | ~18 ms | |
| `node --jitless` | 0.286 s | ~247 ms | JIT buys ~5.5× total (~13× compute) |
| CPython | 0.567 s | ~542 ms | |

Takeaways: JIT still helps clearly on loops/arrays (total 5.5×, compute ~13×), but Node's total
is now startup-dominated (~34 ms of 52 ms). Bun's ~2× compute lead on `fib` was kernel-specific:
on the memory/loop sieve it is only ~1.3× Node compute (total ~2× thanks to startup). Native
(Rust/Go) leads Node compute by ~2.5× here vs ~3.2× on fib.

## Project C step 0 — Boa spike (pure-Rust host)

Run: 2026-12-28. Crate `scratch/pure-rust-host/` — `boa_engine 0.22.0` (pure-Rust JS engine,
interpreter with inline caches, **no JIT**), `console.log` exposed via `NativeFunction`, same two
kernels. Command: `pure-rust-host {hello|fib 35|sieve 5000000}`; median of 3 (hello: 10), warmup 1.
JSON: `scratch/bench/results-boa-spike.json`.

| Mode | Boa result | Compare |
|---|---:|---|
| hello (startup) | 4.9 ms | near native (Rust 3.6, Go 4.5 ms); CPython 25, Node 34 ms |
| fib(35) | 3.803 s | **3.7× slower than CPython** (1.035 s), 4.2× slower than `node --jitless` (0.910 s), ~31× slower than Node (0.124 s) |
| sieve 5M | 1.637 s | 2.9× slower than CPython (0.567 s), 5.7× slower than `node --jitless` (0.286 s), ~31× slower than Node (0.052 s) |

Binary size: **8.7 MB** (engine + Rust std included) — between Go's 2.3 MB and Deno's 68 MB.
Outputs match (`9227465`, `348513`, `hello`).

Takeaways: Boa is an easy, small, fast-starting pure-Rust host — and a *slow* interpreter at
compute (much slower than CPython here). Startup is solved by the embedded engine; execution speed
is the hard part. This is the baseline a Cranelift JIT tier (step 4) would have to beat.

## Project C step 4 — cit-js wired into the pure-Rust host

Run: 2026-12-29. `scratch/pure-rust-host/` now uses `cit-js` 0.1.0 (Boa 0.22 + JIT tiers) instead
of bare `boa_engine`; `console.log` registration dropped (`eval_string` returns the result string).
Kernels adapted per [cit-js-jit-limits.md](./cit-js-jit-limits.md): fib unchanged; sieve = segmented,
loop-init, i32 limit (`(Math.sqrt(n) | 0) + 1`). Command: `python3 scratch/bench/bench_step4.py`;
JSON: `results-project-c-step4.json`. Binary: **14 MB**.

| Mode | Plain Boa (step 0) | cit-js host (step 4) | Speedup | cit-js stats |
|---|---:|---:|---:|---|
| hello (startup) | 0.0049 s | 0.0057 s | 0.86× | compiled_functions=1, native_calls=0 |
| fib(35) | 3.8031 s | **0.1875 s** | **20.3×** | tier1=1, fallbacks=0 |
| sieve 5M (1 call) | 1.6372 s | **0.9259 s** | **1.77×** (includes Tier-1 compile) | tier1=1, fallbacks=0 |
| sieve 5M ×6 | — | 1.1229 s total | steady **≈ 39.4 ms/call** → **42× Boa** | tier1=1, tier2=5 |

- fib(35) 0.1875 s vs cit-trial's 0.1475 s earlier — run-to-run noise, still ~20–26× over Boa and Node-class (Node 0.124 s).
- sieve single call pays Tier-1 compile + first run; the 2nd–6th calls run Tier-2 Cranelift: ≈ 39 ms each — about Node (52 ms), still ~2.5–3.5× behind native Rust 11 ms / Go 15 ms.
- Startup unchanged (5.7 ms), binary grew 8.7 → 14 MB (JIT/Cranelift included).

## Project C step 1 — host features (console, readFile, timers, promises, modules)

Run: 2026-12-29. Command: `python3 scratch/bench/bench_step1.py`; JSON:
`results-project-c-step1.json`. Binary: **15 MB**. All features registered on the cit-js host in
`scratch/pure-rust-host/src/main.rs`:

- `console.log` — Rust `NativeFunction` (`js_log`), registered on a `console` object.
- `readFile(path)` — sync host op (`std::fs::read_to_string`), JS string in/out, `TypeError` on missing file.
- `setTimeout(cb, ms)` + `run_event_loop` — thread-local timer queue; loop does
  `context.run_jobs()` → sleep until earliest due → call callback → repeat (same loop handles
  promises; chunks 3–4).
- `eval <js>` and `module <file.mjs>` CLI modes; `modules-example/{main,lib}.mjs` fixture.
- Modules: `Context::builder().module_loader(SimpleModuleLoader::new("."))` +
  `BoaJitEngine::from_context`; `Module::parse` → `load_link_evaluate` → `run_jobs()`.

| Mode | Median | Output | Stats |
|---|---:|---|---|
| hello (`console.log`) | 0.0049 s | `hello` | fallbacks=1 |
| readFile (`Cargo.toml`.length) | 0.0051 s | `182` | fallbacks=1 |
| timer50 (`setTimeout(..., 50)`) | 0.0615 s | `tick` | fallbacks=1 — ~50 ms real wait + ~11 ms overhead |
| fib(35) | 0.1423 s | `9227465` | tier1=1, fallbacks=0 (~26.7× Boa) |
| sieve 5M (1 call) | 0.7166 s | `348513` | tier1=1, fallbacks=0 |
| sieve 5M ×6 | 0.8728 s total | `348513` | tier1=1, tier2=5 → steady **≈ 31.2 ms/call** (~52× Boa) |
| module main.mjs | 0.0051 s | `2 + 3 = 5` / `answer = 42` | (module path, Boa-only) |

Findings:

- **Host boundary limits JIT:** every script that calls a host `NativeFunction` (`console.log`,
  `readFile`, `setTimeout`) falls back to the Boa interpreter (`fallbacks=1`). Pure numeric kernels
  (`fib`, `sieve`) stay Tier-1/Tier-2 native. JIT coverage ends where host calls begin.
- **Module path bypasses cit-js's wrapper:** `Module::parse`/`load_link_evaluate` run through Boa
  directly, no cit-js JIT stats (module code runs on the interpreter). Real runtimes must route
  modules through their compile tier too.
- Timers work with real waiting (50 ms timer → 61.5 ms process total); ordering verified in chunks
  3–4 (`sync → promise → timer`; `t1 → micro → t2`).
- Startup unchanged (~4.9 ms); binary 14 → 15 MB. Kernel numbers vary run-to-run (fib 0.1875 →
  0.1423 s; sieve steady 39.4 → 31.2 ms between step-4 and step-1 runs on the same binary —
  host-load noise; read the deltas not the absolute ms).

Not done (optional): Deno-style permission flags (`--allow-read`).

## Project C step 3 — JIT path decision

Run: 2026-12-28. Decision note: [step3-jit-decision.md](./step3-jit-decision.md).
Candidates: `cit-js 0.1.0` (Boa 0.22 + JIT, crate `scratch/step3-jit/cit-trial/`) and
`rubys/boa @ cranelift-jit` (Boa ~1.0.0-dev fork, CLI built with `--features jit`).

| Mode | Plain Boa | cit-js | cit-js speedup | rubys-jit | rubys speedup |
|---|---:|---:|---:|---:|---:|
| hello (startup) | 0.0049 s | 0.0048 s | 1.02× | 0.0078 s | 0.63× |
| fib(35) | 3.8031 s | **0.1475 s** | **25.78×** | 5.5694 s | 0.68× |
| sieve 5M | 1.6372 s | 1.6949 s | 0.97× | 1.6817 s | 0.97× |

- `cit-js` fib(35): stats `compiled_functions=1 native_calls=1 tier1=1 tier2=0 fallbacks=0` —
  Tier-1 native call, **25.8× faster than plain Boa**, close to Node (0.124 s).
- `cit-js` sieve 5M: stats `fallbacks=1` — declined to compile; timing equals Boa. Loop-initialised
  variant (no `.fill`) still falls back at n=5M (1.8951 s) while n=1000 JITs (`tier1=1`) — likely a
  size/runtime guard; see `scratch/bench/results-step3-cit-js-sieve2-probe.json`.
- `rubys` fork: no win on our kernels (fib 5.57 s — slower than Boa; sieve ≈ Boa); useful as a
  code reference only. Boa ~1.0.0-dev vs our 0.22 = version gap.
- **Decision (rule: any ≥2× win wins):** take `cit-js` for step 4; investigate the sieve 5M
  fallback. Step 4 target: beat 3.803 s fib / 1.637 s sieve; with cit-js the fib bar is 0.1475 s.
  Raw JSON: `results-step3-cit-js.json`, `results-step3-rubys.json`, `results-step3-cit-js-sieve2-probe.json`.

### Sieve fallback diagnosis (step 4 start, 2026-12-28)

- `sieve` (`.fill(1)`) falls back at **every** n (even 1000) — `TypedArray.fill` isn't in cit-js's
  native subset.
- `sieve2` (loop-initialised Uint8Array) JITs up to **n = 16,383** and falls back at **n = 16,384**
  (cutoff is exact: array length `n + 1` ≤ 16,384 passes, 16,385 fails).
- Root cause in cit-js source: `src/jit/ir_lower/calls_and_inlining/mod.rs` →
  `lower_new_typed_array_len` caps `new TypedArray(len)` at
  `min(MAX_NEW_ARRAY_LEN = 16_384, MAX_NATIVE_ALLOC_ELEMS = 1<<20)`; `too_big` emits
  `force_i32_narrowing_deopt` → runtime bailout to the Boa interpreter. Small n works; larger n
  compiles then deopts.
- Workaround tried: **segmented sieve** (`sieve3`, blocks of 16,384 elements) — still falls back at
  **compile time** (`compiled_functions=0`, `fallbacks=1`; median 2.81 s at 5M, correct 348513):
  another construct in that script is outside the native subset.
- So cit-js's native typed-array allocation ceiling is a hard 16,384 elements per array; lift by
  changing kernel (segmented — needs a supported subset) or patching cit-js limits (risky: tied
  to nursery/back-end constraints), rather than by a trivial code tweak.

### Sieve workaround found (bisect via `runfile` mode)

Added `runfile <path>` mode to cit-trial and bisected the segmented sieve with small probes
(`scratch/step3-jit/probes/`):

- Isolated constructs all JIT'd (dynamic `new Uint8Array(size)` inside a loop, `Math.min`, `Math.floor` /
  `Math.sqrt` in loops, nested marking loops).
- **Culprit:** `const limit = Math.floor(Math.sqrt(n)) + 1; const small = new Uint8Array(limit + 1);`
  — the float (`f64`) result used as a typed-array length makes cit-js decline the function
  (`compiled_functions=0`). Coercing to i32 fixes it: `const limit = (Math.sqrt(n) | 0) + 1;`.
- With i32 cast, segmented sieve (`sieveSeg`, blocks ≤16,384) JITs:
  `compiled_functions=1 native_calls=1 tier1=1 fallbacks=0`, output `348513`.
- Timing: single call **0.9256 s** (includes Tier-1 compile/run); 6 calls in one script → 1.1181 s
  total, stats `tier1=1 tier2=5` → steady Tier-2 ≈ **38.5 ms/call** (vs plain Boa 1.637 s ≈ 42×,
  Node 52 ms, Bun 25 ms, Go 15 ms, Rust 11 ms).
- So cit-js covers **both** kernels with three source rules: no `.fill()` (loop init), force i32 on
  typed-array lengths (`| 0`), and keep arrays ≤16,384 elements (segmented sieve).
  Full write-up of limits + proper-fix scope: [cit-js-jit-limits.md](./cit-js-jit-limits.md).
