<template>
  <main
    style="
      min-height: 100vh;
      background: linear-gradient(180deg, #020617 0%, #0f172a 100%);
      color: #fff;
      font-family: Arial, sans-serif;
    "
  >
    <section
      style="
        max-width: 430px;
        margin: 0 auto;
        height: 100vh;
        padding: 16px 14px 16px;
        display: flex;
        flex-direction: column;
        gap: 12px;
        box-sizing: border-box;
      "
    >
      <header style="display: flex; justify-content: space-between; align-items: center; gap: 12px;">
        <div>
          <div style="font-size: 12px; color: rgba(255,255,255,0.72);">AI 数字人导游</div>
          <h1 style="margin: 4px 0 0; font-size: 22px;">{{ currentScenic?.name }}</h1>
        </div>
        <button
          type="button"
          style="
            border: 1px solid rgba(255,255,255,0.16);
            background: rgba(255,255,255,0.08);
            color: #fff;
            border-radius: 999px;
            padding: 8px 12px;
            font-size: 12px;
            cursor: pointer;
            flex-shrink: 0;
          "
          @click="toggleScenic"
        >
          切换景区
        </button>
      </header>

      <div
        style="
          display: inline-flex;
          align-items: center;
          gap: 6px;
          padding: 4px;
          border: 1px solid rgba(255,255,255,0.12);
          background: rgba(255,255,255,0.06);
          border-radius: 999px;
          width: fit-content;
        "
      >
        <button
          v-for="option in guideAvatarOptions"
          :key="option.avatarKey"
          type="button"
          :style="{
            border: activeGuideAvatarId === option.avatarKey ? '1px solid rgba(251,191,36,0.68)' : '1px solid transparent',
            background: activeGuideAvatarId === option.avatarKey ? 'rgba(251,191,36,0.2)' : 'transparent',
            color: '#fff',
            borderRadius: '999px',
            padding: '8px 12px',
            fontSize: '12px',
            fontWeight: 700,
            cursor: 'pointer',
            minWidth: '72px',
          }"
          @click="selectGuideAvatar(option.avatarKey)"
        >
          {{ option.label }}
        </button>
      </div>

      <section
        :style="{
          position: 'relative',
          flex: 1,
          minHeight: '0',
          borderRadius: '28px',
          overflow: 'hidden',
          background: heroBackground,
          boxShadow: '0 28px 60px rgba(2, 6, 23, 0.44)',
        }"
      >
        <div
          style="
            position: absolute;
            inset: 0;
            background: linear-gradient(180deg, rgba(2,6,23,0.06) 0%, rgba(2,6,23,0.2) 32%, rgba(2,6,23,0.78) 100%);
          "
        />

        <div style="position: absolute; inset: 0; padding: 18px; box-sizing: border-box; display: flex; flex-direction: column;">
          <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 12px;">
            <div
              ref="languageMenuRef"
              style="position: relative;"
            >
              <button
                type="button"
                style="
                  display: inline-flex;
                  align-items: center;
                  gap: 6px;
                  min-width: 92px;
                  justify-content: space-between;
                  padding: 8px 12px;
                  border-radius: 999px;
                  background: rgba(15,23,42,0.54);
                  border: 1px solid rgba(255,255,255,0.14);
                  box-shadow: 0 10px 24px rgba(2, 6, 23, 0.22);
                  backdrop-filter: blur(12px);
                  color: #fff;
                  cursor: pointer;
                  font-size: 12px;
                  font-weight: 700;
                "
                @click="toggleLanguageMenu"
              >
                <span style="display: inline-flex; align-items: center; gap: 6px;">
                  <span style="font-size: 10px; color: rgba(255,255,255,0.58);">语言</span>
                  <span>{{ activeLanguageOption.label }}</span>
                </span>
                <span
                  :style="{
                    fontSize: '10px',
                    color: 'rgba(255,255,255,0.62)',
                    transform: languageMenuOpen ? 'rotate(180deg)' : 'rotate(0deg)',
                    transition: 'transform 0.18s ease',
                  }"
                >
                  ▾
                </span>
              </button>

              <Transition name="language-menu">
                <div
                  v-if="languageMenuOpen"
                  style="
                    position: absolute;
                    top: calc(100% + 6px);
                    left: 0;
                    min-width: 156px;
                    padding: 6px;
                    border-radius: 16px;
                    border: 1px solid rgba(255,255,255,0.14);
                    background: rgba(6,12,26,0.92);
                    backdrop-filter: blur(16px);
                    box-shadow: 0 18px 36px rgba(2, 6, 23, 0.32);
                    display: grid;
                    gap: 4px;
                    z-index: 40;
                    transform-origin: top left;
                  "
                >
                  <button
                    v-for="language in guideLanguageOptions"
                    :key="language.code"
                    type="button"
                    :style="{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      gap: '10px',
                      border: selectedResponseLanguage === language.code ? '1px solid rgba(96,165,250,0.72)' : '1px solid transparent',
                      background: selectedResponseLanguage === language.code ? 'rgba(59,130,246,0.18)' : 'rgba(255,255,255,0.03)',
                      color: '#fff',
                      borderRadius: '12px',
                      padding: '10px 11px',
                      fontSize: '12px',
                      fontWeight: 700,
                      cursor: 'pointer',
                      textAlign: 'left',
                    }"
                    @click="selectResponseLanguage(language.code)"
                  >
                    <span>{{ language.label }}</span>
                  </button>
                </div>
              </Transition>
            </div>

            <div style="display: grid; gap: 10px;">
              <button
                v-for="action in visibleModuleActions"
                :key="action.key"
                type="button"
                :style="{
                  border: chooserPanelKey === action.key ? '1px solid rgba(251,191,36,0.72)' : '1px solid rgba(255,255,255,0.16)',
                  background: chooserPanelKey === action.key ? 'rgba(251,191,36,0.22)' : 'rgba(15,23,42,0.34)',
                  color: '#fff',
                  borderRadius: '18px',
                  width: '76px',
                  minHeight: '68px',
                  padding: '10px 8px',
                  cursor: 'pointer',
                  backdropFilter: 'blur(12px)',
                  textAlign: 'center',
                }"
                @click="openChooser(action.key)"
              >
                <div style="font-size: 13px; font-weight: 700;">{{ action.label }}</div>
                <div style="margin-top: 4px; font-size: 11px; line-height: 1.4; color: rgba(255,255,255,0.7);">
                  {{ action.short }}
                </div>
              </button>
            </div>
          </div>

          <div :style="avatarWrapStyle">
            <AvatarStage
              :mode="avatarMode"
              :name="resolvedAvatarConfig.name"
              :image-url="resolvedAvatarConfig.stageImageUrl"
              :avatar-id="resolvedAvatarConfig.avatarKey"
              :hair-style="resolvedAvatarConfig.hairStyle"
              :costume-style="resolvedAvatarConfig.costumeStyle"
              :voice-name="resolvedAvatarConfig.voiceName"
              :human-mode="digitalHumanMode"
              :amplitude="digitalHumanAmplitude"
            />
          </div>

          <section
            v-if="chooserPanelKey"
            style="
              position: absolute;
              left: 0;
              right: 0;
              bottom: 128px;
              padding: 0 14px;
              box-sizing: border-box;
              z-index: 28;
            "
          >
            <div
              style="
                border: 1px solid rgba(255,255,255,0.12);
                background: rgba(2,6,23,0.78);
                border-radius: 26px 26px 22px 22px;
                padding: 14px;
                backdrop-filter: blur(16px);
                box-shadow: 0 18px 40px rgba(2, 6, 23, 0.34);
              "
            >
              <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; margin-bottom: 12px;">
                <div>
                  <div style="font-size: 11px; color: rgba(255,255,255,0.62);">{{ chooserMeta.eyebrow }}</div>
                  <h2 style="margin: 4px 0 0; font-size: 18px;">{{ chooserMeta.title }}</h2>
                </div>
                <button
                  type="button"
                  style="
                    border: 1px solid rgba(255,255,255,0.12);
                    background: rgba(255,255,255,0.06);
                    color: #fff;
                    width: 34px;
                    height: 34px;
                    border-radius: 999px;
                    cursor: pointer;
                    flex-shrink: 0;
                  "
                  @click="closeChooser"
                >
                  X
                </button>
              </div>

              <div style="display: grid; gap: 10px;">
                <button
                  v-for="item in chooserItems"
                  :key="item.id"
                  type="button"
                  style="
                    border: 1px solid rgba(255,255,255,0.12);
                    background: rgba(255,255,255,0.05);
                    color: #fff;
                    border-radius: 18px;
                    padding: 14px;
                    text-align: left;
                    cursor: pointer;
                  "
                  @click="chooseItem(item)"
                >
                  <div style="font-size: 15px; font-weight: 700;">{{ item.title }}</div>
                  <div v-if="item.subtitle" style="margin-top: 4px; font-size: 12px; color: rgba(255,255,255,0.66); line-height: 1.5;">
                    {{ item.subtitle }}
                  </div>
                </button>
              </div>
            </div>
          </section>

          <section
            v-if="hasStageCard"
            :style="stageCardWrapStyle"
          >
            <div style="display: flex; justify-content: flex-end; margin-bottom: 8px;">
              <button
                type="button"
                style="
                  border: 1px solid rgba(255,255,255,0.14);
                  background: rgba(15,23,42,0.7);
                  color: #fff;
                  width: 32px;
                  height: 32px;
                  border-radius: 999px;
                  cursor: pointer;
                "
                @click="closeStageCard"
              >
                ×
              </button>
            </div>
            <SpotDetailCard
              v-if="stage.stageState.value === 'PIP_INFO' && stage.payload.value?.cardType === 'spot'"
              :payload="stage.payload.value"
            />
            <RouteTimelineCard
              v-else-if="stage.stageState.value === 'MAP_ROUTE' && stage.payload.value?.cardType === 'route'"
              :payload="stage.payload.value"
            />
            <ServiceInfoCard
              v-else-if="stage.stageState.value === 'SERVICE_CARD' && stage.payload.value?.cardType === 'service'"
              :payload="stage.payload.value"
            />
          </section>

          <section
            v-if="!chooserPanelKey"
            :style="subtitlePanelWrapStyle"
          >
            <div
              ref="subtitlePanelRef"
              :style="subtitlePanelStyle"
            >
              <div :style="subtitleContentStyle">
                {{ subtitleDisplayText }}
              </div>
            </div>
          </section>

          <div
            style="
              position: absolute;
              left: 14px;
              right: 14px;
              bottom: 14px;
              z-index: 30;
            "
          >
            <BottomConsole
              v-model="draft"
              :input-mode="inputMode"
              :loading="loading"
              :busy="isPreparingTts"
              :can-interrupt="canInterruptPlayback"
              :error="error"
              :playback-status="playbackStatus"
              :playback-error="playbackError"
              :is-recording="recordingState === 'recording'"
              :is-pressing="recordingState === 'pressing' || recordingState === 'recording'"
              :voice-supported="voiceSupported"
              :live-transcript="liveTranscript"
              :voice-status="voiceStatus"
              @submit="submitQuestion"
              @toggle-mode="toggleInputMode"
              @quick-open="openDefaultChooser"
              @interrupt-playback="interruptPlaybackSmooth"
              @voice-press-start="handleVoicePressStart"
              @voice-press-end="handleVoicePressEnd"
              @voice-press-cancel="handleVoicePressCancel"
            />
          </div>
        </div>
      </section>
    </section>
  </main>
