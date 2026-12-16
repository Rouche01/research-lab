# js-runtime-lab

Hands-on lab: ahead-of-time vs JIT vs interpretation, and where a JS **engine** ends and a **host runtime** begins (Node / Deno / Bun / a tiny Rust+V8 host).

## Status

active

## Core question / thesis

When people say a language is “compiled” or “easy to deploy,” what are they actually pointing at — AOT native code, a bundled runtime, or a JIT that may never warm up — and what does a host have to add on top of an engine before `console.log` and `setTimeout` exist?

## Open threads

- Benchmark ladder: same CPU-bound kernel across Go, Rust, Node, Bun, Deno, CPython (± PyPy); startup vs steady-state; `--jitless` / deopt / bytecode traces.
- Mini host: Rust wrapping V8 (`v8` crate → optionally `deno_core`) — isolate → `console.log` → sync op → async/promises → modules; optional Deno-style permission flags.
- Packaging myth: `bun build --compile` / `deno compile` vs a Go static binary (size + speed ≠ AOT).
- Language-design ceiling vs implementation: how much of “JS is slow” is dynamic typing / GC vs the engine you chose.

## Start here

→ **[plan.md](./plan.md)** — two pet projects, ordered steps, what you should see.

## Related threads

- [wireless-radio-lab](../wireless-radio-lab) — same “lab, not paper” grain; different substrate (RF vs execution models).
- [spec-owned-vericoding](../spec-owned-vericoding) — orthogonal (trust / IR); link only if a verified mid-IR → Wasm/native backend becomes an exit from this lab.
