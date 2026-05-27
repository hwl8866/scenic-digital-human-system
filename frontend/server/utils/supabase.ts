import { createClient } from '@supabase/supabase-js'

export type DataSourceMode = 'supabase-live' | 'supabase-fallback' | 'seed-only'

export interface ServerSupabaseContext {
  client: ReturnType<typeof createClient> | null
  hasEnv: boolean
  urlConfigured: boolean
  keyConfigured: boolean
  reason: 'ready' | 'missing_env'
  supabaseUrl: string
}

export interface DataSourceMeta {
  source: 'supabase' | 'seed'
  mode: DataSourceMode
  label: string
  detail: string
  hasEnv: boolean
  errors: string[]
  supabaseUrl: string
}

function normalizeSupabaseUrl(url: string) {
  return url.replace(/\/rest\/v1\/?$/, '')
}

export function getServerSupabaseContext(): ServerSupabaseContext {
  const config = useRuntimeConfig()
  const rawUrl = config.public.supabaseUrl || ''
  const url = normalizeSupabaseUrl(rawUrl)
  const key = config.public.supabaseAnonKey || ''

  const urlConfigured = Boolean(url)
  const keyConfigured = Boolean(key)

  if (!urlConfigured || !keyConfigured) {
    return {
      client: null,
      hasEnv: false,
      urlConfigured,
      keyConfigured,
      reason: 'missing_env',
      supabaseUrl: url,
    }
  }

  return {
    client: createClient(url, key, {
      auth: { persistSession: false },
    }),
    hasEnv: true,
    urlConfigured,
    keyConfigured,
    reason: 'ready',
    supabaseUrl: url,
  }
}

export function getServerSupabaseClient() {
  return getServerSupabaseContext().client
}

export function buildSourceMeta(options: {
  context: ServerSupabaseContext
  errors?: Array<string | null | undefined>
}) {
  const errors = (options.errors ?? []).filter((item): item is string => Boolean(item))

  if (!options.context.client) {
    return {
      source: 'seed',
      mode: 'seed-only',
      label: '本地 Seed 数据',
      detail: '当前未检测到完整的 Supabase 环境变量，页面正在使用本地预置数据。',
      hasEnv: options.context.hasEnv,
      errors,
      supabaseUrl: options.context.supabaseUrl,
    } satisfies DataSourceMeta
  }

  if (errors.length > 0) {
    return {
      source: 'seed',
      mode: 'supabase-fallback',
      label: 'Supabase 失败，已回退到 Seed',
      detail: '已连接到 Supabase 配置，但查询执行失败，当前页面已自动回退到本地预置数据。',
      hasEnv: options.context.hasEnv,
      errors,
      supabaseUrl: options.context.supabaseUrl,
    } satisfies DataSourceMeta
  }

  return {
    source: 'supabase',
    mode: 'supabase-live',
    label: 'Supabase 实时数据',
    detail: '当前页面数据已直接读取远程 Supabase 数据库。',
    hasEnv: options.context.hasEnv,
    errors,
    supabaseUrl: options.context.supabaseUrl,
  } satisfies DataSourceMeta
}
