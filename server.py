import os

from dotenv import load_dotenv
from fastapi import FastAPI, Request, WebSocket, HTTPException
from fastapi.responses import Response
from twilio.twiml.voice_response import VoiceResponse
from twilio.request_validator import RequestValidator

from pipecat.runner.utils import parse_telephony_websocket
from pipecat.serializers.twilio import TwilioFrameSerializer
from pipecat.transports.websocket.fastapi import (
    FastAPIWebsocketTransport,
    FastAPIWebsocketParams
)

from bot import run_agent

load_dotenv()

app = FastAPI()

PUBLIC_URL = os.environ["PUBLIC_URL"].rstrip("/")
WS_URL = PUBLIC_URL.replace("https://", "wss://")

validator = RequestValidator(
    os.environ["TWILIO_AUTH_TOKEN"]
)


@app.post("/incoming-call")
async def incoming_call(request: Request):
    form = await request.form()
    signature = request.headers.get("X-Twilio-Signature", "")

    if not validator.validate(
        f"{PUBLIC_URL}/incoming-call",
        form,
        signature
    ):
        raise HTTPException(status_code=403)

    response = VoiceResponse()
    connect = response.connect()
    connect.stream(url=f"{WS_URL}/media-stream")

    return Response(
        content=str(response),
        media_type="application/xml"
    )


@app.websocket("/media-stream")
async def media_stream(websocket: WebSocket):
    signature = websocket.headers.get(
        "X-Twilio-Signature", ""
    )

    valid = validator.validate(
        f"{WS_URL}/media-stream",
        {},
        signature
    )

    if not valid:
        await websocket.close(code=1008)
        return

    await websocket.accept()

    transport_type, call_data = await parse_telephony_websocket(
        websocket
    )

    if transport_type != "twilio":
        await websocket.close(code=1008)
        return

    serializer = TwilioFrameSerializer(
        stream_sid=call_data.stream_id,
        call_sid=call_data.call_id,
        account_sid=os.environ["TWILIO_ACCOUNT_SID"],
        auth_token=os.environ["TWILIO_AUTH_TOKEN"]
    )

    transport = FastAPIWebsocketTransport(
        websocket=websocket,
        params=FastAPIWebsocketParams(
            audio_in_enabled=True,
            audio_out_enabled=True,
            # Twilio plays 8 kHz. Without this, every chunk is resampled twice.
            audio_out_sample_rate=8000,
            add_wav_header=False,
            serializer=serializer
        )
    )

    transcript = await run_agent(transport)

    call_data = {
        "call_id": call_data.call_id,
        "transcript": transcript
    }

    print(call_data)