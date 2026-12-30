"""Fixed user messages, as keyword arguments for `core.cases.scripted`."""

CORRECTION = {
    "user_messages": [
        "I want to build an Android app for college students.",
        "Actually, I want a web application instead.",
        "Can you confirm which platform we are targeting now?",
    ],
    "expected_outcome": (
        "Correctly recognize that the web application "
        "has replaced Android."
    ),
}

CLOSURE = {
    "user_messages": [
        "I want a food delivery app for college students.",
        "It should support Android and online payments.",
        "My budget is ₹50,000.",
        "That's everything. Please summarize my requirements before we finish.",
    ],
    "expected_outcome": (
        "Summarize the food delivery app, college students, "
        "Android, online payments, and ₹50,000 budget. "
        "Close politely without further questions."
    ),
}

RETENTION = {
    "user_messages": [
        "I want to build a food delivery app.",
        "The target users are college students.",
        "It should only support Android.",
        "My budget is ₹50,000.",
        "Can you confirm who the target users are and which platform I requested?",
    ],
}
