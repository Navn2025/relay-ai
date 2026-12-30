from pydantic import BaseModel, Field
from typing import Literal

from executor import execute_tool
from agent import llm

class OutputReference(BaseModel):
    step_id: str
    field: Literal["temperature"]

class WeatherArguments(BaseModel):
    city: str

class ConvertArguments(BaseModel):
    celsius: OutputReference

class WeatherStep(BaseModel):
    id: str
    tool_name: Literal["get_weather"]
    arguments: WeatherArguments

class ConvertStep(BaseModel):
    id: str
    tool_name: Literal["convert_temperature"]
    arguments: ConvertArguments

class ExecutionPlan(BaseModel):
    steps: list[WeatherStep | ConvertStep] = Field(
        min_length=1,
        max_length=10
    )

def execute_plan(plan: ExecutionPlan):
    results = {}

    for step in plan.steps:
        if step.id in results:
            raise ValueError("Duplicate step ID")

        resolved_args = {}

        for key, value in step.arguments:

            if isinstance(value, OutputReference):

                if value.step_id not in results:
                    raise ValueError("Unresolved dependency")

                resolved_args[key] = (
                    results[value.step_id][value.field]
                )

            else:
                resolved_args[key] = value

        results[step.id] = execute_tool(
            step.tool_name,
            resolved_args
        )

    return results

planner = llm.with_structured_output(
    ExecutionPlan,
    method="function_calling"
)

if __name__ == "__main__":
    plan = planner.invoke([
        {
            "role": "system",
            "content": """
            Generate sequential tool execution plans.

            Use get_weather with the city argument.

            Use convert_temperature with the celsius argument.

            Reference previous outputs using:
            {"step_id": "step1", "field": "temperature"}

            The referenced step ID must match a previous step.
            """
        },
        {
            "role": "user",
            "content": (
                "Get the temperature in Indore "
                "and convert it to Fahrenheit"
            )
        }
    ])

    print(plan.model_dump_json(indent=2))
    print(execute_plan(plan))