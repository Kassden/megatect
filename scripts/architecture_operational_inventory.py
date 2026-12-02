#!/usr/bin/env python3
"""Create a deterministic operational architecture inventory for a repository."""

from __future__ import annotations

import argparse
import json
import re
import tempfile
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
def generated_paths(*args, **kwargs):
    from architecture_report import generated_paths as shared_generated_paths
    return shared_generated_paths(*args, **kwargs)

SKIP_DIRS = {".mega", ".megatect", ".git", ".hg", ".next", ".turbo", ".venv", "__pycache__", "build", "coverage", "dist", "node_modules", "target", "venv", "local-sources"}
TEXT_LIMIT = 80000
TEXT_SUFFIXES = {".env", ".json", ".toml", ".yaml", ".yml", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".py", ".go", ".rs", ".sh", ".sql", ".prisma", ".md"}
RUNTIME_RE = re.compile(r"\b(server|serve|dev|start|worker|queue|cron|schedule|scheduler|job|daemon|consumer|ingest|sync|migrate|seed)\b", re.I)
ENV_RE = re.compile(r"\b([A-Z][A-Z0-9_]{2,})\b")
ENV_ASSIGN_RE = re.compile(r"^\s*([A-Z][A-Z0-9_]{2,})\s*=", re.M)
ENV_ACCESS_RE = re.compile(r"(?:process\.env\.|process\.env\[['\"]|os\.environ(?:\.get)?\(['\"]|getenv\(['\"])([A-Z][A-Z0-9_]{2,})")
URLISH_ENV_RE = re.compile(r"(URL|URI|DSN|DATABASE|POSTGRES|REDIS|QUEUE|BROKER|KAFKA|RABBIT|S3|BUCKET|SUPABASE|QDRANT|PINECONE|INFLUX|CLICKHOUSE)", re.I)
HEALTH_RE = re.compile(r"\b(health|ready|readiness|live|liveness|startup|heartbeat|metrics|prometheus|otel|opentelemetry|sentry|datadog|newrelic)\b", re.I)
BACKING_RE = re.compile(r"\b(postgres|postgresql|mysql|sqlite|redis|kafka|rabbitmq|sqs|sns|pubsub|s3|r2|gcs|azure blob|supabase|prisma|drizzle|qdrant|pinecone|influx|clickhouse|elasticsearch|opensearch)\b", re.I)
DEPLOYMENT_NAMES = {
    "Dockerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
    "compose.yml",
    "compose.yaml",
    "Procfile",
    "vercel.json",
    "netlify.toml",
    "wrangler.toml",
    "fly.toml",
    "render.yaml",
    "railway.json",
    "kubernetes.yaml",
    "k8s.yaml",
}


