import asyncio
import json

from deepeval import evaluate
from deepeval.metrics import GEval
from deepeval.test_case import LLMTestCase, SingleTurnParams

from working_memory import WorkingMemoryManager
from evals.memory.dataset import dataset
from evals.llm.core.judge import get_judge

judge = get_judge()


completeness_metric = GEval(
    name="Memory Completeness",
    criteria=(
        "Evaluate whether the structured memory retains all explicitly "
        "confirmed project requirements from the conversation so far. "
        "Previous requirements must remain unless explicitly replaced. "
        "Penalize missing, incorrect, or superseded confirmed information. "
        "Never penalize null or empty fields when the corresponding "
        "information has not been provided by the client. "
        "Do not require every schema field to contain a value. "
        "Accept semantically equivalent wording."
    ),
    evaluation_params=[
        SingleTurnParams.INPUT,
        SingleTurnParams.ACTUAL_OUTPUT,
        SingleTurnParams.EXPECTED_OUTPUT
    ],
    model=judge,
    threshold=0.8
)


groundedness_metric = GEval(
    name="Memory Groundedness",
    criteria=(
        "Check whether every confirmed requirement in the "
        "structured memory is supported by the client conversation. "
        "Penalize invented features, budgets, timelines, platforms "
        "and other unsupported facts. "
        "Assistant suggestions are not confirmed requirements. "
        "Unknown or undecided information may be stored separately "
        "as unresolved, but not as confirmed."
    ),
    evaluation_params=[
        SingleTurnParams.INPUT,
        SingleTurnParams.ACTUAL_OUTPUT
    ],
    model=judge,
    threshold=0.8
)


async def generate_test_cases():

    manager = WorkingMemoryManager()

    history = []

    for golden in dataset.goldens:

        new_messages = json.loads(golden.input)

        history.extend(new_messages)

        memory = await manager.update(new_messages)

        dataset.add_test_case(
            LLMTestCase(
                input=json.dumps(history),
                actual_output=memory.model_dump_json(),
                expected_output=golden.expected_output
            )
        )


if __name__ == "__main__":

    asyncio.run(generate_test_cases())

    evaluate(
        test_cases=dataset.test_cases,
        metrics=[
            completeness_metric,
            groundedness_metric
        ]
    )