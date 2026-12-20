from evals.llm.model import generate_response

for i in range(5):
    response = generate_response(
        "I want to automate invoice processing."
    )

    print(f"Run {i + 1}: {response}")