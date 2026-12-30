from tools import TOOL_REGISTRY


class ToolBridge:

    def __init__(self, allowed_tools: set[str], max_calls: int = 10):
        self.allowed_tools = frozenset(allowed_tools)
        self.max_calls = max_calls
        self.call_count = 0

    def call(self, name: str, arguments: dict):

        if name not in self.allowed_tools:
            raise PermissionError(f"Tool not allowed: {name}")

        if name not in TOOL_REGISTRY:
            raise ValueError(f"Unknown tool: {name}")

        if self.call_count >= self.max_calls:
            raise RuntimeError("Tool call limit exceeded")

        self.call_count += 1

        tool = TOOL_REGISTRY[name]

        return tool.invoke(arguments)

if __name__ == "__main__":

    bridge = ToolBridge(
        allowed_tools={"get_weather"},
        max_calls=5
    )

    result = bridge.call(
        "get_weather",
        {"city": "Indore"}
    )

    print(result)
    print("Tool calls:", bridge.call_count)