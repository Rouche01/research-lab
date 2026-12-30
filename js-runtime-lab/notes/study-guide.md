# Study guide — execution models & a tiny JS host

Living reference for this thread. Distilled answers and lessons only — raw chat stays in chat,
raw outputs live in `scratch/`, numbers live in [results.md](./results.md), dated journal in
[../log.md](../log.md). Update as understanding shifts.

## 1. Core distinctions

| Term | Means | Does *not* mean |
|---|---|---|
| **Compiled** | A translation step exists between source and what executes | A native binary exists; or that translation happens at one fixed time |
| **Native binary** | Artifact is machine code for an OS/CPU | Runs on bare metal / no OS |
| **Runtime / host** | Everything beyond the language engine: I/O, timers, event loop, `fetch`, permissions, tooling | The language engine itself |

Working claim to test: Deno and Bun are faster **hosts** (Rust/Zig) wrapping existing engines
(V8 / JavaScriptCore), not AOT compilers for JavaScript.

### Two axes: when vs what

AOT and JIT are **when**; bytecode and machine code are **what** (the target). Bytecode is not a
third timing — it is a portable instruction stream a VM executes, and a JIT can compile it
further.

| Axis | Options |
|---|---|
| **When** (AOT vs JIT) | build time, before the program runs (AOT) · run time, as the program runs (JIT / interpreter) |
| **What** (target) | machine code for one OS/CPU · bytecode for a VM · another source language (transpile) |

Where the common languages sit:

| Language | Actual sequence |
|---|---|
| Rust / Go | AOT → machine code at build time (no interpreter, no JIT) |
| CPython | AOT → bytecode at import, then interpreted (3.13+ has an experimental JIT, off in standard builds) |
| Java / C# | AOT → bytecode at build, then JIT → machine code for hot methods |
| JS in V8 | bytecode (Ignition) at load, then JIT (Maglev / TurboFan) → machine code for hot functions — bytecode *and* JIT, not "JIT only" |
| `node --jitless` | bytecode still generated and executed; machine-code tier never reached |
| `bun build --compile` / `deno compile` | native executable wrapper around runtime + bytecode — still not AOT JS |

### Runtime support: how much "admin work" rides inside the binary

"AOT means no runtime" is too coarse. AOT removes the *external* VM; what remains is runtime support
linked into the binary — and how much of it there is, is a **design choice, not a law of nature**.

| Language | Rides inside the binary | Left to the programmer / OS |
|---|---|---|
| **Go** | goroutine scheduler, GC, timers, network poller, panic handling — batteries included | little; the zero value + built-in tooling do a lot |
| **Rust** | `std`, panic/unwind, `main` shim; libc linked dynamically by default | no GC; no built-in async executor (tokio et al. are libraries); allocator delegated to the system or a chosen allocator |
| **Node / Deno** | *(not in the binary)* | engine + host live outside — the external runtime case |

Both AOT languages still lean on the OS underneath: system calls, libc, virtual memory. "Admin
support" varies with a language's ideology/goals — batteries-included (Go) vs minimal core (Rust) —
and that difference is paid for in binary size and programmer decisions, not in whether AOT works.

### Engine vs host: who decides what

A language is two things wearing one name:

1. **The language itself** — rules for variables, functions, objects, loops, errors. Implement once,
   reuse anywhere.
2. **The world the program touches** — files, clocks, the network, the screen, permissions.
   Different on every OS, and something has to decide whether code may use them.

If you bake (2) into (1), the language runs in one environment only, and every environment needs
its own copy of the whole language. So when a language is meant to be *embedded* — run inside some
other program — the design cuts a line: **the engine implements the language and nothing else; the
host owns the engine and decides what it can reach.** The engine knows numbers, strings, objects,
functions, promises, memory. It has no idea what a file is.

> Image: the **engine is a kitchen; the host is the restaurant.** The kitchen can cook, but the
> restaurant sets the menu, stocks the ingredients, and decides when orders are taken. The same
> kitchen can sit in different restaurants with different menus.

| | Engine | Host |
|---|---|---|
| Owns | language semantics, object model, memory/GC, interpreter/JIT, built-ins (`Array`, `Map`, `Promise`, `JSON`) | which engine is embedded (Node/Deno → V8, Bun → JSC), which APIs exist and where (Node `node:fs`, Deno `Deno.*`, Bun globals, browser `window.*`), event loop, timers, modules, permissions, startup |
| Doesn't know | what a file, a socket, or a clock is | how to parse or run the language |

Proof: Node and Deno embed the same V8 and still differ — startup, permissions, module handling —
because the host builds that surface. Trap to avoid: the host does **not** decide how the engine
is implemented; it picks an engine and wraps its *use*. V8's internals stay V8's business.

#### Compiled languages: "standard library vs OS"

Rust and Go have no embeddable engine, so there is no second program hosting them. But the same
boundary is still there, with different names:

```
your code → standard library / runtime → OS
```

- Rust: your code calls `std::fs::read` (the standard library); `std` calls libc, libc asks the
  OS kernel to open the file. The kernel touches the disk.
- Go: its runtime makes OS calls itself and also carries a scheduler and GC inside the binary.

Here "the host" is the **operating system**. The OS decides what a file is, who may read it, when a
thread runs. The standard library / runtime is the messenger between your code and those OS
services — the same job the JS host does for files and timers, just shipped with the language
instead of as a separate program.

Why the difference? The deployment shape: in Node/Deno the program you launch is the *host* and it
embeds an engine; in Rust/Go the program you launch is *your code* and the stdlib/runtime sits
between it and the OS. Same three layers — language, support layer, OS — only the middle layer's
owner changes.

#### Which languages have the split, and why

