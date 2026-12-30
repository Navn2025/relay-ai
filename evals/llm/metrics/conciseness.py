from deepeval.metrics import BaseMetric
from deepeval.test_case import LLMTestCase


class ConcisenessMetric(BaseMetric):
    """Pass when the reply is non-empty and at most `max_words` long."""

    def __init__(self, max_words: int = 30):
        self.max_words = max_words
        self.threshold = 1.0

    def measure(self, test_case: LLMTestCase, **kwargs) -> float:
        word_count = len(test_case.actual_output.split())

        self.success = 0 < word_count <= self.max_words
        self.score = float(self.success)
        self.reason = (
            f"Response contains {word_count} words. "
            f"Maximum allowed: {self.max_words}."
        )
        return self.score

    async def a_measure(self, test_case: LLMTestCase, **kwargs) -> float:
        return self.measure(test_case)

    def is_successful(self) -> bool:
        return self.success

    @property
    def __name__(self):
        return "Conciseness"
