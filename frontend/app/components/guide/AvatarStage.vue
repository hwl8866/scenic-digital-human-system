<template>
  <div
    :class="['avatar-shell', shellClassName, `avatar-shell--${humanMode}`]"
    :style="shellStyle"
  >
    <div class="avatar-shell__backdrop" />

    <div class="avatar-shell__frame">
      <div class="avatar-shell__figure-wrap">
        <div class="avatar-shell__halo" />

        <img
          v-if="showcaseImageUrl"
          :src="showcaseImageUrl"
          :alt="displayName"
          class="avatar-shell__figure"
        >

        <div
          v-else
          class="avatar-shell__fallback"
        >
          <div class="avatar-shell__fallback-head" />
          <div class="avatar-shell__fallback-body" />
        </div>

        <div
          v-if="humanMode === 'speaking'"
          class="avatar-shell__speech-bars"
        >
          <span
            v-for="(_, index) in speechBars"
            :key="index"
            class="avatar-shell__speech-bar"
            :style="{ height: `${speechBarHeights[index]}px`, animationDelay: `${index * 0.08}s` }"
          />
        </div>

        <div
          v-else-if="humanMode === 'listening'"
          class="avatar-shell__listening-rings"
        >
          <span
            v-for="ring in 3"
            :key="ring"
            class="avatar-shell__listening-ring"
            :style="{ animationDelay: `${(ring - 1) * 0.28}s` }"
          />
        </div>
      </div>

    </div>
  </div>
</template>

<script setup lang="ts">
const props = defineProps<{
  mode: 'full' | 'medium' | 'pip'
  name?: string
  imageUrl?: string
  avatarId?: string
  hairStyle?: string
  costumeStyle?: string
  voiceName?: string
  humanMode?: 'idle' | 'listening' | 'speaking'
  amplitude?: number
}>()

const humanMode = computed(() => props.humanMode ?? 'idle')
const displayName = computed(() => props.name?.trim() || '数字导游')
const showcaseImageUrl = computed(() => props.imageUrl?.trim() || '')
const safeAmplitude = computed(() => Math.max(0, Math.min(props.amplitude ?? 0.32, 1)))
const speechBars = [0, 1, 2, 3, 4]

const shellClassName = computed(() => `avatar-shell--${props.mode}`)

const shellStyle = computed(() => {
  if (props.mode === 'full') {
    return {
      width: '300px',
      height: '420px',
    }
  }

  if (props.mode === 'medium') {
    return {
      width: '252px',
      height: '360px',
    }
  }

  return {
    width: '184px',
    height: '248px',
    alignSelf: 'flex-start',
  }
})

const speechBarHeights = computed(() => {
  const amplitude = safeAmplitude.value
  const base = props.mode === 'pip' ? 14 : 18

  return [
    base + Math.round(10 * amplitude),
    base + Math.round(22 * amplitude),
    base + Math.round(34 * amplitude),
    base + Math.round(20 * amplitude),
    base + Math.round(12 * amplitude),
  ]
})

</script>

<style scoped>
.avatar-shell {
  position: relative;
  display: flex;
  align-items: stretch;
  justify-content: center;
  filter: drop-shadow(0 22px 36px rgba(15, 23, 42, 0.3));
}

.avatar-shell__backdrop {
  position: absolute;
  inset: 18px 16px 0;
  border-radius: 999px 999px 26px 26px;
  background:
    radial-gradient(circle at 50% 20%, rgba(244, 208, 63, 0.28), transparent 42%),
    linear-gradient(180deg, rgba(255, 255, 255, 0.14), rgba(255, 255, 255, 0.02));
  border: 1px solid rgba(255, 255, 255, 0.12);
  backdrop-filter: blur(14px);
}

.avatar-shell__frame {
  position: relative;
  z-index: 1;
  display: flex;
  flex-direction: column;
  width: 100%;
  height: 100%;
  padding: 16px;
  box-sizing: border-box;
}


.avatar-shell__figure-wrap {
  position: relative;
  flex: 1;
  display: flex;
  align-items: flex-end;
  justify-content: center;
  overflow: hidden;
  padding-top: 10px;
}

.avatar-shell__halo {
  position: absolute;
  left: 50%;
  bottom: 18px;
  width: 78%;
  height: 78%;
  transform: translateX(-50%);
  border-radius: 999px;
  background: radial-gradient(circle, rgba(255, 228, 181, 0.32) 0%, rgba(255, 228, 181, 0.05) 48%, transparent 72%);
}

.avatar-shell__figure {
  position: relative;
  z-index: 1;
  max-width: 84%;
  max-height: 100%;
  object-fit: contain;
  object-position: center bottom;
  animation: avatar-float 4.2s ease-in-out infinite;
  user-select: none;
  pointer-events: none;
}

.avatar-shell__fallback {
  position: relative;
  z-index: 1;
  width: 56%;
  aspect-ratio: 0.7;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: flex-start;
  animation: avatar-float 4.2s ease-in-out infinite;
}

.avatar-shell__fallback-head {
  width: 42%;
  aspect-ratio: 1;
  border-radius: 999px;
  background: linear-gradient(180deg, #f2d4bd 0%, #d7a785 100%);
  box-shadow: 0 12px 24px rgba(15, 23, 42, 0.18);
}

.avatar-shell__fallback-body {
  width: 100%;
  height: 72%;
  margin-top: -8px;
  border-radius: 140px 140px 26px 26px;
  background: linear-gradient(180deg, #d6b07b 0%, #8c6845 100%);
  border: 1px solid rgba(255, 255, 255, 0.18);
}

.avatar-shell__speech-bars {
  position: absolute;
  left: 50%;
  bottom: 28px;
  z-index: 2;
  display: inline-flex;
  align-items: flex-end;
  gap: 6px;
  transform: translateX(-50%);
  padding: 10px 14px;
  border-radius: 999px;
  background: rgba(15, 23, 42, 0.54);
  border: 1px solid rgba(255, 255, 255, 0.12);
  backdrop-filter: blur(12px);
}

.avatar-shell__speech-bar {
  width: 6px;
  border-radius: 999px;
  background: linear-gradient(180deg, rgba(251, 191, 36, 1) 0%, rgba(245, 158, 11, 0.5) 100%);
  animation: speech-pulse 0.9s ease-in-out infinite;
}

.avatar-shell__listening-rings {
  position: absolute;
  left: 50%;
  bottom: 32px;
  z-index: 2;
  width: 84px;
  height: 84px;
  transform: translateX(-50%);
}

.avatar-shell__listening-ring {
  position: absolute;
  inset: 0;
  border-radius: 999px;
  border: 1px solid rgba(96, 165, 250, 0.45);
  animation: listening-ring 1.6s ease-out infinite;
}

.avatar-shell--pip .avatar-shell__frame {
  padding: 12px;
}

.avatar-shell--pip .avatar-shell__name {
  font-size: 14px;
}

.avatar-shell--pip .avatar-shell__traits span {
  font-size: 9px;
}

@keyframes avatar-float {
  0%, 100% {
    transform: translateY(0);
  }

  50% {
    transform: translateY(-6px);
  }
}

@keyframes speech-pulse {
  0%, 100% {
    transform: scaleY(0.72);
    opacity: 0.76;
  }

  50% {
    transform: scaleY(1.18);
    opacity: 1;
  }
}

@keyframes listening-ring {
  0% {
    transform: scale(0.42);
    opacity: 0.86;
  }

  100% {
    transform: scale(1);
    opacity: 0;
  }
}
</style>

