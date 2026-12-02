#!/usr/bin/env python3
"""Pack Megatect artifacts into a compact canonical architecture context."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import architecture_canonical_sources  # noqa: E402
import architecture_report  # noqa: E402

SKIP_DIRS = {".mega", ".megatect", ".git", ".hg", ".next", ".turbo", ".venv", "__pycache__", "build", "coverage", "dist", "node_modules", "target", "venv"}
HASH_SUFFIXES = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".go", ".rs", ".java", ".kt", ".rb", ".php", ".cs", ".swift", ".toml", ".json", ".yaml", ".yml", ".sql", ".prisma", ".md", ".mdx", ".rst", ".txt"}


def read_json(path: str | Path | None) -> dict:
    if not path:
        return {}
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def git_value(root: Path, args: list[str]) -> str:
    try:
        return subprocess.check_output(["git", "-C", str(root), *args], text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def rel(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


GENERATED_NAMES = {
    "inventory.json", "architecture-index.json", "boundary-report.json", "scorecard.json", "scorecard.md",
    "pattern-fit.json", "canonical-sources.json", "operational-inventory.json", "operational-topology.json",
    "operational-inventory.md", "operational-topology.md",
    "operational-topology.mmd", "operational-scorecard.json", "operational-scorecard.md",
    "remediation-batches.json", "remediation-batches.md", "architecture-amendment.json", "architecture-amendment.md",
    "CONTEXT.md", "context-manifest.json",
}


def generated_paths(repo: Path, output_dirs=(), paths=()) -> list[str]:
    """Exact tool-owned outputs; never exclude a whole documentation directory."""
    candidates = [repo / "docs/architecture" / name for name in GENERATED_NAMES]
    candidates.append(repo / "docs/architecture-graphs/architecture-index.json")
    for directory in output_dirs:
        directory = Path(directory)
        if not directory.is_absolute():
            directory = repo / directory
        candidates.extend(directory / name for name in GENERATED_NAMES)
    candidates.extend(Path(path) if Path(path).is_absolute() else repo / path for path in paths if path)
    result = set()
    for path in candidates:
        try:
            result.add(path.resolve().relative_to(repo.resolve()).as_posix())
        except ValueError:
            pass
    return sorted(result)


def iter_hash_files(root: Path, exclusions=None) -> list[Path]:
    excluded = set(generated_paths(root) if exclusions is None else exclusions)
    files: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        parts = path.relative_to(root).parts
        if any(part in SKIP_DIRS for part in parts) or rel(path, root) in excluded:
            continue
        if path.suffix in HASH_SUFFIXES or path.name in {"Dockerfile", "Makefile"}:
            files.append(path)
    return sorted(files)


def source_file_hashes(root: Path, exclusions=None) -> dict[str, str]:
    return {rel(path, root): hashlib.sha256(path.read_bytes()).hexdigest() for path in iter_hash_files(root, exclusions)}


def source_files_hash(root: Path, exclusions=None) -> str:
    digest = hashlib.sha256()
    for path in iter_hash_files(root, exclusions):
        digest.update(rel(path, root).encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def current_canonical_sources(repo: Path, exclusions) -> dict:
    data = architecture_canonical_sources.discover(repo)
    data["sources"] = [item for item in data.get("sources", []) if item["path"] not in exclusions]
    return data


def file_hash(path: str | Path | None) -> str | None:
    if not path:
        return None
    p = Path(path)
    if not p.exists():
        return None
    return hashlib.sha256(p.read_bytes()).hexdigest()


def first(items: list, limit: int) -> list:
    return list(items or [])[:limit]


def artifact_hashes(paths: dict[str, str | None]) -> dict[str, str]:
    hashes = {}
    for name, path in paths.items():
        value = file_hash(path)
        if value:
            hashes[name] = value
    return hashes


def load_canonical_sources(repo: Path, path: str | Path | None) -> dict:
    data = read_json(path)
    return data if data else architecture_canonical_sources.discover(repo)


def canonical_source_hashes(canonical_sources: dict) -> dict[str, str]:
    return {item["path"]: item["content_hash"] for item in canonical_sources.get("sources", [])}


def canonical_sources_hash(canonical_sources: dict) -> str:
    payload = json.dumps(canonical_source_hashes(canonical_sources), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def cite(source: dict) -> str:
    return f"`{source.get('path')}` ({source.get('authority')}, {source.get('status')})"


def section_text(source: dict, max_chars: int = 700) -> str:
    excerpts = []
    for section in source.get("selected_sections", [])[:8]:
        excerpt = " ".join(str(section.get("excerpt", "")).split())
        if excerpt:
            excerpts.append(f"{section.get('heading', 'Section')}: {excerpt}")
    return (" | ".join(excerpts) or "No excerpt captured.")[:max_chars]


def append_canonical_section(lines: list[str], title: str, sources: list[dict], kinds: set[str]) -> None:
    lines.extend(["", f"## {title}", ""])
    selected = [item for item in sources if item.get("kind") in kinds and item.get("authority") in {"canonical", "accepted-decision"}]
    if not selected:
        lines.append("- No accepted source found.")
        return
    for item in selected[:8]:
        lines.append(f"- Source: {cite(item)}")
        lines.append(f"  - {section_text(item)}")


def infer_repo_root(inventory: dict, index: dict, fallback: Path) -> Path:
    for data in (inventory, index):
        value = data.get("root")
        if value:
            return Path(str(value)).resolve()
    return fallback.resolve()


def report_context(lines: list[str], label: str, report: dict) -> None:
    """Keep scanner uncertainty visible when compacting artifacts."""
    method = report.get("methodology", report.get("method", report.get("analysis_contract", report.get("contract"))))
    if not method and "scanner" in report:
        method = {key: report[key] for key in ("scanner", "scope", "algorithm", "exclusions", "limits", "limitations") if key in report}
    if isinstance(method, dict):
        lines.append(f"- {label} method and source limits: `{json.dumps(method, sort_keys=True)}`")
    else:
        lines.append(f"- {label} method/completeness: unknown (legacy or absent metadata); no pass established.")
    for key in ("completeness", "limitations", "incomplete_analysis", "upstream_analysis", "scoring", "score_model"):
        if key in report:
            lines.append(f"- {label} {key}: `{json.dumps(report[key], sort_keys=True)}`")
    findings = report.get("findings")
    if isinstance(findings, dict) and all(bucket in findings for bucket in architecture_report.BUCKETS):
        buckets = findings
    elif all(bucket in report for bucket in architecture_report.BUCKETS):
        buckets = {bucket: report[bucket] for bucket in architecture_report.BUCKETS}
    elif isinstance(findings, list):
        buckets = architecture_report.dispositions(findings, report.get("incomplete_analysis") if isinstance(report.get("incomplete_analysis"), list) else None)
        if not method:
            buckets["incomplete_analysis"].append({"reason": "Legacy finding method/completeness unknown; no pass established"})
    else:
        buckets = architecture_report.dispositions(incomplete=["Legacy or absent finding dispositions; conclusions unknown"])
        for item in report.get("violations", []):
            buckets["investigation_candidates"].append({**item, "reason": "Legacy violation without disposition; requires review"})
    for bucket in architecture_report.BUCKETS:
        items = buckets.get(bucket, [])
        lines.append(f"- {label} {bucket}: {len(items)} recorded (empty does not prove absence).")
        for item in first(items, 8):
            lines.append(f"  - `{json.dumps(item, sort_keys=True)}`")
        if len(items) > 8:
            lines.append(f"  - {len(items) - 8} more; consult source report.")


def markdown(repo: Path, inventory: dict, index: dict, scorecard: dict, boundary: dict, pattern_fit: dict, operational_inventory: dict, operational_topology: dict, operational_scorecard: dict, remediation_batches: dict, canonical_sources: dict, pending_amendment: dict, manifest: dict) -> str:
    systems = index.get("systems", {})
    system_edges = index.get("system_edges", [])
    hubs = index.get("top_hubs", {})
    patterns = pattern_fit.get("patterns", {})
    lines = [
        "# Canonical Architecture Context",
        "",
        "This file is generated by Megatect. Read it before broad repo discovery, then inspect only the files needed to confirm current drift.",
        "",
        "Generated observations below are evidence, not accepted policy. Human-authored product, architecture, and accepted ADR sources are labeled separately.",
        "",
        "## Provenance",
        "",
        f"- Repo: `{repo}`",
        f"- Branch: `{manifest['generated_branch']}`",
        f"- Commit: `{manifest['generated_commit']}`",
        f"- Commit time: `{manifest['generated_at']}`",
        f"- Source hash: `{manifest['source_files_hash']}`",
        f"- Canonical sources hash: `{manifest['canonical_sources_hash']}`",
        "",
        "## Source Authority",
        "",
    ]
    sources = canonical_sources.get("sources", [])
    if sources:
        for item in sources[:20]:
            lines.append(f"- {cite(item)}: {item.get('rationale', '')}")
    else:
        lines.append("- No product or architecture source candidates found.")
    conflicts = canonical_sources.get("conflicts", [])
    if conflicts:
        lines.extend(["", "## Source Conflicts", ""])
        for conflict in conflicts[:10]:
            srcs = ", ".join(f"`{p}`" for p in conflict.get("sources", []))
            lines.append(f"- {conflict.get('kind')}: {srcs} - {conflict.get('reason')}")
    append_canonical_section(lines, "Canonical Product Direction", sources, {"product", "requirements"})
    append_canonical_section(lines, "Accepted Architecture Direction", sources, {"architecture", "adr"})
    lines.extend([
        "",
        "## Core Workflows And Capabilities",
        "",
    ])
    product_sources = [item for item in sources if item.get("kind") in {"product", "requirements"} and item.get("authority") == "canonical"]
    if product_sources:
        for item in product_sources[:3]:
            matched = [section for section in item.get("selected_sections", []) if "workflow" in str(section.get("heading", "")).lower() or "capabil" in str(section.get("heading", "")).lower()]
            if matched:
                for section in matched[:3]:
                    lines.append(f"- From `{item.get('path')}` `{section.get('heading')}`: {' '.join(str(section.get('excerpt', '')).split())[:500]}")
            else:
                lines.append(f"- From `{item.get('path')}`: {section_text(item, 500)}")
    else:
        lines.append("- No canonical workflow source found.")
    lines.extend(["", "## Invariants And Protected Behaviors", ""])
    invariant_found = False
    for item in product_sources[:3]:
        for section in item.get("selected_sections", []):
            if any(word in str(section.get("heading", "")).lower() for word in ("invariant", "protected", "constraint")):
                invariant_found = True
                lines.append(f"- From `{item.get('path')}` `{section.get('heading')}`: {' '.join(str(section.get('excerpt', '')).split())[:500]}")
    if not invariant_found:
        lines.append("- No explicit invariant source found.")
    lines.extend(["", "## Known Debt And Open Decisions", ""])
    lines.append("- Source conflicts require human review before generated evidence can become policy." if conflicts else "- No canonical source conflicts detected.")
    if pending_amendment.get("amendments"):
        lines.append(f"- Pending architecture amendment proposal: `{pending_amendment.get('status', 'unknown')}` with {len(pending_amendment.get('amendments', []))} proposed amendment(s).")
    lines.extend([
        "",
        "## Repo Shape",
        "",
        f"- Files inventoried: {inventory.get('files', index.get('files', 0))}",
        f"- Stacks: {', '.join(inventory.get('stacks', [])) or 'unknown'}",
        f"- Systems: {len(systems)}",
        f"- File edges: {index.get('file_edges', len(index.get('edges', [])))}",
        f"- Cycles reported (sample): {len(index.get('cycles', []))}; total: {index.get('cycle_analysis', {}).get('total_count') if index.get('cycle_analysis', {}).get('complete') is True else 'unknown'}",
        f"- Heuristic risk tier (static ranking, not measured health): {scorecard.get('risk_tier', 'unknown') if scorecard.get('methodology') or scorecard.get('method') or scorecard.get('analysis_contract') else 'unknown (legacy or absent method)'}",
        "",
        "## Entry Points And Integration Surfaces",
        "",
    ])
    for label, key, limit in [
        ("Entrypoints", "entrypoints", 30),
        ("API routes", "api_routes", 40),
        ("Workers/jobs", "workers", 30),
        ("Schemas/models", "schemas", 30),
        ("Configs", "configs", 30),
    ]:
        values = first(inventory.get(key, []), limit)
        lines.append(f"- {label}: {', '.join(f'`{v}`' for v in values) if values else 'none detected'}")
    report_context(lines, "Inventory", inventory)
    lines.append(f"- Integrations: {', '.join(inventory.get('integrations', [])) or 'none detected'}")
    if inventory.get("integration_evidence"):
        lines.append("- Integration evidence:")
        for item in first(inventory.get("integration_evidence", []), 12):
            lines.append(f"  - `{item.get('claim')}`: {item.get('status')} confidence={item.get('confidence')}")
    lines.extend(["", "## Systems", ""])
    if systems:
        for name, files in sorted(systems.items()):
            examples = ", ".join(f"`{v}`" for v in first(files, 8))
            suffix = f" ({max(len(files) - 8, 0)} more)" if len(files) > 8 else ""
            lines.append(f"- `{name}`: {len(files)} files" + (f"; {examples}{suffix}" if examples else ""))
    else:
        lines.append("- No systems detected.")
    lines.extend(["", "## Dependency Graph Summary", ""])
    analysis = index.get("cycle_analysis", {})
    lines.append(f"- Cycle analysis: `{json.dumps(analysis, sort_keys=True)}`" if analysis else "- Cycle analysis bounds, truncation and completeness: unknown (legacy input); sample is not a total.")
    coverage = index.get("coverage", {})
    lines.append(f"- Import coverage: `{json.dumps(coverage, sort_keys=True)}`" if coverage else "- Import coverage, unresolved imports and parse errors: unknown (legacy input).")
    kinds = {}
    for edge in index.get("edge_details", []):
        kind = edge.get("kind", "unknown")
        kinds[kind] = kinds.get(kind, 0) + 1
    lines.append(f"- Static edge kinds: `{json.dumps(kinds, sort_keys=True)}`; type-only/type-re-export edges do not establish runtime dependencies.")
    lines.append("- Source limits: portable static extraction is not compiler-complete resolution; unsupported syntax, aliases and dynamic imports can leave missing edges. No live runtime verified.")
    report_context(lines, "Graph", index)
    if system_edges:
        lines.extend(f"- `{src}` -> `{dst}`" for src, dst in first(system_edges, 80))
    else:
        lines.append("- No cross-system edges detected.")
    lines.extend(["", "## Hotspots", ""])
    incoming = hubs.get("incoming", []) if isinstance(hubs, dict) else []
    outgoing = hubs.get("outgoing", []) if isinstance(hubs, dict) else []
    lines.append("- High incoming: " + (", ".join(f"`{h.get('node')}` ({h.get('count')})" for h in first(incoming, 10)) or "none"))
    lines.append("- High outgoing: " + (", ".join(f"`{h.get('node')}` ({h.get('count')})" for h in first(outgoing, 10)) or "none"))
    lines.extend(["", "## Boundaries And Risks", ""])
    report_context(lines, "Boundary", boundary)
    report_context(lines, "Heuristic scorecard", scorecard)
    lines.append("- Score tiers and pattern fits are heuristic prioritization; inputs depend on scope, exclusions, import semantics and bounded cycle coverage. Compare only matching scanner contracts.")
    for rec in scorecard.get("recommendations", []):
        lines.append(f"- Heuristic recommendation (requires verification): {rec}")
    lines.extend(["", "## Pattern Fit", ""])
    report_context(lines, "Pattern fit", pattern_fit)
    if patterns:
        for name, info in sorted(patterns.items()):
            lines.append(f"- Heuristic pattern `{name}`: {info.get('fit', 'unknown')} confidence={info.get('confidence', 'unknown')} - {info.get('reason', '')}")
            if info.get("missing_evidence"):
                lines.append(f"  - Missing evidence: {', '.join(info.get('missing_evidence', []))}")
    else:
        lines.append("- No pattern-fit artifact supplied.")
    if operational_inventory or operational_scorecard:
        lines.extend(["", "## Operational Architecture", ""])
        lines.append("- Static declarations only: no process health, deployed topology, duplicate databases or production failures have been verified.")
        report_context(lines, "Operational inventory", operational_inventory)
        report_context(lines, "Operational topology", operational_topology)
        report_context(lines, "Operational scorecard", operational_scorecard)
        summary = operational_scorecard.get("summary", {})
        lines.append(f"- Static operational heuristic risk tier: {operational_scorecard.get('risk_tier', 'unknown') if operational_scorecard.get('methodology') else 'unknown (legacy or absent method)'}")
        lines.append(f"- Runtime unit declarations (not verified running): {summary.get('runtime_units', len(operational_inventory.get('runtime_units', [])))}")
        lines.append(f"- Deployment descriptors: {summary.get('deployment_descriptors', len(operational_inventory.get('deployment_descriptors', [])))}")
        lines.append(f"- Config/env keys: {summary.get('env_keys', len(operational_inventory.get('env_keys', [])))}")
        lines.append(f"- Backing-service references (not verified instances): {summary.get('backing_services', len(operational_inventory.get('backing_services', [])))}")
        lines.append(f"- Telemetry declarations (not verified live signals): {summary.get('telemetry_signals', len(operational_inventory.get('telemetry_signals', [])))}")
        findings = operational_scorecard.get("findings", [])
        if isinstance(findings, list) and findings:
            lines.append("- Static operational candidates (legacy findings are unverified):")
            lines.extend(f"  - {item.get('severity', 'unknown')} `{item.get('category', 'unknown')}`: {item.get('evidence', '')}" for item in first(findings, 8))
        mismatches = operational_topology.get("mismatches", [])
        if mismatches:
            lines.append("- Static topology candidates (not verified runtime mismatches):")
            lines.extend(f"  - {item.get('severity', 'unknown')} `{item.get('category', 'unknown')}`: {item.get('evidence', '')}" for item in first(mismatches, 8))
        report_context(lines,"Remediation batches",remediation_batches)
        report_context(lines,"Amendment proposal",pending_amendment)
        batches = remediation_batches.get("batches", [])
        if batches:
            lines.append("- First remediation batches:")
            lines.extend(f"  - `{item.get('id', '')}`: {item.get('title', '')} ({item.get('severity', 'unknown')})" for item in first(batches, 5))
    lines.extend(["", "## Agent Routing Rule", ""])
    lines.append("- For architecture, repo-wide debugging, and large refactors: run `architecture_context_check.py` first.")
    lines.append("- If freshness is `fresh` or `usable-with-drift`, use this file as the repo baseline and inspect only changed or task-specific files.")
    lines.append("- If freshness is `needs-light-refresh`, refresh the context pack when cheap; otherwise read this file plus changed entrypoint/config files.")
    lines.append("- If freshness is `needs-full-refresh`, regenerate Megatect artifacts before relying on this file.")
    return "\n".join(lines) + "\n"


def build(args: argparse.Namespace) -> tuple[str, dict]:
    inventory = read_json(args.inventory)
    index = read_json(args.index)
    scorecard = read_json(args.scorecard)
    boundary = read_json(args.boundary)
    pattern_fit = read_json(args.pattern_fit)
    operational_inventory = read_json(args.operational_inventory)
    operational_topology = read_json(args.operational_topology)
    operational_scorecard = read_json(args.operational_scorecard)
    remediation_batches = read_json(args.remediation_batches)
    pending_amendment = read_json(getattr(args, "pending_amendment", None))
    repo = infer_repo_root(inventory, index, Path(args.repo or "."))
    canonical_sources = load_canonical_sources(repo, getattr(args, "canonical_sources", None))
    skill_root = Path(__file__).resolve().parents[1]
    artifact_paths = {
        "inventory": args.inventory,
        "index": args.index,
        "scorecard": args.scorecard,
        "boundary": args.boundary,
        "pattern_fit": args.pattern_fit,
        "canonical_sources": getattr(args, "canonical_sources", None),
        "operational_inventory": args.operational_inventory,
        "operational_topology": args.operational_topology,
        "operational_scorecard": args.operational_scorecard,
        "remediation_batches": args.remediation_batches,
        "pending_amendment": getattr(args, "pending_amendment", None),
    }
    output_paths = [*artifact_paths.values(), getattr(args, "out", None), getattr(args, "manifest", None)]
    output_dirs = [*(getattr(args, "generated_output_dir", None) or ()),
                   *(str(Path(path).parent) for path in output_paths if path)]
    exclusions = generated_paths(repo, output_dirs, output_paths)
    canonical_sources["sources"] = [item for item in canonical_sources.get("sources", []) if item["path"] not in exclusions]
    commit = git_value(repo, ["rev-parse", "HEAD"])
    manifest = {
        "schema_version": 2,
        "generated_at": git_value(repo, ["show", "-s", "--format=%cI", "HEAD"]) if commit != "unknown" else "unknown",
        "generated_commit": commit,
        "generated_branch": git_value(repo, ["branch", "--show-current"]),
        "repo_root": str(repo),
        "source_files_hash": source_files_hash(repo, exclusions),
        "source_file_hashes": source_file_hashes(repo, exclusions),
        "source_hash_exclusions": exclusions,
        "megatect_version": git_value(skill_root, ["rev-parse", "HEAD"]),
        "artifact_hashes": artifact_hashes(artifact_paths),
        "context_schema_version": 2,
        "canonical_source_hashes": canonical_source_hashes(canonical_sources),
        "canonical_sources_hash": canonical_sources_hash(canonical_sources),
        "canonical_sources_artifact_hash": file_hash(getattr(args, "canonical_sources", None)),
    }
    return markdown(repo, inventory, index, scorecard, boundary, pattern_fit, operational_inventory, operational_topology, operational_scorecard, remediation_batches, canonical_sources, pending_amendment, manifest), manifest


def self_test() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "src/systems/a").mkdir(parents=True)
        (root / "src/systems/a/index.ts").write_text("export const a = 1;\n", encoding="utf-8")
        inventory = {"root": str(root), "files": 1, "stacks": ["node"], "entrypoints": ["src/systems/a/index.ts"], "integrations": []}
        index = {"root": str(root), "files": 1, "file_edges": 0, "systems": {"a": ["src/systems/a/index.ts"]}, "system_edges": [], "edges": [], "cycles": [], "top_hubs": {"incoming": [], "outgoing": []}}
        scorecard = {"risk_tier": "low", "recommendations": ["Preserve simple boundaries."]}
        paths = {}
        for name, data in {"inventory": inventory, "index": index, "scorecard": scorecard}.items():
            p = root / f"{name}.json"
            p.write_text(json.dumps(data), encoding="utf-8")
            paths[name] = p
        ns = argparse.Namespace(repo=str(root), inventory=str(paths["inventory"]), index=str(paths["index"]), scorecard=str(paths["scorecard"]), boundary=None, pattern_fit=None, operational_inventory=None, operational_topology=None, operational_scorecard=None, remediation_batches=None, canonical_sources=None, pending_amendment=None)
        text1, manifest1 = build(ns)
        text2, manifest2 = build(ns)
        assert text1 == text2
        assert manifest1 == manifest2
        assert "Canonical Architecture Context" in text1
        assert "Generated observations below are evidence" in text1
        assert manifest1["source_files_hash"]
        assert manifest1["canonical_sources_hash"]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--inventory", default="docs/architecture/inventory.json")
    parser.add_argument("--index", default="docs/architecture-graphs/architecture-index.json")
    parser.add_argument("--scorecard", default="docs/architecture/scorecard.json")
    parser.add_argument("--boundary", default="docs/architecture/boundary-report.json")
    parser.add_argument("--pattern-fit", default="docs/architecture/pattern-fit.json")
    parser.add_argument("--canonical-sources", default="docs/architecture/canonical-sources.json")
    parser.add_argument("--operational-inventory", default="docs/architecture/operational-inventory.json")
    parser.add_argument("--operational-topology", default="docs/architecture/operational-topology.json")
    parser.add_argument("--operational-scorecard", default="docs/architecture/operational-scorecard.json")
    parser.add_argument("--remediation-batches", default="docs/architecture/remediation-batches.json")
    parser.add_argument("--pending-amendment", default="docs/architecture/architecture-amendment.json")
    parser.add_argument("--out", default="docs/architecture/CONTEXT.md")
    parser.add_argument("--manifest", default="docs/architecture/context-manifest.json")
    parser.add_argument("--generated-output-dir", action="append", default=[], help="Tool output directory; only known generated filenames are excluded")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        self_test()
        print("architecture_context_pack self-test passed")
        return 0
    repo = Path(args.repo).resolve()
    for attr in ("inventory", "index", "scorecard", "boundary", "pattern_fit", "canonical_sources", "operational_inventory", "operational_topology", "operational_scorecard", "remediation_batches", "pending_amendment", "out", "manifest"):
        value = getattr(args, attr)
        if value and not Path(value).is_absolute():
            setattr(args, attr, str(repo / value))
    text, manifest = build(args)
    out = Path(args.out)
    manifest_out = Path(args.manifest)
    out.parent.mkdir(parents=True, exist_ok=True)
    manifest_out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    manifest_out.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {out} and {manifest_out}: commit={manifest['generated_commit'][:12]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
