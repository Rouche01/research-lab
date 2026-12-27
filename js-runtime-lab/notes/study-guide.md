# Study guide — execution models & a tiny JS host

Living reference for this thread. Distilled answers and lessons only — raw chat stays in chat,
raw outputs live in `scratch/`, numbers live in [results.md](./results.md), dated journal in
[../log.md](../log.md). Update as understanding shifts.

## 1. Core distinctions

| Term | Means | Does *not* mean |
|---|---|---|
| **Compiled** | A translation step happened (AOT, bytecode, or JIT) | A native binary exists |
| **Native binary** | Artifact is machine code for an OS/CPU | Runs on bare metal / no OS |
| **Runtime / host** | Everything beyond the language engine: I/O, timers, event loop, `fetch`, permissions, tooling | The language engine itself |

Working claim to test: Deno and Bun are faster **hosts** (Rust/Zig) wrapping existing engines
(V8 / JavaScriptCore), not AOT compilers for JavaScript.

## 2. Glossary

*(fill in as terms come up — define once, precisely)*

- **Engine** — JIT/interpreter + object model + GC for a language (V8, JavaScriptCore, SpiderMonkey).
- **Host / runtime** — the layer that adds platform APIs and an event loop around an engine (Node, Deno, Bun, our mini-host).
- **AOT** — ahead-of-time compilation to the target (Go, Rust, `rustc` ethusiast…).
- **Bytecode / interpreter** — pre-lowered instruction stream executed step by step.
- **JIT** — compilation at run time; depends on profiling / warm-up.
- **Ignition** — V8's bytecode interpreter.
- **Deopt** — JIT throws away optimized code when assumptions break (e.g. argument type changes).
- **JITless** — V8 with JIT disabled (`--jitless`); same JS, no optimized tiers.
- **Startup cost** — time to get from process spawn to first useful work; distinct from steady-state throughput.

## 3. Q&A log

Newest at the bottom. One entry per durable question.

*(template)*
```
### YYYY-MM-DD — <question>
**Short answer:**
**Why it matters:**
**Evidence / pointer:**
```

## 4. Experiment notes

Links and what we learned running the plan's steps (details in [results.md](./results.md)).

- Step 1 — cross-target kernel timing: *(not yet)*
- Step 2 — hello-world startup: *(not yet)*
- Step 3 — `node --jitless` vs normal Node: *(not yet)*
- Step 4 — `--trace-opt --trace-deopt`: *(not yet)*
- Step 5 — intentional deopt: *(not yet)*
- Step 6 — `--print-bytecode`: *(not yet)*
- Step 7 — `bun build --compile` / `deno compile` vs Go binary: *(not yet)*
- Project B — mini Rust+V8 host: *(not yet)*

## 5. Misconceptions corrected

- *(fill in — e.g. "Deno/Bun are AOT JS" — with the one-line correction)*

## 6. Open questions

- Which kernel fits best for the benchmark (naive `fib(40)`, prime sieve, n-body)? Pick before step 1.
- How much does JIT warm-up close the gap for short vs long runs?
- Does `--jitless` change constant factors or just asymptotic hot-loop speed?
- What exactly does Ignition run before/after optimization?
- Where is the line between "engine" and "host" when debugging a stack trace?

## 7. Success criteria

- [ ] Explain in one paragraph why Bun/Deno are not "AOT JS"
- [ ] At least one table: wall time + binary/artifact size across targets ([results.md](./results.md))
- [ ] A host that can eval a string and print via a Rust-backed `console.log`
- [ ] Optional: one intentional deopt captured in a trace snippet under `notes/traces/`
