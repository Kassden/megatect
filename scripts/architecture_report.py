"""Common limits and evidence dispositions for portable static reports.

Dispositions describe findings, not scanner confidence or production health.
An empty bucket means no findings recorded, never proof that none exist.
"""
from __future__ import annotations
from pathlib import Path

BUCKETS = ("confirmed_policy_violations", "investigation_candidates", "false_positives", "incomplete_analysis")


def dispositions(findings=None, incomplete=None):
    result = {name: [] for name in BUCKETS}
    for item in findings or []:
        disposition = item.get("disposition", "investigation_candidate")
        bucket = {"confirmed_policy_violation": BUCKETS[0], "investigation_candidate": BUCKETS[1],
                  "false_positive": BUCKETS[2], "incomplete_analysis": BUCKETS[3]}.get(disposition)
        if bucket is None:
            raise ValueError(f"unknown finding disposition: {disposition}")
        result[bucket].append(item)
    for reason in incomplete or []:
        result["incomplete_analysis"].append({"disposition": "incomplete_analysis", "reason": reason})
    return result


def contract(scanner, scope, algorithm, exclusions=None, limits=None, incomplete=None):
    return {"scanner": scanner, "scope": scope, "algorithm": algorithm,
            "exclusions": exclusions or [], "limits": limits or {},
            "completeness": "incomplete" if incomplete else "bounded-static-only",
            "limitations": incomplete or [],
            "comparison": "Counts are comparable only with matching scope, exclusions, algorithm, semantics and limits.",
            "evidence_boundary": "Static references are not proof of running services, duplicate databases or production failures."}


def markdown_contract(methodology, buckets):
    lines = ['','## Evidence dispositions','']
    for key in BUCKETS:
        lines.append(f'- {key}: {len(buckets.get(key, []))} recorded (not proof of absence)')
    lines.extend(['','## Scope and limits','',f"- Scanner: {methodology['scanner']}",
                  f"- Scope: {methodology['scope']}", f"- Algorithm: {methodology['algorithm']}",
                  f"- Exclusions: {methodology['exclusions']}", f"- Limits: {methodology['limits']}",
                  f"- Completeness: {methodology['completeness']}", methodology['comparison'],methodology['evidence_boundary']])
    lines.extend(f'- {x}' for x in methodology['limitations'])
    return '\n'.join(lines)+'\n'


GENERATED_NAMES = {
    "inventory.json", "architecture-index.json", "boundary-report.json", "scorecard.json", "scorecard.md",
    "pattern-fit.json", "canonical-sources.json", "operational-inventory.json", "operational-topology.json",
    "operational-inventory.md", "operational-topology.md",
    "operational-topology.mmd", "operational-scorecard.json", "operational-scorecard.md",
    "remediation-batches.json", "remediation-batches.md", "architecture-amendment.json", "architecture-amendment.md",
    "CONTEXT.md", "context-manifest.json",
}


def generated_paths(repo: Path, output_dirs=(), paths=()) -> list[str]:
    """Exact tool-owned outputs; never exclude a whole documentation directory."""
    candidates = [repo / "docs/architecture" / name for name in GENERATED_NAMES]
    candidates.append(repo / "docs/architecture-graphs/architecture-index.json")
    for directory in output_dirs:
        directory = Path(directory)
        if not directory.is_absolute():
            directory = repo / directory
        candidates.extend(directory / name for name in GENERATED_NAMES)
    for directory in [repo / "docs/architecture-graphs", *(Path(d) if Path(d).is_absolute() else repo/Path(d) for d in output_dirs)]:
        if directory.is_dir():
            candidates.extend(path for path in directory.iterdir() if path.is_file()
                              and path.name.startswith(("whole-repo.","meta-systems.","system-"))
                              and path.name.endswith((".mmd",".dot",".svg")))
    candidates.extend(Path(path) if Path(path).is_absolute() else repo / path for path in paths if path)
    result = set()
    for path in candidates:
        try:
            result.add(path.resolve().relative_to(repo.resolve()).as_posix())
        except ValueError:
            pass
    return sorted(result)
