import { resolveVoiceProfile } from '../../utils/voice-profile'

type GuideTtsRequest = {
  text?: string
  voiceId?: string
  language?: string
  sessionId?: string
  stream?: boolean
}

type RawTtsResponse = {
  success?: boolean
  audioUrl?: string
  audio_url?: string
  url?: string
  audioPath?: string
  path?: string
  duration?: number
  durationMs?: number
  streamToken?: string
  token?: string
  streamSupported?: boolean
  mimeType?: string
  contentType?: string
  audioBase64?: string
  audioContent?: string
  result?: {
    audioUrl?: string
    audio_url?: string
    url?: string
    audioPath?: string
    path?: string
    duration?: number
    durationMs?: number
    streamToken?: string
    token?: string
    streamSupported?: boolean
    mimeType?: string
    contentType?: string
    audioBase64?: string
    audioContent?: string
  }
  data?: {
    audioUrl?: string
    audio_url?: string
    url?: string
    audioPath?: string
    path?: string
    duration?: number
    durationMs?: number
    streamToken?: string
    token?: string
    streamSupported?: boolean
    mimeType?: string
    contentType?: string
    audioBase64?: string
    audioContent?: string
  }
}

function pickFirstString(...values: Array<unknown>) {
  for (const value of values) {
    if (typeof value === 'string' && value.trim()) {
      return value.trim()
    }
  }

  return ''
}

function pickFirstNumber(...values: Array<unknown>) {
  for (const value of values) {
    if (typeof value === 'number' && Number.isFinite(value)) {
      return value
    }
  }

  return null
}

function normalizeDurationSeconds(...values: Array<unknown>) {
  const duration = pickFirstNumber(...values)
  if (duration === null) {
    return 0
  }

  if (duration > 1000) {
    return Math.round((duration / 1000) * 100) / 100
  }

  return duration
}

function resolveAbsoluteAudioUrl(value: string, apiBase: string) {
  if (!value) {
    return ''
  }

  if (/^https?:\/\//i.test(value) || value.startsWith('data:') || value.startsWith('blob:')) {
    return value
  }

  return new URL(value.replace(/^\//, ''), `${apiBase}/`).toString()
}

function resolveInlineAudioUrl(base64Value: string, mimeType: string) {
  if (!base64Value) {
    return ''
  }

  return `data:${mimeType || 'audio/mpeg'};base64,${base64Value}`
}

function normalizeTtsResponse(response: RawTtsResponse, apiBase: string) {
  const nested = response.result ?? response.data ?? {}
  const mimeType = pickFirstString(response.mimeType, response.contentType, nested.mimeType, nested.contentType) || 'audio/mpeg'
  const inlineAudio = pickFirstString(response.audioBase64, response.audioContent, nested.audioBase64, nested.audioContent)
  const rawAudioUrl = pickFirstString(
    response.audioUrl,
    response.audio_url,
    response.url,
    response.audioPath,
    response.path,
    nested.audioUrl,
    nested.audio_url,
    nested.url,
    nested.audioPath,
    nested.path,
  )

  return {
    success: response.success ?? true,
    audioUrl: rawAudioUrl
      ? resolveAbsoluteAudioUrl(rawAudioUrl, apiBase)
      : resolveInlineAudioUrl(inlineAudio, mimeType),
    duration: normalizeDurationSeconds(response.duration, response.durationMs, nested.duration, nested.durationMs),
    streamToken: pickFirstString(response.streamToken, response.token, nested.streamToken, nested.token),
    streamSupported: response.streamSupported ?? nested.streamSupported ?? false,
    mimeType,
  }
}

function resolveFetchErrorMessage(error: unknown, fallback: string) {
  if (error && typeof error === 'object') {
    const maybeError = error as {
      data?: { message?: string, detail?: string, error?: string }
      statusMessage?: string
      message?: string
    }

    return maybeError.data?.message
      || maybeError.data?.detail
      || maybeError.data?.error
      || maybeError.statusMessage
      || maybeError.message
      || fallback
  }

  return fallback
}

export default defineEventHandler(async (event) => {
  const body = await readBody<GuideTtsRequest>(event)
  const text = body.text?.trim() ?? ''
  const voiceId = body.voiceId?.trim() ?? ''
  const language = body.language?.trim() || ''
  const sessionId = body.sessionId?.trim() || null
  const stream = body.stream === true

  if (!text) {
    throw createError({
      statusCode: 400,
      statusMessage: 'text is required',
    })
  }

  if (!voiceId) {
    throw createError({
      statusCode: 400,
      statusMessage: 'voiceId is required',
    })
  }

  const voiceProfile = await resolveVoiceProfile(voiceId)
  if (!voiceProfile) {
    throw createError({
      statusCode: 404,
      statusMessage: 'Voice profile not found',
    })
  }

  const config = useRuntimeConfig()
  const apiBase = config.public.apiBase?.replace(/\/$/, '')

  if (!apiBase) {
    throw createError({
      statusCode: 503,
      statusMessage: 'TTS service is not configured',
    })
  }

  try {
    const response = await $fetch<RawTtsResponse>(`${apiBase}/ai/tts/`, {
      method: 'POST',
      body: {
        text,
        voiceId: voiceProfile.voiceId,
        voiceName: voiceProfile.label,
        provider: voiceProfile.provider,
        providerVoiceId: voiceProfile.providerVoiceId,
        language: language || voiceProfile.language,
        sessionId,
        stream,
      },
    })
    const normalized = normalizeTtsResponse(response, apiBase)

    return {
      success: normalized.success,
      audioUrl: normalized.audioUrl,
      duration: normalized.duration,
      streamToken: normalized.streamToken,
      streamSupported: normalized.streamSupported || Boolean(normalized.streamToken),
      mimeType: normalized.mimeType,
      voice: voiceProfile,
      sessionId,
    }
  } catch (error) {
    throw createError({
      statusCode: 502,
      statusMessage: resolveFetchErrorMessage(error, 'Failed to request TTS service'),
    })
  }
})
