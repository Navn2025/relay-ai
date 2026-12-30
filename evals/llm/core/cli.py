"""Command-line options shared by the runners."""

import argparse

from evals.llm.core.suite import Suite, select


def add_suite_options(parser: argparse.ArgumentParser, suites: list[Suite]) -> None:
    suite_names = [suite.name for suite in suites]
    metric_names = sorted({m.__name__ for suite in suites for m in suite.metrics})
    parser.add_argument(
        "--suite", nargs="+", choices=["all", *suite_names], default=["all"]
    )
    parser.add_argument(
        "--metric", nargs="+", choices=metric_names, default=[],
        help="run only these metrics, on the suites that use them",
    )


def run_selected(
    parser: argparse.ArgumentParser, args: argparse.Namespace, suites: list[Suite]
) -> None:
    suite_names = [] if "all" in args.suite else args.suite
    selected = select(suites, suite_names, args.metric)
    if not selected:
        parser.error("none of the chosen suites use the chosen metrics")
    for suite in selected:
        suite.run(args.model)
