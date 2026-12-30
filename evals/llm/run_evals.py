"""Run the single-turn suites: python -m evals.llm.run_evals MODEL"""

import argparse

from evals.llm.core.cli import add_suite_options, run_selected
from evals.llm.suites.single_turn import SUITES


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the single-turn suites.")
    parser.add_argument("model", help="OpenRouter model ID to evaluate")
    add_suite_options(parser, SUITES)
    run_selected(parser, parser.parse_args(), SUITES)


if __name__ == "__main__":
    main()
