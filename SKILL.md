---
name: megatect
description: "Use for evidence-backed software architecture discovery, review, pattern selection, boundary analysis, dependency graphing, scorecards, ADR creation, modularization plans, architecture governance policy, canonical architecture doc updates, boundary ratchets, and clean-architecture guidance. Megatect's rubrics are original summaries informed by Mark Richards' Software Architecture Patterns and Robert C. Martin's Clean Architecture: A Craftsman's Guide to Software Structure and Design, plus practical architecture best-practice material. Trigger when Codex is asked to act as an architect, improve architecture, choose between modular monolith, layered, clean architecture, event-driven, microkernel, microservices, or space-based patterns, write ADRs, analyze coupling, define bounded contexts, generate architecture diagrams, create architecture plans grounded in real code evidence, or make agents follow repository architecture rules."
---

# Megatect

Use Megatect as the high-rigor architecture skill. Keep the original `architect` skill as v1; this skill is the heavier v2 path with scripted evidence.

## Core Rule

Inspect the repository before judging it. Prefer the canonical context pack when it exists and is fresh enough; otherwise use scripts for inventory, graphs, boundaries, scorecards, pattern fit, operational topology, context packing, governance proposals, and ADRs. Use the references for architecture judgment only after repo evidence exists.

## Workflow

1. **Check canonical context first**
   - Discover human-authored direction with `scripts/architecture_canonical_sources.py <repo>` when no current `docs/architecture/canonical-sources.json` exists.
   - If `docs/architecture/CONTEXT.md` and `docs/architecture/context-manifest.json` exist, run `scripts/architecture_context_check.py <repo>`.
   - If freshness is `fresh` or `usable-with-drift`, read `CONTEXT.md` first and inspect only changed or task-specific files. Canonical product or architecture source drift must not be treated as ordinary docs drift.
   - If freshness is `needs-light-refresh`, use `CONTEXT.md` as a baseline, inspect the changed entrypoint/config/dependency files, and refresh the context pack when cheap.
   - If freshness is `needs-full-refresh`, regenerate Megatect artifacts before relying on `CONTEXT.md`.

2. **Inventory the repo**
   - Run `scripts/architecture_inventory.py <repo> --out docs/architecture/inventory.json`.
   - Read existing `ARCHITECTURE.md`, `README.md`, `AGENTS.md`, `docs/**`, package scripts, schema/config files, workers, API routes, and integration surfaces.

3. **Generate graph evidence**
   - Run `scripts/architecture_diagrams.py <repo> --out docs/architecture-graphs`.
   - Use `--no-render` when SVG rendering is unnecessary or blocked.
   - Inspect `architecture-index.json` for systems, edges, cycles, and hubs.

4. **Check boundaries**
   - If a repo has `architecture-boundaries.json`, run `scripts/architecture_boundary_check.py <repo> --config architecture-boundaries.json`.
   - If no config exists, use the script without config to detect cycles and deep cross-system imports.

5. **Score architecture risk**
   - Run `scripts/architecture_scorecard.py --index docs/architecture-graphs/architecture-index.json --inventory docs/architecture/inventory.json`.
   - Treat the scorecard as evidence, not a verdict. Confirm with code reads.

6. **Choose pattern fit**
   - Run `scripts/architecture_pattern_fit.py --inventory docs/architecture/inventory.json --scorecard docs/architecture/scorecard.json`.
   - Default to modular monolith unless scaling, isolation, ownership, security, latency, or release-cadence evidence justifies distribution.

7. **Pack canonical context**
   - Run `scripts/architecture_context_pack.py` after inventory, graph, boundary, scorecard, and pattern-fit artifacts exist.
   - Or run `scripts/architecture_context_bootstrap.py <repo>` to create all artifacts and `docs/architecture/CONTEXT.md` in one command.
   - Treat `CONTEXT.md` as the compact architecture baseline for future sessions. It is a token-saving cache, not canonical policy.
   - Keep human-approved direction, generated observations, and proposed amendments labeled separately.

8. **Inspect operational architecture**
   - Run `scripts/architecture_operational_inventory.py <repo>` to detect runtime units, package scripts, config/env keys, backing-service references, state surfaces, deployment descriptors, telemetry signals, and capability hints without live access.
   - Run `scripts/architecture_operational_topology.py` to join operational evidence into deployment/runtime/config/backing-service/capability views.
   - Run `scripts/architecture_operational_scorecard.py` to classify operational risk by severity, not raw count.
   - Run `scripts/architecture_remediation_batches.py` to group static and operational findings into verifiable cleanup batches.
   - Use `scripts/architecture_runtime_probe.py` only when read-only local runtime evidence is needed; probes are opt-in and must not connect to databases, cloud accounts, or secrets by default.

9. **Materialize governance policy**
   - When findings imply future agents are likely to repeat the same architecture mistakes, run `scripts/architecture_governance_proposal.py`.
   - Generate a proposal before editing canonical repo files. Treat generated governance as proposed policy, not automatic law.
   - Before writing canonical architecture policy, create or inspect a target dependency diagram for the proposed structure.
   - Promote accepted policy into the repo-owned canonical files: `ARCHITECTURE.md`, `AGENTS.md`, `docs/architecture/AGENT_ARCHITECTURE_GUIDE.md`, `architecture-boundaries.json`, and any boundary ratchet baseline.
   - Keep `AGENTS.md` short and mandatory. Put detailed creation rules in the architecture guide. Keep generated evidence under `docs/architecture`.
   - Do not silently rewrite canonical docs from generated findings; make the policy choice explicit, then verify with boundary checks or ratchet scripts.

