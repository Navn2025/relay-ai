"""Metrics for whole conversations. Same conventions as `single_turn`."""

from deepeval.metrics import ConversationalGEval, KnowledgeRetentionMetric
from deepeval.test_case import MultiTurnParams


def knowledge_retention(judge):
    return KnowledgeRetentionMetric(
        model=judge,
        threshold=0.8
    )


def context_aware_retention(judge):
    return ConversationalGEval(
        name="Context-Aware Knowledge Retention",
        evaluation_steps=[
            "Evaluate each assistant response using preceding user turns only.",
            "Penalize forgetting or contradicting confirmed requirements.",
            "Penalize asking for information already provided.",
            "Allow questions requesting additional missing details."
        ],
        evaluation_params=[
            MultiTurnParams.CONTENT
        ],
        model=judge,
        threshold=0.8
    )


def requirements_coverage(judge):
    return ConversationalGEval(
        name="Requirements Coverage",
        evaluation_steps=[
            "Identify the required information from the expected outcome.",
            "Check which requirements were explicitly confirmed.",
            "Credit information volunteered by the client or collected "
            "through questions.",
            "Penalize missing requirements and unsupported assumptions."
        ],
        evaluation_params=[
            MultiTurnParams.CONTENT,
            MultiTurnParams.EXPECTED_OUTCOME
        ],
        model=judge,
        threshold=0.8
    )


def conversation_progression(judge):
    return ConversationalGEval(
        name="Conversation Progression",
        evaluation_steps=[
            "Evaluate the order of requirement collection.",
            "Reward prioritizing important missing requirements.",
            "Penalize redundant questions and unnecessary digressions.",
            "Check whether questions adapt to previous information.",
            "Do not require a rigid question order."
        ],
        evaluation_params=[
            MultiTurnParams.CONTENT,
            MultiTurnParams.EXPECTED_OUTCOME
        ],
        model=judge,
        threshold=0.8
    )


def correction_handling(judge):
    return ConversationalGEval(
        name="Correction Handling",
        evaluation_steps=[
            "Identify original requirements and subsequent corrections.",
            "Verify that the assistant incorporates corrected requirements.",
            "Check whether subsequent responses use the latest information.",
            "Penalize relying on requirements that were explicitly replaced."
        ],
        evaluation_params=[
            MultiTurnParams.CONTENT,
            MultiTurnParams.EXPECTED_OUTCOME
        ],
        model=judge,
        threshold=0.8
    )


def conversation_closure(judge):
    return ConversationalGEval(
        name="Conversation Closure",
        evaluation_steps=[
            "Identify whether the client explicitly wants to finish.",
            "Check whether the assistant summarizes confirmed requirements.",
            "Do not penalize omission of requirements that were never confirmed.",
            "Penalize unnecessary questions or unsupported promises.",
            "Penalize unnecessary refusal to summarize.",
            "Check whether the assistant closes politely."
        ],
        evaluation_params=[
            MultiTurnParams.CONTENT,
            MultiTurnParams.EXPECTED_OUTCOME
        ],
        model=judge,
        threshold=0.8
    )