| Language | Explicit split? | Why |
|---|---|---|
| **JavaScript** | Yes, strongly | Born in the browser; had to run in many hosts with the same semantics and different permissions. The engine was a reusable component from day one. |
| **Lua** | Yes, by design | Built to be embedded: games, Redis, Nginx host Lua so users can script the host. Tiny VM; the host exposes its own functions (`redis.call`, no file I/O). |
| **Python** | Yes, in practice | CPython has an embedding API; Blender runs Python and exposes `bpy`. An embedder can leave standard-library pieces out. |
| **Java / C#** | Partial | A VM boundary exists (JVM, CLR), but the standard library ships with the platform, so "the host" is mostly the OS. |
| **Rust / Go / C / C++ / Swift** | No | Made to build applications directly on the OS. The program is the top-level thing; support layer is stdlib/runtime, OS underneath. |

Pattern: **languages meant to be embedded split explicitly; languages meant to build applications
don't need to.**

#### What "different environment" means

An engine makes no OS calls, so the same engine can be dropped into many *hosts*, each exposing a
different set of capabilities. The "environment" is the program your language runs inside — not
just the CPU/OS. You port the wrapper, not the language.

| Environment | Host gives JS | Host withholds |
|---|---|---|
| Browser tab | DOM, `fetch` (limited), timers, `localStorage` | no files, no sockets, no process; sandboxed |
| Node server | files, sockets, `fetch`, timers, process | no DOM; near-full OS access |
| Electron app | DOM + files/OS (whatever the app allows) | app-defined |
| Cloudflare Workers | `fetch`, caches, small CPU budget | no files, no raw sockets, limited CPU |
| Game mod layer | game objects, scenes, assets | usually no filesystem/network |

Same pattern elsewhere: Lua in a game (scene API) vs Redis (`redis.call`, no file I/O) vs
OpenResty (HTTP); CPython in Blender (`bpy`) vs a Jupyter kernel vs a server; SQL in SQLite
(embedded) vs Postgres (server).

Trade-off: the host can limit what the engine does (e.g. cit-js host calls bypass the JIT).

#### Self-hosting is not runtime support (common mix-up)

**Self-hosting** = the compiler for language X is written in X (`rustc` in Rust, the Go toolchain
in Go). It needs a seed/stage0 binary to break the chicken-and-egg circle, and it is about the
*compiler*, not the engine or host.

Rust/Go bundling their stdlib/runtime is a **deployment choice**, not self-hosting. They are fast
because they compile to machine code at build time, not because they lack a go-between —
`std`/Go runtime → libc/syscalls → OS is still a layer, and Go's runtime (scheduler + GC) is
bigger than Rust's.

#### Where compiled languages sit

Rust/Go build hosts, not guests: Rust for browsers (Servo, Firefox/Chromium components), game
engines, kernels, embedded; Go for servers/CLI/network — GC and runtime make it rare for
engines/browsers. Two exceptions: Rust runs inside a browser or game engine as WebAssembly (a wasm
VM hosts it — same host/guest pattern one level down), or as a native library via C ABI (linked
functions, not a script layer). Neither makes Rust/Go an embeddable scripting language; that role
stays with Lua/JS/Python.

### Execution strategy map

"Compiled vs interpreted" hides a spectrum. The real question: **at what point is source turned
into something runnable, and what shape is that something?**

| Strategy | What runs | When translation happens | Examples | Cost profile |
|---|---|---|---|---|
| **Tree-walking interpreter** | AST walked node by node | never (parse only) | toy interpreters, early Ruby, bash, config DSLs | simplest; very slow (~10–100× native) |
| **Bytecode VM (pure interpreter)** | Portable bytecode run by a VM loop | load time (or build for `.pyc`) | CPython, Ruby YARV, early Java, Lua, wasm3 | moderate; fast startup, predictable |
| **AOT → bytecode, shipped** | Bytecode + VM/JIT | build time | Java `.class`, .NET CIL, Python `.pyc`, OCaml bytecode | a layer away from machine code |
| **AOT → machine code (native)** | Machine code for one target | build time | Rust, Go, C/C++, Swift, Zig | fastest startup; no warm-up |
| **Tiered / JIT** | Interpreter → baseline → optimizing JIT | continuously at run time | V8 (Ignition/Sparkplug/Maglev/TurboFan), JVM (C1/C2), JSC (LLInt→FTL), .NET (Tier0→Tier1) | slow start, fast steady-state, deopt cliffs |
| **Tracing JIT** | Records hot loops, compiles traces | run time | LuaJIT, PyPy, TraceMonkey | great on loops, awkward on branchy code |
| **Install-time / first-run AOT** | Native code translated once, cached | install or first execution | Android `dex2oat`, Rosetta 2, .NET ReadyToRun | ship one arch, pay translation once on target |
| **Binary translation / emulation** | Foreign machine code rewritten to host code | run time (dynamic) or ahead of time | QEMU TCG, FEX, Box86 | runs a foreign-arch binary; overhead |
| **Transpilation** | Another high-level language, then its runtime | build time | TypeScript→JS, Nim→C, ClojureScript, Gleam→JS/Erlang, `wasm2c` | borrows the target's everything |
| **Self-contained native image** | Native binary bundling runtime + your code/bytecode | build time | GraalVM `native-image`, .NET NativeAOT, `bun build --compile`, `deno compile` | one file; includes runtime weight |
| **Embedded / sandboxed VM in a host** | Host runs your script/IR in-process | varies | Lua in games, SQL engines (interpreter or JIT), eBPF, GPU shader IR | host controls the model |

Two axes keep it straight — **when** (build · install · load · hot loop) and **what** (AST ·
bytecode · another source language · machine code or an IR like LLVM/SPIR-V/Wasm). Orthogonal
choices often blamed on the execution model: memory management (GC vs ownership vs manual),
dynamic vs static typing (how much a JIT can assume), and the host layer.

### Which rows solve multi-arch?

Several rows are really **portability mechanisms** that happen to be execution strategies — the map
mixes two questions: *how does code execute?* (when/what translation) and *how does the same
program reach a different CPU/OS?*

