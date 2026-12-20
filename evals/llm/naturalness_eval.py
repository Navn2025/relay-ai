
from deepeval import evaluate
from deepeval.test_case import LLMTestCase,SingleTurnParams
from deepeval.metrics import GEval
# from evals.llm.custom_metrics import ConcisenessMetric

from evals.llm.dataset import dataset
from evals.llm.judge import judge
from evals.llm.model import generate_response
import sys

selected_model = sys.argv[1]
metrics = [
    GEval(
        name="Conversational Naturalness",
        criteria=(
            "Evaluate whether the assistant's response sounds natural "
            "when spoken during a real phone conversation. "
            "Reward clear, friendly, simple, and conversational language. "
            "Penalize robotic phrasing, excessive formality, "
            "unnecessary technical jargon, and awkward sentences. "
            "Do not require greetings or emotional expressions in every response."
        ),
        evaluation_params=[
            SingleTurnParams.INPUT,
            SingleTurnParams.ACTUAL_OUTPUT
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
