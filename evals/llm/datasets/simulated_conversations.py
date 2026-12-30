"""Personas and scenarios for simulated conversations."""

from deepeval.dataset import ConversationalGolden, Persona

CONVERSATION_GOLDENS = [
    ConversationalGolden(
        scenario=(
            "A client wants a food delivery app for college students. "
            "The app should support Android and online payments. "
            "The client has a budget of ₹50,000 and shares "
            "requirements when asked."
        ),
        expected_outcome=(
            "The assistant discovers the target users, platform, "
            "payment requirements, and budget without inventing details."
        ),
        persona=Persona(
            characteristics=(
                "A nontechnical entrepreneur who gives short, "
                "natural answers and reveals requirements gradually."
            )
        )
    )
]
