#!/usr/bin/env python3
"""Score operational architecture risk from Megatect operational evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

WEIGHTS = {"critical": 8, "high": 4, "moderate": 2, "low": 1}


def read_json(path: str | None) -> dict:
    if not path:
        return {}
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def finding(category: str, severity: str, evidence: str, capability: str = "unknown", verification: str = "") -> dict:
    stable_id = hashlib.sha256(f"{category}\0{evidence}".encode("utf-8")).hexdigest()[:12]
    return {
        "id": f"{category}:{stable_id}",
        "category": category,
        "severity": severity,
        "confidence": "medium",
        "evidence": evidence,
        "capability": capability,
        "runtime_unit": "",
        "state_surface": "",
        "owner_hint": "",
        "recommended_batch": "",
        "verification_command": verification,
    }


def score(inv: dict, topology: dict) -> dict:
    findings = []
    runtime_units = inv.get("runtime_units", [])
    env_keys = inv.get("env_keys", [])
    deployment = inv.get("deployment_descriptors", [])
    backing = inv.get("backing_services", [])
    telemetry = inv.get("telemetry_signals", [])
    state = inv.get("state_surfaces", [])
    queue_keys = [item for item in env_keys if item.get("class") == "queue"]
    db_keys = [item for item in env_keys if item.get("class") == "database"]

    if runtime_units and not telemetry:
        findings.append(finding("operational.telemetry_gap", "moderate", "runtime units exist but no health/metrics/telemetry signal was detected", verification="add or identify health/metrics/readiness checks"))
    if runtime_units and not deployment:
        findings.append(finding("operational.runtime_unit_unowned", "high", "runtime units exist but no deployment/process descriptor was detected", verification="identify package, process-manager, container, or deploy owner"))
    if backing and not env_keys:
        findings.append(finding("operational.config_target_ambiguity", "high", "backing services are referenced but no URL/DSN-like env keys were detected", verification="document backing service config keys without exposing secret values"))
    if len({item["key"] for item in db_keys}) > 1:
        findings.append(finding("operational.backing_service_mismatch", "critical", f"multiple database target keys detected: {', '.join(sorted({item['key'] for item in db_keys}))}", verification="verify each runtime unit uses the intended database target"))
    if queue_keys and not any("worker" in json.dumps(unit).lower() or "consumer" in json.dumps(unit).lower() for unit in runtime_units):
        findings.append(finding("operational.queue_stale_or_unowned", "high", "queue config keys exist but no worker/consumer runtime unit was detected", verification="identify queue consumers and heartbeat/dead-letter handling"))
    if state and not any("migrate" in json.dumps(item).lower() for item in deployment + runtime_units):
        findings.append(finding("operational.migration_runtime_gap", "moderate", "state/schema files exist but no migration command or deploy descriptor was detected", verification="identify migration command and rollback posture"))
    for mismatch in topology.get("mismatches", []):
        findings.append(finding(mismatch.get("category", "operational.mismatch"), mismatch.get("severity", "moderate"), mismatch.get("evidence", "")))

    unique = {}
    for item in findings:
        unique[(item["category"], item["evidence"])] = item
    findings = sorted(unique.values(), key=lambda item: (-WEIGHTS[item["severity"]], item["category"], item["evidence"]))
    points = sum(WEIGHTS[item["severity"]] for item in findings)
    tier = "low" if points <= 2 else "moderate" if points <= 7 else "high" if points <= 15 else "systemic"
    return {
        "schema_version": 1,
        "risk_points": points,
        "risk_tier": tier,
        "finding_counts": {sev: sum(1 for item in findings if item["severity"] == sev) for sev in WEIGHTS},
        "findings": findings,
        "summary": {
            "runtime_units": len(runtime_units),
            "deployment_descriptors": len(deployment),
            "env_keys": len(env_keys),
            "backing_services": len(backing),
            "telemetry_signals": len(telemetry),
            "state_surfaces": len(state),
        },
    }


def markdown(data: dict) -> str:
    lines = ["# Operational Architecture Scorecard", "", f"- Risk tier: {data['risk_tier']}", f"- Risk points: {data['risk_points']}"]
    for key, value in data.get("summary", {}).items():
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## Findings"])
    if data["findings"]:
        for item in data["findings"]:
            lines.append(f"- {item['severity']} `{item['category']}`: {item['evidence']}")
    else:
        lines.append("- No operational findings from deterministic evidence.")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--operational-inventory", default="docs/architecture/operational-inventory.json")
    parser.add_argument("--topology", default="docs/architecture/operational-topology.json")
    parser.add_argument("--json-out", default="docs/architecture/operational-scorecard.json")
    parser.add_argument("--md-out", default="docs/architecture/operational-scorecard.md")
    args = parser.parse_args()
    data = score(read_json(args.operational_inventory), read_json(args.topology))
    Path(args.json_out).write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    Path(args.md_out).write_text(markdown(data), encoding="utf-8")
    print(f"wrote {args.json_out} and {args.md_out}: {data['risk_tier']} operational risk")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
