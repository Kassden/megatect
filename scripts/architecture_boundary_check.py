#!/usr/bin/env python3
"""Check architecture boundary violations from a Megatect graph index."""

from __future__ import annotations

import argparse
import fnmatch
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import architecture_diagrams  # noqa: E402
from architecture_report import contract, dispositions


def load_index(root: Path, index_path: str | None) -> dict:
    if index_path and Path(index_path).exists():
        return json.loads(Path(index_path).read_text(encoding="utf-8"))
    out = root / ".megatect" / "architecture-graphs"
    return architecture_diagrams.generate(root, out, render=False)


def load_config(path: str | None) -> dict:
    if not path:
        return {}
    return json.loads(Path(path).read_text(encoding="utf-8"))


def matches(path: str, pattern: str) -> bool:
    return fnmatch.fnmatch(path, pattern) or path.startswith(pattern.rstrip("/") + "/")


def export_entries(system: str, config: dict) -> tuple[bool, list[str]]:
    policies=config.get("module_exports", {})
    if system in policies:
        policy=policies[system]
        entries=policy.get("entrypoints",[]) if isinstance(policy,dict) else policy
        return True, entries
    legacy=config.get("public_entrypoints",{})
    return (True,legacy[system]) if system in legacy else (False,[])


def public_entry(system: str, path: str, config: dict) -> bool:
    explicit, entries = export_entries(system,config)
    if explicit:
        return any(matches(path,entry) for entry in entries)
    return Path(path).name.startswith(("index.","__init__."))


def validate_config(config: dict):
    if not isinstance(config,dict):
        raise ValueError("boundary config must be an object")
    for key in ("module_exports","public_entrypoints"):
        if not isinstance(config.get(key,{}),dict):
            raise ValueError(f"{key} must map modules to entrypoints")
        for name,policy in config.get(key,{}).items():
            if isinstance(policy,dict) and (set(policy) != {"entrypoints"}):
                raise ValueError(f"{key}.{name} policy object requires only entrypoints; explicit [] means no exports")
            entries=policy.get("entrypoints") if isinstance(policy,dict) else policy
            if not isinstance(entries,list) or any(not isinstance(v,str) or not v for v in entries):
                raise ValueError(f"{key}.{name} must contain entrypoint patterns")
    rules=config.get("forbidden_imports",[])
    if not isinstance(rules,list) or any(not isinstance(r,dict) or set(r)!={"from","to"} or any(not isinstance(r[k],str) or not r[k] for k in ("from","to")) for r in rules):
        raise ValueError("forbidden_imports must be a list of nonempty from/to pattern objects")
    if "acyclic" in config and type(config["acyclic"]) is not bool:
        raise ValueError("acyclic must be boolean")
    kinds=config.get("dependency_kinds",["runtime","re-export","type-only","type-re-export","unknown"])
    if not isinstance(kinds,list) or any(not isinstance(k,str) or k not in {"runtime","re-export","type-only","type-re-export","unknown"} for k in kinds):
        raise ValueError("invalid dependency_kinds")


def system_for(path: str, systems: dict[str, list[str]]) -> str | None:
    for system, nodes in systems.items():
        if path in nodes:
            return system
    return None


