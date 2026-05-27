import {
  demoFaqs,
  demoKnowledgeChunks,
  demoKnowledgeDocuments,
  demoScenicSpots,
} from './demo-data'
import { buildSourceMeta, getServerSupabaseContext, type DataSourceMeta } from './supabase'

export type KnowledgeSourcePayload = {
  source: DataSourceMeta['source']
  sourceMeta: DataSourceMeta
}

export type KnowledgeSummaryPayload = KnowledgeSourcePayload & {
  summary: {
    totalDocuments: number
    totalChunks: number
    totalFaqs: number
    activeFaqs: number
    linkedChunks: number
    unmatchedChunks: number
    latestDocumentCreatedAt: string | null
  }
}

type KnowledgeDocumentRow = {
  id: string
  title: string
  source_type: string
  file_path?: string | null
  summary: string
  status: string
  created_at?: string | null
}

type KnowledgeChunkLiteRow = {
  id?: string
  document_id?: string | null
  scenic_spot_id?: string | null
  chunk_index?: number | null
  title?: string | null
  created_at?: string | null
}

type KnowledgeChunkPreviewRow = KnowledgeChunkLiteRow & {
  content?: string | null
  keywords?: string[] | null
}

type FaqRow = {
  id: string
  question: string
  answer: string
  priority: number
  is_active?: boolean | null
  scenic_spot_id?: string | null
  tags?: string[] | null
  created_at?: string | null
}

type ScenicSpotRow = {
  id: string
  name: string
}

function truncateText(text: string, limit: number) {
  if (text.length <= limit) {
    return text
  }

  return `${text.slice(0, limit).trim()}...`
}

function countById<T extends string | null | undefined>(values: T[]) {
  const counts = new Map<string, number>()

  for (const value of values) {
    if (!value) {
      continue
    }

    counts.set(value, (counts.get(value) ?? 0) + 1)
  }

  return counts
}

function fallbackSource(errors?: Array<string | null | undefined>) {
  const context = getServerSupabaseContext()
  const sourceMeta = buildSourceMeta({ context, errors })

  return {
    source: sourceMeta.source,
    sourceMeta,
  } satisfies KnowledgeSourcePayload
}

function normalizeDemoDocuments() {
  const chunksByDocumentId = countById(demoKnowledgeChunks.map((chunk) => chunk.document_id))
  const linkedChunksByDocumentId = new Map<string, number>()
  const previewTitlesByDocumentId = new Map<string, string[]>()
  const faqsBySpotId = countById(demoFaqs.map((faq) => faq.scenic_spot_id))

  for (const chunk of demoKnowledgeChunks) {
    if (chunk.document_id && chunk.scenic_spot_id) {
      linkedChunksByDocumentId.set(chunk.document_id, (linkedChunksByDocumentId.get(chunk.document_id) ?? 0) + 1)
    }

    if (chunk.document_id) {
      const existing = previewTitlesByDocumentId.get(chunk.document_id) ?? []
      if (existing.length < 3) {
        existing.push(chunk.title)
        previewTitlesByDocumentId.set(chunk.document_id, existing)
      }
    }
  }

  return demoKnowledgeDocuments.map((document) => {
    const spotIds = new Set(
      demoKnowledgeChunks
        .filter((chunk) => chunk.document_id === document.id)
        .map((chunk) => chunk.scenic_spot_id)
        .filter((value): value is string => Boolean(value)),
    )

    let relatedFaqCount = 0
    for (const spotId of spotIds) {
      relatedFaqCount += faqsBySpotId.get(spotId) ?? 0
    }

    return {
      ...document,
      chunkCount: chunksByDocumentId.get(document.id) ?? 0,
      linkedChunkCount: linkedChunksByDocumentId.get(document.id) ?? 0,
      relatedFaqCount,
      previewTitles: previewTitlesByDocumentId.get(document.id) ?? [],
    }
  })
}