</template>

<script setup lang="ts">
import type { GuideAsrResponse, GuideAvatarAssetPackage, GuideBootstrapResponse } from '../../types/guide'
import AvatarStage from '../../components/guide/AvatarStage.vue'
import BottomConsole from '../../components/guide/BottomConsole.vue'
import RouteTimelineCard from '../../components/guide/RouteTimelineCard.vue'
import ServiceInfoCard from '../../components/guide/ServiceInfoCard.vue'
import SpotDetailCard from '../../components/guide/SpotDetailCard.vue'

type GuideModuleKey = 'route' | 'scenic' | 'spots' | 'service'
type RecordingState = 'idle' | 'pressing' | 'recording'

interface GuideModuleAction {
  key: GuideModuleKey
  label: string
  short: string
}

interface ChooserItem {
  id: string
  title: string
  subtitle: string
  prompt: string
  image: string
  scenicAreaId?: string
}

interface SpeechRecognitionLike {
  continuous: boolean
  interimResults: boolean
  lang: string
  onstart: null | (() => void)
  onresult: null | ((event: {
    resultIndex: number
    results: ArrayLike<ArrayLike<{ transcript: string }>>
  }) => void)
  onerror: null | ((event: { error?: string }) => void)
  onend: null | (() => void)
  start: () => void
  stop: () => void
}

type SpeechRecognitionCtor = new () => SpeechRecognitionLike

interface GuideTtsResponse {
  success?: boolean
  audioUrl?: string
  duration?: number
  streamSupported?: boolean
  streamToken?: string
  mimeType?: string
}

type VoiceInputMode = 'server-asr' | 'browser-speech' | 'unsupported'
type GuideLanguageOption = {
  code: 'zh-CN' | 'en-US' | 'ja-JP' | 'ko-KR'
  label: string
  shortLabel: string
}

const fallbackCover = 'https://images.unsplash.com/photo-1528127269322-539801943592?auto=format&fit=crop&w=1200&q=80'
const guideLanguageOptions: GuideLanguageOption[] = [
  { code: 'zh-CN', label: '中文', shortLabel: '中文' },
  { code: 'en-US', label: 'English', shortLabel: 'EN' },
  { code: 'ja-JP', label: '日本語', shortLabel: '日本語' },
  { code: 'ko-KR', label: '한국어', shortLabel: '한국어' },
]

const { data } = await useFetch<GuideBootstrapResponse>('/api/guide/bootstrap')
const bootstrap = computed(() => data.value)
const selectedGuideAvatarId = useState<string | null>('selected-guide-avatar-id', () => null)
const selectedResponseLanguage = useState<GuideLanguageOption['code']>('guide-response-language', () => 'zh-CN')
const languageMenuOpen = ref(false)

const draft = ref('')
const inputMode = ref<'voice' | 'text'>('voice')
const recordingState = ref<RecordingState>('idle')
const liveTranscript = ref('')
const subtitleText = ref('')
const subtitleHistory = ref<string[]>([])
const languageMenuRef = ref<HTMLElement | null>(null)
const subtitlePanelRef = ref<HTMLElement | null>(null)
const voiceStatus = ref('')

const { loading, error, sessionId, sendMessage, cancelPendingRequest } = useGuideChat()
const stage = useGuideStageStore()

const chooserPanelKey = ref<GuideModuleKey | null>(null)
const currentSelection = ref<ChooserItem | null>(null)

const speechRecognition = ref<SpeechRecognitionLike | null>(null)
const mediaRecorder = ref<MediaRecorder | null>(null)
const mediaStream = ref<MediaStream | null>(null)
const voiceSupported = ref(false)
const voiceInputMode = ref<VoiceInputMode>('unsupported')
const activeAudio = ref<HTMLAudioElement | null>(null)
let activeSpeechUtterance: SpeechSynthesisUtterance | null = null
const playbackRequestId = ref(0)
const isPreparingTts = ref(false)
const playbackStatus = ref('')
const playbackError = ref('')
let subtitleTimer: ReturnType<typeof setTimeout> | null = null
let subtitleAnimationFrame: number | null = null
let interruptHintTimer: ReturnType<typeof setTimeout> | null = null
let playbackStatusTimer: ReturnType<typeof setTimeout> | null = null
let recordedChunks: Blob[] = []
let mediaStopResolver: ((blob: Blob | null) => void) | null = null
let mediaRecordingCanceled = false

