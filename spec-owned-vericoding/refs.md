# References — spec-owned vericoding

Sources being drawn on. Informal is fine — full citation only if this graduates into a formal paper.

## Reading room

- NotebookLM: https://notebook.google.com/notebook/b7610da1-9d38-47ae-91e0-908168cb6c97 — chat over uploaded sources; not the record
- Seed URL (create notebook with this first): https://arxiv.org/abs/2609.23954 — Djinnlang (closest philosophical fit)
- Then add: https://arxiv.org/html/2509.22908 — Vericoding benchmark; plus Aver / Bend / RIINA / WybeCoder pages below
- Hinge brief (paste as Copied text, or upload file): [notes/notebooklm-hinge.md](./notes/notebooklm-hinge.md)

## Languages / systems

- Aver — https://github.com/jasisz/aver — AI-written, human-reviewable; Lean/Dafny; Rust/WASM
- Bend — https://github.com/bendlang/bend — `LAWS.bend` + proofs; performance-oriented
- RIINA — https://github.com/ib823/riina — AI-native + Coq security corpus
- Djinnlang (Henniger, Chong, Amin) — https://arxiv.org/abs/2609.23954 — specs only; LLM in compiler; unambiguity; no public repo found
- WybeCoder — https://github.com/facebookresearch/wybecoder — prove-as-you-generate (Lean / Velvet)
- Blood (Anomaly) — https://github.com/anomalyco/blood · https://blood-lang.org/ — pre-alpha systems language: native + WASM, no GC, ownership without lifetime annotations, typed `needs`/`fails` effects/services, self-hosting compiler, fast incremental `blood check`. Job here: an agent-first language whose checkable surface (effects + ownership) is declared outside the body — existence proof for the "declared surface + disposable bodies" shape, and a comparison point for Relay's capability catalogue at type level. Not a proof system (static checks + finite-model `verify`, not named invariants). Independent speed check: https://github.com/javierbits/blood-bench (Rust/C parity, not faster).

## Benchmarks / adjacent

- Vericoding benchmark — https://arxiv.org/html/2509.22908 — Dafny / Verus / Lean solve rates
- Autofy — SPARK/Ada LLM + GNATprove synthesis (FormaliSE)
- LeetProof / Velvet — certified synthesis with multi-modal Lean verifier

## Direction check (2026-12-27)

See [notes/direction-blood-vs-ours.md](./notes/direction-blood-vs-ours.md) for the synthesis.

- AI Writes Faster Than Humans Can Review — https://arxiv.org/html/2607.01904v3 — PR volume 3.1× vs reviewer pool 1.5×; substantive human review 39%→21%; silent approvals doubled
- SDD as Prescribed and as Practiced — https://arxiv.org/html/2608.25202 — ~470k spec files / 73k repos; cheap spec-driven dev is commoditized
- ESEM 2026 null result — https://drops.dagstuhl.de/storage/00lipics/lipics-vol394-esem2026/LIPIcs.ESEM.2026.84/LIPIcs.ESEM.2026.84.pdf — spec artifacts showed no defect reduction; 77.6% contain implementation detail, 81.5% single-commit (spec rot)
- VeriSoftBench — https://arxiv.org/html/2602.18307v2 — LLM proof skill degrades on real repos
- VerusEval — https://arxiv.org/abs/2610.26464 — verifier acceptance ≠ intent; specs are the bottleneck
- Verus-SpecGym — https://arxiv.org/abs/2605.26457 — spec-gaming benchmark
- FVSpec — https://arxiv.org/abs/2606.01008 — PBT→Lean (existing tests as specs; secondary oracles)
- LeadDev AI Code Review Report 2026 — https://leaddev.com/wp-content/uploads/2026/11/FINALL-AI-Code-Review-Report-2026.pdf — n=377; 45% name review #1 bottleneck; 71% approve code they don't fully understand
- Blood independent bench — https://github.com/javierbits/blood-bench — Rust/C parity, not faster
- Blood conformance harness — https://github.com/Folch/blood-spec-conformance — 0/24 divergences at 0.0.20; checker gaps
- Blood hands-on / critique — https://www.bitdoze.com/blood-programming-language/ · https://flaviocopes.com/blood/ · https://news.sulat.com/2026/12/23/blood-compiler/ · https://news.ycombinator.com/item?id=51013015 · https://lobste.rs/s/3llrja/blood_stupidly_fast_language_for
- Ronacher — A Language For Nobody — https://lucumr.pocoo.org/2026/12/13/a-language-for-nobody/ — agent-built languages-for-agents; the enabler is oracles to hill-climb against
