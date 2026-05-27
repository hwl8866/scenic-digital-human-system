<template>
  <main style="padding: 24px; font-family: Arial, sans-serif; line-height: 1.6;">
    <h1>景点管理</h1>
    <p>这里展示景区景点基础信息，方便后续继续补充编辑、上下架和审核流程。</p>

    <UiDataSourceNotice :meta="data?.sourceMeta" :source="data?.source" />

    <section style="margin: 24px 0; border: 1px solid #ddd; border-radius: 8px; padding: 16px;">
      <h2 style="margin-top: 0;">景点数量</h2>
      <p style="font-size: 28px; margin: 0;">{{ data?.total ?? 0 }}</p>
    </section>

    <section style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px;">
      <article
        v-for="spot in data?.items || []"
        :key="spot.id"
        style="border: 1px solid #ddd; border-radius: 8px; padding: 16px;"
      >
        <h2 style="margin-top: 0;">{{ spot.name }}</h2>
        <p>{{ spot.short_description }}</p>
        <p style="font-size: 14px; color: #666;">
          标签：{{ spot.tags?.join(' / ') }} | 建议停留：{{ spot.recommended_duration_minutes }} 分钟
        </p>
        <p style="font-size: 14px; color: #666;">
          开放时间：{{ spot.opening_hours }}<span v-if="spot.status"> | 状态：{{ spot.status }}</span>
        </p>
      </article>
    </section>
  </main>
</template>

<script setup lang="ts">
definePageMeta({
  layout: 'admin',
})

const { data } = await useFetch('/api/admin/scenic-spots')
</script>
