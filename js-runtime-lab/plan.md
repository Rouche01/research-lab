# Plan — execution models & a tiny JS host

Origin: Claude chat extract (2026-12-16) on Go / Rust / PHP / JS, AOT vs JIT, and Deno/Bun as host layers around engines.

## Why this lab

Clarify three often-collapsed ideas:

1. **Compiled** — there was a translation step (AOT, bytecode, or JIT).
2. **Native binary** — the artifact is machine code for an OS/CPU (still usually on an OS, not bare metal).
3. **Runtime / host** — everything beyond the language engine: I/O, timers, event loop, `fetch`, permissions, tooling.

Deno and Bun are mostly faster *hosts* (Rust/Zig machinery) wrapping existing engines (V8 / JavaScriptCore), not AOT compilers for JavaScript.

## Pet project A — benchmark the same program across execution models

**Goal:** Feel wall-clock, startup, JIT warm-up, and packaging size on one CPU-bound kernel.

**Kernel ideas (pick one):** naive `fib(40)`, prime sieve, or n-body. Implement in Go, Rust, JavaScript, Python.

| Step | What | Why |
|---|---|---|
| 1 | Same kernel in each language; time with `hyperfine` — Rust/Go binaries + Node, Bun, Deno, CPython (± PyPy) | Steady-state ranking |
| 2 | Separate “hello world” timing | Startup cost of runtimes vs native |
| 3 | `node --jitless` vs normal Node | What the JIT buys on hot loops |
| 4 | `node --trace-opt --trace-deopt` | Watch optimize / throw away |
| 5 | Intentional deopt: hot numeric calls, then one string arg | Timing + trace gap |
| 6 | `node --print-bytecode --print-bytecode-filter=…` | What Ignition runs |
| 7 | `bun build --compile` / `deno compile` vs Go binary | Single file ≠ AOT; size carries a runtime |

**Small path:** steps 1, 3, and 5 only.

**Extension:** plot time vs input size — short runs favor AOT; long runs let JIT close the gap.

**Expect:** Rust/Go ahead on raw speed; warm JS closer than folklore; `--jitless`/CPython much slower on hot loops; compiled JS executables much larger than Go.

Scratch layout suggestion: `scratch/bench/{go,rust,js,python}/` + a short results note under `notes/` once numbers exist.

## Pet project B — mini Deno: Rust wrapping V8

**Goal:** See the engine/runtime boundary by building the host yourself. V8 gives the language; you add `console.log`, files, timers, event loop.

| Step | What | Learning |
|---|---|---|
| 1 | `v8` crate: platform → isolate → context → eval `"1 + 2"` | Engine alone |
| 2 | Expose `console.log` from Rust onto the global object | Core “runtime” move |
| 3 | Sync op e.g. `readFile(path)` | Host → JS binding |
| 4 | Async: `setTimeout` or async read — Promise to JS, work on tokio, resolve from your loop | Hardest, most educational |
| 5 | Load a script file + ES module resolution | Real host plumbing |
| 6 | Stretch: `--allow-read`-style permissions, or `fetch` | Why Deno feels different |

**Practical path:** steps 1–2 on raw `v8`, then consider `deno_core` for loop/modules. Deno’s “Roll your own JavaScript runtime” post is the map.

**Pair with A:** run the same `fib` kernel on your host vs Node — similar numbers → hosts differ in surroundings, not the engine.

**Expect:** friction on first V8 download, handle scopes, and lifetimes; worth it even with limited Rust.

Scratch layout suggestion: `scratch/mini-runtime/` (crate root).

## Pet project C — pure-Rust stack (ambitious): Rust host + embedded Boa + Cranelift JIT

**Goal:** Build our own host and embed a pure-Rust engine (Boa), then add a Cranelift JIT tier for hot
paths so the whole pipeline — host, interpreter, type guards, deopt — is ours to see and measure.

