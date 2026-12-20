import os
from dotenv import load_dotenv
from pipecat.services.openai.llm import OpenAILLMService
from pipecat.services.openai.stt import OpenAISTTService
from tts import OpenRouterTTSService
from pipecat.services.openai.stt import OpenAISTTService
def judge(config):
    return OpenAILLMService(
        api_key=os.environ["OPENROUTER_API_KEY"],
        base_url="https://openrouter.ai/api/v1",
        settings=OpenAILLMService.Settings(
            model=config["model"]

        )
    )

def caller_voice(config):
    return OpenRouterTTSService(
        api_key=os.environ["OPENROUTER_API_KEY"],
        model="microsoft/mai-voice-2.1-flash",
        voice="en-US-Harper:MAI-Voice-2.1-Flash"
    )
def transcriber(config):
    return OpenAISTTService(
        api_key=os.environ["OPENROUTER_API_KEY"],
        base_url="https://openrouter.ai/api/v1",
        settings=OpenAISTTService.Settings(
            model="openai/whisper-1"
        )
    )
