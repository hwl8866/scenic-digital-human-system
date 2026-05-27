<template>
  <div style="display: flex; justify-content: flex-end; gap: 8px;">
    <button
      v-for="action in actions"
      :key="action.key"
      type="button"
      style="
        border: 1px solid rgba(255,255,255,0.16);
        background: rgba(255,255,255,0.12);
        color: #fff;
        border-radius: 14px;
        padding: 10px 12px;
        font-size: 12px;
        cursor: pointer;
      "
      @click="$emit('select', action.key)"
    >
      {{ action.label }}
    </button>
  </div>
</template>

<script setup lang="ts">
import type { GuideQuickAction } from '../../types/guide'

defineProps<{
  actions: GuideQuickAction[]
}>()

defineEmits<{
  select: [key: GuideQuickAction['key']]
}>()
</script>
