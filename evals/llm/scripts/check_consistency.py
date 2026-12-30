"""Send one prompt five times to see how much the replies vary."""

from evals.llm.core.client import generate_response

PROMPT = "I want to automate invoice processing."
RUNS = 5

if __name__ == "__main__":
    for i in range(RUNS):
        print(f"Run {i + 1}: {generate_response(PROMPT)}")
