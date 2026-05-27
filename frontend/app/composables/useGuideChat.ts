import type {
  GuideChatContext,
  GuideChatResponse,
  GuideMessage,
} from '../types/guide'

export function useGuideChat() {
  const messages = useState<GuideMessage[]>('guide-messages', () => [])
  const loading = useState<boolean>('guide-loading', () => false)
  const error = useState<string>('guide-error', () => '')
  const sessionId = useState<string | undefined>('guide-session-id', () => undefined)
  const lastResponse = useState<GuideChatResponse | null>('guide-last-response', () => null)
  const activeRequestToken = useState<number>('guide-active-request-token', () => 0)

  async function sendMessage(content: string, options?: {
    scenicAreaId?: string
    responseLanguage?: string
    context?: GuideChatContext
  }) {
    const trimmedContent = content.trim()

    if (!trimmedContent || loading.value) {
      return null
    }

    const requestToken = activeRequestToken.value + 1
    activeRequestToken.value = requestToken
    loading.value = true
    error.value = ''
    messages.value.push({ role: 'user', content: trimmedContent })

    try {
      const response = await $fetch<GuideChatResponse>('/api/guide/chat', {
        method: 'POST',
        body: {
          message: trimmedContent,
          scenicAreaId: options?.scenicAreaId,
          sessionId: sessionId.value,
          responseLanguage: options?.responseLanguage,
          context: options?.context,
        },
      })

      if (activeRequestToken.value !== requestToken) {
        return null
      }

      sessionId.value = response.sessionId ?? sessionId.value
      lastResponse.value = response

      messages.value.push({
        role: 'assistant',
        content: response.answer,
        state: response.state,
        payload: response.payload ?? null,
        references: response.references ?? [],
        followUpQuestions: response.followUpQuestions ?? [],
        retrieval: {
          ...(response.retrieval ?? {}),
          response_language: response.responseLanguage ?? response.retrieval?.response_language,
        },
      })

      return response
    } catch (caughtError) {
      if (activeRequestToken.value !== requestToken) {
        return null
      }

      error.value = caughtError instanceof Error ? caughtError.message : '发送失败'
      messages.value.push({
        role: 'assistant',
        content: '抱歉，我刚刚没有成功取到知识库内容。你可以稍后再试一次。',
        state: 'AVATAR_FULL',
      })
      return null
    } finally {
      if (activeRequestToken.value === requestToken) {
        loading.value = false
      }
    }
  }

  function cancelPendingRequest() {
    activeRequestToken.value += 1
    loading.value = false
    error.value = ''
  }

  return {
    messages,
    loading,
    error,
    sessionId,
    lastResponse,
    cancelPendingRequest,
    sendMessage,
  }
}
