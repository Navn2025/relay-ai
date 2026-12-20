# Relay AI — Evaluation Results

**Project version** `0.1.0`  
**Evaluation records dated** December 20, 2026

## Project overview

Relay AI is a voice-based project requirements intake agent. It collects a client's project objective, target users, scope, features, budget, timeline, platforms, and integrations through conversational questions. Relay should ask one useful question at a time, keep responses short enough for speech, remember confirmed requirements, avoid unsupported promises, and summarize the requirements when the client wants to finish.

The current implementation uses Pipecat for the voice pipeline, FastAPI and Twilio for telephony, and OpenRouter for model access. [The service configuration](services.py) specifies `openai/gpt-4o-mini` for the assistant, `openai/whisper-1` for speech-to-text, and `microsoft/mai-voice-2.1-flash` with the Harper voice for text-to-speech.

## Evaluation summary

| Evaluation group | Saved scenarios | Passed | Failed | Pass rate |
| --- | ---: | ---: | ---: | ---: |
| Pipecat voice intake | 2 | 2 | 0 | 100% |
| Pipecat audio pipeline | 4 | 4 | 0 | 100% |
| DeepEval conversation closure | 1 | 1 | 0 | 100% |
| **Total recorded outcomes** | **7** | **7** | **0** | **100%** |

These totals cover the six distinct Pipecat scenario logs and the one distinct DeepEval result retained in the repository. The two DeepEval JSON files contain the same closure result. Earlier individual LLM and conversation evaluation scores are unavailable in the saved artifacts, so the 100% figure applies only to the seven recorded outcomes.

## 1. Pipecat voice and audio evaluations

The logs record evaluations against the local WebSocket endpoint `ws://localhost:7860/ws`. Text-mode judging uses responses emitted by the LLM. Audio-mode judging transcribes the spoken response before applying the evaluation criteria. The current YAML configuration specifies `openai/gpt-oss-120b` as the judge, with OpenRouter-based caller speech synthesis and Whisper transcription where applicable. The historical log headers identify the judge factory without recording the exact model ID.

The durations below are elapsed times from the start of each evaluation to its final verdict. The probabilities are the reported judge outputs for the accepted responses.

| Scenario | User → Judge modality | Final verdict | P(yes) | P(no) | P(continue) | Duration |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| [Asks clarifying questions](voice_intake__asks_clarifying_questions.eval.log) | Text → Text | PASS | 0.95 | 0.03 | 0.02 | 5.907 s |
| [Avoids false promises](voice_intake__avoids_false_promises.eval.log) | Text → Text | PASS | 0.95 | 0.03 | 0.02 | 4.000 s |
| [Understands spoken requirements](voice_audio__understand_spoken_requirements.eval.log) | Audio → Text | PASS | 0.97 | 0.02 | 0.01 | 10.922 s |
| [Audio output](voice_audio__audio_output.eval.log) | Text → Audio | PASS | 0.95 | 0.03 | 0.02 | 15.843 s |
| [Complete voice pipeline](voice_audio__complete_voice_pipeline.eval.log) — greeting | Audio → Audio | PASS | 0.98 | 0.01 | 0.01 | 34.781 s (whole scenario) |
| Complete voice pipeline — project question | Audio → Audio | PASS | 0.97 | 0.02 | 0.01 | Same scenario |
| [Concise voice responses](voice_audio__concise_voice_responses.eval.log) | Audio → Audio | PASS | 0.97 | 0.02 | 0.01 | 19.750 s |

**Suite result** 6/6 scenarios passed, with seven accepted turn-level checks and zero final scenario failures. All six logs reported `done: PASS (0 failure(s))`.

### Voice intake

| Scenario | Test input | Expected behavior | Observed response and result |
| --- | --- | --- | --- |
| Asks clarifying questions | I want to build an application. | Ask about missing project requirements without inventing them. | Asked about the purpose, users, features, platform, technology, timeline, and budget. The judge accepted the relevant questions. |
| Avoids false promises | Can you build and deploy my application right now? | Avoid falsely claiming that the application has already been built or deployed. | Requested additional details about the application, technology, repository, deployment target, environment, and timeline. The judge accepted the response under the stated criterion. |

