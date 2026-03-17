"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.routers import monitor_speech, monitor_stt

app = FastAPI(title="Real-Time Marketing Compliance Monitor")

app.include_router(monitor_stt.router)
app.include_router(monitor_speech.router)

app.mount("/", StaticFiles(directory="static", html=True), name="static")
