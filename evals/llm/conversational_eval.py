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
        name="Conversational Relevancy",
        criteria=(
            "Evaluate whether the actual response is relevant "
            "to the client's input. "
            "Accept relevant clarifying questions as valid responses. "
            "The response does not need to explicitly repeat the project name. "
            "Penalize unrelated responses and misunderstandings."
        ),
        evaluation_params=[
            SingleTurnParams.INPUT,
            SingleTurnParams.ACTUAL_OUTPUT
        ],
        model=judge,
        threshold=0.8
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
