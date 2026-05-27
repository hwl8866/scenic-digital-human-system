const env = (globalThis as typeof globalThis & {
  process?: {
    env?: Record<string, string | undefined>
  }
}).process?.env ?? {}

export default defineNuxtConfig({
  compatibilityDate: '2025-05-11',
  devtools: { enabled: true },
  srcDir: 'app/',
  modules: ['@pinia/nuxt'],
  css: [],
  runtimeConfig: {
    public: {
      supabaseUrl: env.NUXT_PUBLIC_SUPABASE_URL || '',
      supabaseAnonKey: env.NUXT_PUBLIC_SUPABASE_ANON_KEY || '',
      apiBase: env.NUXT_PUBLIC_API_BASE || 'http://localhost:8000'
    }
  }
})
