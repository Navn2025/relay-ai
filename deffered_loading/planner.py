from pydantic import BaseModel, Field
from typing import Literal

class WeatherArguments(BaseModel):
    city:str


class ToolStep(BaseModel):
    tool_name:Literal["get_weather"]
    arguments:WeatherArguments


class ExecutionPlan(BaseModel):
    steps:list[ToolStep] =Field(
        min_length=1,
        max_length=10

    )
    operation:Literal[
        "average_temperature",
        "list_temperature"
    ]


from agent import llm
planner = llm.with_structured_output(
    ExecutionPlan,
    method="function_calling"
)

def generate_plan(query:str) -> ExecutionPlan:
    return planner.invoke([
        {
            "role": "system",
            "content": "Generate a tool execution plan for weather-related tasks."
        },
        {
            "role": "user",
            "content": query
        }
    ])


from executor import execute_tool

def run_plan(plan: ExecutionPlan):
    results = []

    for step in plan.steps:
        result = execute_tool(
            step.tool_name,
            step.arguments.model_dump()
        )

        results.append(result)

    if plan.operation == "average_temperature":
        temperatures = [
            r["temperature"] for r in results
        ]

        return sum(temperatures) / len(temperatures)

    return results


if __name__ == "__main__":
    plan = generate_plan(
        "Find the average temperature of Indore, Delhi and Mumbai"
    )

    print(plan.model_dump_json(indent=2))
    print("Result:", run_plan(plan))