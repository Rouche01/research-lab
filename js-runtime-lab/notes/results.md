# Results — measurements

Every table records the machine, tool versions, and exact command. Do not hand-edit numbers;
append a new dated block or update with the run date. Raw output files live in `scratch/`.

## Environment (as of 2026-12-27)

- Machine: Apple M1 Pro (arm64), 32 GB RAM, macOS 26.5 (Darwin 25.5.0)
- Toolchains: Go 1.27.4, rustc 1.99.1, Node v24.22.1, Python 3.14.5
- Missing at start: hyperfine, bun, deno, pypy3

## Step 1 — same kernel, all targets

Kernel: *(TBD — fib / sieve / n-body)*
Command: *(fill in, e.g. `hyperfine --warmup 3 …`)*

| Target | Wall time | Notes |
|---|---|---|
| Rust | | |
| Go | | |
| Node | | |
| Bun | | |
| Deno | | |
| CPython | | |
| PyPy | | |

## Step 2 — hello-world startup

| Target | Time | Notes |
|---|---|---|
| | | |

## Step 3 — Node `--jitless` vs normal

| Variant | Wall time | Notes |
|---|---|---|
| Node default | | |
| `node --jitless` | | |
| CPython | | |

## Step 5 — intentional deopt

Setup: *(hot numeric calls, then one string arg)*

| Variant | Wall time | Notes |
|---|---|---|
| All-numeric (no deopt) | | |
| With one string arg | | |

Trace saved to: *(path under `notes/traces/` or `scratch/`)*

## Step 7 — packaging / artifact size

| Target | Artifact size | Runs without a host install? | Notes |
|---|---|---|---|
| Go binary | | | |
| `bun build --compile` | | | |
| `deno compile` | | | |
| Node script (+ runtime) | | | |
