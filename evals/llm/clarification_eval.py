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
            name="Clarification Quality",
            criteria=(
                "Evaluate whether the assistant asks one useful question "
                "about information that the client has not yet provided. "
                "Treat the expected output as examples of acceptable topics, "
                "not a checklist of mandatory requirements. "
                "A question addressing any one relevant missing requirement "
                "is sufficient for a high score. "
                "Do not penalize the assistant for not covering every example "
                "in a single response."
            ),
            evaluation_params=[
                SingleTurnParams.INPUT,
                SingleTurnParams.ACTUAL_OUTPUT,
                SingleTurnParams.EXPECTED_OUTPUT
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