**Why this earns the ambition:** it closes the lab's loop without any C++ in the stack. Project B
stops at the host boundary (V8 is a black box); this one lets us watch a cold function become
machine code and fall back when assumptions break, on the same `fib` kernel as project A.

**Prior art to start from (do not start at zero):**
- Boa upstream (0.22, ~95.6% test262): register bytecode VM, NaN-boxing, inline caches, **no JIT**.
- `rubys`' Cranelift JIT fork of Boa (discussion #4487, Mar 2026): ~5k lines behind a `jit` feature,
  109/196 opcodes, ~10× interpreter on tight loops, 1.6× QuickJS.
- `cit-js` crate: multi-tier copy-and-patch + Cranelift JIT around `boa_engine`.
- Ladybird LibJS: Rust runtime + JS JIT (Oct 2026) — the existence proof that Rust + JIT works.

| Step | What | Learning |
|---|---|---|
| 0 | Spike: Boa crate, `Context::eval`, expose `console.log` via `NativeFunction`; run the A kernel on it | Engine alone; interpreter baseline |
| 1 | Host in Rust: event loop, timers, sync `readFile`, Promise-based async via tokio, module loader | Same host moves as B, minus C++ |
| 2 | Record interpreter-only numbers on our kernel; compare with Node / `--jitless` | Where a JIT-less engine sits |
| 3 | Decide JIT path: evaluate `cit-js`, read the rubys' Boa fork, or build a restricted tier | Integration cost of a JIT |
| 4 | Restricted hot-path tier: call counter → compile eligible numeric functions (f64/i32 ops, branches, loops) with Cranelift → swap call target; type guards + fallback; deopt on guard failure | Tiering, guards, deopt in our own code |
| 5 | Trace cold→hot transitions and deopts; compare with `node --trace-opt --trace-deopt` | JIT observability |
| 6 | Measure JIT vs Boa interpreter vs Node on the same kernel; startup, size, memory | Honest trade, written up as a results note |
| 7 | Stretch: more opcodes, inline caches for property access, copy-and-patch baseline tier | Deep JIT work |

**Practical path:** steps 0–2 are a pure-Rust host (good even if JIT never lands); step 4 restricted to
numeric loops is the smallest version that can show a win. Read the existing forks before writing a
line of Cranelift.

**Expect:** Boa is 0.x (`Context` is `!Send`, API churn); Cranelift versions move in lockstep with
`cranelift-jit`; NaN-boxing and GC safepoints make guards subtle; the prototype win is ~10× on tight
loops, still likely behind V8 overall. This is research, not a product.

**Fallback:** if JIT integration stalls, ship the pure-Rust host + Boa and document why the JIT tier
was hard. Honest negatives count as results.

Scratch layout suggestion: `scratch/pure-rust-host/` (crate root, maybe a workspace with `host/` and `jit/`).

## Order of attack

1. Project A small path (1 / 3 / 5) — cheap empiricism, no Rust required.
2. Project B steps 1–2 — feel the host boundary.
3. Project C steps 0–2 — pure-Rust host + Boa (parallel-ish with B; no C++ engine download).
4. Finish A packaging step (7) and B async step (4) when curiosity holds.
5. Project C steps 3–6 — Cranelift JIT tier as the ambitious stretch.

## Success criteria

- Can explain in one paragraph why Bun/Deno are not “AOT JS.”
- Have at least one table: wall time + binary/artifact size across targets.
- Have a host that can eval a string and print via a Rust-backed `console.log`.
- Optional: one intentional deopt captured in a trace snippet under `notes/`.
- Optional/ambitious: one hot numeric function in our Boa host measured before/after a Cranelift tier (plus cold→hot trace).

## Out of scope (for now)

- Writing a JS engine (parser/JIT) from scratch (project C integrates a JIT *into* Boa; it does not write one).
- Competing with Deno/Bun as a product.
- Formal paper claims — this stays a lab / blog-grain thread.
