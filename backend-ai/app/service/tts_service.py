from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
import uuid
import wave
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
GENERATED_AUDIO_DIR = PROJECT_ROOT / "generated" / "tts"
PCM_SAMPLE_RATE = 24000
PCM_CHANNELS = 1
PCM_SAMPLE_WIDTH_BYTES = 2

MODEL_VOICE_ALIAS_MAP = {
    "qwen3.5-omni": {
        "warm_female": "Serena",
        "steady_male": "Ryan",
        "default": "Serena",
        "voice_warm_female": "Serena",
        "voice_steady_male": "Ryan",
        "voice_default": "Serena",
        "voice_gentle_female": "Maia",
        "voice_bright_female": "Cherry",
        "voice_calm_male": "Kai",
        "voice_natural_male": "Ethan",
    },
    "qwen3-omni-flash": {
        "warm_female": "Serena",
        "steady_male": "Ryan",
        "default": "Serena",
        "voice_warm_female": "Serena",
        "voice_steady_male": "Ryan",
        "voice_default": "Serena",
        "voice_gentle_female": "Maia",
        "voice_bright_female": "Cherry",
        "voice_calm_male": "Kai",
        "voice_natural_male": "Ethan",
    },
    "default": {
        "warm_female": "Serena",
        "steady_male": "Ryan",
        "default": "Serena",
        "voice_warm_female": "Serena",
        "voice_steady_male": "Ryan",
        "voice_default": "Serena",
        "voice_gentle_female": "Maia",
        "voice_bright_female": "Cherry",
        "voice_calm_male": "Kai",
        "voice_natural_male": "Ethan",
    },
}


@dataclass
class TtsConfig:
    api_key: str
    base_url: str
    model: str
    timeout_seconds: float


@dataclass
class SynthesizedAudio:
    filename: str
    relative_url: str
    duration_seconds: float
    bytes_written: int


def load_tts_config() -> TtsConfig | None:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
      return None

    return TtsConfig(
        api_key=api_key,
        base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").strip().rstrip("/"),
        model=os.getenv("OPENAI_TTS_MODEL", "qwen3-omni-flash").strip() or "qwen3-omni-flash",
        timeout_seconds=float(os.getenv("OPENAI_TIMEOUT_SECONDS", "30")),
    )


def synthesize_text_to_wav(
    *,
    text: str,
    provider_voice_id: str,
    config: TtsConfig,
    session_id: str | None = None,
) -> SynthesizedAudio:
    resolved_voice = resolve_provider_voice(provider_voice_id, model=config.model)
    audio_base64 = _request_audio_base64(
        text=text,
        provider_voice_id=resolved_voice,
        config=config,
    )

    if not audio_base64:
        raise ValueError("No audio data returned from provider")

    pcm_bytes = _decode_audio_chunks(audio_base64)
    if not pcm_bytes:
        raise ValueError("Decoded audio payload is empty")

    GENERATED_AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    filename = build_audio_filename(session_id=session_id)
    output_path = GENERATED_AUDIO_DIR / filename

    with wave.open(str(output_path), "wb") as wav_file:
        wav_file.setnchannels(PCM_CHANNELS)
        wav_file.setsampwidth(PCM_SAMPLE_WIDTH_BYTES)
        wav_file.setframerate(PCM_SAMPLE_RATE)
        wav_file.writeframes(pcm_bytes)

    duration_seconds = len(pcm_bytes) / (PCM_SAMPLE_RATE * PCM_CHANNELS * PCM_SAMPLE_WIDTH_BYTES)

    return SynthesizedAudio(
        filename=filename,
        relative_url=f"/ai/tts/files/{filename}",
        duration_seconds=round(duration_seconds, 2),
        bytes_written=len(pcm_bytes),
    )


def build_audio_filename(*, session_id: str | None) -> str:
    safe_session = "".join(ch for ch in (session_id or "session") if ch.isalnum() or ch in {"-", "_"})
    prefix = safe_session[:40] if safe_session else "session"
    return f"{prefix}-{uuid.uuid4().hex}.wav"


def resolve_provider_voice(provider_voice_id: str, *, model: str | None = None) -> str:
    normalized = provider_voice_id.strip()
    if not normalized:
        normalized = "default"

    alias_map = _select_voice_alias_map(model)
    return alias_map.get(normalized, normalized)


def _select_voice_alias_map(model: str | None) -> dict[str, str]:
    normalized_model = (model or "").strip().lower()
    for prefix, alias_map in MODEL_VOICE_ALIAS_MAP.items():
        if prefix != "default" and normalized_model.startswith(prefix):
            return alias_map

    return MODEL_VOICE_ALIAS_MAP["default"]


def resolve_audio_file_path(filename: str) -> Path | None:
    candidate = (GENERATED_AUDIO_DIR / filename).resolve()
    try:
        candidate.relative_to(GENERATED_AUDIO_DIR.resolve())
    except ValueError:
        return None

    if not candidate.exists() or not candidate.is_file():
        return None

    return candidate


def _request_audio_base64(*, text: str, provider_voice_id: str, config: TtsConfig) -> str:
    payload = {
        "model": config.model,
        "messages": [
            {
                "role": "system",
                "content": "请把用户提供的文本逐字朗读出来，不要解释，不要改写，不要补充开场白或结尾。",
            },
            {"role": "user", "content": text},
        ],
        "temperature": 0,
        "stream": True,
        "stream_options": {"include_usage": True},
        "modalities": ["text", "audio"],
        "audio": {
            "voice": provider_voice_id,
            "format": "wav",
        },
    }

    request = urllib.request.Request(
        url=f"{config.base_url}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {config.api_key}",
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
        },
        method="POST",
    )

    collected_audio = ""

    try:
        with urllib.request.urlopen(request, timeout=config.timeout_seconds) as response:
            for raw_line in response:
                line = raw_line.decode("utf-8", errors="ignore").strip()
                if not line or not line.startswith("data:"):
                    continue

                data = line[5:].strip()
                if data == "[DONE]":
                    break

                chunk = json.loads(data)
                choices = chunk.get("choices")
                if not isinstance(choices, list) or not choices:
                    continue

                delta = choices[0].get("delta", {})
                if not isinstance(delta, dict):
                    continue

                audio = delta.get("audio")
                if isinstance(audio, dict):
                    audio_data = audio.get("data")
                    if isinstance(audio_data, str):
                        collected_audio += audio_data
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")
        raise ValueError(detail or str(exc)) from exc

    return collected_audio


def _decode_audio_chunks(audio_base64: str) -> bytes:
    import base64

    return base64.b64decode(audio_base64)
