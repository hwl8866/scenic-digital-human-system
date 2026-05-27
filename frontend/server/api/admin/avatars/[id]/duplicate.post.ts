import {
  avatarConfigSelect,
  normalizeAvatarConfigRow,
  type AvatarConfigRow,
} from '../../../../utils/avatar-package'
import { getServerSupabaseContext } from '../../../../utils/supabase'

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

  const originalRes = await supabaseContext.client
    .from('avatar_configs')
    .select('*')
    .eq('id', id)
    .single()

  if (originalRes.error || !originalRes.data) {
    throw createError({
      statusCode: 404,
      statusMessage: 'Avatar config not found',
    })
  }

  const original = originalRes.data as AvatarConfigRow
  const duplicateName = `${original.name} 副本`

  const insertRes = await supabaseContext.client
    .from('avatar_configs')
    .insert({
      scenic_area_id: original.scenic_area_id ?? null,
      name: duplicateName,
      gender: original.gender,
      avatar_asset_id: original.avatar_asset_id,
      hair_style: original.hair_style ?? null,
      costume_style: original.costume_style ?? null,
      voice_id: original.voice_id ?? null,
      appearance_name: original.appearance_name ?? null,
      costume_name: original.costume_name ?? null,
      avatar_image_url: original.avatar_image_url ?? null,
      is_active: original.is_active !== false,
    })
    .select(avatarConfigSelect)
    .single()

  if (insertRes.error || !insertRes.data) {
    throw createError({
      statusCode: 500,
      statusMessage: insertRes.error?.message || 'Failed to duplicate avatar config',
    })
  }

  const row = insertRes.data as AvatarConfigRow
  const normalized = normalizeAvatarConfigRow(row)

  return {
    success: true,
    config: {
      ...normalized,
      configId: row.id,
      scenicAreaId: row.scenic_area_id ?? null,
      avatarAssetId: row.avatar_asset_id,
      voiceId: row.voice_id ?? 'voice_default',
      gender: row.gender,
      isActive: row.is_active !== false,
    },
  }
})
