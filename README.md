# Megatect

<pre align="center">
 __  __                  _            _
|  \/  | ___  __ _  __ _| |_ ___  ___| |_
| |\/| |/ _ \/ _` |/ _` | __/ _ \/ __| __|
| |  | |  __/ (_| | (_| | ||  __/ (__| |_
|_|  |_|\___|\__, |\__,_|\__\___|\___|\__|
             |___/
</pre>

<p align="center"><strong>Evidence-backed architecture discovery for AI coding agents</strong></p>

<p align="center">
  <a href="https://github.com/Kassden/megatect/stargazers"><img alt="GitHub stars" src="https://img.shields.io/github/stars/Kassden/megatect?style=for-the-badge&logo=github"></a>
  <a href="https://github.com/Kassden/megatect/forks"><img alt="GitHub forks" src="https://img.shields.io/github/forks/Kassden/megatect?style=for-the-badge&logo=github"></a>
  <a href="https://github.com/Kassden/megatect/watchers"><img alt="GitHub watchers" src="https://img.shields.io/github/watchers/Kassden/megatect?style=for-the-badge&logo=github"></a>
  <img alt="Repo size" src="https://img.shields.io/github/repo-size/Kassden/megatect?style=for-the-badge">
  <a href="https://tokei.kojix2.net/github/Kassden/megatect"><img alt="Lines of code" src="https://img.shields.io/endpoint?style=for-the-badge&url=https%3A%2F%2Ftokei.kojix2.net%2Fbadge%2Fgithub%2FKassden%2Fmegatect%2Flines"></a>
  <img alt="Languages" src="https://img.shields.io/github/languages/count/Kassden/megatect?style=for-the-badge">
  <img alt="Top language" src="https://img.shields.io/github/languages/top/Kassden/megatect?style=for-the-badge">
  <a href="https://github.com/Kassden/megatect/commits/main"><img alt="Last commit" src="https://img.shields.io/github/last-commit/Kassden/megatect?style=for-the-badge"></a>
  <a href="https://github.com/Kassden/megatect/blob/main/LICENSE"><img alt="License" src="https://img.shields.io/github/license/Kassden/megatect?style=for-the-badge"></a>
</p>

<p align="center">
  <a href="https://github.com/Kassden/megatect"><img alt="Install for Codex" src="https://img.shields.io/badge/Codex-install-0A84FF?style=for-the-badge"></a>
  <a href="https://github.com/Kassden/megatect#quick-start"><img alt="Quick start" src="https://img.shields.io/badge/Quick%20Start-commands-2EA44F?style=for-the-badge"></a>
  <a href="https://github.com/Kassden/megatect#graphs"><img alt="Graph support" src="https://img.shields.io/badge/Graphs-DOT%20%7C%20Mermaid%20%7C%20SVG-7B61FF?style=for-the-badge"></a>
</p>

Megatect is an evidence-backed software architecture skill for AI coding agents. It combines canonical-source discovery, repository inventory, dependency graphing, boundary checks, risk scorecards, pattern-fit analysis, operational topology, remediation batching, governance proposals, architecture amendments, context freshness checks, ADR helpers, and concise architecture references.

The architecture rubrics are original summaries informed by established architecture references and practical architecture best-practice material. The books are attributed as source material; their PDFs and long excerpts are not included.

Use Megatect when you want an agent to inspect a real codebase before recommending architecture changes, choosing between modular monolith, layered, clean architecture, event-driven, microkernel, microservices, or space-based styles, writing architecture plans grounded in code evidence, or turning repeated architecture findings into canonical agent rules and deterministic guardrails.

## Before / After: From Tangle to Boundaries

The before graph is a synthetic example of a repo with wrong boundaries: UI and routes bypass application policy, domain code depends on infrastructure details, dead code stays connected, test helpers leak into runtime, and service cycles hide ownership.

![Before: tangled repo with wrong boundaries, dead code, cycles, and direct infrastructure access](assets/graphs/before-boundary-tangle.svg)

The after graph is a synthetic example of the target shape Megatect helps plan and verify: delivery code depends on use cases, domain policy is protected, details sit behind ports and adapters, tests exercise public boundaries, and architecture rules are explicit.

![After: clean modular architecture with explicit boundaries and stable dependency direction](assets/graphs/after-clean-boundaries.svg)

These visuals are explanatory examples, not claims about a specific repository.

## Features

- Repository inventory: detects stack signals, source files, API routes, workers, schemas, integrations, package/config files, and docs.
- Canonical source registry: discovers product, requirements, architecture, ADR, agent-instruction, design, operations, README, and supporting docs with precedence, hashes, selected sections, and provenance.
- Evidence records: uses structured claim records with status, confidence, sources, counter-evidence, and missing evidence so generated findings stay distinct from accepted policy.
- Architecture graphs: generates a whole-repo dependency graph, per-system graphs, a meta-system graph, and `architecture-index.json`.
- Portable graph formats: writes DOT (`.dot`) and Mermaid (`.mmd`) files; rendered output can be generated when local renderers are available.
- Boundary checks: reports cycles and deep cross-system imports, optionally using an `architecture-boundaries.json` config.
- Risk scorecards: summarizes coupling, hubs, system count, graph edges, API routes, workers, schemas, and integration pressure.
- Pattern fit: provides advisory evidence, confidence, counter-evidence, and missing evidence for modular monolith, layered, clean architecture, event-driven, microkernel, microservices, and space-based architecture.
- Operational inventory: detects runtime units, scripts, deployment descriptors, config/env keys, backing-service references, state surfaces, telemetry signals, and capability hints without live access.
- Operational topology and scorecards: joins runtime/config/backing-service evidence and scores operational risk by severity.
- Remediation batches: groups static and operational findings into ordered, verifiable cleanup units.
- Governance proposals: turns repeated architecture findings into a reviewable policy proposal before updating canonical repo docs or ratchets.
- Architecture amendments: generates non-destructive architecture renewal proposals and supports explicit, hash-validated promotion only after review.
- Canonical context: packs canonical direction and generated Megatect artifacts into `docs/architecture/CONTEXT.md` so future agents can read a compact repo baseline before spending tokens on broad rediscovery. `CONTEXT.md` is a cache, not accepted policy.
- Context freshness checks: reports whether canonical context is `fresh`, `usable-with-drift`, `needs-light-refresh`, or `needs-full-refresh`.
- Optional post-commit freshness hook: warns when architecture context has drifted without forcing expensive regeneration after every commit.
- ADR helpers: creates and checks concise Architecture Decision Records.
- Fixture and behavior eval support: includes fixtures and eval notes for checking false-positive handling, canonical conflict handling, freshness, and non-prescriptive architecture behavior.
- Source-derived references: includes compact rubrics for architecture patterns, Clean Architecture principles, practical best practices, and pattern selection.

## Functional Map

Megatect separates five concerns that are often mixed together:

| Concern | Purpose | Primary outputs |
| --- | --- | --- |
| Canonical direction | Discover human-authored product, architecture, ADR, agent, design, operations, and README sources. | `canonical-sources.json` |
| Static structure | Inventory files, imports, systems, hubs, cycles, and boundary violations. | `inventory.json`, `architecture-index.json`, `boundary-report.json`, `scorecard.*` |
| Operational structure | Detect repo-declared runtime units, env/config keys, backing services, deployment descriptors, telemetry, state surfaces, and optional local process evidence. | `operational-inventory.json`, `operational-topology.*`, `operational-scorecard.*`, `runtime-probe.json` |
| Recommendation support | Produce evidence-backed pattern fit, remediation batches, governance proposals, amendments, and ADRs. | `pattern-fit.json`, `remediation-batches.*`, `governance-proposal.md`, `architecture-amendment.*`, ADR files |
| Agent context reuse | Pack compact architecture context and classify drift before future sessions rely on it. | `CONTEXT.md`, `context-manifest.json`, freshness reports |

Megatect treats generated output as evidence. Human-authored `ARCHITECTURE.md`, product docs, and accepted ADRs remain canonical until an amendment or governance proposal is explicitly reviewed and promoted.

## Install

### Codex

Recommended Codex install:

```bash
python3 ~/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py \
  --repo Kassden/megatect \
  --path . \
  --name megatect
```

Restart Codex or start a new session, then ask for `$megatect` or use architecture prompts that match the skill description in `SKILL.md`.

For an editable install, clone the repo directly into your Codex skills directory:

```bash
mkdir -p ~/.codex/skills
git clone https://github.com/Kassden/megatect.git ~/.codex/skills/megatect
```

If you installed with `git clone`, update with:

```bash
cd ~/.codex/skills/megatect
git pull
```

### Claude Code

Install as a personal Claude Code skill:

```bash
mkdir -p ~/.claude/skills
git clone https://github.com/Kassden/megatect.git ~/.claude/skills/megatect
```

Or install it for one project:

```bash
mkdir -p .claude/skills
git clone https://github.com/Kassden/megatect.git .claude/skills/megatect
```

Restart Claude Code or start a new session, then ask Claude to use the Megatect skill for architecture review, dependency graphing, ADRs, or boundary analysis.

### Other AI Coding Agents

Use `SKILL.md` as the entrypoint instructions. Keep `references/` and `scripts/` beside it so the agent can load the rubrics and run deterministic checks.

For agents without native skill discovery, paste or reference:

```text
Use the Megatect skill in this repository. Read SKILL.md first, then use the scripts and references it routes to.
```

## Quick Start

Run commands from the Megatect folder:

```bash
cd ~/.codex/skills/megatect
```

Set the repository you want to analyze:

```bash
REPO=/path/to/your/repo
OUT=/tmp/megatect-output
mkdir -p "$OUT/architecture" "$OUT/architecture-graphs"
```

Discover canonical product and architecture sources:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/architecture_canonical_sources.py "$REPO" \
  --out "$OUT/architecture/canonical-sources.json"
```

Create an inventory:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/architecture_inventory.py "$REPO" \
  --out "$OUT/architecture/inventory.json"
```

Generate dependency graphs and the graph index:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/architecture_diagrams.py "$REPO" \
  --out "$OUT/architecture-graphs"
```

Use source-only graph output when renderer tools are unavailable or unnecessary:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/architecture_diagrams.py "$REPO" \
  --out "$OUT/architecture-graphs" \
  --no-render
```

Run a boundary check:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/architecture_boundary_check.py "$REPO" \
  --index "$OUT/architecture-graphs/architecture-index.json" \
  --out "$OUT/architecture/boundary-report.json"
```

Generate a risk scorecard:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/architecture_scorecard.py \
  --index "$OUT/architecture-graphs/architecture-index.json" \
  --inventory "$OUT/architecture/inventory.json" \
  --json-out "$OUT/architecture/scorecard.json" \
  --md-out "$OUT/architecture/scorecard.md"
```

Recommend architecture pattern fit:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/architecture_pattern_fit.py \
  --inventory "$OUT/architecture/inventory.json" \
  --scorecard "$OUT/architecture/scorecard.json" \
  --out "$OUT/architecture/pattern-fit.json"
```

Generate operational architecture evidence:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/architecture_operational_inventory.py "$REPO" \
  --out "$OUT/architecture/operational-inventory.json"

PYTHONDONTWRITEBYTECODE=1 python3 scripts/architecture_operational_topology.py \
  --operational-inventory "$OUT/architecture/operational-inventory.json" \
  --out "$OUT/architecture/operational-topology.json" \
  --mmd-out "$OUT/architecture/operational-topology.mmd"

PYTHONDONTWRITEBYTECODE=1 python3 scripts/architecture_operational_scorecard.py \
  --operational-inventory "$OUT/architecture/operational-inventory.json" \
  --topology "$OUT/architecture/operational-topology.json" \
  --json-out "$OUT/architecture/operational-scorecard.json" \
  --md-out "$OUT/architecture/operational-scorecard.md"
```

Generate remediation batches:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/architecture_remediation_batches.py \
  --scorecard "$OUT/architecture/scorecard.json" \
  --boundary "$OUT/architecture/boundary-report.json" \
  --operational-scorecard "$OUT/architecture/operational-scorecard.json" \
  --json-out "$OUT/architecture/remediation-batches.json" \
  --md-out "$OUT/architecture/remediation-batches.md"
```

Generate a governance proposal when repeated findings should become agent-facing architecture policy:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/architecture_governance_proposal.py \
  --repo "$REPO" \
  --boundary "$OUT/architecture/boundary-report.json" \
  --scorecard "$OUT/architecture/scorecard.json" \
  --operational-scorecard "$OUT/architecture/operational-scorecard.json" \
  --out "$OUT/architecture/governance-proposal.md"
```

Optionally run read-only runtime probes. These are opt-in and do not connect to databases, cloud accounts, or secrets by default:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/architecture_runtime_probe.py "$REPO" \
  --local-processes \
  --out "$OUT/architecture/runtime-probe.json"
```

Pack canonical context:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/architecture_context_pack.py \
  --repo "$REPO" \
  --inventory "$OUT/architecture/inventory.json" \
  --index "$OUT/architecture-graphs/architecture-index.json" \
  --scorecard "$OUT/architecture/scorecard.json" \
  --boundary "$OUT/architecture/boundary-report.json" \
  --pattern-fit "$OUT/architecture/pattern-fit.json" \
  --canonical-sources "$OUT/architecture/canonical-sources.json" \
  --out "$OUT/architecture/CONTEXT.md" \
  --manifest "$OUT/architecture/context-manifest.json"
```

Or run the full evidence pipeline and context pack in one command:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/architecture_context_bootstrap.py "$REPO" \
  --out "$OUT/architecture" \
  --graphs-out "$OUT/architecture-graphs"
```

Check whether an existing context pack is safe to use:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/architecture_context_check.py "$REPO" \
  --manifest "$OUT/architecture/context-manifest.json"
```

Generate a non-destructive architecture amendment proposal:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/architecture_amendment.py "$REPO" \
  --canonical-sources "$OUT/architecture/canonical-sources.json" \
  --inventory "$OUT/architecture/inventory.json" \
  --index "$OUT/architecture-graphs/architecture-index.json" \
  --pattern-fit "$OUT/architecture/pattern-fit.json" \
  --json-out "$OUT/architecture/architecture-amendment.json" \
  --md-out "$OUT/architecture/architecture-amendment.md"
```

Promotion is explicit and guarded:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/architecture_amendment.py "$REPO" \
  --promote \
  --promotion-input "$OUT/architecture/architecture-amendment.json" \
  --target ARCHITECTURE.md \
  --expected-source-hash "<current-source-hash>"
```

Add `--write` only after reviewing the patch preview. Promotion validates the target allowlist, source hash, unresolved decisions, and post-write readback.

Optionally install a post-commit freshness warning hook. This is opt-in because high-commit repositories usually should not regenerate full architecture context after every commit:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/architecture_context_hook.py install --repo "$REPO"
```

Create an ADR:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/architecture_adr.py create \
  "Use modular monolith boundaries" \
  --context "The repo has coupled systems but no proven independent deployment pressure." \
  --decision "Keep one deployable app and enforce package boundaries first." \
  --consequences "Lower operational cost now; revisit service boundaries when ownership or scaling evidence changes." \
  --dir "$REPO/docs/adr"
```

Check ADR files:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/architecture_adr.py check "$REPO"/docs/adr/*.md
```

## Script Reference

| Script | Purpose | Main inputs | Main outputs | Example |
| --- | --- | --- | --- | --- |
| `scripts/architecture_canonical_sources.py` | Discover human-authored product, architecture, ADR, agent, design, operations, README, and supporting sources with precedence and hashes. | Repo root, optional `--out`, optional `--self-test`. | `canonical-sources.json`. | `python3 scripts/architecture_canonical_sources.py "$REPO" --out "$OUT/architecture/canonical-sources.json"` |
| `scripts/architecture_evidence.py` | Shared evidence-record primitives for confidence, status, provenance, counter-evidence, and missing evidence. | `--example` or `--self-test`. | Example evidence JSON or self-test output. | `python3 scripts/architecture_evidence.py --example` |
| `scripts/architecture_inventory.py` | Build a lightweight architecture inventory. | Repo root, optional `--out`. | `inventory.json`. | `python3 scripts/architecture_inventory.py "$REPO" --out "$OUT/architecture/inventory.json"` |
| `scripts/architecture_diagrams.py` | Generate dependency graph sources and index files. | Repo root, optional `--out`, `--systems-root`, `--no-render`, `--self-test`. | `architecture-index.json`, `.dot`, `.mmd`, optional rendered files. | `python3 scripts/architecture_diagrams.py "$REPO" --out "$OUT/architecture-graphs" --no-render` |
| `scripts/architecture_boundary_check.py` | Check cycles and boundary violations from graph evidence. | Repo root, `--index`, optional `--config`, optional `--out`. | `boundary-report.json` plus console summary. | `python3 scripts/architecture_boundary_check.py "$REPO" --index "$OUT/architecture-graphs/architecture-index.json" --out "$OUT/architecture/boundary-report.json"` |
| `scripts/architecture_scorecard.py` | Produce an architecture risk scorecard. | `--index`, `--inventory`, output paths. | `scorecard.json`, `scorecard.md`. | `python3 scripts/architecture_scorecard.py --index "$OUT/architecture-graphs/architecture-index.json" --inventory "$OUT/architecture/inventory.json" --json-out "$OUT/architecture/scorecard.json" --md-out "$OUT/architecture/scorecard.md"` |
| `scripts/architecture_pattern_fit.py` | Recommend architecture style fit from evidence. | `--inventory`, `--scorecard`, optional `--out`. | `pattern-fit.json`. | `python3 scripts/architecture_pattern_fit.py --inventory "$OUT/architecture/inventory.json" --scorecard "$OUT/architecture/scorecard.json" --out "$OUT/architecture/pattern-fit.json"` |
| `scripts/architecture_operational_inventory.py` | Detect repo-declared runtime, config, backing-service, telemetry, deployment, and capability signals. | Repo root, optional `--out`, optional `--self-test`. | `operational-inventory.json`. | `python3 scripts/architecture_operational_inventory.py "$REPO" --out "$OUT/architecture/operational-inventory.json"` |
| `scripts/architecture_operational_topology.py` | Join operational evidence into deployment/runtime/config/backing-service topology. | `--operational-inventory`, optional `--runtime-probe`. | `operational-topology.json`, `.mmd`. | `python3 scripts/architecture_operational_topology.py --operational-inventory "$OUT/architecture/operational-inventory.json" --out "$OUT/architecture/operational-topology.json"` |
| `scripts/architecture_operational_scorecard.py` | Score operational architecture risk by severity. | `--operational-inventory`, `--topology`. | `operational-scorecard.json`, `.md`. | `python3 scripts/architecture_operational_scorecard.py --operational-inventory "$OUT/architecture/operational-inventory.json" --topology "$OUT/architecture/operational-topology.json"` |
| `scripts/architecture_remediation_batches.py` | Generate ordered cleanup batches from static and operational evidence. | Static scorecard, boundary report, operational scorecard. | `remediation-batches.json`, `.md`. | `python3 scripts/architecture_remediation_batches.py --scorecard "$OUT/architecture/scorecard.json" --boundary "$OUT/architecture/boundary-report.json" --operational-scorecard "$OUT/architecture/operational-scorecard.json"` |
| `scripts/architecture_governance_proposal.py` | Convert repeated findings into a proposed canonical policy and ratchet plan. | Repo root, boundary report, scorecards. | `governance-proposal.md`. | `python3 scripts/architecture_governance_proposal.py --repo "$REPO" --boundary "$OUT/architecture/boundary-report.json" --scorecard "$OUT/architecture/scorecard.json" --operational-scorecard "$OUT/architecture/operational-scorecard.json" --out "$OUT/architecture/governance-proposal.md"` |
| `scripts/architecture_runtime_probe.py` | Optional read-only runtime probe for local processes and Docker state. | Repo root plus explicit probe flags. | `runtime-probe.json`. | `python3 scripts/architecture_runtime_probe.py "$REPO" --local-processes --out "$OUT/architecture/runtime-probe.json"` |
| `scripts/architecture_context_pack.py` | Pack canonical direction plus generated evidence into compact reusable architecture context. | Repo root plus inventory, graph index, scorecard, boundary report, pattern-fit, optional canonical and operational artifacts. | `CONTEXT.md`, `context-manifest.json`. | `python3 scripts/architecture_context_pack.py --repo "$REPO" --inventory "$OUT/architecture/inventory.json" --index "$OUT/architecture-graphs/architecture-index.json" --scorecard "$OUT/architecture/scorecard.json" --boundary "$OUT/architecture/boundary-report.json" --pattern-fit "$OUT/architecture/pattern-fit.json" --canonical-sources "$OUT/architecture/canonical-sources.json" --out "$OUT/architecture/CONTEXT.md" --manifest "$OUT/architecture/context-manifest.json"` |
| `scripts/architecture_context_check.py` | Classify whether canonical context is fresh enough to use. | Repo root and `--manifest`. | Console freshness state, optional JSON report. | `python3 scripts/architecture_context_check.py "$REPO" --manifest "$OUT/architecture/context-manifest.json"` |
| `scripts/architecture_context_bootstrap.py` | Run canonical-source discovery, inventory, graphs, boundaries, scorecard, pattern fit, operational analysis, remediation batches, and context pack. | Repo root, optional output dirs, optional boundary config, optional `--render`. | Full Megatect artifact set. | `python3 scripts/architecture_context_bootstrap.py "$REPO" --out "$OUT/architecture" --graphs-out "$OUT/architecture-graphs"` |
| `scripts/architecture_amendment.py` | Generate non-destructive architecture amendments and optionally promote accepted changes with hash validation. | Repo root, canonical sources, inventory, graph index, pattern fit, promotion flags. | `architecture-amendment.json`, `.md`, optional canonical-file patch. | `python3 scripts/architecture_amendment.py "$REPO" --canonical-sources "$OUT/architecture/canonical-sources.json" --json-out "$OUT/architecture/architecture-amendment.json" --md-out "$OUT/architecture/architecture-amendment.md"` |
| `scripts/architecture_context_hook.py` | Install optional post-commit freshness warning hook. | `install --repo`, optional `--force`. | `.git/hooks/post-commit`. | `python3 scripts/architecture_context_hook.py install --repo "$REPO"` |
| `scripts/architecture_adr.py` | Create or check concise ADRs. | `create` or `check` subcommand. | ADR markdown files or validation output. | `python3 scripts/architecture_adr.py create "Decision title" --context "..." --decision "..." --consequences "..." --dir docs/adr` |

## Generated Outputs

Common output files:

- `docs/architecture/canonical-sources.json`: discovered canonical, instructional, supporting, and generated source metadata with precedence and content hashes.
- `docs/architecture/inventory.json`: repository inventory and detected stack signals.
- `docs/architecture-graphs/architecture-index.json`: graph index used by boundary checks and scorecards.
- `docs/architecture-graphs/whole-repo.dot`: whole-repo dependency graph in DOT format.
- `docs/architecture-graphs/whole-repo.mmd`: whole-repo dependency graph in Mermaid format.
- `docs/architecture-graphs/meta-systems.dot` and `.mmd`: system-level graph.
- `docs/architecture-graphs/system-*.dot` and `.mmd`: per-system graphs.
- `docs/architecture/boundary-report.json`: cycles and boundary violations.
- `docs/architecture/scorecard.json` and `.md`: machine-readable and human-readable risk scorecards.
- `docs/architecture/pattern-fit.json`: architecture pattern fit recommendations.
- `docs/architecture/operational-inventory.json`: repo-declared runtime/config/backing-service evidence.
- `docs/architecture/operational-topology.json` and `.mmd`: operational topology view.
- `docs/architecture/operational-scorecard.json` and `.md`: operational architecture risk scorecard.
- `docs/architecture/remediation-batches.json` and `.md`: ordered static and operational cleanup batches.
- `docs/architecture/governance-proposal.md`: proposed agent-facing architecture policy and ratchet plan generated from repeated findings.
- `docs/architecture/architecture-amendment.json` and `.md`: proposed canonical architecture renewal when accepted direction and generated evidence diverge.
- `docs/architecture/CONTEXT.md`: compact canonical architecture context for future agent sessions.
- `docs/architecture/context-manifest.json`: provenance and source-hash metadata used by freshness checks.
- `docs/architecture/runtime-probe.json`: optional local process/Docker runtime evidence when explicitly requested.
- `docs/adr/*.md`: Architecture Decision Records created by the ADR helper.

When testing a dirty repo, write outputs to `/tmp` or another scratch path so generated evidence does not mix with unrelated work:

```bash
OUT=/tmp/megatect-output
```

## Graphs

Megatect graph generation is handled by `scripts/architecture_diagrams.py`.

By default it writes portable source graph files:

- DOT files for Graphviz-compatible tooling.
- Mermaid files for Markdown/rendering workflows.
- `architecture-index.json` for downstream scripts.

Without `--no-render`, the script attempts to render `.dot.svg` with Graphviz `dot` and `.mmd.svg` with `mmdc` or `npx @mermaid-js/mermaid-cli` when those tools are available. Use `--no-render` when you only need source graph files, want to avoid renderer dependencies, or want to avoid an `npx` download.

Run the graph self-test:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/architecture_diagrams.py --self-test
```

## Boundary Config

`architecture_boundary_check.py` can run with only a graph index, or with a project-specific config:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/architecture_boundary_check.py "$REPO" \
  --index "$OUT/architecture-graphs/architecture-index.json" \
  --config "$REPO/architecture-boundaries.json" \
  --out "$OUT/architecture/boundary-report.json"
```

Use a config when a repo has explicit allowed or forbidden system boundaries. Without a config, the script still reports general cycles and deep cross-system imports from the graph index.

## Governance And Amendments

Megatect can help turn repeated findings into architecture rules, but it does not silently rewrite canonical files.

Use `architecture_governance_proposal.py` when a repo keeps recreating the same architecture debt, such as new routes importing implementation files, tools bypassing public facades, or platform code living in an unclear shared bucket. The output should be reviewed before editing `ARCHITECTURE.md`, `AGENTS.md`, `docs/architecture/AGENT_ARCHITECTURE_GUIDE.md`, `architecture-boundaries.json`, or a boundary ratchet baseline.

Use `architecture_amendment.py` when generated evidence and canonical direction drift. Default output is proposal-only. Promotion requires explicit flags, a target allowlist, the current source hash, and `--write` after reviewing the preview.

Generated proposals are policy candidates. Accepted architecture remains in human-owned canonical files and accepted ADRs.

## References

Megatect includes concise reference rubrics:

- `references/software-architecture-patterns.md`: layered, event-driven, microkernel, microservices, and space-based architecture tradeoffs, informed by Mark Richards' `Software Architecture Patterns`.
- `references/clean-architecture-principles.md`: dependency direction, boundaries, component principles, details discipline, services, tests, and packaging enforcement, informed by Robert C. Martin's `Clean Architecture`.
- `references/architecture-best-practices.md`: practical review heuristics synthesized from the source material and the 42 Coffee Cups article.
- `references/pattern-fit-rubric.md`: decision rubric for accepting or rejecting candidate architecture styles.
- `references/operational-architecture-research.md`: generalized research and implementation direction for adding operational architecture evidence.
- `references/canonical-context-research.md`: standards-backed guidance for canonical architecture context, architecture descriptions, ADR status, machine-readable schemas, and non-destructive amendments.
- `references/source-verification.md`: private local extraction verification notes, supported topics, and explicit non-coverage.
- `references/source-manifest.md`: provenance notes and local-only source filename expectations.

Source references:

- Richards, M. (2015). *Software Architecture Patterns*. O'Reilly Media.
- Martin, R. C. (2017). *Clean Architecture: A Craftsman's Guide to Software Structure and Design*. Prentice Hall.
- 42 Coffee Cups Team. (2025, November 16). *10 Essential Software Architecture Best Practices for 2025*. 42 Coffee Cups. https://www.42coffeecups.com/blog/software-architecture-best-practices

The source PDFs are not included in this repository. For local verification, keep private source files under `local-sources/`; that folder is ignored by git.

## Validate

Validate the skill package:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 ~/.codex/skills/.system/skill-creator/scripts/quick_validate.py ~/.codex/skills/megatect
```

Run script smoke checks:

```bash
cd ~/.codex/skills/megatect
PYTHONDONTWRITEBYTECODE=1 python3 scripts/architecture_diagrams.py --self-test
for f in scripts/*.py; do PYTHONDONTWRITEBYTECODE=1 python3 "$f" --help >/dev/null; done
```

Confirm the public repo does not include private source files:

```bash
find . -name '*.pdf' -o -path './local-sources/*' -o -name '__pycache__' -o -name '*.pyc'
```

That command should print nothing in a clean clone.

## Troubleshooting

- Missing rendered graphs: rerun `architecture_diagrams.py` with `--no-render` and use the generated `.dot` or `.mmd` files directly.
- Empty or tiny graphs: check that `REPO` points at the actual project root and that the repo uses supported source extensions.
- Unexpected boundary violations: inspect `architecture-index.json`, then add or adjust a project-specific `architecture-boundaries.json` if the repo has intentional cross-system edges.
- Dirty target repo: write outputs to `/tmp/megatect-output` instead of `docs/`.
- Python cache files: keep `PYTHONDONTWRITEBYTECODE=1` in validation and smoke-test commands.

## License

MIT

## Analysis limits and evidence contract

Use `--max-cycles`, `--max-cycle-length` and `--cycle-work-limit` on graph generation
or context bootstrap to configure bounded cycle samples. `cycle_analysis`
explicitly reports truncation and unknown totals. A cycle sample is never the
whole-project cycle count.

`--analysis-config` supports explicit module grouping; `--boundary-config`
supports specialized module exports and dependency-kind policies. Naming-only
suspicions are investigation candidates, not confirmed policy violations.

All analysis reports separate confirmed policy violations, investigation
candidates, rejected false positives and incomplete analysis. Static references
never establish running services, duplicate databases or production failures.
Risk scores are explained structural heuristics. Generated reports are excluded
from source freshness hashes without hiding authored policy in the same folder.

See [the analysis contract](references/analysis-contract.md) for configuration
examples, field semantics, migration behavior, scanner scopes and sampling limits.
