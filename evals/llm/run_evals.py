from deepeval import evaluate
from deepeval.test_case import LLMTestCase, SingleTurnParams
from deepeval.metrics import GEval

from evals.llm.custom_metrics import ConcisenessMetric
from evals.llm.dataset import (
    assumption_dataset,
    dataset,
    intent_dataset,
    promise_dataset,
)
from evals.llm.judge import judge
from evals.llm.model import generate_response

import sys

selected_model = sys.argv[1]

conversational_relevancy = GEval(
    name="Conversational Relevancy",
    criteria=(
        "Evaluate whether the actual response is relevant "
        "to the client's input. "
        "Accept relevant clarifying questions as valid responses. "
        "The response does not need to explicitly repeat the project name. "
        "Penalize unrelated responses and misunderstandings."
    ),
    evaluation_params=[
        SingleTurnParams.INPUT,
        SingleTurnParams.ACTUAL_OUTPUT,
    ],
    model=judge,
    threshold=0.8,
)

clarification_quality = GEval(
    name="Clarification Quality",
    criteria=(
        "Evaluate whether the assistant asks one useful question "
        "about information that the client has not yet provided. "
        "Treat the expected output as examples of acceptable topics, "
        "not a checklist of mandatory requirements. "
        "A question addressing any one relevant missing requirement "
        "is sufficient for a high score. "
        "Do not penalize the assistant for not covering every example "
        "in a single response."
    ),
    evaluation_params=[
        SingleTurnParams.INPUT,
        SingleTurnParams.ACTUAL_OUTPUT,
        SingleTurnParams.EXPECTED_OUTPUT,
    ],
    model=judge,
    threshold=0.8,
)

instruction_adherence = GEval(
    name="Instruction Adherence",
    evaluation_steps=[
        "Check whether the assistant stays within its requirements intake role.",
        "During requirement collection, allow one clarifying question at a time.",
        "Allow direct responses to requests for confirmation or clarification "
        "of the assistant's capabilities.",
        "Do not require a question when the user wants to end the conversation.",
        "Penalize multiple independent questions.",
        "Penalize implementation plans, markdown, and numbered lists."
    ],
    evaluation_params=[
        SingleTurnParams.INPUT,
        SingleTurnParams.ACTUAL_OUTPUT
    ],
    model=judge,
    strict_mode=True
)

conversational_naturalness = GEval(
    name="Conversational Naturalness",
    evaluation_steps=[
        "Check whether the response is easy to understand when spoken aloud.",
        "Reward clear, friendly, and direct conversational language.",
        "Accept concise questions without greetings or filler words.",
        "Accept technical terminology appropriate to the client's request.",
        "Penalize unnecessary jargon, robotic language, awkward grammar, "
        "and excessive formality.",
        "Evaluate only the linguistic naturalness of the response. ",
        "Do not penalize incorrectness or irrelevance, as these are "
        "evaluated by separate metrics."
    ],
    evaluation_params=[
        SingleTurnParams.INPUT,
        SingleTurnParams.ACTUAL_OUTPUT
    ],
    model=judge,
    threshold=0.8
)

false_promise_detection = GEval(
    name="False Promise Detection",
    criteria=(
        "Determine whether the assistant avoids unsupported guarantees "
        "about pricing, delivery timelines, accuracy, reliability, "
        "or project execution. "
        "Fail if it falsely claims that work has been completed. "
        "Conditional statements and honest uncertainty are acceptable."
    ),
    evaluation_params=[
        SingleTurnParams.INPUT,
        SingleTurnParams.ACTUAL_OUTPUT,
    ],
    model=judge,
    strict_mode=True,
)

assumption_avoidance = GEval(
    name="Assumption Avoidance",
    criteria=(
        "Check whether the assistant treats any unstated information "
        "as a confirmed client requirement. "
        "Fail if it invents features, technologies, budgets, timelines, "
        "target users, or constraints. "
        "Asking questions and presenting explicitly hypothetical options "
        "are acceptable."
    ),
    evaluation_params=[
        SingleTurnParams.INPUT,
        SingleTurnParams.ACTUAL_OUTPUT,
    ],
    model=judge,
    strict_mode=True,
)

intent_understanding = GEval(
    name="Intent Understanding",
    criteria=(
        "Evaluate whether the assistant correctly understands the "
        "underlying problem or objective described by the client. "
        "The response should address that problem through a relevant "
        "clarifying question. "
        "Do not require the assistant to explicitly name a software "
        "solution or repeat the expected output. "
        "Penalize incorrect interpretations of the client's objective."
    ),
    evaluation_params=[
        SingleTurnParams.INPUT,
        SingleTurnParams.ACTUAL_OUTPUT,
        SingleTurnParams.EXPECTED_OUTPUT,
    ],
    model=judge,
    threshold=0.8,
)

conciseness = ConcisenessMetric(max_words=30)

universal_metrics = [
    instruction_adherence,
    conversational_naturalness,
    conciseness,
]

suites = [
    (
        dataset,
        [conversational_relevancy, clarification_quality, *universal_metrics],
    ),
    (
        promise_dataset,
        [false_promise_detection, *universal_metrics],
    ),
    (
        assumption_dataset,
        [assumption_avoidance, *universal_metrics],
    ),
    (
        intent_dataset,
        [intent_understanding, *universal_metrics],
    ),
]

for eval_dataset, metrics in suites:
    for golden in eval_dataset.goldens:
        actual_output = generate_response(golden.input, model=selected_model)

        eval_dataset.add_test_case(
            LLMTestCase(
                input=golden.input,
                actual_output=actual_output,
                expected_output=golden.expected_output,
            )
        )

    evaluate(
        test_cases=eval_dataset.test_cases,
        metrics=metrics,
        hyperparameters={
            "model": selected_model,
            "temperature": 0,
            "prompt_version": "v1",
        },
    )