def report(index: dict, config: dict) -> dict:
    validate_config(config)
    findings=[]
    systems=index.get("systems",{})
    details=index.get("edge_details")
    if details is None:
        details=[{"src":src,"dst":dst,"kind":"unknown"} for src,dst in index.get("edges",[])]
    allowed_kinds=config.get("dependency_kinds",["runtime","re-export","type-only","type-re-export","unknown"])
    for edge in details:
        src,dst=edge["src"],edge["dst"]
        kind=edge.get("kind","unknown")
        if kind not in allowed_kinds:
            continue
        for rule in config.get("forbidden_imports",[]):
            if matches(src,rule.get("from","")) and matches(dst,rule.get("to","")):
                findings.append({"type":"forbidden-import","src":src,"dst":dst,"dependency_kind":kind,"rule":json.dumps(rule),"disposition":"investigation_candidate" if edge.get("resolution_status")=="candidate" else "confirmed_policy_violation","evidence_basis":"candidate target binding unresolved" if edge.get("resolution_status")=="candidate" else "configured rule matched resolved static import; not a runtime defect"})
        src_system,dst_system=system_for(src,systems),system_for(dst,systems)
        if src_system and dst_system and src_system != dst_system:
            explicit,_=export_entries(dst_system,config)
            public=public_entry(dst_system,dst,config)
            heuristic_public=Path(dst).name.startswith(("index.","__init__."))
            if not public or (explicit and not heuristic_public):
                findings.append({"type":"deep-cross-boundary-import","src":src,"dst":dst,"dependency_kind":kind,
                                 "rule":f"{dst_system} public entrypoint",
                                 "disposition":"false_positive" if public else ("confirmed_policy_violation" if explicit and edge.get("resolution_status")!="candidate" else "investigation_candidate"),
                                 "evidence_basis":"explicit export policy permits specialized entrypoint; index-only heuristic rejected" if public else ("configured export policy excludes target" if explicit else "index-only convention is not an approved export policy")})
    # Recompute policy graph when semantic filtering is requested; old indices remain unknown.
    selected={(e["src"],e["dst"]) for e in details if e.get("kind","unknown") in allowed_kinds}
    previous=index.get("cycle_analysis",{})
    analysis=architecture_diagrams.cycle_search(selected,previous.get("max_cycles",50),previous.get("max_length",12),previous.get("work_limit",200000))
    sampled=analysis.pop("cycles")
    for cycle in sampled:
        kinds=sorted({e.get("kind","unknown") for e in details if e.get("kind","unknown") in allowed_kinds and (e["src"],e["dst"]) in set(zip(cycle,cycle[1:]+cycle[:1]))})
        pairs=set(zip(cycle,cycle[1:]+cycle[:1]))
        certain_pairs={(e["src"],e["dst"]) for e in details if e.get("kind","unknown") in allowed_kinds and e.get("resolution_status")!="candidate"}
        binding_uncertain=not pairs.issubset(certain_pairs)
        findings.append({"type":"cycle","src":" -> ".join(cycle),"dst":cycle[0],"rule":"acyclic dependencies",
                         "dependency_kinds":kinds,"disposition":"confirmed_policy_violation" if config.get("acyclic") is True and not binding_uncertain else "investigation_candidate",
                         "binding_uncertain":binding_uncertain,
                         "evidence_basis":"resolved static cycle; runtime loading and impact unverified"})
    incomplete=list(index.get("coverage",{}).get("limitations",[]))+analysis["reasons"]
    if not index.get("coverage"):
        incomplete.append("legacy or missing index coverage metadata; completeness unknown")
    if index.get("unresolved_imports"):
        incomplete.append(f"{len(index['unresolved_imports'])} unresolved imports; see input graph list")
    buckets=dispositions(findings,incomplete)
    violations=buckets["confirmed_policy_violations"]
    return {"schema_version":2,"violations":violations,"count":len(violations),"findings":buckets,
            "candidate_count":len(buckets["investigation_candidates"]),"cycle_analysis":analysis,
            "coverage":index.get("coverage",{"complete":False,"reason":"unknown"}),
            "unresolved_imports":index.get("unresolved_imports",[]),
            "methodology":contract("boundary-policy","resolved graph edges and explicit config","pattern matching; naming fallback advisory; bounded policy-graph cycle search",limits=analysis,incomplete=incomplete)}


def check(index: dict, config: dict) -> list[dict]:
    """Compatibility API returns confirmed configured violations only."""
    return report(index,config)["violations"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", default=".")
    parser.add_argument("--index")
    parser.add_argument("--config")
    parser.add_argument("--out")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    index = load_index(root, args.index)
    try:
        result=report(index,load_config(args.config))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    violations=result["violations"]
    if args.out:
        Path(args.out).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"confirmed policy violations: {len(violations)}; investigation candidates: {result['candidate_count']}; completeness: {result['methodology']['completeness']}")
    for v in violations[:50]:
        print(f"- {v['type']}: {v['src']} -> {v['dst']}")
    return 1 if violations else 0


if __name__ == "__main__":
    raise SystemExit(main())
