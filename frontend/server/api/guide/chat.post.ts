import {
  demoFaqs,
  demoKnowledgeChunks,
  demoRoutes,
  demoScenicAreas,
  demoScenicSpots,
  demoServiceItems,
} from '../../utils/demo-data'
import { getServerSupabaseContext } from '../../utils/supabase'

type ChatRequest = {
  message?: string
  scenicAreaId?: string
  sessionId?: string
  responseLanguage?: string
  context?: {
    activeSpotId?: string | null
    activeRouteId?: string | null
    stageState?: 'AVATAR_FULL' | 'PIP_INFO' | 'MAP_ROUTE' | 'SERVICE_CARD'
  }
}

type GuideState = 'AVATAR_FULL' | 'PIP_INFO' | 'MAP_ROUTE' | 'SERVICE_CARD'

type GuidePayload =
  | {
      cardType: 'spot'
      scenicAreaId?: string
      spotId: string
      spotName: string
      tags?: string[]
      heroImage?: string
      summary?: string
      culturalHighlights?: string[]
      playHighlights?: string[]
      recommendedDurationMinutes?: number
    }
  | {
      cardType: 'route'
      scenicAreaId?: string
      routeId: string
      routeName: string
      suitableFor?: string[]
      estimatedDurationMinutes?: number
      summary?: string
      nodes: Array<{
        spotId?: string
        title: string
        description?: string
        durationMinutes?: number
        tips?: string[]
      }>
    }
  | {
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
  | null

type BackendRagResponse = {
  answer: string
  state?: GuideState
  payload?: GuidePayload
  references?: Array<{
    type: 'faq' | 'chunk' | 'route' | 'service'
    title: string
    scenic_spot_name?: string
    scenic_area_name?: string
    score?: number
  }>
  retrieval?: Record<string, unknown>
  follow_up_questions?: string[]
}

type FaqCandidate = {
  id: string
  question: string
  answer: string
  priority: number
  scenic_spot_id?: string | null
  tags?: string[]
}

type ChunkCandidate = {
  id: string
  title: string
  content: string
  scenic_spot_id?: string | null
  keywords?: string[]
}

type ScenicSpotLookup = {
  id: string
  name: string
  slug?: string
  short_description?: string
  tags?: string[]
  recommended_duration_minutes?: number
  opening_hours?: string
  scenic_area_id?: string
  hero_image_url?: string
}

function normalizeText(value: string) {
  return value.toLowerCase().replace(/\s+/g, '')
}

function scoreTextMatch(query: string, corpus: string) {
  const normalizedQuery = normalizeText(query)
  const normalizedCorpus = normalizeText(corpus)

  if (!normalizedQuery || !normalizedCorpus) {
    return 0
  }

  if (normalizedCorpus.includes(normalizedQuery)) {
    return normalizedQuery.length + 20
  }

  let score = 0
  for (const token of query.split(/[\s,，。！？?]+/).filter(Boolean)) {
    if (normalizedCorpus.includes(normalizeText(token))) {
      score += token.length
    }
  }

  return score
}

function inferIntent(message: string, retrieval?: Record<string, unknown>) {
  const retrievalIntent = typeof retrieval?.intent === 'string' ? retrieval.intent : ''
  if (retrievalIntent === 'opening' || retrievalIntent === 'ticket') {
    return 'service'
  }

  if (['路线', '怎么走', '推荐', '游览', '半天', '亲子'].some((keyword) => message.includes(keyword))) {
    return 'route'
  }

  if (['门票', '开放', '时间', '演出', '演艺', '停车', '交通'].some((keyword) => message.includes(keyword))) {
    return 'service'
  }

  if (['你好', '嗨', '在吗'].some((keyword) => message.includes(keyword))) {
    return 'idle'
  }

  return 'spot'
}

function inferState(intent: string): GuideState {
  if (intent === 'route') {
    return 'MAP_ROUTE'
  }

  if (intent === 'service') {
    return 'SERVICE_CARD'
  }

  if (intent === 'idle') {
    return 'AVATAR_FULL'
  }

  return 'PIP_INFO'
}

function findSpotByName(name?: string | null) {
  if (!name) {
    return null
  }

  return demoScenicSpots.find((spot) => spot.name === name) ?? null
}

function pickRoute(scenicAreaId: string, message: string) {
  const scopedRoutes = demoRoutes.filter((route) => route.scenic_area_id === scenicAreaId)
  if (scopedRoutes.length === 0) {
    return demoRoutes[0]
  }

  if (message.includes('亲子')) {
    return scopedRoutes.find((route) => route.name.includes('亲子')) ?? scopedRoutes[0]
  }

  if (message.includes('历史') || message.includes('文化')) {
    return scopedRoutes.find((route) => route.name.includes('历史')) ?? scopedRoutes[0]
  }

  if (message.includes('夜')) {
    return scopedRoutes.find((route) => route.name.includes('夜')) ?? scopedRoutes[0]
  }

  return scopedRoutes[0]
}

function pickServiceItem(scenicAreaId: string, message: string) {
  const scopedItems = demoServiceItems.filter((item) => item.scenic_area_id === scenicAreaId)

  if (message.includes('门票') || message.includes('票价')) {
    return scopedItems.find((item) => item.service_type === 'ticket') ?? scopedItems[0]
  }

  if (message.includes('演出') || message.includes('演艺')) {
    return scopedItems.find((item) => item.service_type === 'performance') ?? scopedItems[0]
  }

  if (message.includes('开放') || message.includes('时间')) {
    return scopedItems.find((item) => item.service_type === 'opening') ?? scopedItems[0]
  }

  return scopedItems[0] ?? demoServiceItems[0]
}

function buildPayload(input: {
  message: string
  scenicAreaId: string
  state: GuideState
  references?: Array<{ title: string; scenic_spot_name?: string }>
  retrieval?: Record<string, unknown>
}): GuidePayload {
  if (input.state === 'MAP_ROUTE') {
    const route = pickRoute(input.scenicAreaId, input.message) ?? demoRoutes[0]
    if (!route) {
      return null
    }

    return {
      cardType: 'route',
      scenicAreaId: route.scenic_area_id,
      routeId: route.id,
      routeName: route.name,
      suitableFor: route.suitable_for,
      estimatedDurationMinutes: route.estimated_duration_minutes,
      summary: route.description,
      nodes: route.nodes.map((node) => ({
        spotId: demoScenicSpots.find((spot) => node.title.includes(spot.name))?.id,
        title: node.title,
        description: node.description,
        durationMinutes: node.duration_minutes,
        tips: node.tips,
      })),
    }
  }

  if (input.state === 'SERVICE_CARD') {
    const service = pickServiceItem(input.scenicAreaId, input.message) ?? demoServiceItems[0]
    if (!service) {
      return null
    }

    return {
      cardType: 'service',
      scenicAreaId: service.scenic_area_id,
      serviceType: service.service_type,
      title: service.title,
      rows: service.rows,
      actions: service.service_type === 'performance'
        ? [{ key: 'set-reminder', label: '设为提醒' }]
        : undefined,
    }
  }

  if (input.state === 'PIP_INFO') {
    const focusSpotName = typeof input.retrieval?.focus_spot_name === 'string'
      ? input.retrieval.focus_spot_name
      : input.references?.find((item) => item.scenic_spot_name)?.scenic_spot_name

    const spot = findSpotByName(focusSpotName) ?? demoScenicSpots.find((item) => input.message.includes(item.name)) ?? demoScenicSpots[0]
    if (!spot) {
      return null
    }

    return {
      cardType: 'spot',
      scenicAreaId: spot.scenic_area_id,
      spotId: spot.id,
      spotName: spot.name,
      tags: spot.tags,
      heroImage: spot.hero_image_url,
      summary: spot.short_description,
      culturalHighlights: spot.cultural_highlights,
      playHighlights: spot.play_highlights,
      recommendedDurationMinutes: spot.recommended_duration_minutes,
    }
  }

  return null
}

function buildLocalAnswer(input: {
  message: string
  faqs: FaqCandidate[]
  chunks: ChunkCandidate[]
  scenicSpots: ScenicSpotLookup[]
}) {
  const scenicSpotNameById = new Map(input.scenicSpots.map((spot) => [spot.id, spot.name]))

  const rankedFaqs = input.faqs
    .map((faq) => ({
      ...faq,
      score: scoreTextMatch(input.message, `${faq.question} ${faq.answer} ${(faq.tags ?? []).join(' ')}`) + faq.priority,
    }))
    .filter((faq) => faq.score > 0)
    .sort((left, right) => right.score - left.score)

  const rankedChunks = input.chunks
    .map((chunk) => ({
      ...chunk,
      score: scoreTextMatch(input.message, `${chunk.title} ${chunk.content} ${(chunk.keywords ?? []).join(' ')}`),
    }))
    .filter((chunk) => chunk.score > 0)
    .sort((left, right) => right.score - left.score)

  const bestFaq = rankedFaqs[0]
  const supportingChunks = rankedChunks.slice(0, 2)

  if (!bestFaq && supportingChunks.length === 0) {
    return {
      answer: '我暂时没在当前知识库里找到直接对应的答案。你可以换一种问法，或者直接问某个景点、路线、开放信息、演艺安排。',
      references: [] as Array<{ type: 'faq' | 'chunk'; title: string; scenicSpotName?: string }>,
      retrieval: {
        mode: 'seed-fallback',
        matched_faqs: 0,
        matched_chunks: 0,
      },
      followUpQuestions: [
        '推荐一条适合第一次游览的路线',
        '灵山大佛有什么看点？',
      ],
    }
  }

  const answerParts: string[] = []
  const references: Array<{ type: 'faq' | 'chunk'; title: string; scenicSpotName?: string }> = []

  if (bestFaq) {
    answerParts.push(bestFaq.answer)
    references.push({
      type: 'faq',
      title: bestFaq.question,
      scenicSpotName: bestFaq.scenic_spot_id ? scenicSpotNameById.get(bestFaq.scenic_spot_id) ?? undefined : undefined,
    })
  }

  if (supportingChunks.length > 0) {
    const chunkSummary = supportingChunks
      .map((chunk) => {
        references.push({
          type: 'chunk',
          title: chunk.title,
          scenicSpotName: chunk.scenic_spot_id ? scenicSpotNameById.get(chunk.scenic_spot_id) ?? undefined : undefined,
        })
        return `${chunk.title}：${chunk.content}`
      })
      .join('\n')

    answerParts.push(`补充信息：\n${chunkSummary}`)
  }

  return {
    answer: answerParts.join('\n\n'),
    references,
    retrieval: {
      mode: 'seed-fallback',
      matched_faqs: bestFaq ? 1 : 0,
      matched_chunks: supportingChunks.length,
      focus_spot_name: references.find((item) => item.scenicSpotName)?.scenicSpotName ?? null,
    },
    followUpQuestions: [
      '附近还有什么值得一起看？',
      '推荐一条适合第一次游览的路线',
    ],
  }
}

async function requestBackendAnswer(message: string, responseLanguage?: string) {
  const config = useRuntimeConfig()
  const apiBase = config.public.apiBase?.replace(/\/$/, '')

  if (!apiBase) {
    return null
  }

  try {
    return await $fetch<BackendRagResponse>(`${apiBase}/knowledge/answer`, {
      method: 'POST',
      body: {
        message,
        response_language: responseLanguage,
      },
    })
  } catch {
    return null
  }
}

export default defineEventHandler(async (event) => {
  const body = await readBody<ChatRequest>(event)
  const message = body.message?.trim() ?? ''
  const scenicAreaId = body.scenicAreaId ?? demoScenicAreas[0]?.id ?? 'lingshan'

  if (!message) {
    throw createError({
      statusCode: 400,
      statusMessage: 'message is required',
    })
  }

  const generatedSessionId = body.sessionId ?? `session-${Date.now()}`
  const responseLanguage = body.responseLanguage?.trim() || 'zh-CN'
  const backendAnswer = await requestBackendAnswer(message, responseLanguage)

  if (backendAnswer) {
    const references = (backendAnswer.references ?? []).map((reference) => ({
      type: reference.type,
      title: reference.title,
      scenicSpotName: reference.scenic_spot_name,
      scenicAreaName: reference.scenic_area_name,
    }))

    if (backendAnswer.state) {
      return {
        success: true,
        sessionId: generatedSessionId,
        state: backendAnswer.state,
        answer: backendAnswer.answer,
        responseLanguage,
        references,
        followUpQuestions: backendAnswer.follow_up_questions ?? [],
        retrieval: backendAnswer.retrieval ?? {},
        payload: backendAnswer.payload ?? null,
      }
    }

    const intent = inferIntent(message, backendAnswer.retrieval)
    const state = inferState(intent)

    return {
      success: true,
      sessionId: generatedSessionId,
      state,
      answer: backendAnswer.answer,
      responseLanguage,
      references,
      followUpQuestions: backendAnswer.follow_up_questions ?? [],
      retrieval: backendAnswer.retrieval ?? {},
      payload: buildPayload({
        message,
        scenicAreaId,
        state,
        references: references.map((item) => ({
          title: item.title,
          scenic_spot_name: item.scenicSpotName,
        })),
        retrieval: backendAnswer.retrieval ?? {},
      }),
    }
  }

  const supabaseContext = getServerSupabaseContext()

  if (!supabaseContext.client) {
    const fallback = buildLocalAnswer({
      message,
      faqs: demoFaqs.map((faq) => ({ ...faq, tags: [] })),
      chunks: demoKnowledgeChunks,
      scenicSpots: demoScenicSpots,
    })
    const state = inferState(inferIntent(message, fallback.retrieval))

    return {
      success: true,
      sessionId: generatedSessionId,
      state,
      answer: fallback.answer,
      responseLanguage,
      references: fallback.references,
      followUpQuestions: fallback.followUpQuestions,
      retrieval: fallback.retrieval,
      payload: buildPayload({
        message,
        scenicAreaId,
        state,
        references: fallback.references.map((item) => ({
          title: item.title,
          scenic_spot_name: item.scenicSpotName,
        })),
        retrieval: fallback.retrieval,
      }),
    }
  }

  const [faqRes, chunkRes, scenicSpotRes] = await Promise.all([
    supabaseContext.client
      .from('faq_items')
      .select('id, question, answer, priority, scenic_spot_id, tags')
      .eq('is_active', true)
      .order('priority', { ascending: false })
      .limit(20),
    supabaseContext.client
      .from('knowledge_chunks')
      .select('id, title, content, scenic_spot_id, keywords')
      .order('chunk_index')
      .limit(60),
    supabaseContext.client
      .from('scenic_spots')
      .select('id, name, slug, short_description, tags, recommended_duration_minutes, opening_hours'),
  ])

  const fallback = buildLocalAnswer({
    message,
    faqs: ((faqRes.data as FaqCandidate[] | null) ?? demoFaqs.map((faq) => ({ ...faq, tags: [] }))),
    chunks: ((chunkRes.data as ChunkCandidate[] | null) ?? demoKnowledgeChunks),
    scenicSpots: ((scenicSpotRes.data as ScenicSpotLookup[] | null) ?? demoScenicSpots),
  })

  const state = inferState(inferIntent(message, fallback.retrieval))

  return {
    success: true,
    sessionId: generatedSessionId,
    state,
    answer: fallback.answer,
    responseLanguage,
    references: fallback.references,
    followUpQuestions: fallback.followUpQuestions,
    retrieval: fallback.retrieval,
    payload: buildPayload({
      message,
      scenicAreaId,
      state,
      references: fallback.references.map((item) => ({
        title: item.title,
        scenic_spot_name: item.scenicSpotName,
      })),
      retrieval: fallback.retrieval,
    }),
  }
})
