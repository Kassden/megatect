# Operational Architecture Research

This note generalizes how Megatect can grow from static architecture evidence into operational architecture evidence. It treats the architecture books as reference material for structural reasoning, and operational sources as reference material for runtime topology, reliability, deployment, and ownership checks.

## Source Positioning

Megatect should keep two evidence layers separate:

- Static architecture: source dependencies, boundaries, components, policy/detail direction, pattern fit, and refactoring batches.
- Operational architecture: deployed/runtime topology, process ownership, environment/config provenance, backing-service targets, queue/worker health, telemetry, rollout safety, and recovery posture.

The static layer is supported by the existing local references for Richards and Martin. The operational layer should be grounded in SRE, Well-Architected, Twelve-Factor, observability, deployment-view, and team-ownership practices.

Primary operational references:

- Google SRE: SLIs/SLOs, user-centered service health, error budgets, monitoring output types, safe staged rollout, and config sanity checks.
- Twelve-Factor App: config as deploy-varying environment, backing services as attached resources, and process model.
- OpenTelemetry: traces, metrics, and logs as standard observability signals.
- Kubernetes: startup, liveness, and readiness probe semantics and cautions.
- AWS/Azure/Google Cloud Well-Architected: operational excellence, reliability, workload/component framing, and continuous improvement.
- DORA/Accelerate: delivery and operational performance measured by throughput and instability metrics.
- Team Topologies: ownership/cognitive-load model, stream-aligned/platform/enabling/complicated-subsystem teams.
- C4 and arc42: deployment/runtime views as architecture views distinct from static component views.

Reference links:

- Google SRE, Service Level Objectives: https://sre.google/sre-book/service-level-objectives/
- Google SRE, Monitoring Distributed Systems: https://sre.google/sre-book/monitoring-distributed-systems/
- Google SRE, Release Engineering: https://sre.google/sre-book/release-engineering/
- Google SRE, Production Services Best Practices: https://sre.google/sre-book/service-best-practices/
- Twelve-Factor App, Config: https://12factor.net/config
- Twelve-Factor App, Backing Services: https://12factor.net/backing-services
- Twelve-Factor App, Processes: https://12factor.net/processes
- OpenTelemetry Signals: https://opentelemetry.io/docs/concepts/signals/
- Kubernetes Probes: https://kubernetes.io/docs/concepts/workloads/pods/probes/
- AWS Well-Architected Operational Excellence: https://docs.aws.amazon.com/wellarchitected/latest/operational-excellence-pillar/welcome.html
- Azure Well-Architected Framework: https://learn.microsoft.com/en-us/azure/well-architected/what-is-well-architected-framework
- Google Cloud Well-Architected Framework: https://docs.cloud.google.com/architecture/framework
- DORA Metrics: https://dora.dev/guides/dora-metrics/
- Team Topologies Key Concepts: https://teamtopologies.com/key-concepts
- C4 Deployment Diagrams: https://c4model.com/diagrams/deployment

## Generalized Operational Architecture Concerns

Megatect should inspect these concerns for any repo, with best-effort adapters per stack:

- Runtime units: web servers, workers, schedulers, CLIs, daemons, serverless functions, cron jobs, and one-off scripts.
- Execution ownership: package scripts, Procfile, Docker Compose, Kubernetes manifests, systemd, launchd, PM2, supervisor, Vercel/Netlify/Cloudflare config, CI jobs, and deployment descriptors.
- Config provenance: env vars, `.env*`, config files, secret references, deployment environment names, config precedence, and hardcoded deploy-varying values.
- Backing services: databases, caches, queues, object stores, search/vector stores, email/SMS, external APIs, and their resource handles.
- State topology: which runtime unit reads/writes which database, schema, queue, bucket, cache, or topic.
- Async health: queue depth, pending/error/dead-letter jobs, oldest job age, retry policy, idempotency hints, poison message handling, and worker heartbeat/liveness.
- Telemetry: logging, metrics, traces, health endpoints, readiness/liveness/startup probes, SLO/SLI declarations, dashboards, alert routes, and incident runbooks.
- Deployment safety: migrations, rollout stages, canaries, rollback commands, feature flags, config sanity checks, and dev/staging/prod parity.
- Ownership: capability owners, platform/shared ownership, public interfaces, runbooks, escalation paths, and ambiguous shared modules.
- Capability mapping: map every finding to a business/runtime capability rather than only to paths.

## Deterministic Megatect Additions

Add a new operational pipeline beside the existing static pipeline:

- `architecture_operational_inventory.py`
  - Reads repo files only.
  - Detects runtime entrypoints, package scripts, worker commands, cron/scheduler definitions, deployment descriptors, container/process-manager config, env keys, backing-service references, telemetry libraries, health endpoints, migration commands, and CI deploy jobs.
  - Outputs `docs/architecture/operational-inventory.json`.

