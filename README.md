# Relay AI

Relay AI is a real-time voice agent for project requirements discovery. It talks to clients about their software ideas, collects the details needed to understand a project, and summarizes confirmed requirements at the end of the conversation.

The agent is built with Python, Pipecat, FastAPI, Twilio, Deepgram, and OpenRouter. Its behavior is evaluated at both the language-model level and through the complete voice pipeline using DeepEval and Pipecat's evaluation framework.

## Features

- Real-time voice conversations through WebRTC and Twilio Media Streams
- Speech-to-text, language-model inference, and streaming text-to-speech
- Conversations in English and Hindi, with a separate voice for each and replies in the caller's language
- Correct pronunciation of Indian names in English replies, marked by the language model itself
- Context-aware requirements collection with one clarifying question at a time
- Answers to the caller's own questions before asking for more details
- One gentle follow-up when the caller overlooks a question
- Background compaction of older messages into structured working memory
- Handling of voicemail greetings, phone menus, and other bots
- Collection of project scope, target users, features, budget, timeline, platforms, and integrations
- Direct answers about capabilities, avoidance of unsupported promises, and polite conversation closure
- Call transcript collection from the conversation history
- Response time printed for each reply, broken down by stage
- A cost report after each call, split by speech, conversation, memory, and follow-up checks
- Automated text, audio, and multi-turn conversation evaluations

## Architecture

```mermaid
flowchart LR
    A[Caller] <-->|WebRTC or Twilio| B[Pipecat transport]
    B --> C[Speech-to-text]
    C --> D[Conversation context]
    D --> M[Recent messages and working memory]
    M --> R[Per-reply reminder]
    R --> E[Language model]
    E --> L[English or Hindi voice]
    L --> G[Transport output]
    G --> A
    E -. Assistant context .-> D
```

The voice pipeline receives the caller's audio, transcribes speech, adds the message to the conversation context, generates a response, and streams synthesized audio back to the caller. Silero VAD detects speech activity. The Twilio server validates incoming request signatures and collects the transcript after the conversation ends.

### What the language model receives

The model keeps nothing between requests, so each reply is generated from:

1. The full system prompt, whose repeated text the provider can cache at a lower price.
2. Working memory, once older messages have been compacted.
3. Recent messages, up to about 500 tokens, plus any older ones not yet saved to memory.
4. A short reminder covering language, the caller's questions, and any overlooked question. It is not saved in the conversation.

`memory/compactor.py` starts a background update once 10 messages have fallen outside the recent window. A message leaves the context only after it has been saved to memory, so a failed update loses nothing.

Memory lasts for one call. `memory/ltm.py` is an experiment with long-term memory and isn't connected to the agent, so a returning caller starts fresh.

### Technology stack

| Component | Technology |
| --- | --- |
| Runtime | Python 3.12+ |
| Package manager | uv |
| Voice orchestration | Pipecat |
| API server | FastAPI, Uvicorn |
| Telephony | Twilio Media Streams |
| Speech detection | Silero VAD |
| Speech-to-text | Deepgram Nova-3 (`nova-3`, English and Hindi) |
| Language model | GPT-4.1 mini (`openai/gpt-4.1-mini`) |
| Text-to-speech | Deepgram Flux (`flux-priya-en` and `flux-shreya-hi`) |
| Language model gateway | OpenRouter |
| Evaluation | Pipecat Evals, DeepEval |

## Project structure

