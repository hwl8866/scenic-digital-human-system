<template>
  <main style="padding: 32px; font-family: Arial, sans-serif; line-height: 1.6;">
    <h1>{{ data?.hero.title }}</h1>
    <p>{{ data?.hero.subtitle }}</p>

    <UiDataSourceNotice :meta="data?.sourceMeta" :source="data?.source" />

    <div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; margin: 24px 0;">
      <section style="border: 1px solid #ddd; padding: 16px; border-radius: 8px;">
        <h2 style="margin-top: 0;">核心数据</h2>
        <p>景点：{{ data?.stats.totalScenicSpots }}</p>
        <p>路线：{{ data?.stats.totalRoutes }}</p>
        <p>FAQ：{{ data?.stats.totalFaqs }}</p>
      </section>

      <section style="border: 1px solid #ddd; padding: 16px; border-radius: 8px;">
        <h2 style="margin-top: 0;">默认数字人</h2>
        <p>名称：{{ data?.defaultAvatar.name }}</p>
        <p>形象：{{ data?.defaultAvatar.appearanceName }}</p>
        <p>服装：{{ data?.defaultAvatar.costumeName }}</p>
      </section>

      <section style="border: 1px solid #ddd; padding: 16px; border-radius: 8px;">
        <h2 style="margin-top: 0;">快速入口</h2>
        <ul>
          <li><NuxtLink to="/guide">游客导览端</NuxtLink></li>
          <li><NuxtLink to="/admin/dashboard">管理后台</NuxtLink></li>
        </ul>
      </section>
    </div>

    <section style="margin-bottom: 24px;">
      <h2>推荐景点</h2>
      <div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px;">
        <article
          v-for="spot in data?.featuredSpots || []"
          :key="spot.id"
          style="border: 1px solid #ddd; padding: 16px; border-radius: 8px;"
        >
          <h3 style="margin-top: 0;">{{ spot.name }}</h3>
          <p>{{ spot.short_description }}</p>
          <p style="font-size: 14px; color: #666;">标签：{{ spot.tags.join(' / ') }}</p>
        </article>
      </div>
    </section>

    <section style="margin-bottom: 24px;">
      <h2>推荐路线</h2>
      <div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px;">
        <article
          v-for="route in data?.featuredRoutes || []"
          :key="route.id"
          style="border: 1px solid #ddd; padding: 16px; border-radius: 8px;"
        >
          <h3 style="margin-top: 0;">{{ route.name }}</h3>
          <p>{{ route.description }}</p>
          <p style="font-size: 14px; color: #666;">
            主题：{{ route.theme }} | 时长：{{ route.estimated_duration_minutes }} 分钟
          </p>
        </article>
      </div>
    </section>

    <section>
      <h2>高频问题</h2>
      <ul>
        <li v-for="faq in data?.topFaqs || []" :key="faq.id">
          <strong>{{ faq.question }}</strong>：{{ faq.answer }}
        </li>
      </ul>
    </section>
  </main>
</template>

<script setup lang="ts">
const { data } = await useFetch('/api/home')
</script>
