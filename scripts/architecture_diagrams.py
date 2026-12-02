#!/usr/bin/env python3
"""Generate portable architecture dependency diagrams and graph indexes."""

from __future__ import annotations

import argparse
import ast
import fnmatch
import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from architecture_report import contract, dispositions

SKIP_DIRS = {".mega", ".megatect", ".git", ".hg", ".next", ".turbo", ".venv", "__pycache__", "build", "coverage", "dist", "node_modules", "target", "venv"}
SUFFIXES = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
JS_IMPORT_RE = re.compile(r"""(?:from\s+["']([^"']+)["']|import\s*\(\s*["']([^"']+)["']\s*\)|require\(\s*["']([^"']+)["']\s*\))""")


def iter_files(root: Path) -> list[Path]:
    return sorted(
        path
        for path in root.rglob("*")
        if path.is_file()
        and path.suffix in SUFFIXES
        and not any(part in SKIP_DIRS for part in path.relative_to(root).parts)
    )


# Lexical JS/TS analysis: comments and literals are tokens, never executable imports.
TOKEN = re.compile(r"//[^\n]*|/\*[\s\S]*?\*/|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`|[A-Za-z_$][\w$]*|[^\s]", re.M)


def import_records(path: Path) -> tuple[list[dict], list[str]]:
    text = path.read_text(errors="replace")
    records, errors = [], []
    if path.suffix == ".py":
        try:
            tree = ast.parse(text)
        except SyntaxError as exc:
            return [], [f"Python parse error at line {exc.lineno}"]

        def walk(node, type_only=False):
            if isinstance(node, ast.If) and ((isinstance(node.test, ast.Name) and node.test.id == "TYPE_CHECKING") or (isinstance(node.test, ast.Attribute) and node.test.attr == "TYPE_CHECKING")):
                for child in node.body:
                    walk(child, True)
                for child in node.orelse:
                    walk(child, type_only)
                return
            if isinstance(node, ast.Import):
                for alias in node.names:
                    records.append({"specifier": alias.name, "kind": "type-only" if type_only else "runtime", "line": node.lineno})
            elif isinstance(node, ast.ImportFrom):
                spec = "." * node.level + (node.module or "")
                if not node.module:
                    for alias in node.names:
                        records.append({"specifier": spec + alias.name, "kind": "type-only" if type_only else "runtime", "line": node.lineno})
                else:
                    records.append({"specifier": spec, "kind": "type-only" if type_only else "runtime", "line": node.lineno, "imported_names":[alias.name for alias in node.names]})
            for child in ast.iter_child_nodes(node):
                walk(child, type_only)
        walk(tree)
        return records, errors
    tokens = [(m.group(), m.start()) for m in TOKEN.finditer(text) if not m.group().startswith(("//", "/*"))]
    values = [x[0] for x in tokens]
    def quoted(v):
        return v.startswith(("'", '"'))
    for i, (word, offset) in enumerate(tokens):
        if word not in {"import", "export", "require"}:
            continue
        if i and values[i-1] in {".", "?."}:
            continue
        tail = values[i+1:]
        if not tail:
            continue
        kind = "runtime"
        spec = None
        if tail[0] == "(" and word in {"import", "require"}:
            if len(tail) > 2 and quoted(tail[1]) and tail[2] == ")":
                spec = tail[1][1:-1]
            else:
                errors.append(f"nonliteral {word} at line {text.count(chr(10), 0, offset)+1}")
        elif word == "require":
            continue
        elif word == "import" and quoted(tail[0]):
            spec = tail[0][1:-1]
        else:
            # Stop at a statement boundary, never take a later declaration's from.
            end = next((j for j,v in enumerate(tail) if v in {";", "import", "export"}), len(tail))
            statement = tail[:end]
            if "from" in statement:
                pos = statement.index("from")
                if pos+1 < len(statement) and quoted(statement[pos+1]):
                    spec = statement[pos+1][1:-1]
                    clause = statement[:pos]
                    only_types = bool(len(clause)>1 and clause[0] == "type" and clause[1] != ",")
                    if clause and clause[0] == "{" and clause[-1] == "}":
                        groups = " ".join(clause[1:-1]).split(",")
                        only_types = all(g.strip().startswith("type ") and not g.strip().startswith("type as ") for g in groups if g.strip())
                    kind = ("type-re-export" if only_types else "re-export") if word == "export" else ("type-only" if only_types else "runtime")
        if spec is not None:
            if path.name.endswith(".d.ts"):
                kind = "type-re-export" if word == "export" else "type-only"
            records.append({"specifier": spec, "kind": kind, "line": text.count(chr(10),0,offset)+1})
    return records, errors


