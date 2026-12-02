#!/usr/bin/env python3
"""Create a lightweight architecture inventory for a repository."""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import architecture_canonical_sources  # noqa: E402
import architecture_evidence  # noqa: E402
from architecture_report import contract, dispositions, generated_paths

SKIP_DIRS = {".mega", ".megatect", ".git", "node_modules", ".next", "dist", "build", "target", ".venv", "venv", "__pycache__"}
INTEGRATION_RE = re.compile(
    r"\b(vercel|supabase|stripe|resend|openai|anthropic|cloudflare|s3|aws|gcp|azure|postgres|redis|qdrant|pinecone|influx|tailscale)\b",
    re.I,
)
INTEGRATION_PACKAGES = {
    "supabase": {"@supabase/supabase-js", "supabase"},
    "stripe": {"stripe"},
    "openai": {"openai"},
    "anthropic": {"@anthropic-ai/sdk", "anthropic"},
    "cloudflare": {"wrangler", "@cloudflare/workers-types"},
    "postgres": {"pg", "postgres", "psycopg", "psycopg2", "sqlalchemy"},
    "redis": {"redis", "ioredis"},
    "vercel": {"@vercel/analytics", "vercel"},
    "resend": {"resend"},
    "aws": {"aws-sdk", "@aws-sdk/client-s3", "boto3"},
    "gcp": {"@google-cloud/storage", "google-cloud-storage"},
    "azure": {"@azure/storage-blob"},
    "qdrant": {"@qdrant/js-client-rest", "qdrant-client"},
    "pinecone": {"@pinecone-database/pinecone", "pinecone-client"},
    "influx": {"@influxdata/influxdb-client", "influxdb-client"},
    "tailscale": {"tailscale"},
}


def iter_files(root: Path, exclusions=()) -> list[Path]:
    out = []
    for path in root.rglob("*"):
        try:
            rel = path.relative_to(root)
        except ValueError:
            continue
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if path.is_file() and rel.as_posix() not in exclusions:
            out.append(path)
    return sorted(out)