export async function getKnowledgeSummary(): Promise<KnowledgeSummaryPayload> {
  const supabaseContext = getServerSupabaseContext()

  if (!supabaseContext.client) {
    const source = fallbackSource()
    const linkedChunks = demoKnowledgeChunks.filter((chunk) => Boolean(chunk.scenic_spot_id)).length

    return {
      ...source,
      summary: {
        totalDocuments: demoKnowledgeDocuments.length,
        totalChunks: demoKnowledgeChunks.length,
        totalFaqs: demoFaqs.length,
        activeFaqs: demoFaqs.length,
        linkedChunks,
        unmatchedChunks: demoKnowledgeChunks.length - linkedChunks,
        latestDocumentCreatedAt: demoKnowledgeDocuments
          .map((document) => document.created_at)
          .filter((value): value is string => Boolean(value))
          .sort()
          .at(-1) ?? null,
      },
    }
  }

  const [documentsCountRes, latestDocumentRes, chunksCountRes, linkedChunksRes, faqsCountRes, activeFaqsRes] = await Promise.all([
    supabaseContext.client.from('knowledge_documents').select('id', { count: 'exact', head: true }),
    supabaseContext.client
      .from('knowledge_documents')
      .select('created_at')
      .order('created_at', { ascending: false })
      .limit(1)
      .maybeSingle(),
    supabaseContext.client.from('knowledge_chunks').select('id', { count: 'exact', head: true }),
    supabaseContext.client
      .from('knowledge_chunks')
      .select('id', { count: 'exact', head: true })
      .not('scenic_spot_id', 'is', null),
    supabaseContext.client.from('faq_items').select('id', { count: 'exact', head: true }),
    supabaseContext.client
      .from('faq_items')
      .select('id', { count: 'exact', head: true })
      .eq('is_active', true),
  ])

  const errors = [
    documentsCountRes.error?.message,
    latestDocumentRes.error?.message,
    chunksCountRes.error?.message,
    linkedChunksRes.error?.message,
    faqsCountRes.error?.message,
    activeFaqsRes.error?.message,
  ]
  const hasErrors = errors.some(Boolean)

  if (hasErrors) {
    const linkedChunks = demoKnowledgeChunks.filter((chunk) => Boolean(chunk.scenic_spot_id)).length
    const source = fallbackSource(errors)

    return {
      ...source,
      summary: {
        totalDocuments: demoKnowledgeDocuments.length,
        totalChunks: demoKnowledgeChunks.length,
        totalFaqs: demoFaqs.length,
        activeFaqs: demoFaqs.length,
        linkedChunks,
        unmatchedChunks: demoKnowledgeChunks.length - linkedChunks,
        latestDocumentCreatedAt: null,
      },
    }
  }

  const linkedChunks = linkedChunksRes.count ?? 0
  const totalChunks = chunksCountRes.count ?? 0
  const sourceMeta = buildSourceMeta({ context: supabaseContext, errors })

  return {
    source: sourceMeta.source,
    sourceMeta,
    summary: {
      totalDocuments: documentsCountRes.count ?? 0,
      totalChunks,
      totalFaqs: faqsCountRes.count ?? 0,
      activeFaqs: activeFaqsRes.count ?? 0,
      linkedChunks,
      unmatchedChunks: totalChunks - linkedChunks,
      latestDocumentCreatedAt: latestDocumentRes.data?.created_at ?? null,
    },
  }
}

