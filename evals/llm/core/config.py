"""Settings shared by every evaluation."""

import os

from dotenv import load_dotenv

load_dotenv()

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
JUDGE_MODEL = "openai/gpt-4.1-mini"
TEMPERATURE = 0


def openrouter_api_key() -> str:
    return os.environ["OPENROUTER_API_KEY"]