def rel(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def iter_files(root: Path, exclusions=()) -> list[Path]:
    files = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        try:
            parts = path.relative_to(root).parts
        except ValueError:
            continue
        if any(part in SKIP_DIRS for part in parts):
            continue
        if rel(path,root) not in exclusions:
            files.append(path)
    return sorted(files)


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def read_text(path: Path, limit: int = TEXT_LIMIT) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")[:limit]
    except Exception:
        return ""


def file_kind(path: Path, root: Path) -> str:
    r = rel(path, root)
    name = path.name
    lower = r.lower()
    if name == "package.json":
        return "package"
    if name in DEPLOYMENT_NAMES or ".github/workflows/" in lower or lower.startswith((".github/workflows/", "deploy/", "deployment/", "k8s/", "kubernetes/", "infra/")):
        return "deployment"
    if name.startswith(".env") or lower.endswith(".env") or "/.env" in lower:
        return "env"
    if re.search(r"(worker|queue|cron|schedule|scheduler|job|daemon|consumer|ingest|sync)", lower):
        return "runtime"
    if re.search(r"(health|ready|live|heartbeat|metrics|observability|telemetry|slo|alert|runbook)", lower):
        return "telemetry"
    if re.search(r"(schema|migration|prisma|drizzle|sql)", lower):
        return "state"
    return "source"


def operational_doc(path: Path, root: Path) -> bool:
    r = rel(path, root).lower()
    if not path.suffix.lower() in {".md", ".mdx", ".rst", ".txt"}:
        return False
    return bool(re.search(r"(runbook|operations|operational|slo|sla|alert|incident|oncall|deploy|release|rollback|migration)", r))


def should_scan_text(path: Path, root: Path, kind: str) -> bool:
    if operational_doc(path, root):
        return True
    if path.suffix.lower() in {".md", ".mdx", ".rst", ".txt"}:
        return False
    return path.suffix in TEXT_SUFFIXES or path.name in DEPLOYMENT_NAMES or kind != "source"


def classify_env_key(key: str) -> str:
    k = key.upper()
    if "DATABASE" in k or "POSTGRES" in k or "MYSQL" in k or "SQLITE" in k:
        return "database"
    if "REDIS" in k or "CACHE" in k:
        return "cache"
    if "QUEUE" in k or "BROKER" in k or "KAFKA" in k or "RABBIT" in k or "SQS" in k:
        return "queue"
    if "BUCKET" in k or "S3" in k or "R2" in k or "GCS" in k or "BLOB" in k:
        return "object-store"
    if "OTEL" in k or "SENTRY" in k or "DATADOG" in k or "NEW_RELIC" in k or "PROMETHEUS" in k:
        return "telemetry"
    if "URL" in k or "URI" in k or "DSN" in k:
        return "external-service"
    return "config"


def collect_package(root: Path) -> tuple[dict, list[dict], list[dict], list[dict]]:
    package = read_json(root / "package.json")
    if not isinstance(package, dict):
        package = {}
    runtime_units = []
    deployment = []
    backing_services = []
    scripts = package.get("scripts", {})
    for name, cmd in (scripts.items() if isinstance(scripts, dict) else []):
        if RUNTIME_RE.search(name) or RUNTIME_RE.search(str(cmd)):
            runtime_units.append({"id": f"script:{name}", "kind": "package-script", "command": str(cmd), "source": "package.json"})
        if re.search(r"\b(deploy|build|preview|release|migrate|seed)\b", name, re.I):
            deployment.append({"kind": "package-script", "name": name, "command": str(cmd), "source": "package.json"})
    deps = {}
    for key in ("dependencies", "devDependencies"):
        if isinstance(package.get(key), dict):
            deps.update(package[key])
    dep_text = " ".join(deps)
    for service in sorted({m.group(1).lower() for m in BACKING_RE.finditer(dep_text)}):
        backing_services.append({"kind": service, "source": "package.json"})
    return package, runtime_units, deployment, backing_services


def collect_env_keys(path: Path, root: Path, text: str) -> list[dict]:
    keys = set()
    if file_kind(path, root) == "env":
        keys.update(match.group(1) for match in ENV_ASSIGN_RE.finditer(text))
    keys.update(match.group(1) for match in ENV_ACCESS_RE.finditer(text))
    keys = {key for key in keys if URLISH_ENV_RE.search(key) or key.startswith(("OTEL_", "SENTRY_", "AWS_", "GCP_", "AZURE_", "VERCEL_", "NEXT_PUBLIC_", "CLOUDFLARE_"))}
    return [{"key": key, "class": classify_env_key(key), "source": rel(path, root)} for key in sorted(keys)]


def report_metadata(scanner: str, scope: dict, algorithm: dict, exclusions=None, limits=None, incomplete=None, findings=None) -> dict:
    """Load the shared contract at call time so standalone imports remain usable."""
    methodology = {"scanner": scanner, "scope": scope, "algorithm": algorithm,
                   "exclusions": exclusions or [], "limits": limits or {}}
    try:
        from architecture_report import contract, dispositions
    except ModuleNotFoundError as exc:
        if exc.name != "architecture_report":
            raise
        gaps = list(incomplete or [])
        buckets = {"confirmed_policy_violations": [], "investigation_candidates": list(findings or []),
                   "false_positives": [], "incomplete_analysis": [{"disposition": "incomplete_analysis", "reason": gap} for gap in gaps]}
        metadata = {**methodology, "completeness": "incomplete" if gaps else "bounded-static-only",
                    "limitations": gaps, **buckets}
    else:
        metadata = {**contract(scanner, scope, algorithm, exclusions=exclusions, limits=limits, incomplete=incomplete),
                    **dispositions(findings=findings, incomplete=incomplete)}
    method = {key: value for key, value in metadata.items() if key not in {"confirmed_policy_violations", "investigation_candidates", "false_positives", "incomplete_analysis"}}
    return {**metadata, "methodology": method}


def upstream_summary(data):
    method=data.get("methodology",{})
    incomplete=data.get("incomplete_analysis",[])
    return {"scanner":method.get("scanner","unknown"),"scope":method.get("scope","unknown"),
            "exclusions":method.get("exclusions",[]),"limits":method.get("limits",{}),
            "completeness":method.get("completeness","unknown"),"incomplete_count":len(incomplete),
            "incomplete_sample":incomplete[:4],"omitted_incomplete":max(0,len(incomplete)-4),
            "full_detail":"consult upstream source artifact; summary is bounded"}


def method_markdown(data: dict) -> list[str]:
    """Render the same machine-readable contract and upstream coverage in Markdown."""
    fields = {key: data[key] for key in ("methodology", "completeness", "limitations", "upstream_analysis", "confirmed_policy_violations", "investigation_candidates", "false_positives", "incomplete_analysis") if key in data}
    return ["", "## Methodology and completeness", "", "```json", json.dumps(fields, indent=2, sort_keys=True), "```"]


def declaration(item: dict) -> dict:
    return {**item, "evidence_type": "static_declaration", "evidence_scope": "repository_text_or_path",
            "runtime_status": "unverified", "interpretation": "Static fact only; does not establish deployment, reachability, ownership or health."}


def collect_files(root: Path, exclusions=()) -> dict:
    runtime_units = []
    deployment = []
    config_sources = []
    backing_services = []
    telemetry = []
    state_surfaces = []
    env_keys = []
    capability_hints = set()
    scanned = []
    skipped = []
    incomplete = []

    for path in iter_files(root,exclusions):
        r = rel(path, root)
        kind = file_kind(path, root)
        text = ""
        if should_scan_text(path, root, kind):
            try:
                # Read one extra character to detect truncation without retaining file values.
                with path.open(encoding="utf-8", errors="replace") as handle:
                    bounded = handle.read(TEXT_LIMIT + 1)
                text = bounded[:TEXT_LIMIT]
                scanned.append(r)
                if len(bounded) > TEXT_LIMIT:
                    incomplete.append({"reason": "text_truncated", "source": r, "character_limit": TEXT_LIMIT})
                if "\ufffd" in text:
                    incomplete.append({"reason": "decode_replacement", "source": r})
            except OSError as exc:
                incomplete.append({"reason": "text_unreadable", "source": r, "error_type": type(exc).__name__})
        else:
            skipped.append(r)
        if kind == "deployment":
            deployment.append({"kind": "file", "source": r})
        if kind == "env":
            config_sources.append({"kind": "env-file", "source": r})
        elif re.search(r"(config|settings|env|secret)", r, re.I):
            config_sources.append({"kind": "config-file", "source": r})
        if kind == "runtime":
            runtime_units.append({"id": f"file:{r}", "kind": "runtime-file", "source": r})
        if kind == "state":
            state_surfaces.append({"kind": "state-file", "source": r})
        if text:
            env_keys.extend(collect_env_keys(path, root, text))
            if kind in {"env", "deployment"} or operational_doc(path, root):
                services = sorted({m.group(1).lower() for m in BACKING_RE.finditer(text)})
                for service in services:
                    backing_services.append({"kind": service, "source": r})
            if HEALTH_RE.search(text) or kind == "telemetry":
                telemetry.append({"kind": "health-or-telemetry-signal", "source": r})
        parts = Path(r).parts
        for marker in ("app", "api", "routes", "services", "systems", "features", "workers"):
            if marker in parts:
                idx = parts.index(marker)
                if idx + 1 < len(parts):
                    capability_hints.add(parts[idx + 1])

    return {
        "runtime_units": dedupe(runtime_units, ("id", "source", "kind")),
        "deployment_descriptors": dedupe(deployment, ("kind", "source", "name")),
        "config_sources": dedupe(config_sources, ("kind", "source")),
        "env_keys": dedupe(env_keys, ("key", "source")),
        "backing_services": dedupe(backing_services, ("kind", "source")),
        "state_surfaces": dedupe(state_surfaces, ("kind", "source")),
        "telemetry_signals": dedupe(telemetry, ("kind", "source")),
        "capability_hints": sorted(capability_hints),
        "scan_coverage": {"text_scanned_files": scanned, "text_excluded_files": skipped},
        "scan_incomplete": incomplete,
    }


def dedupe(items: list[dict], keys: tuple[str, ...]) -> list[dict]:
    seen = set()
    out = []
    for item in items:
        marker = tuple(item.get(key, "") for key in keys)
        if marker in seen:
            continue
        seen.add(marker)
        out.append(item)
    return sorted(out, key=lambda item: json.dumps(item, sort_keys=True))


def detect(root: Path, generated_output_dirs=()) -> dict:
    package, script_units, script_deploy, package_backing = collect_package(root)
    data = collect_files(root,generated_paths(root,generated_output_dirs))
    data["runtime_units"] = dedupe(script_units + data["runtime_units"], ("id", "source", "kind"))
    data["deployment_descriptors"] = dedupe(script_deploy + data["deployment_descriptors"], ("kind", "source", "name"))
    data["backing_services"] = dedupe(package_backing + data["backing_services"], ("kind", "source"))
    for key in ("runtime_units", "deployment_descriptors", "config_sources", "env_keys", "backing_services", "state_surfaces", "telemetry_signals"):
        data[key] = [declaration(item) for item in data[key]]
    incomplete = data.pop("scan_incomplete")
    incomplete.append({"reason": "static_analysis_only", "scope": "No runtime, production, config values or target identity verification performed."})
    if not root.is_dir():
        incomplete.append({"reason": "repository_missing", "source": str(root)})
    if (root / "package.json").exists() and not package:
        incomplete.append({"reason": "package_json_unreadable_invalid_or_empty", "source": "package.json"})
    if (root / "package.json").exists() and not isinstance(package.get("scripts", {}), dict):
        incomplete.append({"reason": "unsupported_package_scripts", "source": "package.json"})
    return {
        **report_metadata("architecture_operational_inventory", {"root": str(root), "coverage": {key:len(value) for key,value in data["scan_coverage"].items()}, "kind": "static_repository", "enumeration": "Sorted Path.rglob files excluding matching path components; no file count cap. Not a compiler-complete or production inventory."},
            {"description": "Path/name heuristics plus regex text matching; declarations and co-occurrence are not running services. Root package.json is parsed separately in full for scripts and dependencies.",
             "text_suffixes": sorted(TEXT_SUFFIXES), "deployment_names": sorted(DEPLOYMENT_NAMES),
             "runtime_regex": RUNTIME_RE.pattern, "env_assignment_regex": ENV_ASSIGN_RE.pattern,
             "env_access_regex": ENV_ACCESS_RE.pattern, "env_filter_regex": URLISH_ENV_RE.pattern,
             "backing_regex": BACKING_RE.pattern, "telemetry_regex": HEALTH_RE.pattern,
             "file_classification": "Ordered path/name heuristics: package, deployment, env, runtime, telemetry, state, source.",
             "path_regexes": {"runtime": r"(worker|queue|cron|schedule|scheduler|job|daemon|consumer|ingest|sync)",
                              "telemetry": r"(health|ready|live|heartbeat|metrics|observability|telemetry|slo|alert|runbook)",
                              "state": r"(schema|migration|prisma|drizzle|sql)",
                              "config": r"(config|settings|env|secret)",
                              "operational_document": r"(runbook|operations|operational|slo|sla|alert|incident|oncall|deploy|release|rollback|migration)"},
             "deployment_script_regex": r"\b(deploy|build|preview|release|migrate|seed)\b",
             "env_prefixes": ["OTEL_", "SENTRY_", "AWS_", "GCP_", "AZURE_", "VERCEL_", "NEXT_PUBLIC_", "CLOUDFLARE_"],
             "text_selection": "Exact suffix or deployment name, non-source classified paths, and operational docs; other docs excluded. Backing text regex limited to env/deployment/operational docs, plus root package dependency names.",
             "deployment_paths": [".github/workflows/", "deploy/", "deployment/", "k8s/", "kubernetes/", "infra/"],
             "capability_hints": "First segment after app/api/routes/services/systems/features/workers; not verified capabilities.",
             "env_classification": "Key substring heuristics only; no values read into reports or target identities resolved."},
            exclusions={"directories": sorted(SKIP_DIRS), "documentation": "Only operational path keywords are text-scanned for md/mdx/rst/txt; ordinary docs excluded.", "runtime": "No probes or production access."},
            limits={"text_characters_per_file": TEXT_LIMIT, "package_json": "full JSON parse, not subject to text cap", "regex_resolution": "No AST, execution, config resolution or exhaustive language syntax support; matches may include comments or examples. Directory traversal permission errors may be suppressed by Path.rglob."},
            incomplete=incomplete),
        "schema_version": 1,
        "root": str(root),
        "package_manager": "npm" if (root / "package-lock.json").exists() else "pnpm" if (root / "pnpm-lock.yaml").exists() else "yarn" if (root / "yarn.lock").exists() else "unknown",
        "has_package_json": bool(package),
        **data,
    }


def markdown(data: dict) -> str:
    lines = ["# Operational Inventory", "", "All runtime, backing-service, config and telemetry records are static declarations. Deployment and health remain unverified."]
    for key in ("runtime_units", "deployment_descriptors", "config_sources", "env_keys", "backing_services", "state_surfaces", "telemetry_signals"):
        lines += ["", f"## {key}", "", "```json", json.dumps(data.get(key, []), indent=2, sort_keys=True), "```"]
    lines.extend(method_markdown(data))
    return "\n".join(lines) + "\n"


def self_test() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "package.json").write_text(json.dumps({"scripts": {"start": "node server.js", "worker": "node worker.js", "migrate": "prisma migrate deploy"}}), encoding="utf-8")
        (root / ".env.example").write_text("DATABASE_URL=postgres://example\nREDIS_URL=redis://example\nOTEL_EXPORTER_OTLP_ENDPOINT=http://otel\n", encoding="utf-8")
        (root / "worker.js").write_text("const Redis = process.env.REDIS_URL\n", encoding="utf-8")
        (root / "src/api/health.ts").parent.mkdir(parents=True)
        (root / "src/api/health.ts").write_text("export const GET = () => Response.json({health: true})\n", encoding="utf-8")
        data = detect(root)
        assert any(item["id"] == "script:worker" for item in data["runtime_units"])
        assert any(item["key"] == "DATABASE_URL" for item in data["env_keys"])
        assert any(item["class"] == "telemetry" for item in data["env_keys"])
        assert data["telemetry_signals"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", default=".")
    parser.add_argument("--out", default="docs/architecture/operational-inventory.json")
    parser.add_argument("--md-out", default=None, help="Markdown path; defaults to the JSON output with .md suffix")
    parser.add_argument("--generated-output-dir",action="append",default=[])
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        print("architecture_operational_inventory self-test passed")
        return 0
    root = Path(args.root).resolve()
    out = Path(args.out)
    if not out.is_absolute():
        out = root / out
    data = detect(root,args.generated_output_dir)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    md = Path(args.md_out) if args.md_out else out.with_suffix(".md")
    if not md.is_absolute():
        md = root / md
    md.parent.mkdir(parents=True, exist_ok=True)
    md.write_text(markdown(data), encoding="utf-8")
    print(f"wrote {out}: runtime_units={len(data['runtime_units'])} env_keys={len(data['env_keys'])} backing_services={len(data['backing_services'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
