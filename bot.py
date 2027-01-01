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
from memory.projects import create_greeting
from memory.stm_processor import STMProcessor, text_messages
from reply_reminder import ReplyReminder
from memory.client_identity import ClientIdentityManager
import asyncio

from memory.graph_manager import GraphMemoryManager
from memory.neo4j_connection import create_graph
# When the turn model thinks the caller isn't finished, reply after this much
# silence anyway. Pipecat's default is 3 seconds. Lower is faster, but cuts in
# on callers who pause to think.
TURN_SILENCE_SECS = 1.0

import os
from collections import Counter
from uuid import uuid4

ENABLE_GRAPH_DEMO = (
    os.getenv("ENABLE_GRAPH_DEMO", "false").lower() == "true"
)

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


async def save_projects(
    projects,
    messages,
    *,
    graph_manager=None,
    client_id=None,
    call_id=None
):
    """Finish the memory of each project in the call, and save each separately."""

    for number, project in enumerate(projects):

        transcript = text_messages(project.messages(messages))

        if not any(message["role"] == "user" for message in transcript):
            continue

        try:

            final_memory = await project.memory.finalize(transcript)

            # Nothing was said about a project, such as only a greeting.
            if final_memory is None or not any(
                final_memory.model_dump().values()
            ):
                continue

            print("\n========== FINAL MEMORY ==========")
            print(final_memory.model_dump_json(indent=2))

            if graph_manager is not None:

                # Each needs its own call ID, as the graph ties a call to one
                # project.
                result = await asyncio.to_thread(
                    graph_manager.save_final_memory,
                    client_id,
                    project.id,
                    call_id if number == 0 else str(uuid4()),
                    final_memory
                )

                print("Neo4j saved:", result)

        except Exception as error:

            print("Final memory processing failed:", error)


async def run_agent(
    transport,
    saved_projects=(),
    *,
    graph_manager=None,
    client_id=None,
    call_id=None
):
    """saved_projects are (id, WorkingMemory), the latest first."""

    if graph_manager is not None:
        if not all([client_id, call_id]):
            raise ValueError("Client and call IDs are required")

    if saved_projects and not ENABLE_STM:
        raise ValueError("Resuming a project requires STM")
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
    stm_processor = STMProcessor(
        token_budget=STM_TOKEN_BUDGET,
        saved_projects=saved_projects
    )

    reply_reminder = ReplyReminder(
        project_id_getter=(
            lambda: (
                None
                if stm_processor.routing_failed
                else stm_processor.current.id
            )
        ) if ENABLE_STM else None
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
                create_greeting([memory for _, memory in saved_projects])
            )
        )

    @transport.event_handler("on_client_disconnected")
    async def on_disconnected(transport, client):
        print("Call ended")
        await runner.cancel()   

    await runner.add_workers(worker)
    await runner.run()

    messages = context.get_messages()
    transcript = text_messages(messages)

    if ENABLE_STM or graph_manager is not None:

        await stm_processor.finish(messages)

        await save_projects(
            stm_processor.call_projects(),
            messages,
            graph_manager=graph_manager,
            client_id=client_id,
            call_id=call_id
        )

    usage = usage_observer.summary()

    cost = usage_observer.estimate_cost(
        **LLM_RATES,
        stt_hourly_rate=0.29,
        tts_character_rate=TTS_CHARACTER_RATE
    )

    memory_usage = Counter()

    for project in stm_processor.call_projects():
        memory_usage.update(project.memory.manager.estimate_cost(**LLM_RATES))

    memory_cost = memory_usage["total_cost"]

    follow_up_cost = reply_reminder.checker.estimate_cost(**LLM_RATES)

    project_check_cost = stm_processor.router.cost

    total = (
        cost["total_cost"] + memory_cost + follow_up_cost + project_check_cost
    )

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
        "Skipped Question LLM": follow_up_cost,
        "Project Check": project_check_cost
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

    return transcript

async def run_client_agent(
    transport,
    *,
    issuer: str,
    subject: str,
    call_id=None
):
    """
    Run a voice session for an identity already verified
    by the application.
    """

    graph = await asyncio.to_thread(create_graph)

    try:

        identity_manager = ClientIdentityManager(graph)

        client_id = await asyncio.to_thread(
            identity_manager.resolve,
            issuer,
            subject
        )

        graph_manager = GraphMemoryManager(graph)

        saved_projects = await asyncio.to_thread(
            graph_manager.list_projects,
            client_id
        )

        print(f"Client ID: {client_id}")
        print(f"Saved projects: {len(saved_projects)}")

        return await run_agent(
            transport,
            saved_projects=saved_projects,
            graph_manager=graph_manager,
            client_id=client_id,
            call_id=call_id or str(uuid4())
        )

    finally:

        await asyncio.to_thread(graph.close)


async def bot(runner_args: RunnerArguments):

    transport = await create_transport(
        runner_args,
        {
            "webrtc": lambda: TransportParams(
                audio_in_enabled=True,
                audio_out_enabled=True
            ),
            "twilio": lambda: FastAPIWebsocketParams(
                audio_in_enabled=True,
                audio_out_enabled=True,
                audio_out_sample_rate=8000
            ),
            "eval": lambda: EvalTransportParams(
                audio_in_enabled=True,
                audio_out_enabled=True
            )
        }
    )

    if not ENABLE_GRAPH_DEMO:

        return await run_agent(transport)

    subject = os.environ["RELAY_DEMO_SUBJECT"].strip()

    if not subject:
        raise ValueError("Demo identity is required")

    return await run_client_agent(
        transport,
        issuer="local-demo",
        subject=subject
    )

if __name__=="__main__":
    from pipecat.runner.run import main
    main()