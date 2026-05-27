<template>
  <main style="padding: 24px; font-family: Arial, sans-serif; line-height: 1.6;">
    <h1>路线管理</h1>
    <p>这里展示当前可推荐路线模板，便于后续继续接编辑、排序和启停能力。</p>

    <UiDataSourceNotice :meta="data?.sourceMeta" :source="data?.source" />

    <section style="margin: 24px 0; border: 1px solid #ddd; border-radius: 8px; padding: 16px;">
      <h2 style="margin-top: 0;">路线数量</h2>
      <p style="font-size: 28px; margin: 0;">{{ data?.total ?? 0 }}</p>
    </section>

    <section style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px;">
      <article
        v-for="route in data?.items || []"
        :key="route.id"
        style="border: 1px solid #ddd; border-radius: 8px; padding: 16px;"
      >
        <h2 style="margin-top: 0;">{{ route.name }}</h2>
        <p>{{ route.description }}</p>
        <p style="font-size: 14px; color: #666;">
          主题：{{ route.theme }} | 时长：{{ route.estimated_duration_minutes }} 分钟
        </p>
        <p style="font-size: 14px; color: #666;">
          适合：{{ route.suitable_for?.join(' / ') }}
        </p>
        <p style="font-size: 14px; color: #666;" v-if="route.difficulty_level !== undefined || route.is_active !== undefined">
          <span v-if="route.difficulty_level !== undefined">难度：{{ route.difficulty_level }}</span>
          <span v-if="route.is_active !== undefined"> | 启用：{{ route.is_active ? '是' : '否' }}</span>
        </p>
      </article>
    </section>
  </main>
</template>

<script setup lang="ts">
definePageMeta({
  layout: 'admin',
})

const { data } = await useFetch('/api/admin/routes')
</script>
