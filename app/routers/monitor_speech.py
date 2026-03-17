"""Mode B — Realtime Speech Model WebSocket route."""

from __future__ import annotations

import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.models.schemas import (
    ComplianceAlert,
    ComplianceClear,
    ErrorMessage,
    KeywordHint,
    StatusMessage,
    TranscriptCompleted,
    TranscriptDelta,
)
from app.services.compliance import ComplianceEngine
from app.services.openai_speech_session import RealtimeSpeechSession

logger = logging.getLogger(__name__)
router = APIRouter()

WATCHED_KEYWORDS = ["國泰金控"]


@router.websocket("/ws/monitor/speech")
async def ws_monitor_speech(ws: WebSocket) -> None:
    await ws.accept()
    compliance = ComplianceEngine()
    session: RealtimeSpeechSession | None = None

    async def send_json(data: dict | object) -> None:
        try:
            if hasattr(data, "model_dump"):
                await ws.send_json(data.model_dump())
            else:
                await ws.send_json(data)
        except Exception:
            pass

    async def on_delta(text: str) -> None:
        await send_json(TranscriptDelta(text=text, mode="speech"))

    async def on_completed(transcript: str) -> None:
        await send_json(TranscriptCompleted(text=transcript, mode="speech"))

        # Keyword detection (instant, no API call)
        matched = [kw for kw in WATCHED_KEYWORDS if kw in transcript]
        if matched:
            await send_json(
                KeywordHint(mode="speech", transcript=transcript, keywords=matched)
            )

        await send_json(StatusMessage(state="processing", mode="speech"))

        result = await compliance.check(transcript)

        if result.clean:
            await send_json(
                ComplianceClear(transcript=transcript, mode="speech")
            )
        else:
            await send_json(
                ComplianceAlert(
                    mode="speech",
                    transcript=transcript,
                    violations=result.violations,
                )
            )
        await send_json(StatusMessage(state="listening", mode="speech"))

    async def on_error(code: str, message: str) -> None:
        await send_json(ErrorMessage(code=code, message=message))

    try:
        while True:
            raw = await ws.receive()

            # Binary frame → audio
            if "bytes" in raw and raw["bytes"]:
                if session:
                    await session.send_audio(raw["bytes"])
                continue

            # Text frame → JSON command
            if "text" in raw and raw["text"]:
                try:
                    msg = json.loads(raw["text"])
                except json.JSONDecodeError:
                    continue

                msg_type = msg.get("type", "")

                if msg_type == "start_session":
                    if session:
                        await session.close()
                    session = RealtimeSpeechSession(
                        on_delta=on_delta,
                        on_completed=on_completed,
                        on_error=on_error,
                    )
                    await session.connect()
                    await send_json(
                        StatusMessage(state="listening", mode="speech")
                    )

                elif msg_type == "stop_session":
                    if session:
                        await session.close()
                        session = None
                    await send_json(
                        StatusMessage(state="idle", mode="speech")
                    )

    except WebSocketDisconnect:
        logger.info("Speech client disconnected")
    except Exception:
        logger.exception("Speech WebSocket error")
    finally:
        if session:
            await session.close()