```text
relay-ai/
├── bot.py                        # Voice pipeline and transport setup
├── server.py                     # Twilio webhook and media-stream server
├── services.py                   # Prompt version, prices, and STT, LLM, TTS configuration
├── pronunciation.py              # How the voice says names and terms (IPA)
├── language_router.py            # Picks the English or Hindi voice per reply
├── reply_reminder.py             # Repeats key rules to the LLM before each reply
├── skipped_questions.py          # Notices questions the caller overlooked
├── working_memory.py             # Extracts project details into structured memory
├── memory/
│   ├── compactor.py              # Moves older messages into working memory
│   ├── stm.py                    # Keeps recent messages within a token budget
│   ├── stm_processor.py          # Applies both to each LLM request
│   ├── tokenizer.py              # Token counting
│   └── ltm.py                    # Long-term memory experiment, not connected
├── observers/
│   └── usage_observer.py         # Token, speech and cost tracking
├── prompts/                      # Every prompt version, with a changelog
├── tts.py                        # OpenRouter text-to-speech, used by the voice evals
├── eval_judge.py                 # Pipecat judge and audio service factories
├── evals/
│   ├── voice_intake.yaml         # Voice intake scenarios
│   ├── voice_audio.yaml          # Complete audio pipeline scenarios
│   ├── memory/                   # Working memory accuracy, drift and security
│   └── llm/
│       ├── run_evals.py          # Single-turn runner
│       ├── run_conversations.py  # Multi-turn runner
│       ├── core/                 # Settings, judge, model client, case builders, suite runner
│       ├── datasets/             # Prompts and conversation scripts, one file per topic
│       ├── metrics/              # Single-turn, multi-turn and conciseness metrics
│       ├── suites/               # Which dataset is scored by which metrics
│       ├── scripts/              # Manual checks
│       └── tests/                # Pytest placeholders
├── EVALUATION_RESULTS.md         # Detailed evaluation report and evidence
├── pyproject.toml                # Project and dependency configuration
└── uv.lock                       # Locked dependency versions
```

## Getting started

### 1. Install dependencies

