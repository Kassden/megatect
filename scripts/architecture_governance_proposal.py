#!/usr/bin/env python3
"""Generate a deterministic architecture governance proposal from Megatect evidence."""

from __future__ import annotations

import argparse
import json
import tomllib
from collections import Counter
from pathlib import Path


def read_json(path: str | None) -> dict:
    if not path:
        return {}
    p = Path(path)
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


def repo_file(path: Path) -> str:
    return path.name


def classify_src(path: str) -> str:
    if path.startswith("src/app/api/"):
        parts = path.split("/")
        return "/".join(parts[:4])
    if path.startswith("src/components/"):
        return "src/components"
    if path.startswith("src/systems/"):
        parts = path.split("/")
        return "/".join(parts[:3])
    if path.startswith("src/lib/"):
        parts = path.split("/")
        return "/".join(parts[:3])
    if path.startswith("scripts/"):
        return "scripts"
    return path.split("/", 1)[0]


def classify_dst(path: str) -> str:
    if path.startswith("src/systems/"):
        parts = path.split("/")
        return "/".join(parts[:3])
    if path.startswith("src/lib/"):
        parts = path.split("/")
        return "/".join(parts[:3])
    return path.rsplit("/", 1)[0]


def section(title: str, lines: list[str]) -> list[str]:
    return [f"## {title}", "", *lines, ""]


def bullet_counts(counts: Counter, limit: int) -> list[str]:
    if not counts:
        return ["- none detected"]
    return [f"- `{name}`: {count}" for name, count in counts.most_common(limit)]


def detect_conventions(repo: Path, inventory: dict | None = None) -> dict[str, object]:
    inventory = inventory or {}
    stacks = set(inventory.get("stacks", []))
    examples: list[str] = []
    if (repo / "package.json").exists():
        stacks.add("node")
        try:
            package = json.loads((repo / "package.json").read_text(encoding="utf-8"))
        except Exception:
            package = {}
        deps = {**package.get("dependencies", {}), **package.get("devDependencies", {})}
        if "next" in deps:
            stacks.add("next")
            examples.append("Keep Next.js route handlers thin and call product/application modules through public entry points.")
        if any((repo / path).exists() for path in ("src/systems", "systems")):
            examples.append("Use the existing systems directory for capability boundaries.")
    if "python" in stacks or (repo / "pyproject.toml").exists() or any(repo.rglob("*.py")):
        stacks.add("python")
        pyproject = {}
        if (repo / "pyproject.toml").exists():
            try:
                pyproject = tomllib.loads((repo / "pyproject.toml").read_text(encoding="utf-8"))
            except Exception:
                pyproject = {}
        if pyproject.get("project", {}).get("scripts"):
            examples.append("Keep Python CLI entry points thin and call package-level application functions.")
        else:
            examples.append("Use package modules and explicit public functions for cross-module Python behavior.")
    if "rust" in stacks or (repo / "Cargo.toml").exists() or any(repo.rglob("*.rs")):
        stacks.add("rust")
        examples.append("Expose Rust crate behavior through module boundaries; keep adapter details behind crate modules.")
    if "go" in stacks or (repo / "go.mod").exists() or any(repo.rglob("*.go")):
        stacks.add("go")
        examples.append("Use Go packages as capability boundaries and keep exported identifiers intentional.")
    if not examples:
        examples.append("Derive capability boundaries from current package layout before creating new shared buckets.")
    return {"stacks": sorted(stacks), "examples": examples}