const guideAvatarOptions = computed<GuideAvatarAssetPackage[]>(() => bootstrap.value?.avatarOptions ?? [])
const activeLanguageOption = computed(() => {
  return guideLanguageOptions.find((item) => item.code === selectedResponseLanguage.value) ?? guideLanguageOptions[0]
})
const demoScriptItems = computed<DemoScriptItem[]>(() => {
  const scenicName = currentScenic.value?.name || '灵山胜境'

  if (selectedResponseLanguage.value === 'en-US') {
    return [
      {
        id: 'intro',
        title: '1. Quick Intro',
        subtitle: `Start with a short introduction to ${scenicName}`,
        prompt: `Please introduce ${scenicName} briefly for a first-time international visitor.`,
      },
      {
        id: 'highlight',
        title: '2. Must-See Highlight',
        subtitle: 'Ask for the landmark and why it matters',
        prompt: `What is the most iconic highlight in ${scenicName}, and why is it worth seeing?`,
      },
      {
        id: 'route',
        title: '3. Half-Day Route',
        subtitle: 'Show route planning ability',
        prompt: `Please recommend a half-day visiting route in ${scenicName} for a first-time visitor.`,
      },
      {
        id: 'tips',
        title: '4. Visitor Tips',
        subtitle: 'End with practical travel advice',
        prompt: `What practical tips should an overseas visitor know before visiting ${scenicName}?`,
      },
    ]
  }

  if (selectedResponseLanguage.value === 'ja-JP') {
    return [
      {
        id: 'intro',
        title: '1. 景区紹介',
        subtitle: `${scenicName}を短く紹介する`,
        prompt: `${scenicName}について、初めて来る観光客向けに簡単に紹介してください。`,
      },
      {
        id: 'highlight',
        title: '2. 見どころ',
        subtitle: '代表的な見どころを聞く',
        prompt: `${scenicName}で最も代表的な見どころは何ですか。おすすめの理由も教えてください。`,
      },
      {
        id: 'route',
        title: '3. 半日ルート',
        subtitle: '半日観光ルートを体験する',
        prompt: `${scenicName}を初めて訪れる人向けに、半日の観光ルートをおすすめしてください。`,
      },
      {
        id: 'tips',
        title: '4. 旅行アドバイス',
        subtitle: '実用的な案内で締める',
        prompt: `${scenicName}を訪れる前に知っておくと便利な旅行アドバイスを教えてください。`,
      },
    ]
  }

  if (selectedResponseLanguage.value === 'ko-KR') {
    return [
      {
        id: 'intro',
        title: '1. 경관 소개',
        subtitle: `${scenicName}을 짧게 소개하기`,
        prompt: `${scenicName}에 대해 처음 방문하는 관광객을 위해 간단히 소개해 주세요.`,
      },
      {
        id: 'highlight',
        title: '2. 핵심 볼거리',
        subtitle: '대표 명소와 이유 묻기',
        prompt: `${scenicName}에서 가장 대표적인 볼거리는 무엇이며, 왜 꼭 봐야 하나요?`,
      },
      {
        id: 'route',
        title: '3. 반나절 코스',
        subtitle: '반나절 관람 동선 추천',
        prompt: `${scenicName}을 처음 방문하는 사람에게 반나절 관람 코스를 추천해 주세요.`,
      },
      {
        id: 'tips',
        title: '4. 여행 팁',
        subtitle: '실용 정보로 마무리하기',
        prompt: `${scenicName}을 방문하기 전에 알아두면 좋은 실용적인 팁을 알려주세요.`,
      },
    ]
  }

  return [
    {
      id: 'intro',
      title: '1. 景区总览',
      subtitle: `先用一段话介绍${scenicName}`,
      prompt: `请为第一次来到${scenicName}的游客做一个简短介绍。`,
    },
    {
      id: 'highlight',
      title: '2. 核心看点',
      subtitle: '演示景点亮点讲解能力',
      prompt: `${scenicName}最值得重点看的景点是什么？为什么值得看？`,
    },
    {
      id: 'route',
      title: '3. 半日路线',
      subtitle: '演示路线规划与导览',
      prompt: `请推荐一条适合第一次来${scenicName}游客的半日游览路线。`,
    },
    {
      id: 'tips',
      title: '4. 游玩建议',
      subtitle: '最后展示实用服务能力',
      prompt: `第一次来${scenicName}游玩，有哪些实用建议和注意事项？`,
    },
  ]
})

const selectedGuideOption = computed(() => {
  return guideAvatarOptions.value.find((item) => item.avatarKey === selectedGuideAvatarId.value) ?? null
})

const activeGuideAvatarId = computed(() => {
  return selectedGuideAvatarId.value ?? bootstrap.value?.avatar.avatarKey ?? 'female_guide'
})

const resolvedAvatarConfig = computed<GuideAvatarAssetPackage>(() => {
  const bootstrapAvatar = bootstrap.value?.avatar
  const selectedOption = selectedGuideOption.value

  if (selectedOption) {
    return selectedOption
  }

  return bootstrapAvatar ?? {
    id: 'avatar-fallback',
    packageId: 'avatar_fallback',
    avatarKey: 'female_guide',
    profileKey: 'fallback',
    name: '灵犀导游',
    label: '默认导游',
    gender: 'female',
    appearanceName: '默认形象',
    costumeName: '导览服',
    hairStyle: 'default',
    costumeStyle: 'default',
    voiceId: 'voice_default',
    voiceName: '默认讲解声线',
    previewImageUrl: '/avatars/lingxi-placeholder.svg',
    stageImageUrl: '/avatars/lingxi-placeholder.svg',
    assets: {
      idle: { kind: 'image', url: '/avatars/lingxi-placeholder.svg' },
      listening: { kind: 'image', url: '/avatars/lingxi-placeholder.svg' },
      speaking: { kind: 'image', url: '/avatars/lingxi-placeholder.svg' },
      greeting: { kind: 'image', url: '/avatars/lingxi-placeholder.svg' },
    },
  }
})

const scenicAreas = computed(() => bootstrap.value?.scenicAreas ?? [])
const currentScenic = computed(() => {
  return scenicAreas.value.find((item) => item.id === stage.scenicAreaId.value) ?? scenicAreas.value[0]
})

const scenicCapabilities = computed<Record<string, GuideModuleKey[]>>(() => ({
  lingshan: ['route', 'scenic', 'spots', 'service'],
  nianhuawan: ['spots', 'service'],
}))

const allModuleActions: GuideModuleAction[] = [
  { key: 'route', label: '路线推荐', short: '先选路线名称' },
  { key: 'scenic', label: '景区介绍', short: '了解景区主题' },
  { key: 'spots', label: '景点详情', short: '先选景点名称' },
  { key: 'service', label: '实用服务', short: '开放票务演艺' },
]

const visibleModuleActions = computed(() => {
  const allowed = scenicCapabilities.value[stage.scenicAreaId.value] ?? ['spots', 'service']
  return allModuleActions.filter((item) => allowed.includes(item.key))
})

const scenicThemeTopics = computed<Record<string, Array<{ id: string, title: string, subtitle: string, prompt: string }>>>(() => ({
  lingshan: [
    {
      id: 'overview',
      title: '认识这个景区',
      subtitle: '先听灵山胜境的整体概况',
      prompt: '介绍一下灵山胜境',
    },
    {
      id: 'history',
      title: '历史文化',
      subtitle: '了解灵山胜境的佛教渊源与文化特色',
      prompt: '我想了解灵山胜境的历史文化',
    },
    {
      id: 'highlights',
      title: '必看亮点',
      subtitle: '第一次来，先快速了解最值得关注的看点',
      prompt: '灵山胜境有哪些必看亮点？',
    },
  ],
}))

const defaultSubtitle = computed(() => {
  return `你好，我是${resolvedAvatarConfig.value.name || '数字人导游'}。你可以按住说话，也可以切换到键盘输入。`
})

const chooserMeta = computed(() => {
  const meta: Record<GuideModuleKey, { title: string, eyebrow: string, subtitle: string }> = {
    route: {
      title: '路线推荐',
      eyebrow: '先选路线，再听我讲',
      subtitle: '你可以点一条路线，也可以直接说你想要哪种游览路线。',
    },
    scenic: {
      title: '景区介绍',
      eyebrow: '当前景区主题',
      subtitle: '这里展示当前景区的介绍主题，方便你一键进入讲解。',
    },
    spots: {
      title: '景点详情',
      eyebrow: '先选景点，再进入讲解',
      subtitle: '选一个景点，我会继续在主舞台里讲给你听。',
    },
    service: {
      title: '实用服务',
      eyebrow: '先选服务项，再继续追问',
      subtitle: '开放时间、票务和演艺这些内容都可以从这里进入。',
    },
  }

  if (!chooserPanelKey.value) {
    return {
      title: currentScenic.value?.name || '数字导览',
      eyebrow: '待机中',
      subtitle: defaultSubtitle.value,
    }
  }

  return meta[chooserPanelKey.value]
})

