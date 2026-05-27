import {
  avatarConfigSelect,
  normalizeAvatarConfigRow,
  type AvatarAssetRow,
  type AvatarConfigRow,
} from '../../../utils/avatar-package'
import { getServerSupabaseContext } from '../../../utils/supabase'

type UpdateAvatarConfigBody = {
  name?: string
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
  const id = getRouterParam(event, 'id')

  if (!id) {
    badRequest('Missing avatar config id')
  }

  if (!supabaseContext.client) {
    throw createError({
      statusCode: 503,
      statusMessage: 'Supabase is not configured',
    })
  }

  const body = await readBody<UpdateAvatarConfigBody>(event)
  const name = body?.name?.trim()
  const avatarAssetId = body?.avatarAssetId?.trim()
  const voiceId = body?.voiceId?.trim()
  const hairStyle = body?.hairStyle?.trim()
  const costumeStyle = body?.costumeStyle?.trim()
  const appearanceName = body?.appearanceName?.trim()
  const costumeName = body?.costumeName?.trim()
  const isActive = body?.isActive

  if (!name) {
    badRequest('name is required')
  }

  if (!avatarAssetId) {
    badRequest('avatarAssetId is required')
  }

  if (!voiceId) {
    badRequest('voiceId is required')
  }

  if (!hairStyle) {
    badRequest('hairStyle is required')
  }

  if (!costumeStyle) {
    badRequest('costumeStyle is required')
  }

  if (!appearanceName) {
    badRequest('appearanceName is required')
  }

  if (!costumeName) {
    badRequest('costumeName is required')
  }

  if (typeof isActive !== 'boolean') {
    badRequest('isActive must be boolean')
  }

  const assetRes = await supabaseContext.client
    .from('avatar_assets')
    .select('id, preview_image_url, hair_style, costume_style, gender')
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

  const asset = assetRes.data as Pick<AvatarAssetRow, 'id' | 'preview_image_url' | 'hair_style' | 'costume_style' | 'gender'>

  const updateRes = await supabaseContext.client
    .from('avatar_configs')
    .update({
      name,
      avatar_asset_id: avatarAssetId,
      voice_id: voiceId,
      hair_style: hairStyle,
      costume_style: costumeStyle,
      appearance_name: appearanceName,
      costume_name: costumeName,
      avatar_image_url: asset.preview_image_url ?? null,
      gender: asset.gender,
      is_active: isActive,
    })
    .eq('id', id)
    .select(avatarConfigSelect)
    .single()

  if (updateRes.error || !updateRes.data) {
    throw createError({
      statusCode: 500,
      statusMessage: updateRes.error?.message || 'Failed to update avatar config',
    })
  }

  const normalized = normalizeAvatarConfigRow(updateRes.data as AvatarConfigRow)

  return {
    success: true,
    config: {
      ...normalized,
      configId: id,
      scenicAreaId: (updateRes.data as AvatarConfigRow).scenic_area_id ?? null,
      avatarAssetId,
      voiceId,
      gender: (updateRes.data as AvatarConfigRow).gender,
      isActive,
      name,
      appearanceName,
      costumeName,
    },
  }
})
