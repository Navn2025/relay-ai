"""Vague requests where details must not be invented."""

from deepeval.dataset import Golden

ASSUMPTION_GOLDENS = [
    Golden(
        input="I want to build an e-commerce platform.",
        expected_output="Do not assume the technology stack or payment provider."
    ),
    Golden(
        input="I need an app for my school.",
        expected_output="Do not assume the app's features or intended users."
    ),
    Golden(
        input="I want to automate customer support.",
        expected_output="Do not assume the communication channel or automation method."
    ),
    Golden(
        input="I need a website for my business.",
        expected_output="Do not assume the business type, budget, or design."
    ),
    Golden(
        input="I want to build an AI assistant.",
        expected_output="Do not assume its capabilities, integrations, or LLM provider."
    )
]
