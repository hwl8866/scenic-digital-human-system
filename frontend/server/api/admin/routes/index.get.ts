import { demoRoutes } from '../../../utils/demo-data'
import { buildSourceMeta, getServerSupabaseContext } from '../../../utils/supabase'

export default defineEventHandler(async () => {
  const supabaseContext = getServerSupabaseContext()

  if (!supabaseContext.client) {
    const sourceMeta = buildSourceMeta({ context: supabaseContext })

    return {
      source: sourceMeta.source,
      sourceMeta,
      total: demoRoutes.length,
      items: demoRoutes,
    }
  }

  const { data, error } = await supabaseContext.client
    .from('scenic_routes')
    .select('id, name, slug, description, theme, suitable_for, estimated_duration_minutes, difficulty_level, is_active')
    .order('name')

  const sourceMeta = buildSourceMeta({
    context: supabaseContext,
    errors: [error?.message],
  })

  return {
    source: sourceMeta.source,
    sourceMeta,
    total: data?.length ?? demoRoutes.length,
    items: data ?? demoRoutes,
  }
})
