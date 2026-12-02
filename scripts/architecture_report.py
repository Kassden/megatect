"""Common limits and evidence dispositions for portable static reports.

Dispositions describe findings, not scanner confidence or production health.
An empty bucket means no findings recorded, never proof that none exist.
"""
from __future__ import annotations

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
