# log

## 2026-12-30

- Thread started out of a conversation in [js-runtime-lab](../js-runtime-lab) about the engine vs host split.
- Seed ideas carried in: the standard library is a host-like layer bound into the language, but a library is not a host; for Rust the OS is the host (`std::fs::read` → libc → kernel), and Go's runtime is closer to a mini-host (scheduler, GC, netpoller, direct syscalls).
- Self-hosting ≠ runtime support: self-hosting is the compiler written in the language (stage0 seed); bundling std/runtime is a deployment choice.
- No-OS targets shift the host: wasm → browser's wasm engine; bare-metal Rust → the microcontroller.
- Next: pick a first probe — strace a file read in Rust and Go.
