import os
from pathlib import Path
from dotenv import load_dotenv

from pipecat.services.openai.stt import OpenAISTTService
from pipecat.services.openai.llm import OpenAILLMService
from pipecat.services.deepgram.stt import DeepgramSTTService
from pipecat.services.tts_service import TextAggregationMode
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.service_switcher import ServiceSwitcher
from language_router import LanguageRouter
from pronunciation import PronouncingFluxTTSService
# from optimized_llm import OptimizedLLMService
load_dotenv()
# Every prompt version is kept in prompts/. To change the prompt, add a new
# file, point PROMPT_VERSION at it and note the change in prompts/CHANGELOG.md.
PROMPT_VERSION = "v6"
SYSTEM_INSTRUCTIONS = (
    Path(__file__).parent / "prompts" / f"{PROMPT_VERSION}.md"
).read_text(encoding="utf-8")
LLM_MODEL="openai/gpt-4.1-mini"
# Each reply is spoken by the voice for its language. Pronunciations only work
# with the English voice, and the English voice garbles Hindi.
ENGLISH_VOICE = "flux-hannah-en"
HINDI_VOICE = "flux-shreya-hi"
# Must stay at 1.0: Flux can't combine pronunciations with any other speed.
TTS_SPEED = 1.0

# Prices in dollars per million tokens (OpenRouter) or characters (Deepgram),
# as of 2026-12-30.
# Update these whenever LLM_MODEL or a voice changes.
LLM_RATES = {
    "input_rate": 0.40,
    "output_rate": 1.60,
    "cached_input_rate": 0.10
}
TTS_CHARACTER_RATE = 45.0

BASE_URL = "https://openrouter.ai/api/v1"


def create_voice(voice):
    return PronouncingFluxTTSService(
        api_key=os.environ["DEEPGRAM_API_KEY"],
        # Whole sentences, because a word can be split across LLM tokens and
        # its pronunciation would then be missed.
        text_aggregation_mode=TextAggregationMode.SENTENCE,
        settings=PronouncingFluxTTSService.Settings(
            voice=voice,
            speed=TTS_SPEED
        )
    )


def create_services():
    api_key = os.environ["OPENROUTER_API_KEY"]

    stt = DeepgramSTTService(
        api_key=os.environ["DEEPGRAM_API_KEY"],
        settings=DeepgramSTTService.Settings(
            model="nova-3",
            # Follows callers who switch or mix languages.
            language="multi",
            language_hint=["en", "hi"],
            smart_format=True
        )
    )

    llm = OpenAILLMService(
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

    english_tts = create_voice(ENGLISH_VOICE)
    hindi_tts = create_voice(HINDI_VOICE)
    tts = Pipeline([
        LanguageRouter(english_tts, hindi_tts),
        ServiceSwitcher([english_tts, hindi_tts])
    ])

    return stt, llm, tts
