import {
  demoAvatar,
  demoAvatarPackages,
  demoFaqs,
  demoRoutes,
  demoScenicAreas,
  demoScenicSpots,
} from '../../utils/demo-data'
import {
  avatarConfigSelect,
  normalizeAvatarConfigRow,
  type AvatarConfigRow,
} from '../../utils/avatar-package'
import { buildSourceMeta, getServerSupabaseContext } from '../../utils/supabase'

type GuideFaqRow = {
  question: string
  answer?: string
  priority?: number
}

const quickActions = [
  { key: 'route', label: '找路线', description: '按兴趣和时长推荐路线' },
  { key: 'spots', label: '逛景点', description: '查看核心景点讲解' },
  { key: 'service', label: '实用服务', description: '门票、时间、演艺与贴士' },
] as const

export default defineEventHandler(async () => {
  const supabaseContext = getServerSupabaseContext()

  if (!supabaseContext.client) {
    const sourceMeta = buildSourceMeta({ context: supabaseContext })

    return {
      success: true,
      source: sourceMeta.source,
      sourceMeta,
      defaultScenicAreaId: demoScenicAreas[0]?.id ?? 'lingshan',
      scenicAreas: demoScenicAreas.map((item) => ({
        id: item.id,
        name: item.name,
        theme: item.theme,
        coverImage: item.cover_image_url,
      })),
      avatar: normalizeAvatarConfigRow({
        ...demoAvatar,
        gender: demoAvatar.gender,
        avatar_asset_id: demoAvatar.id,
        hair_style: demoAvatar.hair_style,
        costume_style: demoAvatar.costume_style,
        voice_id: demoAvatar.voice_id,
        appearance_name: demoAvatar.appearance_name,
        costume_name: demoAvatar.costume_name,
        avatar_image_url: demoAvatar.preview_image_url,
        avatar_asset: {
          id: demoAvatar.id,
          asset_code: demoAvatar.package_id,
          gender: demoAvatar.gender,
          hair_style: demoAvatar.hair_style,
          costume_style: demoAvatar.costume_style,
          preview_image_url: demoAvatar.preview_image_url,
          idle_asset_url: demoAvatar.assets.idle.url,
          listening_asset_url: demoAvatar.assets.listening.url,
          speaking_asset_url: demoAvatar.assets.speaking.url,
          greeting_asset_url: demoAvatar.assets.greeting.url,
          lip_sync_mode: 'viseme',
          status: 'active',
        },
      }),
      avatarOptions: demoAvatarPackages.map((item) => normalizeAvatarConfigRow({
        ...item,
        gender: item.gender,
        avatar_asset_id: item.id,
        hair_style: item.hair_style,
        costume_style: item.costume_style,
        voice_id: item.voice_id,
        appearance_name: item.appearance_name,
        costume_name: item.costume_name,
        avatar_image_url: item.preview_image_url,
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
      })),
      quickActions,
      featuredRoutes: demoRoutes.slice(0, 3).map((route) => ({
        id: route.id,
        scenicAreaId: route.scenic_area_id,
        name: route.name,
        estimatedDurationMinutes: route.estimated_duration_minutes,
      })),
      hotSpots: demoScenicSpots.slice(0, 4).map((spot) => ({
        id: spot.id,
        scenicAreaId: spot.scenic_area_id,
        name: spot.name,
        image: spot.hero_image_url,
      })),
      quickQuestions: demoFaqs.map((item) => item.question),
      featuredFaqs: demoFaqs.slice(0, 4),
      knowledgeSummary: {
        totalDocuments: 2,
        totalFaqs: demoFaqs.length,
        totalScenicSpots: demoScenicSpots.length,
      },
    }
  }

  const [avatarConfigsRes, spotsRes, routesRes, faqRes, documentsRes] = await Promise.all([
    supabaseContext.client
      .from('avatar_configs')
      .select(avatarConfigSelect)
      .eq('is_active', true)
      .order('created_at'),
    supabaseContext.client
      .from('scenic_spots')
      .select('id, name, slug, short_description, tags, recommended_duration_minutes, opening_hours')
      .eq('status', 'published')
      .order('name'),
    supabaseContext.client
      .from('scenic_routes')
      .select('id, name, slug, description, theme, suitable_for, estimated_duration_minutes')
      .eq('is_active', true)
      .order('name'),
    supabaseContext.client
      .from('faq_items')
      .select('question, answer, priority')
      .eq('is_active', true)
      .order('priority', { ascending: false })
      .limit(6),
    supabaseContext.client
      .from('knowledge_documents')
      .select('id', { count: 'exact', head: true }),
  ])

  const sourceMeta = buildSourceMeta({
    context: supabaseContext,
    errors: [
      avatarConfigsRes.error?.message,
      spotsRes.error?.message,
      routesRes.error?.message,
      faqRes.error?.message,
      documentsRes.error?.message,
    ],
  })

  const faqItems = (faqRes.data as GuideFaqRow[] | null) ?? []
  const avatarConfigRows = (avatarConfigsRes.data as AvatarConfigRow[] | null) ?? []
  const avatarOptions = avatarConfigRows.map(normalizeAvatarConfigRow)
  const defaultAvatar = avatarOptions[0]

  return {
    success: true,
    source: sourceMeta.source,
    sourceMeta,
    defaultScenicAreaId: demoScenicAreas[0]?.id ?? 'lingshan',
    scenicAreas: demoScenicAreas.map((item) => ({
      id: item.id,
      name: item.name,
      theme: item.theme,
      coverImage: item.cover_image_url,
    })),
    avatar: defaultAvatar ?? normalizeAvatarConfigRow({
      ...demoAvatar,
      gender: demoAvatar.gender,
      avatar_asset_id: demoAvatar.id,
      hair_style: demoAvatar.hair_style,
      costume_style: demoAvatar.costume_style,
      voice_id: demoAvatar.voice_id,
      appearance_name: demoAvatar.appearance_name,
      costume_name: demoAvatar.costume_name,
      avatar_image_url: demoAvatar.preview_image_url,
      avatar_asset: {
        id: demoAvatar.id,
        asset_code: demoAvatar.package_id,
        gender: demoAvatar.gender,
        hair_style: demoAvatar.hair_style,
        costume_style: demoAvatar.costume_style,
        preview_image_url: demoAvatar.preview_image_url,
        idle_asset_url: demoAvatar.assets.idle.url,
        listening_asset_url: demoAvatar.assets.listening.url,
        speaking_asset_url: demoAvatar.assets.speaking.url,
        greeting_asset_url: demoAvatar.assets.greeting.url,
        lip_sync_mode: 'viseme',
        status: 'active',
      },
    }),
    avatarOptions: avatarOptions.length > 0
      ? avatarOptions
      : demoAvatarPackages.map((item) => normalizeAvatarConfigRow({
          ...item,
          gender: item.gender,
          avatar_asset_id: item.id,
          hair_style: item.hair_style,
          costume_style: item.costume_style,
          voice_id: item.voice_id,
          appearance_name: item.appearance_name,
          costume_name: item.costume_name,
          avatar_image_url: item.preview_image_url,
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
        })),
    quickActions,
    featuredRoutes: (routesRes.data ?? demoRoutes).slice(0, 3).map((route: any) => ({
      id: route.id,
      scenicAreaId: route.scenic_area_id ?? 'lingshan',
      name: route.name,
      estimatedDurationMinutes: route.estimated_duration_minutes,
    })),
    hotSpots: (spotsRes.data ?? demoScenicSpots).slice(0, 4).map((spot: any) => ({
      id: spot.id,
      scenicAreaId: spot.scenic_area_id ?? 'lingshan',
      name: spot.name,
      image: spot.hero_image_url,
    })),
    quickQuestions: faqItems.length > 0
      ? faqItems.map((item) => item.question)
      : demoFaqs.map((item) => item.question),
    featuredFaqs: faqItems.length > 0
      ? faqItems.slice(0, 4)
      : demoFaqs.slice(0, 4),
    knowledgeSummary: {
      totalDocuments: documentsRes.count ?? 0,
      totalFaqs: faqItems.length,
      totalScenicSpots: spotsRes.data?.length ?? demoScenicSpots.length,
    },
  }
})
