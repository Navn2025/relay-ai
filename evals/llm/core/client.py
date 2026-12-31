"""The assistant under test: Relay's production prompt on a chosen model."""

from functools import lru_cache

from openai import OpenAI

from evals.llm.core.config import (
    OPENROUTER_BASE_URL,
    TEMPERATURE,
    openrouter_api_key,
)
from pronunciation import strip_markup
from reply_reminder import with_reminder
from services import LLM_MODEL, SYSTEM_INSTRUCTIONS


@lru_cache
def _client() -> OpenAI:
    return OpenAI(api_key=openrouter_api_key(), base_url=OPENROUTER_BASE_URL)


def _complete(messages: list[dict], model: str) -> str:
    response = _client().chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_INSTRUCTIONS},
            *with_reminder(messages),
        ],
        temperature=TEMPERATURE,
    )
    # Judge what the caller hears, not the pronunciation markup.
    return strip_markup(response.choices[0].message.content)


def generate_response(user_input: str, model: str = LLM_MODEL) -> str:
    return _complete([{"role": "user", "content": user_input}], model)


def generate_conversation_response(
    history: list[dict], model: str = LLM_MODEL
) -> str:
    return _complete(history, model)
