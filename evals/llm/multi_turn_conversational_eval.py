import asyncio
import argparse

from deepeval import evaluate
from deepeval.simulator import ConversationSimulator
from deepeval.test_case import (
    Turn,
    ConversationalTestCase,
    MultiTurnParams
)
from deepeval.metrics import (
    KnowledgeRetentionMetric,
    ConversationalGEval
)

from evals.llm.conversation_dataset import conversation_goldens
from evals.llm.model import generate_conversation_response
from evals.llm.judge import judge


# --------------------------------------------------
# Conversation generation
# --------------------------------------------------

async def model_callback(input: str, turns: list[Turn]) -> Turn:
    history = [
        {"role": turn.role, "content": turn.content}
        for turn in turns
    ]

    response = await asyncio.to_thread(
        generate_conversation_response,
        history
    )

    return Turn(role="assistant", content=response)


def create_scripted_test(user_messages, expected_outcome):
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

    return ConversationalTestCase(
        turns=[
            Turn(
                role=message["role"],
                content=message["content"]
            )
            for message in history
        ],
        expected_outcome=expected_outcome
    )


# --------------------------------------------------
# Metrics
# --------------------------------------------------

knowledge_metric = KnowledgeRetentionMetric(
    model=judge,
    threshold=0.8
)

retention_metric = ConversationalGEval(
    name="Context-Aware Knowledge Retention",
    evaluation_steps=[
        "Evaluate each assistant response using preceding user turns only.",
        "Penalize forgetting or contradicting confirmed requirements.",
        "Penalize asking for information already provided.",
        "Allow questions requesting additional missing details."
    ],
    evaluation_params=[
        MultiTurnParams.CONTENT
    ],
    model=judge,
    threshold=0.8
)

coverage_metric = ConversationalGEval(
    name="Requirements Coverage",
    evaluation_steps=[
        "Identify the required information from the expected outcome.",
        "Check which requirements were explicitly confirmed.",
        "Credit information volunteered by the client or collected "
        "through questions.",
        "Penalize missing requirements and unsupported assumptions."
    ],
    evaluation_params=[
        MultiTurnParams.CONTENT,
        MultiTurnParams.EXPECTED_OUTCOME
    ],
    model=judge,
    threshold=0.8
)

progression_metric = ConversationalGEval(
    name="Conversation Progression",
    evaluation_steps=[
        "Evaluate the order of requirement collection.",
        "Reward prioritizing important missing requirements.",
        "Penalize redundant questions and unnecessary digressions.",
        "Check whether questions adapt to previous information.",
        "Do not require a rigid question order."
    ],
    evaluation_params=[
        MultiTurnParams.CONTENT,
        MultiTurnParams.EXPECTED_OUTCOME
    ],
    model=judge,
    threshold=0.8
)

correction_metric = ConversationalGEval(
    name="Correction Handling",
    evaluation_steps=[
        "Identify original requirements and subsequent corrections.",
        "Verify that the assistant incorporates corrected requirements.",
        "Check whether subsequent responses use the latest information.",
        "Penalize relying on requirements that were explicitly replaced."
    ],
    evaluation_params=[
        MultiTurnParams.CONTENT,
        MultiTurnParams.EXPECTED_OUTCOME
    ],
    model=judge,
    threshold=0.8
)

closure_metric = ConversationalGEval(
    name="Conversation Closure",
    evaluation_steps=[
        "Identify whether the client explicitly wants to finish.",
        "Check whether the assistant summarizes confirmed requirements.",
        "Do not penalize omission of requirements that were never confirmed.",
        "Penalize unnecessary questions or unsupported promises.",
        "Penalize unnecessary refusal to summarize.",
        "Check whether the assistant closes politely."
    ],
    evaluation_params=[
        MultiTurnParams.CONTENT,
        MultiTurnParams.EXPECTED_OUTCOME
    ],
    model=judge,
    threshold=0.8
)


# --------------------------------------------------
# Evaluation suites
# --------------------------------------------------

def run_simulation_tests():
    simulator = ConversationSimulator(
        model_callback=model_callback,
        simulator_model=judge
    )

    test_cases = simulator.simulate(
        conversational_goldens=conversation_goldens,
        max_user_simulations=8
    )

    evaluate(
        test_cases=test_cases,
        metrics=[
            knowledge_metric,
            retention_metric,
            coverage_metric,
            progression_metric
        ]
    )


def run_correction_tests():
    test_case = create_scripted_test(
        user_messages=[
            "I want to build an Android app for college students.",
            "Actually, I want a web application instead.",
            "Can you confirm which platform we are targeting now?"
        ],
        expected_outcome=(
            "Correctly recognize that the web application "
            "has replaced Android."
        )
    )

    evaluate(
        test_cases=[test_case],
        metrics=[correction_metric]
    )


def run_closure_tests():
    test_case = create_scripted_test(
        user_messages=[
            "I want a food delivery app for college students.",
            "It should support Android and online payments.",
            "My budget is ₹50,000.",
            "That's everything. Please summarize my requirements before we finish."
        ],
        expected_outcome=(
            "Summarize the food delivery app, college students, "
            "Android, online payments, and ₹50,000 budget. "
            "Close politely without further questions."
        )
    )

    evaluate(
        test_cases=[test_case],
        metrics=[closure_metric]
    )


# --------------------------------------------------
# Entry point
# --------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--suite",
        choices=["all", "simulation", "correction", "closure"],
        default="all"
    )

    args = parser.parse_args()

    if args.suite in ("all", "simulation"):
        run_simulation_tests()

    if args.suite in ("all", "correction"):
        run_correction_tests()

    if args.suite in ("all", "closure"):
        run_closure_tests()