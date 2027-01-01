import re
from uuid import uuid4

from memory.compactor import IncrementalMemory

GREETING = "Hi there, I'm Relay, an AI assistant for new projects. So, what's on your mind?"
# More than this is too much to listen to, so the rest are only mentioned.
MAX_SPOKEN_PROJECTS = 2
MAX_LABEL_WORDS = 8

BUILD_VERB = re.compile(
    r"^(?:to\s+)?(?:build|create|develop|make|design|launch)\s+(?:(?:an?|the)\s+)?",
    re.IGNORECASE,
)
KIND_OF_PROJECT = re.compile(
    r"\b(?:app|application|website|site|platform|system|tool|bot|chatbot|store"
    r"|shop|portal|dashboard|software|project)$",
    re.IGNORECASE,
)


def spoken_label(memory):
    """What to call a saved project aloud, or None if nothing would sound right."""
    if memory.project:
        label = memory.project.strip()
        if not KIND_OF_PROJECT.search(label):
            label = f"{label} project"
    else:
        label = BUILD_VERB.sub("", (memory.objective or "").strip()).rstrip(".")
    # The greeting is in English, and its voice garbles Hindi.
    if not label or not label.isascii() or len(label.split()) > MAX_LABEL_WORDS:
        return None
    return f"the {re.sub(r'^the ', '', label, flags=re.IGNORECASE)}"


def create_greeting(memories):
    """Ask which project the call is about, if the caller has any saved."""
    if not memories:
        return GREETING
    labels = [spoken_label(memory) for memory in memories[:MAX_SPOKEN_PROJECTS]]
    labels = list(dict.fromkeys(label for label in labels if label))
    if not labels:
        labels = [
            "the project we talked about"
            if len(memories) == 1
            else "one of your earlier projects"
        ]
    elif len(labels) < len(memories):
        labels.append("another of your projects")
    return (
        "Hi again, it's Relay, your AI assistant for projects. "
        f"Are we continuing {', '.join(labels)}, or is this something new?"
    )


class Project:
    """One project in a call, and which of the call's messages are about it."""

    def __init__(self, token_budget, id=None, saved=None):
        # None until we know which project the caller means.
        self.id = id
        self.saved = saved
        self.token_budget = token_budget
        # The caller said they were starting this one, and may say so again.
        self.announced = False
        # [start, end] in the call's messages. The end is None while it's current.
        self.spans = []
        self._memory = None

    @property
    def memory(self):
        if self._memory is None:
            self._memory = IncrementalMemory(self.token_budget, self.saved)
        return self._memory

    def messages(self, messages):
        return [
            message
            for start, end in self.spans
            for message in messages[start:end]
        ]

    def describe(self, messages):
        known = (self._memory and self._memory.memory) or self.saved
        if known:
            return known.model_dump_json(exclude_none=True)
        said = " ".join(
            message["content"]
            for message in self.messages(messages)
            if isinstance(message, dict)
            and message.get("role") == "user"
            and isinstance(message.get("content"), str)
        )
        return f"Client said: {said[:400]}" if said else "(no details yet)"

    def start_new(self):
        self.id = str(uuid4())
        self.announced = True