export async function getKnowledgeDocuments(limit = 20) {
  const supabaseContext = getServerSupabaseContext()

  if (!supabaseContext.client) {
    return {
      ...fallbackSource(),
      documents: normalizeDemoDocuments().slice(0, limit),
    }
  }

  const [documentsRes, chunkLinksRes, faqsRes] = await Promise.all([
    supabaseContext.client
      .from('knowledge_documents')
      .select('id, title, source_type, file_path, summary, status, created_at')
      .order('created_at', { ascending: false })
      .limit(limit),
    supabaseContext.client
      .from('knowledge_chunks')
      .select('document_id, scenic_spot_id, title, chunk_index')
      .order('chunk_index')
      .limit(5000),
    supabaseContext.client
      .from('faq_items')
      .select('scenic_spot_id')
      .limit(5000),
  ])

  const errors = [
    documentsRes.error?.message,
    chunkLinksRes.error?.message,
    faqsRes.error?.message,
  ]
  const hasErrors = errors.some(Boolean)

  if (hasErrors) {
    return {
      ...fallbackSource(errors),
      documents: normalizeDemoDocuments().slice(0, limit),
    }
  }

  const chunks = (chunkLinksRes.data ?? []) as KnowledgeChunkLiteRow[]
  const faqsBySpotId = countById(((faqsRes.data ?? []) as Pick<FaqRow, 'scenic_spot_id'>[]).map((faq) => faq.scenic_spot_id))
  const chunksByDocumentId = countById(chunks.map((chunk) => chunk.document_id))
  const linkedChunksByDocumentId = new Map<string, number>()
  const previewTitlesByDocumentId = new Map<string, string[]>()

  for (const chunk of chunks) {
    if (chunk.document_id && chunk.scenic_spot_id) {
      linkedChunksByDocumentId.set(chunk.document_id, (linkedChunksByDocumentId.get(chunk.document_id) ?? 0) + 1)
    }

    if (chunk.document_id && chunk.title) {
      const existing = previewTitlesByDocumentId.get(chunk.document_id) ?? []
      if (existing.length < 3) {
        existing.push(chunk.title)
        previewTitlesByDocumentId.set(chunk.document_id, existing)
      }
    }
  }

  const documents = ((documentsRes.data ?? []) as KnowledgeDocumentRow[]).map((document) => {
    const spotIds = new Set(
      chunks
        .filter((chunk) => chunk.document_id === document.id)
        .map((chunk) => chunk.scenic_spot_id)
        .filter((value): value is string => Boolean(value)),
    )
    let relatedFaqCount = 0

    for (const spotId of spotIds) {
      relatedFaqCount += faqsBySpotId.get(spotId) ?? 0
    }

    return {
      ...document,
      chunkCount: chunksByDocumentId.get(document.id) ?? 0,
      linkedChunkCount: linkedChunksByDocumentId.get(document.id) ?? 0,
      relatedFaqCount,
      previewTitles: previewTitlesByDocumentId.get(document.id) ?? [],
    }
  })

  const sourceMeta = buildSourceMeta({ context: supabaseContext, errors })

  return {
    source: sourceMeta.source,
    sourceMeta,
    documents,
  }
}

export async function getKnowledgeDocumentList(limit = 20) {
  const supabaseContext = getServerSupabaseContext()

  if (!supabaseContext.client) {
    return {
      ...fallbackSource(),
      documents: demoKnowledgeDocuments.slice(0, limit).map((document) => ({
        id: document.id,
        title: document.title,
        source_type: document.source_type,
        file_path: document.file_path,
        summary: document.summary,
        status: document.status,
        created_at: document.created_at ?? null,
      })),
    }
  }

  const documentsRes = await supabaseContext.client
    .from('knowledge_documents')
    .select('id, title, source_type, file_path, summary, status, review_status, document_type, parse_error_message, created_at')
    .order('created_at', { ascending: false })
    .limit(limit)

  const errors = [documentsRes.error?.message]

  if (errors.some(Boolean)) {
    return {
      ...fallbackSource(errors),
      documents: demoKnowledgeDocuments.slice(0, limit).map((document) => ({
        id: document.id,
        title: document.title,
        source_type: document.source_type,
        file_path: document.file_path,
        summary: document.summary,
        status: document.status,
        review_status: 'not_required',
        document_type: null,
        parse_error_message: null,
        created_at: document.created_at ?? null,
      })),
    }
  }

  const sourceMeta = buildSourceMeta({ context: supabaseContext, errors })

  return {
    source: sourceMeta.source,
    sourceMeta,
    documents: documentsRes.data ?? [],
  }
}

