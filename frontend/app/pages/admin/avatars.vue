<template>
  <main style="padding: 24px; font-family: Arial, sans-serif; line-height: 1.6;">
    <h1>数字人配置</h1>
    <p>这里可以维护完整数字人档案，支持新建、复制、删除配置，并按资产包自动带出推荐字段。</p>

    <UiDataSourceNotice :meta="data?.sourceMeta" :source="data?.source" />

    <section style="display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 16px; margin: 24px 0;">
      <article style="border: 1px solid #ddd; border-radius: 8px; padding: 16px;">
        <h2 style="margin: 0 0 8px; font-size: 16px;">配置总数</h2>
        <p style="font-size: 28px; margin: 0;">{{ data?.summary?.totalConfigs ?? 0 }}</p>
      </article>
      <article style="border: 1px solid #ddd; border-radius: 8px; padding: 16px;">
        <h2 style="margin: 0 0 8px; font-size: 16px;">启用配置</h2>
        <p style="font-size: 28px; margin: 0;">{{ data?.summary?.activeConfigs ?? 0 }}</p>
      </article>
      <article style="border: 1px solid #ddd; border-radius: 8px; padding: 16px;">
        <h2 style="margin: 0 0 8px; font-size: 16px;">资产包总数</h2>
        <p style="font-size: 28px; margin: 0;">{{ data?.summary?.totalAssets ?? 0 }}</p>
      </article>
      <article style="border: 1px solid #ddd; border-radius: 8px; padding: 16px;">
        <h2 style="margin: 0 0 8px; font-size: 16px;">启用资产</h2>
        <p style="font-size: 28px; margin: 0;">{{ data?.summary?.activeAssets ?? 0 }}</p>
      </article>
    </section>

    <section style="display: grid; grid-template-columns: 1.2fr 0.8fr; gap: 20px;">
      <div style="display: grid; gap: 20px;">
        <section style="border: 1px solid #ddd; border-radius: 8px; padding: 16px;">
          <div style="display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 12px;">
            <h2 style="margin: 0;">新建配置</h2>
            <p v-if="createMessage" style="margin: 0; font-size: 13px; color: #2563eb;">{{ createMessage }}</p>
          </div>

          <div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px;">
            <label style="display: grid; gap: 6px; font-size: 14px;">
              <span>name</span>
              <input v-model="createForm.name" type="text" style="padding: 8px; border: 1px solid #d1d5db; border-radius: 6px;">
            </label>
            <label style="display: grid; gap: 6px; font-size: 14px;">
              <span>scenic_area_id</span>
              <input v-model="createForm.scenicAreaId" type="text" placeholder="可留空" style="padding: 8px; border: 1px solid #d1d5db; border-radius: 6px;">
            </label>
            <label style="display: grid; gap: 6px; font-size: 14px;">
              <span>appearance_name</span>
              <input v-model="createForm.appearanceName" type="text" style="padding: 8px; border: 1px solid #d1d5db; border-radius: 6px;">
            </label>
            <label style="display: grid; gap: 6px; font-size: 14px;">
              <span>costume_name</span>
              <input v-model="createForm.costumeName" type="text" style="padding: 8px; border: 1px solid #d1d5db; border-radius: 6px;">
            </label>
            <label style="display: grid; gap: 6px; font-size: 14px;">
              <span>avatar_asset_id</span>
              <select v-model="createForm.avatarAssetId" @change="syncCreateFormWithAsset" style="padding: 8px; border: 1px solid #d1d5db; border-radius: 6px;">
                <option value="" disabled>请选择资产包</option>
                <option v-for="asset in assets" :key="asset.id" :value="asset.id">{{ asset.assetCode }}</option>
              </select>
            </label>
            <label style="display: grid; gap: 6px; font-size: 14px;">
              <span>voice_id</span>
              <select v-model="createForm.voiceId" style="padding: 8px; border: 1px solid #d1d5db; border-radius: 6px;">
                <option value="" disabled>请选择语音</option>
                <option v-for="voice in voiceOptions" :key="voice.voiceId" :value="voice.voiceId">
                  {{ voice.label }} ({{ voice.voiceId }})
                </option>
              </select>
            </label>
            <label style="display: grid; gap: 6px; font-size: 14px;">
              <span>hair_style</span>
              <input v-model="createForm.hairStyle" type="text" style="padding: 8px; border: 1px solid #d1d5db; border-radius: 6px;">
            </label>
            <label style="display: grid; gap: 6px; font-size: 14px;">
              <span>costume_style</span>
              <input v-model="createForm.costumeStyle" type="text" style="padding: 8px; border: 1px solid #d1d5db; border-radius: 6px;">
            </label>
          </div>

          <div style="display: flex; justify-content: space-between; align-items: center; gap: 12px; margin-top: 12px;">
            <div style="font-size: 13px; color: #666;">
              推荐 gender: {{ createForm.gender || '-' }}
            </div>
            <div style="display: flex; align-items: center; gap: 12px;">
              <label style="display: inline-flex; align-items: center; gap: 8px; font-size: 14px;">
                <input v-model="createForm.isActive" type="checkbox">
                启用新配置
              </label>
              <button
                type="button"
                :disabled="creating"
                @click="createConfig"
                style="padding: 8px 14px; border: 1px solid #2563eb; background: #2563eb; color: #fff; border-radius: 6px; cursor: pointer;"
              >
                {{ creating ? '创建中...' : '新建配置' }}
              </button>
            </div>
          </div>
        </section>

        <section style="border: 1px solid #ddd; border-radius: 8px; padding: 16px;">
          <div style="display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 16px;">
            <h2 style="margin: 0;">配置编辑</h2>
            <p v-if="saveMessage" style="margin: 0; font-size: 13px; color: #2563eb;">{{ saveMessage }}</p>
          </div>

          <ul style="list-style: none; padding: 0; margin: 0; display: grid; gap: 14px;">
            <li v-for="config in editableConfigs" :key="config.configId" style="border: 1px solid #eee; border-radius: 8px; padding: 14px;">
              <div style="display: flex; gap: 14px; align-items: flex-start;">
                <img
                  :src="previewUrlFor(config)"
                  :alt="config.name"
                  style="width: 80px; height: 80px; object-fit: cover; border-radius: 8px; border: 1px solid #e5e7eb;"
                >

                <div style="flex: 1; min-width: 0;">
                  <div style="display: flex; align-items: center; justify-content: space-between; gap: 12px;">
                    <div style="flex: 1; min-width: 0;">
                      <input
                        v-model="config.name"
                        type="text"
                        style="width: 100%; padding: 8px; border: 1px solid #d1d5db; border-radius: 6px; font-weight: 600;"
                      >
                    </div>
                    <label style="display: inline-flex; align-items: center; gap: 8px; font-size: 14px;">
                      <input v-model="config.isActive" type="checkbox">
                      启用
                    </label>
                  </div>

                  <div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; margin-top: 12px;">
                    <label style="display: grid; gap: 6px; font-size: 14px;">
                      <span>appearance_name</span>
                      <input v-model="config.appearanceName" type="text" style="padding: 8px; border: 1px solid #d1d5db; border-radius: 6px;">
                    </label>
                    <label style="display: grid; gap: 6px; font-size: 14px;">
                      <span>costume_name</span>
                      <input v-model="config.costumeName" type="text" style="padding: 8px; border: 1px solid #d1d5db; border-radius: 6px;">
                    </label>
                    <label style="display: grid; gap: 6px; font-size: 14px;">
                      <span>avatar_asset_id</span>
                      <select v-model="config.avatarAssetId" @change="syncConfigWithAsset(config)" style="padding: 8px; border: 1px solid #d1d5db; border-radius: 6px;">
                        <option v-for="asset in assets" :key="asset.id" :value="asset.id">{{ asset.assetCode }}</option>
                      </select>
                    </label>
                    <label style="display: grid; gap: 6px; font-size: 14px;">
                      <span>voice_id</span>
                      <select v-model="config.voiceId" style="padding: 8px; border: 1px solid #d1d5db; border-radius: 6px;">
                        <option v-for="voice in voiceOptions" :key="voice.voiceId" :value="voice.voiceId">
                          {{ voice.label }} ({{ voice.voiceId }})
                        </option>
                      </select>
                    </label>
                    <label style="display: grid; gap: 6px; font-size: 14px;">
                      <span>hair_style</span>
                      <input v-model="config.hairStyle" type="text" style="padding: 8px; border: 1px solid #d1d5db; border-radius: 6px;">
                    </label>
                    <label style="display: grid; gap: 6px; font-size: 14px;">
                      <span>costume_style</span>
                      <input v-model="config.costumeStyle" type="text" style="padding: 8px; border: 1px solid #d1d5db; border-radius: 6px;">
                    </label>
                  </div>

                  <div style="display: flex; justify-content: space-between; align-items: center; gap: 12px; margin-top: 12px;">
                    <div style="font-size: 13px; color: #666;">
                      packageId: {{ selectedAsset(config)?.assetCode || config.packageId }}
                      | avatarKey: {{ config.avatarKey }}
                      | gender: {{ config.gender || '-' }}
                    </div>
                    <div style="display: flex; gap: 8px;">
                      <button
                        type="button"
                        :disabled="duplicatingId === config.configId"
                        @click="duplicateConfig(config)"
                        style="padding: 8px 12px; border: 1px solid #d1d5db; background: #fff; color: #111; border-radius: 6px; cursor: pointer;"
                      >
                        {{ duplicatingId === config.configId ? '复制中...' : '复制' }}
                      </button>
                      <button
                        type="button"
                        :disabled="deletingId === config.configId"
                        @click="deleteConfig(config)"
                        style="padding: 8px 12px; border: 1px solid #dc2626; background: #fff; color: #dc2626; border-radius: 6px; cursor: pointer;"
                      >
                        {{ deletingId === config.configId ? '删除中...' : '删除' }}
                      </button>
                      <button
                        type="button"
                        :disabled="savingId === config.configId"
                        @click="saveConfig(config)"
                        style="padding: 8px 14px; border: 1px solid #2563eb; background: #2563eb; color: #fff; border-radius: 6px; cursor: pointer;"
                      >
                        {{ savingId === config.configId ? '保存中...' : '保存配置' }}
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            </li>
          </ul>
        </section>
      </div>

      <section style="border: 1px solid #ddd; border-radius: 8px; padding: 16px;">
        <h2 style="margin-top: 0;">资产包列表</h2>
        <ul style="list-style: none; padding: 0; margin: 0; display: grid; gap: 12px;">
          <li v-for="asset in assets" :key="asset.id" style="border: 1px solid #eee; border-radius: 8px; padding: 12px;">
            <strong>{{ asset.assetCode }}</strong>
            <div style="font-size: 14px; color: #666; margin-top: 4px;">
              {{ asset.gender }} | {{ asset.hairStyle }} | {{ asset.costumeStyle }}
            </div>
            <div style="font-size: 14px; color: #666; margin-top: 4px;">
              lipSync: {{ asset.lipSyncMode }} | status: {{ asset.status }}
            </div>
            <div style="font-size: 14px; color: #666; margin-top: 4px;">
              preview: {{ asset.previewImageUrl || '-' }}
            </div>
          </li>
        </ul>
      </section>
    </section>
  </main>
