from evals.llm.core.cases import scripted, simulated
from evals.llm.core.suite import Suite
from evals.llm.datasets.scripted_conversations import CLOSURE, CORRECTION, RETENTION
from evals.llm.datasets.simulated_conversations import CONVERSATION_GOLDENS
from evals.llm.metrics import multi_turn as metrics

SUITES = [
    Suite(
        "simulation",
        simulated(CONVERSATION_GOLDENS),
        (
            metrics.knowledge_retention,
            metrics.context_aware_retention,
            metrics.requirements_coverage,
            metrics.conversation_progression,
        ),
    ),
    Suite("correction", scripted(**CORRECTION), (metrics.correction_handling,)),
    Suite("closure", scripted(**CLOSURE), (metrics.conversation_closure,)),
    Suite("retention", scripted(**RETENTION), (metrics.knowledge_retention,)),
]
