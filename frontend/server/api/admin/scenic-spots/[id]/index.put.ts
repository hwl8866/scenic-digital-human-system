import { getServerSupabaseContext } from '../../../../utils/supabase'

export default defineEventHandler(async (event) => {
  const spotId = getRouterParam(event, 'id')

  if (!spotId) {
    throw createError({
      statusCode: 400,
      statusMessage: 'spot id is required',
    })
  }

  const body = await readBody(event)
  const supabaseContext = getServerSupabaseContext()
  if (!supabaseContext.client) {
    throw createError({
      statusCode: 503,
      statusMessage: 'Supabase is not configured.',
    })
  }

  const { data, error } = await supabaseContext.client
    .from('scenic_spots')
    .update({
      scenic_area_id: body.scenic_area_id ?? null,
      spot_code: body.spot_code ?? null,
      name: body.spot_name || body.name || '未命名景点',
      location: body.location ?? null,
      short_description: body.core_function ?? null,
      full_description: body.detailed_description ?? null,
      structure_parameters: body.structure_parameters ?? null,
      core_function: body.core_function ?? null,
      cultural_meaning: body.cultural_meaning ?? null,
      detailed_description: body.detailed_description ?? null,
      highlights: body.highlights ?? null,
      performance_opening_info: body.performance_opening_info ?? null,
      remarks: body.remarks ?? null,
      source_document_id: body.source_document_id ?? null,
      sort_order: body.sort_order ?? 0,
      status: body.status ?? 'draft',
    })
    .eq('id', spotId)
    .select('id, scenic_area_id, spot_code, name, location, status, source_document_id, sort_order, structure_parameters, core_function, cultural_meaning, detailed_description, highlights, performance_opening_info, remarks')
    .single()

  if (error) {
    throw createError({
      statusCode: 500,
      statusMessage: error.message,
    })
  }

  return data
})
