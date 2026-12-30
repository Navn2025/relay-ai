from deepeval import evaluate
from deepeval.metrics import (
    ToolCorrectnessMetric,
    ArgumentCorrectnessMetric,
    TaskCompletionMetric
)
from deepeval.test_case import LLMTestCase, ToolCall
from deepeval.dataset import EvaluationDataset, Golden
from deepeval.integrations.langchain import CallbackHandler
from deepeval.models import OpenRouterModel
from langchain_core.messages import AIMessage

from agent import graph


judge = OpenRouterModel(
    model="openai/gpt-4.1",
    temperature=0
)


def run_agent(query: str):
    result = graph.invoke(
        {
            "messages": [{"role": "user", "content": query}],
            "selected_tool_names": []
        },
        config={
            "callbacks": [CallbackHandler()]
        }
    )

    tools_called = []

    for message in result["messages"]:
        if isinstance(message, AIMessage):
            for call in message.tool_calls:
                tools_called.append(
                    ToolCall(
                        name=call["name"],
                        input_parameters=call["args"]
                    )
                )

    return str(result["messages"][-1].content), tools_called


dataset = [
    ("Find emails from my manager", "search_emails"),
    ("Schedule a meeting", "create_event"),
    ("Find my project documents", "search_documents"),
    ("What is the weather in Indore?", "get_weather")
]

expected_tools = dict(dataset)

eval_dataset = EvaluationDataset(
    goldens=[
        Golden(input=query)
        for query, _ in dataset
    ]
)


tool_correctness = ToolCorrectnessMetric(
    threshold=1.0,
    should_exact_match=True,
    include_reason=False,
    model=judge
)

argument_correctness = ArgumentCorrectnessMetric(
    threshold=0.8,
    model=judge,
    include_reason=True
)

task_completion = TaskCompletionMetric(
    threshold=0.8,
    model=judge,
    include_reason=True
)


test_cases = []

for golden in eval_dataset.evals_iterator(
    metrics=[task_completion]
):
    query = golden.input
    output, tools_called = run_agent(query)

    test_cases.append(
        LLMTestCase(
            input=query,
            actual_output=output,
            tools_called=tools_called,
            expected_tools=[
                ToolCall(name="search_tools"),
                ToolCall(name=expected_tools[query])
            ]
        )
    )


evaluate(
    test_cases=test_cases,
    metrics=[
        tool_correctness,
        argument_correctness
    ]
)