# Log — spec-owned vericoding

Dated, running journal. Append, don't edit history.

## 2026-10-06

- Opened thread from a Cursor conversation: AI can write code faster than humans can read diffs → should we invent languages optimized for that?
- Clarified: not “gibberish AI bytecode,” but disposable bodies behind human-owned specs/laws/proofs; structured IR over mush; low-level helps runtime, often hurts verification.
- Landscape skimmed (no repo work yet): Aver, Bend, RIINA, Djinnlang (paper, no public repo), WybeCoder, Autofy, vericoding benchmarks. Philosophical closest = Djinnlang; open closest = Bend; Aver = reviewable mid-lang + WASM/Rust.
- Formulated hinge: human-owned surface + checkable mid-IR for regenerable bodies, not “as low-level as possible.”
- Added [notes/tycs-study-track.md](./notes/tycs-study-track.md): TYCS → this thread curriculum (compilers + discrete math + Dafny first; OS/net/DB/distributed deferred). Next personal step: mark “Where you are” and continue Phase A unless already past interpreters.
- Clarified path: studying via **CS Primer**; rewritten study track around Primer courses. Critical gaps to side-load: *Crafting Interpreters* + discrete proofs + Dafny (no full compilers course on Primer’s public catalog yet).
- Linked **Relay OS**: intent→manifest self-orchestration wants throwaway generated bodies; human surface = intent + manifest + HITL, not the glue code. Near-term = sandbox/capabilities; formal vericoding = later for high-stakes stages.

## 2026-10-09

- Opt-in NotebookLM as a **reading room** for this thread only (not one notebook per lab idea by default). Lab folder stays source of truth; notebook = Q&A over sources.
- Added [notes/notebooklm-hinge.md](./notes/notebooklm-hinge.md) + Reading room stub in `refs.md`. Seed create with Djinnlang arXiv URL; paste hinge after; drop notebook URL back into `refs.md` when you have it.

## 2026-10-10

- Started Dafny practice under [scratch/dafny-explore/](./scratch/dafny-explore/): `contract.dfy` as human-owned spec, `dafny_runner.py` as LLM → extract → `dafny verify` retry loop, local `.venv` + `requirements.txt`.
- Runner gotchas logged in code: success line is on stdout (not stderr); stub bodies need `expect false` / `assume {:axiom} false` (empty `{}` fails postconditions); system prompt forbids axiom/assume bypasses for real practice.
- Added `scratch/dafny-explore/.gitignore` so `.venv/`, `__pycache__/`, and `.env*` stay out of git.

## 2026-10-28

- Relay OS direction moved to generated HITL workflows: intent → llm-scaffolded Spec v2 over fixed engine capabilities → validator → freeze → manifest → generic interpreter + evals. Updated README Related threads with concrete hook points (verified gating core, Spec → Dafny invariants, capability contracts, verified bodies) and what Relay feeds back (human edits to frozen Specs as "spec was wrong" oracles).

## 2026-12-27

- Linked Blood (Anomaly, pre-alpha systems language) as an adjacent angle: typed `needs`/`fails` effects, ownership without lifetime annotations, incremental `blood check`, batteries included (UI/SQL/HTTP), self-hosting. Maps to this thread's "declared surface + disposable bodies" shape and Relay's capability catalogue (one layer down, in the type checker), but it is static checking + finite-model `verify`, not proofs / named invariants. Added to [refs.md](./refs.md); commissioned subagent research comparing Blood's direction with ours.
- Direction check landed (two researcher subagents): ours is the primary bet, Blood is a specimen + one-day probe. Evidence: review capacity is the measured bottleneck (arXiv 2607.01904); cheap spec-driven dev is commoditized and ESEM 2026 found no defect reduction; Dafny is the tractable proof target (82% vs 44% Verus / 27% Lean); Djinnlang costs hours-and-dollars, not seconds. Allocation: 70% Relay gating-core Dafny loop, 20% Blood `needs`/`provide` probe, 10% FVSpec reading. Full brief: [notes/direction-blood-vs-ours.md](./notes/direction-blood-vs-ours.md); new sources in [refs.md](./refs.md).
