# Relay AI

Relay AI is a real-time voice agent for project requirements discovery. It talks to clients about their software ideas, collects the details needed to understand a project, and summarizes confirmed requirements at the end of the conversation.

The agent is built with Python, Pipecat, FastAPI, Twilio, and OpenRouter. Its behavior is evaluated at both the language-model level and through the complete voice pipeline using DeepEval and Pipecat's evaluation framework.

## Features

- Real-time voice conversations through WebRTC and Twilio Media Streams
- Speech-to-text, language-model inference, and streaming text-to-speech
- Context-aware requirements collection with one clarifying question at a time
- Collection of project scope, target users, features, budget, timeline, platforms, and integrations
- Direct answers about capabilities, avoidance of unsupported promises, and polite conversation closure
- Call transcript collection from the conversation history
- Automated text, audio, and multi-turn conversation evaluations

## Architecture

```mermaid
flowchart LR
    A[Caller] <-->|WebRTC or Twilio| B[Pipecat transport]
    B --> C[Speech-to-text]
    C --> D[Conversation context]
    D --> E[Language model]
    E --> F[Streaming text-to-speech]
    F --> G[Transport output]
    G --> A
    E -. Assistant context .-> D
```

The voice pipeline receives the caller's audio, transcribes speech, adds the message to the conversation context, generates a response, and streams synthesized audio back to the caller. Silero VAD detects speech activity. The Twilio server validates incoming request signatures and collects the transcript after the conversation ends.

### Technology stack

| Component | Technology |
| --- | --- |
| Runtime | Python 3.12+ |
| Package manager | uv |
| Voice orchestration | Pipecat |
| API server | FastAPI, Uvicorn |
| Telephony | Twilio Media Streams |
| Speech detection | Silero VAD |
| Speech-to-text | OpenAI Whisper (`openai/whisper-1`) |
| Language model | GPT-4.1 mini (`openai/gpt-4.1-mini`) |
| Text-to-speech | Microsoft MAI Voice 2.1 Flash (`microsoft/mai-voice-2.1-flash`) |
| Model gateway | OpenRouter |
| Evaluation | Pipecat Evals, DeepEval |

## Project structure

```text
relay-ai/
├── bot.py                        # Voice pipeline and transport setup
├── server.py                     # Twilio webhook and media-stream server
├── services.py                   # Intake prompt and STT, LLM, TTS configuration
├── pronunciation.py              # How the voice says names and terms (IPA)
├── language_router.py            # Picks the English or Hindi voice per reply
├── reply_reminder.py             # Tells the LLM which language to reply in
├── skipped_questions.py          # Notices questions the caller overlooked
├── tts.py                        # Streaming OpenRouter text-to-speech service
├── eval_judge.py                 # Pipecat judge and audio service factories
├── evals/
│   ├── voice_intake.yaml         # Voice intake scenarios
│   ├── voice_audio.yaml          # Complete audio pipeline scenarios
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

Prerequisites are Python 3.12 or later, [uv](https://docs.astral.sh/uv/), and an OpenRouter account with access to the configured models.

```bash
uv sync
```

### 2. Configure the environment

Create a `.env` file in the project root for local development.

```dotenv
OPENROUTER_API_KEY=your_openrouter_api_key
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

### DeepEval multi-turn evaluation

```bash
uv run --env-file .env python -m evals.llm.run_conversations --suite all
```

Use `--suite simulation`, `--suite correction`, `--suite closure`, or `--suite retention` to run an individual suite, and `--model` to choose the assistant model. DeepEval uses `openai/gpt-4.1-mini` as the judge. Evaluation runs invoke remote OpenRouter models and may incur usage charges. Save the JSON results from each DeepEval run to preserve the historical scores.

## Project status

Relay AI is an evaluation-stage prototype (`0.1.0`). The retained results cover local WebSocket scenarios and conversation closure. Live phone-network reliability, production latency, and security coverage remain unverified in the saved evaluation results.
