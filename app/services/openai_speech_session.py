"""Mode B — OpenAI Realtime Speech Model session with input audio transcription."""

from __future__ import annotations

import asyncio
import base64
import json
import logging
from typing import Any, Callable, Coroutine

import websockets
from websockets.asyncio.client import ClientConnection

from app.config import settings

logger = logging.getLogger(__name__)

OnDelta = Callable[[str], Coroutine[Any, Any, None]]
OnCompleted = Callable[[str], Coroutine[Any, Any, None]]
OnError = Callable[[str, str], Coroutine[Any, Any, None]]


class RealtimeSpeechSession:
    """Manages a Realtime speech model session with input audio transcription."""

    def __init__(
        self,
        on_delta: OnDelta,
        on_completed: OnCompleted,
        on_error: OnError,
    ) -> None:
        self._on_delta = on_delta
        self._on_completed = on_completed
        self._on_error = on_error
        self._ws: ClientConnection | None = None
        self._listen_task: asyncio.Task[None] | None = None
        self._closed = False

    async def connect(self) -> None:
        url = f"wss://api.openai.com/v1/realtime?model={settings.speech_model}"
        headers = {
            "Authorization": f"Bearer {settings.openai_api_key}",
            "OpenAI-Beta": "realtime=v1",
        }
        try:
            self._ws = await websockets.connect(
                url,
                additional_headers=headers,
                max_size=2**24,
            )
        except Exception as exc:
            await self._on_error("OPENAI_CONNECTION_FAILED", str(exc))
            return

        session_update = {
            "type": "session.update",
            "session": {
                "modalities": ["text"],
                "instructions": "Respond with only 'ok'.",
                "turn_detection": {
                    "type": "server_vad",
                    "threshold": 0.5,
                    "prefix_padding_ms": 300,
                    "silence_duration_ms": settings.vad_silence_ms,
                },
                "input_audio_transcription": {
                    "model": settings.transcription_model,
                    "language": settings.transcription_language,
                },
                "input_audio_format": "pcm16",
                "input_audio_noise_reduction": {"type": "near_field"},
            },
        }
        await self._ws.send(json.dumps(session_update))
        self._listen_task = asyncio.create_task(self._listen())

    async def send_audio(self, pcm16_bytes: bytes) -> None:
        if self._ws is None or self._closed:
            return
        audio_b64 = base64.b64encode(pcm16_bytes).decode("ascii")
        msg = {"type": "input_audio_buffer.append", "audio": audio_b64}
        try:
            await self._ws.send(json.dumps(msg))
        except Exception:
            logger.warning("Failed to send audio to OpenAI Speech session")

    async def close(self) -> None:
        self._closed = True
        if self._listen_task:
            self._listen_task.cancel()
            try:
                await self._listen_task
            except asyncio.CancelledError:
                pass
        if self._ws:
            await self._ws.close()
            self._ws = None

    async def _listen(self) -> None:
        assert self._ws is not None
        try:
            async for raw in self._ws:
                if self._closed:
                    break
                try:
                    msg = json.loads(raw)
                except json.JSONDecodeError:
                    continue

                msg_type = msg.get("type", "")

                # Input audio transcription (what the user actually said)
                if msg_type == "conversation.item.input_audio_transcription.delta":
                    delta = msg.get("delta", "")
                    if delta:
                        await self._on_delta(delta)

                elif msg_type == "conversation.item.input_audio_transcription.completed":
                    transcript = msg.get("transcript", "")
                    if transcript:
                        await self._on_completed(transcript)

                elif msg_type == "error":
                    error = msg.get("error", {})
                    code = error.get("code", "UNKNOWN")
                    # Ignore conflicts from the model's automatic responses
                    if code == "conversation_already_has_active_response":
                        logger.debug("Ignoring active response conflict")
                        continue
                    await self._on_error(
                        code,
                        error.get("message", "Unknown error"),
                    )

        except websockets.ConnectionClosed:
            if not self._closed:
                await self._on_error(
                    "OPENAI_CONNECTION_CLOSED",
                    "OpenAI Realtime Speech connection closed unexpectedly",
                )
        except asyncio.CancelledError:
            pass
        except Exception as exc:
            logger.exception("Speech listen loop error")
            if not self._closed:
                await self._on_error("SPEECH_LISTEN_ERROR", str(exc))
