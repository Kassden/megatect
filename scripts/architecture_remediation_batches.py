#!/usr/bin/env python3
"""Generate remediation batches from static and operational Megatect reports."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from architecture_report import contract, dispositions, markdown_contract


def read_json(path: str | None) -> dict:
    if not path:
        return {}
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def build(static_scorecard: dict, boundary: dict, operational: dict, amendment: dict | None = None) -> list[dict]:
    batches = []
    amendment = amendment or {}
    if amendment.get("amendments"):
        unresolved = amendment.get("status") == "blocked-by-human-decision"
        batches.append({
            "id": "architecture-amendment-review",
            "kind": "architecture-drift",
            "title": "Review pending architecture amendment proposal",
            "severity": "high" if unresolved else "moderate",
            "expected_reduction": len(amendment.get("amendments", [])),
            "evidence_count": len(amendment.get("contradictions", [])) + len(amendment.get("amendments", [])),
            "verification_command": "review architecture-amendment.md, resolve human decisions, then rerun context bootstrap",
            "items": amendment.get("amendments", [])[:20],
        })
    violations = boundary.get("violations", []) + boundary.get("findings",{}).get("investigation_candidates",[])
    by_type: dict[str, list[dict]] = defaultdict(list)
    for item in violations:
        by_type[item.get("type", "unknown")].append(item)
    for kind, items in sorted(by_type.items(), key=lambda kv: len(kv[1]), reverse=True):
        batches.append({
            "id": f"static-{kind}",
            "kind": "static",
            "title": f"Reduce {kind} findings",
            "severity": "high" if kind == "cycle" else "moderate",
            "expected_reduction": len(items),
            "evidence_count": len(items),
            "verification_command": "rerun architecture_boundary_check.py and compare violation count",
            "items": items[:50],
            "source_dispositions":sorted({item.get("disposition","investigation_candidate") for item in items}),
        })
    op_findings = operational.get("findings", [])
    for severity in ("critical", "high", "moderate", "low"):
        items = [item for item in op_findings if item.get("severity") == severity]
        if not items:
            continue
        batches.append({
            "id": f"operational-{severity}",
            "kind": "operational",
            "title": f"Resolve {severity} operational findings",
            "severity": severity,
            "expected_reduction": len(items),
            "evidence_count": len(items),
            "verification_command": "rerun operational inventory, topology, and scorecard",
            "items": items,
        })
    if static_scorecard.get("max_hub_degree", 0) >= 10:
        batches.append({
            "id": "static-hubs",
            "kind": "static",
            "title": "Review high-fan-in/high-fan-out hubs",
            "severity": "moderate",
            "expected_reduction": static_scorecard.get("max_hub_degree", 0),
            "evidence_count": static_scorecard.get("max_hub_degree", 0),
            "verification_command": "rerun architecture_diagrams.py and architecture_scorecard.py",
            "items": static_scorecard.get("recommendations", []),
        })
    for batch in batches:
        items=batch.get("items",[])
        explicit=bool(items) and (batch.get("source_dispositions")==["confirmed_policy_violation"] if "source_dispositions" in batch else all(isinstance(x,dict) and x.get("disposition")=="confirmed_policy_violation" for x in items))
        batch["disposition"]="confirmed_policy_violation" if explicit else "investigation_candidate"
        batch["expected_reduction_basis"]="count of sampled findings or heuristic signal; not promised defect reduction"
        batch["title"]=("Review " + batch["title"]) if not explicit else batch["title"]
        batch["item_sampling"]={"reported":len(items),"evidence_count":batch["evidence_count"],"limited":len(items)<batch["evidence_count"],"total_defects":None}
    return sorted(batches, key=lambda item: (severity_rank(item["severity"]), -item["expected_reduction"], item["id"]))


def severity_rank(value: str) -> int:
    return {"critical": 0, "high": 1, "moderate": 2, "low": 3}.get(value, 4)


def markdown(batches: list[dict]) -> str:
    lines = ["# Architecture Remediation Batches", ""]
    if not batches:
        lines.append("No remediation batches generated.")
    for batch in batches:
        lines.extend([
            f"## {batch['title']}",
            "",
            f"- ID: `{batch['id']}`",
            f"- Kind: {batch['kind']}",
            f"- Severity: {batch['severity']}",
            f"- Evidence count: {batch['evidence_count']}",
            f"- Heuristic prioritization signal: {batch['expected_reduction']} ({batch['expected_reduction_basis']})",
            f"- Disposition: {batch['disposition']}",
            f"- Item sampling: {batch['item_sampling']}",
            f"- Verification: `{batch['verification_command']}`",
            "",
        ])
    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scorecard", default="docs/architecture/scorecard.json")
    parser.add_argument("--boundary", default="docs/architecture/boundary-report.json")
    parser.add_argument("--operational-scorecard", default="docs/architecture/operational-scorecard.json")
    parser.add_argument("--amendment", default="docs/architecture/architecture-amendment.json")
    parser.add_argument("--json-out", default="docs/architecture/remediation-batches.json")
    parser.add_argument("--md-out", default="docs/architecture/remediation-batches.md")
    args = parser.parse_args()
    batches = build(read_json(args.scorecard), read_json(args.boundary), read_json(args.operational_scorecard), read_json(args.amendment))
    method=contract("remediation-batches","supplied static/operational reports and amendment proposals","heuristic grouping by type/severity; review before engineering change",limits={"amendment_items":20,"static_items_per_batch":50},incomplete=["Inherited bounded scanner coverage; no verified production defect count"])
    data = {"schema_version": 2, "batches": batches,"methodology":method,"findings":dispositions(batches,method["limitations"])}
    Path(args.json_out).write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    Path(args.md_out).write_text(markdown(batches)+markdown_contract(method,data["findings"]), encoding="utf-8")
    print(f"wrote {args.json_out} and {args.md_out}: batches={len(batches)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