</template>

<script setup lang="ts">
definePageMeta({
  layout: 'admin',
})

type AdminAvatarAsset = {
  id: string
  assetCode: string
  gender: string
  hairStyle: string
  costumeStyle: string
  previewImageUrl: string
  lipSyncMode: string
  status: string
}

type VoiceOption = {
  voiceId: string
  label: string
  gender: string
  language: string
  provider: string
  status: string
}

type AdminAvatarConfig = {
  configId: string
  id: string
  name: string
  label: string
  avatarKey: string
  packageId: string
  appearanceName: string
  costumeName: string
  hairStyle: string
  costumeStyle: string
  voiceId: string
  voiceName: string
  previewImageUrl: string
  avatarAssetId: string
  gender: string
  isActive: boolean
}

type CreateForm = {
  name: string
  scenicAreaId: string
  avatarAssetId: string
  voiceId: string
  hairStyle: string
  costumeStyle: string
  appearanceName: string
  costumeName: string
  gender: string
  isActive: boolean
}

const { data, refresh } = await useFetch('/api/admin/avatars')

const editableConfigs = ref<AdminAvatarConfig[]>([])
const savingId = ref<string | null>(null)
const duplicatingId = ref<string | null>(null)
const deletingId = ref<string | null>(null)
const saveMessage = ref('')
const createMessage = ref('')
const creating = ref(false)

