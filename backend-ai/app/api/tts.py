from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, StringConstraints

from app.service.tts_service import (
    load_tts_config,
    resolve_provider_voice,
    resolve_audio_file_path,
    synthesize_text_to_wav,
)

router = APIRouter(prefix="/ai/tts", tags=["tts"])
logger = logging.getLogger("uvicorn.error")

NormalizedText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=4000),
]

NormalizedVoiceId = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
]


class TtsRequest(BaseModel):
    text: NormalizedText
    voiceId: NormalizedVoiceId
    voiceName: NormalizedVoiceId
    provider: NormalizedVoiceId
    providerVoiceId: NormalizedVoiceId
    language: NormalizedVoiceId = "zh-CN"
    sessionId: str | None = None
    stream: bool = False


@router.post("/")
async def synthesize_speech(payload: TtsRequest, request: Request):
    config = load_tts_config()
    if config is None:
        raise HTTPException(status_code=503, detail="TTS provider is not configured")

    resolved_provider_voice = resolve_provider_voice(payload.providerVoiceId, model=config.model)

    try:
        synthesized = synthesize_text_to_wav(
            text=payload.text,
            provider_voice_id=payload.providerVoiceId,
            config=config,
            session_id=payload.sessionId,
        )
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    audio_url = str(request.base_url).rstrip("/") + synthesized.relative_url
    logger.info(
        "guide_tts session_id=%s language=%s voice_id=%s voice_name=%s provider=%s provider_voice_id=%s resolved_provider_voice=%s duration=%s text_length=%s",
        payload.sessionId or "-",
        payload.language,
        payload.voiceId,
        payload.voiceName,
        payload.provider,
        payload.providerVoiceId,
        resolved_provider_voice,
        synthesized.duration_seconds,
        len(payload.text),
    )

    return {
        "success": True,
        "mode": "openai-compatible-chat-audio",
        "audioUrl": audio_url,
        "streamToken": None,
        "streamSupported": False,
        "duration": synthesized.duration_seconds,
        "voice": {
            "voiceId": payload.voiceId,
            "voiceName": payload.voiceName,
            "provider": payload.provider,
            "providerVoiceId": payload.providerVoiceId,
            "language": payload.language,
        },
        "sessionId": payload.sessionId,
        "textLength": len(payload.text),
    }


@router.get("/files/{filename}")
async def get_synthesized_audio(filename: str):
    audio_path = resolve_audio_file_path(filename)
    if audio_path is None:
        raise HTTPException(status_code=404, detail="Audio file not found")

    return FileResponse(audio_path, media_type="audio/wav", filename=audio_path.name)