def rel(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def read_toml(path: Path) -> dict:
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def package_dependencies(root: Path, package: dict) -> dict[str, list[str]]:
    deps: dict[str, list[str]] = {}
    if package:
        node_deps = {**package.get("dependencies", {}), **package.get("devDependencies", {})}
        for integration, packages in INTEGRATION_PACKAGES.items():
            matches = sorted(packages.intersection(node_deps))
            if matches:
                deps.setdefault(integration, []).extend(f"package.json:{name}" for name in matches)
    pyproject = read_toml(root / "pyproject.toml") if (root / "pyproject.toml").exists() else {}
    py_deps = [str(item).split("=", 1)[0].split("<", 1)[0].split(">", 1)[0].lower() for item in pyproject.get("project", {}).get("dependencies", [])]
    cargo = read_toml(root / "Cargo.toml") if (root / "Cargo.toml").exists() else {}
    cargo_deps = set((cargo.get("dependencies", {}) or {}).keys())
    for integration, packages in INTEGRATION_PACKAGES.items():
        for name in sorted(packages):
            if name.lower() in py_deps:
                deps.setdefault(integration, []).append(f"pyproject.toml:{name}")
            if name in cargo_deps:
                deps.setdefault(integration, []).append(f"Cargo.toml:{name}")
    return deps


def import_evidence(path: Path, text: str) -> set[str]:
    found: set[str] = set()
    for integration, packages in INTEGRATION_PACKAGES.items():
        for package in packages:
            if re.search(rf"(from|import|require\()\s*[\"']?{re.escape(package)}\b", text):
                found.add(integration)
    return found


def config_evidence(path: Path, text: str) -> set[str]:
    found: set[str] = set()
    if path.name.lower() in {"expected.json", "fixture.json"}:
        return found
    lower = path.name.lower() + "\n" + text.lower()
    for integration in INTEGRATION_PACKAGES:
        if integration in lower and path.suffix.lower() in {".json", ".toml", ".yaml", ".yml"}:
            found.add(integration)
    return found


def is_runtime_evidence_file(path_rel: str) -> bool:
    lower = path_rel.lower()
    return not (
        lower.startswith("tests/fixtures/")
        or lower.startswith("test/fixtures/")
        or lower.startswith("evals/")
        or lower.startswith("agents/")
        or "/fixtures/" in lower
        or lower.endswith("/expected.json")
    )


def detect(root: Path, generated_output_dirs=()) -> dict[str, object]:
    excluded=generated_paths(root,generated_output_dirs)
    files = iter_files(root,excluded)
    rels = [rel(p, root) for p in files]
    runtime_rels = [p for p in rels if is_runtime_evidence_file(p)]
    package = read_json(root / "package.json") if (root / "package.json").exists() else {}

    stacks = []
    if package:
        stacks.append("node")
        deps = {**package.get("dependencies", {}), **package.get("devDependencies", {})}
        for name in ["next", "react", "vite", "express", "fastapi", "supabase", "prisma"]:
            if name in deps:
                stacks.append(name)
    if any(p.endswith((".py", "pyw")) for p in runtime_rels) or (root / "pyproject.toml").exists():
        stacks.append("python")
    if any(p.endswith(".rs") for p in runtime_rels) or (root / "Cargo.toml").exists():
        stacks.append("rust")
    if any(p.endswith(".go") for p in runtime_rels) or (root / "go.mod").exists():
        stacks.append("go")

    api_routes = [p for p in runtime_rels if "/api/" in p or p.startswith(("api/", "pages/api/"))]
    workers = [p for p in runtime_rels if re.search(r"(worker|queue|cron|job|scheduler)", p, re.I)]
    schemas = [p for p in runtime_rels if re.search(r"(schema|migration|prisma|sql|model)", p, re.I)]
    configs = [p for p in runtime_rels if re.search(r"(^|/)(\\.env|.*config\\.|Dockerfile|docker-compose|vercel|netlify|cloudflare|wrangler)", p, re.I)]
    docs = [p for p in rels if p.lower().endswith((".md", ".mdx", ".rst")) or p.startswith("docs/")]
    entrypoints = [p for p in rels if p in {"src/main.ts", "src/main.tsx", "src/index.ts", "src/app/page.tsx", "app/page.tsx", "main.py", "app.py"}]

    package_evidence = package_dependencies(root, package)
    evidence_by_integration: dict[str, dict[str, object]] = {}
    keyword_only: dict[str, set[str]] = {}
    for p in files:
        if p.suffix.lower() not in {".ts", ".tsx", ".js", ".jsx", ".py", ".rs", ".go", ".toml", ".json", ".yml", ".yaml"}:
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")[:20000]
        path_rel = rel(p, root)
        if not is_runtime_evidence_file(path_rel):
            continue
        for integration in import_evidence(p, text):
            evidence_by_integration.setdefault(integration, {"sources": [], "kinds": set()})
            evidence_by_integration[integration]["sources"].append(architecture_evidence.source(path_rel, "import", integration))
            evidence_by_integration[integration]["kinds"].add("import")
        for integration in config_evidence(p, text):
            evidence_by_integration.setdefault(integration, {"sources": [], "kinds": set()})
            evidence_by_integration[integration]["sources"].append(architecture_evidence.source(path_rel, "config", integration))
            evidence_by_integration[integration]["kinds"].add("config")
        for match in INTEGRATION_RE.finditer(text):
            keyword_only.setdefault(match.group(1).lower(), set()).add(path_rel)

    for integration, details in package_evidence.items():
        evidence_by_integration.setdefault(integration, {"sources": [], "kinds": set()})
        for detail in details:
            path_name, package_name = detail.split(":", 1)
            evidence_by_integration[integration]["sources"].append(architecture_evidence.source(path_name, "manifest", package_name))
        evidence_by_integration[integration]["kinds"].add("manifest")

    integration_evidence = []
    confirmed = []
    for integration in sorted(set(evidence_by_integration) | set(keyword_only)):
        details = evidence_by_integration.get(integration)
        if details:
            kinds = set(details["kinds"])
            status = "confirmed" if "manifest" in kinds and ("import" in kinds or "config" in kinds) else "probable"
            rec = architecture_evidence.record(
                integration,
                "integration",
                status,
                list(details["sources"]),
                missing_evidence=[] if status == "confirmed" else ["additional runtime/config evidence"],
            )
            if status in {"confirmed", "probable"}:
                confirmed.append(integration)
        else:
            rec = architecture_evidence.record(
                integration,
                "integration",
                "mentioned",
                [architecture_evidence.source(path, "keyword", integration) for path in sorted(keyword_only[integration])],
                missing_evidence=["manifest dependency", "source import", "runtime configuration"],
            )
        rec["evidence_scope"]="static reference only; status/confidence do not certify runtime use"
        integration_evidence.append(rec)

    canonical = architecture_canonical_sources.discover(root,generated_output_dirs)

    return {
        "schema_version":2,
        "methodology":contract("source-inventory",str(root),"path conventions, manifest dependencies, import/config regex and keyword references",sorted(SKIP_DIRS)+excluded,{"text_chars_per_file":20000,"docs_reported":200},["Path counts are not services or runtime units; only configured regex/manifests/languages scanned","Text scanning uses first 20000 characters; docs list limited to 200"]),
        "findings":dispositions(incomplete=["No compiler or deployment/runtime verification; path heuristics may miss or misclassify files"]),
        "root": str(root),
        "files": len(files),
        "stacks": sorted(set(stacks)),
        "package_scripts": package.get("scripts", {}),
        "entrypoints": sorted(entrypoints),
        "api_routes": sorted(api_routes),
        "workers": sorted(workers),
        "schemas": sorted(schemas),
        "configs": sorted(configs),
        "docs": sorted(docs[:200]),
        "integrations": sorted(confirmed),
        "integration_evidence": integration_evidence,
        "canonical_sources": canonical,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", default=".")
    parser.add_argument("--generated-output-dir",action="append",default=[])
    parser.add_argument("--out", default="architecture-inventory.json")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    data = detect(root,args.generated_output_dir)
    out = Path(args.out)
    if not out.is_absolute():
        out = root / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out}: {data['files']} files, stacks={','.join(data['stacks']) or 'unknown'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