- `architecture_runtime_probe.py`
  - Read-only runtime checks, gated by explicit flags.
  - `--local-processes`: inspect running processes relevant to the repo.
  - `--docker`: inspect Docker/Compose containers if available.
  - `--kubernetes`: inspect manifests by default; live cluster checks only with an explicit kube-context flag.
  - `--db-url-env KEY`: connect only when the user supplies/approves a target; otherwise report discovered handles without connecting.
  - Outputs `docs/architecture/runtime-probe.json`.

- `architecture_operational_topology.py`
  - Joins static inventory, operational inventory, and optional runtime probe.
  - Produces a topology graph: runtime unit -> config source -> backing service -> state surface -> capability.
  - Outputs `docs/architecture/operational-topology.json` and Mermaid/DOT graph sources.

- `architecture_operational_scorecard.py`
  - Scores risk by severity, not just count.
  - Critical: mismatched DB targets, live workers writing to a different state target than readers, stale queues with no active owner, missing rollback path for migrations, credentials/config collision, no health signal for critical runtime unit.
  - High: missing worker heartbeat, no dead-letter handling, no readiness/liveness separation, hidden backing service, config scattered across formats, deploy command not represented in repo.
  - Moderate: missing dashboards/runbook, weak capability ownership, unclear scheduler owner, missing idempotency hint.
  - Outputs `docs/architecture/operational-scorecard.json`.

- `architecture_remediation_batches.py`
  - Consumes static and operational reports.
  - Groups changes into independently verifiable batches with expected risk reduction, affected capabilities, files/systems, and verification commands.
  - Outputs `docs/architecture/remediation-batches.json` and `.md`.

- `architecture_ratchet.py`
  - Stores accepted baseline counts and severity thresholds.
  - Fails only on new/worsened debt unless `--lower-baseline` is run after cleanup.
  - Tracks both static and operational debt.

## Finding Taxonomy

Reports should classify findings into stable categories:

- static.facade_bypass
- static.deep_cross_boundary_import
- static.shared_platform_import
- static.persistence_leak
- static.api_owns_policy
- static.feature_code_in_generic_shared_area
- static.cycle
- static.high_fan_in_hub
- operational.runtime_unit_unowned
- operational.config_target_ambiguity
- operational.backing_service_mismatch
- operational.queue_stale_or_unowned
- operational.worker_no_heartbeat
- operational.health_probe_missing_or_wrong
- operational.telemetry_gap
- operational.rollout_or_rollback_gap
- operational.migration_runtime_gap
- ownership.capability_unmapped
- ownership.platform_boundary_unclear

Every finding should include:

- `id`
- `category`
- `severity`
- `confidence`
- `evidence`
- `capability`
- `runtime_unit`
- `state_surface`
- `owner_hint`
- `recommended_batch`
- `verification_command`

## Risk Model

Use weighted risk rather than raw count:

- User-visible reliability impact beats import-count volume.
- Runtime/state mismatch beats static boundary smell.
- A small number of critical operational findings can outweigh hundreds of low-risk imports.
- Findings with live evidence outrank inferred findings.
- Findings attached to a capability with no owner outrank findings with a clear owner and runbook.
- Findings that affect migrations, auth, data integrity, queues, or production deploys get systemic damage radius by default.

Suggested severity mapping:

- `critical`: current or likely production data loss, lost work, stale async processing, wrong environment target, unrecoverable deploy, or broken user-visible service health.
- `high`: clear operational fragility that can turn routine changes into outages.
- `moderate`: architecture/operability debt that slows diagnosis or safe change.
- `low`: cleanup or clarity issue with limited blast radius.

## Output Model

Megatect should produce four architecture views:

- Static view: current graph, boundaries, hubs, cycles.
- Deployment view: where runtime units are supposed to run and what backs them.
- Runtime view: what is actually running and which state/services it uses.
- Capability view: product capabilities mapped to static modules, runtime units, state surfaces, telemetry, and owners.

The final summary should answer:

- What does the code architecture say?
- What does the deployment/runtime architecture say?
- Where do they disagree?
- Which capabilities are at risk?
- Which remediation batch lowers the most global risk first?

## Implementation Path

1. Add operational source references and wording guardrails.
2. Add repo-only operational inventory with fixture tests.
3. Add optional read-only runtime probes with strict flags and no default credential use.
4. Add topology joiner and operational graph output.
5. Add risk-weighted scorecard and taxonomy.
6. Add remediation batches and ratchet baseline.
7. Update context pack to include static + operational summaries when present.

## Non-Goals

- Do not make Megatect a deployment tool.
- Do not require Kubernetes, Docker, or cloud CLIs.
- Do not read secrets values; report key names, sources, and target classes only.
- Do not connect to databases or cloud accounts by default.
- Do not treat one cloud provider's Well-Architected model as the only architecture norm.
- Do not claim operational architecture support until deterministic scripts and tests exist.