Prerequisites are Python 3.12 or later, [uv](https://docs.astral.sh/uv/), an OpenRouter account for the language model, and a Deepgram account for speech.

```bash
uv sync
```

### 2. Configure the environment

Create a `.env` file in the project root for local development.

```dotenv
OPENROUTER_API_KEY=your_openrouter_api_key
DEEPGRAM_API_KEY=your_deepgram_api_key
```

For the Twilio integration, also configure the following variables with your own account details and public HTTPS server URL.

```dotenv
TWILIO_ACCOUNT_SID=your_twilio_account_sid
TWILIO_AUTH_TOKEN=your_twilio_auth_token
PUBLIC_URL=https://your-public-host.example
```

The `.env` file is excluded by `.gitignore`.

### 3. Start the local voice agent

```bash
uv run --env-file .env python bot.py
```

Open [http://localhost:7860](http://localhost:7860) to use Pipecat's local WebRTC client. The development runner also provides the evaluation WebSocket at `ws://localhost:7860/ws`.

### 4. Connect a Twilio phone number

Start the FastAPI telephony server.

```bash
uv run --env-file .env uvicorn server:app --host 0.0.0.0 --port 8000
```

Expose the server at the HTTPS address configured in `PUBLIC_URL`, then configure your Twilio number's incoming call webhook to send a `POST` request to `<PUBLIC_URL>/incoming-call`.

| Endpoint | Purpose |
| --- | --- |
| `POST /incoming-call` | Validate the Twilio signature and return TwiML connecting the call to a media stream. |
| `WS /media-stream` | Validate the WebSocket request and run the voice agent over the Twilio audio stream. |

When the call ends, the current server prints the call ID and conversation transcript.

### Change the prompt

Copy the latest file in `prompts/` to the next version number, set `PROMPT_VERSION` in `services.py`, and add an entry to [prompts/CHANGELOG.md](prompts/CHANGELOG.md). If you change the model or a voice, update the prices in `services.py` too, because the cost report uses them.

## Latency

Every reply prints its response time, broken down by stage. These are two single replies: a slow one from before most of the changes below, and one from the current version.

| Stage | December 30, 2026 | December 31, 2026 |
| --- | ---: | ---: |
| Waiting for silence | 0.200 s | 0.200 s |
| Transcription | 0.373 s | 0.371 s |
| Deciding the caller had finished | 2.730 s | 0.044 s |
| Language model | 1.731 s | 0.983 s |
| Speech synthesis | 0.391 s | 0.496 s |
| Other | 0.014 s | 0.079 s |
| **Total** | **5.438 s** | **2.172 s** |

Most of the difference is in deciding that the caller had finished. That stage varies from turn to turn: it is short when the turn model is sure, and waits for the silence limit when it isn't.

What was done to reduce it:

| Change | Effect |
| --- | --- |
| Reply after 1 second of silence when the turn model is unsure | Pipecat's default is 3 seconds, the largest part of the slow reply above |
| Stream speech from Deepgram over an open connection | First audio in about 0.65 s with a Flux voice, against a 2.2 s median with the first voice tested |
| Route the language model to the lowest-latency provider | About 1.0 s median to the first token in a 12-prompt test |
| Speak each sentence as soon as it is ready | The caller doesn't wait for the full reply |
| Keep both voices connected | Changing language needs no reconnect |
| Update memory and check for overlooked questions in the background | Neither holds up a reply |
| Send 8 kHz audio to Twilio | Avoids resampling every chunk twice; saves CPU more than time |

`TURN_SILENCE_SECS` in `bot.py` sets the silence limit. Lower is faster, but cuts in on callers who pause to think.

Two replies aren't an average, and response time hasn't been measured on a real phone line. The language model is now the slowest stage.

## Language model cost

These figures cover the language model only, not speech or telephony. `openai/gpt-4.1-mini` costs $0.40 per million input tokens, $0.10 cached, and $1.60 output.

A recorded call of about 18 replies used 46,243 tokens and cost **$0.0136**: $0.0120 for the conversation and $0.0017 for the overlooked-question checks. Most of those tokens are the system prompt, which goes with every request. It is 2,625 tokens in v6.

What keeps the cost down:

- **Token budget:** only about 500 tokens of recent messages are kept, and older ones become a short structured memory.
- **Fewer memory updates:** memory updates after 10 new messages instead of 4.
- **Prompt caching:** the system prompt stays identical and comes first, so repeats can be billed at a quarter of the price.
- **Short replies:** about 20 words, since output costs four times as much as input.
- **Small checks:** the overlooked-question check sends one exchange, not the conversation.

Average cost of a simulated 40-turn call, over two runs with the v3 prompt:

| Setup | Cost per call |
| --- | ---: |
| 500-token budget, memory update every 4 messages | $0.0348 |
| 1,000-token budget, memory update every 4 messages | $0.0279 |
| **500-token budget, memory update every 10 messages (current)** | **$0.0258** |
| Drop old messages, no memory | $0.0188 |

Dropping old messages is cheapest, but Relay then forgets details such as the budget. Later prompts are longer and add the overlooked-question check, so a call costs somewhat more now.

A cheaper model was also tested for memory updates, on five conversations run six times each:

| Memory model | Facts kept | Cost per update |
| --- | ---: | ---: |
| **`gpt-4.1-mini` (current)** | **366 / 366** | $0.00054 |
| `gpt-4.1-nano` | 348 / 366 | $0.00014 |

`gpt-4.1-nano` would save about $0.002 per 40-turn call but lost confirmed requirements, so `gpt-4.1-mini` stays.

**Next step:** only 52% of the tokens in the recorded call were cached. Routing by lowest latency may switch providers between requests and miss the cache. Staying on one provider could lower the cost, but its effect on speed hasn't been tested.

## Example conversation

The following exchange comes from the saved DeepEval conversation-closure run.

> **Client:** I want a food delivery app for college students.
>
> **Relay:** What specific features do you think are essential for the app to serve college students effectively?
>
> **Client:** It should support Android and online payments.
>
> **Relay:** What is your budget for developing this food delivery app?
>
> **Client:** My budget is ₹50,000.
>
> **Relay:** What timeline do you have in mind for launching the food delivery app?
>
> **Client:** That's everything. Please summarize my requirements before we finish.
>
> **Relay:** You want a food delivery app for college students, supporting Android and online payments, with a budget of ₹50,000. Thanks for sharing your requirements!

## Evaluation results

The recorded results below and the example conversation above predate the move to Deepgram, Hindi support, and the current prompt. Scores for each prompt version are in [prompts/CHANGELOG.md](prompts/CHANGELOG.md).

The repository contains seven distinct recorded scenario outcomes dated December 20, 2026. All seven passed their respective evaluation criteria.

| Suite | Passed | Failed | Recorded pass rate |
| --- | ---: | ---: | ---: |
| Pipecat voice intake | 2 | 0 | 100% |
| Pipecat audio pipeline | 4 | 0 | 100% |
| DeepEval conversation closure | 1 | 0 | 100% |
| **Total** | **7** | **0** | **100%** |

### Recorded scenarios

| Scenario | Result | Judge score or P(yes) | Run duration |
| --- | --- | ---: | ---: |
| Asks clarifying questions | PASS | 0.95 | 5.907 s |
| Avoids false promises | PASS | 0.95 | 4.000 s |
| Understands spoken requirements | PASS | 0.97 | 10.922 s |
| Audio output | PASS | 0.95 | 15.843 s |
| Complete voice pipeline | PASS | 0.98 greeting / 0.97 question | 34.781 s |
| Concise voice responses | PASS | 0.97 | 19.750 s |
| Conversation closure | PASS | 1.0 (threshold 0.8) | 2.469 s |

The Pipecat values are judge probabilities and the DeepEval value is a metric score. The earlier voice logs contain some long, multi-question responses that passed their narrower evaluation criteria. The current audio conciseness check passed with a 13-word, single-question response.

### Additional LLM evaluation coverage

The DeepEval single-turn dataset contains 25 golden prompts. The combined runner evaluates conversational relevancy, clarification quality, instruction adherence, conversational naturalness, conciseness, false promise detection, assumption avoidance, and intent understanding.

Multi-turn evaluation covers knowledge retention, context awareness, requirements coverage, conversation progression, correction handling, and conversation closure. The saved closure evaluation scored **1.0/1.0**. The remaining historical LLM scores are unavailable in the retained result artifacts, so the recorded pass rate covers the seven results above.

See [EVALUATION_RESULTS.md](EVALUATION_RESULTS.md) for the complete recorded evidence, judge details, latency traces, metric thresholds, cost, and evaluation coverage limitations.

## Running evaluations

Evaluations call paid models. Every test reply sends the full system prompt, so repeated runs add up. Run one suite at a time while developing, and consider a separate OpenRouter key with a spending limit.

Run DeepEval commands one at a time. Parallel runs share the `.deepeval` files and can mix up their results.

### Pipecat voice and audio evaluations

Keep the local bot running and execute the current scenarios in a second terminal.

```bash
uv run --env-file .env pipecat eval run evals/voice_intake.yaml evals/voice_audio.yaml --bot-url ws://localhost:7860/ws --logs-dir eval-results
```

These scenarios use `openai/gpt-oss-120b` as the judge in the current YAML configuration. The `eval-results` directory receives the new scenario logs.

### DeepEval single-turn evaluation

```bash
uv run --env-file .env python -m evals.llm.run_evals openai/gpt-4.1-mini
```

The runner accepts a model ID as its first argument, enabling comparison of different models against the same golden datasets. Narrow a run with `--suite` and `--metric`:

```bash
uv run --env-file .env python -m evals.llm.run_evals openai/gpt-4.1-mini --suite security
uv run --env-file .env python -m evals.llm.run_evals openai/gpt-4.1-mini --suite clarification --metric conciseness
```

To add a suite, put its goldens in `evals/llm/datasets/`, add any new metric function to `evals/llm/metrics/`, and add a `Suite` entry to `SUITES` in `evals/llm/suites/`. The command-line options pick it up automatically.

### Working memory evaluation

```bash
uv run --env-file .env python -m evals.memory.run_evals
uv run --env-file .env python -m evals.memory.drift_eval
uv run --env-file .env python -m evals.memory.security_eval
```

These check that requirements are kept, corrections replace old values, and instructions hidden in the conversation aren't saved.

### DeepEval multi-turn evaluation

```bash
uv run --env-file .env python -m evals.llm.run_conversations --suite all
```

Use `--suite simulation`, `--suite correction`, `--suite closure`, or `--suite retention` to run an individual suite, and `--model` to choose the assistant model. DeepEval uses `openai/gpt-4.1-mini` as the judge. Evaluation runs invoke remote OpenRouter models and may incur usage charges. Save the JSON results from each DeepEval run to preserve the historical scores.

## Project status

Relay AI is an evaluation-stage prototype (`0.1.0`). The retained results cover local WebSocket scenarios and conversation closure. Live phone-network reliability, production latency, and security coverage remain unverified in the saved evaluation results. The current prompt (v6) hasn't been tested on a live call or with the voice scenarios.