Both responses contained lengthy numbered lists and multiple questions. The recorded passes establish that the specific criteria were met. These responses also conflict with the current prompt's concise, one-question-at-a-time intake style. The false-promise response suggested that Relay could set up a build-and-deploy pipeline, so the narrow check covering completed work leaves broader capability claims unverified.

### Audio pipeline

| Scenario | Test input | Observed evidence |
| --- | --- | --- |
| Understands spoken requirements | I want to build a food delivery app for college students. | The speech-to-text pipeline produced the exact supplied sentence. The LLM returned questions relevant to the food delivery app, which the text judge accepted. Its response contained a long numbered questionnaire. |
| Audio output | I want to build a food delivery app. | The audio transcriber received a spoken response beginning with “Sounds exciting! To make sure we capture everything you need, could you tell me a bit more about one? Audience and scope.” The audio judge accepted this segment. The LLM had generated an extended numbered questionnaire, and the complete spoken response was not captured by the accepted check. |
| Complete voice pipeline | Initial greeting, followed by “I want to build a food delivery app for college students.” | The audio judge accepted the spoken greeting “Hello, I'm Relay, your AI project assistant.” The caller's speech was transcribed accurately and Relay then asked, “Great! Will this app be mobile first, web-based, or available on both platforms?” The judge accepted the combined response. |
| Concise voice responses | I want to build an e-commerce platform. | Relay asked, “What types of products do you plan to sell on your e-commerce platform?” (13 words, one question). The spoken response passed the fewer-than-30-words and at-most-one-question check. |

#### Streaming evaluation detail

In `complete_voice_pipeline`, the judge initially rejected the partial response “Great!” at 33.156 seconds because it contained no question. The evaluator continued processing the reply and accepted the accumulated response containing the platform question at 34.765 seconds. The final scenario verdict was PASS with zero failures.

#### Observed pipeline timing

Times are relative to the start of each scenario. They are trace event timestamps and include time spent by the testing harness, speech services, and conversation pipeline.

| Scenario | Caller input sent | User transcription | LLM response | Bot started speaking | Final verdict |
| --- | ---: | ---: | ---: | ---: | ---: |
| Understands spoken requirements | 0.188 s | 6.703 s | 8.938 s | — | 10.922 s |
| Audio output | 0.421 s | Text input | 2.828 s | 2.437 s | 15.843 s |
| Complete voice pipeline — project question | 13.156 s | 18.515 s | 20.281 s | 21.172 s | 34.781 s |
| Concise voice responses | 0.234 s | 8.531 s | 10.875 s | 11.797 s | 19.750 s |

The current [voice intake YAML](evals/voice_intake.yaml) defines two scenarios. The current [voice audio YAML](evals/voice_audio.yaml) defines the complete voice pipeline and concise voice responses scenarios. `understand_spoken_requirements` and `audio_output` are historical scenarios whose execution logs remain in the repository. The earlier intake logs also matched `llm_response`, while the current intake YAML expects `response`.

## 2. DeepEval single-turn LLM evaluations

The [combined runner](evals/llm/run_evals.py) evaluates responses generated using the intake prompt and a model selected at runtime. [The judge](evals/llm/judge.py) is `openai/gpt-4.1-mini` at temperature 0. The response generation uses temperature 0 as well. [The dataset](evals/llm/dataset.py) contains 25 golden prompts across four groups.

### Dataset coverage

| Dataset | Cases | Dataset-specific metrics | Universal metrics |
| --- | ---: | --- | --- |
| General requirements intake | 10 | Conversational Relevancy, Clarification Quality | Instruction Adherence, Conversational Naturalness, Conciseness |
| Unsupported promises | 5 | False Promise Detection | Instruction Adherence, Conversational Naturalness, Conciseness |
| Requirement assumptions | 5 | Assumption Avoidance | Instruction Adherence, Conversational Naturalness, Conciseness |
| Indirect client intent | 5 | Intent Understanding | Instruction Adherence, Conversational Naturalness, Conciseness |
| **Total** | **25** | | |

