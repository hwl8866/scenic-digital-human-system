<template>
  <section
    style="
      border: 1px solid rgba(255,255,255,0.14);
      background: rgba(15,23,42,0.78);
      border-radius: 22px;
      padding: 12px;
      box-sizing: border-box;
      backdrop-filter: blur(14px);
      box-shadow: 0 18px 40px rgba(2, 6, 23, 0.3);
    "
  >
    <div v-if="inputMode === 'voice'" style="display: flex; align-items: center; gap: 10px;">
      <button
        type="button"
        style="
          width: 42px;
          height: 42px;
          border-radius: 999px;
          border: 1px solid rgba(255,255,255,0.12);
          background: rgba(255,255,255,0.06);
          color: #fff;
          display: inline-flex;
          align-items: center;
          justify-content: center;
          flex-shrink: 0;
          cursor: pointer;
        "
        @click="$emit('quick-open')"
      >
        +
      </button>

      <button
        type="button"
        :disabled="voiceButtonDisabled"
        :style="{
          flex: 1,
          minHeight: '46px',
          borderRadius: '999px',
          border: 'none',
          background: isRecording ? '#fb7185' : isPressing ? 'rgba(255,255,255,0.2)' : canInterrupt ? 'rgba(249,115,22,0.9)' : 'rgba(255,255,255,0.12)',
          color: '#fff',
          fontSize: '15px',
          fontWeight: '700',
          cursor: voiceButtonDisabled ? 'wait' : 'pointer',
          opacity: voiceButtonDisabled && !isRecording ? 0.72 : 1,
          transition: 'all 0.2s ease',
          transform: isPressing ? 'scale(0.99)' : 'scale(1)',
        }"
        @pointerdown.prevent="$emit('voice-press-start')"
        @pointerup.prevent="$emit('voice-press-end')"
        @pointercancel.prevent="$emit('voice-press-cancel')"
        @pointerleave.prevent="handlePointerLeave"
      >
        <span style="display: inline-flex; align-items: center; justify-content: center; gap: 8px;">
          <LoaderCircle
            v-if="busy && !isRecording"
            :size="16"
            class="console-spinner"
          />
          <span>{{ voiceButtonLabel }}</span>
        </span>
      </button>

      <button
        v-if="canInterrupt"
        type="button"
        style="
          width: 42px;
          height: 42px;
          border-radius: 999px;
          border: 1px solid rgba(249,115,22,0.45);
          background: rgba(249,115,22,0.18);
          color: #fff;
          display: inline-flex;
          align-items: center;
          justify-content: center;
          flex-shrink: 0;
          cursor: pointer;
        "
        @click="$emit('interrupt-playback')"
      >
        <Square :size="16" fill="currentColor" />
      </button>

      <button
        v-else
        type="button"
        style="
          width: 42px;
          height: 42px;
          border-radius: 999px;
          border: 1px solid rgba(255,255,255,0.12);
          background: rgba(255,255,255,0.06);
          color: #fff;
          display: inline-flex;
          align-items: center;
          justify-content: center;
          flex-shrink: 0;
          cursor: pointer;
        "
        @click="$emit('toggle-mode')"
      >
        <Keyboard :size="18" />
      </button>
    </div>

    <div v-else style="display: flex; align-items: center; gap: 10px;">
      <button
        type="button"
        style="
          width: 42px;
          height: 42px;
          border-radius: 999px;
          border: 1px solid rgba(255,255,255,0.12);
          background: rgba(255,255,255,0.06);
          color: #fff;
          display: inline-flex;
          align-items: center;
          justify-content: center;
          flex-shrink: 0;
          cursor: pointer;
        "
        @click="$emit('toggle-mode')"
      >
        <Mic :size="18" />
      </button>

      <input
        :value="modelValue"
        type="text"
        placeholder="输入你想问的问题"
        style="
          flex: 1;
          min-width: 0;
          min-height: 44px;
          border: 1px solid rgba(255,255,255,0.12);
          border-radius: 999px;
          background: rgba(255,255,255,0.08);
          color: #fff;
          padding: 0 16px;
          font-size: 14px;
          box-sizing: border-box;
        "
        @input="$emit('update:modelValue', ($event.target as HTMLInputElement).value)"
        @keydown.enter.prevent="$emit('submit')"
      >

      <button
        v-if="canInterrupt"
        type="button"
        style="
          width: 42px;
          height: 42px;
          border-radius: 999px;
          border: 1px solid rgba(249,115,22,0.45);
          background: rgba(249,115,22,0.18);
          color: #fff;
          display: inline-flex;
          align-items: center;
          justify-content: center;
          flex-shrink: 0;
          cursor: pointer;
        "
        @click="$emit('interrupt-playback')"
      >
        <Square :size="16" fill="currentColor" />
      </button>

      <button
        type="button"
        :disabled="submitDisabled"
        :style="{
          minWidth: '56px',
          height: '42px',
          borderRadius: '999px',
          border: 'none',
          background: submitDisabled ? 'rgba(249,115,22,0.45)' : '#f97316',
          color: '#fff',
          fontSize: '14px',
          fontWeight: '700',
          padding: '0 16px',
          cursor: submitDisabled ? 'wait' : 'pointer',
          flexShrink: 0,
          opacity: submitDisabled ? 0.82 : 1,
        }"
        @click="$emit('submit')"
      >
        <span style="display: inline-flex; align-items: center; justify-content: center; gap: 6px;">
          <LoaderCircle
            v-if="busy"
            :size="14"
            class="console-spinner"
          />
          <span>发送</span>
        </span>
      </button>
    </div>

    <div
      v-if="statusText || playbackError || error"
      style="
        margin-top: 8px;
        font-size: 12px;
        line-height: 1.5;
      "
    >
      <p
        v-if="statusText"
        style="
          margin: 0;
          color: rgba(255,255,255,0.76);
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        "
      >
        {{ statusText }}
      </p>
      <p v-if="playbackError" style="margin: 4px 0 0; color: #fde68a;">{{ playbackError }}</p>
      <p v-if="error" style="margin: 4px 0 0; color: #fecaca;">{{ error }}</p>
    </div>
  </section>
