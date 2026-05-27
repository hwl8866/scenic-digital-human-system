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
    <h3 style="margin: 0 0 8px; font-size: 20px;">{{ payload.routeName }}</h3>
    <p v-if="payload.summary" style="margin: 0 0 8px; line-height: 1.7; color: rgba(255,255,255,0.88);">
      {{ payload.summary }}
    </p>
    <div style="font-size: 13px; color: rgba(255,255,255,0.72); margin-bottom: 12px;">
      预计时长：{{ payload.estimatedDurationMinutes ?? '-' }} 分钟
    </div>
    <ol style="margin: 0; padding-left: 20px; display: grid; gap: 12px;">
      <li v-for="node in payload.nodes" :key="node.title">
        <div style="font-weight: 700;">{{ node.title }}</div>
        <div v-if="node.description" style="margin-top: 4px; color: rgba(255,255,255,0.84); line-height: 1.6;">
          {{ node.description }}
        </div>
        <div v-if="node.durationMinutes" style="margin-top: 4px; font-size: 12px; color: rgba(255,255,255,0.66);">
          建议停留 {{ node.durationMinutes }} 分钟
        </div>
        <div v-if="node.tips?.length" style="margin-top: 4px; font-size: 12px; color: rgba(255,255,255,0.7);">
          {{ node.tips.join(' / ') }}
        </div>
      </li>
    </ol>
  </article>
</template>

<script setup lang="ts">
import type { RoutePayload } from '../../types/guide'

defineProps<{
  payload: RoutePayload
}>()
</script>
