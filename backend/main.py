"""
AI Real Estate Inbound/Outbound Agent — Production FastAPI Backend
Ollama-powered multi-agent system with full CRM, booking, and insights
"""
import asyncio
import json
import os
import tempfile
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, UploadFile, File, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger

from config import settings
from database import init_db
from routers import leads, conversations, appointments, campaigns, analytics, properties
from services.connection_manager import ConnectionManager
from agents.orchestrator import AgentOrchestrator
import httpx
from routers import owners, properties
from faster_whisper import WhisperModel


# ─── Startup / Shutdown ──────────────────────────────────────────────────────
manager = ConnectionManager()
orchestrator: Optional[AgentOrchestrator] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global orchestrator
    logger.info("Starting AI Real Estate Agent backend...")
    Path("data").mkdir(exist_ok=True)
    Path("data/audio").mkdir(exist_ok=True)
    init_db()
    orchestrator = AgentOrchestrator()
    await orchestrator.initialize()
    logger.info("✅ All agents initialized")
    yield
    logger.info("Shutting down...")


# ─── App ─────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="AI Real Estate Agent",
    description="Production-grade inbound/outbound AI agent for US real estate",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routers ─────────────────────────────────────────────────────────────────
app.include_router(leads.router, prefix="/api/leads", tags=["Leads"])
app.include_router(conversations.router, prefix="/api/conversations", tags=["Conversations"])
app.include_router(appointments.router, prefix="/api/appointments", tags=["Appointments"])
app.include_router(campaigns.router, prefix="/api/campaigns", tags=["Campaigns"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Analytics"])
app.include_router(properties.router, prefix="/api/properties", tags=["Properties"])
app.include_router(owners.router)



@app.post("/api/call/analyze")
async def analyze_call(file: UploadFile = File(...), lead_id: str = None):
    """
    Upload a recorded call (audio file), transcribe it, and generate insights.
    Returns summary, objections, competitor mentions, risk flags, action items.
    """
    # Save uploaded file temporarily
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name

        # Transcribe using faster-whisper
        try:
            from faster_whisper import WhisperModel
            model = WhisperModel(settings.WHISPER_MODEL, device="cpu", compute_type="int8")
            segments, info = model.transcribe(tmp_path, beam_size=5)
            transcript = " ".join(segment.text for segment in segments).strip()
        except Exception as e:
            logger.error(f"Whisper transcription failed: {e}")
            raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")
        finally:
            # Clean up temp file
            os.unlink(tmp_path)

        # Generate insights using orchestrator
        insights = await orchestrator.generate_call_insights(transcript, lead_id)
        return insights

    except Exception as e:
        logger.exception("Call analysis failed")
        raise HTTPException(status_code=500, detail=str(e))
    

# ─── WebSocket Chat ───────────────────────────────────────────────────────────
@app.websocket("/ws/chat/{lead_id}")
async def websocket_chat(websocket: WebSocket, lead_id: str):
    """Real-time chat WebSocket — full agent loop per message"""
    if orchestrator is None:
        await websocket.close(code=1011, reason="Server not ready")
        return

    await manager.connect(websocket, lead_id)
    conv_id = None

    try:
        while True:
            raw = await websocket.receive_text()
            data = json.loads(raw)
            msg_type = data.get("type", "message")

            if msg_type == "start_session":
                conv_id = await orchestrator.start_conversation(
                    lead_id=lead_id,
                    channel=data.get("channel", "chat"),
                    lead_name=data.get("name", ""),
                    websocket=websocket,
                    manager=manager,
                )
                await manager.send(lead_id, {"type": "session_started", "conv_id": conv_id})

            elif msg_type == "message":
                if not conv_id:
                    conv_id = await orchestrator.start_conversation(
                        lead_id=lead_id, channel="chat",
                        lead_name=data.get("name", "Prospect"),
                        websocket=websocket, manager=manager,
                    )

                result = await orchestrator.process_message(
                    lead_id=lead_id,
                    conv_id=conv_id,
                    user_message=data.get("content", ""),
                    channel=data.get("channel", "chat"),
                    websocket=websocket,
                    manager=manager,
                )

                await manager.send(lead_id, {
                    "type": "agent_response",
                    "content": result["response"],
                    "lead_score": result.get("lead_score"),
                    "lead_status": result.get("lead_status"),
                    "next_action": result.get("next_action"),
                    "crm_updated": result.get("crm_updated", False),
                    "appointment": result.get("appointment"),
                    "confidence": result.get("confidence"),
                    "agent_stage": result.get("agent_stage"),
                    "timestamp": datetime.utcnow().isoformat(),
                })

            elif msg_type == "end_session":
                if conv_id:
                    summary = await orchestrator.end_conversation(lead_id, conv_id)
                    await manager.send(lead_id, {"type": "session_ended", "summary": summary})
                break

    except WebSocketDisconnect:
        manager.disconnect(lead_id)
        if conv_id:
            try:
                await orchestrator.end_conversation(lead_id, conv_id)
            except Exception:
                pass
        logger.info(f"Lead {lead_id} disconnected")

    except Exception as e:
        logger.exception(f"WebSocket error for lead {lead_id}: {e}")
        manager.disconnect(lead_id)


# ─── Audio Transcription Endpoint ─────────────────────────────────────────────
@app.post("/api/transcribe")
async def transcribe_audio(file: UploadFile = File(...)):
    """Transcribe uploaded audio using faster-whisper"""
    try:
        # FIXED: use faster_whisper correctly
        from faster_whisper import WhisperModel

        audio_bytes = await file.read()

        import tempfile, os
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp.write(audio_bytes)
            tmp_path = tmp.name

        try:
            model = WhisperModel(settings.WHISPER_MODEL, device="cpu", compute_type="int8")
            segments, info = model.transcribe(tmp_path, beam_size=5)
            transcript = " ".join(seg.text for seg in segments).strip()
            return {
                "transcript": transcript,
                "language": info.language,
                "duration": info.duration,
            }
        finally:
            os.unlink(tmp_path)

    except ImportError:
        # Fallback: try openai-whisper if faster-whisper not installed
        try:
            import whisper as openai_whisper
            import tempfile, os

            audio_bytes = await file.read()
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                tmp.write(audio_bytes)
                tmp_path = tmp.name

            try:
                model = openai_whisper.load_model(settings.WHISPER_MODEL)
                result = model.transcribe(tmp_path)
                return {"transcript": result["text"].strip(), "language": result.get("language", "en")}
            finally:
                os.unlink(tmp_path)
        except ImportError:
            raise HTTPException(
                status_code=501,
                detail="No Whisper library installed. Run: pip install faster-whisper"
            )

    except Exception as e:
        logger.error(f"Transcription error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─── Health Check (with 30s server-side cache) ────────────────────────────────
_health_cache: dict = {"result": None, "at": 0.0}
_HEALTH_CACHE_TTL = 30  # seconds — stops hammering Ollama /api/tags every 10s

@app.get("/health")
async def health_check():
    """Check if Ollama is reachable. Result is cached for 30s."""
    import time
    now = time.monotonic()

    # Return cached result if fresh
    if _health_cache["result"] and (now - _health_cache["at"]) < _HEALTH_CACHE_TTL:
        return JSONResponse(_health_cache["result"])

    urls_to_try = [
        "http://localhost:11434",
        "http://127.0.0.1:11434",
        "http://host.docker.internal:11434",
    ]
    for url in urls_to_try:
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                response = await client.get(f"{url}/api/tags")
                if response.status_code == 200:
                    models = [m["name"] for m in response.json().get("models", [])]
                    result = {"ollama": True, "status": "healthy", "models": models, "url": url}
                    _health_cache["result"] = result
                    _health_cache["at"] = now
                    return JSONResponse(result)
        except Exception:
            continue

    result = {"ollama": False, "status": "ollama_unreachable"}
    _health_cache["result"] = result
    _health_cache["at"] = now
    return JSONResponse(result)


@app.get("/")
async def root():
    return {
        "message": "AI Real Estate Agent API",
        "docs": "/docs",
        "health": "/health",
    }