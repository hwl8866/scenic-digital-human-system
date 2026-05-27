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

  const { error } = await supabaseContext.client
    .from('scenic_spots')
    .delete()
    .eq('id', spotId)

  if (error) {
    throw createError({
      statusCode: 500,
      statusMessage: error.message,
    })
  }

  return { id: spotId, deleted: true }
})
