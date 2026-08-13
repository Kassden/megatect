# Source Verification

This note records what was actually verified against private local book copies. Do not commit extracted book text, screenshots, or long excerpts.

## Extraction Status

- `local-sources/Software Architecture Patterns.pdf`
  - Extracted privately to ignored local text.
  - Extraction result: 54 pages, about 12k words.
- `local-sources/Clean Architecture A Craftsman's Guide to Software Structure and Design.pdf`
  - Extracted privately to ignored local text.
  - Extraction result: 364 pages, about 89k words.

## Verified Coverage

Megatect's static architecture rubrics are supported by the extracted local sources for these topics:

- Richards, `Software Architecture Patterns`
  - Layered architecture, closed/open layers, and the architecture sinkhole risk.
  - Event-driven architecture, including mediator and broker topology distinctions.
  - Microkernel architecture, including core/plugin separation and plugin contracts.
  - Microservices architecture, including service components, distribution tradeoffs, and orchestration costs.
  - Space-based architecture, including processing units, in-memory data grids, and virtualized middleware.

- Martin, `Clean Architecture`
  - The Dependency Rule and inward source-code dependency direction.
  - Entities, use cases, interface adapters, frameworks, drivers, and composition boundaries.
  - Partial boundaries, skipped last step, one-dimensional boundaries, facades, and the main component.
  - Component principles: reuse/release equivalence, common closure, common reuse, acyclic dependencies, stable dependencies, and stable abstractions.
  - Details discipline: database, web, and frameworks as details.
  - Humble object and test boundary guidance.
  - The warning that services are not automatically architecture by being services.

## Non-Coverage

These Megatect extensions are practical repo-analysis heuristics, not direct book-derived claims:

- deterministic import graph generation
- JSON inventory and scorecard formats
- context packs and freshness states
- ratchets and baseline drift checks
- operational topology audits
- live process, queue, environment, database-target, Docker, Colima, systemd, or worker-heartbeat inspection

Operational architecture should be described separately from the static book-derived architecture rubrics.

## Wording Rule

Use precise provenance language:

- Correct: "Megatect includes original compact rubrics verified against local private copies of the listed sources."
- Correct: "Megatect's deterministic findings come from repository evidence."
- Incorrect: "Megatect has ingested the books" unless the current workflow has loaded and analyzed the specific extracted text needed for the answer.
- Incorrect: "Megatect performs operational architecture inspection" until deterministic runtime topology scripts exist.
