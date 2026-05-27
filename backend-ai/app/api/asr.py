from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.service.asr_service import (
    transcribe_audio_bytes,
)

router = APIRouter(prefix="/ai/asr", tags=["asr"])

LanguageCode = Annotated[str, Form(min_length=2, max_length=20)]
OptionalId = Annotated[str | None, Form(min_length=1, max_length=100)]


@router.post("")
async def speech_to_text(
    audio: UploadFile = File(...),
    language: LanguageCode = "zh-CN",
    scenicAreaId: OptionalId = None,
    sessionId: OptionalId = None,
):
    audio_bytes = await audio.read()
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="Audio file is empty")

    try:
        result = transcribe_audio_bytes(
            audio_bytes=audio_bytes,
            filename=audio.filename or "guide-input.webm",
            content_type=audio.content_type or "audio/webm",
            language=language,
            scenic_area_id=scenicAreaId,
            session_id=sessionId,
        )
    except ValueError as exc:
        detail = str(exc)
        if "not configured" in detail.lower():
            raise HTTPException(status_code=503, detail=detail) from exc
        raise HTTPException(status_code=502, detail=detail) from exc

    return {
        "success": True,
        "text": result.text,
        "confidence": result.confidence,
        "duration": result.duration_seconds,
        "segments": result.segments,
        "language": language,
        "scenicAreaId": scenicAreaId,
        "sessionId": sessionId,
    }
