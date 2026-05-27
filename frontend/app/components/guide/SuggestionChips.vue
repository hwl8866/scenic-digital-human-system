<template>
  <section v-if="items.length" style="display: flex; flex-wrap: wrap; gap: 8px;">
    <button
      v-for="item in items"
      :key="item"
      type="button"
      style="
        border: 1px solid rgba(255,255,255,0.14);
        background: rgba(255,255,255,0.08);
        color: #fff;
        border-radius: 999px;
        padding: 8px 12px;
        font-size: 13px;
        cursor: pointer;
      "
      @click="$emit('select', item)"
    >
      {{ item }}
    </button>
  </section>
</template>

<script setup lang="ts">
defineProps<{
  items: string[]
}>()

defineEmits<{
  select: [value: string]
}>()
</script>
