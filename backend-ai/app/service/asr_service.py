from __future__ import annotations

import json
import os
import uuid
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


@dataclass
class AsrConfig:
    api_key: str
    base_url: str
    model: str
    timeout_seconds: float
    provider: str


@dataclass
class TranscriptionResult:
    text: str
    confidence: float | None
    duration_seconds: float | None
    segments: list[dict[str, Any]]


def load_asr_config() -> AsrConfig | None:
    api_key = os.getenv("ASR_API_KEY", "").strip() or os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        return None

    base_url = os.getenv("ASR_BASE_URL", "").strip() or os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").strip()
    model = os.getenv("ASR_MODEL", "").strip() or os.getenv("OPENAI_ASR_MODEL", "whisper-1").strip() or "whisper-1"
    timeout_seconds = float(os.getenv("ASR_TIMEOUT_SECONDS", "").strip() or os.getenv("OPENAI_TIMEOUT_SECONDS", "30"))
    provider = os.getenv("ASR_PROVIDER", "").strip().lower() or "openai_compatible"

    return AsrConfig(
        api_key=api_key,
        base_url=base_url.rstrip("/"),
        model=model,
        timeout_seconds=timeout_seconds,
        provider=provider,
    )


def transcribe_audio_bytes(
    *,
    audio_bytes: bytes,
    filename: str,
    content_type: str,
    language: str,
    scenic_area_id: str | None = None,
    session_id: str | None = None,
) -> TranscriptionResult:
    config = load_asr_config()
    if config is None:
        raise ValueError("ASR provider is not configured")

    if not audio_bytes:
        raise ValueError("Audio payload is empty")

    payload = _post_multipart_transcription(
        audio_bytes=audio_bytes,
        filename=filename,
        content_type=content_type,
        language=language,
        config=config,
        scenic_area_id=scenic_area_id,
        session_id=session_id,
    )

    return _normalize_transcription_payload(payload)


def _post_multipart_transcription(
    *,
    audio_bytes: bytes,
    filename: str,
    content_type: str,
    language: str,
    config: AsrConfig,
    scenic_area_id: str | None,
    session_id: str | None,
) -> dict[str, Any]:
    if config.provider != "openai_compatible":
        raise ValueError(f"Unsupported ASR provider: {config.provider}")

    boundary = f"----scenic-asr-{uuid.uuid4().hex}"
    body = bytearray()

    _append_form_field(body, boundary, "model", config.model)
    _append_form_field(body, boundary, "language", language)
    _append_form_field(body, boundary, "response_format", "verbose_json")

    if scenic_area_id:
        _append_form_field(body, boundary, "scenicAreaId", scenic_area_id)

    if session_id:
        _append_form_field(body, boundary, "sessionId", session_id)

    _append_file_field(
        body,
        boundary,
        field_name="file",
        filename=filename,
        content_type=content_type or "application/octet-stream",
        payload=audio_bytes,
    )
    body.extend(f"--{boundary}--\r\n".encode("utf-8"))

    request = urllib.request.Request(
        url=f"{config.base_url}/audio/transcriptions",
        data=bytes(body),
        headers={
            "Authorization": f"Bearer {config.api_key}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Accept": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=config.timeout_seconds) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")
        raise ValueError(detail or str(exc)) from exc
    except urllib.error.URLError as exc:
        raise ValueError(str(exc.reason) or str(exc)) from exc


def _append_form_field(body: bytearray, boundary: str, field_name: str, value: str) -> None:
    body.extend(f"--{boundary}\r\n".encode("utf-8"))
    body.extend(f'Content-Disposition: form-data; name="{field_name}"\r\n\r\n'.encode("utf-8"))
    body.extend(value.encode("utf-8"))
    body.extend(b"\r\n")


def _append_file_field(
    body: bytearray,
    boundary: str,
    *,
    field_name: str,
    filename: str,
    content_type: str,
    payload: bytes,
) -> None:
    body.extend(f"--{boundary}\r\n".encode("utf-8"))
    body.extend(
        f'Content-Disposition: form-data; name="{field_name}"; filename="{filename}"\r\n'.encode("utf-8")
    )
    body.extend(f"Content-Type: {content_type}\r\n\r\n".encode("utf-8"))
    body.extend(payload)
    body.extend(b"\r\n")


def _normalize_transcription_payload(payload: dict[str, Any]) -> TranscriptionResult:
    nested = payload.get("result") if isinstance(payload.get("result"), dict) else None
    nested = nested or (payload.get("data") if isinstance(payload.get("data"), dict) else {})

    text = _pick_first_string(
        payload.get("text"),
        payload.get("transcript"),
        nested.get("text") if isinstance(nested, dict) else None,
        nested.get("transcript") if isinstance(nested, dict) else None,
    )

    if not text:
        raise ValueError("No transcription text returned from provider")

    segments = _pick_segments(
        payload.get("segments"),
        nested.get("segments") if isinstance(nested, dict) else None,
    )

    return TranscriptionResult(
        text=text,
        confidence=_pick_first_number(
            payload.get("confidence"),
            payload.get("score"),
            _average_segment_confidence(segments),
            nested.get("confidence") if isinstance(nested, dict) else None,
            nested.get("score") if isinstance(nested, dict) else None,
        ),
        duration_seconds=_normalize_duration_seconds(
            payload.get("duration"),
            payload.get("durationMs"),
            nested.get("duration") if isinstance(nested, dict) else None,
            nested.get("durationMs") if isinstance(nested, dict) else None,
            _max_segment_end(segments),
        ),
        segments=segments,
    )


def _pick_first_string(*values: Any) -> str:
    for value in values:
        if isinstance(value, str) and value.strip():
            return value.strip()

    return ""


def _pick_first_number(*values: Any) -> float | None:
    for value in values:
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return float(value)

    return None


def _normalize_duration_seconds(*values: Any) -> float | None:
    duration = _pick_first_number(*values)
    if duration is None:
        return None

    if duration > 1000:
        return round(duration / 1000, 2)

    return round(duration, 2)


def _pick_segments(*values: Any) -> list[dict[str, Any]]:
    for value in values:
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]

    return []


def _average_segment_confidence(segments: list[dict[str, Any]]) -> float | None:
    scores: list[float] = []
    for segment in segments:
        for key in ("confidence", "avg_logprob", "score"):
            value = segment.get(key)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                scores.append(float(value))
                break

    if not scores:
        return None

    return round(sum(scores) / len(scores), 4)


def _max_segment_end(segments: list[dict[str, Any]]) -> float | None:
    max_end: float | None = None
    for segment in segments:
        value = segment.get("end")
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            max_end = float(value) if max_end is None else max(max_end, float(value))

    return round(max_end, 2) if max_end is not None else None