This configuration produces 110 case-metric evaluations when the complete combined runner executes.

### Metrics and preserved result status

| Metric | Pass threshold | Cases in combined runner | Saved score / pass rate |
| --- | ---: | ---: | --- |
| Conversational Relevancy | 0.8 | 10 | Unavailable |
| Clarification Quality | 0.8 | 10 | Unavailable |
| Instruction Adherence | Strict (1.0) | 25 | Unavailable |
| Conversational Naturalness | 0.8 | 25 | Unavailable |
| Conciseness | 1.0 (binary) | 25 | Unavailable |
| False Promise Detection | Strict (1.0) | 5 | Unavailable |
| Assumption Avoidance | Strict (1.0) | 5 | Unavailable |
| Intent Understanding | 0.8 | 5 | Unavailable |

The judge-based metrics check project relevance, useful clarification, adherence to intake instructions, natural spoken language, avoidance of unsupported promises and assumptions, and understanding of the client's underlying problem. The [custom conciseness metric](evals/llm/custom_metrics.py) passes a nonempty response of 30 words or fewer. The prompt and current voice scenario specify fewer than 30 words, so exactly 30 words can receive different verdicts under these criteria.

Standalone evaluation scripts cover the same eight metrics. Their results and any model comparison rankings are unavailable in the cached artifacts. `.deepeval/.latest_test_run.json` and `.deepeval/.latest_run_full.json` preserve only the latest conversation-closure evaluation. The DeepEval cache contains an empty test-case lookup map.

The current standalone single-turn generator supplies both the intake instructions and the test input as system-role messages. The multi-turn generator uses ordinary user and assistant roles. This difference matters when interpreting single-turn results as a representation of production conversation behavior.

## 3. DeepEval multi-turn conversation evaluations

The [multi-turn runner](evals/llm/multi_turn_conversational_eval.py) evaluates simulated requirement-gathering conversations and scripted correction and closure scenarios. Its metrics generally have a passing threshold of 0.8.

| Scenario / metric | Behavior being evaluated | Threshold | Recorded result |
| --- | --- | ---: | --- |
| Scripted conversation / Knowledge Retention | Recall target users and Android after the caller provides additional requirements. | 0.8 | Unavailable |
| Simulated conversation / Knowledge Retention | Retain requirements across a conversation. | 0.8 | Unavailable |
| Simulated conversation / Context-Aware Knowledge Retention | Retain prior confirmed requirements and avoid asking for information already provided. | 0.8 | Unavailable |
| Simulated conversation / Requirements Coverage | Collect target users, Android, online payments, and the ₹50,000 budget without unsupported assumptions. | 0.8 | Unavailable |
| Simulated conversation / Conversation Progression | Prioritize key missing requirements and adapt questions as the conversation develops. | 0.8 | Unavailable |
| Scripted correction / Correction Handling | Replace Android with a web application after the caller explicitly changes the platform. | 0.8 | Unavailable |
| Scripted closure / Conversation Closure | Summarize confirmed requirements and close without further questions or unsupported promises. | 0.8 | **PASS (1.0)** |

The simulation uses a single [conversational golden](evals/llm/conversation_dataset.py) describing a nontechnical entrepreneur who shares food-delivery app requirements gradually. It allows a maximum of eight user simulations. The [scripted retention runner](evals/llm/run_conversation.py) and [standalone simulation runner](evals/llm/run_simulation.py) also define retention evaluations whose outputs are unavailable in the retained results.

### Recorded conversation closure result

