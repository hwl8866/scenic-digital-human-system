import {
  demoAvatar,
  demoFaqs,
  demoRoutes,
  demoScenicSpots,
  demoStats,
} from '../utils/demo-data'
import {
  avatarConfigSelect,
  normalizeHomeAvatarSummary,
  type AvatarConfigRow,
} from '../utils/avatar-package'
import { buildSourceMeta, getServerSupabaseContext } from '../utils/supabase'

const hero = {
  title: '灵山胜境 AI 数字人导览系统',
  subtitle: '基于景区知识库、游客交互端和管理后台构建的完整导览演示骨架。',
}

const fallbackAvatar = {
  id: demoAvatar.id,
  name: demoAvatar.name,
  appearanceName: demoAvatar.appearance_name,
  costumeName: demoAvatar.costume_name,
}

export default defineEventHandler(async () => {
  const supabaseContext = getServerSupabaseContext()

  if (!supabaseContext.client) {
    const sourceMeta = buildSourceMeta({ context: supabaseContext })

    return {
      source: sourceMeta.source,
      sourceMeta,
      hero,
      featuredSpots: demoScenicSpots.slice(0, 3),
      featuredRoutes: demoRoutes,
      topFaqs: demoFaqs.slice(0, 3),
      defaultAvatar: fallbackAvatar,
      stats: demoStats,
    }
  }

  const [spotsRes, routesRes, faqsRes, avatarConfigsRes] = await Promise.all([
    supabaseContext.client
      .from('scenic_spots')
      .select('id, name, slug, short_description, tags, recommended_duration_minutes, opening_hours')
      .eq('status', 'published')
      .limit(3),
    supabaseContext.client
      .from('scenic_routes')
      .select('id, name, slug, description, theme, suitable_for, estimated_duration_minutes')
      .eq('is_active', true)
      .limit(3),
    supabaseContext.client
      .from('faq_items')
      .select('id, question, answer, priority')
      .eq('is_active', true)
      .order('priority', { ascending: false })
      .limit(3),
    supabaseContext.client
      .from('avatar_configs')
      .select(avatarConfigSelect)
      .eq('is_active', true)
      .order('created_at')
      .limit(1),
  ])

  const sourceMeta = buildSourceMeta({
    context: supabaseContext,
    errors: [
      spotsRes.error?.message,
      routesRes.error?.message,
      faqsRes.error?.message,
      avatarConfigsRes.error?.message,
    ],
  })

  const avatarConfig = (avatarConfigsRes.data as AvatarConfigRow[] | null)?.[0]

  return {
    source: sourceMeta.source,
    sourceMeta,
    hero,
    featuredSpots: spotsRes.data ?? demoScenicSpots.slice(0, 3),
    featuredRoutes: routesRes.data ?? demoRoutes,
    topFaqs: faqsRes.data ?? demoFaqs.slice(0, 3),
    defaultAvatar: avatarConfig ? normalizeHomeAvatarSummary(avatarConfig) : fallbackAvatar,
    stats: {
      totalScenicSpots: spotsRes.data?.length ?? demoStats.totalScenicSpots,
      totalRoutes: routesRes.data?.length ?? demoStats.totalRoutes,
      totalFaqs: faqsRes.data?.length ?? demoStats.totalFaqs,
      totalSessions: demoStats.totalSessions,
      totalMessages: demoStats.totalMessages,
      totalFeedback: demoStats.totalFeedback,
      avgRating: demoStats.avgRating,
    },
  }
})
