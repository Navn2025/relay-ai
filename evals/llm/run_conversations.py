"""Run the multi-turn suites: python -m evals.llm.run_conversations"""

import argparse

from evals.llm.core.cli import add_suite_options, run_selected
from evals.llm.suites.multi_turn import SUITES
from services import LLM_MODEL


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the multi-turn suites.")
    parser.add_argument(
        "--model", default=LLM_MODEL, help="OpenRouter model ID to evaluate"
    )
    add_suite_options(parser, SUITES)
    run_selected(parser, parser.parse_args(), SUITES)


if __name__ == "__main__":
    main()
