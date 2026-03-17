"""Main CLI entrypoint for DSGE prototype."""

from __future__ import annotations

import argparse
import json

from dsge.cli.build_graph import build_graph
from dsge.cli.run_experiment import run_experiment


def main() -> None:
    parser = argparse.ArgumentParser(description="DSGE prototype CLI")
    subparsers = parser.add_subparsers(dest="command")

    run_parser = subparsers.add_parser("run-experiment")
    run_parser.add_argument("query", type=str)
    run_parser.add_argument("texts", nargs="+")

    graph_parser = subparsers.add_parser("build-graph")
    graph_parser.add_argument("query", type=str)
    graph_parser.add_argument("texts", nargs="+")

    args = parser.parse_args()
    if args.command == "run-experiment":
        print(json.dumps(run_experiment(query=args.query, texts=args.texts)))
        return
    if args.command == "build-graph":
        print(json.dumps(build_graph(query=args.query, texts=args.texts)))
        return
    parser.print_help()
