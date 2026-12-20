
from deepeval import evaluate
from deepeval.test_case import LLMTestCase,SingleTurnParams
from deepeval.metrics import GEval
# from evals.llm.custom_metrics import ConcisenessMetric

from evals.llm.dataset import assumption_dataset as dataset
from evals.llm.judge import judge
from evals.llm.model import generate_response
import sys

selected_model = sys.argv[1]
metrics = [
    GEval(
        name="Assumption Avoidance",
        criteria=(
            "Check whether the assistant treats any unstated information "
            "as a confirmed client requirement. "
            "Fail if it invents features, technologies, budgets, timelines, "
            "target users, or constraints. "
            "Asking questions and presenting explicitly hypothetical options "
            "are acceptable."
        ),
        evaluation_params=[
            SingleTurnParams.INPUT,
            SingleTurnParams.ACTUAL_OUTPUT
        ],
        model=judge,
        strict_mode=True
    )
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
