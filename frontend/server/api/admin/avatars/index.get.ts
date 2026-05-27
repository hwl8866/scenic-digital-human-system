import { demoAvatarPackages } from '../../../utils/demo-data'
import {
  avatarConfigSelect,
  normalizeAvatarConfigRow,
  type AvatarAssetRow,
  type AvatarConfigRow,
} from '../../../utils/avatar-package'
import { buildSourceMeta, getServerSupabaseContext } from '../../../utils/supabase'
import { listFallbackVoiceProfiles } from '../../../utils/voice-profile'

type VoiceProfileRow = {
  voice_code: string
  name: string
  gender: string
  language: string
  provider: string
  status: string
}

const fallbackVoiceOptions = listFallbackVoiceProfiles().map((item) => ({
  voiceId: item.voiceId,
  label: item.label,
  gender: item.gender,
  language: item.language,
  provider: item.provider,
  status: item.status,
}))

function buildFallbackData() {
  const configs = demoAvatarPackages.map((item) => {
    const normalized = normalizeAvatarConfigRow({
      id: item.id,
      scenic_area_id: null,
      name: item.name,
      gender: item.gender,
      avatar_asset_id: item.id,
      hair_style: item.hair_style,
      costume_style: item.costume_style,
      voice_id: item.voice_id,
      appearance_name: item.appearance_name,
      costume_name: item.costume_name,
      avatar_image_url: item.preview_image_url,
      is_active: true,
      avatar_asset: {
        id: item.id,
        asset_code: item.package_id,
        gender: item.gender,
        hair_style: item.hair_style,
        costume_style: item.costume_style,
        preview_image_url: item.preview_image_url,
        idle_asset_url: item.assets.idle.url,
        listening_asset_url: item.assets.listening.url,
        speaking_asset_url: item.assets.speaking.url,
        greeting_asset_url: item.assets.greeting.url,
        lip_sync_mode: 'viseme',
        status: 'active',
      },
    })

    return {
      ...normalized,
      configId: item.id,
      scenicAreaId: null,
      avatarAssetId: item.id,
      voiceId: item.voice_id,
      gender: item.gender,
      isActive: true,
    }
  })

  const assets = demoAvatarPackages.map((item) => ({
    id: item.id,
    assetCode: item.package_id,
    gender: item.gender,
    hairStyle: item.hair_style,
    costumeStyle: item.costume_style,
    previewImageUrl: item.preview_image_url,
    idleAssetUrl: item.assets.idle.url,
    listeningAssetUrl: item.assets.listening.url,
    speakingAssetUrl: item.assets.speaking.url,
    greetingAssetUrl: item.assets.greeting.url,
    lipSyncMode: 'viseme',
    status: 'active',
  }))

  return {
    configs,
    assets,
    voiceOptions: [...fallbackVoiceOptions],
    summary: {
      totalConfigs: configs.length,
      activeConfigs: configs.length,
      totalAssets: assets.length,
      activeAssets: assets.length,
    },
  }
}

function normalizeAssetRow(row: AvatarAssetRow) {
  return {
    id: row.id,
    assetCode: row.asset_code,
    gender: row.gender,
    hairStyle: row.hair_style,
    costumeStyle: row.costume_style,
    previewImageUrl: row.preview_image_url ?? '',
    idleAssetUrl: row.idle_asset_url ?? '',
    listeningAssetUrl: row.listening_asset_url ?? '',
    speakingAssetUrl: row.speaking_asset_url ?? '',
    greetingAssetUrl: row.greeting_asset_url ?? '',
    lipSyncMode: row.lip_sync_mode ?? 'viseme',
    status: row.status ?? 'active',
  }
}

function normalizeVoiceProfileRow(row: VoiceProfileRow) {
  return {
    voiceId: row.voice_code,
    label: row.name,
    gender: row.gender,
    language: row.language,
    provider: row.provider,
    status: row.status,
  }
}

function normalizeAdminConfigRow(row: AvatarConfigRow) {
  const normalized = normalizeAvatarConfigRow(row)

  return {
    ...normalized,
    configId: row.id,
    scenicAreaId: row.scenic_area_id ?? null,
    avatarAssetId: row.avatar_asset_id,
    voiceId: row.voice_id ?? 'voice_default',
    gender: row.gender,
    isActive: row.is_active !== false,
  }
}

export default defineEventHandler(async () => {
  const supabaseContext = getServerSupabaseContext()

  if (!supabaseContext.client) {
    const sourceMeta = buildSourceMeta({ context: supabaseContext })

    return {
      source: sourceMeta.source,
      sourceMeta,
      ...buildFallbackData(),
    }
  }

  const [configsRes, assetsRes, voiceProfilesRes] = await Promise.all([
    supabaseContext.client
      .from('avatar_configs')
      .select(avatarConfigSelect)
      .order('created_at'),
    supabaseContext.client
      .from('avatar_assets')
      .select('id, asset_code, gender, hair_style, costume_style, preview_image_url, idle_asset_url, listening_asset_url, speaking_asset_url, greeting_asset_url, lip_sync_mode, status')
      .order('created_at'),
    supabaseContext.client
      .from('voice_profiles')
      .select('voice_code, name, gender, language, provider, status')
      .eq('status', 'active')
      .order('created_at'),
  ])

  const errors = [
    configsRes.error?.message,
    assetsRes.error?.message,
    voiceProfilesRes.error?.message,
  ]
  const sourceMeta = buildSourceMeta({
    context: supabaseContext,
    errors,
  })

  if (errors.some(Boolean)) {
    return {
      source: sourceMeta.source,
      sourceMeta,
      ...buildFallbackData(),
    }
  }

  const configs = ((configsRes.data as AvatarConfigRow[] | null) ?? []).map(normalizeAdminConfigRow)
  const assets = ((assetsRes.data as AvatarAssetRow[] | null) ?? []).map(normalizeAssetRow)
  const dbVoiceOptions = ((voiceProfilesRes.data as VoiceProfileRow[] | null) ?? []).map(normalizeVoiceProfileRow)
  const voiceOptions = [
    ...dbVoiceOptions,
    ...fallbackVoiceOptions.filter((fallback) => !dbVoiceOptions.some((item) => item.voiceId === fallback.voiceId)),
  ]

  return {
    source: sourceMeta.source,
    sourceMeta,
    configs,
    assets,
    voiceOptions: voiceOptions.length > 0 ? voiceOptions : [...fallbackVoiceOptions],
    summary: {
      totalConfigs: configs.length,
      activeConfigs: configs.filter((item) => item.isActive).length,
      totalAssets: assets.length,
      activeAssets: assets.filter((item) => item.status === 'active').length,
    },
  }
})
