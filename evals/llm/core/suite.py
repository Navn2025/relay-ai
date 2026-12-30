"""What a suite is, and how to pick and run one."""

from collections.abc import Callable
from dataclasses import dataclass, replace

from deepeval import evaluate
from deepeval.metrics import BaseConversationalMetric, BaseMetric

from evals.llm.core.cases import CaseBuilder
from evals.llm.core.config import TEMPERATURE
from evals.llm.core.judge import get_judge
from services import PROMPT_VERSION

MetricFactory = Callable[..., BaseMetric | BaseConversationalMetric]


@dataclass(frozen=True)
class Suite:
    name: str
    build_cases: CaseBuilder
    metrics: tuple[MetricFactory, ...]

    def run(self, model: str) -> None:
        judge = get_judge()
        evaluate(
            test_cases=self.build_cases(model),
            metrics=[metric(judge) for metric in self.metrics],
            hyperparameters={
                "model": model,
                "temperature": TEMPERATURE,
                "prompt_version": PROMPT_VERSION,
            },
        )


def select(
    suites: list[Suite], suite_names: list[str], metric_names: list[str]
) -> list[Suite]:
    """Keep the named suites and metrics. An empty list means keep everything."""
    selected = []
    for suite in suites:
        if suite_names and suite.name not in suite_names:
            continue
        metrics = tuple(
            m for m in suite.metrics if not metric_names or m.__name__ in metric_names
        )
        if metrics:
            selected.append(replace(suite, metrics=metrics))
    return selected
