# Trustworthy static analysis contract

Megatect reports observations within a declared scope. Static imports, file paths,
package scripts, key names and deployment descriptors cannot establish that a
service runs, a database is duplicated or a production failure occurred.

## Four dispositions

Every analysis report carries these buckets, either under `findings` or as explicit
top-level fields for compatibility with operational `findings` arrays:

- `confirmed_policy_violations`: a resolved static dependency matches an explicit
  configured rule. This confirms the policy match, not a runtime defect.
- `investigation_candidates`: naming heuristics, sampled cycles without an acyclic
  policy, inferred topology and structural risk signals requiring investigation.
- `false_positives`: a naming-based candidate rejected by an explicit export policy,
  with its reason retained. This is not a count of all possible false positives.
- `incomplete_analysis`: unsupported syntax/resolution, missing inputs, bounded
  searches, parse failures and unverified runtime conclusions.

Empty buckets mean no findings recorded. They do not certify absence. Missing
legacy metadata means unknown coverage, never a clean pass. `violations` and
`count` in boundary reports now include only explicit policy matches; exit 1 is
reserved for those matches. Candidate-only reports exit 0 and retain their gaps.

## Configuring a scan

```sh
python3 scripts/architecture_context_bootstrap.py /path/to/repo \
  --max-cycles 200 --max-cycle-length 30 --cycle-work-limit 1000000 \
  --analysis-config architecture-analysis.json \
  --boundary-config architecture-boundaries.json
```

The same graph flags work directly on `architecture_diagrams.py`. All bounds must
be positive integers. Defaults remain 50 reported samples, 12 distinct nodes per
cycle and 200000 edge visits per search. Higher bounds may increase time sharply;
the work budget bounds exploration, not total repository IO or wall-clock time.

Example `architecture-analysis.json`:

```json
{
  "module_groups": {
    "web-ui": ["src/app/**", "src/components/**"],
    "data-access": ["src/lib/database/**"],
    "deployment": ["infra/**", "deploy/**"],
    "maintenance": ["scripts/**"]
  }
}
```

Explicit groups override discovery. Overlapping groups are rejected. Unmatched
files use the existing systems-root discovery; files outside it are separated as
`outside:<top-level-directory>` rather than one `_root` bucket. Use explicit groups
for finer distinctions within a shared top-level directory. Classification is an
analysis choice, not automatically accepted architecture policy.

Example `architecture-boundaries.json`:

```json
{
  "module_exports": {
    "data-access": {"entrypoints": ["src/lib/database/client.ts", "src/lib/database/types.ts"]}
  },
  "public_entrypoints": {"legacy-module": ["src/systems/legacy-module/index.ts"]},
  "forbidden_imports": [{"from": "src/domain/**", "to": "src/app/**"}],
  "acyclic": true,
  "dependency_kinds": ["runtime", "re-export"]
}
```

`module_exports` accepts pattern arrays or objects containing exactly
`entrypoints`; it takes precedence over legacy `public_entrypoints`. An explicit
empty array exports nothing. Object typos are rejected rather than becoming
deny-all. Unconfigured modules use index/__init__ only as an advisory convention.
Policies describe repository target paths, not automatic Node package exports
resolution. `dependency_kinds` defaults to all kinds, including unknown legacy
edges; filtering changes the policy graph and its cycle search. No module export
policy or acyclic requirement is invented from the scan itself.

## Cycles and semantics

`edges` and `cycles` remain compatible arrays. A cycle array is always a bounded
sample; consult its accompanying `cycle_analysis`. It includes `reported_count`,
`max_cycles`, `max_length`, `truncated`, `complete`, `total_count`, `lower_bound`,
`work_limit`, `work_used` and `reasons`. One additional discovered cycle witnesses
sample truncation. Exactly hitting the cap does not by itself prove truncation.
A path-bound prune or exhausted work budget makes the total unknown (`null`), even
when no cycle was recorded. `complete` applies only to enumeration of the resolved
input graph, not compiler-complete source or runtime coverage.

Cycle enumeration first prunes acyclic paths using iterative strongly connected
components (linear graph preprocessing outside the enumeration work budget).
It then uses deterministic iterative directed simple-cycle DFS, rooted at
the lexical minimum node to avoid rotational duplicates; self cycles are included.
Each of file, system, runtime-capable and type-only views has separate sampling
metadata. Mixed cycles remain visible in the combined graph and boundary findings
list their dependency kinds. No runtime impact is inferred from a static cycle.

