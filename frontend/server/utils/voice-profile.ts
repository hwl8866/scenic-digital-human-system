import { getServerSupabaseContext } from './supabase'

export type VoiceProfileSummary = {
  voiceId: string
  label: string
  gender: string
  language: string
  provider: string
  providerVoiceId: string
  status: string
}

export const fallbackVoiceProfiles: Record<string, VoiceProfileSummary> = {
  voice_warm_female: {
    voiceId: 'voice_warm_female',
    label: '温柔讲解女声',
    gender: 'female',
    language: 'zh-CN',
    provider: 'dashscope',
    providerVoiceId: 'Serena',
    status: 'active',
  },
  voice_steady_male: {
    voiceId: 'voice_steady_male',
    label: '沉稳讲解男声',
    gender: 'male',
    language: 'zh-CN',
    provider: 'dashscope',
    providerVoiceId: 'Ryan',
    status: 'active',
  },
  voice_default: {
    voiceId: 'voice_default',
    label: '默认讲解声线',
    gender: 'neutral',
    language: 'zh-CN',
    provider: 'dashscope',
    providerVoiceId: 'Serena',
    status: 'active',
  },
  voice_gentle_female: {
    voiceId: 'voice_gentle_female',
    label: '知性温柔女声',
    gender: 'female',
    language: 'zh-CN',
    provider: 'dashscope',
    providerVoiceId: 'Maia',
    status: 'active',
  },
  voice_bright_female: {
    voiceId: 'voice_bright_female',
    label: '明亮亲和女声',
    gender: 'female',
    language: 'zh-CN',
    provider: 'dashscope',
    providerVoiceId: 'Cherry',
    status: 'active',
  },
  voice_calm_male: {
    voiceId: 'voice_calm_male',
    label: '清朗讲解男声',
    gender: 'male',
    language: 'zh-CN',
    provider: 'dashscope',
    providerVoiceId: 'Kai',
    status: 'active',
  },
  voice_natural_male: {
    voiceId: 'voice_natural_male',
    label: '自然叙述男声',
    gender: 'male',
    language: 'zh-CN',
    provider: 'dashscope',
    providerVoiceId: 'Ethan',
    status: 'active',
  },
}

type VoiceProfileRow = {
  voice_code: string
  name: string
  gender: string
  language: string
  provider: string
  provider_voice_id?: string | null
  status: string
}

export function listFallbackVoiceProfiles(): VoiceProfileSummary[] {
  return Object.values(fallbackVoiceProfiles)
}

function normalizeVoiceProfileRow(row: VoiceProfileRow): VoiceProfileSummary {
  return {
    voiceId: row.voice_code,
    label: row.name,
    gender: row.gender,
    language: row.language,
    provider: row.provider,
    providerVoiceId: row.provider_voice_id?.trim() || row.voice_code,
    status: row.status,
  }
}

export async function resolveVoiceProfile(voiceId: string): Promise<VoiceProfileSummary | null> {
  const normalizedVoiceId = voiceId.trim()
  if (!normalizedVoiceId) {
    return null
  }

  const supabaseContext = getServerSupabaseContext()
  if (!supabaseContext.client) {
    return fallbackVoiceProfiles[normalizedVoiceId] ?? null
  }

  const voiceRes = await supabaseContext.client
    .from('voice_profiles')
    .select('voice_code, name, gender, language, provider, provider_voice_id, status')
    .eq('voice_code', normalizedVoiceId)
    .eq('status', 'active')
    .single()

  if (voiceRes.error || !voiceRes.data) {
    return fallbackVoiceProfiles[normalizedVoiceId] ?? null
  }

  return normalizeVoiceProfileRow(voiceRes.data as VoiceProfileRow)
}
