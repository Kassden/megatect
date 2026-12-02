---
schema_version: 1
decision_id: "analysis-contract"
event_id: "devt-814f2c7208b54084a3c7d8af2e3206f5"
task_id: "megatect-trust-20261202"
plan: "/Users/milkingthesun/Projects/.mega/megatect-trust-20261202/PLAN.md"
plan_sha256: "940f79594e9b5daeb6c1cae569db0b244737e6e0bd970b10b8fe62decbc76884"
phase: "1"
subphase: "1.1"
kind: "architecture"
status: "accepted"
timestamp: "2026-12-02T05:42:39.359402+00:00"
durable: true
supersedes: null
evidence_refs: []
state_event_ids: []
---

# analysis-contract: How should bounded static analysis express certainty?

## Context and question

How should bounded static analysis express certainty?

## Decision

Keep legacy graph arrays with explicit bounded-search metadata and four dispositions; confirm only explicit configured policy matches

## Rationale

Fixes observed false totals and inferred policy without forcing a compiler dependency into the portable scanner

## Alternatives considered

- Full compiler plus exhaustive enumeration: incompatible with current portable tool and still needs resource limits
- Only wording disclaimers: downstream JSON would retain false certainty

## Assumptions

- Consumers can migrate to additive metadata; legacy inputs must stay unknown

## Self-critique

Lexical analysis still misses compiler-dependent edges and must never claim full semantic coverage

## Disconfirming evidence

No counterexample yet; unsupported imports could expose misleading classifications

## Cheapest disconfirming test

Adversarial fixtures for semantic imports, bounded cycle search, missing imports and end-to-end Cortex reports

## Consequences and tradeoffs

Bounded predictable work and explicit uncertainty instead of exhaustive totals

## Reversibility

Retain arrays and allow future AST scanner to populate same evidence contract

## Follow-up triggers

Revisit parser when compiler-specific unresolved imports dominate coverage
