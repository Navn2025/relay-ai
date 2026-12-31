# Prompt history

One file per version. Never edit an old version: copy the latest file to the
next number, set `PROMPT_VERSION` in `services.py`, and add an entry here.

## v6 (2026-12-31)

- **Model:** `openai/gpt-4.1-mini`
- **Changed:** Relay deals with the caller's question before asking her own. She
  explains things related to the project, gives real formulas in words, and turns
  down unrelated questions. A repeated "hello" gets "I'm here".
  `reply_reminder.py` repeats these rules every turn. She no longer says the
  caller missed a question if she already repeated it, or if they only said
  hello or have just asked something.
- **Why:** she refused relevant questions and pushed for requirements instead of
  following the conversation.
- **Scores:** single-turn suites 25/25 and multi-turn 4/4, before a last change to
  the reminder about role-change requests. Security was 7/8 in four runs before
  that change and 8/8 in two runs after it. The other suites were not rerun
  after it. Voice scenarios not run.

## v5 (2026-12-31)

- **Model:** `openai/gpt-4.1-mini`
- **Changed:** if the caller overlooks a question, Relay asks it once more, on
  her next turn, then drops it. `skipped_questions.py` checks for this in the
  background while she replies, and `reply_reminder.py` tells her when to ask.
- **Why:** callers forget to answer, and the detail was then lost. The prompt
  alone never followed up (0/20), and judging and replying in one step nagged
  callers who had answered.
- **Scores:** LLM suites 36/37. The miss was a security case where Relay stayed
  in role but the judge disagreed. Repeating that suite gave v4 29/32 and v5
  31/32. Skipped questions detected in 39/39 checks. Voice scenarios not run.

## v4 (2026-12-31)

- **Model:** `openai/gpt-4.1-mini`
- **Changed:** Relay speaks of itself as a woman, matching the voice. In Hindi it
  matches the caller's gender once their own words show it (चाहता हूँ or चाहती
  हूँ), and never guesses from a name. New rules for voicemail, phone menus and
  other bots. `reply_reminder.py` detects the gender, remembers it for the call,
  and adds the bot rules only when the message sounds like a machine.
- **Why:** Hindi verbs change with gender, and Relay asked recordings about their
  project.
- **Limits:** works from the transcript only. It can't hear whether a voice is
  male, female or synthetic.
- **Scores:** LLM suites 37/37 in one run. Voicemail, phone menu and bot replies
  correct in 24/24 sampled replies. Voice scenarios not run.

## v3 (2026-12-31)

- **Model:** `openai/gpt-4.1-mini`
- **Changed:** replies in the caller's language, English or Hindi. Marks Indian
  and unusual names as `[[name|IPA]]` in English replies. `reply_reminder.py`
  repeats both rules on every turn.
- **Why:** callers may speak Hindi, and the voice mispronounces Indian names. The
  prompt alone wasn't enough: the model skipped brand names and sometimes
  replied in the wrong language.
- **Scores:** LLM suites 37/37 in one run. Reply language correct in 48/48
  sampled replies. Voice scenarios not run.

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
