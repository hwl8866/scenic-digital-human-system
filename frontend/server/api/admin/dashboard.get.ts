import { demoFaqs, demoRoutes, demoScenicSpots, demoStats } from '../../utils/demo-data'
import { buildSourceMeta, getServerSupabaseContext } from '../../utils/supabase'

export default defineEventHandler(async () => {
  const supabaseContext = getServerSupabaseContext()

  if (!supabaseContext.client) {
    const sourceMeta = buildSourceMeta({ context: supabaseContext })

    return {
      source: sourceMeta.source,
      sourceMeta,
      overview: demoStats,
      scenicSpots: demoScenicSpots,
      routes: demoRoutes,
      hotQuestions: demoFaqs.map(item => ({
        question: item.question,
        ask_count: item.priority + 2,
      })),
      sentimentSummary: [
        { sentiment: 'positive', total_count: 8 },
        { sentiment: 'neutral', total_count: 3 },
        { sentiment: 'negative', total_count: 1 },
      ],
    }
  }

  const [overviewRes, hotRes, sentimentRes, spotsRes, routesRes] = await Promise.all([
    supabaseContext.client
      .from('analytics_daily_overview')
      .select('stat_date, total_sessions, total_messages, total_feedback, avg_rating')
      .order('stat_date', { ascending: false })
      .limit(1)
      .maybeSingle(),
    supabaseContext.client
      .from('analytics_hot_questions')
      .select('normalized_question, ask_count')
      .limit(5),
    supabaseContext.client
      .from('analytics_sentiment_summary')
      .select('sentiment, total_count'),
    supabaseContext.client
      .from('scenic_spots')
      .select('id, name, slug, short_description, tags, recommended_duration_minutes, opening_hours')
      .eq('status', 'published'),
    supabaseContext.client
      .from('scenic_routes')
      .select('id, name, slug, description, theme, suitable_for, estimated_duration_minutes')
      .eq('is_active', true),
  ])

  const sourceMeta = buildSourceMeta({
    context: supabaseContext,
    errors: [
      overviewRes.error?.message,
      hotRes.error?.message,
      sentimentRes.error?.message,
      spotsRes.error?.message,
      routesRes.error?.message,
    ],
  })

  return {
    source: sourceMeta.source,
    sourceMeta,
    overview: overviewRes.data ?? demoStats,
    scenicSpots: spotsRes.data ?? demoScenicSpots,
    routes: routesRes.data ?? demoRoutes,
    hotQuestions: hotRes.data ?? demoFaqs.map(item => ({
      normalized_question: item.question,
      ask_count: item.priority + 2,
    })),
    sentimentSummary: sentimentRes.data ?? [
      { sentiment: 'positive', total_count: 8 },
      { sentiment: 'neutral', total_count: 3 },
      { sentiment: 'negative', total_count: 1 },
    ],
  }
})
