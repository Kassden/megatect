#!/usr/bin/env python3
"""Create a deterministic operational architecture inventory for a repository."""

from __future__ import annotations

import argparse
import json
import re
import tempfile
from pathlib import Path

SKIP_DIRS = {".git", ".hg", ".next", ".turbo", ".venv", "__pycache__", "build", "coverage", "dist", "node_modules", "target", "venv", "local-sources"}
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


def iter_files(root: Path) -> list[Path]:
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
        files.append(path)
    return sorted(files)


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def read_text(path: Path, limit: int = 80000) -> str:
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
    runtime_units = []
    deployment = []
    backing_services = []
    for name, cmd in package.get("scripts", {}).items():
        if RUNTIME_RE.search(name) or RUNTIME_RE.search(str(cmd)):
            runtime_units.append({"id": f"script:{name}", "kind": "package-script", "command": str(cmd), "source": "package.json"})
        if re.search(r"\b(deploy|build|preview|release|migrate|seed)\b", name, re.I):
            deployment.append({"kind": "package-script", "name": name, "command": str(cmd), "source": "package.json"})
    deps = {**package.get("dependencies", {}), **package.get("devDependencies", {})}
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


def collect_files(root: Path) -> dict:
    runtime_units = []
    deployment = []
    config_sources = []
    backing_services = []
    telemetry = []
    state_surfaces = []
    env_keys = []
    capability_hints = set()

    for path in iter_files(root):
        r = rel(path, root)
        kind = file_kind(path, root)
        text = read_text(path) if should_scan_text(path, root, kind) else ""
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


def detect(root: Path) -> dict:
    package, script_units, script_deploy, package_backing = collect_package(root)
    data = collect_files(root)
    data["runtime_units"] = dedupe(script_units + data["runtime_units"], ("id", "source", "kind"))
    data["deployment_descriptors"] = dedupe(script_deploy + data["deployment_descriptors"], ("kind", "source", "name"))
    data["backing_services"] = dedupe(package_backing + data["backing_services"], ("kind", "source"))
    return {
        "schema_version": 1,
        "root": str(root),
        "package_manager": "npm" if (root / "package-lock.json").exists() else "pnpm" if (root / "pnpm-lock.yaml").exists() else "yarn" if (root / "yarn.lock").exists() else "unknown",
        "has_package_json": bool(package),
        **data,
    }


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
    data = detect(root)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {out}: runtime_units={len(data['runtime_units'])} env_keys={len(data['env_keys'])} backing_services={len(data['backing_services'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