| Row | Multi-arch role |
|---|---|
| Bytecode VM (pure interpreter) | **Portable target**: compile once to bytecode, any platform with a VM runs it |
| AOT → bytecode, shipped | Same — JVM `.class`, .NET CIL, Python `.pyc` |
| Tiered / tracing JIT | Same — portable bytecode in, JIT produces that arch's machine code |
| Embedded VM in a host | Same, if the host exists on each platform |
| Transpilation | **Portable target by proxy** — emit another language (JS, C, Wasm) whose toolchain already handles every arch |
| Install-time / first-run AOT | **Translate a foreign binary** on the target once (Rosetta 2, `dex2oat`) |
| Binary translation / emulation | **Translate a foreign binary** at run time (QEMU, FEX, Box86) |
| AOT → machine code | **Not portable** — one binary per target |
| Self-contained native image | **Not portable** — one file *per* target (the "single file" illusion) |
| Tree-walking interpreter | Portable in principle (interpreter per platform), but nobody ships it — a simplicity choice, not a portability one |

Missing from the map: the **fat / universal binary** (Apple Universal 2). It solves multi-arch by
*packaging* — several per-arch machine-code slices in one file, OS picks at load. A distribution
trick, not an execution model.

So there are four portability answers:

1. **Ship a portable target** (bytecode / Wasm / another source language) — VM or transpiler per platform does the arch work.
2. **Ship one file with N compiled slices** (fat binary) — OS picks the slice.
3. **Ship one arch's binary and translate it** on the target (install-time or run-time translation).
4. **Ship source and build on target** (Go modules, Rust crates, Linux distros building from source).

## 2. Glossary

*(fill in as terms come up — define once, precisely)*

- **Engine** — JIT/interpreter + object model + GC for a language (V8, JavaScriptCore, SpiderMonkey).
- **AST (abstract syntax tree)** — the parsed program as a tree of nodes; syntax noise (punctuation, parens) is gone, meaning is kept: `1 + 2 * 3` → `Add(1, Mul(2, 3))`. A tree-walking interpreter executes this tree; a compiler lowers it to IR, then bytecode or machine code. Not machine code, not bytecode.
  - *In plain words:* sentence diagramming for code — the outline of how the pieces fit, stripped of punctuation and whitespace.
- **IR (intermediate representation)** — a compiler's internal, lower-level-than-AST form (e.g. SSA, LLVM IR, Wasm); the usual bridge between front end and back end.
  - *In plain words:* the compiler's scratch paper — halfway between human-readable code and machine code, where optimizations happen. Example: `x = a + b * 2` → `t = b * 2; x = a + t`.
