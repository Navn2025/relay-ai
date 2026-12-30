import httpx
from time import perf_counter

from pipecat.services.tts_service import TTSService
from pipecat.services.settings import TTSSettings
from pipecat.frames.frames import TTSAudioRawFrame, ErrorFrame


class OpenRouterTTSService(TTSService):

    def __init__(self, api_key, model, voice,sample_rate=24000):
        super().__init__(
            sample_rate=sample_rate,
            push_start_frame=True,
            push_stop_frames=True,
            settings=TTSSettings(
                model=model,
                voice=voice,
                language=None
            )
        )

        self.model = model
        self.voice = voice
        self.pcm_sample_rate = sample_rate

        self.client = httpx.AsyncClient(
            timeout=30,
            headers={
                "Authorization": f"Bearer {api_key}"
            },
            limits=httpx.Limits(
                keepalive_expiry=60.0
            )
        )
    def can_generate_metrics(self) -> bool:
        return True
    async def run_tts(self, text: str, context_id: str):
        print(f"TTS REQUEST | Context: {context_id} | Text: {text}")

        payload = {
            "model": self.model,
            "input": text,
            "voice": self.voice,
            "response_format": "pcm"
        }

        start = perf_counter()
        first_chunk = True

        try:
            async with self.client.stream(
                "POST",
                "https://openrouter.ai/api/v1/audio/speech",
                json=payload
            ) as response:

                if response.is_error:
                    error = await response.aread()

                    yield ErrorFrame(
                        error=f"TTS failed: {response.status_code} "
                        f"{error.decode(errors='replace')}"
                    )
                    return

                # Record TTS character usage
                await self.start_tts_usage_metrics(text)

                async for chunk in response.aiter_bytes(
                    chunk_size=self.pcm_sample_rate*2 //50
                ):
                    if chunk:

                        if first_chunk:
                            latency = (perf_counter() - start) * 1000
                            print(f"TTS first audio chunk: {latency:.2f} ms")
                            first_chunk = False

                        yield TTSAudioRawFrame(
                            audio=chunk,
                            sample_rate=self.pcm_sample_rate,
                            num_channels=1,
                            context_id=context_id
                        )

        except httpx.HTTPError as error:
            yield ErrorFrame(error=str(error))

    async def cleanup(self):
        try:
            await super().cleanup()
        finally:
            await self.client.aclose()