const chooserItems = computed<ChooserItem[]>(() => {
  const scenicCover = currentScenic.value?.coverImage || fallbackCover

  if (chooserPanelKey.value === 'route') {
    return (bootstrap.value?.featuredRoutes ?? [])
      .filter((item) => item.scenicAreaId === stage.scenicAreaId.value)
      .map((item) => ({
        id: item.id,
        title: item.name,
        subtitle: `${Math.max(1, Math.round(item.estimatedDurationMinutes / 60))} 小时左右，点开后我会直接讲这条路线`,
        prompt: `我想了解${item.name}`,
        image: scenicCover,
        scenicAreaId: item.scenicAreaId,
      }))
  }

  if (chooserPanelKey.value === 'scenic') {
    return (scenicThemeTopics.value[stage.scenicAreaId.value] ?? []).map((item) => ({
      id: item.id,
      title: item.title,
      subtitle: item.subtitle,
      prompt: item.prompt,
      image: scenicCover,
      scenicAreaId: stage.scenicAreaId.value,
    }))
  }

  if (chooserPanelKey.value === 'spots') {
    return (bootstrap.value?.hotSpots ?? [])
      .filter((item) => item.scenicAreaId === stage.scenicAreaId.value)
      .map((item) => ({
        id: item.id,
        title: item.name,
        subtitle: '点开后我会直接开始讲这个景点',
        prompt: `介绍一下${item.name}`,
        image: item.image || scenicCover,
        scenicAreaId: item.scenicAreaId,
      }))
  }

  if (chooserPanelKey.value === 'service') {
    return [
      {
        id: 'opening',
        title: '开放时间',
        subtitle: '想知道当前景区什么时候开放',
        prompt: `${currentScenic.value?.name || '景区'}今天开放时间是什么？`,
        image: scenicCover,
        scenicAreaId: stage.scenicAreaId.value,
      },
      {
        id: 'ticket',
        title: '门票票务',
        subtitle: '看看门票和优惠信息',
        prompt: `${currentScenic.value?.name || '景区'}门票票务信息是什么？`,
        image: scenicCover,
        scenicAreaId: stage.scenicAreaId.value,
      },
      {
        id: 'performance',
        title: '演艺安排',
        subtitle: '了解今天有哪些值得卡时间的演出',
        prompt: `${currentScenic.value?.name || '景区'}今天有哪些演艺安排？`,
        image: scenicCover,
        scenicAreaId: stage.scenicAreaId.value,
      },
    ]
  }

  return []
})

const heroImage = computed(() => currentSelection.value?.image || currentScenic.value?.coverImage || fallbackCover)
const heroBackground = computed(() => `linear-gradient(180deg, rgba(15,23,42,0.06), rgba(15,23,42,0.18)), url('${heroImage.value}') center/cover`)

const hasStageCard = computed(() => {
  if (chooserPanelKey.value) {
    return false
  }

  if (stage.stageState.value === 'PIP_INFO' && stage.payload.value?.cardType === 'spot') {
    return true
  }

  if (stage.stageState.value === 'MAP_ROUTE' && stage.payload.value?.cardType === 'route') {
    return true
  }

  if (stage.stageState.value === 'SERVICE_CARD' && stage.payload.value?.cardType === 'service') {
    return true
  }

  return false
})

const avatarMode = computed<'full' | 'medium' | 'pip'>(() => {
  if (chooserPanelKey.value) {
    return 'medium'
  }

  if (stage.stageState.value === 'PIP_INFO') {
    return 'medium'
  }

  if (stage.stageState.value === 'MAP_ROUTE' || stage.stageState.value === 'SERVICE_CARD') {
    return 'pip'
  }

  return 'full'
})

const avatarWrapStyle = computed(() => {
  const base = {
    position: 'absolute' as const,
    left: '18px',
    right: '18px',
    top: '118px',
    display: 'flex',
    transition: 'all 0.3s ease',
    zIndex: 10,
  }

  if (stage.stageState.value === 'MAP_ROUTE' || stage.stageState.value === 'SERVICE_CARD') {
    return {
      ...base,
      alignItems: 'flex-start',
      justifyContent: 'flex-start',
      bottom: '226px',
      paddingLeft: '6px',
    }
  }

  return {
    ...base,
    alignItems: 'center',
    justifyContent: 'center',
    bottom: hasStageCard.value ? '296px' : '188px',
  }
})

const stageCardWrapStyle = computed(() => ({
  position: 'absolute',
  left: '14px',
  right: '14px',
  bottom: '208px',
  zIndex: 18,
  maxHeight: stage.stageState.value === 'PIP_INFO' ? '24%' : '30%',
  overflow: 'auto',
}))

const subtitlePanelWrapStyle = computed(() => ({
  position: 'absolute',
  left: '14px',
  right: '14px',
  bottom: '126px',
  zIndex: 26,
}))

const subtitlePanelStyle = computed(() => ({
  border: '1px solid rgba(255,255,255,0.12)',
  background: 'rgba(15,23,42,0.72)',
  borderRadius: '18px',
  padding: '12px 14px',
  minHeight: '82px',
  maxHeight: '82px',
  overflowY: 'auto' as const,
  boxShadow: '0 14px 32px rgba(2, 6, 23, 0.24)',
  backdropFilter: 'blur(14px)',
}))

const subtitleContentStyle = computed(() => ({
  fontSize: '13px',
  lineHeight: '1.6',
  color: 'rgba(255,255,255,0.92)',
  whiteSpace: 'pre-wrap' as const,
  wordBreak: 'break-word' as const,
}))

const subtitleDisplayText = computed(() => {
  if (subtitleHistory.value.length > 0) {
    return subtitleHistory.value.join('\n')
  }

  return subtitleText.value
})

const heroTitle = computed(() => {
  if (currentSelection.value) {
    return currentSelection.value.title
  }

  if (chooserPanelKey.value) {
    return chooserMeta.value.title
  }

  if (stage.payload.value?.cardType === 'spot') {
    return stage.payload.value.spotName
  }

  if (stage.payload.value?.cardType === 'route') {
    return stage.payload.value.routeName
  }

  if (stage.payload.value?.cardType === 'service') {
    return stage.payload.value.title
  }

  return currentScenic.value?.name || '数字导览'
})

const canInterruptPlayback = computed(() => {
  return isPreparingTts.value || stage.isPlayingTts.value
})

const digitalHumanMode = computed<'idle' | 'listening' | 'speaking'>(() => {
  if (recordingState.value === 'pressing' || recordingState.value === 'recording') {
    return 'listening'
  }

  if (stage.isPlayingTts.value) {
    return 'speaking'
  }

  return 'idle'
})

const digitalHumanAmplitude = computed(() => {
  if (digitalHumanMode.value !== 'speaking') {
    return 0
  }

  const segments = splitSubtitleSegments(subtitleText.value)
  if (!segments.length) {
    return 0.42
  }

  const activeSegment = segments[segments.length - 1] ?? ''
  const normalizedLength = Math.min(activeSegment.length / 18, 1)

  if (normalizedLength >= 0.72) {
    return 0.82
  }

  if (normalizedLength >= 0.34) {
    return 0.52
  }

  return 0.26
})

const stageBadgeLabel = computed(() => {
  if (recordingState.value === 'recording') {
    return '聆听中'
  }

  if (loading.value) {
    return '思考中'
  }

  if (isPreparingTts.value) {
    return '语音合成中'
  }

  if (stage.isPlayingTts.value) {
    return '讲解中'
  }

  if (stage.stageState.value === 'MAP_ROUTE') {
    return '路线讲解'
  }

  if (stage.stageState.value === 'SERVICE_CARD') {
    return '服务解答'
  }

  if (stage.stageState.value === 'PIP_INFO') {
    return '景点讲解'
  }

  if (chooserPanelKey.value) {
    return '选择中'
  }

  return '待机中'
})

watch(bootstrap, (value) => {
  if (value?.defaultScenicAreaId) {
    stage.setScenicArea(value.defaultScenicAreaId)
  }
}, { immediate: true })

watch(() => stage.scenicAreaId.value, () => {
  cancelPendingRequest()
  stopActivePlayback()
  clearInterruptHintTimer()
  clearPlaybackStatusTimer()
  speechRecognition.value?.stop()
  cleanupMediaCapture()
  recordingState.value = 'idle'
  draft.value = ''
  liveTranscript.value = ''
  subtitleHistory.value = []
  chooserPanelKey.value = null
  currentSelection.value = null
  voiceStatus.value = inputMode.value === 'voice' && !voiceSupported.value
    ? '当前浏览器暂不支持语音输入，请切换到键盘输入。'
    : ''
  playbackStatus.value = ''
  playbackError.value = ''
  subtitleText.value = defaultSubtitle.value
})

watch(() => stage.answerSequence.value, async (sequence) => {
  if (sequence <= 0) {
    return
  }

  const value = stage.currentAnswer.value
  clearInterruptHintTimer()
  clearPlaybackStatusTimer()
  if (value?.trim()) {
    await playAnswerWithTts(value)
    return
  }

  if (chooserPanelKey.value) {
    subtitleText.value = chooserMeta.value.subtitle
    return
  }

  subtitleText.value = defaultSubtitle.value
})

