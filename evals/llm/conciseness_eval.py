import sys

from deepeval import evaluate
from deepeval.test_case import LLMTestCase

from evals.llm.custom_metrics import ConcisenessMetric
from evals.llm.dataset import dataset
from evals.llm.model import generate_response

selected_model = sys.argv[1]

metrics = [
    ConcisenessMetric(max_words=30)
]

for golden in dataset.goldens:
    actual_output = generate_response(
        golden.input,
        model=selected_model
    )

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
        "model": selected_model,
        "max_words": 30
    }
)