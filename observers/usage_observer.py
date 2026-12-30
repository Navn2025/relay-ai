from pipecat.observers.base_observer import BaseObserver, FramePushed
from pipecat.frames.frames import MetricsFrame
from pipecat.metrics.metrics import (
    LLMUsageMetricsData,
    STTUsageMetricsData,
    TTSUsageMetricsData
)


class UsageObserver(BaseObserver):

    def __init__(self):
        super().__init__()

        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.cached_tokens = 0
        self.llm_requests = 0

        self.stt_seconds = 0.0
        self.tts_characters = 0

        self.seen_frames = set()

    async def on_push_frame(self, data: FramePushed):

        frame = data.frame

        if not isinstance(frame, MetricsFrame):
            return

        if frame.id in self.seen_frames:
            return

        self.seen_frames.add(frame.id)

        for metric in frame.data:

            if isinstance(metric, LLMUsageMetricsData):

                usage = metric.value

                self.prompt_tokens += usage.prompt_tokens
                self.completion_tokens += usage.completion_tokens
                self.cached_tokens += usage.cache_read_input_tokens or 0
                self.llm_requests += 1

            elif isinstance(metric, STTUsageMetricsData):

                self.stt_seconds += metric.value.audio_seconds

            elif isinstance(metric, TTSUsageMetricsData):

                self.tts_characters += metric.value

    def summary(self):

        return {
            "llm_requests": self.llm_requests,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "cached_tokens": self.cached_tokens,
            "total_tokens": (
                self.prompt_tokens + self.completion_tokens
            ),
            "stt_seconds": self.stt_seconds,
            "tts_characters": self.tts_characters
        }

    def estimate_cost(
        self,
        input_rate: float,
        output_rate: float,
        cached_input_rate: float,
        stt_hourly_rate: float,
        tts_character_rate: float
    ):

        uncached_tokens = (
            self.prompt_tokens - self.cached_tokens
        )

        input_cost = uncached_tokens * input_rate / 1_000_000
        cache_cost = self.cached_tokens * cached_input_rate / 1_000_000
        output_cost = self.completion_tokens * output_rate / 1_000_000

        llm_cost = input_cost + cache_cost + output_cost

        stt_cost = self.stt_seconds * stt_hourly_rate / 3600

        tts_cost = (
            self.tts_characters * tts_character_rate / 1_000_000
        )

        return {
            "llm_cost": llm_cost,
            "stt_cost": stt_cost,
            "tts_cost": tts_cost,
            "total_cost": llm_cost + stt_cost + tts_cost
        }