watch(chooserPanelKey, (value) => {
  clearInterruptHintTimer()
  clearPlaybackStatusTimer()
  if (value) {
    subtitleText.value = chooserMeta.value.subtitle
  } else if (!stage.currentAnswer.value) {
    subtitleText.value = defaultSubtitle.value
  }
})

onMounted(() => {
  subtitleText.value = defaultSubtitle.value
  setupVoiceInput()
  document.addEventListener('pointerdown', handleDocumentPointerDown)
})

onBeforeUnmount(() => {
  document.removeEventListener('pointerdown', handleDocumentPointerDown)
  stopActivePlayback()
  clearSubtitleTimer()
  clearInterruptHintTimer()
  clearPlaybackStatusTimer()
  speechRecognition.value?.stop()
  cleanupMediaCapture()
})

function setupVoiceInput() {
  if (supportsServerAsrRecording()) {
    voiceInputMode.value = 'server-asr'
    voiceSupported.value = true
    voiceStatus.value = ''
    return
  }

  setupSpeechRecognition()
}

function setupSpeechRecognition() {
  const recognitionCtor = getSpeechRecognitionCtor()
  if (!recognitionCtor) {
    voiceInputMode.value = 'unsupported'
    voiceSupported.value = false
    voiceStatus.value = '当前浏览器暂不支持语音输入，请切换到键盘输入。'
    return
  }

  voiceInputMode.value = 'browser-speech'
  voiceSupported.value = true
  voiceStatus.value = ''

  const recognition = new recognitionCtor()
  recognition.continuous = true
  recognition.interimResults = true
  recognition.lang = selectedResponseLanguage.value

  recognition.onstart = () => {
    recordingState.value = 'recording'
    voiceStatus.value = '正在聆听，请继续说话。'
    liveTranscript.value = ''
  }

  recognition.onresult = (event) => {
    let transcript = ''
    for (let index = event.resultIndex; index < event.results.length; index += 1) {
      transcript += event.results[index]?.[0]?.transcript ?? ''
    }

    liveTranscript.value = transcript.trim()
    if (liveTranscript.value) {
      voiceStatus.value = ''
    }
  }

  recognition.onerror = (event) => {
    recordingState.value = 'idle'
    voiceStatus.value = resolveVoiceErrorMessage(event.error)
  }

  recognition.onend = () => {
    if (recordingState.value !== 'idle') {
      recordingState.value = 'idle'
    }
  }

  speechRecognition.value = recognition
}

watch(selectedResponseLanguage, (value) => {
  if (speechRecognition.value) {
    speechRecognition.value.lang = value
  }
})

function supportsServerAsrRecording() {
  if (!import.meta.client) {
    return false
  }

  return typeof window.MediaRecorder !== 'undefined'
    && typeof navigator.mediaDevices?.getUserMedia === 'function'
}

function resolveRecorderMimeType() {
  if (!import.meta.client || typeof window.MediaRecorder === 'undefined') {
    return ''
  }

  const candidates = [
    'audio/webm;codecs=opus',
    'audio/webm',
    'audio/mp4',
    'audio/ogg;codecs=opus',
  ]

  return candidates.find((item) => window.MediaRecorder.isTypeSupported?.(item)) ?? ''
}

function cleanupMediaCapture() {
  mediaRecorder.value = null
  recordedChunks = []

  if (mediaStream.value) {
    mediaStream.value.getTracks().forEach((track) => track.stop())
    mediaStream.value = null
  }
}

async function beginServerAsrRecording() {
  if (!import.meta.client) {
    return
  }

  const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
  const mimeType = resolveRecorderMimeType()
  const recorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream)

  mediaStream.value = stream
  mediaRecorder.value = recorder
  recordedChunks = []
  mediaRecordingCanceled = false

  recorder.ondataavailable = (event) => {
    if (event.data.size > 0) {
      recordedChunks.push(event.data)
    }
  }

  recorder.onerror = () => {
    recordingState.value = 'idle'
    voiceStatus.value = '录音暂时不可用，请稍后再试。'
  }

  recorder.onstart = () => {
    recordingState.value = 'recording'
    voiceStatus.value = '正在录音，请继续说话。'
    liveTranscript.value = ''
  }

  recorder.onstop = () => {
    const blob = !mediaRecordingCanceled && recordedChunks.length > 0
      ? new Blob(recordedChunks, { type: recorder.mimeType || mimeType || 'audio/webm' })
      : null

    cleanupMediaCapture()
    mediaStopResolver?.(blob)
    mediaStopResolver = null
  }

  recorder.start()
}

async function stopServerAsrRecording(cancel = false) {
  const recorder = mediaRecorder.value
  if (!recorder) {
    return null
  }

  mediaRecordingCanceled = cancel

  return await new Promise<Blob | null>((resolve) => {
    mediaStopResolver = resolve

    if (recorder.state === 'inactive') {
      cleanupMediaCapture()
      mediaStopResolver = null
      resolve(null)
      return
    }

    recorder.stop()
  })
}

function resolveAudioFileExtension(mimeType: string) {
  if (mimeType.includes('mp4')) {
    return 'm4a'
  }

  if (mimeType.includes('ogg')) {
    return 'ogg'
  }

  return 'webm'
}

async function transcribeRecordedAudio(audioBlob: Blob) {
  const formData = new FormData()
  formData.append('audio', audioBlob, `guide-input.${resolveAudioFileExtension(audioBlob.type)}`)
  formData.append('scenicAreaId', stage.scenicAreaId.value)
  formData.append('language', selectedResponseLanguage.value)

  if (sessionId.value) {
    formData.append('sessionId', sessionId.value)
  }

  const response = await $fetch<GuideAsrResponse>('/api/guide/asr', {
    method: 'POST',
    body: formData,
  })

  return response.text?.trim() ?? ''
}

