type GuideAsrMultipartField = {
  name?: string
  filename?: string
  type?: string
  data?: Buffer
}

type RawAsrResponse = {
  success?: boolean
  text?: string
  transcript?: string
  confidence?: number
  score?: number
  duration?: number
  durationMs?: number
  segments?: Array<unknown>
  result?: {
    text?: string
    transcript?: string
    confidence?: number
    score?: number
    duration?: number
    durationMs?: number
    segments?: Array<unknown>
  }
  data?: {
    text?: string
    transcript?: string
    confidence?: number
    score?: number
    duration?: number
    durationMs?: number
    segments?: Array<unknown>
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
    return null
  }

  if (duration > 1000) {
    return Math.round((duration / 1000) * 100) / 100
  }

  return duration
}

function normalizeAsrResponse(response: RawAsrResponse) {
  const nested = response.result ?? response.data ?? {}

  return {
    success: response.success ?? true,
    text: pickFirstString(response.text, response.transcript, nested.text, nested.transcript),
    confidence: pickFirstNumber(response.confidence, response.score, nested.confidence, nested.score),
    duration: normalizeDurationSeconds(response.duration, response.durationMs, nested.duration, nested.durationMs),
    segments: Array.isArray(response.segments)
      ? response.segments
      : Array.isArray(nested.segments)
        ? nested.segments
        : [],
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
  const form = await readMultipartFormData(event)

  const audioPart = (form ?? []).find((item) => item.name === 'audio') as GuideAsrMultipartField | undefined
  const scenicAreaId = form?.find((item) => item.name === 'scenicAreaId')?.data?.toString('utf8').trim() ?? ''
  const sessionId = form?.find((item) => item.name === 'sessionId')?.data?.toString('utf8').trim() ?? ''
  const language = form?.find((item) => item.name === 'language')?.data?.toString('utf8').trim() || 'zh-CN'

  if (!audioPart?.data?.length) {
    throw createError({
      statusCode: 400,
      statusMessage: 'audio file is required',
    })
  }

  const config = useRuntimeConfig()
  const apiBase = config.public.apiBase?.replace(/\/$/, '')

  if (!apiBase) {
    throw createError({
      statusCode: 503,
      statusMessage: 'ASR service is not configured',
    })
  }

  const proxyFormData = new FormData()
  proxyFormData.append(
    'audio',
    new Blob([audioPart.data], { type: audioPart.type || 'audio/webm' }),
    audioPart.filename || 'guide-input.webm',
  )
  proxyFormData.append('language', language)

  if (scenicAreaId) {
    proxyFormData.append('scenicAreaId', scenicAreaId)
  }

  if (sessionId) {
    proxyFormData.append('sessionId', sessionId)
  }

  try {
    const response = await $fetch<RawAsrResponse>(`${apiBase}/ai/asr`, {
      method: 'POST',
      body: proxyFormData,
    })
    const normalized = normalizeAsrResponse(response)

    return {
      success: normalized.success,
      text: normalized.text,
      confidence: normalized.confidence,
      duration: normalized.duration,
      segments: normalized.segments,
      scenicAreaId: scenicAreaId || null,
      sessionId: sessionId || null,
    }
  } catch (error) {
    throw createError({
      statusCode: 502,
      statusMessage: resolveFetchErrorMessage(error, 'Failed to request ASR service'),
    })
  }
})
