from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    openai_api_key: str = ""

    # Models
    compliance_model: str = "gpt-4o"
    transcription_model: str = "gpt-4o-transcribe"
    speech_model: str = "gpt-4o-realtime-preview"

    # Tuning
    transcription_language: str = "zh"
    context_turns: int = 5
    vad_silence_ms: int = 700
    max_reconnect_attempts: int = 3

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