def build(repo: Path, boundary: dict, scorecard: dict, operational_scorecard: dict, inventory: dict | None = None) -> str:
    violations = boundary.get("violations", []) if isinstance(boundary, dict) else []
    findings = operational_scorecard.get("findings", []) if isinstance(operational_scorecard, dict) else []
    risk_tier = scorecard.get("risk_tier", "unknown")
    op_risk_tier = operational_scorecard.get("risk_tier", "unknown")

    by_rule = Counter(v.get("rule", "unknown") for v in violations)
    by_src = Counter(classify_src(v.get("src", "")) for v in violations)
    by_dst = Counter(classify_dst(v.get("dst", "")) for v in violations)
    by_type = Counter(v.get("type", "unknown") for v in violations)
    op_by_severity = Counter(f.get("severity", "unknown") for f in findings)
    conventions = detect_conventions(repo, inventory)

    lines: list[str] = [
        "# Architecture Governance Proposal",
        "",
        f"- Repo: `{repo}`",
        f"- Static risk tier: `{risk_tier}`",
        f"- Operational risk tier: `{op_risk_tier}`",
        f"- Boundary violations: `{len(violations)}`",
        f"- Operational findings: `{len(findings)}`",
        f"- Detected stacks: `{', '.join(conventions['stacks']) or 'unknown'}`",
        "",
        "This file is a proposal, not canonical policy. Promote it into repo-owned files only after a human or maintainer accepts the direction.",
        "",
    ]

    lines += section(
        "Evidence Summary",
        [
            "Boundary violation types:",
            *bullet_counts(by_type, 10),
            "",
            "Most common boundary rules:",
            *bullet_counts(by_rule, 12),
            "",
            "Most common violating source areas:",
            *bullet_counts(by_src, 12),
            "",
            "Most common target areas:",
            *bullet_counts(by_dst, 12),
            "",
            "Operational finding severities:",
            *bullet_counts(op_by_severity, 10),
        ],
    )

    lines += section(
        "Canonical Files To Update",
        [
            "- `ARCHITECTURE.md`: target structure, allowed dependency directions, public API rules, and platform/system ownership.",
            "- `AGENTS.md`: short mandatory capability-creation rules for agents.",
            "- `docs/architecture/AGENT_ARCHITECTURE_GUIDE.md`: detailed entrypoint, facade, `internal/`, platform, route, tool, worker, and verification policy.",
            "- `architecture-boundaries.json`: machine-readable boundary allow/deny policy.",
            "- `docs/architecture/boundary-baseline.json`: current accepted debt for ratcheting; lower it only when cleanup lands.",
        ],
    )

    lines += section(
        "Capability Creation Policy",
        [
            "- Use the target repository's current package/module layout as the first source of convention.",
            *[f"- {example}" for example in conventions["examples"]],
            "- Keep private/internal implementation details inside their owning capability or package.",
            "- Put shared infrastructure under explicit platform ownership only when the repository already has, or accepts, that platform boundary.",
            "- Do not add new domain behavior to broad shared buckets unless the repo policy explicitly classifies that path as platform-owned.",
            "- If the public API needed by a feature does not exist, add a narrow public API instead of importing an internal implementation.",
            "- Preserve complex workflows inside product/application modules; do not move orchestration into delivery handlers to satisfy a graph.",
        ],
    )

    lines += section(
        "Boundary Ratchet Policy",
        [
            "- Treat the current boundary report as a baseline, not a target.",
            "- CI should fail on new violations while allowing existing baseline debt.",
            "- Architecture cleanup commits should reduce the baseline and commit the lower count.",
            "- Do not mass-rewrite imports unless behavior-preserving tests cover the affected route, tool, worker, or workflow path.",
        ],
    )

    lines += section(
        "Promotion Checklist",
        [
            "- Review the proposal against real capability ownership and runtime topology.",
            "- Generate or inspect a target dependency diagram before editing canonical docs.",
            "- Update canonical files in a docs-only commit when possible.",
            "- Add or update boundary config and ratchet scripts in a tooling commit.",
            "- Run Megatect boundary, operational scorecard, and repo tests relevant to changed policy.",
        ],
    )

    return "\n".join(lines).rstrip() + "\n"


def self_test() -> None:
    boundary = {
        "violations": [
            {"type": "deep-cross-boundary-import", "src": "src/app/api/foo/route.ts", "dst": "src/systems/bar/internal/x.ts", "rule": "bar public entrypoint"},
            {"type": "deep-cross-boundary-import", "src": "src/systems/tools/internal/y.ts", "dst": "src/lib/db/schema.ts", "rule": "_root public entrypoint"},
        ]
    }
    scorecard = {"risk_tier": "high"}
    operational = {"risk_tier": "moderate", "findings": [{"severity": "critical"}]}
    out = build(Path("/repo"), boundary, scorecard, operational, {"stacks": ["python"]})
    assert "Architecture Governance Proposal" in out
    assert "`2`" in out
    assert "Capability Creation Policy" in out
    assert "Python CLI entry points" in out or "Python behavior" in out
    assert "Boundary Ratchet Policy" in out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--boundary", default="docs/architecture/boundary-report.json")
    parser.add_argument("--scorecard", default="docs/architecture/scorecard.json")
    parser.add_argument("--operational-scorecard", default="docs/architecture/operational-scorecard.json")
    parser.add_argument("--inventory", default="docs/architecture/inventory.json")
    parser.add_argument("--out", default="docs/architecture/governance-proposal.md")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

    if args.self_test:
        self_test()
        print("architecture_governance_proposal self-test passed")
        return 0

    repo = Path(args.repo).resolve()
    text = build(repo, read_json(args.boundary), read_json(args.scorecard), read_json(args.operational_scorecard), read_json(args.inventory))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