function resolveRequestErrorMessage(
  error: unknown,
  fallback: string,
  statusMessageMap?: Record<number, string>,
) {
  if (error && typeof error === 'object') {
    const maybeError = error as {
      statusCode?: number
      data?: { message?: string, detail?: string, error?: string }
      statusMessage?: string
      message?: string
    }

    if (maybeError.statusCode && statusMessageMap?.[maybeError.statusCode]) {
      return statusMessageMap[maybeError.statusCode]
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

function getSpeechRecognitionCtor(): SpeechRecognitionCtor | null {
  if (!import.meta.client) {
    return null
  }

  const recognitionCtor = (window as unknown as {
    SpeechRecognition?: SpeechRecognitionCtor
    webkitSpeechRecognition?: SpeechRecognitionCtor
  }).SpeechRecognition
    ?? (window as unknown as { webkitSpeechRecognition?: SpeechRecognitionCtor }).webkitSpeechRecognition

  return recognitionCtor ?? null
}

function resolveVoiceErrorMessage(errorCode?: string) {
  switch (errorCode) {
    case 'not-allowed':
    case 'service-not-allowed':
      return '麦克风权限未开启，请允许浏览器使用麦克风。'
    case 'audio-capture':
      return '没有检测到可用麦克风，请检查设备。'
    case 'no-speech':
      return '我刚才没有听到内容，可以再试一次。'
    case 'network':
      return '语音识别暂时不可用，请稍后再试。'
    case 'aborted':
      return '本次语音输入已取消。'
    default:
      return '语音识别暂时出了点问题，请改用键盘输入或稍后再试。'
  }
}

function clearSubtitleTimer() {
  if (subtitleTimer) {
    clearTimeout(subtitleTimer)
    subtitleTimer = null
  }
  if (subtitleAnimationFrame !== null && import.meta.client) {
    cancelAnimationFrame(subtitleAnimationFrame)
    subtitleAnimationFrame = null
  }
}

function scrollSubtitlePanelToBottom() {
  nextTick(() => {
    if (!subtitlePanelRef.value) {
      return
    }

    subtitlePanelRef.value.scrollTop = subtitlePanelRef.value.scrollHeight
  })
}

function clearInterruptHintTimer() {
  if (interruptHintTimer) {
    clearTimeout(interruptHintTimer)
    interruptHintTimer = null
  }
}

function clearPlaybackStatusTimer() {
  if (playbackStatusTimer) {
    clearTimeout(playbackStatusTimer)
    playbackStatusTimer = null
  }
}

function resolveIdleSubtitle() {
  if (chooserPanelKey.value) {
    return chooserMeta.value.subtitle
  }

  return defaultSubtitle.value
}

function queueIdleSubtitleRestore(delay = 1200) {
  clearInterruptHintTimer()
  interruptHintTimer = setTimeout(() => {
    interruptHintTimer = null

    if (loading.value || isPreparingTts.value || stage.isPlayingTts.value) {
      return
    }

    subtitleText.value = resolveIdleSubtitle()
  }, delay)
}

function queuePlaybackStatusClear(delay = 1200) {
  clearPlaybackStatusTimer()
  playbackStatusTimer = setTimeout(() => {
    playbackStatusTimer = null

    if (loading.value || isPreparingTts.value || stage.isPlayingTts.value) {
      return
    }

    playbackStatus.value = ''
  }, delay)
}

function stopActiveAudio() {
  if (import.meta.client && 'speechSynthesis' in window) {
    window.speechSynthesis.cancel()
  }
  activeSpeechUtterance = null

  if (!activeAudio.value) {
    return
  }

  activeAudio.value.pause()
  activeAudio.value.currentTime = 0
  activeAudio.value.oncanplay = null
  activeAudio.value.onplay = null
  activeAudio.value.onplaying = null
  activeAudio.value.onwaiting = null
  activeAudio.value.onended = null
  activeAudio.value.onerror = null
  activeAudio.value = null
}

function resolveBrowserSpeechVoice() {
  if (!import.meta.client || !('speechSynthesis' in window)) {
    return null
  }

  const voices = window.speechSynthesis.getVoices()
  const targetVoiceId = resolvedAvatarConfig.value.voiceId.toLowerCase()
  const targetVoiceName = resolvedAvatarConfig.value.voiceName.toLowerCase()
  const targetGender = resolvedAvatarConfig.value.gender === 'male' ? 'male' : 'female'
  const preferredLanguage = selectedResponseLanguage.value.toLowerCase()

  const scoredVoices = voices
    .map((voice) => ({
      voice,
      score: scoreBrowserVoice(voice, targetVoiceId, targetVoiceName, targetGender, preferredLanguage),
    }))
    .sort((left, right) => right.score - left.score)

  return scoredVoices[0]?.voice ?? null
}

function scoreBrowserVoice(
  voice: SpeechSynthesisVoice,
  targetVoiceId: string,
  targetVoiceName: string,
  targetGender: 'female' | 'male',
  preferredLanguage: string,
) {
  const name = voice.name.toLowerCase()
  const lang = (voice.lang || '').toLowerCase()
  let score = 0

  if (lang.startsWith(preferredLanguage)) {
    score += 72
  } else if (preferredLanguage.startsWith('zh') && lang.startsWith('zh-cn')) {
    score += 60
  } else if (preferredLanguage.startsWith('zh') && lang.startsWith('zh')) {
    score += 42
  }

  if (voice.localService) {
    score += 12
  }

  if (targetGender === 'female' || targetVoiceId.includes('female') || targetVoiceName.includes('女')) {
    if (/(female|woman|girl|xiaoxiao|xiaoyi|xiaohan|tingting|huihui|mei|jia|女)/.test(name)) {
      score += 18
    }
  }

  if (targetGender === 'male' || targetVoiceId.includes('male') || targetVoiceName.includes('男')) {
    if (/(male|man|boy|yunxi|yunjian|yunyang|kangkang|男)/.test(name)) {
      score += 18
    }
  }

  if (targetVoiceId.includes('warm') || targetVoiceName.includes('温暖')) {
    if (/(xiaoxiao|xiaoyi|huihui|meijia|mei-jia|warm|friendly)/.test(name)) {
      score += 14
    }
  }

  if (targetVoiceId.includes('steady') || targetVoiceName.includes('沉稳')) {
    if (/(yunxi|yunjian|steady|calm|serious)/.test(name)) {
      score += 14
    }
  }

  if (/xiaoxiao|yunxi|yunjian|xiaoyi|huihui|zh-cn|chinese/.test(name)) {
    score += 8
  }

  return score
}

function prepareSpeechNarration(text: string) {
  return text
    .replace(/\r\n/g, '\n')
    .replace(/\n{2,}/g, '。 ')
    .replace(/\n/g, '，')
    .replace(/：/g, '，')
    .replace(/；/g, '。 ')
    .replace(/，另外/g, '。 另外')
    .replace(/，再看一个点/g, '。 再看一个点')
    .replace(/，再补一句/g, '。 再补一句')
    .replace(/，如果你/g, '。 如果你')
    .replace(/\s+/g, ' ')
    .trim()
}

function playAnswerWithBrowserSpeech(text: string, playbackId: number) {
  if (!import.meta.client || !('speechSynthesis' in window) || typeof SpeechSynthesisUtterance === 'undefined') {
    return false
  }

  const speechText = prepareSpeechNarration(text)
  const utterance = new SpeechSynthesisUtterance(speechText)
  const voice = resolveBrowserSpeechVoice()
  activeSpeechUtterance = utterance

  utterance.lang = voice?.lang || selectedResponseLanguage.value
  utterance.rate = 1
  utterance.pitch = 1.18
  utterance.volume = 1
  if (voice) {
    utterance.voice = voice
  }

  const historyIndex = subtitleHistory.value.length
  subtitleHistory.value.push('')
  subtitleText.value = ''
  scrollSubtitlePanelToBottom()

  utterance.onstart = () => {
    if (playbackRequestId.value !== playbackId) {
      return
    }
    isPreparingTts.value = false
    playbackStatus.value = '正在播放语音讲解。'
    stage.startPlayback()
  }

  utterance.onboundary = (event) => {
    if (playbackRequestId.value !== playbackId) {
      return
    }
    const safeIndex = Math.max(0, Math.min(event.charIndex, speechText.length))
    const partialText = speechText.slice(0, safeIndex) || speechText.slice(0, 1)
    subtitleHistory.value[historyIndex] = partialText
    subtitleText.value = partialText
    scrollSubtitlePanelToBottom()
  }

  utterance.onend = () => {
    if (playbackRequestId.value !== playbackId) {
      return
    }
    subtitleHistory.value[historyIndex] = text
    subtitleText.value = text
    scrollSubtitlePanelToBottom()
    playbackStatus.value = ''
    stage.stopPlayback()
    activeSpeechUtterance = null
  }

  utterance.onerror = () => {
    if (playbackRequestId.value !== playbackId) {
      return
    }
    activeSpeechUtterance = null
    playbackError.value = '浏览器语音朗读失败，已切换到备用语音服务。'
  }

  window.speechSynthesis.cancel()
  window.speechSynthesis.speak(utterance)
  return true
}

function stopActivePlayback() {
  playbackRequestId.value += 1
  isPreparingTts.value = false
  playbackStatus.value = ''
  playbackError.value = ''
  stopActiveAudio()
  clearSubtitleTimer()
  clearInterruptHintTimer()
  clearPlaybackStatusTimer()
  stage.stopPlayback()
}

function interruptPlayback() {
  if (!canInterruptPlayback.value) {
    return
  }

  stopActivePlayback()
  voiceStatus.value = ''
  playbackStatus.value = '当前讲解已停止。'
  playbackError.value = ''
}

function interruptPlaybackWithFeedback() {
  if (!canInterruptPlayback.value) {
    return
  }

  stopActivePlayback()
  voiceStatus.value = ''
  subtitleHistory.value = []
  subtitleText.value = '当前讲解已停止，你可以继续提问，或重新开始语音输入。'
  playbackStatus.value = '当前讲解已停止。'
  playbackError.value = ''
}

function interruptPlaybackSmooth() {
  if (!canInterruptPlayback.value) {
    return
  }

  stopActivePlayback()
  voiceStatus.value = ''
  subtitleHistory.value = []
  subtitleText.value = '讲解已停止，你可以继续提问。'
  playbackStatus.value = '当前讲解已停止。'
  playbackError.value = ''
  queueIdleSubtitleRestore()
  queuePlaybackStatusClear()
}

function splitSubtitleSegments(text: string) {
  const normalized = text.replace(/\s+/g, ' ').trim()
  if (!normalized) {
    return []
  }

  const primarySegments = normalized.match(/[^。！？!?；;]+[。！？!?；;]?/g) ?? [normalized]
  const result: string[] = []

  for (const segment of primarySegments) {
    const trimmed = segment.trim()
    if (!trimmed) {
      continue
    }

    if (trimmed.length <= 28) {
      result.push(trimmed)
      continue
    }

    const softSegments = trimmed.match(/[^，,、]+[，,、]?/g) ?? [trimmed]
    result.push(...softSegments.map((item) => item.trim()).filter(Boolean))
  }

  return result
}

function normalizeNarrationText(text: string) {
  return text
    .replace(/\r\n/g, '\n')
    .replace(/\n+/g, '\n')
    .replace(/^\s*\d+\.\s*/gm, '')
    .replace(/^[*-]\s*/gm, '')
    .replace(/\s+/g, ' ')
    .trim()
}

function estimateSubtitleDurationSeconds(text: string) {
  const compactText = text.replace(/\s+/g, '')
  if (!compactText) {
    return 0
  }

  const normalizedLanguage = selectedResponseLanguage.value.toLowerCase()
  const charactersPerSecond = normalizedLanguage.startsWith('en')
    ? 12
    : normalizedLanguage.startsWith('ja') || normalizedLanguage.startsWith('ko')
      ? 7
      : 6

  return Math.max(compactText.length / charactersPerSecond, 2.4)
}

function buildProgressiveSubtitleText(text: string, progress: number) {
  const normalizedText = text.trim()
  if (!normalizedText) {
    return ''
  }

  if (progress >= 1) {
    return normalizedText
  }

  const clampedProgress = Math.max(0, progress)
  const visibleLength = Math.max(1, Math.round(normalizedText.length * clampedProgress))
  return normalizedText.slice(0, visibleLength)
}

function buildSubtitleDelays(segments: string[], durationSeconds?: number) {
  if (!segments.length) {
    return []
  }

  const totalDurationMs = durationSeconds && durationSeconds > 0
    ? durationSeconds * 1000
    : 0

  if (!totalDurationMs) {
    return segments.map((segment) => {
      const base = 360
      const dynamic = Math.min(segment.length * 36, 900)
      return base + dynamic
    })
  }

  const weightedLengths = segments.map((segment) => Math.max(segment.replace(/[，。！？；、,!?;\s]/g, '').length, 1))
  const totalWeight = weightedLengths.reduce((sum, value) => sum + value, 0)
  const minDelay = 260
  const rawDelays = weightedLengths.map((weight) => Math.max((weight / totalWeight) * totalDurationMs, minDelay))
  const sumDelay = rawDelays.reduce((sum, value) => sum + value, 0)
  const scale = sumDelay > 0 ? totalDurationMs / sumDelay : 1

  return rawDelays.map((delay) => Math.max(delay * scale, minDelay))
}

function playSubtitle(
  text: string,
  options?: {
    durationSeconds?: number
    onStart?: () => void
    onComplete?: () => void
  },
) {
  clearSubtitleTimer()
  const narrationText = normalizeNarrationText(text)
  const historyIndex = subtitleHistory.value.length
  subtitleHistory.value.push('')
  subtitleText.value = ''
  scrollSubtitlePanelToBottom()

  if (!narrationText) {
    options?.onComplete?.()
    return
  }

  const totalDurationMs = Math.max((options?.durationSeconds ?? estimateSubtitleDurationSeconds(narrationText)) * 1000, 800)
  const startTime = Date.now()
  options?.onStart?.()

  const tick = () => {
    const elapsedMs = Date.now() - startTime
    const progress = Math.min(elapsedMs / totalDurationMs, 1)
    const partialText = buildProgressiveSubtitleText(narrationText, progress)
    subtitleHistory.value[historyIndex] = partialText
    subtitleText.value = partialText
    scrollSubtitlePanelToBottom()

    if (progress < 1) {
      subtitleTimer = setTimeout(tick, 48)
      return
    }

    subtitleTimer = null
    options?.onComplete?.()
  }

  tick()
}

function playSubtitleSynced(
  audio: HTMLAudioElement,
  text: string,
  options?: {
    durationSeconds?: number
    leadInMs?: number
    onStart?: () => void
    onComplete?: () => void
  },
) {
  clearSubtitleTimer()
  const narrationText = normalizeNarrationText(text)
  const durationSeconds = options?.durationSeconds && options.durationSeconds > 0
    ? options.durationSeconds
    : (Number.isFinite(audio.duration) && audio.duration > 0 ? audio.duration : estimateSubtitleDurationSeconds(narrationText))
  const totalDurationMs = Math.max((durationSeconds ?? estimateSubtitleDurationSeconds(narrationText)) * 1000, 800)

  const historyIndex = subtitleHistory.value.length
  subtitleHistory.value.push('')
  subtitleText.value = ''
  scrollSubtitlePanelToBottom()

  if (!narrationText) {
    options?.onComplete?.()
    return
  }

  const leadInMs = options?.leadInMs ?? 220
  let started = false
  let lastVisibleLength = -1

  const tick = () => {
    if (activeAudio.value !== audio) {
      subtitleAnimationFrame = null
      return
    }

    const elapsedMs = Math.max((audio.currentTime * 1000) - leadInMs, 0)
    if (elapsedMs > 0 && !started) {
      started = true
      options?.onStart?.()
    }

    const progress = Math.min(elapsedMs / totalDurationMs, 1)
    const partialText = buildProgressiveSubtitleText(narrationText, progress)
    if (partialText.length !== lastVisibleLength && partialText) {
      subtitleHistory.value[historyIndex] = partialText
      subtitleText.value = partialText
      scrollSubtitlePanelToBottom()
      lastVisibleLength = partialText.length
    }

    if (audio.ended) {
      subtitleHistory.value[historyIndex] = narrationText
      subtitleText.value = narrationText
      scrollSubtitlePanelToBottom()
      subtitleAnimationFrame = null
      options?.onComplete?.()
      return
    }

    subtitleAnimationFrame = requestAnimationFrame(tick)
  }

  subtitleAnimationFrame = requestAnimationFrame(tick)
}

function startSubtitleFallback(playbackId: number, text: string, message: string) {
  const narrationText = normalizeNarrationText(text)
  isPreparingTts.value = false
  playbackStatus.value = ''
  playbackError.value = message

  if (playbackRequestId.value !== playbackId) {
    return
  }

  playSubtitle(narrationText, {
    onStart: () => {
      playbackError.value = message
      stage.startPlayback()
    },
    onComplete: () => {
      if (playbackRequestId.value !== playbackId) {
        return
      }

      playbackStatus.value = ''
      stage.stopPlayback()
    },
  })
}

async function playAnswerWithTts(text: string) {
  const narrationText = normalizeNarrationText(text)
  const playbackId = playbackRequestId.value + 1
  playbackRequestId.value = playbackId
  isPreparingTts.value = true
  playbackStatus.value = '正在生成语音讲解。'
  playbackError.value = ''
  stopActiveAudio()
  clearSubtitleTimer()
  subtitleText.value = '正在准备语音讲解，请稍候。'

  try {
    const response = await $fetch<GuideTtsResponse>('/api/guide/tts', {
      method: 'POST',
      body: {
        text: narrationText,
        voiceId: resolvedAvatarConfig.value.voiceId,
        language: selectedResponseLanguage.value,
        sessionId: sessionId.value,
        stream: false,
      },
    })

    if (playbackRequestId.value !== playbackId) {
      isPreparingTts.value = false
      playbackStatus.value = ''
      return
    }

    if (response.audioUrl && import.meta.client) {
      const audio = new Audio(response.audioUrl)
      audio.preload = 'auto'
      if (response.mimeType?.startsWith('audio/')) {
        audio.type = response.mimeType
      }
      activeAudio.value = audio
      playbackStatus.value = '正在加载讲解音频。'

      audio.oncanplay = () => {
        if (playbackRequestId.value !== playbackId) {
          return
        }

        playbackStatus.value = '即将开始播放讲解。'
      }

      audio.onplay = () => {
        if (playbackRequestId.value !== playbackId) {
          return
        }

        isPreparingTts.value = false
        playbackStatus.value = '正在播放语音讲解。'
        playSubtitleSynced(audio, narrationText, {
          durationSeconds: response.duration,
          onStart: () => {
            if (playbackRequestId.value !== playbackId) {
              return
            }
            stage.startPlayback()
          },
        })
      }

      audio.onplaying = () => {
        if (playbackRequestId.value !== playbackId) {
          return
        }

        isPreparingTts.value = false
        playbackStatus.value = '正在播放语音讲解。'
      }

      audio.onwaiting = () => {
        if (playbackRequestId.value !== playbackId) {
          return
        }

        playbackStatus.value = '语音讲解缓冲中。'
      }

      audio.onended = () => {
        if (playbackRequestId.value !== playbackId) {
          return
        }

        isPreparingTts.value = false
        playbackStatus.value = ''
        stopActiveAudio()
        stage.stopPlayback()
      }

      audio.onerror = () => {
        if (playbackRequestId.value !== playbackId) {
          return
        }

        stopActiveAudio()
        startSubtitleFallback(playbackId, narrationText, '语音播放失败，已切换为字幕讲解。')
      }

      try {
        await audio.play()
        return
      } catch {
        isPreparingTts.value = false
        stopActiveAudio()
      }
    }
  } catch (error) {
    isPreparingTts.value = false

    if (playbackRequestId.value === playbackId) {
      playbackError.value = resolveRequestErrorMessage(error, '语音讲解暂时不可用，已切换为字幕讲解。', {
        404: '当前讲解声线不存在，已切换为字幕讲解。',
        502: '语音合成服务暂时没有响应，已切换为字幕讲解。',
        503: '当前环境还没有接通语音合成服务，已切换为字幕讲解。',
      })
    }
  }

  if (playbackRequestId.value !== playbackId) {
    playbackStatus.value = ''
    return
  }

  if (playAnswerWithBrowserSpeech(narrationText, playbackId)) {
    playbackError.value = ''
    return
  }

  startSubtitleFallback(playbackId, narrationText, playbackError.value || '语音讲解暂时不可用，已切换为字幕讲解。')
}

function toggleInputMode() {
  inputMode.value = inputMode.value === 'voice' ? 'text' : 'voice'
  liveTranscript.value = ''
  voiceStatus.value = inputMode.value === 'voice' && !voiceSupported.value
    ? '当前浏览器暂不支持语音输入，请切换到键盘输入。'
    : ''
}

function openDefaultChooser() {
  const first = visibleModuleActions.value[0]
  if (first) {
    openChooser(first.key)
  }
}

function openChooser(key: GuideModuleKey) {
  chooserPanelKey.value = chooserPanelKey.value === key ? null : key
  currentSelection.value = null
}

function closeChooser() {
  chooserPanelKey.value = null
}

function closeStageCard() {
  stage.dismissStageCard()
}

function selectGuideAvatar(avatarId: string) {
  selectedGuideAvatarId.value = avatarId

  if (!stage.currentAnswer.value && !chooserPanelKey.value) {
    subtitleText.value = defaultSubtitle.value
  }
}

async function chooseItem(item: ChooserItem) {
  currentSelection.value = item
  chooserPanelKey.value = null
  await submitPrompt(item.prompt)
}

async function runDemoScriptItem(item: DemoScriptItem) {
  chooserPanelKey.value = null
  currentSelection.value = null
  await submitPrompt(item.prompt)
}

function handleVoicePressStart() {
  if (loading.value || !voiceSupported.value || recordingState.value !== 'idle') {
    if (!voiceSupported.value) {
      voiceStatus.value = '当前浏览器暂不支持语音输入，请切换到键盘输入。'
    } else if (loading.value) {
      voiceStatus.value = '我还在整理上一条问题的讲解，请稍候。'
    }
    return
  }

  if (canInterruptPlayback.value) {
    interruptPlaybackSmooth()
    voiceStatus.value = '已为你停止当前讲解，请开始说话。'
  }

  recordingState.value = 'pressing'
  voiceStatus.value = '按住说话，松开后会自动发送。'
  liveTranscript.value = ''

  try {
    if (voiceInputMode.value === 'server-asr') {
      void beginServerAsrRecording()
      return
    }

    speechRecognition.value?.start()
  } catch {
    recordingState.value = 'idle'
    voiceStatus.value = '语音输入暂时无法启动，请稍后再试。'
  }
}

async function handleVoicePressEnd() {
  if (recordingState.value === 'idle') {
    return
  }

  if (voiceInputMode.value === 'server-asr') {
    recordingState.value = 'idle'
    voiceStatus.value = '正在识别语音内容，请稍候。'

    const audioBlob = await stopServerAsrRecording()
    if (!audioBlob) {
      voiceStatus.value = '我还没有听清楚，你可以再按住说一次。'
      subtitleText.value = '我还没有听清楚，你可以再按住说一次。'
      liveTranscript.value = ''
      return
    }

    try {
      const transcript = await transcribeRecordedAudio(audioBlob)
      if (!transcript) {
        voiceStatus.value = '我还没有听清楚，你可以再按住说一次。'
        subtitleText.value = '我还没有听清楚，你可以再按住说一次。'
        liveTranscript.value = ''
        return
      }

      liveTranscript.value = transcript
      draft.value = transcript
      liveTranscript.value = ''
      voiceStatus.value = ''
      await submitQuestion()
      return
    } catch (error) {
      voiceStatus.value = resolveRequestErrorMessage(error, '语音识别暂时不可用，请稍后再试。', {
        400: '这段录音没有采集成功，请再按住说一次。',
        502: '语音识别服务暂时没有响应，请稍后再试。',
        503: '当前环境还没有接通语音识别服务，请先完成后端配置。',
      })
      return
    }
  }

  speechRecognition.value?.stop()

  const transcript = liveTranscript.value.trim()
  recordingState.value = 'idle'

  if (!transcript) {
    voiceStatus.value = '我还没有听清楚，你可以再按住说一次。'
    subtitleText.value = '我还没有听清楚，你可以再按住说一次。'
    liveTranscript.value = ''
    return
  }

  draft.value = transcript
  liveTranscript.value = ''
  voiceStatus.value = ''
  await submitQuestion()
}

function handleVoicePressCancel() {
  if (recordingState.value === 'idle') {
    return
  }

  if (voiceInputMode.value === 'server-asr') {
    void stopServerAsrRecording(true)
    recordingState.value = 'idle'
    liveTranscript.value = ''
    voiceStatus.value = '本次语音输入已取消。'
    return
  }

  speechRecognition.value?.stop()
  recordingState.value = 'idle'
  liveTranscript.value = ''
  voiceStatus.value = '本次语音输入已取消。'
}

async function submitQuestion() {
  const question = draft.value.trim()
  await submitPrompt(question)
}

async function submitPrompt(question: string) {
  const trimmedQuestion = question.trim()

  if (!trimmedQuestion || loading.value || isPreparingTts.value) {
    return
  }

  stopActivePlayback()
  voiceStatus.value = ''
  subtitleText.value = '正在整理讲解内容，请稍候。'
  playbackStatus.value = ''
  playbackError.value = ''
  draft.value = ''

  const response = await sendMessage(trimmedQuestion, {
    scenicAreaId: stage.scenicAreaId.value,
    responseLanguage: selectedResponseLanguage.value,
    context: {
      activeSpotId: stage.activeSpotId.value,
      activeRouteId: stage.activeRouteId.value,
      stageState: stage.stageState.value,
    },
  })

  if (response) {
    currentSelection.value = null
    stage.applyChatResponse(response)
  }
}

function toggleLanguageMenu() {
  languageMenuOpen.value = !languageMenuOpen.value
}

function handleDocumentPointerDown(event: PointerEvent) {
  if (!languageMenuOpen.value) {
    return
  }

  const target = event.target
  if (!(target instanceof Node)) {
    return
  }

  if (languageMenuRef.value?.contains(target)) {
    return
  }

  languageMenuOpen.value = false
}

function selectResponseLanguage(languageCode: GuideLanguageOption['code']) {
  if (selectedResponseLanguage.value === languageCode) {
    languageMenuOpen.value = false
    return
  }

  selectedResponseLanguage.value = languageCode
  languageMenuOpen.value = false
  voiceStatus.value = `${activeLanguageOption.value.label}已启用`
}

function toggleScenic() {
  if (!scenicAreas.value.length) {
    return
  }

  const currentIndex = scenicAreas.value.findIndex((item) => item.id === stage.scenicAreaId.value)
  const nextIndex = currentIndex >= 0 ? (currentIndex + 1) % scenicAreas.value.length : 0
  const nextScenic = scenicAreas.value[nextIndex]
  if (nextScenic) {
    stage.setScenicArea(nextScenic.id)
  }
}
</script>

<style scoped>
.language-menu-enter-active,
.language-menu-leave-active {
  transition: opacity 0.18s ease, transform 0.18s ease;
}

.language-menu-enter-from,
.language-menu-leave-to {
  opacity: 0;
  transform: translateY(-4px) scale(0.98);
}

.subtitle-fade-enter-active,
.subtitle-fade-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}

.subtitle-fade-enter-from,
.subtitle-fade-leave-to {
  opacity: 0;
  transform: translateY(6px);
}

:deep(*)::-webkit-scrollbar {
  width: 6px;
}

:deep(*)::-webkit-scrollbar-thumb {
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.18);
}
</style>
