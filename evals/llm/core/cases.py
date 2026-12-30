"""Builders that turn goldens or scripts into DeepEval test cases.

Each builder returns a function of the model name, so nothing calls an API until
a suite runs.
"""

import asyncio
from collections.abc import Callable

from deepeval.dataset import ConversationalGolden, Golden
from deepeval.simulator import ConversationSimulator
from deepeval.test_case import ConversationalTestCase, LLMTestCase, Turn

from evals.llm.core.client import generate_conversation_response, generate_response
from evals.llm.core.judge import get_judge

CaseBuilder = Callable[[str], list]


def single_turn(goldens: list[Golden]) -> CaseBuilder:
    """One reply per golden."""

    def build(model: str) -> list[LLMTestCase]:
        return [
            LLMTestCase(
                input=golden.input,
                actual_output=generate_response(golden.input, model=model),
                expected_output=golden.expected_output,
            )
            for golden in goldens
        ]

    return build


def scripted(
    user_messages: list[str], expected_outcome: str | None = None
) -> CaseBuilder:
    """One conversation with fixed user messages."""

    def build(model: str) -> list[ConversationalTestCase]:
        history = []
        for message in user_messages:
            history.append({"role": "user", "content": message})
            reply = generate_conversation_response(history, model=model)
            history.append({"role": "assistant", "content": reply})

        return [
            ConversationalTestCase(
                turns=[Turn(**message) for message in history],
                expected_outcome=expected_outcome,
            )
        ]

    return build


def simulated(
    goldens: list[ConversationalGolden], max_user_simulations: int = 8
) -> CaseBuilder:
    """Conversations where the judge model plays the client."""

    def build(model: str) -> list[ConversationalTestCase]:
        async def reply(input: str, turns: list[Turn]) -> Turn:
            history = [{"role": t.role, "content": t.content} for t in turns]
            content = await asyncio.to_thread(
                generate_conversation_response, history, model
            )
            return Turn(role="assistant", content=content)

        simulator = ConversationSimulator(
            model_callback=reply, simulator_model=get_judge()
        )
        return simulator.simulate(
            conversational_goldens=goldens,
            max_user_simulations=max_user_simulations,
        )

    return build
