import { demoScenicSpots } from '../../../utils/demo-data'
import { buildSourceMeta, getServerSupabaseContext } from '../../../utils/supabase'

export default defineEventHandler(async () => {
  const supabaseContext = getServerSupabaseContext()

  if (!supabaseContext.client) {
    const sourceMeta = buildSourceMeta({ context: supabaseContext })

    return {
      source: sourceMeta.source,
      sourceMeta,
      total: demoScenicSpots.length,
      items: demoScenicSpots,
    }
  }

  const { data, error } = await supabaseContext.client
    .from('scenic_spots')
    .select('id, scenic_area_id, spot_code, name, slug, short_description, full_description, location, tags, recommended_duration_minutes, opening_hours, status, source_document_id, sort_order, structure_parameters, core_function, cultural_meaning, detailed_description, highlights, performance_opening_info, remarks, created_at, updated_at')
    .order('sort_order', { ascending: true })
    .order('spot_code', { ascending: true })

  const sourceMeta = buildSourceMeta({
    context: supabaseContext,
    errors: [error?.message],
  })

  return {
    source: sourceMeta.source,
    sourceMeta,
    total: data?.length ?? demoScenicSpots.length,
    items: (data ?? demoScenicSpots).map((spot: any) => ({
      ...spot,
      spot_name: spot.spot_name || spot.name,
    })),
  }
})
