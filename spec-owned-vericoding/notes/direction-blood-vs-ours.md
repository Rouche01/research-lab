# Direction check — Blood vs spec-owned vericoding

Brief from two researcher subagents, commissioned 2026-12-27. Question: which angle is the
better investment — our thread (human-owned specs/laws/oracles, disposable AI bodies, checkable
mid-IR) or Blood (Anomaly's agent-first systems language)?

**Verdict:** ours is the better primary investment, narrowed to concrete loops; Blood is a
high-value specimen and a bounded side probe, not a bet to place. Confidence: high on specs/laws/
oracles as the human-owned surface; medium on checkable mid-IR beating "low-level mush";
low-medium that verification is cheap enough today for ordinary code.

## Why Blood isn't the bet

- **Real, not vapor.** Self-hosting compiler, ~90 packages, ~4M lines, working CLI tools,
  first-party benchmarks that publish losses.
- **Edge is agent-loop ergonomics and packaging, not verification.** Contracts are checked at
  runtime ("not proofs"), `pkg/verify` is finite-state model checking, and `SECURITY.md` admits
  the ownership checker still accepts some unsafe programs. Closures are second-class.
- **Check speed ≠ build speed.** `blood check` is genuinely fast (~78 ms vs 541 ms `cargo check`
  on a 1M-LOC synthetic), but builds are not: cold release ~1.5× slower than Rust; one measured
  leaf-edit build 9.5 s vs 0.74 s (12.8× slower — single HN commenter, unverified).
  Independent bench (javierbits/blood-bench): Blood ≈ Rust on sort, behind on int parse / JSON /
  CSV. `bgrep` was 1.9× slower than ripgrep on a 50 MB log, 2× faster on 472 MB (startup-bound).
- **Concentration risk.** One company, one lead committer, no outside PRs, ~2.8k open issues,
  six releases in five days with breaking changes, bootstrap trusts a 49 MB blob, no reproducible
  CI at launch; no non-Anomaly production case found.
- **Ideas are copyable; the language isn't a moat.** Effect rows, `provide` test injection,
  content-addressed check cache, agent `SKILL.md`.

## Why ours has the stronger case

- **Demand for a human-owned surface is measured.** Enterprise study (arXiv 2607.01904): PR
  volume grew 3.1× against a 1.5× reviewer pool; substantive human review fell 39% → 21%;
  silent approvals roughly doubled. LeadDev/CodeRabbit (n=377): 45% name review the #1 delivery
  bottleneck; 71% approve code they don't fully understand. This proves demand for a surface,
  not that the surface must be formal.
- **The cheap version is commoditized and its defect claim failed.** Spec-driven development:
  ~470k spec files across 73k repos (arXiv 2608.25202), Spec Kit ~150k stars — free.
  ESEM 2026 peer-reviewed study: no defect reduction; 77.6% of spec files contain implementation
  detail; 81.5% are single-commit (spec rot). Defensibility has to live in the proof / invariant
  layer, not templates.
- **Proof landscape has a clear order.** Vericoding success: 82% Dafny / 44% Verus / 27% Lean;
  Dafny-only verification moved 68% → 96% in one year (arXiv 2509.22908). Lean wins proof power
  (250k installs; AWS Cedar, MS SymCrypt, Nethermind). Nobody is winning "verified mid-IR for
  disposable bodies" — that is the open gap.
- **Economics are sobering.** Djinnlang: $360 for three verified programs, $1,026 with
  optimization, ~$1,950 / 1.4B tokens for its self-hosting translator; its authors confine the
  method to "artifacts written once and depended on for a long time." LLM proof rates collapse on
  real repositories (VeriSoftBench, 2602.18307); the measured bottleneck is specs, not proofs
  (VerusEval 2610.26464; SpecGym 2605.26457).

## Allocation

| Share | Move |
|---|---|
| ~70% | Prototype the spec → stub → verifier loop on Relay's gating core — Dafny first, proving `inv_hitl_before_irreversible`, `inv_budget_bounds_loops`, `inv_no_unbound_capability`. Smallest real demand, fastest falsification. |
| ~20% | One-day Blood probe: can Relay's capability catalogue be expressed as Blood `needs`/`fails` services, with `provide` as test-oracle injection? |
| ~10% | Read the "existing tests as specs" camp (FVSpec, 2606.01008) for the secondary-oracles thread. |

**Steal from Blood regardless:** `needs`/`provide` as manifest + oracle injection, the
content-addressed check cache, finite-state `verify` for cheap invariants, agent-facing skill docs.

## Flagged as unverified

- Blood build-speed figure (single HN commenter); all Blood perf numbers first-party, 5 days old,
  pre-release compilers; no published agent-eval results for Blood.
- Djinnlang costs are theoretical API list prices.
- ESEM null result studied spec artifacts only, not tool output (teams gitignore it).
- No independent benchmark of Blood; no proof Relay-style invariants justify the Dafny cost;
  no data on willingness to pay for a spec surface.

## Sources

- [AI Writes Faster Than Humans Can Review](https://arxiv.org/html/2607.01904v3)
- [SDD as Prescribed and as Practiced](https://arxiv.org/html/2608.25202)
- [ESEM 2026 null result](https://drops.dagstuhl.de/storage/00lipics/lipics-vol394-esem2026/LIPIcs.ESEM.2026.84/LIPIcs.ESEM.2026.84.pdf)
- [Vericoding benchmark](https://arxiv.org/abs/2509.22908)
- [Djinnlang](https://arxiv.org/html/2609.23954v1) · [rust-djinn](https://github.com/shenniger/rust-djinn)
- [VeriSoftBench](https://arxiv.org/html/2602.18307v2)
- [VerusEval](https://arxiv.org/abs/2610.26464) · [SpecGym](https://arxiv.org/abs/2605.26457)
- [FVSpec](https://arxiv.org/abs/2606.01008)
- [Blood repo](https://github.com/anomalyco/blood) · [blood-lang.org](https://blood-lang.org/) · [SECURITY.md](https://github.com/anomalyco/blood/blob/dev/.github/SECURITY.md)
- [Independent bench](https://github.com/javierbits/blood-bench) · [conformance harness](https://github.com/Folch/blood-spec-conformance)
- [HN launch thread](https://news.ycombinator.com/item?id=51013015) · [Lobsters](https://lobste.rs/s/3llrja/blood_stupidly_fast_language_for)
- [Bitdoze hands-on](https://www.bitdoze.com/blood-programming-language/) · [Flavio Copes](https://flaviocopes.com/blood/) · [Sulat](https://news.sulat.com/2026/12/23/blood-compiler/)
- [Ronacher — A Language For Nobody](https://lucumr.pocoo.org/2026/12/13/a-language-for-nobody/) · [Ziverge](https://www.ziverge.com/blog/does-your-coding-agent-need-its-own-programming-language) · [agentlanguages.dev](https://agentlanguages.dev/languages/blood/)
- [LeadDev AI Code Review Report 2026](https://leaddev.com/wp-content/uploads/2026/11/FINALL-AI-Code-Review-Report-2026.pdf)