`edge_details` distinguishes `runtime`, `type-only`, `re-export` and
`type-re-export`. Value re-exports belong to the runtime-capable view but compiler
settings and emitted code determine actual loading. Mixed named imports retain a
runtime edge. Python `TYPE_CHECKING` guards are recognized in common forms; Python
symbol binding, arbitrary guards and dynamic execution are not evaluated.
Imported Python submodule candidates carry unresolved binding status; those edges
and cycles that depend on them cannot confirm policy violations.

JS/TS extraction is lexical and Python extraction uses AST. Comment/string tokens
are not executable import statements. Known limitations include template
interpolations, nonliteral imports, custom aliases, package export conditions,
compiler-dependent emit, and Python dynamic binding. `unresolved_imports` lists
source, line, specifier, kind and reason, including external-or-unresolved bare
imports. A bare external reference is not automatically a missing dependency.
Graph `coverage.complete` stays false for this approximate portable scanner.

## Scope and count comparison

Every result exposes methodology: scanner, scope, algorithm, exclusions, limits,
completeness and evidence boundary. Compare counts only under matching contracts.

| Result | Count unit and algorithm | Bounds and exclusions |
| --- | --- | --- |
| Canonical sources | Filename and ADR-status ranking, source hashes and same-kind claim candidates | First 40 headings, 10 sections, 900 characters per section; generated outputs excluded before discovery |
| Source inventory | Files, path-pattern route/worker/schema candidates, manifest and import/config references | First 20000 text characters; docs list 200; build/dependency/VCS/task artifacts excluded |
| Dependency graph | Unique resolved file edges; system groups; directed simple-cycle samples | Python and JS/TS suffixes only; import declarations and kinds separate from deduplicated edges; three search bounds; top 20 hubs |
| Boundary policy | Matching configured rules per static declaration; advisory naming candidates separately | Supplied graph coverage inherited; optional dependency-kind filter; bounded policy-graph cycle samples; CLI displays first 50 confirmed matches |
| Structural scorecard | Weighted structural observations | Cycle sample contributes at most 8 points; degree thresholds, integration references, worker/route presence and group count; not calibrated defect probability |
| Pattern fit | Advisory pattern recommendations from inventory and score | First 8 route/worker evidence paths; requires product and operational review |
| Operational inventory | Path/script declarations, env key names, backing and telemetry references | First 80000 characters; read/decode/truncation gaps listed; operational docs selected by path; no secret values or target identity resolution |
| Operational topology | Source co-occurrence and key-class inferred edges | JSON edges uncapped; Mermaid displays 120 with omitted count; optional local probe is a bounded observation, not production validation |
| Operational scorecard | Deduplicated category/evidence candidates | Severity weights 1/2/4/8 and tier thresholds explicitly reported; candidates can overlap; multiple DB key names mean ambiguity |
| Amendment proposal | Proposed changes against supplied canonical sources | Source summaries 600 characters; proposals never become policy without guarded promotion |
| Remediation batches | Grouped policy matches or investigation work | Static batch items 50; amendment items 20; displayed item truncation explicit; prioritization signals are not promised defect reduction |
| Context pack | Compact read view over source reports | First 8 disposition examples, 80 system edges, 8 files per system, top 10 hubs and bounded integration examples; underlying JSON remains authoritative for scan details |

Scores expose formulas/contributions and tier thresholds. A high structural tier
is a prioritization heuristic, not a confirmed defect or operational incident.
Missing metadata is unknown, even if an input report contains a numeric score.

## Freshness

The manifest contains exact generated-output exclusions and per-file source
hashes. Generated context/manifest/report files, including custom output paths,
are excluded from source freshness checks and from scanner inputs before discovery or conflict generation; arbitrary authored docs/policies in
the same directories remain included. Generated graph filenames with .mmd/.dot/.svg extensions are also excluded; source files with similar names are preserved. Task/runtime output directories `.mega`
and `.megatect` and usual dependency/build/VCS directories are excluded.
Canonical authored sources retain independent hashes. Regeneration cannot make
itself stale; source edits, additions and deletions still invalidate the snapshot.
This is source freshness, not report integrity: artifact hashes are separately
retained. Native runtime probes and production validation remain opt-in.

## Basis for the design

- [TypeScript module reference](https://www.typescriptlang.org/docs/handbook/modules/reference.html): type erasure and resolution depend on syntax and compiler settings.
- [Node package entrypoints](https://nodejs.org/api/packages.html#package-entry-points): explicit exports and subpath entrypoints are valid.
- [NetworkX simple cycles](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.cycles.simple_cycles.html): directed elementary-cycle semantics and length bounds. Megatect keeps its portable standard-library implementation; it does not claim to implement NetworkX's algorithm.
