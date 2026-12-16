# Spec-owned vericoding

Current state of the idea. Rewrite this section as your thinking shifts — this is a snapshot, not a log.

## Status
active

## Core question / thesis

If humans can no longer review generated code at volume, what should the **human-owned surface** be — and what mid-level, checkable IR should disposable AI bodies target so verification stays cheap while lowering still yields real efficiency?

Working lean: humans own specs / laws / oracles; implementations are regenerable; “low-level for speed” is wrong if it kills proof automation — prefer structured IR, then WASM/native backends.

## Open threads

- Unambiguity (Djinnlang-style) vs audited mid-language (Aver) vs laws-as-gates (Bend): which trust split scales?
- Specs-as-bottleneck: wrong-but-proved; what secondary oracles (examples, PBT, differential traces) sit beside the proof?
- Efficiency: does the win live in AI-written low-level mush, or in verified mid-IR + existing optimizing backends?
- What to prototype in `scratch/` first: tiny spec → stub → verifier loop, or a literature/map note only?
- Foundations: CS Primer bridge in [notes/tycs-study-track.md](./notes/tycs-study-track.md) — Primer Programming + Systems first; side-load *Crafting Interpreters* + Dafny (compilers/verification not a full Primer course yet).

## Related threads

- **Relay OS** (product, not this lab): intent → llm-scaffolded **Spec v2** (ordered steps over a fixed engine-capability catalog + goal-derived rules) → fast validator → human freeze → deterministic manifest → generic interpreter with HITL and evals. Spec v2 is this thread's "human-owned surface" for agent workflows; steps are the regenerable bodies. Near-term trust = validator invariants + evals + HITL; formal vericoding is a later hardening layer. Do not merge this research into the product repo — link and steal patterns both ways.
  - **Hook points for this lab:** (1) prove Relay's interpreter gating core once (approval before irreversible, rule enforcement, dryRun, fail closed) — Dafny → JS is a realistic first target; (2) translate frozen Specs into Dafny to prove named invariants (`inv_hitl_before_irreversible`, `inv_budget_bounds_loops`, `inv_no_unbound_capability`) over all paths — same loop shape as `scratch/dafny-explore/dafny_runner.py`; (3) capability pre/postconditions and hard rules as verified predicates; (4) verified throwaway bodies once Relay adds a `code` engine or generated connectors.
  - **Relay keeps the door open by:** non-Turing-complete Spec expressions, budget-bounded loops, validator checks as named invariants, a pure (no I/O) gating module, replayable evidence traces.
  - **What Relay can feed back:** secondary oracles for "specs are the bottleneck / wrong-but-proved" — fixture replay, parity reports, eval results, and human edits to frozen Specs (real-world evidence the spec was wrong).
  - **Not provable either side:** soft/outcome rules (helpfulness, engagement) stay with LLM-judge evals, metrics and HITL.
  - Product plan: `relay-os` → `desk_spec_yc_workflow` plan (Generated HITL workflows; CE rebuild as first test).
- None of the other lab threads yet (orthogonal to FEP / VoltMem / licensing / logical–psychological novelty), aside from VoltMem as Relay’s memory substrate.
