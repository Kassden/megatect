#!/usr/bin/env python3
"""Run optional read-only runtime probes for operational architecture evidence."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def run(cmd: list[str]) -> tuple[int, str]:
    try:
        proc = subprocess.run(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except OSError:
        return 127, ""
    return proc.returncode, proc.stdout.strip()


def local_processes(repo: Path) -> list[dict]:
    code, out = run(["ps", "-axo", "pid,ppid,command"])
    if code != 0:
        return []
    repo_s = str(repo)
    name = repo.name.lower()
    rows = []
    for line in out.splitlines()[1:]:
        if repo_s in line or name in line.lower():
            parts = line.strip().split(None, 2)
            if len(parts) == 3:
                rows.append({"pid": parts[0], "ppid": parts[1], "command": parts[2][:500]})
    return rows


def docker_state(repo: Path) -> dict:
    code, version = run(["docker", "version", "--format", "{{.Server.Version}}"])
    if code != 0:
        return {"available": False, "containers": []}
    code, out = run(["docker", "ps", "--format", "{{json .}}"])
    containers = []
    if code == 0:
        for line in out.splitlines():
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue
            text = json.dumps(item).lower()
            if repo.name.lower() in text or str(repo).lower() in text:
                containers.append(item)
    return {"available": True, "server_version": version, "containers": containers}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", nargs="?", default=".")
    parser.add_argument("--out", default="docs/architecture/runtime-probe.json")
    parser.add_argument("--local-processes", action="store_true")
    parser.add_argument("--docker", action="store_true")
    args = parser.parse_args()
    repo = Path(args.repo).resolve()
    out = Path(args.out)
    if not out.is_absolute():
        out = repo / out
    data = {
        "schema_version": 1,
        "root": str(repo),
        "probes_requested": {"local_processes": args.local_processes, "docker": args.docker},
        "local_processes": local_processes(repo) if args.local_processes else [],
        "docker": docker_state(repo) if args.docker else {"available": None, "containers": []},
        "notes": ["read-only probe; no database, cloud, or secret access attempted"],
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {out}: processes={len(data['local_processes'])} docker_containers={len(data['docker'].get('containers', []))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
