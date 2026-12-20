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

from services import create_services

async def run_agent(transport):
    stt,llm,tts=create_services()
    context=LLMContext()
    user_aggregator,assistant_aggregator=LLMContextAggregatorPair(
        context,
        user_params=LLMUserAggregatorParams(
            vad_analyzer=SileroVADAnalyzer()
        )
    )
    pipeline=Pipeline([
        transport.input(),
        stt,
        user_aggregator,
        llm,
        tts,
        transport.output(),
        assistant_aggregator
    ])

    worker = PipelineWorker(pipeline)
    runner=WorkerRunner(handle_sigint=False)

    @transport.event_handler("on_client_connected")
    async def on_connected(transport,client):
        print("Client Connected")

        await worker.queue_frame(
            TTSSpeakFrame(
                "Hello, I'm Relay, your AI project assistant. "
                "Tell me about your idea."
            )
        )

    @transport.event_handler("on_client_disconnected")
    async def on_disconnected(transport, client):
        print("Call ended")
        await runner.cancel()   

    await runner.add_workers(worker)
    await runner.run()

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
                audio_out_enabled=True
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