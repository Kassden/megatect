#!/usr/bin/env python3
"""Run the Megatect artifact pipeline and generate canonical context."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent


def run(cmd: list[str], accept: tuple[int, ...] = (0,)) -> int:
    print("+ " + " ".join(cmd))
    proc = subprocess.run(cmd)
    if proc.returncode not in accept:
        raise SystemExit(proc.returncode)
    return proc.returncode


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", nargs="?", default=".")
    parser.add_argument("--out", default="docs/architecture")
    parser.add_argument("--graphs-out", default="docs/architecture-graphs")
    parser.add_argument("--boundary-config", default="architecture-boundaries.json")
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--max-cycles", type=int, default=50)
    parser.add_argument("--max-cycle-length", type=int, default=12)
    parser.add_argument("--cycle-work-limit", type=int, default=200000)
    parser.add_argument("--analysis-config")
    args = parser.parse_args(argv)
    repo = Path(args.repo).resolve()
    out = Path(args.out)
    graphs_out = Path(args.graphs_out)
    if not out.is_absolute():
        out = repo / out
    if not graphs_out.is_absolute():
        graphs_out = repo / graphs_out
    out.mkdir(parents=True, exist_ok=True)
    graphs_out.mkdir(parents=True, exist_ok=True)
    inventory = out / "inventory.json"
    index = graphs_out / "architecture-index.json"
    boundary = out / "boundary-report.json"
    scorecard_json = out / "scorecard.json"
    scorecard_md = out / "scorecard.md"
    pattern_fit = out / "pattern-fit.json"
    operational_inventory = out / "operational-inventory.json"
    operational_topology = out / "operational-topology.json"
    operational_topology_mmd = out / "operational-topology.mmd"
    operational_scorecard_json = out / "operational-scorecard.json"
    operational_scorecard_md = out / "operational-scorecard.md"
    remediation_batches_json = out / "remediation-batches.json"
    remediation_batches_md = out / "remediation-batches.md"
    canonical_sources = out / "canonical-sources.json"
    amendment_json = out / "architecture-amendment.json"
    amendment_md = out / "architecture-amendment.md"
    boundary_config = repo / args.boundary_config

    scan_exclusions=["--generated-output-dir",str(out),"--generated-output-dir",str(graphs_out)]
    run([sys.executable, str(SCRIPT_DIR / "architecture_canonical_sources.py"), str(repo), "--out", str(canonical_sources),*scan_exclusions])
    run([sys.executable, str(SCRIPT_DIR / "architecture_inventory.py"), str(repo), "--out", str(inventory),*scan_exclusions])
    diagram_cmd = [sys.executable, str(SCRIPT_DIR / "architecture_diagrams.py"), str(repo), "--out", str(graphs_out)]
    diagram_cmd.extend(["--max-cycles", str(args.max_cycles), "--max-cycle-length", str(args.max_cycle_length),
                        "--cycle-work-limit", str(args.cycle_work_limit)])
    if args.analysis_config:
        diagram_cmd.extend(["--analysis-config", str((repo / args.analysis_config).resolve())])
    if not args.render:
        diagram_cmd.append("--no-render")
    run(diagram_cmd)
    boundary_cmd = [sys.executable, str(SCRIPT_DIR / "architecture_boundary_check.py"), str(repo), "--index", str(index), "--out", str(boundary)]
    if boundary_config.exists():
        boundary_cmd.extend(["--config", str(boundary_config)])
    run(boundary_cmd, accept=(0, 1))
    run([sys.executable, str(SCRIPT_DIR / "architecture_scorecard.py"), "--index", str(index), "--inventory", str(inventory), "--json-out", str(scorecard_json), "--md-out", str(scorecard_md)])
    run([sys.executable, str(SCRIPT_DIR / "architecture_pattern_fit.py"), "--inventory", str(inventory), "--scorecard", str(scorecard_json), "--out", str(pattern_fit)])
    run([
        sys.executable,
        str(SCRIPT_DIR / "architecture_amendment.py"),
        str(repo),
        "--canonical-sources",
        str(canonical_sources),
        "--inventory",
        str(inventory),
        "--index",
        str(index),
        "--pattern-fit",
        str(pattern_fit),
        "--json-out",
        str(amendment_json),
        "--md-out",
        str(amendment_md),
    ])
    run([sys.executable, str(SCRIPT_DIR / "architecture_operational_inventory.py"), str(repo), "--out", str(operational_inventory),*scan_exclusions])
    run([
        sys.executable,
        str(SCRIPT_DIR / "architecture_operational_topology.py"),
        "--operational-inventory",
        str(operational_inventory),
        "--out",
        str(operational_topology),
        "--mmd-out",
        str(operational_topology_mmd),
    ])
    run([
        sys.executable,
        str(SCRIPT_DIR / "architecture_operational_scorecard.py"),
        "--operational-inventory",
        str(operational_inventory),
        "--topology",
        str(operational_topology),
        "--json-out",
        str(operational_scorecard_json),
        "--md-out",
        str(operational_scorecard_md),
    ])
    run([
        sys.executable,
        str(SCRIPT_DIR / "architecture_remediation_batches.py"),
        "--scorecard",
        str(scorecard_json),
        "--boundary",
        str(boundary),
        "--operational-scorecard",
        str(operational_scorecard_json),
        "--amendment",
        str(amendment_json),
        "--json-out",
        str(remediation_batches_json),
        "--md-out",
        str(remediation_batches_md),
    ])
    run([
        sys.executable,
        str(SCRIPT_DIR / "architecture_context_pack.py"),
        "--repo",
        str(repo),
        "--inventory",
        str(inventory),
        "--index",
        str(index),
        "--scorecard",
        str(scorecard_json),
        "--boundary",
        str(boundary),
        "--pattern-fit",
        str(pattern_fit),
        "--canonical-sources",
        str(canonical_sources),
        "--operational-inventory",
        str(operational_inventory),
        "--operational-topology",
        str(operational_topology),
        "--operational-scorecard",
        str(operational_scorecard_json),
        "--remediation-batches",
        str(remediation_batches_json),
        "--pending-amendment",
        str(amendment_json),
        "--out",
        str(out / "CONTEXT.md"),
        "--manifest",
        str(out / "context-manifest.json"),
        "--generated-output-dir", str(out),
        "--generated-output-dir", str(graphs_out),
    ])
    print(f"canonical context ready: {out / 'CONTEXT.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