export async function getKnowledgeDocumentStats(documentIds: string[]) {
  const supabaseContext = getServerSupabaseContext()
  const normalizedIds = documentIds.filter(Boolean)

  if (!supabaseContext.client || normalizedIds.length === 0) {
    const chunksByDocumentId = countById(demoKnowledgeChunks.map((chunk) => chunk.document_id))
    const linkedChunksByDocumentId = new Map<string, number>()
    const candidatesByDocumentId = new Map<string, number>()

    for (const chunk of demoKnowledgeChunks) {
      if (chunk.document_id && chunk.scenic_spot_id) {
        linkedChunksByDocumentId.set(chunk.document_id, (linkedChunksByDocumentId.get(chunk.document_id) ?? 0) + 1)
      }
    }

    return {
      ...fallbackSource(),
      stats: Object.fromEntries(
        normalizedIds.map((id) => [
          id,
          {
            chunkCount: chunksByDocumentId.get(id) ?? 0,
            linkedChunkCount: linkedChunksByDocumentId.get(id) ?? 0,
            candidateCount: candidatesByDocumentId.get(id) ?? 0,
          },
        ]),
      ),
    }
  }

  const [chunksRes, candidatesRes] = await Promise.all([
    supabaseContext.client
      .from('knowledge_chunks')
      .select('document_id, scenic_spot_id')
      .in('document_id', normalizedIds)
      .limit(5000),
    supabaseContext.client
      .from('knowledge_candidates')
      .select('document_id')
      .in('document_id', normalizedIds)
      .limit(5000),
  ])

  const errors = [
    chunksRes.error?.message,
    candidatesRes.error?.message,
  ]

  if (errors.some(Boolean)) {
    return {
      ...fallbackSource(errors),
      stats: {},
    }
  }

  const chunks = (chunksRes.data ?? []) as Array<Pick<KnowledgeChunkLiteRow, 'document_id' | 'scenic_spot_id'>>
  const candidates = (candidatesRes.data ?? []) as Array<{ document_id?: string | null }>
  const chunksByDocumentId = countById(chunks.map((chunk) => chunk.document_id))
  const candidatesByDocumentId = countById(candidates.map((candidate) => candidate.document_id))
  const linkedChunksByDocumentId = new Map<string, number>()

  for (const chunk of chunks) {
    if (chunk.document_id && chunk.scenic_spot_id) {
      linkedChunksByDocumentId.set(chunk.document_id, (linkedChunksByDocumentId.get(chunk.document_id) ?? 0) + 1)
    }
  }

  const sourceMeta = buildSourceMeta({ context: supabaseContext, errors })

  return {
    source: sourceMeta.source,
    sourceMeta,
    stats: Object.fromEntries(
      normalizedIds.map((id) => [
        id,
        {
          chunkCount: chunksByDocumentId.get(id) ?? 0,
          linkedChunkCount: linkedChunksByDocumentId.get(id) ?? 0,
          candidateCount: candidatesByDocumentId.get(id) ?? 0,
        },
      ]),
    ),
  }
}

export async function getKnowledgeCandidates(options: {
  status?: string
  type?: string
  limit?: number
  offset?: number
}) {
  const supabaseContext = getServerSupabaseContext()
  const limit = Math.max(1, Math.min(options.limit ?? 20, 100))
  const offset = Math.max(0, options.offset ?? 0)

  if (!supabaseContext.client) {
    return {
      ...fallbackSource(),
      items: [],
      total: 0,
      limit,
      offset,
    }
  }

  let query = supabaseContext.client
    .from('knowledge_candidates')
    .select('id, document_id, scenic_area_id, scenic_spot_id, candidate_type, category, question, answer, summary, source_excerpt, llm_confidence, review_status, reviewed_at, created_at', { count: 'exact' })
    .order('created_at', { ascending: false })
    .range(offset, offset + limit - 1)

  if (options.status) {
    query = query.eq('review_status', options.status)
  }

  if (options.type) {
    query = query.eq('candidate_type', options.type)
  }

  const result = await query
  const errors = [result.error?.message]

  if (errors.some(Boolean)) {
    return {
      ...fallbackSource(errors),
      items: [],
      total: 0,
      limit,
      offset,
    }
  }

  const sourceMeta = buildSourceMeta({ context: supabaseContext, errors })

  return {
    source: sourceMeta.source,
    sourceMeta,
    items: result.data ?? [],
    total: result.count ?? 0,
    limit,
    offset,
  }
}

