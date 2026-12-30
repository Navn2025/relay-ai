"""The model that scores responses."""

from functools import lru_cache

from deepeval.models import OpenRouterModel

from evals.llm.core.config import JUDGE_MODEL, TEMPERATURE, openrouter_api_key


@lru_cache
def get_judge() -> OpenRouterModel:
    return OpenRouterModel(
        model=JUDGE_MODEL,
        api_key=openrouter_api_key(),
        temperature=TEMPERATURE,
    )