10. **Renew architecture when evidence drifts**
   - Run `scripts/architecture_amendment.py` to create a reviewable proposal when canonical direction and generated evidence diverge.
   - Default mode is proposal-only. Promotion requires explicit `--promote`, `--target`, `--expected-source-hash`, and `--write`.
   - Do not promote unresolved product or ownership decisions.

11. **Produce decisions**
   - For durable decisions, use `scripts/architecture_adr.py create`.
   - For plans, produce phases with small boundary moves, public entrypoints, dependency rules, tests, and verification commands.

## Judgment Rules

- Separate evidence from inference.
- Prefer boundaries before services.
- Treat frameworks, databases, web UI, queues, and external APIs as details around business/use-case policy.
- Recommend microservices only when operational evidence justifies the complexity.
- Separate static architecture evidence from operational architecture evidence. Import graphs do not prove runtime topology.
- Favor stable dependencies, acyclic dependencies, narrow public entrypoints, and testable use-case boundaries.
- Do not present diagrams as proof by themselves; inspect hot paths and consumers.
- Do not blindly trust exact commit pinning on fast-moving repos. Use the context freshness states to decide whether baseline-plus-drift is enough.
- Hooks are optional. Do not install git hooks unless the user asks; task-start freshness checks are the default mechanism.
- If agent behavior keeps recreating architecture debt, treat that as a governance failure: update canonical instructions and add deterministic guardrails rather than only reporting findings.

## Script Quick Reference

- `scripts/architecture_context_check.py .`
- `scripts/architecture_context_bootstrap.py . --out docs/architecture --graphs-out docs/architecture-graphs`
- `scripts/architecture_canonical_sources.py . --out docs/architecture/canonical-sources.json`
- `scripts/architecture_inventory.py . --out docs/architecture/inventory.json`
- `scripts/architecture_diagrams.py . --out docs/architecture-graphs --no-render`
- `scripts/architecture_boundary_check.py . --index docs/architecture-graphs/architecture-index.json`
- `scripts/architecture_scorecard.py --index docs/architecture-graphs/architecture-index.json --inventory docs/architecture/inventory.json`
- `scripts/architecture_pattern_fit.py --inventory docs/architecture/inventory.json --scorecard docs/architecture/scorecard.json`
- `scripts/architecture_operational_inventory.py . --out docs/architecture/operational-inventory.json`
- `scripts/architecture_operational_topology.py --operational-inventory docs/architecture/operational-inventory.json --out docs/architecture/operational-topology.json`
- `scripts/architecture_operational_scorecard.py --operational-inventory docs/architecture/operational-inventory.json --topology docs/architecture/operational-topology.json`
- `scripts/architecture_remediation_batches.py --scorecard docs/architecture/scorecard.json --boundary docs/architecture/boundary-report.json --operational-scorecard docs/architecture/operational-scorecard.json`
- `scripts/architecture_governance_proposal.py --repo . --boundary docs/architecture/boundary-report.json --scorecard docs/architecture/scorecard.json --operational-scorecard docs/architecture/operational-scorecard.json`
- `scripts/architecture_runtime_probe.py . --local-processes --out docs/architecture/runtime-probe.json`
- `scripts/architecture_context_pack.py --repo . --inventory docs/architecture/inventory.json --index docs/architecture-graphs/architecture-index.json --scorecard docs/architecture/scorecard.json --boundary docs/architecture/boundary-report.json --pattern-fit docs/architecture/pattern-fit.json`
- `scripts/architecture_amendment.py . --json-out docs/architecture/architecture-amendment.json --md-out docs/architecture/architecture-amendment.md`
- `scripts/architecture_context_hook.py install --repo .`
- `scripts/architecture_adr.py create "Use modular monolith boundaries" --context "..." --decision "..." --consequences "..."`

## References

- Read `references/software-architecture-patterns.md` for source-derived architecture pattern tradeoffs informed by Mark Richards' `Software Architecture Patterns`.
- Read `references/clean-architecture-principles.md` for dependency direction, boundaries, component principles, and details discipline informed by Robert C. Martin's `Clean Architecture`.
- Read `references/architecture-best-practices.md` for practical review heuristics from the PDFs and 42 Coffee Cups article.
- Read `references/pattern-fit-rubric.md` when choosing or rejecting architecture styles.
- Read `references/operational-architecture-research.md` when extending Megatect beyond static architecture into runtime topology, process ownership, env/backing-service target checks, queue/worker health, telemetry, rollout safety, and capability ownership.
- Read `references/source-verification.md` when making provenance claims, separating book-verified static architecture guidance from Megatect's practical deterministic tooling and non-covered operational architecture gaps.
- Read `references/source-manifest.md` only when verifying provenance or maintaining the public repo; do not vendor PDFs or long excerpts.

## Analysis certainty and bounded coverage

Read `references/analysis-contract.md` before interpreting scanner counts or
promoting findings. Always preserve four dispositions: confirmed policy violations,
investigation candidates, false positives and incomplete analysis. Only explicit
configured policy matches confirm a boundary violation. Specialized public entry
points and module grouping belong in explicit project config, not inferred law.

Never present `len(cycles)` as a total. Read `cycle_analysis` for caps, length/work
bounds, truncation and whether its resolved-graph total is known. Expose the
`--max-cycles`, `--max-cycle-length`, `--cycle-work-limit` and `--analysis-config`
options when a different scope is needed. Separate runtime-capable, type-only and
re-export dependencies; keep unresolved imports and unsupported resolution visible.

Describe score inputs and thresholds as structural heuristics, never verified
defects. Service references, deployment descriptors and multiple database key names
cannot prove running services, duplicate databases or production incidents. Quote
scanner scope, exclusions, algorithms and sampling limits when comparing counts.
Legacy/missing coverage is unknown, never a clean pass. Read back the final context
and underlying JSON to ensure compaction preserved those limitations. Generated
outputs must not enter their own source freshness hashes.
