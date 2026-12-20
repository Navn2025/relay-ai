import httpx

from pipecat.services.tts_service import TTSService
from pipecat.services.settings import TTSSettings
from pipecat.frames.frames import TTSAudioRawFrame, ErrorFrame


class OpenRouterTTSService(TTSService):

    def __init__(self, api_key, model, voice):
        super().__init__(
            sample_rate=24000,
            push_start_frame=True,
            push_stop_frames=True,
            settings=TTSSettings(
                model=model,
                voice=voice,
                language=None
            )
        )

        self.api_key = api_key
        self.model = model
        self.voice = voice

    async def run_tts(self, text: str, context_id: str):

        payload = {
            "model": self.model,
            "input": text,
            "voice": self.voice,
            "response_format": "pcm"
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}"
        }

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                async with client.stream(
                    "POST",
                    "https://openrouter.ai/api/v1/audio/speech",
                    headers=headers,
                    json=payload
                ) as response:

                    if response.is_error:
                        error = await response.aread()
                        yield ErrorFrame(
                            error=f"TTS failed: {response.status_code} {error.decode(errors='replace')}"
                        )
                        return

                    async for chunk in response.aiter_bytes(
                        chunk_size=4800
                    ):
                        if chunk:
                            yield TTSAudioRawFrame(
                                audio=chunk,
                                sample_rate=24000,
                                num_channels=1,
                                context_id=context_id
                            )

        except httpx.HTTPError as error:
            yield ErrorFrame(error=str(error))