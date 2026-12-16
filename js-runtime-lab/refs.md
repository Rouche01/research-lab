# refs

Informal sources. Full citation only if something graduates to a paper.

## From the originating chat

- Deno blog: “Roll your own JavaScript runtime” (path for project B after raw `v8`).
- Engines: V8 (Chrome/Node/Deno), JavaScriptCore (Safari/Bun), SpiderMonkey (Firefox).
- Hosts: Node (C++ + libuv + V8), Deno (Rust + V8), Bun (Zig + JavaScriptCore).

## To pull when implementing

- `v8` / `rusty_v8` crate docs; `deno_core` if switching off raw V8.
- Node flags: `--jitless`, `--trace-opt`, `--trace-deopt`, `--print-bytecode`.
- `hyperfine` for wall-clock comparisons.
