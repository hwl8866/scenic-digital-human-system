<template>
  <section
    :style="{
      position: 'relative',
      overflow: 'hidden',
      borderRadius: '24px',
      minHeight: '420px',
      background: `linear-gradient(180deg, rgba(15,23,42,0.15), rgba(15,23,42,0.78)), url('${coverImage}') center/cover`,
      boxShadow: '0 20px 50px rgba(15, 23, 42, 0.35)',
    }"
  >
    <div style="position: absolute; inset: 0; padding: 18px; display: flex; flex-direction: column;">
      <FloatingActionMenu :actions="quickActions" @select="$emit('quick-action', $event)" />

      <div
        v-if="state === 'AVATAR_FULL'"
        style="flex: 1; display: flex; align-items: center; justify-content: center; text-align: center;"
      >
        <div>
          <AvatarStage mode="full" :name="avatarName" />
          <p style="margin: 16px auto 0; max-width: 280px; color: rgba(255,255,255,0.82); line-height: 1.7;">
            {{ answer || defaultDescription }}
          </p>
        </div>
      </div>

      <div v-else style="display: grid; gap: 12px; margin-top: 12px;">
        <div style="display: flex; justify-content: flex-start;">
          <AvatarStage mode="pip" :name="avatarName" />
        </div>
        <SpotDetailCard
          v-if="state === 'PIP_INFO' && payload?.cardType === 'spot'"
          :payload="payload"
        />
        <RouteTimelineCard
          v-else-if="state === 'MAP_ROUTE' && payload?.cardType === 'route'"
          :payload="payload"
        />
        <ServiceInfoCard
          v-else-if="state === 'SERVICE_CARD' && payload?.cardType === 'service'"
          :payload="payload"
        />
        <article
          v-else
          style="
            border: 1px solid rgba(255,255,255,0.12);
            background: rgba(15,23,42,0.48);
            border-radius: 18px;
            padding: 14px;
            backdrop-filter: blur(10px);
            white-space: pre-wrap;
            line-height: 1.7;
          "
        >
          {{ answer || defaultDescription }}
        </article>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import type {
  GuidePayload,
  GuideQuickAction,
  GuideStageState,
} from '../../types/guide'

defineProps<{
  state: GuideStageState
  payload: GuidePayload
  answer: string
  avatarName?: string
  coverImage: string
  quickActions: GuideQuickAction[]
  defaultDescription: string
}>()

defineEmits<{
  'quick-action': [key: GuideQuickAction['key']]
}>()
</script>