export async function getKnowledgePublishedItems(options: {
  status?: string
  type?: string
  limit?: number
  offset?: number
}) {
  const supabaseContext = getServerSupabaseContext()
  const limit = Math.max(1, Math.min(options.limit ?? 20, 100))
  const offset = Math.max(0, options.offset ?? 0)

  if (!supabaseContext.client) {
    return {
      ...fallbackSource(),
      items: [],
      total: 0,
      limit,
      offset,
    }
  }

  let query = supabaseContext.client
    .from('knowledge_items')
    .select('id, source_document_id, source_candidate_id, scenic_area_id, scenic_spot_id, item_type, category, question, answer, keywords, priority, status, published_at, published_by, created_at, updated_at', { count: 'exact' })
    .order('published_at', { ascending: false, nullsFirst: false })
    .order('created_at', { ascending: false })
    .range(offset, offset + limit - 1)

  if (options.status) {
    query = query.eq('status', options.status)
  }

  if (options.type) {
    query = query.eq('item_type', options.type)
  }

  const result = await query
  const errors = [result.error?.message]

  if (errors.some(Boolean)) {
    return {
      ...fallbackSource(errors),
      items: [],
      total: 0,
      limit,
      offset,
    }
  }

  const sourceMeta = buildSourceMeta({ context: supabaseContext, errors })

  return {
    source: sourceMeta.source,
    sourceMeta,
    items: result.data ?? [],
    total: result.count ?? 0,
    limit,
    offset,
  }
}

export async function getKnowledgeCoverage() {
  const supabaseContext = getServerSupabaseContext()

  if (!supabaseContext.client) {
    return {
      ...fallbackSource(),
      chunkCoverage: buildCoverage(
        demoScenicSpots.map((spot) => ({ id: spot.id, name: spot.name })),
        demoKnowledgeChunks.map((chunk) => ({ scenic_spot_id: chunk.scenic_spot_id })),
        demoFaqs.map((faq) => ({ scenic_spot_id: faq.scenic_spot_id })),
      ),
    }
  }

  const [spotsRes, chunksRes, faqsRes] = await Promise.all([
    supabaseContext.client.from('scenic_spots').select('id, name'),
    supabaseContext.client.from('knowledge_chunks').select('scenic_spot_id').not('scenic_spot_id', 'is', null).limit(5000),
    supabaseContext.client.from('faq_items').select('scenic_spot_id').not('scenic_spot_id', 'is', null).limit(5000),
  ])

  const errors = [
    spotsRes.error?.message,
    chunksRes.error?.message,
    faqsRes.error?.message,
  ]

  if (errors.some(Boolean)) {
    return {
      ...fallbackSource(errors),
      chunkCoverage: buildCoverage(
        demoScenicSpots.map((spot) => ({ id: spot.id, name: spot.name })),
        demoKnowledgeChunks.map((chunk) => ({ scenic_spot_id: chunk.scenic_spot_id })),
        demoFaqs.map((faq) => ({ scenic_spot_id: faq.scenic_spot_id })),
      ),
    }
  }

  const sourceMeta = buildSourceMeta({ context: supabaseContext, errors })

  return {
    source: sourceMeta.source,
    sourceMeta,
    chunkCoverage: buildCoverage(
      (spotsRes.data ?? []) as ScenicSpotRow[],
      (chunksRes.data ?? []) as Pick<KnowledgeChunkLiteRow, 'scenic_spot_id'>[],
      (faqsRes.data ?? []) as Pick<FaqRow, 'scenic_spot_id'>[],
    ),
  }
}

function buildCoverage(
  scenicSpots: ScenicSpotRow[],
  chunks: Array<Pick<KnowledgeChunkLiteRow, 'scenic_spot_id'>>,
  faqs: Array<Pick<FaqRow, 'scenic_spot_id'>>,
) {
  const chunksBySpotId = countById(chunks.map((chunk) => chunk.scenic_spot_id))
  const faqsBySpotId = countById(faqs.map((faq) => faq.scenic_spot_id))

  return scenicSpots
    .map((spot) => ({
      spotId: spot.id,
      spotName: spot.name,
      totalChunks: chunksBySpotId.get(spot.id) ?? 0,
      totalFaqs: faqsBySpotId.get(spot.id) ?? 0,
    }))
    .filter((item) => item.totalChunks > 0 || item.totalFaqs > 0)
    .sort((left, right) => {
      if (right.totalChunks !== left.totalChunks) {
        return right.totalChunks - left.totalChunks
      }

      return right.totalFaqs - left.totalFaqs
    })
}

