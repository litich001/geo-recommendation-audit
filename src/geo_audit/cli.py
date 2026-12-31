"""Command-line entry point."""

import argparse
import sys
from pathlib import Path

import yaml

from . import __version__
from .collect import collect
from .evaluate import evaluate
from .output import html_report, markdown, write_csv, write_json
from .schema import bundle, digest, load_plan, read_json, require, validate_bundle, verify_manifest


def parser():
    root = argparse.ArgumentParser(prog="geo-audit", description="Audit AI answer evidence")
    root.add_argument("--version", action="version", version=__version__)
    commands = root.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="Capture or replay a registered question panel")
    run.add_argument("plan", type=Path)
    mode = run.add_mutually_exclusive_group(required=True)
    mode.add_argument("--replay", type=Path, help="Replay a captured bundle without networking")
    mode.add_argument("--base-url", help="OpenAI-compatible base URL ending in /v1, when applicable")
    run.add_argument("--model")
    run.add_argument("--api-key-env", help="Name of an environment variable containing the API key")
    run.add_argument("--timeout", type=float, default=30)
    run.add_argument("--max-tokens", type=int, default=800)
    run.add_argument("--out", type=Path, required=True)
    for command, help_text in (
        ("score", "Export audited rows, summary and confidence intervals"),
        ("validate", "Verify fixed panel, capture and optional summary or file manifest"),
        ("report", "Render aggregate HTML and Markdown for sharing"),
    ):
        sub = commands.add_parser(command, help=help_text)
        sub.add_argument("plan", type=Path)
        sub.add_argument("capture", type=Path)
        if command == "validate":
            sub.add_argument("--manifest", type=Path)
            sub.add_argument("--summary", type=Path)
        else:
            sub.add_argument("--out", type=Path, required=True)
    return root


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        plan = load_plan(args.plan)
        if args.command == "run":
            return run_capture(args, plan)
        data = read_json(args.capture)
        records = validate_bundle(plan, data)
        rows, metrics = evaluate(plan, records)
        summary = {
            "schema": 1, "plan_sha256": digest(plan), "records_sha256": digest(records),
            "sources": sorted({row["source"] for row in records}),
            "metrics": metrics,
        }
        if args.command == "validate":
            if args.manifest:
                verify_manifest(args.manifest)
            if args.summary:
                require(digest(read_json(args.summary)) == digest(summary), "summary differs from recomputed metrics")
            print(f"Validated {len(records)} attempts")
            return 0

        args.out.mkdir(parents=True, exist_ok=True)
        target = plan["target"]["name"]
        provenance = ", ".join(summary["sources"])
        (args.out / "report.md").write_text(markdown(target, metrics, provenance), encoding="utf-8")
        if args.command == "score":
            write_json(args.out / "summary.json", summary)
            write_csv(args.out / "summary.csv", metrics)
            write_csv(args.out / "raw.csv", rows)
        else:
            (args.out / "report.html").write_text(
                html_report(target, metrics, provenance), encoding="utf-8",
            )
        return 0
    except (OSError, ValueError, yaml.YAMLError, TypeError) as exc:
        print(f"geo-audit: {exc}", file=sys.stderr)
        return 2


def run_capture(args, plan):
    if args.replay:
        require(not args.model and not args.api_key_env, "API options cannot be used in replay")
        data = read_json(args.replay)
    else:
        require(args.model, "--model is required for API collection")
        rows = collect(plan, args.base_url, args.model, args.api_key_env, args.timeout, args.max_tokens)
        data = bundle(plan, rows)
    records = validate_bundle(plan, data)
    require(not args.out.exists(), "output capture already exists")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_json(args.out, data)
    complete = sum(row["status"] == "complete" for row in records)
    print(f"Saved {complete}/{len(records)} complete attempts to {args.out}")
    return 0
