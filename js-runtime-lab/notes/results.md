# Results — measurements

Every table records the machine, tool versions, and exact command. Do not hand-edit numbers;
append a new dated block or update with the run date. Raw output files live in `scratch/`.

## Environment (as of 2026-12-27)

- Machine: Apple M1 Pro (arm64), 32 GB RAM, macOS 26.5 (Darwin 25.5.0)
- Toolchains: Go 1.27.4, rustc 1.99.1, Node v24.22.1, Python 3.14.5
- Missing at start: hyperfine, bun, deno, pypy3

## Step 1 — same kernel, all targets

Run: 2026-12-28, same machine. Kernel: naive recursive `fib(35)` = 9227465, one code file per
language under `scratch/bench/{rust,go,js,py}/`. Command:
`python3 scratch/bench/run.py --n 35 --runs 3 --warmup 1 --json scratch/bench/results-step1-3.json`
(subprocess wall time, includes process startup; median of 3).

| Target | Wall time (median) | Notes |
|---|---:|---|
| Rust | 0.031 s | release, `lto=true`, `codegen-units=1` |
| Go | 0.037 s | `go build` default |
| Node | 0.122 s | includes ~40 ms Node startup |
| Bun | — | not installed |
| Deno | — | not installed |
| CPython | 1.022 s | |
| PyPy | — | not installed |

- Kernel time is small relative to Node startup — treat Node's number as compute + startup (step 2
  separates startup). `fib(35)` is fine for the JIT/no-JIT gap but too small to rank Rust vs Go.

## Step 2 — hello-world startup

Run: 2026-12-28, same machine. Smallest possible program (`print("hello")`) per target.
Command: `python3 scratch/bench/startup.py --runs 10 --warmup 2 --json scratch/bench/results-step2.json`
(median of 10, wall time including process creation).

| Target | Startup (median) | Notes |
|---|---:|---|
| Rust | 3.96 ms | native, static-ish (dynamic libc) |
| Go | 5.09 ms | native, includes Go runtime init |
| CPython | 23.85 ms | interpreter startup |
| Node | 34.04 ms | V8 + Node bootstrap |
| `node --jitless` | 36.94 ms | JIT init only ~3 ms of Node startup |

**Subtracting startup from step 1 (fib 35):** Node 122 − 34 ≈ 88 ms of compute; CPython
1022 − 24 ≈ 998 ms; Rust 31 − 4 ≈ 27 ms; Go 37 − 5 ≈ 32 ms. The JIT advantage is still large
(~11× on Node compute vs CPython), and `--jitless` startup shows V8's JIT costs little to start —
the 7.4× slowdown is execution, not boot.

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

| Target | Artifact size | Runs without a host install? | Notes |
|---|---|---|---|
| Go binary | | | |
| `bun build --compile` | | | |
| `deno compile` | | | |
| Node script (+ runtime) | | | |
