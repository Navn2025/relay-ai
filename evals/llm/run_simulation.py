import asyncio

from deepeval import evaluate
from deepeval.simulator import ConversationSimulator
from deepeval.test_case import Turn
from deepeval.metrics import KnowledgeRetentionMetric

from evals.llm.conversation_dataset import conversation_goldens
from evals.llm.model import generate_conversation_response
from evals.llm.judge import judge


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
        KnowledgeRetentionMetric(
            model=judge,
            threshold=0.8
        )
    ]
)