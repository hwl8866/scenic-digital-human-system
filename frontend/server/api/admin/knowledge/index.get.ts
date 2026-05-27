import {
  getKnowledgeCandidates,
  getKnowledgeDocumentList,
  getKnowledgePublishedItems,
} from '../../../utils/admin-knowledge'
import { getServerSupabaseContext } from '../../../utils/supabase'

export default defineEventHandler(async () => {
  const [documentsPayload, candidatesPayload, itemsPayload] = await Promise.all([
    getKnowledgeDocumentList(80),
    getKnowledgeCandidates({ limit: 80 }),
    getKnowledgePublishedItems({ limit: 80 }),
  ])

  const supabaseContext = getServerSupabaseContext()
  let scenicSpots: any[] = []
  if (supabaseContext.client) {
    const { data } = await supabaseContext.client
      .from('scenic_spots')
      .select('id, scenic_area_id, spot_code, name, location, status, source_document_id, sort_order, structure_parameters, core_function, cultural_meaning, detailed_description, highlights, performance_opening_info, remarks, created_at, updated_at')
      .order('sort_order', { ascending: true })
      .order('spot_code', { ascending: true })
      .limit(200)
    scenicSpots = data ?? []
  }

  return {
    source: documentsPayload.source ?? candidatesPayload.source ?? itemsPayload.source ?? 'supabase',
    sourceMeta: candidatesPayload.sourceMeta ?? itemsPayload.sourceMeta,
    summary: {
      totalDocuments: documentsPayload.documents.length,
      totalChunks: 0,
      totalFaqs: itemsPayload.items.filter((item: any) => item.item_type === 'faq').length,
      activeFaqs: itemsPayload.items.filter((item: any) => item.item_type === 'faq' && item.status === 'published').length,
      linkedChunks: 0,
      unmatchedChunks: 0,
      latestDocumentCreatedAt: documentsPayload.documents[0]?.created_at ?? null,
    },
    documents: documentsPayload.documents,
    candidates: candidatesPayload.items,
    items: itemsPayload.items,
    scenicSpots,
    chunkCoverage: [],
    faqPreview: [],
    chunkPreview: [],
  }
})
