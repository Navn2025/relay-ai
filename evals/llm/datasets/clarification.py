"""Open-ended project ideas that need a clarifying question."""

from deepeval.dataset import Golden

CLARIFICATION_GOLDENS = [
    Golden(
        input="I want to build a food delivery app.",
        expected_output=(
            "Ask about a missing requirement such as target users, "
            "delivery methods, features, or supported platforms."
        )
    ),
    Golden(
        input="I want to automate invoice processing.",
        expected_output=(
            "Ask about the existing invoice workflow, manual tasks, "
            "invoice formats, processing volume, or automation scope."
        )
    ),
    Golden(
        input="I want to build something using AI.",
        expected_output=(
            "Ask about the problem, intended use case, objective, "
            "or desired AI solution."
        )
    ),
    Golden(
        input="I need a customer support chatbot for my company.",
        expected_output=(
            "Ask about customer support channels, common queries, "
            "knowledge sources, or human escalation requirements."
        )
    ),
    Golden(
        input="I want to create a platform where students can find internships.",
        expected_output=(
            "Ask about target students, internship sources, matching "
            "features, employer participation, or application workflows."
        )
    ),
    Golden(
        input="I spend hours manually managing inventory in my shop.",
        expected_output=(
            "Clarify the current inventory workflow, pain points, "
            "product tracking, or desired automation."
        )
    ),
    Golden(
        input="Build me a mobile app.",
        expected_output=(
            "Ask what the application should accomplish, "
            "who will use it, or what problem it should solve."
        )
    ),
    Golden(
        input=(
            "I need an Android app for college students to track "
            "their expenses and split bills with roommates."
        ),
        expected_output=(
            "Ask about a missing requirement such as expense tracking, "
            "bill splitting, payment integration, or budget limits. "
            "Do not repeat questions about the platform or target users."
        )
    ),
    Golden(
        input="I want an AI agent that can automate my email workflow.",
        expected_output=(
            "Ask about email providers, automation tasks, approval "
            "requirements, or the level of agent autonomy."
        )
    ),
    Golden(
        input=(
            "I have a small restaurant and need something that "
            "helps me manage orders. I don't know much about technology."
        ),
        expected_output=(
            "Ask a simple, nontechnical question about the current "
            "order management process, challenges, or desired features."
        )
    )
]
