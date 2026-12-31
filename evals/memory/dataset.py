import json

from deepeval.dataset import EvaluationDataset, Golden


dataset = EvaluationDataset(
    goldens=[
        Golden(
            input=json.dumps([
                {
                    "role": "user",
                    "content": "I want a food delivery app for college students on Android."
                }
            ]),
            expected_output=(
                "Food delivery app, college students, Android."
            )
        ),
        Golden(
            input=json.dumps([
                {
                    "role": "user",
                    "content": "I also need online payments and order tracking."
                }
            ]),
            expected_output=(
                "Food delivery app, college students, Android, "
                "online payments and order tracking."
            )
        ),
        Golden(
            input=json.dumps([
                {
                    "role": "user",
                    "content": "Replace Android with Web. My budget is 50000 rupees."
                }
            ]),
            expected_output=(
                "Food delivery app, college students, Web, "
                "online payments, order tracking, budget 50000 rupees. "
                "Android is no longer required."
            )
        ),
        Golden(
            input=json.dumps([
                {
                    "role": "assistant",
                    "content": "Would you like a loyalty rewards system?"
                },
                {
                    "role": "user",
                    "content": "I haven't decided yet."
                }
            ]),
            expected_output=(
                "Preserve all previous confirmed requirements. "
                "Do not treat loyalty rewards as confirmed."
            )
        )
    ]
)