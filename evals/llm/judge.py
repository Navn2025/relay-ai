import os
from dotenv import load_dotenv
from deepeval.models import OpenRouterModel

load_dotenv()

judge = OpenRouterModel(
    model="openai/gpt-4.1-mini",
    api_key=os.environ["OPENROUTER_API_KEY"],
    temperature=0
)