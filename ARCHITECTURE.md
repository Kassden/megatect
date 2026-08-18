# Megatect Architecture

## Purpose

Megatect is a deterministic architecture evidence pipeline for coding agents. It inspects a target repository, generates compact structural and operational evidence, discovers human-authored product and architecture direction, and gives future agents a trustworthy context baseline before they plan or edit.

Megatect does not decide product ownership silently. It exposes evidence, drift, uncertainty, and reviewable amendment proposals.

## Pipeline

1. Canonical source discovery: find product, requirements, architecture, ADR, agent-instruction, design, operations, README, and supporting documents.
2. Inventory and evidence: classify stacks, entry points, manifests, imports, config, integrations, docs, and source candidates.
3. Graph and boundary analysis: build dependency indexes, system summaries, cycles, hubs, and boundary reports.
4. Risk and pattern analysis: produce scorecards and advisory pattern fit with evidence, counter-evidence, and missing evidence.
5. Context packing: write a compact `CONTEXT.md` that separates accepted direction from generated observations.
6. Freshness checking: compare commit, source hashes, artifact hashes, and canonical-source hashes to decide whether context can be reused.
7. Amendment workflow: generate non-destructive architecture amendments when evidence and canonical direction drift.
8. Explicit promotion: apply accepted amendments only with hash validation, target allowlisting, patch preview, and post-write readback.

## Artifact Taxonomy

- Canonical: human-authored `ARCHITECTURE.md`, `PRODUCT.md`, `PRD.md`, accepted ADRs, and explicit repository configuration.
- Instructional: `AGENTS.md`, `CLAUDE.md`, `SKILL.md`, and agent routing files.
- Supporting: README files, general docs, operations notes, design docs, and dependency manifests.
- Generated evidence: inventories, graphs, scorecards, context manifests, remediation reports, and pattern-fit artifacts.
- Proposed policy: architecture amendments and governance proposals.

Generated evidence can support a recommendation but cannot become accepted policy without explicit human review or promotion.

## Trust Boundaries

Megatect records provenance for architecture claims. A claim from a canonical file receives higher authority than an inferred claim from code shape. A keyword mention is evidence of vocabulary only; it is not proof of a runtime integration.

Conflicts are surfaced with both sides cited. Megatect must not resolve material product, ownership, security, or deployment decisions by guessing.

## Schemas

Generated JSON artifacts use additive schemas. Readers must tolerate missing newer fields. Writers should emit stable ordering and `schema_version` where Megatect owns the artifact.

`canonical-sources.json` records source kind, authority, precedence, content hash, headings, selected sections, status, and rationale.

Evidence records contain claim, category, status, confidence, sources, counter-evidence, and missing evidence.

## Compatibility

Existing command names and default output paths are public contracts. New options may be added, but existing invocation forms must keep working unless a documented migration exists.

Existing JSON keys must remain available when possible. New fields should not change the meaning of old fields.

## Failure Behavior

Megatect fails loudly when a required stage cannot produce trustworthy output. Bootstrap must not print successful context readiness after a failed required stage.

Corrupt, missing, unreadable, or stale artifacts should produce deterministic diagnostics. Non-Git repositories fall back to file hashing where possible.

## Repository Conventions

Target repository conventions outrank generic examples. Governance proposals must derive examples from detected stack, package layout, public entry points, and accepted direction. Python, Rust, Go, CLI, library, worker, and mixed repositories must not receive unconditional TypeScript layout advice.

## Extension Rules

- Add shared mechanisms before adding parallel one-off detectors.
- Prefer manifest parsers, AST/import parsing, config evidence, and generated artifact contracts over text heuristics.
- Keep context compact and bounded.
- Redact secret-looking values.
- Keep runtime probes opt-in and read-only by default.

## Verification

Every pipeline change needs focused tests plus public CLI coverage. Context changes require fixture readback. Freshness changes require mutation tests. Output-producing workflows require final artifact readback, not file creation alone.

## Non-Goals

- No live cloud, database, or queue probing by default.
- No LLM-required summarization for correctness.
- No automatic rewrite of canonical architecture files.
- No universal repository layout or architecture pattern prescription.
