"""Main CLI entrypoint for DSGE prototype."""

from __future__ import annotations

import argparse
import json

from dsge.cli.build_graph import build_graph
from dsge.cli.evaluate import compare_runs, load_json_object, report_run, run_named_ablation, run_named_baseline
from dsge.cli.replay_run import replay_run
from dsge.cli.run_experiment import load_config, load_documents, run_experiment


def main() -> None:
    parser = argparse.ArgumentParser(description="DSGE research CLI")
    subparsers = parser.add_subparsers(dest="command")

    run_parser = subparsers.add_parser("run-experiment", help="Run DSGE over a local document collection")
    run_parser.add_argument("query", type=str)
    run_parser.add_argument("--input-path", type=str)
    run_parser.add_argument("--text", action="append", default=[])
    run_parser.add_argument("--config", type=str)
    run_parser.add_argument("--output-dir", type=str)

    graph_parser = subparsers.add_parser("build-graph", help="Build graph artifacts without focusing on answer text")
    graph_parser.add_argument("query", type=str)
    graph_parser.add_argument("--input-path", type=str)
    graph_parser.add_argument("--text", action="append", default=[])
    graph_parser.add_argument("--config", type=str)
    graph_parser.add_argument("--output-dir", type=str)

    replay_parser = subparsers.add_parser("replay-run", help="Export replay artifacts from an existing run directory")
    replay_parser.add_argument("run_dir", type=str)
    replay_parser.add_argument("--output-dir", type=str)

    baseline_parser = subparsers.add_parser("run-baseline", help="Run a named baseline variant over local documents")
    baseline_parser.add_argument("baseline", type=str)
    baseline_parser.add_argument("query", type=str)
    baseline_parser.add_argument("--input-path", type=str)
    baseline_parser.add_argument("--text", action="append", default=[])
    baseline_parser.add_argument("--config", type=str)
    baseline_parser.add_argument("--output-dir", type=str)

    ablation_parser = subparsers.add_parser("run-ablation", help="Run a named ablation variant over local documents")
    ablation_parser.add_argument("ablation", type=str)
    ablation_parser.add_argument("query", type=str)
    ablation_parser.add_argument("--input-path", type=str)
    ablation_parser.add_argument("--text", action="append", default=[])
    ablation_parser.add_argument("--config", type=str)
    ablation_parser.add_argument("--output-dir", type=str)

    report_parser = subparsers.add_parser("report-run", help="Evaluate a single saved run from artifacts")
    report_parser.add_argument("run_dir", type=str)
    report_parser.add_argument("--protocol", type=str)
    report_parser.add_argument("--query-id", type=str)
    report_parser.add_argument("--output", type=str)

    compare_parser = subparsers.add_parser("compare-runs", help="Compare multiple saved runs from artifacts")
    compare_parser.add_argument("run_dirs", nargs="+", type=str)
    compare_parser.add_argument("--protocol", type=str)
    compare_parser.add_argument("--query-id", type=str)
    compare_parser.add_argument("--output", type=str)
    compare_parser.add_argument("--csv", type=str)

    args = parser.parse_args()
    if args.command == "run-experiment":
        config = load_config(args.config)
        documents = load_documents(input_path=args.input_path, texts=args.text)
        print(
            json.dumps(
                run_experiment(
                    query=args.query,
                    documents=documents,
                    config=config,
                    output_dir=args.output_dir,
                )
            )
        )
        return
    if args.command == "build-graph":
        print(
            json.dumps(
                build_graph(
                    query=args.query,
                    input_path=args.input_path,
                    texts=args.text,
                    config_path=args.config,
                    output_dir=args.output_dir,
                )
            )
        )
        return
    if args.command == "replay-run":
        print(json.dumps(replay_run(run_dir=args.run_dir, output_dir=args.output_dir)))
        return
    if args.command == "run-baseline":
        print(
            json.dumps(
                run_named_baseline(
                    baseline=args.baseline,
                    query=args.query,
                    input_path=args.input_path,
                    texts=args.text,
                    config_overrides=load_json_object(args.config),
                    output_dir=args.output_dir,
                )
            )
        )
        return
    if args.command == "run-ablation":
        print(
            json.dumps(
                run_named_ablation(
                    ablation=args.ablation,
                    query=args.query,
                    input_path=args.input_path,
                    texts=args.text,
                    config_overrides=load_json_object(args.config),
                    output_dir=args.output_dir,
                )
            )
        )
        return
    if args.command == "report-run":
        print(
            json.dumps(
                report_run(
                    run_dir=args.run_dir,
                    protocol_path=args.protocol,
                    query_id=args.query_id,
                    output_path=args.output,
                )
            )
        )
        return
    if args.command == "compare-runs":
        print(
            json.dumps(
                compare_runs(
                    run_dirs=args.run_dirs,
                    protocol_path=args.protocol,
                    query_id=args.query_id,
                    output_path=args.output,
                    csv_path=args.csv,
                )
            )
        )
        return
    parser.print_help()
