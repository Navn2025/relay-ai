from pipecat.audio.turn.smart_turn.base_smart_turn import SmartTurnParams
from pipecat.audio.turn.smart_turn.local_smart_turn_v3 import LocalSmartTurnAnalyzerV3
from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineWorker
from pipecat.workers.runner import WorkerRunner
from pipecat.transports.websocket.fastapi import FastAPIWebsocketParams
from pipecat.frames.frames import TTSSpeakFrame
from pipecat.evals.transport import EvalTransportParams
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import (
    LLMContextAggregatorPair,
    LLMUserAggregatorParams
)
from pipecat.runner.types import RunnerArguments
from pipecat.runner.utils import create_transport
from pipecat.transports.base_transport import TransportParams
from pipecat.observers.user_bot_latency_observer import UserBotLatencyObserver
from pipecat.pipeline.worker import PipelineParams
from pipecat.turns.user_stop import TurnAnalyzerUserTurnStopStrategy
from pipecat.turns.user_turn_strategies import UserTurnStrategies
from observers.usage_observer import UsageObserver
from services import create_services, LLM_RATES, TTS_CHARACTER_RATE
from memory.stm_processor import STMProcessor
from reply_reminder import ReplyReminder
# When the turn model thinks the caller isn't finished, reply after this much
# silence anyway. Pipecat's default is 3 seconds. Lower is faster, but cuts in
# on callers who pause to think.
TURN_SILENCE_SECS = 1.0


import os

ENABLE_STM = os.getenv("ENABLE_STM", "true").lower() == "true"

STM_TOKEN_BUDGET = int(
    os.getenv("STM_TOKEN_BUDGET", "1000")
)

def create_turn_strategies(silence_secs=TURN_SILENCE_SECS):
    return UserTurnStrategies(
        stop=[
            TurnAnalyzerUserTurnStopStrategy(
                turn_analyzer=LocalSmartTurnAnalyzerV3(
                    params=SmartTurnParams(stop_secs=silence_secs)
                )
            )
        ]
    )


async def run_agent(transport):
    usage_observer = UsageObserver()
    stt,llm,tts=create_services()
    context=LLMContext()
    user_aggregator,assistant_aggregator=LLMContextAggregatorPair(
        context,
        user_params=LLMUserAggregatorParams(
            vad_analyzer=SileroVADAnalyzer(),
            user_turn_strategies=create_turn_strategies()
        )
    )
    reply_reminder = ReplyReminder()
    stm_processor = STMProcessor(
        token_budget=STM_TOKEN_BUDGET
    )

    pipeline = Pipeline([
        transport.input(),
        stt,
        user_aggregator,
        *([stm_processor] if ENABLE_STM else []),
        reply_reminder,
        llm,
        tts,
        transport.output(),
        assistant_aggregator
    ])
    latency_observer=UserBotLatencyObserver()

    @latency_observer.event_handler("on_latency_measured")
    async def on_latency_measured(observer,latency):
        print(f"Response Latency :{latency*1000:.2f} ms")

    @latency_observer.event_handler("on_latency_breakdown")
    async def on_latency_breakdown(observer,breakdown):
        print("Latency Breakdown:")

        for line in breakdown.turn_contribution_lines():
            print(line)
        
    worker = PipelineWorker(
        pipeline=pipeline,
        params=PipelineParams(
            enable_metrics=True,
            enable_usage_metrics=True
        ),
        observers=[
            latency_observer,
            usage_observer
            ]
    )
    runner=WorkerRunner(handle_sigint=False)

    @transport.event_handler("on_client_connected")
    async def on_connected(transport,client):
        print("Client Connected")

        await worker.queue_frame(
            TTSSpeakFrame(
                "Hi there, I'm Relay, an AI assistant for new projects. "
                "So, what's on your mind?"
            )
        )

    @transport.event_handler("on_client_disconnected")
    async def on_disconnected(transport, client):
        print("Call ended")
        await runner.cancel()   

    await runner.add_workers(worker)
    await runner.run()

    usage = usage_observer.summary()

    cost = usage_observer.estimate_cost(
        **LLM_RATES,
        stt_hourly_rate=0.29,
        tts_character_rate=TTS_CHARACTER_RATE
    )

    memory_usage = stm_processor.memory.manager.estimate_cost(
        **LLM_RATES
    )

    memory_cost = memory_usage["total_cost"]

    follow_up_cost = reply_reminder.checker.estimate_cost(**LLM_RATES)

    total = cost["total_cost"] + memory_cost + follow_up_cost

    memory_tokens = (
        memory_usage["input_tokens"]
        + memory_usage["output_tokens"]
    )

    print("\n========== CALL COST REPORT ==========")

    print(f"Conversation LLM Tokens: {usage['total_tokens']}")
    print(f"Conversation Cached Tokens: {usage['cached_tokens']}")

    print(f"Memory LLM Requests: {memory_usage['requests']}")
    print(f"Memory LLM Tokens: {memory_tokens}")
    print(f"Memory Cached Tokens: {memory_usage['cached_tokens']}")

    print(f"STT Duration: {usage['stt_seconds']:.2f}s")
    print(f"TTS Characters: {usage['tts_characters']}")

    service_costs = {
        "STT": cost["stt_cost"],
        "Conversation LLM": cost["llm_cost"],
        "TTS": cost["tts_cost"],
        "Memory LLM": memory_cost,
        "Skipped Question LLM": follow_up_cost
    }

    for service, amount in service_costs.items():

        percentage = amount / total * 100 if total else 0

        print(
            f"{service}: "
            f"${amount:.6f} ({percentage:.2f}%)"
        )

    print(
        f"Combined LLM Tokens: "
        f"{usage['total_tokens'] + memory_tokens}"
    )

    print(f"Total Estimated Cost: ${total:.6f}")
    print("======================================")

    transcript = []

    for message in context.get_messages():
        if not isinstance(message, dict):
            continue

        role = message.get("role")
        content = message.get("content")

        if role in ("user", "assistant") and isinstance(content, str):
            transcript.append({
                "role": role,
                "content": content
            })

    return transcript

async def bot(runner_args: RunnerArguments):
    transport = await create_transport(
        runner_args,
        {
            "webrtc": lambda: TransportParams(
                audio_in_enabled=True,
                audio_out_enabled=True
            ),
            "twilio":lambda:FastAPIWebsocketParams(
                audio_in_enabled=True,
                audio_out_enabled=True,
                # Twilio plays 8 kHz. Without this, every chunk is resampled twice.
                audio_out_sample_rate=8000
            ),
            "eval": lambda: EvalTransportParams(
                audio_in_enabled=True,
                audio_out_enabled=True
            )
        }
    )

    await run_agent(transport)


if __name__=="__main__":
    from pipecat.runner.run import main
    main()