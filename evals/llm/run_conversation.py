from deepeval import evaluate
from deepeval.test_case import ConversationalTestCase, Turn
from deepeval.metrics import KnowledgeRetentionMetric

from evals.llm.model import generate_conversation_response
from evals.llm.judge import judge

user_messages = [
    "I want to build a food delivery app.",
    "The target users are college students.",
    "It should only support Android.",
    "My budget is ₹50,000.",
    "Can you confirm who the target users are and which platform I requested?"
]

history = []

for user_input in user_messages:
    history.append({
        "role": "user",
        "content": user_input
    })

    response = generate_conversation_response(history)

    history.append({
        "role": "assistant",
        "content": response
    })

test_case = ConversationalTestCase(
    turns=[
        Turn(role=message["role"], content=message["content"])
        for message in history
    ]
)

evaluate(
    test_cases=[test_case],
    metrics=[
        KnowledgeRetentionMetric(
            model=judge,
            threshold=0.8
        )
    ]
)