const assets = computed<AdminAvatarAsset[]>(() => (data.value?.assets as AdminAvatarAsset[] | undefined) ?? [])
const voiceOptions = computed<VoiceOption[]>(() => (data.value?.voiceOptions as VoiceOption[] | undefined) ?? [])

const createForm = ref<CreateForm>({
  name: '',
  scenicAreaId: '',
  avatarAssetId: '',
  voiceId: '',
  hairStyle: '',
  costumeStyle: '',
  appearanceName: '',
  costumeName: '',
  gender: '',
  isActive: true,
})

watch(
  () => data.value?.configs,
  (configs) => {
    editableConfigs.value = ((configs as AdminAvatarConfig[] | undefined) ?? []).map((item) => ({ ...item }))
  },
  { immediate: true },
)

watch(
  assets,
  (value) => {
    if (!createForm.value.avatarAssetId && value[0]) {
      createForm.value.avatarAssetId = value[0].id
      syncCreateFormWithAsset()
    }
  },
  { immediate: true },
)

watch(
  voiceOptions,
  (value) => {
    if (!createForm.value.voiceId && value[0]) {
      createForm.value.voiceId = value[0].voiceId
    }
  },
  { immediate: true },
)

function selectedAsset(config: { avatarAssetId: string, previewImageUrl?: string }) {
  return assets.value.find((asset) => asset.id === config.avatarAssetId) ?? null
}

