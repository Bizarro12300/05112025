# main.py
"""
WhatsApp Assistant - Main FastAPI application.
"""
import os
import tempfile
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional

from core.config import settings
from core.logger import log
from core.router import process_incoming, output_audio
from core.audio import audio_processor
from connectors.whatsapp_baileys import baileys_client
from storage.db import init_db, AsyncSessionLocal
from tools.registry import tool_registry
from tools.google_calendar import calendar_list, calendar_create
from tools.rag_tools import rag_retrieve, rag_ingest

# Import API routers
from api import agents, clients, documents, stats, conversations
from fastapi.middleware.cors import CORSMiddleware


# Global system prompt
SYSTEM_PROMPT = ""


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events."""
    # Startup
    log.info("Starting WhatsApp Assistant...")

    # Initialize database
    await init_db()

    # Load system prompt
    global SYSTEM_PROMPT
    try:
        if os.path.exists(settings.system_prompt_path):
            with open(settings.system_prompt_path, "r", encoding="utf-8") as f:
                SYSTEM_PROMPT = f.read()
            log.info(f"Loaded system prompt from {settings.system_prompt_path}")
        else:
            log.warning(f"System prompt not found: {settings.system_prompt_path}")
            SYSTEM_PROMPT = "Eres un asistente virtual útil en WhatsApp."
    except Exception as e:
        log.error(f"Failed to load system prompt: {e}")
        SYSTEM_PROMPT = "Eres un asistente virtual útil en WhatsApp."

    # Register tools
    tool_registry.register("calendar.list", calendar_list)
    tool_registry.register("calendar.create", calendar_create)
    tool_registry.register("output.audio", output_audio)
    tool_registry.register("rag.retrieve", rag_retrieve)
    tool_registry.register("rag.ingest", rag_ingest)
    log.info("Tools registered successfully")

    # Create upload directory
    import os
    os.makedirs(settings.upload_dir, exist_ok=True)
    log.info(f"Upload directory ready: {settings.upload_dir}")

    log.info(f"Server ready on port {settings.port}")
    log.info(f"Webhook path: {settings.baileys_webhook_path}")

    yield

    # Shutdown
    log.info("Shutting down...")


# Create FastAPI app
app = FastAPI(
    title="WhatsApp Multi-Agent Assistant",
    description="Multi-agent platform with WhatsApp, RAG, OCR, and LLM integration",
    version="2.0.0",
    lifespan=lifespan,
)

# Configure CORS for React UI
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],  # React dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(agents.router)
app.include_router(clients.router)
app.include_router(documents.router)
app.include_router(stats.router)
app.include_router(conversations.router)


# Request models
class BaileysWebhookMessage(BaseModel):
    """Baileys webhook message model."""
    sessionId: Optional[str] = None
    from_: Optional[str] = None  # Use from_ to avoid Python keyword
    sender: Optional[str] = None
    type: str
    text: Optional[str] = None
    body: Optional[str] = None
    message: Optional[dict] = None
    # Audio/media fields
    mediaUrl: Optional[str] = None
    mediaData: Optional[str] = None
    mimetype: Optional[str] = None

    class Config:
        # Allow 'from' field to be mapped to 'from_'
        populate_by_name = True
        fields = {'from_': {'alias': 'from'}}


@app.get("/healthz")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "whatsapp-assistant"}


@app.post(settings.baileys_webhook_path)
async def baileys_webhook(request: Request):
    """
    Baileys webhook endpoint to receive incoming WhatsApp messages.

    Handles both text and audio messages, processes them through LLM,
    and responds via WhatsApp.
    """
    try:
        # Parse request body
        body = await request.json()
        log.info(f"Received webhook: {body}")

        # Validate basic structure
        msg_type = body.get("type", "")
        from_number = body.get("from") or body.get("sender") or body.get("from_")

        if not from_number:
            log.warning("No sender found in webhook")
            return JSONResponse({"ok": False, "error": "No sender"})

        # Clean phone number (remove @s.whatsapp.net if present)
        user_id = from_number.replace("@s.whatsapp.net", "")

        # Extract message content
        text = None
        audio_bytes = None

        # Handle text messages
        if msg_type == "text" or msg_type == "chat":
            text = body.get("text") or body.get("body")
            if body.get("message"):
                # Some Baileys versions nest content
                text = text or body["message"].get("conversation")

        # Handle audio/voice messages
        elif msg_type == "audio" or msg_type == "voice" or msg_type == "ptt":
            media_url = body.get("mediaUrl") or body.get("url")

            if media_url:
                # Download audio
                log.info(f"Downloading audio from {media_url}")
                audio_bytes = await baileys_client.download_media(media_url)

                if not audio_bytes:
                    await baileys_client.send_text(
                        user_id,
                        "No pude descargar el audio. Por favor intenta de nuevo."
                    )
                    return JSONResponse({"ok": True})
            else:
                log.warning("Audio message without media URL")
                return JSONResponse({"ok": True})

        else:
            # Unsupported message type
            log.info(f"Ignoring message type: {msg_type}")
            return JSONResponse({"ok": True})

        # Process message
        if not text and not audio_bytes:
            log.warning("No text or audio content found")
            return JSONResponse({"ok": True})

        # Create database session and process
        async with AsyncSessionLocal() as session:
            result = await process_incoming(
                session=session,
                user_id=user_id,
                text=text,
                audio_bytes=audio_bytes,
                system_prompt=SYSTEM_PROMPT,
            )

            # Handle response based on type
            if result["type"] == "error":
                await baileys_client.send_text(user_id, result["content"])

            elif result["type"] == "audio":
                # Generate TTS audio and send
                try:
                    audio_text = result["content"]
                    audio_path = audio_processor.tts_to_ogg(audio_text)

                    success = await baileys_client.send_audio(
                        user_id,
                        audio_path,
                        ptt=True
                    )

                    # Clean up audio file
                    try:
                        os.unlink(audio_path)
                    except Exception:
                        pass

                    if not success:
                        # Fallback to text if audio send fails
                        await baileys_client.send_text(user_id, audio_text)

                except Exception as e:
                    log.error(f"TTS error: {e}")
                    # Fallback to text
                    await baileys_client.send_text(user_id, result.get("text", result["content"]))

            else:  # text
                await baileys_client.send_text(user_id, result["content"])

        return JSONResponse({"ok": True})

    except Exception as e:
        log.error(f"Webhook error: {e}", exc_info=True)
        return JSONResponse(
            {"ok": False, "error": str(e)},
            status_code=500
        )


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "WhatsApp Assistant",
        "status": "running",
        "webhook": settings.baileys_webhook_path,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.port,
        reload=False,
        log_level=settings.log_level.lower(),
    )
