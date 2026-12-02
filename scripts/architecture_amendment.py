#!/usr/bin/env python3
"""Generate and optionally promote reviewable architecture amendments."""

from __future__ import annotations

import argparse
import difflib
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))
import architecture_canonical_sources  # noqa: E402
from architecture_report import contract, dispositions, markdown_contract

ALLOWLIST = {"ARCHITECTURE.md", "PRODUCT.md", "PRD.md", "AGENTS.md"}


def read_json(path: str | None) -> dict:
    if not path:
        return {}
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def direction_sources(canonical: dict) -> list[dict[str, Any]]:
    return [
        item
        for item in canonical.get("sources", [])
        if item.get("authority") in {"canonical", "accepted-decision"} and item.get("kind") in {"architecture", "adr", "product", "requirements"}
    ]


def source_summary(item: dict) -> str:
    parts = []
    for section in item.get("selected_sections", [])[:2]:
        excerpt = " ".join(str(section.get("excerpt", "")).split())
        if excerpt:
            parts.append(f"{section.get('heading')}: {excerpt}")
    return " | ".join(parts)[:600]


def propose(repo: Path, canonical: dict, inventory: dict, index: dict, pattern_fit: dict) -> dict[str, Any]:
    sources = direction_sources(canonical)
    contradictions: list[dict[str, Any]] = []
    if canonical.get("conflicts"):
        for conflict in canonical["conflicts"]:
            contradictions.append({"type": "canonical-conflict", "sources": conflict.get("sources", []), "decision_required": True, "reason": conflict.get("reason")})
    systems = sorted((index.get("systems") or {}).keys())
    stacks = inventory.get("stacks", [])
    integrations = inventory.get("integrations", [])
    amendments = []
    if not any(item.get("kind") == "architecture" and item.get("authority") == "canonical" for item in sources):
        amendments.append(
            {
                "id": "add-architecture-direction",
                "target": "ARCHITECTURE.md",
                "source_hash": None,
                "confidence": 0.65,
                "status": "proposed",
                "required_human_decision": True,
                "observed_evidence": {"stacks": stacks, "systems": systems, "integrations": integrations},
                "proposed_text": "## Megatect Evidence Refresh\n\nDocument the accepted architecture direction, capability boundaries, and public entry points.",
                "verification": ["Run Megatect bootstrap", "Read back CONTEXT.md canonical direction"],
            }
        )
    else:
        arch = next(item for item in sources if item.get("kind") == "architecture" and item.get("authority") == "canonical")
        amendments.append(
            {
                "id": "refresh-architecture-evidence",
                "target": arch["path"],
                "source_hash": arch["content_hash"],
                "confidence": 0.72,
                "status": "proposed",
                "required_human_decision": bool(contradictions),
                "source_claim": source_summary(arch),
                "observed_evidence": {"stacks": stacks, "systems": systems, "integrations": integrations},
                "proposed_text": "## Megatect Evidence Refresh\n\nGenerated evidence should be reviewed against current accepted direction before changing policy.",
                "verification": ["Run Megatect bootstrap", "Run context freshness check", "Read back promoted canonical file if accepted"],
            }
        )
    return {
        "schema_version": 1,
        "methodology":contract("architecture-amendment","supplied canonical sources, inventory and graph","proposal generation from source status and static observations",limits={"source_summary_chars":600},incomplete=["Proposals are not approved policies; canonical conflict and impact need review"]),
        "findings":dispositions([{"disposition":"investigation_candidate","type":item.get("type","proposal"),"reason":item.get("reason","proposal requires review")} for item in contradictions], ["Static architecture drift does not establish a production failure"]),
        "repo_root": str(repo),
        "status": "blocked-by-human-decision" if contradictions else "proposal-ready",
        "canonical_sources": [item["path"] for item in sources],
        "contradictions": contradictions,
        "amendments": amendments,
    }


def render_markdown(data: dict[str, Any]) -> str:
    lines = [
        "# Architecture Amendment Proposal",
        "",
        "This file is a proposal, not canonical policy. It is non-destructive unless explicitly promoted.",
        "",
        f"- Status: `{data.get('status')}`",
        f"- Repo: `{data.get('repo_root')}`",
        "",
        "## Canonical Sources",
        "",
    ]
    for path in data.get("canonical_sources", []):
        lines.append(f"- `{path}`")
    if not data.get("canonical_sources"):
        lines.append("- none")
    lines.extend(["", "## Contradictions", ""])
    if data.get("contradictions"):
        for item in data["contradictions"]:
            lines.append(f"- {item.get('type')}: {', '.join(f'`{p}`' for p in item.get('sources', []))} - {item.get('reason')}")
    else:
        lines.append("- none")
    lines.extend(["", "## Proposed Amendments", ""])
    for item in data.get("amendments", []):
        lines.append(f"### {item.get('id')}")
        lines.append("")
        lines.append(f"- Target: `{item.get('target')}`")
        lines.append(f"- Source hash: `{item.get('source_hash')}`")
        lines.append(f"- Confidence: `{item.get('confidence')}`")
        lines.append(f"- Requires human decision: `{item.get('required_human_decision')}`")
        lines.append("- Proposed text:")
        lines.append("")
        lines.append("```markdown")
        lines.append(item.get("proposed_text", ""))
        lines.append("```")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n" + markdown_contract(data["methodology"],data["findings"])


