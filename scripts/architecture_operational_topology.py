#!/usr/bin/env python3
"""Join operational inventory and optional runtime probe into a topology view."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))

from architecture_operational_inventory import declaration, method_markdown, report_metadata

MERMAID_EDGE_LIMIT = 120


def read_json(path: str | None) -> dict:
    if not path:
        return {}
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def edges_from_inventory(inv: dict) -> list[dict]:
    edges = []
    for unit in inv.get("runtime_units", []):
        uid = unit.get("id") or unit.get("source")
        for env in inv.get("env_keys", []):
            if unit.get("source") and unit.get("source") == env.get("source"):
                edges.append({"from": uid, "to": f"config:{env['key']}", "kind": "uses-config", "evidence": env.get("source")})
        for service in inv.get("backing_services", []):
            if unit.get("source") and unit.get("source") == service.get("source"):
                edges.append({"from": uid, "to": f"backing:{service['kind']}", "kind": "uses-backing-service", "evidence": service.get("source")})
    for env in inv.get("env_keys", []):
        edges.append({"from": f"config:{env['key']}", "to": f"target-class:{env['class']}", "kind": "classifies-as", "evidence": env.get("source")})
    for state in inv.get("state_surfaces", []):
        edges.append({"from": f"state:{state['source']}", "to": "capability:state", "kind": "supports", "evidence": state.get("source")})
    for cap in inv.get("capability_hints", []):
        edges.append({"from": f"capability:{cap}", "to": "capability-map", "kind": "discovered-capability", "evidence": cap})
    edges = [{**edge, "disposition": "investigation_candidate", "evidence_type": "static_inference",
              "interpretation": "Source co-occurrence or naming heuristic; no runtime connection verified."} for edge in edges]
    return sorted(edges, key=lambda item: json.dumps(item, sort_keys=True))


def build(inv: dict, probe: dict) -> dict:
    runtime_units = inv.get("runtime_units", [])
    live_processes = probe.get("local_processes", []) if probe else []
    edges = edges_from_inventory(inv)
    candidates = mismatches(inv, probe)
    incomplete = [{"reason": "runtime_topology_unverified", "scope": "Static relationships and optional local probe cannot establish production topology or health."}]
    if not inv:
        incomplete.append({"reason": "inventory_missing"})
    if not probe or not probe.get("probes_requested", {}).get("local_processes"):
        incomplete.append({"reason": "local_process_probe_not_requested"})
    if len(edges) > MERMAID_EDGE_LIMIT:
        incomplete.append({"reason": "mermaid_edges_truncated", "total_edges": len(edges), "rendered_edges": MERMAID_EDGE_LIMIT})
    return {
        **report_metadata("architecture_operational_topology", {"kind": "supplied_static_inventory_and_optional_local_probe", "root": inv.get("root", ""),
                        "probe_requested": probe.get("probes_requested", {}), "probe_time": probe.get("timestamp", "unknown")},
            {"description": "Join runtime/source records to env keys and backing mentions only when their source paths match. Classify key names and state/capability hints; no runtime dependency resolution.",
             "absence_rule": "An empty local probe is only a missing match in its bounded local selection; it does not prove production absence. Legacy probe does not distinguish command failure from empty results."},
            exclusions=["No live probes executed by this scanner", "No production verification", "No environment values or target identities resolved"],
            limits={"mermaid_edge_cap": MERMAID_EDGE_LIMIT, "json_edges": "uncapped", "total_edges": len(edges), "rendered_edges": min(len(edges), MERMAID_EDGE_LIMIT), "omitted_edges": max(0, len(edges) - MERMAID_EDGE_LIMIT)},
            incomplete=incomplete, findings=candidates),
        "upstream_analysis": {"inventory": {key: inv.get(key, "not supplied") for key in ("methodology", "completeness", "incomplete_analysis")}},
        "schema_version": 1,
        "root": inv.get("root") or probe.get("root", ""),
        "views": {
            "deployment": [declaration(item) for item in inv.get("deployment_descriptors", [])],
            "runtime": [declaration(item) for item in runtime_units],
            "live_processes": [{**item, "evidence_type": "bounded_observation", "evidence_scope": "supplied_local_process_probe", "production_status": "unverified"} for item in live_processes],
            "config": [declaration(item) for item in inv.get("config_sources", [])],
            "backing_services": [declaration(item) for item in inv.get("backing_services", [])],
            "state": [declaration(item) for item in inv.get("state_surfaces", [])],
            "telemetry": [declaration(item) for item in inv.get("telemetry_signals", [])],
            "capabilities": inv.get("capability_hints", []),
        },
        "edges": edges,
        "mismatches": candidates,
    }


def mismatches(inv: dict, probe: dict) -> list[dict]:
    out = []
    if inv.get("runtime_units") and probe and probe.get("probes_requested", {}).get("local_processes") and not probe.get("local_processes"):
        out.append({"category": "operational.runtime_unit_not_observed", "severity": "moderate", "evidence": "runtime declarations detected; supplied local process probe returned no matches; execution success is unknown and production absence is not established"})
    if inv.get("backing_services") and not inv.get("env_keys"):
        out.append({"category": "operational.backing_service_without_config_handle", "severity": "high", "evidence": "backing service references exist but no URL/DSN-like env keys were detected"})
    if inv.get("runtime_units") and not inv.get("telemetry_signals"):
        out.append({"category": "operational.telemetry_gap", "severity": "moderate", "evidence": "runtime declarations detected but no health/metrics/telemetry references matched the static scan; runtime telemetry remains unverified"})
    return [{**item, "disposition": "investigation_candidate", "evidence_type": "bounded_local_probe_absence" if item["category"] == "operational.runtime_unit_not_observed" else "static_inference",
             "evidence_scope": "supplied_inputs_only", "production_status": "unverified"} for item in out]


def markdown(data: dict) -> str:
    lines = ["# Operational Topology", "", "Runtime and service views contain declarations; edges are static inferences. Local observations do not establish production health.", "", "## Investigation candidates"]
    lines += [f"- `{item['category']}` [{item['disposition']}]: {item['evidence']}" for item in data.get("mismatches", [])]
    lines += ["", "```mermaid", mermaid(data).rstrip(), "```"]
    lines.extend(method_markdown(data))
    return "\n".join(lines) + "\n"


def mermaid(data: dict) -> str:
    edges = data.get("edges", [])
    lines = ["flowchart LR", "  %% Static inferred relationships; runtime connections unverified.",
             f"  %% Mermaid edge cap: {MERMAID_EDGE_LIMIT}; total: {len(edges)}; omitted: {max(0, len(edges) - MERMAID_EDGE_LIMIT)}"]
    for edge in edges[:MERMAID_EDGE_LIMIT]:
        src = safe(edge["from"])
        dst = safe(edge["to"])
        lines.append(f'  {src}["{edge["from"]}"] -->|{edge["kind"]}| {dst}["{edge["to"]}"]')
    return "\n".join(lines) + "\n"


def safe(value: str) -> str:
    return "n_" + "".join(ch if ch.isalnum() else "_" for ch in value)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--operational-inventory", default="docs/architecture/operational-inventory.json")
    parser.add_argument("--runtime-probe", default="")
    parser.add_argument("--out", default="docs/architecture/operational-topology.json")
    parser.add_argument("--md-out", default=None, help="Markdown path; defaults to JSON output with .md suffix")
    parser.add_argument("--mmd-out", default="docs/architecture/operational-topology.mmd")
    args = parser.parse_args()
    inv = read_json(args.operational_inventory)
    probe = read_json(args.runtime_probe)
    data = build(inv, probe)
    out = Path(args.out)
    mmd = Path(args.mmd_out)
    out.parent.mkdir(parents=True, exist_ok=True)
    mmd.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    mmd.write_text(mermaid(data), encoding="utf-8")
    md = Path(args.md_out) if args.md_out else out.with_suffix(".md")
    md.parent.mkdir(parents=True, exist_ok=True)
    md.write_text(markdown(data), encoding="utf-8")
    print(f"wrote {out}: edges={len(data['edges'])} mismatches={len(data['mismatches'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
