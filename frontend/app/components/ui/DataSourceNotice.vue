<template>
  <section
    :style="{
      border: `1px solid ${theme.border}`,
      background: theme.background,
      color: theme.text,
      borderRadius: '8px',
      padding: '12px 14px',
      margin: '16px 0 20px',
    }"
  >
    <div style="display: flex; justify-content: space-between; gap: 12px; align-items: flex-start;">
      <div>
        <strong>{{ resolvedMeta.label }}</strong>
        <div style="margin-top: 6px; font-size: 14px; line-height: 1.5;">
          {{ resolvedMeta.detail }}
        </div>
      </div>
      <code style="font-size: 12px; white-space: nowrap;">{{ resolvedMeta.mode }}</code>
    </div>

    <div v-if="resolvedMeta.supabaseUrl" style="margin-top: 8px; font-size: 12px; opacity: 0.8;">
      Supabase URL: {{ resolvedMeta.supabaseUrl }}
    </div>

    <div v-if="resolvedMeta.errors.length" style="margin-top: 8px;">
      <div style="font-size: 13px; font-weight: 600;">回退原因</div>
      <ul style="margin: 6px 0 0; padding-left: 18px; font-size: 13px;">
        <li v-for="message in resolvedMeta.errors" :key="message">{{ message }}</li>
      </ul>
    </div>
  </section>
</template>

<script setup lang="ts">
const props = defineProps<{
  meta?: {
    source?: 'supabase' | 'seed'
    mode?: 'supabase-live' | 'supabase-fallback' | 'seed-only'
    label?: string
    detail?: string
    errors?: string[]
    supabaseUrl?: string
  } | null
  source?: string
}>()

const resolvedMeta = computed(() => {
  if (props.meta) {
    return {
      source: props.meta.source ?? 'seed',
      mode: props.meta.mode ?? 'seed-only',
      label: props.meta.label ?? '本地 Seed 数据',
      detail: props.meta.detail ?? '当前页面正在使用本地预置数据。',
      errors: props.meta.errors ?? [],
      supabaseUrl: props.meta.supabaseUrl ?? '',
    }
  }

  return {
    source: props.source === 'supabase' ? 'supabase' : 'seed',
    mode: props.source === 'supabase' ? 'supabase-live' : 'seed-only',
    label: props.source === 'supabase' ? 'Supabase 实时数据' : '本地 Seed 数据',
    detail: props.source === 'supabase'
      ? '当前页面数据已直接读取远程 Supabase 数据库。'
      : '当前页面正在使用本地预置数据。',
    errors: [],
    supabaseUrl: '',
  }
})

const theme = computed(() => {
  if (resolvedMeta.value.mode === 'supabase-live') {
    return {
      border: '#0f8f54',
      background: '#edf9f2',
      text: '#0f5132',
    }
  }

  if (resolvedMeta.value.mode === 'supabase-fallback') {
    return {
      border: '#d97706',
      background: '#fff7ed',
      text: '#9a3412',
    }
  }

  return {
    border: '#94a3b8',
    background: '#f8fafc',
    text: '#334155',
  }
})
</script>
