export function resolveKnowledgeBackendBase() {
  const config = useRuntimeConfig()
  const apiBase = config.public.apiBase?.replace(/\/$/, '')

  if (!apiBase) {
    throw createError({
      statusCode: 503,
      statusMessage: 'Backend API is not configured. Please set NUXT_PUBLIC_API_BASE.',
    })
  }

  return apiBase
}

export function resolveKnowledgeFetchError(error: unknown, fallback: string) {
  if (error && typeof error === 'object') {
    const maybeError = error as {
      data?: { message?: string, detail?: string, error?: string, statusMessage?: string }
      statusMessage?: string
      message?: string
    }

    return maybeError.data?.message
      || maybeError.data?.detail
      || maybeError.data?.error
      || maybeError.data?.statusMessage
      || maybeError.statusMessage
      || maybeError.message
      || fallback
  }

  return fallback
}
