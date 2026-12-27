# log

## 2026-12-16

- Thread opened from Claude chat extract (Go/Rust/PHP/JS → AOT vs JIT vs host runtimes; Deno/Bun clarified as engine wrappers).
- Captured two pet projects in [plan.md](./plan.md): cross-runtime benchmark ladder; mini Rust+V8 host.
- Next: small path of project A (same kernel + `hyperfine` + `--jitless` + intentional deopt), or B steps 1–2 if Rust itch is stronger.

## 2026-12-27

- Set up study workflow: [notes/study-guide.md](./notes/study-guide.md) (concepts, Q&A log, glossary, checklists), [notes/results.md](./notes/results.md) (measurement tables), `notes/traces/` for saved trace snippets.
- Environment noted in results.md: Go 1.27.4, rustc 1.99.1, Node v24.22.1, Python 3.14.5; missing hyperfine, bun, deno, pypy3.
- Next: start small path (steps 1 / 3 / 5) — pick kernel, install hyperfine if step 1 starts first.
