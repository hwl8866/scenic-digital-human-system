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
    <h3 style="margin: 0 0 12px; font-size: 20px;">{{ payload.title }}</h3>
    <div style="display: grid; gap: 10px;">
      <div
        v-for="row in payload.rows"
        :key="`${row.label}-${row.value}`"
        style="border: 1px solid rgba(255,255,255,0.08); border-radius: 12px; padding: 10px 12px;"
      >
        <div style="font-size: 12px; color: rgba(255,255,255,0.62); margin-bottom: 4px;">{{ row.label }}</div>
        <div style="font-size: 15px; font-weight: 700;">{{ row.value }}</div>
        <div v-if="row.extra" style="margin-top: 4px; font-size: 12px; color: rgba(255,255,255,0.66);">
          {{ row.extra }}
        </div>
      </div>
    </div>
  </article>
</template>

<script setup lang="ts">
import type { ServicePayload } from '../../types/guide'

defineProps<{
  payload: ServicePayload
}>()
</script>
