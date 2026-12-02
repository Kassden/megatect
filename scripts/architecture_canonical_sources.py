#!/usr/bin/env python3
"""Discover canonical product and architecture sources for a repository."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any
sys.path.insert(0,str(Path(__file__).parent))
from architecture_report import generated_paths, contract, dispositions

SKIP_DIRS = {".git", ".hg", ".next", ".turbo", ".venv", "__pycache__", "build", "coverage", "dist", "node_modules", "target", "venv", ".mega", ".megatect"}
DOC_SUFFIXES = {".md", ".mdx", ".rst", ".txt"}
ROOT_CANONICAL = {
    "PRODUCT.md": ("product", "canonical", 100),
    "PRD.md": ("requirements", "canonical", 98),
    "ARCHITECTURE.md": ("architecture", "canonical", 100),
    "AGENTS.md": ("agent-instructions", "instructional", 80),
    "CLAUDE.md": ("agent-instructions", "instructional", 80),
    "README.md": ("readme", "supporting", 50),
    "DESIGN.md": ("design", "supporting", 60),
}
STATUS_RE = re.compile(r"^\s*(?:status|##\s+status)\s*:?\s*(accepted|proposed|rejected|superseded|deprecated)?\s*$", re.I)
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")


def rel(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def should_skip(path: Path, root: Path) -> bool:
    try:
        parts = rel(path, root).split("/")
    except ValueError:
        return True
    joined = "/".join(parts)
    return any(part in SKIP_DIRS for part in parts) or any(joined.startswith(skip + "/") for skip in SKIP_DIRS if "/" in skip)


def iter_docs(root: Path, exclusions=None) -> list[Path]:
    exclusions=set(generated_paths(root) if exclusions is None else exclusions)
    files: list[Path] = []
    for path in root.rglob("*"):
        if path.is_file() and path.suffix.lower() in DOC_SUFFIXES and not should_skip(path, root) and rel(path,root) not in exclusions:
            files.append(path)
    return sorted(files, key=lambda p: rel(p, root).lower())


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def headings_and_sections(path: Path, max_sections: int = 10, max_chars: int = 900) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    text = path.read_text(encoding="utf-8", errors="replace")
    headings: list[dict[str, Any]] = []
    sections: list[dict[str, str]] = []
    current: dict[str, Any] | None = None
    buf: list[str] = []
    for line in text.splitlines():
        match = HEADING_RE.match(line)
        if match:
            if current and len(sections) < max_sections:
                excerpt = "\n".join(buf).strip()[:max_chars]
                sections.append({"heading": current["title"], "excerpt": excerpt})
            title = match.group(2).strip()
            current = {"level": len(match.group(1)), "title": title}
            headings.append(current)
            buf = []
        elif current:
            buf.append(line)
    if current and len(sections) < max_sections:
        sections.append({"heading": current["title"], "excerpt": "\n".join(buf).strip()[:max_chars]})
    return headings[:40], sections


def adr_status(path: Path) -> str:
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if re.match(r"^##\s+Status\s*$", line, re.I):
            for nxt in lines[i + 1 : i + 5]:
                value = nxt.strip().strip("*").lower()
                if value in {"accepted", "proposed", "rejected", "superseded", "deprecated"}:
                    return value
        m = STATUS_RE.match(line)
        if m and m.group(1):
            return m.group(1).lower()
    return "unknown"


def classify(path: Path, root: Path) -> tuple[str, str, int, str]:
    r = rel(path, root)
    name = path.name
    upper_name = name.upper()
    if path.parent == root and name in ROOT_CANONICAL:
        kind, authority, precedence = ROOT_CANONICAL[name]
        return kind, authority, precedence, "root canonical filename"
    if "/adr/" in r.lower() or re.search(r"(^|/)adr[s]?/", r, re.I):
        status = adr_status(path)
        authority = "accepted-decision" if status == "accepted" else "supporting"
        precedence = 90 if status == "accepted" else 35
        return "adr", authority, precedence, f"ADR status {status}"
    if upper_name in ROOT_CANONICAL:
        kind, _, _ = ROOT_CANONICAL[upper_name]
        return kind, "supporting", 45, "nested canonical-style filename"
    if "architecture" in r.lower():
        return "architecture", "supporting", 45, "architecture filename/path"
    if "product" in r.lower() or "prd" in r.lower():
        return "product", "supporting", 45, "product filename/path"
    if "operation" in r.lower() or "runbook" in r.lower():
        return "operations", "supporting", 40, "operations filename/path"
    return "other-doc", "supporting", 20, "documentation file"


def discover(root: Path, generated_output_dirs=(), exclusions=None) -> dict[str, Any]:
    root = root.resolve()
    sources: list[dict[str, Any]] = []
    for path in iter_docs(root, generated_paths(root,generated_output_dirs) if exclusions is None else exclusions):
        kind, authority, precedence, rationale = classify(path, root)
        headings, sections = headings_and_sections(path)
        status = adr_status(path) if kind == "adr" else "current"
        sources.append(
            {
                "path": rel(path, root),
                "kind": kind,
                "authority": authority,
                "precedence": precedence,
                "content_hash": sha256(path),
                "headings": headings,
                "selected_sections": sections,
                "status": status,
                "rationale": rationale,
            }
        )
    sources.sort(key=lambda item: (-int(item["precedence"]), str(item["path"]).lower()))
    conflicts = detect_conflicts(sources)
    return {
        "schema_version": 1,
        "methodology":contract("canonical-source-discovery",str(root),"filename/ADR-status authority ranking and bounded heading extraction; coexisting same-kind claims are conflict candidates, not verified contradictions",sorted(SKIP_DIRS)+["Exact generated outputs in configured directories; generated graph .mmd/.dot/.svg"],{"headings":40,"sections":10,"chars_per_section":900,"generated_output_dirs":[str(d) for d in generated_output_dirs]},["Authority conventions and potential conflicts require source review; no runtime validation"]),
        "findings":dispositions([{"disposition":"investigation_candidate",**c} for c in conflicts],["Document discovery is not proof of contradiction, policy violation or production state"]),
        "repo_root": str(root),
        "sources": sources,
        "conflicts": conflicts,
        "warnings": [],
    }


def detect_conflicts(sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
    conflicts: list[dict[str, Any]] = []
    by_kind: dict[str, list[dict[str, Any]]] = {}
    for item in sources:
        if item["kind"] in {"product", "requirements", "architecture"}:
            by_kind.setdefault(str(item["kind"]), []).append(item)
    for kind, items in sorted(by_kind.items()):
        canonical = [item for item in items if item["authority"] == "canonical"]
        supporting = [item for item in items if item["authority"] != "canonical"]
        if canonical and supporting:
            conflicts.append(
                {
                    "kind": kind,
                    "status": "candidate",
                    "sources": [canonical[0]["path"], supporting[0]["path"]],
                    "reason": "multiple documents make same-kind product or architecture claims",
                }
            )
    return conflicts


def artifact_hash(data: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def write(data: dict[str, Any], out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def self_test() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "docs/adr").mkdir(parents=True)
        (root / "PRODUCT.md").write_text("# Product\n\n## Purpose\n\nA product.\n", encoding="utf-8")
        (root / "ARCHITECTURE.md").write_text("# Architecture\n\n## Direction\n\nModular.\n", encoding="utf-8")
        (root / "docs/adr/0001-test.md").write_text("# ADR\n\n## Status\n\nAccepted\n", encoding="utf-8")
        (root / "docs/architecture").mkdir(parents=True)
        (root / "docs/architecture/CONTEXT.md").write_text("generated", encoding="utf-8")
        data = discover(root)
        paths = [item["path"] for item in data["sources"]]
        assert "PRODUCT.md" in paths
        assert "ARCHITECTURE.md" in paths
        assert "docs/architecture/CONTEXT.md" not in paths
        assert any(item["authority"] == "accepted-decision" for item in data["sources"])
        assert artifact_hash(data)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", nargs="?", default=".")
    parser.add_argument("--out", default="docs/architecture/canonical-sources.json")
    parser.add_argument("--generated-output-dir",action="append",default=[])
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        self_test()
        print("architecture_canonical_sources self-test passed")
        return 0
    root = Path(args.repo).resolve()
    if not root.exists():
        print(f"repo does not exist: {root}", file=sys.stderr)
        return 2
    data = discover(root,args.generated_output_dir)
    out = Path(args.out)
    if not out.is_absolute():
        out = root / out
    write(data, out)
    print(f"wrote {out}: {len(data['sources'])} sources, {len(data['conflicts'])} conflicts")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