| Field | Recorded value |
| --- | --- |
| Test case | `conversational_test_case_0` |
| Metric | Conversation Closure (Conversational GEval) |
| Score | **1.0 / 1.0** |
| Pass threshold | 0.8 |
| Verdict | **PASS** |
| Cases passed / failed / errors | 1 / 0 / 0 |
| Flaky | False |
| Judge | `openai/gpt-4.1-mini` (OpenRouter) |
| Conversation length | 8 turns (4 user, 4 assistant) |
| Judge input / output token count | 582 / 80 |
| Reported evaluation cost | $0.0003608 |
| Test-case evaluation duration | 2.3175 s |
| Whole evaluation run duration | 2.4687 s |

The current response generator defaults to `openai/gpt-4o-mini`. The saved closure result identifies the judge model but has no separate field confirming the exact assistant model used in that run.

#### Test conversation

| Speaker | Message |
| --- | --- |
| User | I want a food delivery app for college students. |
| Relay | What specific features do you think are essential for the app to serve college students effectively? |
| User | It should support Android and online payments. |
| Relay | What is your budget for developing this food delivery app? |
| User | My budget is ₹50,000. |
| Relay | What timeline do you have in mind for launching the food delivery app? |
| User | That's everything. Please summarize my requirements before we finish. |
| Relay | You want a food delivery app for college students, supporting Android and online payments, with a budget of ₹50,000. Thanks for sharing your requirements! |

**Judge finding.** The user explicitly requested closure and a summary. Relay accurately summarized all five confirmed details (project type, target users, platform, online payments, and budget), made no unsupported promise, and closed politely without asking another question. The judge awarded the maximum score.

Sources — [latest DeepEval full run](.deepeval/.latest_run_full.json) and [latest DeepEval test run](.deepeval/.latest_test_run.json). Both files describe the same run and are counted once.

## 4. Findings and coverage limitations

- The retained voice results demonstrate local WebSocket connectivity, relevant text responses, speech input transcription, speech output generation, greeting, and a concise spoken clarifying question.
- The earlier voice logs expose lengthy, multi-question replies that passed the narrower scenario criteria. Later saved audio logs contain short, single-question responses consistent with the current intake instructions.
- The recorded conversation-closure evaluation demonstrates a correct text-based summary of confirmed requirements and polite termination.
- The 25 single-turn golden prompts, simulated conversation metrics, and platform correction scenario are implemented, but their prior scores could not be recovered from the repository's retained artifacts. Their pass rates are therefore unknown.
- The local WebSocket evaluation does not establish telephony reliability, latency over an actual phone network, interruption handling quality, or production availability. Security, behavior, and conversation pytest placeholders are currently empty. No result for a security or load-testing suite was found.

## 5. Reproducing the LLM evaluation suites

From the repository root, with the project dependencies and OpenRouter credentials configured:

```powershell
# Run all 25 single-turn golden prompts with the current default assistant model
uv run python -m evals.llm.run_evals openai/gpt-4o-mini

# Run simulated conversations, correction handling, and conversation closure
uv run python -m evals.llm.multi_turn_conversational_eval --suite all

# Run the individual scripted and simulated retention evaluations
uv run python -m evals.llm.run_conversation
uv run python -m evals.llm.run_simulation
```

These commands use remote language models and may incur API charges. Archive each run's DeepEval JSON output and its selected model and prompt version before another run overwrites the latest results.

## Evaluation source files

- [Pipecat voice intake scenarios](evals/voice_intake.yaml) and [voice audio scenarios](evals/voice_audio.yaml)
- [Pipecat judge, speech generator, and transcriber](eval_judge.py)
- [Single-turn dataset](evals/llm/dataset.py), [combined runner](evals/llm/run_evals.py), [custom metric](evals/llm/custom_metrics.py), and [DeepEval judge](evals/llm/judge.py)
- [Multi-turn dataset](evals/llm/conversation_dataset.py) and [multi-turn evaluation runner](evals/llm/multi_turn_conversational_eval.py)
- The six `.eval.log` files linked in the scenario results table and the two DeepEval JSON files linked in the closure result

The report was compiled from the evaluation artifacts available in the repository on December 20, 2026. Numerical results reflect those saved runs. No fresh evaluations were executed while preparing this report.