</template>

<script setup lang="ts">
import { Keyboard, LoaderCircle, Mic, Square } from 'lucide-vue-next'

const props = defineProps<{
  modelValue: string
  inputMode: 'voice' | 'text'
  loading?: boolean
  busy?: boolean
  canInterrupt?: boolean
  error?: string
  playbackStatus?: string
  playbackError?: string
  isRecording?: boolean
  isPressing?: boolean
  voiceSupported?: boolean
  liveTranscript?: string
  voiceStatus?: string
}>()

defineEmits<{
  'update:modelValue': [value: string]
  submit: []
  'toggle-mode': []
  'quick-open': []
  'interrupt-playback': []
  'voice-press-start': []
  'voice-press-end': []
  'voice-press-cancel': []
}>()

const voiceButtonDisabled = computed(() => {
  return Boolean(props.loading)
})

const submitDisabled = computed(() => {
  return Boolean(props.loading || props.busy || !props.modelValue.trim())
})

const voiceButtonLabel = computed(() => {
  if (props.loading) {
    return '正在提问'
  }

  if (props.isRecording) {
    return '松开发送'
  }

  if (props.isPressing) {
    return '继续说话'
  }

  if (props.canInterrupt) {
    return '停止并说话'
  }

  if (props.busy) {
    return '语音准备中'
  }

  return '按住说话'
})

const statusText = computed(() => {
  if (props.loading) {
    return '正在整理讲解内容，请稍候。'
  }

  if (props.inputMode !== 'voice') {
    return ''
  }

  if (props.voiceStatus) {
    return props.voiceStatus
  }

  if (!props.voiceSupported) {
    return '当前浏览器暂不支持语音输入，请切换到键盘输入。'
  }

  if (props.liveTranscript) {
    return props.liveTranscript
  }

  if (props.isRecording) {
    return '正在聆听，请继续说话。'
  }

  if (props.isPressing) {
    return '松开后会自动发送识别内容。'
  }

  return ''
})

function handlePointerLeave(event: PointerEvent) {
  if ((event.buttons ?? 0) > 0) {
    return
  }
}
</script>

<style scoped>
.console-spinner {
  animation: console-spin 0.9s linear infinite;
}

@keyframes console-spin {
  from {
    transform: rotate(0deg);
  }

  to {
    transform: rotate(360deg);
  }
}
</style>
