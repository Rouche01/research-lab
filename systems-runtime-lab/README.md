# systems-runtime-lab

Hands-on lab: what sits below Rust and Go — standard library, runtime, libc, syscalls, and the OS boundary.

## Status

active

## Core question / thesis

Where does the standard library end and the OS begin in Rust and Go? What does `std` do versus libc versus raw syscalls, and what support code does each runtime carry into the binary?

## Scope

- **Rust**: `std` as a thin wrapper → libc → kernel; static musl builds; `no_std`; wasm targets where the host is the browser's wasm engine; bare metal.
- **Go**: runtime as a small host of its own — goroutine scheduler, GC, network poller, direct syscalls; what every binary carries.
- **Instruments**: `strace`, `ldd`, `nm`/`objdump`, `go tool nm`, build flags.

## Open threads

- Syscall trace a trivial file read in Rust and Go, side by side.
- How much runtime weight is in a Go hello-world vs a Rust one (`size`, `nm`, `strace`).
- No-OS targets: wasm and `#![no_std]` — what becomes the host once the OS is gone?
- Is "host-like layer" a useful lens for stdlib/runtime, or a stretch? (Pulled from js-runtime-lab.)

## Start here

Pick the first probe: a short Rust and Go program that opens and reads a file, then `strace -f` both and compare the syscalls. Details live in `scratch/`.

## Related threads

- [js-runtime-lab](../js-runtime-lab) — engine/host boundary and execution models; source of the stdlib-vs-OS question.
