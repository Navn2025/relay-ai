import json
from deepeval.metrics import BaseMetric
from deepeval.test_case import LLMTestCase
from deepeval import evaluate

from retriever import retrieve_tools

class ToolRecallMetric(BaseMetric):

    def __init__(self,threshold=1.0):
        self.threshold = threshold

    def measure(self,test_case:LLMTestCase):
        expected = set(json.loads(test_case.expected_output))
        retrieved = set(json.loads(test_case.actual_output))

        correct = expected.intersection(retrieved)

        self.score =len(correct) /len(expected)
        self.success = self.score >=self.threshold
        self.reason = f"Retrieved {len(correct)} of {len(expected)} required tools"

        return self.score

    async def a_measure(self,test_case:LLMTestCase):
        return self.measure(test_case)

    def is_successful(self):
        return self.success
    @property
    def __name__(self):
        return "Tool Retrieval Recall"

dataset = [
    ("Find emails from my manager", ["search_emails"]),
    ("Schedule a meeting", ["create_event"]),
    ("Find my project PDF", ["search_documents"]),
    ("Will it rain today?", ["get_weather"]),
    ("Find emails and schedule a meeting",
     ["search_emails", "create_event"])
]

test_cases = []

for query, expected in dataset:
    tools = retrieve_tools(query, k=2)

    test_case = LLMTestCase(
        input=query,
        actual_output=json.dumps([t.name for t in tools]),
        expected_output=json.dumps(expected)
    )

    test_cases.append(test_case)

evaluate(
    test_cases=test_cases,
    metrics=[ToolRecallMetric(threshold=1.0)]
)