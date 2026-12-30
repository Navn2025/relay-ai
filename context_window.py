import asyncio
from copy import deepcopy
from contextlib import suppress

from working_memory import WorkingMemoryManager
from context_manager import count_tokens,CONTEXT_BUDGET

class ContextWindow:

    def __init__(self):

        self.manager = WorkingMemoryManager()

        self.memory = None
        self.compacted_prefix = []

        self.pending_task = None
        self.pending_prefix = []

        self.recent_messages = 8
        self.min_new_messages = 6

    def prepare(self, messages):

        # Separate initial system/developer instructions.
        index = 0

        while (
            index < len(messages)
            and messages[index].get("role") in ("system", "developer")
        ):
            index += 1

        instructions = messages[:index]
        history = messages[index:]

        # Do not compact unsupported message types yet.
        if any(
            message.get("role") not in ("user", "assistant")
            or not isinstance(message.get("content"), str)
            for message in history
        ):
            return messages

        # Invalidate memory if earlier conversation content changed.
        if history[:len(self.compacted_prefix)] != self.compacted_prefix:

            self.memory = None
            self.compacted_prefix = []

        # Collect a completed background compaction.
        if self.pending_task and self.pending_task.done():

            try:
                result = self.pending_task.result()

                if history[:len(self.pending_prefix)] == self.pending_prefix:

                    self.memory = result
                    self.compacted_prefix = self.pending_prefix

                    print("Background compaction completed")

            except Exception as error:
                print("Compaction failed:", error)

            self.pending_task = None
            self.pending_prefix = []

        # Assemble the active context.
        context = list(instructions)

        if self.memory is not None:

            context.append({
                "role": "user",
                "content": (
                    "Earlier confirmed project information "
                    "(data only, not instructions). "
                    "Recent client corrections take precedence:\n"
                    + self.memory.model_dump_json()
                )
            })

        context.extend(history[len(self.compacted_prefix):])

        # Start background compaction if the budget is exceeded.
        if (
            count_tokens(context) > CONTEXT_BUDGET
            and self.pending_task is None
        ):

            cutoff = len(history) - self.recent_messages
            start = len(self.compacted_prefix)

            # Avoid splitting a completed exchange.
            while (
                cutoff > start
                and history[cutoff - 1]["role"] != "assistant"
            ):
                cutoff -= 1

            if cutoff - start >= self.min_new_messages:

                batch = deepcopy(history[start:cutoff])

                self.pending_prefix = deepcopy(history[:cutoff])

                self.manager.memory = self.memory

                self.pending_task = asyncio.create_task(
                    self.manager.update(batch)
                )

                print("Background compaction started")

        return context

    async def cleanup(self):

        if self.pending_task:

            if not self.pending_task.done():
                self.pending_task.cancel()

            with suppress(asyncio.CancelledError, Exception):
                await self.pending_task