- **Host / runtime** — the layer that adds platform APIs and an event loop around an engine (Node, Deno, Bun, our mini-host).
- **AOT** — translation happens at build time, before the program runs; in practice to machine code (Go, Rust). "Ahead-of-time" is about *when*, not about the target.
- **Bytecode / interpreter** — pre-lowered instruction stream executed step by step by a VM; a *target*, not a timing (CPython at import, V8's Ignition at load).
  - *In plain words:* what runs is the interpreter itself (ordinary compiled software in the same process), reading your bytecode as data one instruction at a time. Two flavours: tree-walker (reads AST directly, no bytecode) vs bytecode VM (compiles to bytecode, then loops).
- **JIT** — translation happens at run time, per function, guided by profiling / warm-up; compiles bytecode (or IR) down to machine code.
- **Ignition** — V8's bytecode interpreter.
- **Deopt (deoptimization)** — a JIT abandons optimized machine code when an assumption from profiling breaks (e.g. an argument that was always a number becomes a string) and falls back to bytecode/interpreter, reconstructing the state. The code may re-optimize later with wider assumptions; a deopt is why one cold call on a hot path can show a sudden slowdown.
  - *In plain words:* the JIT took a shortcut based on what it had seen, reality changed, so it throws the shortcut away and goes back to the slow safe path — like a cashier who assumes everything is £1, then has to start scanning prices again when a £5 item shows up.
- **Kernel (benchmark kernel)** — the shared hot workload you repeat and time to compare implementations (here naive `fib(35)`, same code in every language). From numerical computing's "inner routine". Not an OS kernel, not a compiler kernel language. "Workload" is a fine synonym.
- **Self-hosting** — the compiler for language X is written in X, so it compiles its own source. Needs a seed (stage0) binary from somewhere to break the circle; then each new build compiles itself. Proves the language can express a real program; costs bootstrap trust (a prebuilt blob) and reproducibility work.
  - *In plain words:* the compiler is written in the language it compiles (Rust in Rust, Blood in Blood) — like a dictionary written using the language it defines. You need a starter binary to break the egg-and-chicken circle.
- **JITless** — V8 with JIT disabled (`--jitless`); same JS, no optimized tiers.
- **Startup cost** — time to get from process spawn to first useful work; distinct from steady-state throughput.
- **Event loop** — host-owned loop: drain microtasks, then pick due macrotasks (timers, I/O, events) in time order, repeat until nothing is pending. The engine has no clock or scheduler.
- **Microtask (job)** — Promise reactions, `await` continuations, `queueMicrotask`; defined by ECMAScript. The engine supplies the job queue (Boa: `Context::run_jobs()`); the host drains it to completion right after the current task (when the stack is empty), before the next timer/I/O task.
- **Macrotask (task)** — timer callbacks, I/O readiness, events; host-provided. Queued and run when due/ready, one at a time, with microtask draining between them.
- **Ordering proof** — `setTimeout(f, 0); Promise.resolve().then(g); h();` → `h`, `g`, `f`. Same rule inside every task: promises queued in a timer callback drain before the next timer.

## 3. Q&A log

Newest at the bottom. One entry per durable question.

*(template)*
```
### YYYY-MM-DD — <question>
**Short answer:**
**Why it matters:**
**Evidence / pointer:**
```

### 2026-12-27 — Does *when* compilation happens determine AOT vs JIT? Are Rust/Go AOT and JS mostly JIT?
**Short answer:** Yes for the first question — AOT = build time, JIT = run time. Rust and Go are AOT
(no interpreter, no JIT). JS is better called **hybrid than "mostly JIT"**: V8 compiles to Ignition
bytecode at load (never skipped, even with `--jitless`), then JITs hot functions to machine code.
So it does bytecode *and* JIT — no AOT step in the Rust/Go sense.
**Why it matters:** Keeps "compiled" (a step happened), "when" (AOT/JIT), and "what" (bytecode vs
machine code) separate. Explains step 3: `--jitless` still runs compiled bytecode, just without the
machine-code tier. Also stops `bun build --compile` / `deno compile` being read as AOT JS (step 7).
**Evidence / pointer:** §1 "Two axes: when vs what"; `node --print-bytecode` (step 6), `node --jitless` (step 3).

### 2026-12-27 — Do AOT languages like Rust/Go need a runtime? Is the binary tied to one OS/CPU?
**Short answer:** No *external* runtime is needed — that is the AOT payoff (no VM/interpreter to
install, no startup or JIT warm-up). But "runtime" has two meanings: Rust links `std` + libc
(OS syscalls for I/O, memory, threads) dynamically by default; Go **statically links its own runtime**
(goroutine scheduler, GC, timers, network poller, panic/unwind) into every binary. Each binary
targets one OS + CPU ABI (target triple); a different OS or CPU needs a rebuild
(cross-compile: `GOOS`/`GOARCH`, `rustc --target`).
**Why it matters:** Explains step 2 (fast, flat startup — no interpreter/JIT warm-up) and step 1
(Go binaries are bigger because they carry their runtime; Rust is slimmer, libc dynamic by default).
Go has a *language runtime* inside the binary but is still not a *host* in the Node/Deno sense —
that is the §1 distinction.
**Evidence / pointer:** §1 "Runtime support: how much admin work rides inside the binary"; step 2 and step 7 results.

### 2026-12-27 — Why can't one compiled artifact run on multiple architectures?
**Short answer:** Machine code is specific to one CPU instruction set and one OS ABI — instruction
encoding, registers, calling conventions, word size, endianness, syscall interface, executable
format and page size all differ. So "works on many architectures" is always one of: (a) a **fat /
universal binary** (one file holding several compiled slices, e.g. Apple Universal 2 with x86_64 +
arm64 — still N compilations); (b) portable **bytecode/IR + per-platform runtime** (JVM, .NET CIL,
WebAssembly, Python bytecode) — compile once, VM/JIT does the arch-specific part; (c) **AOT
translation at install/first run** (Rosetta 2, Android `dex2oat`, .NET ReadyToRun); (d) ship source,
build on target. Within one arch family only, CPU-feature dispatch (baseline vs AVX2) selects at
runtime.
**Why it matters:** Single-file executables from `bun build --compile` / `deno compile` / Go / Rust
are still one target per file — "single file" ≠ "universal". Cross-compiling is per target (step 7).
**Evidence / pointer:** §1 "Two axes: when vs what" (target triple row); step 7 results.

### 2026-12-27 — Is binary translation (Rosetta-style) effective when we have the source? Why isn't it the default for multi-arch?
**Short answer:** Mostly the wrong problem when source exists: rebuilding with the target compiler gives
native code, no translation layer, no per-run overhead — answer #4 (build on target) or #1 (portable
target) beats answer #3 (translate a foreign binary). Translation stays useful where you *can't*
rebuild: closed-source or abandoned apps, precompiled third-party libraries you must run inside a
migration, or as a stopgap while porting. Rosetta 2 is a platform-owner tool for a transition
window: macOS-only, same OS ABI only, no AVX, extra memory fences for x86 ordering on ARM, no
kernel extensions; Apple keeps it fully through macOS 27 and limits it from macOS 28 to a subset
for old games.
**Why it matters:** Keeps portability answers separate. Translation is a bridge (owned by the OS
vendor, time-boxed), not a shipping strategy; if you have source, compile for each target or ship
a portable bytecode/IR target.
**Evidence / pointer:** §1 "Which rows solve multi-arch?"; §1 execution strategy map.

