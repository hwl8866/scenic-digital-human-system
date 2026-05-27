import { getServerSupabaseContext } from '../../../utils/supabase'

export default defineEventHandler(async (event) => {
  const body = await readBody(event)
  const items = Array.isArray(body.items) ? body.items : []

  const supabaseContext = getServerSupabaseContext()
  if (!supabaseContext.client) {
    throw createError({
      statusCode: 503,
      statusMessage: 'Supabase is not configured.',
    })
  }

  let publishedCount = 0

  for (const item of items) {
    const spotId = item.id
    if (!spotId) {
      continue
    }

    const { error } = await supabaseContext.client
      .from('scenic_spots')
      .update({
        scenic_area_id: item.scenic_area_id ?? null,
        spot_code: item.spot_code ?? null,
        name: item.spot_name || item.name || '未命名景点',
        location: item.location ?? null,
        short_description: item.core_function ?? null,
        full_description: item.detailed_description ?? null,
        structure_parameters: item.structure_parameters ?? null,
        core_function: item.core_function ?? null,
        cultural_meaning: item.cultural_meaning ?? null,
        detailed_description: item.detailed_description ?? null,
        highlights: item.highlights ?? null,
        performance_opening_info: item.performance_opening_info ?? null,
        remarks: item.remarks ?? null,
        source_document_id: item.source_document_id ?? null,
        sort_order: item.sort_order ?? 0,
        status: 'active',
      })
      .eq('id', spotId)

    if (error) {
      throw createError({
        statusCode: 500,
        statusMessage: error.message,
      })
    }
    publishedCount += 1
  }

  return {
    published_count: publishedCount,
  }
})
