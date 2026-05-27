import type { GuideAvatarAssetPackage } from '../../app/types/guide'

export type AvatarAssetRow = {
  id: string
  asset_code: string
  gender: 'female' | 'male'
  hair_style: string
  costume_style: string
  preview_image_url?: string | null
  idle_asset_url?: string | null
  listening_asset_url?: string | null
  speaking_asset_url?: string | null
  greeting_asset_url?: string | null
  lip_sync_mode?: string | null
  status?: string | null
}

export type AvatarConfigRow = {
  id: string
  scenic_area_id?: string | null
  name: string
  gender: 'female' | 'male'
  avatar_asset_id: string
  hair_style?: string | null
  costume_style?: string | null
  voice_id?: string | null
  appearance_name?: string | null
  costume_name?: string | null
  avatar_image_url?: string | null
  is_active?: boolean | null
  avatar_asset?: AvatarAssetRow | AvatarAssetRow[] | null
  voice_profile?: {
    voice_code: string
    name: string
  } | Array<{
    voice_code: string
    name: string
  }> | null
}

const fallbackImage = '/avatars/lingxi-placeholder.svg'
const fallbackVoiceNames: Record<string, string> = {
  voice_warm_female: '温柔讲解女声',
  voice_steady_male: '沉稳讲解男声',
  voice_default: '默认讲解声线',
  voice_gentle_female: '知性温柔女声',
  voice_bright_female: '明亮亲和女声',
  voice_calm_male: '清朗讲解男声',
  voice_natural_male: '自然叙述男声',
}

export const avatarConfigSelect = `
  id,
  scenic_area_id,
  name,
  gender,
  avatar_asset_id,
  hair_style,
  costume_style,
  voice_id,
  appearance_name,
  costume_name,
  avatar_image_url,
  is_active,
  voice_profile:voice_profiles!avatar_configs_voice_id_fkey (
    voice_code,
    name
  ),
  avatar_asset:avatar_assets!avatar_configs_avatar_asset_id_fkey (
    id,
    asset_code,
    gender,
    hair_style,
    costume_style,
    preview_image_url,
    idle_asset_url,
    listening_asset_url,
    speaking_asset_url,
    greeting_asset_url,
    lip_sync_mode,
    status
  )
`

export function normalizeAvatarConfigRow(row: AvatarConfigRow): GuideAvatarAssetPackage {
  const asset = Array.isArray(row.avatar_asset) ? row.avatar_asset[0] : row.avatar_asset
  const voiceProfile = Array.isArray(row.voice_profile) ? row.voice_profile[0] : row.voice_profile
  const previewImageUrl = row.avatar_image_url || asset?.preview_image_url || fallbackImage
  const gender = row.gender || asset?.gender || 'female'
  const hairStyle = row.hair_style || asset?.hair_style || 'default'
  const costumeStyle = row.costume_style || asset?.costume_style || 'default'
  const voiceId = row.voice_id || `voice_${gender}`
  const voiceName = voiceProfile?.name || fallbackVoiceNames[voiceId] || voiceId.replace(/^voice_/, '')
  const avatarKey = gender === 'male' ? 'male_guide' : 'female_guide'

  return {
    id: row.id,
    packageId: asset?.asset_code || `${avatarKey}_${hairStyle}_${costumeStyle}_v1`,
    avatarKey,
    profileKey: `${avatarKey}_${hairStyle}_${costumeStyle}`,
    name: row.name,
    label: gender === 'male' ? '男导游' : '女导游',
    gender,
    appearanceName: row.appearance_name || '',
    costumeName: row.costume_name || '',
    hairStyle,
    costumeStyle,
    voiceId,
    voiceName,
    previewImageUrl,
    stageImageUrl: asset?.idle_asset_url || previewImageUrl,
    assets: {
      idle: { kind: 'image', url: asset?.idle_asset_url || previewImageUrl },
      listening: { kind: 'image', url: asset?.listening_asset_url || previewImageUrl },
      speaking: { kind: 'image', url: asset?.speaking_asset_url || previewImageUrl },
      greeting: { kind: 'image', url: asset?.greeting_asset_url || previewImageUrl },
    },
  }
}

export function normalizeHomeAvatarSummary(row: AvatarConfigRow) {
  return {
    id: row.id,
    name: row.name,
    appearanceName: row.appearance_name || '',
    costumeName: row.costume_name || '',
  }
}