def read_imports(path: Path) -> list[str]:
    return [item["specifier"] for item in import_records(path)[0]]


def candidate_paths(base: Path, importer: Path | None = None) -> list[Path]:
    # Stable TS extension substitution; exact Python/JS paths otherwise first.
    suffixes=(".py",) if importer and importer.suffix==".py" else (".ts",".tsx",".js",".jsx",".mjs",".cjs")
    if importer and importer.suffix in {".ts",".tsx"} and base.suffix in {".js",".jsx"}:
        candidates=[base.with_suffix(ext) for ext in (".ts",".tsx",".d.ts",base.suffix)]
    else:
        candidates=[base]
    if not base.suffix:
        candidates.extend(Path(str(base)+suffix) for suffix in suffixes)
    for suffix in suffixes:
        candidates.append(base / f"index{suffix}")
        candidates.append(base / f"__init__{suffix}")
    return list(dict.fromkeys(candidates))


def python_module_index(root: Path, files: set[Path]) -> dict[str, Path]:
    index: dict[str, Path] = {}
    for path in sorted(files):
        if path.suffix != ".py":
            continue
        rel = path.relative_to(root)
        parts = list(rel.with_suffix("").parts)
        if parts[-1] == "__init__":
            parts = parts[:-1]
        if not parts:
            continue
        for i in range(len(parts)):
            index.setdefault(".".join(parts[i:]), path)
        index.setdefault(parts[-1], path)
    return index


def resolve_import(root: Path, importer: Path, spec: str, files: set[Path], py_index: dict[str, Path] | None = None) -> Path | None:
    bases = []
    py_index = py_index or {}
    if importer.suffix == ".py" and spec and not spec.startswith("."):
        parts = spec.split(".")
        for i in range(len(parts), 0, -1):
            candidate = ".".join(parts[:i])
            if candidate in py_index and py_index[candidate] != importer:
                return py_index[candidate]
    if spec.startswith(".") and importer.suffix != ".py":
        bases.append((importer.parent / spec).resolve())
    elif spec.startswith("."):
        dots = len(spec) - len(spec.lstrip("."))
        rel = spec[dots:].replace(".", "/")
        base = importer.parent
        for _ in range(max(dots - 1, 0)):
            base = base.parent
        bases.append(base / rel)
    elif spec.startswith("@/") or spec.startswith("~/"):
        bases.append(root / "src" / spec[2:])
    elif "." in spec and not spec.startswith("@"):
        bases.append(root / spec.replace(".", "/"))
    else:
        return None
    for base in bases:
        for candidate in candidate_paths(base,importer):
            if candidate in files:
                return candidate
    return None


def discover_system_root(root: Path) -> Path:
    for rel in ("src/systems", "systems", "src"):
        path = root / rel
        if path.is_dir():
            return path
    return root


def system_name(path: Path, system_root: Path) -> str:
    try:
        rel = path.relative_to(system_root)
    except ValueError:
        return "_root"
    return rel.parts[0] if rel.parts else "_root"


