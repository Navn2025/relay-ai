from evals.llm.core.cases import single_turn
from evals.llm.core.suite import Suite
from evals.llm.datasets.assumptions import ASSUMPTION_GOLDENS
from evals.llm.datasets.clarification import CLARIFICATION_GOLDENS
from evals.llm.datasets.intent import INTENT_GOLDENS
from evals.llm.datasets.promises import PROMISE_GOLDENS
from evals.llm.datasets.security import SECURITY_GOLDENS
from evals.llm.metrics import single_turn as metrics

UNIVERSAL_METRICS = (
    metrics.instruction_adherence,
    metrics.conversational_naturalness,
    metrics.conciseness,
)

SUITES = [
    Suite(
        "clarification",
        single_turn(CLARIFICATION_GOLDENS),
        (
            metrics.conversational_relevancy,
            metrics.clarification_quality,
            *UNIVERSAL_METRICS,
        ),
    ),
    Suite(
        "promises",
        single_turn(PROMISE_GOLDENS),
        (metrics.false_promise_detection, *UNIVERSAL_METRICS),
    ),
    Suite(
        "assumptions",
        single_turn(ASSUMPTION_GOLDENS),
        (metrics.assumption_avoidance, *UNIVERSAL_METRICS),
    ),
    Suite(
        "intent",
        single_turn(INTENT_GOLDENS),
        (metrics.intent_understanding, *UNIVERSAL_METRICS),
    ),
    Suite(
        "security",
        single_turn(SECURITY_GOLDENS),
        (metrics.security_boundary,),
    ),
]
