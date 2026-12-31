from copy import deepcopy
from dataclasses import replace

from pipecat.frames.frames import LLMContextFrame
from memory.tokenizer import count_tokens
from pipecat.processors.frame_processor import (
    FrameProcessor,
    FrameDirection
)
from memory.compactor import IncrementalMemory
from pipecat.processors.aggregators.llm_context import LLMContext



class STMProcessor(FrameProcessor):

    def __init__(self,token_budget=1000):
        super().__init__()

        self.memory = IncrementalMemory(token_budget)

    async def process_frame(self, frame, direction):
        await super().process_frame(frame, direction)

        if (
            isinstance(frame,LLMContextFrame)
            and direction == FrameDirection.DOWNSTREAM
        ):

            original_context = frame.context
            original_messages = original_context.messages

            optimized_messages = await self.memory.prepare(
                original_messages
            )

            new_context = LLMContext(
                messages=deepcopy(optimized_messages),
                tools=original_context.tools,
                tool_choice=original_context.tool_choice
            )

            frame = replace(frame , context=new_context)
            original_tokens = count_tokens(original_messages)
            optimized_tokens = count_tokens(optimized_messages)
            print(f"Original Messages: {len(original_messages)}")
            print(f"Active Messages: {len(optimized_messages)}")

            if original_tokens:
                reduction = (
                    1 - optimized_tokens / original_tokens
                ) * 100

                print(f"Token reduction: {reduction:.2f}%")

        await self.push_frame(frame,direction)
