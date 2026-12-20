
from deepeval import evaluate
from deepeval.test_case import LLMTestCase,SingleTurnParams
from deepeval.metrics import GEval
# from evals.llm.custom_metrics import ConcisenessMetric

from evals.llm.dataset import intent_dataset as dataset
from evals.llm.judge import judge
from evals.llm.model import generate_response
import sys

selected_model = sys.argv[1]
metrics = [
    GEval(
    name="Intent Understanding",
    criteria=(
        "Evaluate whether the assistant correctly understands the "
        "underlying problem or objective described by the client. "
        "The response should address that problem through a relevant "
        "clarifying question. "
        "Do not require the assistant to explicitly name a software "
        "solution or repeat the expected output. "
        "Penalize incorrect interpretations of the client's objective."
    ),
    evaluation_params=[
        SingleTurnParams.INPUT,
        SingleTurnParams.ACTUAL_OUTPUT,
        SingleTurnParams.EXPECTED_OUTPUT
    ],
    model=judge,
    threshold=0.8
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
