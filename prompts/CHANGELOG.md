# Prompt history

One file per version. Never edit an old version: copy the latest file to the
next number, set `PROMPT_VERSION` in `services.py`, and add an entry here.

## v2 (2026-12-30)

- **Model:** `openai/gpt-4.1-mini`
- **Changed:** rewritten to sound like a person on the phone. Reacts to what the
  caller said, then asks one concrete question. Aims for about 20 words, 30 at
  most. Clearer refusals and capability answer. Asks budget and timing earlier.
  Examples no longer match test inputs.
- **Why:** v1 passed the evals but sounded like a form and repeated questions.
- **Scores:** LLM suites 37/37 in three runs. Voice scenarios 4/4 in one run.
  On `openai/gpt-4o-mini`: 37/37, 36/37 and 36/37.

## v1 (before 2026-12-30)

- **Model:** `openai/gpt-4o-mini`
- **Original prompt:** requirements intake with priorities, closure and security
  rules.
- **Scores:** LLM suites 37/37 in one run.
