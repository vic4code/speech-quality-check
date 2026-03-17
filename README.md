# Real-Time Marketing Compliance Monitor

Real-time voice monitoring system that checks marketing speech for compliance violations using OpenAI's Realtime API and STT.

## Architecture

- **FastAPI** backend with WebSocket endpoints
- **OpenAI Realtime API** (`gpt-4o-realtime-preview`) for live speech monitoring
- **OpenAI STT** (`gpt-4o-transcribe`) for transcription-based monitoring
- **GPT-4o** for compliance analysis
- Browser-based frontend with audio capture

## Quick Start

```bash
# Install dependencies
uv sync

# Configure environment
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# Run
uv run uvicorn app.main:app --reload
```

Open http://localhost:8000 in your browser.

## Project Structure

```
app/
├── main.py                       # FastAPI entry point
├── config.py                     # Settings (from .env)
├── models/schemas.py             # Pydantic models
├── routers/
│   ├── monitor_speech.py         # WebSocket: Realtime API mode
│   └── monitor_stt.py            # WebSocket: STT mode
└── services/
    ├── compliance.py             # Compliance check logic
    ├── openai_speech_session.py  # Realtime API session
    └── openai_stt_session.py     # STT session
static/
├── index.html
├── css/style.css
└── js/
    ├── monitor.js
    ├── compare.js
    └── pcm-processor.js
```

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `OPENAI_API_KEY` | (required) | OpenAI API key |
| `COMPLIANCE_MODEL` | `gpt-4o` | Model for compliance analysis |
| `TRANSCRIPTION_MODEL` | `gpt-4o-transcribe` | STT model |
| `SPEECH_MODEL` | `gpt-4o-realtime-preview` | Realtime API model |
| `CONTEXT_TURNS` | `5` | Conversation turns to keep for context |
| `VAD_SILENCE_MS` | `700` | VAD silence threshold (ms) |
| `MAX_RECONNECT_ATTEMPTS` | `3` | Max WebSocket reconnect attempts |
｀