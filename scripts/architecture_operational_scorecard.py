#!/usr/bin/env python3
"""Score structural operational investigation candidates from supplied declarations."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))

from architecture_operational_inventory import method_markdown, report_metadata

WEIGHTS = {"critical": 8, "high": 4, "moderate": 2, "low": 1}
THRESHOLDS = {"low": {"min": 0, "max": 2}, "moderate": {"min": 3, "max": 7},
              "high": {"min": 8, "max": 15}, "systemic": {"min": 16, "max": None}}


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
        "disposition": "investigation_candidate",
        "evidence_type": "static_inference",
        "evidence_scope": "supplied_static_inputs",
        "production_status": "unverified",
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
        findings.append(finding("operational.telemetry_gap", "moderate", "runtime declarations detected but no health/metrics/telemetry references matched the static scan; runtime telemetry remains unverified", verification="add or identify health/metrics/readiness checks"))
    if runtime_units and not deployment:
        findings.append(finding("operational.runtime_unit_unowned", "high", "runtime declarations detected but no deployment/process descriptor matched the static scan; deployment and ownership remain unverified", verification="identify package, process-manager, container, or deploy owner"))
    if backing and not env_keys:
        findings.append(finding("operational.config_target_ambiguity", "high", "backing services are referenced but no URL/DSN-like env keys were detected", verification="document backing service config keys without exposing secret values"))
    if len({item["key"] for item in db_keys}) > 1:
        findings.append(finding("operational.backing_service_mismatch", "moderate", f"multiple database key names detected (candidate ambiguity; aliases or separate intended targets are possible, duplicate databases unverified): {', '.join(sorted({item['key'] for item in db_keys}))}", verification="verify each runtime unit uses the intended database target"))
    if queue_keys and not any("worker" in json.dumps(unit).lower() or "consumer" in json.dumps(unit).lower() for unit in runtime_units):
        findings.append(finding("operational.queue_stale_or_unowned", "high", "queue key references detected but no worker/consumer declaration matched the static scan; consumers and queue health remain unverified", verification="identify queue consumers and heartbeat/dead-letter handling"))
    if state and not any("migrate" in json.dumps(item).lower() for item in deployment + runtime_units):
        findings.append(finding("operational.migration_runtime_gap", "moderate", "state/schema file references detected but no migrate substring matched runtime/deployment declarations; migration ownership remains unverified", verification="identify migration command and rollback posture"))
    for mismatch in topology.get("mismatches", []):
        item = finding(mismatch.get("category", "operational.mismatch"), mismatch.get("severity", "moderate"), mismatch.get("evidence", ""))
        # Imported mismatches are still candidates: caller labels alone do not supply policy authority or verified production evidence.
        item["evidence_type"] = mismatch.get("evidence_type", "unverified_input")
        item["evidence_scope"] = mismatch.get("evidence_scope", "supplied_topology")
        if item["severity"] not in WEIGHTS:
            item["severity"] = "moderate"
        findings.append(item)

    unique = {}
    for item in findings:
        unique[(item["category"], item["evidence"])] = item
    findings = sorted(unique.values(), key=lambda item: (-WEIGHTS[item["severity"]], item["category"], item["evidence"]))
    for item in findings:
        item["score_contribution"] = WEIGHTS[item["severity"]]
    points = sum(item["score_contribution"] for item in findings)
    tier = next(name for name, bounds in THRESHOLDS.items() if bounds["max"] is None or points <= bounds["max"])
    incomplete = [{"reason": "heuristic_score_only", "scope": "No explicit operational policy evaluated and no production defects verified."}]
    if not inv:
        incomplete.append({"reason": "inventory_missing"})
    if not topology:
        incomplete.append({"reason": "topology_missing"})
    return {
        **report_metadata("architecture_operational_scorecard", {"kind": "supplied_inventory_and_topology", "root": inv.get("root", "")},
            {"description": "Structural heuristic score: presence/absence of static references; unique database key names; worker/consumer and migrate substrings in serialized declarations; imported topology candidates. Deduplicate by category and evidence, not runtime identity.",
             "score_semantics": "Investigation priority only, not verified defect severity, duplicate database count, production failure or measured operational risk.",
             "weights": WEIGHTS, "thresholds": THRESHOLDS,
             "rules": {"telemetry_gap": "runtime declarations and no telemetry references: moderate",
                       "runtime_unit_unowned": "runtime declarations and no deployment descriptors: high",
                       "config_target_ambiguity": "backing mentions and no detected env keys: high",
                       "backing_service_mismatch": "more than one unique database key name: moderate candidate ambiguity",
                       "queue_stale_or_unowned": "queue keys and no worker/consumer declaration substring: high",
                       "migration_runtime_gap": "state references and no migrate substring: moderate"}},
            exclusions=["No production checks", "No database value or identity comparison", "No operational policy authority inferred", "Absence of a regex match does not prove feature absence"],
            limits={"input_scope": "Only supplied artifacts; regex, text truncation and topology Mermaid limits are retained in upstream_analysis", "findings": "uncapped", "scoring": "Additive candidates can overlap and are not independent verified failures."},
            incomplete=incomplete, findings=findings),
        "upstream_analysis": {name: {key: value.get(key, "not supplied") for key in ("methodology", "completeness", "incomplete_analysis", "upstream_analysis")} for name, value in (("inventory", inv), ("topology", topology))},
        "score_model": {"nature": "structural_heuristic", "verified_defect_score": False, "weights": WEIGHTS,
                        "thresholds": THRESHOLDS, "contributions": [{"finding_id": item["id"], "severity": item["severity"], "points": item["score_contribution"], "disposition": item["disposition"]} for item in findings]},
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
    lines = ["# Operational Architecture Scorecard", "", f"- Risk tier: {data['risk_tier']}", f"- Risk points: {data['risk_points']}", "", "Structural heuristic investigation priority; not a verified defect score or production health assessment.", "", "## Score model", "", "```json", json.dumps(data["score_model"], indent=2, sort_keys=True), "```"]
    lines += ["", "## Declaration counts", ""]
    for key, value in data.get("summary", {}).items():
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## Findings"])
    if data["findings"]:
        for item in data["findings"]:
            lines.append(f"- {item['severity']} `{item['category']}` [{item['disposition']}; contribution={item['score_contribution']}]: {item['evidence']}")
    else:
        lines.append("- No investigation candidates matched the supplied inputs; production health remains unverified.")
    lines.extend(method_markdown(data))
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--operational-inventory", default="docs/architecture/operational-inventory.json")
    parser.add_argument("--topology", default="docs/architecture/operational-topology.json")
    parser.add_argument("--json-out", default="docs/architecture/operational-scorecard.json")
    parser.add_argument("--md-out", default="docs/architecture/operational-scorecard.md")
    args = parser.parse_args()
    data = score(read_json(args.operational_inventory), read_json(args.topology))
    Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.md_out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.json_out).write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    Path(args.md_out).write_text(markdown(data), encoding="utf-8")
    print(f"wrote {args.json_out} and {args.md_out}: {data['risk_tier']} structural heuristic investigation tier")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
