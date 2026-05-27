import { getServerSupabaseContext } from '../../../../utils/supabase'

export default defineEventHandler(async (event) => {
  const spotId = getRouterParam(event, 'id')

  if (!spotId) {
    throw createError({
      statusCode: 400,
      statusMessage: 'spot id is required',
    })
  }

  const supabaseContext = getServerSupabaseContext()
  if (!supabaseContext.client) {
    throw createError({
      statusCode: 503,
      statusMessage: 'Supabase is not configured.',
    })
  }

  const { data, error } = await supabaseContext.client
    .from('scenic_spots')
    .update({ status: 'active' })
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