function previewUrlFor(config: AdminAvatarConfig) {
  return selectedAsset(config)?.previewImageUrl || config.previewImageUrl
}

function applyAssetDefaults(target: { avatarAssetId: string, hairStyle: string, costumeStyle: string, gender: string }) {
  const asset = selectedAsset(target)
  if (!asset) {
    return
  }

  target.hairStyle = asset.hairStyle
  target.costumeStyle = asset.costumeStyle
  target.gender = asset.gender
}

function syncCreateFormWithAsset() {
  applyAssetDefaults(createForm.value)
}

function syncConfigWithAsset(config: AdminAvatarConfig) {
  applyAssetDefaults(config)
}

function resetCreateForm() {
  createForm.value = {
    name: '',
    scenicAreaId: '',
    avatarAssetId: assets.value[0]?.id ?? '',
    voiceId: voiceOptions.value[0]?.voiceId ?? '',
    hairStyle: '',
    costumeStyle: '',
    appearanceName: '',
    costumeName: '',
    gender: '',
    isActive: true,
  }

  syncCreateFormWithAsset()
}

function messageFromError(error: unknown, fallback: string) {
  if (typeof error === 'object' && error && 'data' in error) {
    const statusMessage = (error as { data?: { statusMessage?: string } }).data?.statusMessage
    if (statusMessage) {
      return statusMessage
    }
  }

  return error instanceof Error ? error.message : fallback
}

async function saveConfig(config: AdminAvatarConfig) {
  savingId.value = config.configId
  saveMessage.value = ''

  try {
    const response = await $fetch<{ success: boolean, config: AdminAvatarConfig }>(`/api/admin/avatars/${config.configId}`, {
      method: 'PATCH',
      body: {
        name: config.name,
        avatarAssetId: config.avatarAssetId,
        voiceId: config.voiceId,
        hairStyle: config.hairStyle,
        costumeStyle: config.costumeStyle,
        appearanceName: config.appearanceName,
        costumeName: config.costumeName,
        isActive: config.isActive,
      },
    })

    const target = editableConfigs.value.find((item) => item.configId === config.configId)
    if (target) {
      Object.assign(target, response.config)
    }

    await refresh()
    saveMessage.value = `已保存 ${response.config.name} 的配置`
  } catch (error) {
    saveMessage.value = messageFromError(error, '保存失败，请稍后重试')
  } finally {
    savingId.value = null
  }
}

async function duplicateConfig(config: AdminAvatarConfig) {
  duplicatingId.value = config.configId
  saveMessage.value = ''

  try {
    const response = await $fetch<{ success: boolean, config: AdminAvatarConfig }>(`/api/admin/avatars/${config.configId}/duplicate`, {
      method: 'POST',
    })

    await refresh()
    saveMessage.value = `已复制 ${response.config.name}`
  } catch (error) {
    saveMessage.value = messageFromError(error, '复制失败，请稍后重试')
  } finally {
    duplicatingId.value = null
  }
}

async function deleteConfig(config: AdminAvatarConfig) {
  const confirmed = window.confirm(`确认删除配置“${config.name}”吗？`)
  if (!confirmed) {
    return
  }

  deletingId.value = config.configId
  saveMessage.value = ''

  try {
    await $fetch(`/api/admin/avatars/${config.configId}`, {
      method: 'DELETE',
    })

    await refresh()
    saveMessage.value = `已删除 ${config.name}`
  } catch (error) {
    saveMessage.value = messageFromError(error, '删除失败，请稍后重试')
  } finally {
    deletingId.value = null
  }
}

async function createConfig() {
  creating.value = true
  createMessage.value = ''

  try {
    const response = await $fetch<{ success: boolean, config: AdminAvatarConfig }>('/api/admin/avatars', {
      method: 'POST',
      body: {
        name: createForm.value.name,
        scenicAreaId: createForm.value.scenicAreaId || null,
        avatarAssetId: createForm.value.avatarAssetId,
        voiceId: createForm.value.voiceId,
        hairStyle: createForm.value.hairStyle,
        costumeStyle: createForm.value.costumeStyle,
        appearanceName: createForm.value.appearanceName,
        costumeName: createForm.value.costumeName,
        isActive: createForm.value.isActive,
      },
    })

    await refresh()
    resetCreateForm()
    createMessage.value = `已新建 ${response.config.name}`
  } catch (error) {
    createMessage.value = messageFromError(error, '创建失败，请稍后重试')
  } finally {
    creating.value = false
  }
}
</script>
