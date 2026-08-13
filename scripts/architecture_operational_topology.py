#!/usr/bin/env python3
"""Join operational inventory and optional runtime probe into a topology view."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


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
    return sorted(edges, key=lambda item: json.dumps(item, sort_keys=True))


def build(inv: dict, probe: dict) -> dict:
    runtime_units = inv.get("runtime_units", [])
    live_processes = probe.get("local_processes", []) if probe else []
    return {
        "schema_version": 1,
        "root": inv.get("root") or probe.get("root", ""),
        "views": {
            "deployment": inv.get("deployment_descriptors", []),
            "runtime": runtime_units,
            "live_processes": live_processes,
            "config": inv.get("config_sources", []),
            "backing_services": inv.get("backing_services", []),
            "state": inv.get("state_surfaces", []),
            "telemetry": inv.get("telemetry_signals", []),
            "capabilities": inv.get("capability_hints", []),
        },
        "edges": edges_from_inventory(inv),
        "mismatches": mismatches(inv, probe),
    }


def mismatches(inv: dict, probe: dict) -> list[dict]:
    out = []
    if inv.get("runtime_units") and probe and probe.get("probes_requested", {}).get("local_processes") and not probe.get("local_processes"):
        out.append({"category": "operational.runtime_unit_not_observed", "severity": "moderate", "evidence": "runtime units declared but no matching local processes found"})
    if inv.get("backing_services") and not inv.get("env_keys"):
        out.append({"category": "operational.backing_service_without_config_handle", "severity": "high", "evidence": "backing service references exist but no URL/DSN-like env keys were detected"})
    if inv.get("runtime_units") and not inv.get("telemetry_signals"):
        out.append({"category": "operational.telemetry_gap", "severity": "moderate", "evidence": "runtime units exist but no health/metrics/telemetry signals were detected"})
    return out


def mermaid(data: dict) -> str:
    lines = ["flowchart LR"]
    for edge in data.get("edges", [])[:120]:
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
    print(f"wrote {out}: edges={len(data['edges'])} mismatches={len(data['mismatches'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
