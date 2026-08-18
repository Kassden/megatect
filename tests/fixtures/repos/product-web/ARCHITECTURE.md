# Product Web Architecture

## Direction

Use a modular monolith with explicit application services and adapter boundaries.

## Boundaries

- UI routes call application services.
- Application services own workflow orchestration.
- Infrastructure adapters own external APIs.
