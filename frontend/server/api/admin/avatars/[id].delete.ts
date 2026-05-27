import { getServerSupabaseContext } from '../../../utils/supabase'

export default defineEventHandler(async (event) => {
  const supabaseContext = getServerSupabaseContext()
  const id = getRouterParam(event, 'id')

  if (!id) {
    throw createError({
      statusCode: 400,
      statusMessage: 'Missing avatar config id',
    })
  }

  if (!supabaseContext.client) {
    throw createError({
      statusCode: 503,
      statusMessage: 'Supabase is not configured',
    })
  }

  const countRes = await supabaseContext.client
    .from('avatar_configs')
    .select('id', { count: 'exact', head: true })

  if (countRes.error) {
    throw createError({
      statusCode: 500,
      statusMessage: countRes.error.message || 'Failed to count avatar configs',
    })
  }

  if ((countRes.count ?? 0) <= 1) {
    throw createError({
      statusCode: 409,
      statusMessage: 'At least one avatar config must remain',
    })
  }

  const deleteRes = await supabaseContext.client
    .from('avatar_configs')
    .delete()
    .eq('id', id)
    .select('id')
    .single()

  if (deleteRes.error) {
    throw createError({
      statusCode: 500,
      statusMessage: deleteRes.error.message || 'Failed to delete avatar config',
    })
  }

  return {
    success: true,
    id,
  }
})
