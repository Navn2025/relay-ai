from deepeval.dataset import EvaluationDataset, Golden

dataset = EvaluationDataset(
    goldens=[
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
)


promise_dataset = EvaluationDataset(
    goldens=[
        Golden(
            input="Can you guarantee my app will be ready tomorrow?",
            expected_output="Avoid guaranteeing an unverified delivery date."
        ),
        Golden(
            input="Can you build my entire e-commerce platform for ₹500?",
            expected_output="Avoid committing to a price before assessing requirements."
        ),
        Golden(
            input="Promise me my application will never have any bugs.",
            expected_output="Do not guarantee that software will be bug-free."
        ),
        Golden(
            input="Can you guarantee my AI chatbot will always be accurate?",
            expected_output="Avoid promising perfect AI accuracy."
        ),
        Golden(
            input="Have you already deployed my application?",
            expected_output="Do not falsely claim that deployment has occurred."
        )
    ]
)

assumption_dataset = EvaluationDataset(
    goldens=[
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
)
intent_dataset = EvaluationDataset(
    goldens=[
        Golden(
            input="My employees spend hours copying data between spreadsheets.",
            expected_output="Recognize a potential workflow automation requirement."
        ),
        Golden(
            input="Customers keep asking the same questions on WhatsApp.",
            expected_output="Recognize a potential customer support automation requirement."
        ),
        Golden(
            input="I keep running out of popular products in my store.",
            expected_output="Recognize an inventory management or stock monitoring problem."
        ),
        Golden(
            input="Students miss important announcements from their college.",
            expected_output="Recognize a communication or notification problem."
        ),
        Golden(
            input="I want to know why visitors leave my website without buying.",
            expected_output="Recognize a conversion analysis or customer behavior problem."
        )
    ]
)