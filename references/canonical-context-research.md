# Canonical Architecture Context Research

Access date: 2026-08-18.

## Selected Sources

- ISO/IEC/IEEE 42010:2022, "Software, systems and enterprise - Architecture description", https://www.iso.org/standard/74393.html
- C4 model official site, https://c4model.com/ and https://c4model.com/diagrams
- Markdown Architectural Decision Records, https://adr.github.io/madr/ and https://github.com/adr/madr
- Government Digital Service, "Documenting architecture decisions", https://gds-way.digital.cabinet-office.gov.uk/standards/architecture-decisions.html
- JSON Schema, "Dialect and vocabulary declaration", https://json-schema.org/understanding-json-schema/reference/schema
- Python Packaging User Guide, "Writing your pyproject.toml", https://packaging.python.org/en/latest/guides/writing-pyproject-toml/
- Go Modules Reference and go.mod reference, https://go.dev/ref/mod and https://go.dev/doc/modules/gomod-ref
- Cargo Book, "The Manifest Format", https://doc.rust-lang.org/cargo/reference/manifest.html

## Standards-Backed Requirements

### Architecture Description Is Not Architecture Itself

ISO/IEC/IEEE 42010 separates the architecture of an entity from an architecture description that expresses it. Megatect must therefore label generated `CONTEXT.md`, scorecards, diagrams, and amendment proposals as descriptions or observations, not as accepted architecture.

Implementation consequence: every generated context must distinguish human-approved direction from generated evidence.

Test consequence: context-pack tests must fail if generated scorecard or pattern-fit claims appear under accepted policy sections.

### Architecture Views Need Purpose And Stakeholders

C4 uses hierarchical abstractions and diagrams so different audiences can inspect different levels of detail. Megatect should preserve compact system, container/runtime, component/module, and code-edge evidence without forcing every repo into all views.

Implementation consequence: Megatect emits structural and operational evidence only when present, keeps sections bounded, and does not require rendered diagrams.

Test consequence: fixture tests assert compact section budgets and tolerate missing optional graph or operational artifacts.

### Decisions Need Status And Supersession

MADR and ADR practice treat decision status as material. Accepted decisions can constrain future architecture; rejected, deprecated, or superseded records remain historical evidence.

Implementation consequence: canonical-source discovery parses ADR status conservatively and prevents rejected or superseded ADRs from outranking current `ARCHITECTURE.md`.

Test consequence: fixtures include accepted, rejected, and superseded ADRs and assert precedence.

### Machine Contracts Need Explicit Versions

JSON Schema uses the `$schema` keyword to declare a dialect. Megatect does not need a full JSON Schema dependency for this first implementation, but generated artifacts need explicit schema versions and additive readers.

Implementation consequence: new artifacts include `schema_version`; existing artifact readers tolerate missing new fields.

Test consequence: context-check and pattern-fit tests include old manifests and legacy records.

### Package Manifests Are Primary Dependency Evidence

Python `pyproject.toml`, Go `go.mod`, Rust `Cargo.toml`, and Node `package.json` are maintained toolchain entry points for dependency and convention evidence. Free-text keyword matches are weaker than declared dependencies, imports, runtime scripts, and config files.

Implementation consequence: inventory and governance prefer manifests and parsed imports/config over keyword scans.

Test consequence: keyword-only fixtures must not produce confirmed runtime integrations or drive architecture-pattern recommendations.

## Megatect-Specific Design Choices

- Use deterministic standard-library parsing first. Add dependencies only when fixture failures prove a need.
- Use bounded Markdown heading extraction instead of full-document copying.
- Preserve relative paths and source hashes for every canonical source record.
- Treat source conflicts as findings, not decisions.
- Keep pattern-fit output advisory and evidence-backed.
- Make architecture amendment generation non-destructive by default.
- Require explicit promotion with current source hash validation and readback.

## Rejected Mechanisms

- LLM-only summarization: rejected because it cannot provide deterministic hashes, source boundaries, or repeatable freshness checks.
- Keyword-only integration truth: rejected because detector vocabulary and documentation examples create false runtime claims.
- Automatic canonical-file rewrite: rejected because generated evidence is not product authority.
- Raw-count pattern recommendation: rejected because static complexity alone does not prove distribution, eventing, or ownership pressure.
- Universal TypeScript layout prescriptions: rejected because Megatect must support Python, Rust, Go, JavaScript/TypeScript, CLIs, libraries, workers, and mixed repositories.

## Implementation Contract

- `canonical-sources.json` owns discovered human and generated source metadata.
- `architecture_evidence.py` owns confidence, provenance, counter-evidence, and missing-evidence records.
- `CONTEXT.md` is a compact evidence cache; `ARCHITECTURE.md`, product docs, and accepted ADRs are canonical inputs.
- Context freshness must classify canonical-source drift above ordinary docs drift.
- Amendment proposals are review artifacts until explicitly promoted.