export async function getKnowledgePreviews() {
  const supabaseContext = getServerSupabaseContext()

  if (!supabaseContext.client) {
    return {
      ...fallbackSource(),
      faqPreview: demoFaqs.slice(0, 10).map((faq) => ({
        ...faq,
        scenicSpotName: demoScenicSpots.find((spot) => spot.id === faq.scenic_spot_id)?.name ?? '通用问题',
        answerPreview: truncateText(faq.answer, 120),
      })),
      chunkPreview: demoKnowledgeChunks.slice(0, 12).map((chunk) => ({
        ...chunk,
        scenicSpotName: demoScenicSpots.find((spot) => spot.id === chunk.scenic_spot_id)?.name ?? '未匹配景点',
        documentTitle: demoKnowledgeDocuments.find((document) => document.id === chunk.document_id)?.title ?? '未知文档',
        contentPreview: truncateText(chunk.content, 140),
      })),
    }
  }

  const [faqsRes, chunksRes, docsRes, spotsRes] = await Promise.all([
    supabaseContext.client
      .from('faq_items')
      .select('id, question, answer, priority, is_active, scenic_spot_id, tags, created_at')
      .order('priority', { ascending: false })
      .limit(10),
    supabaseContext.client
      .from('knowledge_chunks')
      .select('id, document_id, scenic_spot_id, chunk_index, title, content, keywords, created_at')
      .order('chunk_index')
      .limit(12),
    supabaseContext.client.from('knowledge_documents').select('id, title').limit(200),
    supabaseContext.client.from('scenic_spots').select('id, name').limit(500),
  ])

  const errors = [
    faqsRes.error?.message,
    chunksRes.error?.message,
    docsRes.error?.message,
    spotsRes.error?.message,
  ]

  if (errors.some(Boolean)) {
    return {
      ...fallbackSource(errors),
      faqPreview: demoFaqs.slice(0, 10).map((faq) => ({
        ...faq,
        scenicSpotName: demoScenicSpots.find((spot) => spot.id === faq.scenic_spot_id)?.name ?? '通用问题',
        answerPreview: truncateText(faq.answer, 120),
      })),
      chunkPreview: demoKnowledgeChunks.slice(0, 12).map((chunk) => ({
        ...chunk,
        scenicSpotName: demoScenicSpots.find((spot) => spot.id === chunk.scenic_spot_id)?.name ?? '未匹配景点',
        documentTitle: demoKnowledgeDocuments.find((document) => document.id === chunk.document_id)?.title ?? '未知文档',
        contentPreview: truncateText(chunk.content, 140),
      })),
    }
  }

  const spotNameById = new Map(((spotsRes.data ?? []) as ScenicSpotRow[]).map((spot) => [spot.id, spot.name]))
  const documentTitleById = new Map(((docsRes.data ?? []) as Pick<KnowledgeDocumentRow, 'id' | 'title'>[]).map((document) => [document.id, document.title]))
  const sourceMeta = buildSourceMeta({ context: supabaseContext, errors })

  return {
    source: sourceMeta.source,
    sourceMeta,
    faqPreview: ((faqsRes.data ?? []) as FaqRow[]).map((faq) => ({
      ...faq,
      scenicSpotName: faq.scenic_spot_id ? (spotNameById.get(faq.scenic_spot_id) ?? '通用问题') : '通用问题',
      answerPreview: truncateText(faq.answer, 120),
    })),
    chunkPreview: ((chunksRes.data ?? []) as KnowledgeChunkPreviewRow[]).map((chunk) => ({
      ...chunk,
      scenicSpotName: chunk.scenic_spot_id ? (spotNameById.get(chunk.scenic_spot_id) ?? '未匹配景点') : '未匹配景点',
      documentTitle: chunk.document_id ? (documentTitleById.get(chunk.document_id) ?? '未知文档') : '未知文档',
      contentPreview: truncateText(chunk.content ?? '', 140),
    })),
  }
}