def write_outputs(data: dict[str, Any], json_out: Path, md_out: Path) -> None:
    json_out.parent.mkdir(parents=True, exist_ok=True)
    md_out.parent.mkdir(parents=True, exist_ok=True)
    json_out.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    md_out.write_text(render_markdown(data), encoding="utf-8")


def select_amendment(data: dict[str, Any], amendment_id: str | None = None) -> dict[str, Any]:
    amendments = data.get("amendments", [])
    if amendment_id:
        matches = [item for item in amendments if item.get("id") == amendment_id]
    else:
        matches = amendments[:1]
    if not matches:
        raise ValueError("no matching amendment found")
    return matches[0]


def validate_target(repo: Path, target: str) -> Path:
    if target not in ALLOWLIST:
        raise ValueError(f"target is not allowlisted: {target}")
    path = (repo / target).resolve()
    if repo.resolve() not in path.parents and path != repo.resolve():
        raise ValueError("target escapes repository")
    return path


def promote(repo: Path, data: dict[str, Any], target: str, expected_source_hash: str, amendment_id: str | None = None, dry_run: bool = True) -> dict[str, Any]:
    if data.get("status") == "blocked-by-human-decision":
        raise ValueError("cannot promote amendment with unresolved human decisions")
    item = select_amendment(data, amendment_id)
    if item.get("required_human_decision"):
        raise ValueError("cannot promote amendment that requires a human decision")
    path = validate_target(repo, target)
    if item.get("target") != target:
        raise ValueError("selected amendment target does not match explicit target")
    current_hash = architecture_canonical_sources.sha256(path) if path.exists() else None
    if expected_source_hash != str(item.get("source_hash")) or expected_source_hash != str(current_hash):
        raise ValueError("source hash validation failed")
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    addition = "\n\n" + item.get("proposed_text", "").rstrip() + "\n"
    new = old.rstrip() + addition
    diff = "".join(difflib.unified_diff(old.splitlines(True), new.splitlines(True), fromfile=target, tofile=target))
    result = {"dry_run": dry_run, "target": target, "source_hash": current_hash, "patch_preview": diff, "written": False, "readback_verified": False}
    if dry_run:
        return result
    path.write_text(new, encoding="utf-8")
    readback = path.read_text(encoding="utf-8")
    result["written"] = True
    result["readback_verified"] = item.get("proposed_text", "").strip() in readback
    if not result["readback_verified"]:
        raise ValueError("promotion readback failed")
    return result


def self_test() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        (repo / "ARCHITECTURE.md").write_text("# Architecture\n\n## Direction\n\nUse modules.\n", encoding="utf-8")
        canonical = architecture_canonical_sources.discover(repo)
        data = propose(repo, canonical, {"stacks": ["python"], "integrations": []}, {"systems": {}}, {})
        assert data["amendments"]
        assert "not canonical policy" in render_markdown(data)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", nargs="?", default=".")
    parser.add_argument("--canonical-sources", default="docs/architecture/canonical-sources.json")
    parser.add_argument("--inventory", default="docs/architecture/inventory.json")
    parser.add_argument("--index", default="docs/architecture-graphs/architecture-index.json")
    parser.add_argument("--pattern-fit", default="docs/architecture/pattern-fit.json")
    parser.add_argument("--json-out", default="docs/architecture/architecture-amendment.json")
    parser.add_argument("--md-out", default="docs/architecture/architecture-amendment.md")
    parser.add_argument("--promote", action="store_true")
    parser.add_argument("--promotion-input")
    parser.add_argument("--target")
    parser.add_argument("--expected-source-hash")
    parser.add_argument("--amendment-id")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        self_test()
        print("architecture_amendment self-test passed")
        return 0
    repo = Path(args.repo).resolve()
    if args.promote:
        if not args.promotion_input or not args.target or not args.expected_source_hash:
            print("--promote requires --promotion-input, --target, and --expected-source-hash", file=sys.stderr)
            return 2
        data = read_json(args.promotion_input)
        try:
            result = promote(repo, data, args.target, args.expected_source_hash, args.amendment_id, dry_run=not args.write)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    canonical_path = Path(args.canonical_sources)
    if not canonical_path.is_absolute():
        canonical_path = repo / canonical_path
    canonical = read_json(str(canonical_path)) or architecture_canonical_sources.discover(repo)
    data = propose(repo, canonical, read_json(args.inventory), read_json(args.index), read_json(args.pattern_fit))
    json_out = Path(args.json_out)
    md_out = Path(args.md_out)
    if not json_out.is_absolute():
        json_out = repo / json_out
    if not md_out.is_absolute():
        md_out = repo / md_out
    write_outputs(data, json_out, md_out)
    print(f"wrote {json_out} and {md_out}: {data['status']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
