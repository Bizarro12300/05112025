# core/config.py
"""
Configuration module using pydantic-settings to load environment variables.
"""
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Server
    port: int = Field(default=8000, alias="PORT")
    public_base_url: str = Field(default="http://localhost:8000", alias="PUBLIC_BASE_URL")
    webhook_secret: str = Field(default="changeme", alias="WEBHOOK_SECRET")

    # LLM Configuration
    ollama_base_url: str = Field(default="http://localhost:11434", alias="OLLAMA_BASE_URL")
    ollama_model: str = Field(default="llama3.1:8b", alias="OLLAMA_MODEL")
    max_tokens: int = Field(default=2048, alias="MAX_TOKENS")
    temperature: float = Field(default=0.7, alias="TEMPERATURE")

    # Optional: Alternative LLM providers
    gemini_api_key: Optional[str] = Field(default=None, alias="GEMINI_API_KEY")
    use_gemini: bool = Field(default=False, alias="USE_GEMINI")
    openai_api_key: Optional[str] = Field(default=None, alias="OPENAI_API_KEY")
    use_openai: bool = Field(default=False, alias="USE_OPENAI")

    # Database
    db_url: str = Field(default="sqlite+aiosqlite:///./whatsapp_assistant.db", alias="DB_URL")

    # Baileys Configuration
    baileys_base_url: str = Field(default="http://localhost:3000", alias="BAILEYS_BASE_URL")
    baileys_token: str = Field(default="", alias="BAILEYS_TOKEN")
    baileys_webhook_path: str = Field(default="/baileys/webhook", alias="BAILEYS_WEBHOOK_PATH")
    baileys_instance_id: str = Field(default="default", alias="BAILEYS_INSTANCE_ID")

    # Google Calendar
    google_oauth_client_json: str = Field(default="credentials.json", alias="GOOGLE_OAUTH_CLIENT_JSON")
    google_token_json: str = Field(default="token.json", alias="GOOGLE_TOKEN_JSON")
    google_calendar_scopes: str = Field(
        default="https://www.googleapis.com/auth/calendar",
        alias="GOOGLE_CALENDAR_SCOPES"
    )
    default_calendar_id: str = Field(default="primary", alias="DEFAULT_CALENDAR_ID")

    # Audio Configuration - STT
    stt_model_size: str = Field(default="base", alias="STT_MODEL_SIZE")
    stt_device: str = Field(default="cpu", alias="STT_DEVICE")
    stt_compute_type: str = Field(default="int8", alias="STT_COMPUTE_TYPE")
    stt_language: str = Field(default="es", alias="STT_LANGUAGE")

    # Audio Configuration - TTS
    tts_engine: str = Field(default="piper", alias="TTS_ENGINE")
    piper_voice: str = Field(default="es_ES-davefx-medium", alias="PIPER_VOICE")
    piper_model_path: str = Field(default="./models/piper/es_ES-davefx-medium.onnx", alias="PIPER_MODEL_PATH")
    audio_out_format: str = Field(default="ogg", alias="AUDIO_OUT_FORMAT")
    audio_bitrate: str = Field(default="32k", alias="AUDIO_BITRATE")

    # RAG/Embeddings Configuration
    embed_model: str = Field(default="nomic-embed-text", alias="EMBED_MODEL")
    chunk_size: int = Field(default=1024, alias="CHUNK_SIZE")
    chunk_overlap: int = Field(default=128, alias="CHUNK_OVERLAP")
    max_context_docs: int = Field(default=6, alias="MAX_CONTEXT_DOCS")
    vector_store: str = Field(default="sqlite", alias="VECTOR_STORE")

    # OCR Configuration
    ocr_engine: str = Field(default="paddleocr", alias="OCR_ENGINE")
    paddle_langs: str = Field(default="es+en", alias="PADDLE_LANGS")
    pdf_to_image_dpi: int = Field(default=300, alias="PDF_TO_IMAGE_DPI")

    # File Upload
    upload_dir: str = Field(default="./uploads", alias="UPLOAD_DIR")
    max_file_size: int = Field(default=50 * 1024 * 1024, alias="MAX_FILE_SIZE")  # 50MB

    # System
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    system_prompt_path: str = Field(default="prompts/system.md", alias="SYSTEM_PROMPT_PATH")
    max_history_messages: int = Field(default=10, alias="MAX_HISTORY_MESSAGES")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()
