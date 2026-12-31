import re

from pipecat.frames.frames import (
    InterruptionFrame,
    LLMFullResponseEndFrame,
    LLMFullResponseStartFrame,
    LLMTextFrame,
    ManuallySwitchServiceFrame,
    TTSSpeakFrame,
)
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor

HINDI = re.compile(r"[\u0900-\u097F]")
# A first sentence long enough to judge. The voice waits for a whole sentence
# anyway, so holding text until then costs almost no time.
FIRST_SENTENCE = re.compile(r".{12,}[.?!]", re.DOTALL)


class LanguageRouter(FrameProcessor):
    """Picks the voice for each reply from the script it is written in.

    Goes right before a ServiceSwitcher holding both voices. Each voice keeps
    its connection open, so changing language doesn't add a reconnect.
    """

    def __init__(self, english_tts, hindi_tts):
        super().__init__()
        self._english_tts = english_tts
        self._hindi_tts = hindi_tts
        self._active_tts = english_tts
        self._held = None  # Frames of a reply whose language isn't known yet.
        self._text = ""

    async def process_frame(self, frame, direction):
        await super().process_frame(frame, direction)

        if direction != FrameDirection.DOWNSTREAM:
            await self.push_frame(frame, direction)
        elif isinstance(frame, InterruptionFrame):
            self._held = None
            await self.push_frame(frame)
        elif isinstance(frame, LLMFullResponseStartFrame):
            self._held = [frame]
            self._text = ""
        elif isinstance(frame, TTSSpeakFrame):
            await self._switch_voice(frame.text)
            await self.push_frame(frame)
        elif self._held is None:
            await self.push_frame(frame)
        else:
            self._held.append(frame)
            if isinstance(frame, LLMTextFrame):
                self._text += frame.text
            if (
                isinstance(frame, LLMFullResponseEndFrame)
                or HINDI.search(self._text)
                or FIRST_SENTENCE.match(self._text)
            ):
                await self._release()

    async def _release(self):
        held, self._held = self._held, None
        await self._switch_voice(self._text)
        for frame in held:
            await self.push_frame(frame)

    async def _switch_voice(self, text):
        tts = self._hindi_tts if HINDI.search(text) else self._english_tts
        if tts is not self._active_tts:
            self._active_tts = tts
            await self.push_frame(ManuallySwitchServiceFrame(service=tts))
