#!/usr/bin/env python3
"""Shared evidence records for Megatect architecture analysis."""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

STATUSES = {"confirmed", "probable", "possible", "mentioned", "contradicted"}
STATUS_CONFIDENCE = {
    "confirmed": 0.95,
    "probable": 0.75,
    "possible": 0.5,
    "mentioned": 0.2,
    "contradicted": 0.0,
}
SECRET_RE = re.compile(r"(sk_live_|-----BEGIN|password\s*=|api[_-]?key\s*=|private[_-]?key)", re.I)


def reject_secret(value: Any) -> None:
    text = json.dumps(value, sort_keys=True) if not isinstance(value, str) else value
    if SECRET_RE.search(text):
        raise ValueError("evidence payload appears to contain a secret")


def source(path: str, evidence_type: str, detail: str = "") -> dict[str, str]:
    data = {"path": path, "type": evidence_type}
    if detail:
        data["detail"] = detail
    reject_secret(data)
    return data


@dataclass
class EvidenceRecord:
    claim: str
    category: str
    status: str = "possible"
    sources: list[dict[str, str]] = field(default_factory=list)
    counter_evidence: list[dict[str, str]] = field(default_factory=list)
    missing_evidence: list[str] = field(default_factory=list)
    confidence: float | None = None

    def __post_init__(self) -> None:
        if self.status not in STATUSES:
            raise ValueError(f"invalid evidence status: {self.status}")
        reject_secret(self.claim)
        reject_secret(self.sources)
        reject_secret(self.counter_evidence)
        reject_secret(self.missing_evidence)
        self.sources = dedupe_sources(self.sources)
        self.counter_evidence = dedupe_sources(self.counter_evidence)
        if self.confidence is None:
            self.confidence = confidence_for(self.status, self.sources, self.counter_evidence, self.missing_evidence)

    def to_dict(self) -> dict[str, Any]:
        return {
            "claim": self.claim,
            "category": self.category,
            "status": self.status,
            "confidence": self.confidence,
            "sources": self.sources,
            "counter_evidence": self.counter_evidence,
            "missing_evidence": self.missing_evidence,
        }


def dedupe_sources(items: list[dict[str, str]]) -> list[dict[str, str]]:
    seen: set[tuple[tuple[str, str], ...]] = set()
    out: list[dict[str, str]] = []
    for item in items:
        key = tuple(sorted((str(k), str(v)) for k, v in item.items()))
        if key not in seen:
            seen.add(key)
            out.append({str(k): str(v) for k, v in sorted(item.items())})
    return sorted(out, key=lambda item: (item.get("path", ""), item.get("type", ""), item.get("detail", "")))


def confidence_for(status: str, sources: list[dict[str, str]], counter_evidence: list[dict[str, str]], missing_evidence: list[str]) -> float:
    if status not in STATUSES:
        raise ValueError(f"invalid evidence status: {status}")
    base = STATUS_CONFIDENCE[status]
    if status not in {"contradicted", "mentioned"}:
        base += min(len(sources), 3) * 0.03
        base -= min(len(counter_evidence), 3) * 0.08
        base -= min(len(missing_evidence), 4) * 0.05
    return max(0.0, min(0.99, round(base, 2)))


def record(claim: str, category: str, status: str, sources: list[dict[str, str]] | None = None, counter_evidence: list[dict[str, str]] | None = None, missing_evidence: list[str] | None = None) -> dict[str, Any]:
    return EvidenceRecord(
        claim=claim,
        category=category,
        status=status,
        sources=sources or [],
        counter_evidence=counter_evidence or [],
        missing_evidence=missing_evidence or [],
    ).to_dict()


def parse_record(data: dict[str, Any]) -> dict[str, Any]:
    return EvidenceRecord(
        claim=str(data.get("claim", "")),
        category=str(data.get("category", "unknown")),
        status=str(data.get("status", "possible")),
        confidence=float(data["confidence"]) if data.get("confidence") is not None else None,
        sources=list(data.get("sources", [])),
        counter_evidence=list(data.get("counter_evidence", [])),
        missing_evidence=list(data.get("missing_evidence", [])),
    ).to_dict()


def self_test() -> None:
    data = record(
        "stripe integration",
        "integration",
        "confirmed",
        [source("package.json", "manifest", "stripe"), source("package.json", "manifest", "stripe")],
    )
    assert data["confidence"] >= 0.95
    assert len(data["sources"]) == 1
    assert parse_record({"claim": "legacy", "category": "integration", "status": "mentioned"})["confidence"] == 0.2
    try:
        record("secret", "test", "confirmed", [source(".env", "config", "password=123")])
    except ValueError:
        pass
    else:
        raise AssertionError("secret payload was accepted")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--example", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        self_test()
        print("architecture_evidence self-test passed")
        return 0
    if args.example:
        print(json.dumps(record("example claim", "example", "possible"), indent=2, sort_keys=True))
        return 0
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