### 2026-12-27 — Can a JS engine be written entirely in Rust? What about the JIT, and why embed Boa?
**Short answer:** Yes — pure-Rust engines exist (Boa ~95.6% test262; Nova ~80%; quickjs-pure;
plus the Ladybird browser's LibJS runtime moved to Rust in Oct 2026). What's hard in Rust is
**JIT + GC**: cyclic object graphs fight ownership (engines use `unsafe`/handle-based `boa_gc`,
or Nova's borrow-checker `GcScope` trick), and a JIT needs executable memory, code patching, stack
walking, deopt — all `unsafe`. Boa ships **no JIT** (3–4× slower than V8 on Octane) — only
third-party Cranelift prototypes exist (rubys' Boa fork: 109/196 opcodes, ~10× interpreter on tight
loops; `cit-js`; `just-engine`); Ladybird's LibJS JIT is the first serious Rust+JIT browser engine
(Oct 2026, young).

**"Rust host + Cranelift JIT":** the runtime layer (event loop, timers, I/O) written in Rust,
the engine in Rust, and hot functions compiled to machine code at runtime by **Cranelift** (the
Rust-native compiler backend from the Bytecode Alliance, used by Wasmtime) — interpret cold, JIT
hot, fall back on deopt. My earlier "nobody has shipped" was too strong: no *mature* pure-Rust
engine ships a JIT, but Boa forks and Ladybird do now have working JITs.

**Why Boa is picked for embedding / security / startup:**
- *Embedding:* Boa is an ordinary Rust crate — `Context`, `NativeFunction`, `Class` trait — no C++
  toolchain, no FFI over C++ (unlike `v8`/`mozjs` bindings), compiles to wasm too.
- *Security:* engine code is memory-safe Rust (fewer parser/GC memory bugs); no JIT means no
  executable memory (W^X) and no JIT-spraying attack surface; small and auditable; `RuntimeLimits`
  bound loops/recursion. Still not a sandbox by itself — use process/OS isolation.
- *Startup/memory:* no JIT warm-up, no large C++ engine init; small binary and low per-realm
  footprint — good for CLI, edge, embedded, serverless (V8's snapshot makes its own startup fast
  — the trade is 3–4× slower steady state).

**Evidence / pointer:** Southstar Rust port notes (Oct 2026); Boa discussion #4487; cit-js crate;
Ladybird Oct 2026 post.

### 2026-12-28 — Why is Boa (pure-Rust engine) so slow on our kernels?
**Short answer:** It is a generic interpreter with no JIT and no type specialization, so every
bytecode opcode and every JS call pays full dynamic overhead. `fib(35)` is ~30M calls — Boa does
full call semantics per call (callee lookup, frame/environment, argument binding, `this`, register
push/pop, boxed result) with a generic dispatch loop; nothing inlines or specializes numbers.
`sieve(5M)` pays per-element typed-array access + conversions + bounds checks + partial inline
caches. CPython 3.14 is faster (1.035 s vs 3.803 s fib; 0.567 vs 1.637 s sieve) thanks to its
adaptive specializing interpreter, fast C calling protocol and C `bytearray`; V8's Ignition
(`--jitless`) is ~4–6× faster than Boa, and TurboFan far more. Rust safety abstractions (`JsValue`
copies, `JsResult` checks, bounds checks) add constant cost; GC is not the issue here. Boa 0.22 is
an experimental conformance-first engine — NaN-boxing and ICs are recent, no optimizing tiers.
**Why it matters:** it is the baseline Project C's Cranelift JIT tier must beat; prototype evidence
(~10× on tight numeric loops) says a restricted numeric JIT can help a lot, but full V8/JSC parity
needs years of inline caches, fast calls, multi-tier JIT and deopt.
**Evidence / pointer:** `results.md` Project C step 0 (Boa 3.803 s / 1.637 s, 4.9 ms startup);
§4 Findings #9.

### 2026-12-29 — How do runtimes add new APIs (readFile, fetch, Bun.serve) — and could a browser expose first-class AI the same way?
**Short answer:** Yes — same mechanism: the host registers native functions/objects on the JS engine's
global (or a namespace) via the embedding API. V8 `FunctionTemplate`, JSC C API, Boa
`NativeFunction` are all the same move. Our Project C step 1 is the miniature: `js_log` +
`js_read_file` registered as `console.log` and `readFile`; the engine has no idea what a file is.
**Language built-ins vs host APIs:** `Array`/`Map`/`Promise`/`JSON` come from the engine (spec);
`fs`, `fetch`, timers, `console` come from the host. Node puts most in modules (`node:fs`),
Deno/Bun on globals/namespaces (`Deno.readTextFile`, `Bun.file`, `Bun.serve`), browsers on globals
(`window.*`) — packaging choice, same boundary.
**Browser with first-class AI:** the host can expose e.g. `window.ai.languageModel.create()` with
streams/events; the host owns keys/auth/quota/permissions/caching and Promise/event-loop plumbing.
Vendor precedents exist (Chrome built-in AI Prompt API with Gemini Nano, Edge built-in AI);
WebGPU + WebLLM/Transformers.js is the library path. Implementations: remote LLM behind the
host API, or a local model runtime in the host. "First-class" = standardized API shape,
permission/consent, quota/cost controls, streaming (`ReadableStream`), model lifecycle, sandbox and
prompt-injection safety — not just a wrapper.
**Why it matters:** it's the same engine/host boundary Project C step 1 is teaching, scaled up —
the engine barely changes; all the design is in the host surface.
**Evidence / pointer:** step-1 chunks 1–2 (`js_log`, `js_read_file`); `results.md`; §1 Runtime/host.

### 2026-12-29 — Does the JS engine support async itself, or is async a host thing? Where do Promises vs setTimeout live?
**Short answer:** Split. The **engine** implements `Promise`, `async`/`await`, and the microtask/job
queue per ECMAScript (Boa exposes `Context::run_jobs()`). The **host** supplies timers, I/O, events
(`setTimeout` just queues `{due, callback}` and returns) and the **event loop** that decides when to
drain microtasks and which macrotask runs next. The engine has no clock or scheduler.
**Two priorities in one loop:** microtasks (Promise `.then`, `await` continuations,
`queueMicrotask`) run immediately after the current task, drained to completion before the next
macrotask; macrotasks (timers, I/O) wait for due/ready. So `setTimeout(f,0);
Promise.resolve().then(g); h()` prints `h, g, f` — even a 0 ms timer is after a promise. Same rule
inside every timer callback.
**Why it matters:** explains where the host boundary sits for async — the `setTimeout` chunk is
pure host; the Promise chunk is engine machinery + host-driven `run_jobs()`. Our host's
`run_event_loop` does `run_jobs()` → earliest due timer → repeat; real hosts also keep the loop
alive for I/O.
**Evidence / pointer:** step-1 chunk 3 (`js_set_timeout`, `run_event_loop` in
`scratch/pure-rust-host/src/main.rs`); ECMAScript jobs vs host timers (WHATWG HTML / Node loop).

## 4. Experiment notes

Links and what we learned running the plan's steps (details in [results.md](./results.md)).

### Benchmark kernel choice — why naive `fib(35)`?

- **CPU-bound and pure** — arithmetic + function calls only; no files, network, randomness or
  allocation, so the clock measures CPU/interpreter/JIT work, not I/O noise.
- **Deterministic** — every language prints the same `9227465`, a built-in correctness check.
- **Recursion stresses what a JIT optimizes** — every call exercises call overhead, type feedback,
  inline caches and the optimizer's ability to compile/inline a recursive function. That is why
  `node --jitless` vs Node shows a big gap (7.4×); a plain loop would show a smaller, less
  informative difference.
- **Sized for the harness** — `fib(35)` ≈ 1 s in CPython (slowest target), so a run takes seconds;
  bigger (`fib(40)`) blows up exponentially. Compute dominates startup for native binaries, but
  Node's 0.122 s still includes ~40 ms engine startup (step 2 separates it).
- **Fairness** — ~10 lines of the same algorithm per language, no library tricks.
- **Limits** — call-heavy, no-memory workload. It does *not* test memory-bound work (prime sieve)
  or floating point (n-body); treat it as a first canary, not a universal language ranking.

- Step 1 — cross-target kernel timing: done 2026-12-28 (re-run with Bun/Deno), naive `fib(35)` — Rust 0.032 s, Go 0.037 s, Bun 0.059 s, Deno 0.116 s, Node 0.124 s, CPython 1.035 s (PyPy missing). See [results.md](./results.md).
- Step 2 — hello-world startup: done 2026-12-28 — Rust 3.59 ms, Go 4.50 ms, Bun 10.97 ms, Deno 17.89 ms, CPython 25.03 ms, Node 34.31 ms, `node --jitless` 38.86 ms. Subtracting startup: Bun compute ≈ 48 ms, Node ≈ 90 ms, Deno ≈ 98 ms, CPython ≈ 1010 ms, Rust ≈ 28 ms, Go ≈ 32 ms. See [results.md](./results.md).
- Step 3 — `node --jitless` vs normal Node: done 2026-12-28 — Node 0.122 s vs `--jitless` 0.907 s (JIT ~7.4× on this kernel; jitless ≈ CPython's 1.022 s).
- Step 4 — `--trace-opt --trace-deopt`: partial — captured in the step 5 trace (`add` Maglev deopt, `run` TurboFan OSR).
- Step 5 — intentional deopt: done 2026-12-28 — one off-path string call deopts `add` (0.04 ms) but phase2/phase1 ≈ 0.99 (no lasting slowdown; hot loop's code not invalidated). See [results.md](./results.md) + `scratch/bench/deopt-trace.txt`.
- Step 6 — `--print-bytecode`: done 2026-12-28 — `fib` is 42 bytes of Ignition bytecode (register VM: `LdaSmi`, `TestLessThan`, `JumpIfFalse`, `SubSmi`, `CallUndefinedReceiver1`, `Add`, `Return`); recursive call not inlined — that's left to JIT. Listing in [traces/step6-fib-bytecode.txt](./traces/step6-fib-bytecode.txt).
- Step 7 — `bun build --compile` / `deno compile` vs Go binary: done 2026-12-28 — Go 2.3 MB; Bun single-file 83 MB; Deno single-file 68 MB; Node needs runtime installed. All three binaries print `9227465`; single file ≠ AOT (runtime bundled inside, 30×+ larger than Go).
- Project B — mini Rust+V8 host: *(not yet)*
- Project C step 0 — Boa spike (pure-Rust host, `scratch/pure-rust-host/`): done 2026-12-28 — `boa_engine 0.22.0`, `console.log` via `NativeFunction`; startup 4.9 ms (near native), fib(35) 3.803 s, sieve 5M 1.637 s (outputs correct); binary 8.7 MB. See [results.md](./results.md).
- Project C step 3 — JIT path decision: done 2026-12-28 — **take `cit-js`**. cit-js fib(35) 0.1475 s (25.8× vs plain Boa, Tier-1 native, no fallback); sieve 5M falls back (1.69 s ≈ Boa; loop-init n=1000 JITs, n=5M falls back). rubys/boa cranelift-jit fork: no win (fib 5.57 s slower than Boa, sieve ≈ Boa). See [step3-jit-decision.md](./step3-jit-decision.md).
- Project C step 4 — cit-js wired into `scratch/pure-rust-host/`: done 2026-12-29 — fib(35) **0.1875 s** (20.3× vs Boa), sieve 5M single **0.9259 s** (1.77×, incl. Tier-1 compile), warm ×6 → **≈ 39.4 ms/call** (42× Boa, Tier-2); startup 5.7 ms; binary 14 MB; stats native, fallbacks=0. See [results.md](./results.md) + [cit-js-jit-limits.md](./cit-js-jit-limits.md).
- Project C step 1 — host features: done 2026-12-29 — `console.log`, `readFile`, `setTimeout` + `run_event_loop` (`run_jobs` → earliest timer), Promises/async verified, ES modules (`SimpleModuleLoader` + `Module::parse`/`load_link_evaluate`), `eval`/`module` CLI modes. fib 0.1423 s (~26.7× Boa), sieve steady ≈ 31.2 ms/call; timer50 = 61.5 ms; module 5.1 ms; binary 15 MB. **Findings: host-calling scripts fall back to interpreter (`fallbacks=1`); module path bypasses cit-js JIT.** See [results.md](./results.md).
- Extra kernel — prime sieve (n=5,000,000, cross-check): done 2026-12-28 — Rust 0.011 s, Go 0.015 s, Bun 0.025 s, Deno 0.042 s, Node 0.052 s, `node --jitless` 0.286 s, CPython 0.567 s (all output 348513). See [results.md](./results.md).

### Kernel 1 vs kernel 2 — what each stresses

`fib(35)` and `sieve(5,000,000)` are deliberately opposite halves of a program.

| | **fib(35)** (kernel 1) | **sieve, n = 5M** (kernel 2) |
|---|---|---|
| Shape | Deep **recursion**, two calls per step | **Loops** only — no recursion, no real calls |
| Work | Tens of millions of function calls, pure arithmetic | ~25M array reads/writes + branches over a 5 MB byte array |
| Memory | Almost none (numbers only) | **Memory-bound**: allocate and fill a 5M-element array |
| Stresses | Call overhead, stack frames, type feedback, inlining/specialization | Loop optimization, array element access, bounds checks, cache/memory bandwidth |
| JIT win | Huge — every cold call pays interpreter dispatch (7.4× total) | Still big but different: 5.5× total, ~13× compute |
| Startup share | Node: 34 of 124 ms (~28%) | Node: 34 of 52 ms (~65%) — startup dominates |

What the contrast exposed:

- **Bun's ~2× lead was kernel-specific** — ~1.3× Node compute on sieve (JSC likes call-heavy recursion).
- **Native vs JS compute lead narrows** — ~3.2× on fib → ~2.5× on sieve.
- **CPython does relatively worse on loops/arrays** — ~30× slower than Node compute on sieve vs ~11× on fib.
- **Deno stays Node-like on compute in both** — confirms its advantage is host startup, not engine speed.
- **Native binaries barely care** — Rust 11 ms / Go 15 ms on sieve; same order as fib.

One-line summary: **fib tests the cost of function calls; sieve tests the cost of loops and arrays.**
Still untested: floating point + allocations (n-body), object/property-heavy JS (hidden classes, ICs).

### Findings so far (distilled, 2026-12-28)

Naive `fib(35)` and sieve (n = 5,000,000), Apple M1 Pro; raw numbers in [results.md](./results.md).

1. **JIT vs interpreter is the big lever on call-heavy numeric code.** Node 0.122 s vs
   `node --jitless` 0.907 s (~7.4×); subtract startup and the compute gap vs CPython is ~11×
   (Node ≈ 88 ms vs CPython ≈ 998 ms).
2. **Startup is a separate, real cost.** Native binaries 4–5 ms, CPython ~24 ms, Node ~34 ms —
   Node startup was ~28% of its fib time. Subtract it before comparing compute.
3. **`--jitless` ≈ CPython.** 0.907 s vs 1.022 s — without the JIT, V8 is interpreter-class here.
4. **JIT init is cheap.** `--jitless` startup 36.9 ms vs 34.0 ms → the JIT costs ~3 ms to bring up;
   its gain is in execution, not startup.
5. **The bytecode tier does no cleverness.** `fib` is 42 bytes of Ignition bytecode; recursion stays
   a `CallUndefinedReceiver1`; inlining/optimizing is the JIT's job.
6. **A single off-path deopt is cheap and local.** `add("x", 1)` deopts `add` (Maglev, "not a
   Number or Oddball") for ~0.04 ms; the hot loop stayed fast (phase2/phase1 ≈ 0.99) because
   `run`'s TurboFan OSR code was untouched. A visible deopt cliff needs the bad type at the hot
   call site, or repeated deopt/reopt.
7. **Host choice matters inside the JS family too — but kernel-specific.** On fib(35): Bun 0.059 s
   and ~11 ms startup vs Deno 0.116 s / ~18 ms vs Node 0.124 s / ~34 ms — Bun (JSC) is ~2× faster
   than Node on both, Deno's Rust host halves Node's startup but compute matches Node. On the
   memory/loop sieve: Bun ≈ 1.3× Node compute (total ~2× via startup), Deno slightly slower
   compute than Node, native (Rust/Go) ~2.5× Node compute vs ~3.2× on fib. And single-file JS
   executables (`bun build --compile` 83 MB, `deno compile` 68 MB) are 30×+ bigger than a Go
   binary (2.3 MB) — they bundle the engine + host; single file ≠ AOT (step 7).
8. **Second kernel (sieve) narrows the story.** JIT still wins big over `--jitless` (total ~5.5×;
   Node's total is now startup-dominated: ~34 ms of 52 ms); Bun's ~2× compute lead on `fib` was
   kernel-specific, and native-vs-JS lead narrows to ~2.5× compute. Always check one call-heavy
   and one memory/loop kernel before generalizing.
9. **Pure-Rust engine = small, fast-starting, slow-computing (Boa 0.22).** Startup 4.9 ms (near
   Rust/Go), binary 8.7 MB, but fib(35) 3.803 s and sieve 5M 1.637 s — 3.7× / 2.9× slower than
   CPython, ~31× slower than Node. Embedded engine solves startup; **execution speed is the hard
   part**, and that is what a Cranelift JIT tier (Project C step 4) must beat.
10. **JIT is a 25.8× lever when it engages — but coverage is the catch.** `cit-js` took fib(35)
    from 3.803 s to 0.1475 s (Tier-1 native, no fallback; close to Node's 0.124 s), yet declined
    sieve 5M (`fallbacks=1`, time = plain Boa; loop-init n=1000 JITs, n=5M falls back — likely a
    size/runtime guard). `rubys`' Boa Cranelift fork gave no win on our kernels (fib 5.57 s).
    Path chosen: cit-js for step 4; first task = lift the sieve fallback. **Diagnosis (step 4
    start):** cutoff is exact at typed-array length 16,384 (`new TypedArray(len)` capped by
    `MAX_NEW_ARRAY_LEN` in cit-js; larger lengths force a bailout to Boa); `.fill()` is unsupported
    at any size; a segmented-sieve workaround was blocked at compile time by a float used as
    `new Uint8Array(length)` — fixed with `(Math.sqrt(n) | 0) + 1`. With that, segmented sieve JITs:
    Tier-1 compile+run 0.926 s first call, steady Tier-2 ≈ **38.5 ms/call** (≈42× Boa, ≈ Node 52 ms).
    Rules for cit-js-friendly JS: no `.fill()`, i32 lengths (`| 0`), arrays ≤16,384 (segment).
    Limits + proper-fix scope: [cit-js-jit-limits.md](./cit-js-jit-limits.md).
11. **Host boundary limits JIT coverage — and modules bypass it.** Any script calling a host
    `NativeFunction` (`console.log`, `readFile`, `setTimeout`) is declined by cit-js and runs on the
    Boa interpreter (`fallbacks=1`); pure numeric kernels stay native. Module loading via
    `Module::parse`/`load_link_evaluate` also runs Boa-only (no cit-js JIT path). Host surface and
    JIT coverage are separate layers.
12. **Caveats:** two kernels (both small/unoptimized loops), one machine, PyPy not measured yet;
    step 4 trace is partial; JIT candidate numbers use different Boa versions (cit-js 0.22, rubys ~1.0.0-dev).

## 5. Misconceptions corrected

- *(fill in — e.g. "Deno/Bun are AOT JS" — with the one-line correction)*
- "JavaScript is a JIT language" — V8 always emits bytecode first (Ignition); the JIT is a second tier on top, not the whole story.
- "Bytecode means interpreted, machine code means compiled" — bytecode is a compilation target too; V8 compiles JS to bytecode at load.
- "AOT means no runtime at all" — Go ships a full runtime (scheduler, GC) inside each binary; Rust links std/libc and calls OS syscalls.
- "One compiled artifact can target several CPU architectures" — a universal binary is a container of per-arch compiled slices, not one machine-code program.
- "Deopt always means a sudden slowdown" — one off-path deopt cost ~0.04 ms with no lasting effect on the hot loop (step 5); the cliff needs the bad type at the hot call site or repeated deopt.
- "Turn off the JIT and you still get V8-level speed" — `node --jitless` is 7.4× slower on `fib` and ≈ CPython (steps 1, 3); bytecode alone is interpreter speed.
- "Bytecode is why JS is fast" — the gain comes from the JIT compiling that bytecode to machine code (step 6 + step 3).
- "A single-file executable means AOT native" — `bun build --compile` (83 MB) and `deno compile` (68 MB) bundle the engine + host + your JS; the Go binary is 2.3 MB of native code (step 7).
- "A Rust JS engine will be fast" — Boa 0.22 (pure Rust, no JIT) is 3.7× slower than CPython and ~31× slower than Node on fib(35), while starting in 4.9 ms (Project C step 0).

## 6. Open questions

- Which kernel fits best for the benchmark (naive `fib(40)`, prime sieve, n-body)? Pick before step 1.
- How much does JIT warm-up close the gap for short vs long runs?
- Does `--jitless` change constant factors or just asymptotic hot-loop speed?
- What exactly does Ignition run before/after optimization?
- Where is the line between "engine" and "host" when debugging a stack trace?

## 7. Success criteria

- [ ] Explain in one paragraph why Bun/Deno are not "AOT JS"
- [ ] At least one table: wall time + binary/artifact size across targets ([results.md](./results.md))
- [x] A host that can eval a string and print via a Rust-backed `console.log` — done in the step-0 Boa spike (registered via `NativeFunction`); the step-4 cit-js host returns result strings instead.
- [ ] Optional: one intentional deopt captured in a trace snippet under `notes/traces/`
- [x] Optional/ambitious: one hot numeric function in our Boa host measured before/after a Cranelift tier — Boa 3.803 s → cit-js 0.1875 s (fib), sieve 1.637 s → 39.4 ms warm (Tier-2), stats show tier1/tier2 (step 4).

## 8. Plain-language explainers

Long forms of the one-line *In plain words* notes in §2, kept here so they can be reread.

### AST — the parser's outline of your program

When the computer reads your code, it first checks the spelling and turns the flat text into a
**tree** that shows how the pieces fit together. That tree is the AST (abstract syntax tree).

Think of diagramming a sentence: "The cat sat on the mat" → subject = cat, verb = sat, place = mat.
The diagram throws away punctuation and spacing (that's the "abstract" part) and keeps only the
structure. For code, `1 + 2 * 3` becomes:

```
Add
├── 1
└── Mul
    ├── 2
    └── 3
```

It's not runnable yet — it's the program's shape. Some simple interpreters just walk this tree:
"an Add node? walk both children, add the results."

### IR — the middle form between readable code and machine code

IR = **intermediate representation**. It's the compiler's working form, halfway between your
source code and machine code.

Code you write is easy for humans, machine code is easy for the CPU, and neither is a good place
to do optimizations. So a compiler translates your AST into IR first — a stripped-down,
step-by-step form. For example, `x = a + b * 2` might become:

```
t = b * 2
x = a + t
```

Now the compiler can simplify (constant folding, removing dead code, reordering) before producing
the final bytecode or machine code. You never see the IR; it's the compiler's scratch paper.

### Deopt — the JIT undoing a shortcut it took

A JIT watches how your code behaves, then writes a **fast version based on what it saw**. E.g.
"this function has always been called with numbers, so I'll skip all the type checks and just add
them directly."

If reality changes — a string arrives instead of a number — that fast version is now wrong. So the
JIT **deopts**: it throws the fast code away, switches back to the slow safe interpreter, gets the
answer the slow way, and may later write a new fast version that handles both numbers and strings.

Like a cashier who knows "everything's £1 today" and stops scanning prices — until a £5 item
arrives, then has to go back to scanning everything one by one.

### Self-hosting — the compiler is written in the language it compiles

Blood's compiler is written in Blood. Rust's compiler is written in Rust. Go's compiler is written
in Go.

It's like a dictionary written using the language it defines. The tricky part is starting: you
need an already-working compiler to translate the first version. That starter is called a **seed**
(stage0) — usually a prebuilt binary you download; it compiles the compiler's source, and that
result compiles it again. Self-hosting proves the language is good enough to build a serious
program.

### What "interpreted language" actually means

Your intuition is right, with three small corrections:

1. **What runs is the interpreter/VM, not your program directly.** The interpreter itself is ordinary
   compiled software (CPython is a C program; Node is C++). The CPU runs the *interpreter's* machine
   code. Your program is just **data** to it — a list of instructions the interpreter reads one by
   one: "load this value, add these two, store the result." That's the main slowdown: every
   instruction costs an extra round of fetch-read-dispatch by the interpreter loop.
2. **It's not necessarily bytecode.** Two flavours: **tree-walker** (reads the AST directly, no
   bytecode at all — simple, very slow) and **bytecode VM** (first compiles to a small, portable
   instruction set, then the VM loop executes that — CPython, Ruby, Lua, Java's first pass).
3. **It's not "another process."** The VM is just more code inside the same process — V8 when you
   run `node`, CPython when you run `python`. No separate process is involved. (It looks like one
   only because the `node` binary is mostly V8.)

Put simply:

- **Compiled (AOT)**: source is translated once into machine code → CPU runs it directly.
- **Interpreted**: source is turned into an AST or bytecode → a running program (interpreter/VM)
  reads that and performs each step using its own machine code.
- **JIT**: starts interpreted, then the VM translates the hot parts into machine code and runs those
  directly — best of both, with warm-up and deopt as the price.
