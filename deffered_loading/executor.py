from tools import TOOL_REGISTRY

def execute_tool(name:str, arguments:dict):
    if name not in TOOL_REGISTRY:
        raise ValueError(f"Unknown tool: {name}")

    tool = TOOL_REGISTRY[name]

    return tool.invoke(arguments)
