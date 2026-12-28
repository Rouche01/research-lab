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

| Target | Time | Notes |
|---|---|---|
| | | |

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

## Step 7 — packaging / artifact size

| Target | Artifact size | Runs without a host install? | Notes |
|---|---|---|---|
| Go binary | | | |
| `bun build --compile` | | | |
| `deno compile` | | | |
| Node script (+ runtime) | | | |
