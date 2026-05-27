import {
  avatarConfigSelect,
  normalizeAvatarConfigRow,
  type AvatarAssetRow,
  type AvatarConfigRow,
} from '../../../utils/avatar-package'
import { getServerSupabaseContext } from '../../../utils/supabase'

type CreateAvatarConfigBody = {
  name?: string
  scenicAreaId?: string | null
  avatarAssetId?: string
  voiceId?: string
  hairStyle?: string
  costumeStyle?: string
  appearanceName?: string
  costumeName?: string
  isActive?: boolean
}

function badRequest(statusMessage: string) {
  throw createError({
    statusCode: 400,
    statusMessage,
  })
}

export default defineEventHandler(async (event) => {
  const supabaseContext = getServerSupabaseContext()

  if (!supabaseContext.client) {
    throw createError({
      statusCode: 503,
      statusMessage: 'Supabase is not configured',
    })
  }

  const body = await readBody<CreateAvatarConfigBody>(event)
  const name = body?.name?.trim()
  const scenicAreaId = body?.scenicAreaId?.trim() || null
  const avatarAssetId = body?.avatarAssetId?.trim()
  const voiceId = body?.voiceId?.trim()
  const hairStyle = body?.hairStyle?.trim()
  const costumeStyle = body?.costumeStyle?.trim()
  const appearanceName = body?.appearanceName?.trim()
  const costumeName = body?.costumeName?.trim()
  const isActive = body?.isActive

  if (!name) badRequest('name is required')
  if (!avatarAssetId) badRequest('avatarAssetId is required')
  if (!voiceId) badRequest('voiceId is required')
  if (!hairStyle) badRequest('hairStyle is required')
  if (!costumeStyle) badRequest('costumeStyle is required')
  if (!appearanceName) badRequest('appearanceName is required')
  if (!costumeName) badRequest('costumeName is required')
  if (typeof isActive !== 'boolean') badRequest('isActive must be boolean')

  const assetRes = await supabaseContext.client
    .from('avatar_assets')
    .select('id, preview_image_url, gender')
    .eq('id', avatarAssetId)
    .single()

  const voiceRes = await supabaseContext.client
    .from('voice_profiles')
    .select('voice_code')
    .eq('voice_code', voiceId)
    .eq('status', 'active')
    .single()

  if (assetRes.error || !assetRes.data) {
    throw createError({
      statusCode: 404,
      statusMessage: 'Avatar asset not found',
    })
  }

  if (voiceRes.error || !voiceRes.data) {
    throw createError({
      statusCode: 404,
      statusMessage: 'Voice profile not found',
    })
  }

  const asset = assetRes.data as Pick<AvatarAssetRow, 'id' | 'preview_image_url' | 'gender'>

  const insertRes = await supabaseContext.client
    .from('avatar_configs')
    .insert({
      scenic_area_id: scenicAreaId,
      name,
      gender: asset.gender,
      avatar_asset_id: avatarAssetId,
      hair_style: hairStyle,
      costume_style: costumeStyle,
      voice_id: voiceId,
      appearance_name: appearanceName,
      costume_name: costumeName,
      avatar_image_url: asset.preview_image_url ?? null,
      is_active: isActive,
    })
    .select(avatarConfigSelect)
    .single()

  if (insertRes.error || !insertRes.data) {
    throw createError({
      statusCode: 500,
      statusMessage: insertRes.error?.message || 'Failed to create avatar config',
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
      voiceId: row.voice_id ?? voiceId,
      gender: row.gender,
      isActive: row.is_active !== false,
    },
  }
})
