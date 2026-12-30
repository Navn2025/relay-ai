import os
import json

from dotenv import load_dotenv
from pydantic import BaseModel
from langchain_openai import ChatOpenAI
from tools import TOOL_REGISTRY, TOOL_OUTPUT_SCHEMAS

load_dotenv()

llm = ChatOpenAI(
    model="openai/gpt-4o-mini",
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
    temperature=0
)


class GeneratedProgram(BaseModel):
    code: str


generator = llm.with_structured_output(
    GeneratedProgram,
    method="function_calling"
)


def generate_code(query: str, allowed_tools: set[str]) -> str:

    schemas = [
        {
            "name": TOOL_REGISTRY[name].name,
            "description": TOOL_REGISTRY[name].description,
            "arguments": TOOL_REGISTRY[name].args,
            "returns": TOOL_OUTPUT_SCHEMAS[name]
        }
        for name in sorted(allowed_tools)
    ]

    response = generator.invoke([
        {
            "role": "system",
            "content": f"""
You generate Python programs to accomplish user tasks.

Available tools:
{json.dumps(schemas, indent=2)}

A function is provided by the runtime:

call_tool(name: str, arguments: dict)

Use this function to execute available tools.

Rules:
- Use loops, conditions and Python built-in functions.
- Do not import libraries.
- Do not access files or networks.
- Store the final JSON-serializable answer in a variable called result.
- Return Python source code in the code field.
"""
        },
        {
            "role": "user",
            "content": query
        }
    ])

    return response.code

if __name__ == "__main__":
    code = generate_code(
        query="Find the hottest city among Indore, Delhi and Mumbai",
        allowed_tools={"get_weather"}
    )

    print(code)