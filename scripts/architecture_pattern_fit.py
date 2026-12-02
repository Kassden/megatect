#!/usr/bin/env python3
"""Recommend architecture pattern fit from inventory and scorecard evidence."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import architecture_evidence  # noqa: E402
from architecture_report import contract, dispositions


def read_json(path: str | None) -> dict:
    if not path:
        return {}
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def classify(inventory: dict, scorecard: dict) -> dict[str, dict[str, object]]:
    workers = len(inventory.get("workers", []))
    routes = len(inventory.get("api_routes", []))
    confirmed_integrations = [item for item in inventory.get("integration_evidence", []) if item.get("status") in {"confirmed", "probable"}]
    mentioned_integrations = [item for item in inventory.get("integration_evidence", []) if item.get("status") == "mentioned"]
    integrations = len(confirmed_integrations) or len(inventory.get("integrations", []))
    risk = scorecard.get("risk_tier", "low")
    systems = scorecard.get("systems", 0)
    route_sources = [architecture_evidence.source(path, "api-route") for path in inventory.get("api_routes", [])[:8]]
    worker_sources = [architecture_evidence.source(path, "worker") for path in inventory.get("workers", [])[:8]]
    integration_sources = [src for item in confirmed_integrations for src in item.get("sources", [])]
    keyword_counter = [src for item in mentioned_integrations for src in item.get("sources", [])[:2]]

    def pattern(fit: str, reason: str, status: str, sources: list[dict], missing: list[str] | None = None, counter: list[dict] | None = None) -> dict[str, object]:
        ev = architecture_evidence.record(fit, "pattern-fit", status, sources, counter or [], missing or [])
        return {
            "disposition":"investigation_candidate",
            "fit": fit,
            "reason": reason,
            "confidence": ev["confidence"],
            "evidence": ev["sources"],
            "counter_evidence": ev["counter_evidence"],
            "missing_evidence": ev["missing_evidence"],
            "advisory": "Pattern fit is advisory and must be confirmed against product, ownership, operational, and runtime evidence.",
        }

    patterns = {
        "modular-monolith": pattern("fits", "Conservative default until distribution pressure is proven.", "probable", route_sources + integration_sources, ["accepted module boundaries"] if not systems else []),
        "layered": pattern("fits" if routes else "needs-evidence", "Fits request/response apps with clear delivery/application/domain/persistence flow.", "probable" if routes else "possible", route_sources, [] if routes else ["request/response entry points"]),
        "clean-architecture": pattern("fits" if routes or integrations else "needs-evidence", "Useful when policy should be testable apart from frameworks, database, or web.", "probable" if routes or integrations else "possible", route_sources + integration_sources, [] if routes or integrations else ["framework, persistence, or integration boundary evidence"]),
        "event-driven": pattern("fits" if workers >= 2 else "needs-evidence", "Requires real async workflow, queue, fan-out, ingestion, notification, or worker evidence.", "confirmed" if workers >= 2 else "possible", worker_sources + integration_sources, [] if workers >= 2 else ["two or more worker/queue/runtime-unit signals"], keyword_counter),
        "microkernel": pattern("needs-evidence", "Use only if the product has a stable core plus plugin/extensions shape.", "possible", [], ["plugin registry or extension API evidence"]),
        "microservices": pattern("avoid-for-now", "Needs scaling, isolation, ownership, security, or release-cadence evidence.", "possible", [], ["independent deployment evidence", "team ownership boundaries", "operational scaling pressure"], keyword_counter),
        "space-based": pattern("avoid-for-now", "Only for extreme throughput/concurrency where central persistence is the bottleneck.", "possible", [], ["throughput pressure", "in-memory data grid evidence"]),
    }
    if risk in {"high", "systemic"} and systems >= 6 and workers and integrations >= 4:
        patterns["microservices"] = pattern("maybe", "There is complexity, but operational pressure must be verified before distributing.", "possible", worker_sources + integration_sources, ["independent deployment evidence", "team ownership boundaries"], keyword_counter)
    return patterns


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory")
    parser.add_argument("--scorecard")
    parser.add_argument("--out", default="architecture-pattern-fit.json")
    args = parser.parse_args()
    data = {
        "schema_version": 2,
        "advisory": "Pattern fit is advisory and must be confirmed against product, ownership, operational, and runtime evidence.",
        "patterns": classify(read_json(args.inventory), read_json(args.scorecard)),
        "methodology":contract("pattern-fit","supplied inventory and structural scorecard","advisory rule thresholds on worker/path/integration references",limits={"source_paths_per_kind":8},incomplete=["No product ownership, scale, deployed topology or empirical failure validation"]),
        "findings":dispositions(incomplete=["All pattern recommendations require review against accepted requirements"]),
    }
    data["findings"]=dispositions([{"disposition":"investigation_candidate","pattern":name,"fit":info["fit"],"reason":info["reason"]} for name,info in data["patterns"].items()], data["methodology"]["limitations"])
    Path(args.out).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {args.out}")
    for name, info in data["patterns"].items():
        print(f"- {name}: {info['fit']} confidence={info.get('confidence')} — {info['reason']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
