export type GuideStageState =
  | 'AVATAR_FULL'
  | 'PIP_INFO'
  | 'MAP_ROUTE'
  | 'SERVICE_CARD'

export interface GuideReference {
  type: 'faq' | 'chunk' | 'route' | 'service'
  title: string
  scenicSpotName?: string
  scenicAreaName?: string
}

export interface GuideRetrievalMeta {
  mode?: string
  provider?: string
  model?: string
  api_style?: string
  response_language?: string
  matched_faqs?: number
  matched_chunks?: number
  focus_spot_name?: string | null
  intent?: string | null
  bundle_generated_at?: string
}

export interface GuideScenicArea {
  id: string
  name: string
  theme: string
  coverImage: string
}

export interface GuideQuickAction {
  key: 'route' | 'spots' | 'service'
  label: string
  description: string
}

export interface GuideAvatarAssetState {
  kind: 'image' | 'video'
  url: string
}

export interface GuideAvatarAssetPackage {
  id: string
  packageId: string
  avatarKey: string
  profileKey: string
  name: string
  label: string
  gender: 'female' | 'male'
  appearanceName: string
  costumeName: string
  hairStyle: string
  costumeStyle: string
  voiceId: string
  voiceName: string
  previewImageUrl: string
  stageImageUrl: string
  assets: {
    idle: GuideAvatarAssetState
    listening: GuideAvatarAssetState
    speaking: GuideAvatarAssetState
    greeting: GuideAvatarAssetState
  }
}

export interface SpotPayload {
  cardType: 'spot'
  scenicAreaId?: string
  spotId: string
  spotName: string
  tags?: string[]
  heroImage?: string
  gallery?: string[]
  summary?: string
  culturalHighlights?: string[]
  playHighlights?: string[]
  performanceInfo?: string[]
  recommendedDurationMinutes?: number
}

export interface RoutePayload {
  cardType: 'route'
  scenicAreaId?: string
  routeId: string
  routeName: string
  suitableFor?: string[]
  estimatedDurationMinutes?: number
  summary?: string
  mapImage?: string
  nodes: Array<{
    spotId?: string
    title: string
    description?: string
    durationMinutes?: number
    tips?: string[]
  }>
}

export interface ServicePayload {
  cardType: 'service'
  scenicAreaId?: string
  serviceType: 'ticket' | 'opening' | 'performance' | 'transport' | 'general'
  title: string
  rows: Array<{
    label: string
    value: string
    extra?: string
  }>
  actions?: Array<{
    key: string
    label: string
  }>
}

export type GuidePayload = SpotPayload | RoutePayload | ServicePayload | null

export interface GuideMessage {
  role: 'user' | 'assistant'
  content: string
  state?: GuideStageState
  payload?: GuidePayload
  references?: GuideReference[]
  followUpQuestions?: string[]
  retrieval?: GuideRetrievalMeta
}

export interface GuideBootstrapResponse {
  success?: boolean
  source: 'seed' | 'supabase'
  sourceMeta?: Record<string, unknown>
  defaultScenicAreaId: string
  scenicAreas: GuideScenicArea[]
  avatar: GuideAvatarAssetPackage
  avatarOptions: GuideAvatarAssetPackage[]
  quickActions: GuideQuickAction[]
  featuredRoutes: Array<{
    id: string
    scenicAreaId: string
    name: string
    estimatedDurationMinutes: number
  }>
  hotSpots: Array<{
    id: string
    scenicAreaId: string
    name: string
    image?: string
  }>
  quickQuestions: string[]
  featuredFaqs: Array<{
    question: string
    answer?: string
  }>
  knowledgeSummary: {
    totalDocuments: number
    totalFaqs: number
    totalScenicSpots: number
  }
}

export interface GuideChatContext {
  activeSpotId?: string | null
  activeRouteId?: string | null
  stageState?: GuideStageState
}

export interface GuideChatResponse {
  success: boolean
  sessionId?: string
  state: GuideStageState
  answer: string
  responseLanguage?: string
  payload?: GuidePayload
  references?: GuideReference[]
  followUpQuestions?: string[]
  retrieval?: GuideRetrievalMeta
}

export interface GuideAsrResponse {
  success?: boolean
  text: string
  confidence?: number | null
  duration?: number | null
  segments?: Array<unknown>
  scenicAreaId?: string | null
  sessionId?: string | null
}
