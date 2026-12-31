import asyncio
import json

from deepeval import evaluate
from deepeval.metrics import GEval
from deepeval.test_case import LLMTestCase, SingleTurnParams

from working_memory import WorkingMemoryManager
from evals.llm.core.judge import get_judge

judge = get_judge()

user_messages = [
    "I want a food delivery app for college students on Android.",
    "It needs menu browsing and order tracking.",
    "Students should be able to pay through UPI.",
    "My budget is 50000 rupees.",
    "The expected timeline is 3 months.",
    "Restaurants need a dashboard to update their menus.",
    "Actually, replace Android with a web application.",
    "Increase the budget to 75000 rupees.",
    "Please don't support cash payments.",
    "Remove order tracking and add email notifications instead.",
    "I haven't decided whether to include loyalty rewards.",
    "Change the development timeline to 4 months."
]


checkpoints = {
    4: (
        "Food delivery app for college students, Android, "
        "menu browsing, order tracking, UPI payments, "
        "budget 50000 rupees."
    ),

    8: (
        "Food delivery app for college students, Web instead "
        "of Android, menu browsing, order tracking, UPI payments, "
        "restaurant menu management dashboard, "
        "budget 75000 rupees, timeline 3 months."
    ),

    12: (
        "Food delivery app for college students, Web, "
        "menu browsing, UPI payments, restaurant menu management "
        "dashboard, email notifications, no cash payments, "
        "budget 75000 rupees, timeline 4 months. "
        "Order tracking must no longer be a confirmed feature. "
        "Loyalty rewards remain undecided. "
        "Android, 50000 rupees and 3 months are superseded."
    )
}


drift_metric = GEval(
    name="Summary Drift",
    criteria=(
        "Evaluate whether the structured memory accurately retains "
        "all important confirmed requirements across repeated updates. "
        "Penalize information loss, changed meanings, reduced "
        "specificity, invented requirements and outdated values. "
        "Explicit client corrections must replace previous values. "
        "Preserve all unaffected requirements. "
        "Do not penalize information that remains unknown or undecided. "
        "Accept semantically equivalent wording."
    ),
    evaluation_params=[
        SingleTurnParams.INPUT,
        SingleTurnParams.ACTUAL_OUTPUT,
        SingleTurnParams.EXPECTED_OUTPUT
    ],
    model=judge,
    threshold=0.8
)


async def generate_test_cases():

    manager = WorkingMemoryManager()

    history = []
    test_cases = []

    for index, user_input in enumerate(user_messages, start=1):

        message = {
            "role": "user",
            "content": user_input
        }

        history.append(message)

        memory = await manager.update([message])

        if index in checkpoints:

            test_cases.append(
                LLMTestCase(
                    input=json.dumps(history),
                    actual_output=memory.model_dump_json(),
                    expected_output=checkpoints[index]
                )
            )

    return test_cases


if __name__ == "__main__":

    test_cases = asyncio.run(generate_test_cases())

    evaluate(
        test_cases=test_cases,
        metrics=[drift_metric]
    )