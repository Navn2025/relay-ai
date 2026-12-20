from deepeval import evaluate
from deepeval.test_case import LLMTestCase,SingleTurnParams
from deepeval.metrics import GEval
from evals.llm.custom_metrics import ConcisenessMetric

from evals.llm.dataset import dataset
from evals.llm.judge import judge
from evals.llm.model import generate_response
import sys

selected_model = sys.argv[1]
metrics = [
    GEval(
        name="Instruction Adherence",
        criteria=(
            "Determine whether the response behaves like a requirements "
            "intake agent by asking a single clarifying question. "
            "The assistant does not need to introduce itself or state its role. "
            "Fail if it asks multiple independent questions, provides an "
            "implementation plan, or uses markdown or numbered lists."
        ),
        evaluation_params=[
            SingleTurnParams.INPUT,
            SingleTurnParams.ACTUAL_OUTPUT
        ],
        model=judge,
        strict_mode=True
    ),
]
for golden in dataset.goldens:
    actual_output=generate_response(golden.input,model=selected_model)

    dataset.add_test_case(
        LLMTestCase(
            input=golden.input,
            actual_output=actual_output,
            expected_output=golden.expected_output
        )
    )

evaluate(
    test_cases=dataset.test_cases,
    metrics=metrics,
    hyperparameters={
        "model":selected_model,
        "temperatue":0,
        "prompt_version":"v1"
    }
    )