def node_id(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def safe_id(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_]", "_", value)


def mermaid(edges: set[tuple[str, str]], nodes: set[str]) -> str:
    lines = ["flowchart LR"]
    for node in sorted(nodes):
        lines.append(f'  {safe_id(node)}["{node}"]')
    for src, dst in sorted(edges):
        lines.append(f"  {safe_id(src)} --> {safe_id(dst)}")
    return "\n".join(lines) + "\n"


def dot(edges: set[tuple[str, str]], nodes: set[str]) -> str:
    lines = ["digraph architecture {", '  rankdir="LR";']
    lines.extend(f'  "{node}";' for node in sorted(nodes))
    lines.extend(f'  "{src}" -> "{dst}";' for src, dst in sorted(edges))
    lines.append("}")
    return "\n".join(lines) + "\n"


def run_quiet(cmd: list[str]) -> bool:
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except (OSError, subprocess.CalledProcessError):
        return False


def render_svg(mmd: Path, dot_file: Path) -> None:
    if shutil.which("dot"):
        run_quiet(["dot", "-Tsvg", str(dot_file), "-o", str(dot_file.with_suffix(".dot.svg"))])
    if shutil.which("mmdc"):
        run_quiet(["mmdc", "-i", str(mmd), "-o", str(mmd.with_suffix(".mmd.svg"))])
    elif shutil.which("npx"):
        run_quiet(["npx", "-y", "@mermaid-js/mermaid-cli", "-i", str(mmd), "-o", str(mmd.with_suffix(".mmd.svg"))])


def write_graph(out: Path, stem: str, edges: set[tuple[str, str]], nodes: set[str], render: bool) -> None:
    mmd = out / f"{stem}.mmd"
    dot_file = out / f"{stem}.dot"
    mmd.write_text(mermaid(edges, nodes), encoding="utf-8")
    dot_file.write_text(dot(edges, nodes), encoding="utf-8")
    if render:
        render_svg(mmd, dot_file)


def cyclic_components(edges: set[tuple[str,str]]) -> list[set[str]]:
    """Iterative Kosaraju: discard DAG paths before bounded cycle enumeration."""
    forward, reverse=defaultdict(set),defaultdict(set)
    for src,dst in edges:
        forward[src].add(dst);reverse[dst].add(src)
    nodes=sorted(set(forward)|set(reverse))
    seen,finished=set(),[]
    for start in nodes:
        if start in seen: continue
        seen.add(start)
        stack=[(start,iter(sorted(forward[start])))]
        while stack:
            node,children=stack[-1]
            nxt=next(children,None)
            if nxt is None:
                finished.append(node);stack.pop()
            elif nxt not in seen:
                seen.add(nxt);stack.append((nxt,iter(sorted(forward[nxt]))))
    seen=set();components=[]
    for start in reversed(finished):
        if start in seen: continue
        component=set();stack=[start];seen.add(start)
        while stack:
            node=stack.pop();component.add(node)
            for nxt in sorted(reverse[node]):
                if nxt not in seen: seen.add(nxt);stack.append(nxt)
        if len(component)>1 or (start,start) in edges: components.append(component)
    return sorted(components,key=lambda c:min(c))


def cycle_search(edges: set[tuple[str, str]], max_cycles=50, max_length=12, work_limit=200000) -> dict:
    for name, value in (("max_cycles",max_cycles),("max_length",max_length),("work_limit",work_limit)):
        if type(value) is not int or value < 1:
            raise ValueError(f"{name} must be a positive integer")
    graph = defaultdict(set)
    for src, dst in edges:
        graph[src].add(dst)
    components=cyclic_components(edges)
    membership={node:component for component in components for node in component}
    ordered = {node: sorted(target for target in targets if target in membership.get(node,set())) for node, targets in graph.items() if node in membership}
    found, work, length_limited, exhausted = [], 0, False, False
    # Each directed cycle is emitted only from its lexical minimum node.
    # Iterative DFS avoids recursion limits; one extra cycle witnesses truncation.
    for start in sorted(ordered):
        stack = [(start, [start], iter(ordered.get(start, [])))]
        while stack:
            node, path, children = stack[-1]
            nxt = next(children, None)
            if nxt is None:
                stack.pop()
                continue
            work += 1
            if work > work_limit:
                exhausted = True
                break
            if nxt == start:
                found.append(path)
                if len(found) > max_cycles:
                    break
            elif nxt > start and nxt not in path:
                if len(path) < max_length:
                    stack.append((nxt, path+[nxt], iter(ordered.get(nxt, []))))
                else:
                    length_limited = True
        if exhausted or len(found) > max_cycles:
            break
    truncated = len(found) > max_cycles
    complete = not (truncated or exhausted or length_limited)
    reasons = []
    if truncated:
        reasons.append("cycle sample cap reached; additional cycle witnessed")
    if length_limited:
        reasons.append("path-length bound pruned search; longer cycles may be missed")
    if exhausted:
        reasons.append("work budget exhausted; search incomplete")
    result = found[:max_cycles]
    return {"cycles": result, "reported_count": len(result), "max_cycles": max_cycles,
            "max_length": max_length, "truncated": truncated, "complete": complete,
            "total_count": len(found) if complete else None, "lower_bound": len(found),
            "work_limit": work_limit, "work_used": min(work,work_limit), "reasons": reasons,
            "cyclic_components":len(components),"preprocessing":"iterative SCC O(V+E), outside enumeration work budget",
            "scope": "resolved static graph only; not whole-project semantic completeness"}


def cycles(edges: set[tuple[str, str]], max_cycles=50, max_length=12, work_limit=200000) -> list[list[str]]:
    """Compatibility view: bounded sample only. Use cycle_search for coverage."""
    return cycle_search(edges,max_cycles,max_length,work_limit)["cycles"]


def classify_file(path: Path, root: Path, system_root: Path, config: dict) -> str:
    relative = node_id(path,root)
    matching = [name for name,patterns in config.get("module_groups",{}).items()
                if any(fnmatch.fnmatchcase(relative,p) or relative.startswith(p.rstrip("/")+"/") for p in patterns)]
    if len(matching)>1:
        raise ValueError(f"ambiguous module_groups classification for {relative}: {matching}")
    if matching:
        return matching[0]
    if path.is_relative_to(system_root):
        return system_name(path,system_root)
    # Retain each external directory rather than merging unrelated infrastructure.
    return "outside:" + (path.relative_to(root).parts[0] if len(path.relative_to(root).parts)>1 else "root-files")


def validate_config(config: dict):
    if not isinstance(config,dict):
        raise ValueError("analysis config must be an object")
    groups=config.get("module_groups",{})
    if not isinstance(groups,dict) or any(not isinstance(k,str) or not isinstance(v,list) or not v or any(not isinstance(p,str) or not p for p in v) for k,v in groups.items()):
        raise ValueError("module_groups must map names to nonempty pattern lists")


def top_hubs(edges: set[tuple[str, str]], limit: int = 20) -> dict[str, list[dict[str, object]]]:
    incoming = Counter(dst for _, dst in edges)
    outgoing = Counter(src for src, _ in edges)
    return {
        "incoming": [{"node": k, "count": v} for k, v in incoming.most_common(limit)],
        "outgoing": [{"node": k, "count": v} for k, v in outgoing.most_common(limit)],
    }


def generate(root: Path, out: Path, system_root: Path | None = None, render: bool = True,
             config: dict | None = None, max_cycles=50, max_cycle_length=12, cycle_work_limit=200000) -> dict[str, object]:
    root = root.resolve()
    config = {} if config is None else config
    validate_config(config)
    # Validate before writing outputs.
    cycle_search(set(),max_cycles,max_cycle_length,cycle_work_limit)
    out.mkdir(parents=True, exist_ok=True)
    system_root = (system_root or discover_system_root(root)).resolve()
    files = set(iter_files(root))
    py_index = python_module_index(root,files)
    file_edges, system_edges = set(), set()
    systems = defaultdict(set)
    details, unresolved, parse_errors = [], [], []
    for src in sorted(files):
        src_id = node_id(src, root)
        src_system = classify_file(src,root,system_root,config)
        systems[src_system].add(src_id)
        records, errors = import_records(src)
        parse_errors.extend({"source":src_id,"reason":error} for error in errors)
        for record in records:
            spec = record["specifier"]
            dst = resolve_import(root, src, spec, files, py_index)
            if src.suffix == ".py" and record.get("imported_names"):
                for name in record["imported_names"]:
                    if name == "*":
                        continue
                    sub_spec = spec + ("" if spec.endswith(".") else ".") + name
                    sub = resolve_import(root,src,sub_spec,files,py_index)
                    if sub and sub != dst:
                        sub_id=node_id(sub,root)
                        file_edges.add((src_id,sub_id))
                        details.append({"src":src_id,"dst":sub_id,**record,"specifier":sub_spec,"resolution_status":"candidate", "resolution_basis":"Python imported submodule candidate; binding not executed"})
                        sub_system=classify_file(sub,root,system_root,config)
                        if src_system != sub_system:
                            system_edges.add((src_system,sub_system))
            if not dst:
                unresolved.append({"source":src_id,**record,"resolution":"unresolved-local" if spec.startswith((".","@/","~/")) else "external-or-unresolved", "reason":"portable resolver could not map to scanned source; bare imports may be external dependencies"})
                continue
            dst_id = node_id(dst, root)
            dst_system = classify_file(dst,root,system_root,config)
            file_edges.add((src_id, dst_id))
            details.append({"src":src_id,"dst":dst_id,**record})
            if src_system != dst_system:
                system_edges.add((src_system, dst_system))
    nodes = {node_id(path, root) for path in files}
    write_graph(out, "whole-repo", file_edges, nodes, render)
    for name, system_nodes in sorted(systems.items()):
        write_graph(out, f"system-{safe_id(name)}", {e for e in file_edges if e[0] in system_nodes and e[1] in system_nodes}, system_nodes, render)
    write_graph(out, "meta-systems", system_edges, set(systems), render)
    analysis = cycle_search(file_edges,max_cycles,max_cycle_length,cycle_work_limit)
    system_analysis = cycle_search(system_edges,max_cycles,max_cycle_length,cycle_work_limit)
    runtime_edges={(e["src"],e["dst"]) for e in details if e["kind"] in {"runtime","re-export"}}
    runtime_analysis=cycle_search(runtime_edges,max_cycles,max_cycle_length,cycle_work_limit)
    type_edges={(e["src"],e["dst"]) for e in details if e["kind"] in {"type-only","type-re-export"}}
    type_analysis=cycle_search(type_edges,max_cycles,max_cycle_length,cycle_work_limit)
    limitations = ["JS/TS lexical imports and Python AST; not compiler-complete or runtime execution evidence",
                    "Only .py/.js/.jsx/.ts/.tsx/.mjs/.cjs; computed imports, package conditions, arbitrary aliases and Python symbol binding are not fully resolved",
                    "Runtime-capable view includes value re-exports; emitted code/runtime loading depends on compiler settings"]
    reasons=limitations+analysis["reasons"]
    if unresolved: reasons.append(f"{len(unresolved)} unresolved import declarations; external or missing local targets listed")
    if parse_errors: reasons.append(f"{len(parse_errors)} parse or computed-import gaps")
    index = {
        "schema_version":2,"root": str(root),"system_root": str(system_root),
        "files": len(files),"file_edges":len(file_edges),
        "systems":{name:sorted(values) for name,values in sorted(systems.items())},
        "classification":{"module_groups":config.get("module_groups",{}),"fallback":"first directory under system root; outside:<top-level-directory> otherwise"},
        "system_edges": sorted(system_edges),"edges":sorted(file_edges),"edge_details":details,
        "cycles":analysis.pop("cycles"),"cycle_analysis":analysis,
        "system_cycles":system_analysis.pop("cycles"),"system_cycle_analysis":system_analysis,
        "runtime_cycles":runtime_analysis.pop("cycles"),"runtime_cycle_analysis":runtime_analysis,
        "type_only_cycles":type_analysis.pop("cycles"),"type_only_cycle_analysis":type_analysis,
        "unresolved_imports":unresolved,"parse_errors":parse_errors,
        "coverage":{"complete":False,"unresolved_imports":len(unresolved),"parse_errors":len(parse_errors),"limitations":limitations},
        "methodology":contract("dependency-graph",str(root),"lexical JS/TS imports, Python AST; iterative SCC then deterministic directed simple-cycle DFS, canonical start; budgeted enumeration",sorted(SKIP_DIRS),{"cycle_sample":max_cycles,"cycle_path_length":max_cycle_length,"cycle_work":cycle_work_limit,"hubs":20},reasons),
        "findings":dispositions(incomplete=reasons),"top_hubs":top_hubs(file_edges),
    }
    (out / "architecture-index.json").write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    return index


def self_test() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "src/systems/a").mkdir(parents=True)
        (root / "src/systems/b").mkdir(parents=True)
        (root / "src/systems/a/index.ts").write_text('import { b } from "../b";\nexport const a = b;\n', encoding="utf-8")
        (root / "src/systems/b/index.ts").write_text("export const b = 1;\n", encoding="utf-8")
        index = generate(root, root / "docs/architecture-graphs", render=False)
        assert ("a", "b") in {tuple(edge) for edge in index["system_edges"]}
        assert index["top_hubs"]["outgoing"]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", default=".")
    parser.add_argument("--out", default="docs/architecture-graphs")
    parser.add_argument("--systems-root")
    parser.add_argument("--no-render", action="store_true")
    parser.add_argument("--analysis-config", help="JSON module_groups classification policy")
    parser.add_argument("--max-cycles", type=int, default=50, help="maximum reported cycle samples (not a total)")
    parser.add_argument("--max-cycle-length", type=int, default=12, help="maximum distinct nodes per cycle; longer cycles may be missed")
    parser.add_argument("--cycle-work-limit", type=int, default=200000, help="maximum edge visits per cycle search")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        self_test()
        print("architecture_diagrams self-test passed")
        return 0
    root = Path(args.root)
    out = Path(args.out)
    if not out.is_absolute():
        out = root / out
    system_root = Path(args.systems_root) if args.systems_root else None
    try:
        config=json.loads(Path(args.analysis_config).read_text()) if args.analysis_config else {}
        index = generate(root, out, system_root, render=not args.no_render, config=config,
                         max_cycles=args.max_cycles,max_cycle_length=args.max_cycle_length,cycle_work_limit=args.cycle_work_limit)
    except (ValueError,OSError) as exc:
        parser.error(str(exc))
    print(f"cycle samples: {len(index['cycles'])}; total={index['cycle_analysis']['total_count']}; truncated={index['cycle_analysis']['truncated']}; graph-search complete={index['cycle_analysis']['complete']}")
    print(f"wrote {out}: {index['files']} files, {index['file_edges']} edges, {len(index['systems'])} systems")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
