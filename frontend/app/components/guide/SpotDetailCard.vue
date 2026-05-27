<template>
  <article
    style="
      border: 1px solid rgba(255,255,255,0.12);
      background: rgba(15,23,42,0.56);
      border-radius: 18px;
      padding: 14px;
      backdrop-filter: blur(12px);
      box-shadow: 0 14px 30px rgba(2, 6, 23, 0.24);
    "
  >
    <div
      v-if="payload.heroImage"
      :style="{
        background: `url(${payload.heroImage}) center/cover`,
        height: '132px',
        borderRadius: '14px',
        marginBottom: '12px',
      }"
    />
    <h3 style="margin: 0 0 8px; font-size: 20px;">{{ payload.spotName }}</h3>
    <div v-if="payload.tags?.length" style="display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 10px;">
      <span
        v-for="tag in payload.tags"
        :key="tag"
        style="background: rgba(255,255,255,0.12); border-radius: 999px; padding: 4px 8px; font-size: 12px;"
      >
        {{ tag }}
      </span>
    </div>
    <p v-if="payload.summary" style="margin: 0 0 10px; line-height: 1.7; color: rgba(255,255,255,0.88);">
      {{ payload.summary }}
    </p>
    <div v-if="payload.culturalHighlights?.length" style="margin-bottom: 10px;">
      <div style="font-size: 12px; color: rgba(255,255,255,0.68); margin-bottom: 6px;">文化看点</div>
      <ul style="margin: 0; padding-left: 18px; line-height: 1.7;">
        <li v-for="item in payload.culturalHighlights" :key="item">{{ item }}</li>
      </ul>
    </div>
    <div v-if="payload.playHighlights?.length">
      <div style="font-size: 12px; color: rgba(255,255,255,0.68); margin-bottom: 6px;">游览建议</div>
      <ul style="margin: 0; padding-left: 18px; line-height: 1.7;">
        <li v-for="item in payload.playHighlights" :key="item">{{ item }}</li>
      </ul>
    </div>
  </article>
</template>

<script setup lang="ts">
import type { SpotPayload } from '../../types/guide'

defineProps<{
  payload: SpotPayload
}>()
</script>
