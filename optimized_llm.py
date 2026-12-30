from pipecat.services.openai.llm import OpenAILLMService

from context_manager import (
    merge_user_messages,
    count_tokens
)

from context_window import ContextWindow


class OptimizedLLMService(OpenAILLMService):

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.context_window = ContextWindow()

    def build_chat_completion_params(self, params_from_context):

        params = super().build_chat_completion_params(
            params_from_context
        )

        original = params["messages"]

        compacted = self.context_window.prepare(original)

        optimized = merge_user_messages(compacted)

        print(f"Original tokens: {count_tokens(original)}")
        print(f"Optimized tokens: {count_tokens(optimized)}")

        params["messages"] = optimized

        return params

    async def cleanup(self):

        try:
            await self.context_window.cleanup()
        finally:
            await super().cleanup()