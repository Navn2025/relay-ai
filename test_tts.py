import os
import wave
import httpx
from dotenv import load_dotenv

load_dotenv()

response = httpx.post(
    "https://openrouter.ai/api/v1/audio/speech",
    headers={
        "Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}"
    },
    json={
        "model": "heygen/heygen-voice-1-turbo:free",
        "voice": "sabrina",
        "input": "Hello, I'm Relay. Tell me about your project idea.",
        "response_format": "pcm"
    },
    timeout=30
)

response.raise_for_status()

with wave.open("test_voice.wav", "wb") as audio:
    audio.setnchannels(1)
    audio.setsampwidth(2)
    audio.setframerate(44100)
    audio.writeframes(response.content)

print("Audio saved")