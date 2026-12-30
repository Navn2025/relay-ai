import os
from pathlib import Path
from dotenv import load_dotenv

from pipecat.services.openai.stt import OpenAISTTService
from pipecat.services.openai.llm import OpenAILLMService
from pipecat.services.deepgram.stt import DeepgramSTTService
from pipecat.services.deepgram.flux.tts import DeepgramFluxTTSService
from pipecat.transcriptions.language import Language
from optimized_llm import OptimizedLLMService
load_dotenv()
# Every prompt version is kept in prompts/. To change the prompt, add a new
# file, point PROMPT_VERSION at it and note the change in prompts/CHANGELOG.md.
PROMPT_VERSION = "v2"
SYSTEM_INSTRUCTIONS = (
    Path(__file__).parent / "prompts" / f"{PROMPT_VERSION}.md"
).read_text(encoding="utf-8")
LLM_MODEL="openai/gpt-4.1-mini"
TTS_VOICE = "flux-hannah-en"
# 1.0 is normal speed. Flux accepts 0.5 to 1.5 in steps of 0.05.
TTS_SPEED = 0.85

# Prices in dollars per million tokens (OpenRouter) or characters (Deepgram),
# as of 2026-12-30.
# Update these whenever LLM_MODEL or TTS_VOICE changes.
LLM_RATES = {
    "input_rate": 0.40,
    "output_rate": 1.60,
    "cached_input_rate": 0.10
}
TTS_CHARACTER_RATE = 45.0

BASE_URL = "https://openrouter.ai/api/v1"


def create_services():
    api_key = os.environ["OPENROUTER_API_KEY"]

    stt = DeepgramSTTService(
        api_key=os.environ["DEEPGRAM_API_KEY"],
        settings=DeepgramSTTService.Settings(
            model="nova-3-general",
            language=Language.EN,
            smart_format=True
        )
    )

    llm = OptimizedLLMService(
        api_key=api_key,
        base_url=BASE_URL,
        settings=OpenAILLMService.Settings(
            model=LLM_MODEL,
            system_instruction=SYSTEM_INSTRUCTIONS,
            extra={
                "extra_body": {
                    "provider": {
                        "sort": "latency"
                    }
                }
            }
        )
    )

    tts = DeepgramFluxTTSService(
        api_key=os.environ["DEEPGRAM_API_KEY"],
        settings=DeepgramFluxTTSService.Settings(
            voice=TTS_VOICE,
            speed=TTS_SPEED
        )
    )

    return stt, llm, tts
