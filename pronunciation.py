import json
import re

from pipecat.frames.frames import AggregatedTextFrame
from pipecat.processors.frame_processor import FrameDirection
from pipecat.services.deepgram.flux.tts import DeepgramFluxTTSService
from pipecat.services.deepgram.tts import format_deepgram_pronunciation

# The LLM writes [[word|IPA]] the first time it says an unusual name (see the
# prompt). Entries here win over the LLM's guess, so add a word when you hear it
# said wrong. Matching ignores case and only replaces whole words. Mark the main
# stress with ˈ, use ɹ for r, and listen to every new entry a few times.
PRONUNCIATIONS = {
    "Razorpay": "ˈɹeɪzɚpeɪ",
    "Paytm": "ˈpeɪtiːˌɛm",
    "lakh": "ˈlɑːk",
    "crore": "ˈkɹɔːɹ",
    "SQL": "ˈsiːkwəl",
}

LLM_MARKUP = re.compile(r"\[\[([^\[\]|]+)\|([^\[\]|]*)\]\]")
# Pieces of markup the LLM wrote badly, or that were split between sentences.
BROKEN_MARKUP = re.compile(r"\|[^\[\]|]*\]\]|\[\[|\]\]")
IPA = re.compile(r"(?=.*ˈ)[a-zæðŋøœθβχɐ-ʯˈˌː ]+")


def strip_markup(text):
    """Replace [[word|IPA]] with the plain word."""
    return BROKEN_MARKUP.sub("", LLM_MARKUP.sub(r"\1", text))


class PronouncingFluxTTSService(DeepgramFluxTTSService):
    """Flux TTS that follows PRONUNCIATIONS and the LLM's [[word|IPA]] markup.

    The markup only reaches Deepgram. The conversation context, transcript and
    character count all get the plain word.
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._ipa_by_word = {w.lower(): ipa for w, ipa in PRONUNCIATIONS.items()}
        self._word_by_sent_ipa = {}
        self.add_text_transformer(self._apply_pronunciations)

    @property
    def supports_pronunciations(self):
        # Flux fails the turn (DATA-0002) if a pronunciation reaches a
        # non-English voice or a changed speed. Words are then spoken as written.
        return (
            str(self._settings.voice).endswith("-en")
            and self._settings.speed in (None, 1.0)
        )

    async def _apply_pronunciations(self, text, text_type):
        for word, ipa in LLM_MARKUP.findall(text):
            ipa = ipa.strip().strip("/")
            if IPA.fullmatch(ipa) and format_deepgram_pronunciation(word, ipa):
                # Remembered for the call, so the LLM only marks a word once.
                self._ipa_by_word.setdefault(word.strip().lower(), ipa)

        text = strip_markup(text)
        if not self.supports_pronunciations:
            return text

        words = sorted(self._ipa_by_word, key=len, reverse=True)
        pattern = "|".join(re.escape(word) for word in words)
        return re.sub(
            rf"(?<![\w-])(?:{pattern})(?![\w-])",
            self._to_deepgram,
            text,
            flags=re.IGNORECASE,
        )

    def _to_deepgram(self, match):
        word = match.group(0)
        marker = format_deepgram_pronunciation(word, self._ipa_by_word[word.lower()])
        if not marker:
            return word
        # The marker is JSON with a backslash before each outer brace.
        sent_ipa = json.loads(marker[1:-2] + "}")["pronounce"]
        self._word_by_sent_ipa[sent_ipa] = word
        return marker

    async def run_tts(self, text, context_id):
        self._plain_text = re.sub(
            r'\\\{"word": ("(?:[^"\\]|\\.)*"), "pronounce": "[^"]*"\\\}',
            lambda match: json.loads(match.group(1)),
            text,
        )
        async for frame in super().run_tts(text, context_id):
            yield frame

    async def start_tts_usage_metrics(self, text):
        # Deepgram bills for the word, not the marker around it.
        await super().start_tts_usage_metrics(self._plain_text)

    async def push_frame(self, frame, direction=FrameDirection.DOWNSTREAM):
        if isinstance(frame, AggregatedTextFrame):
            frame.text = strip_markup(frame.text)
            if frame.raw_text:
                frame.raw_text = strip_markup(frame.raw_text)
        await super().push_frame(frame, direction)

    async def _handle_speech_interrupted(self, msg):
        # When the caller cuts in, Flux reports what was heard with the IPA in
        # place of the word, and Pipecat saves that as the assistant's message.
        spoken = msg.get("text_spoken")
        if isinstance(spoken, str):
            for ipa, word in self._word_by_sent_ipa.items():
                spoken = spoken.replace(ipa, word)
            msg = {**msg, "text_spoken": spoken}
        await super()._handle_speech_interrupted(msg)
