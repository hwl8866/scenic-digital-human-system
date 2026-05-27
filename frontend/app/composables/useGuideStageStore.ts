import type {
  GuideChatResponse,
  GuidePayload,
  GuideStageState,
} from '../types/guide'

export function useGuideStageStore() {
  const stageState = useState<GuideStageState>('guide-stage-state', () => 'AVATAR_FULL')
  const scenicAreaId = useState<string>('guide-scenic-area-id', () => 'lingshan')
  const activeSpotId = useState<string | null>('guide-active-spot-id', () => null)
  const activeRouteId = useState<string | null>('guide-active-route-id', () => null)
  const payload = useState<GuidePayload>('guide-payload', () => null)
  const currentAnswer = useState<string>('guide-current-answer', () => '')
  const suggestions = useState<string[]>('guide-suggestions', () => [])
  const isPlayingTts = useState<boolean>('guide-is-playing-tts', () => false)
  const answerSequence = useState<number>('guide-answer-sequence', () => 0)

  function setScenicArea(nextScenicAreaId: string) {
    scenicAreaId.value = nextScenicAreaId
    resetToAvatarFull()
  }

  function applyChatResponse(response: GuideChatResponse) {
    stageState.value = response.state
    payload.value = response.payload ?? null
    currentAnswer.value = response.answer
    answerSequence.value += 1
    suggestions.value = response.followUpQuestions ?? []

    if (response.payload?.cardType === 'spot') {
      activeSpotId.value = response.payload.spotId
      activeRouteId.value = null
    } else if (response.payload?.cardType === 'route') {
      activeRouteId.value = response.payload.routeId
      activeSpotId.value = null
    } else {
      activeSpotId.value = null
      activeRouteId.value = null
    }
  }

  function stopPlayback() {
    isPlayingTts.value = false
  }

  function startPlayback() {
    isPlayingTts.value = true
  }

  function resetToAvatarFull() {
    stageState.value = 'AVATAR_FULL'
    activeSpotId.value = null
    activeRouteId.value = null
    payload.value = null
    currentAnswer.value = ''
    answerSequence.value = 0
    suggestions.value = []
    isPlayingTts.value = false
  }

  function dismissStageCard() {
    stageState.value = 'AVATAR_FULL'
    activeSpotId.value = null
    activeRouteId.value = null
    payload.value = null
  }

  return {
    stageState,
    scenicAreaId,
    activeSpotId,
    activeRouteId,
    payload,
    currentAnswer,
    answerSequence,
    suggestions,
    isPlayingTts,
    setScenicArea,
    applyChatResponse,
    startPlayback,
    stopPlayback,
    dismissStageCard,
    resetToAvatarFull,
  }
}
