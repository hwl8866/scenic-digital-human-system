<template>
  <main class="library-page">
    <section class="library-detail" aria-label="知识库管理">
      <header class="library-detail-header">
        <div>
          <NuxtLink class="ghost-btn small back-link" to="/admin/knowledge?step=publish">返回发布页面</NuxtLink>
          <h1>{{ activeLibraryMeta.title }}</h1>
          <p>{{ activeLibraryMeta.description }}</p>
        </div>
        <div class="library-tools">
          <input v-model.trim="libraryKeyword" type="search" placeholder="搜索标题、内容、分类">
          <select v-model="libraryStatusFilter" aria-label="状态筛选">
            <option value="all">全部状态</option>
            <option value="published">已发布</option>
            <option value="inactive">已下线</option>
          </select>
        </div>
      </header>

      <div v-if="activeLibraryKey === 'spot'" class="library-table-wrap">
        <table class="library-table">
          <thead>
            <tr>
              <th>景点ID</th>
              <th>景区名称</th>
              <th>景点名称</th>
              <th>具体位置</th>
              <th>建筑/景观参数</th>
              <th>核心功能</th>
              <th>文化内涵</th>
              <th>详细介绍</th>
              <th>游玩亮点</th>
              <th>演艺/开放信息</th>
              <th>备注</th>
              <th>状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="spot in filteredSpotLibraryRows" :key="spot.id" :class="{ editing: editingSpotId === spot.id }">
              <td>
                <input v-if="editingSpotId === spot.id" v-model="ensureSpotEdit(spot).spot_code" aria-label="景点ID">
                <span v-else class="table-cell-text strong">{{ displaySpotField(spot, 'spot_code') }}</span>
              </td>
              <td>
                <input v-if="editingSpotId === spot.id" v-model="ensureSpotEdit(spot).scenic_area_name" aria-label="景区名称">
                <span v-else class="table-cell-text">{{ displaySpotField(spot, 'scenic_area_name') }}</span>
              </td>
              <td>
                <input v-if="editingSpotId === spot.id" v-model="ensureSpotEdit(spot).spot_name" aria-label="景点名称">
                <span v-else class="table-cell-text">{{ displaySpotField(spot, 'spot_name') }}</span>
              </td>
              <td>
                <textarea v-if="editingSpotId === spot.id" v-model="ensureSpotEdit(spot).location" rows="4" aria-label="具体位置" />
                <p v-else class="table-cell-text">{{ displaySpotField(spot, 'location') }}</p>
              </td>
              <td>
                <textarea v-if="editingSpotId === spot.id" v-model="ensureSpotEdit(spot).structure_parameters" rows="4" aria-label="建筑/景观参数" />
                <p v-else class="table-cell-text">{{ displaySpotField(spot, 'structure_parameters') }}</p>
              </td>
              <td>
                <textarea v-if="editingSpotId === spot.id" v-model="ensureSpotEdit(spot).core_function" rows="4" aria-label="核心功能" />
                <p v-else class="table-cell-text">{{ displaySpotField(spot, 'core_function') }}</p>
              </td>
              <td>
                <textarea v-if="editingSpotId === spot.id" v-model="ensureSpotEdit(spot).cultural_meaning" rows="4" aria-label="文化内涵" />
                <p v-else class="table-cell-text">{{ displaySpotField(spot, 'cultural_meaning') }}</p>
              </td>
              <td>
                <textarea v-if="editingSpotId === spot.id" v-model="ensureSpotEdit(spot).detailed_description" rows="4" aria-label="详细介绍" />
                <p v-else class="table-cell-text">{{ displaySpotField(spot, 'detailed_description') }}</p>
              </td>
              <td>
                <textarea v-if="editingSpotId === spot.id" v-model="ensureSpotEdit(spot).highlights" rows="4" aria-label="游玩亮点" />
                <p v-else class="table-cell-text">{{ displaySpotField(spot, 'highlights') }}</p>
              </td>
              <td>
                <textarea v-if="editingSpotId === spot.id" v-model="ensureSpotEdit(spot).performance_opening_info" rows="4" aria-label="演艺/开放信息" />
                <p v-else class="table-cell-text">{{ displaySpotField(spot, 'performance_opening_info') }}</p>
              </td>
              <td>
                <textarea v-if="editingSpotId === spot.id" v-model="ensureSpotEdit(spot).remarks" rows="4" aria-label="备注" />
                <p v-else class="table-cell-text">{{ displaySpotField(spot, 'remarks') }}</p>
              </td>
              <td>{{ spotStatusLabel(spot.status) }}</td>
              <td>
                <div class="library-row-actions">
                  <button v-if="editingSpotId !== spot.id" class="primary-btn small" type="button" :disabled="busyLibraryId === spot.id" @click="startEditSpot(spot)">编辑</button>
                  <button v-if="editingSpotId === spot.id" class="primary-btn small" type="button" :disabled="busyLibraryId === spot.id" @click="saveLibrarySpot(spot)">保存</button>
                  <button v-if="editingSpotId === spot.id" class="ghost-btn small" type="button" :disabled="busyLibraryId === spot.id" @click="cancelEditSpot(spot)">取消</button>
                  <button class="danger-btn small" type="button" :disabled="busyLibraryId === spot.id" @click="offlineLibrarySpot(spot)">下线</button>
                  <button class="danger-btn small" type="button" :disabled="busyLibraryId === spot.id" @click="deleteLibrarySpot(spot)">删除</button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
        <p v-if="filteredSpotLibraryRows.length === 0" class="empty-state">暂无匹配的景点资产。</p>
      </div>

      <div v-else class="library-list">
        <article v-for="item in filteredKnowledgeLibraryRows" :key="item.id" class="library-item-card">
          <header>
            <div>
              <strong>{{ displayKnowledgeTitle(item) }}</strong>
              <span>{{ item.category || '未分类' }} · {{ knowledgeStatusLabel(item.status) }} · {{ formatDateTime(item.published_at) }}</span>
            </div>
            <div class="library-card-actions">
              <button class="ghost-btn small" type="button" @click="toggleLibraryItem(item)">
                {{ expandedLibraryItemId === item.id ? '收起' : '展开' }}
              </button>
              <button class="primary-btn small" type="button" @click="startEditLibraryItem(item)">编辑</button>
            </div>
          </header>

          <p class="library-item-preview">{{ displayKnowledgePreview(item) }}</p>

          <div v-if="expandedLibraryItemId === item.id && editingLibraryItemId !== item.id" class="library-read-panel">
            <strong>完整内容</strong>
            <p>{{ displayKnowledgeAnswer(item) }}</p>
          </div>

          <div v-if="editingLibraryItemId === item.id" class="library-edit-panel">
            <label>
              {{ activeLibraryKey === 'route' ? '路线标题' : '标题/问题' }}
              <input v-model="ensureKnowledgeEdit(item).question">
            </label>
            <label>
              分类
              <input v-model="ensureKnowledgeEdit(item).category">
            </label>
            <label class="wide">
              内容
              <textarea v-model="ensureKnowledgeEdit(item).answer" rows="8" />
            </label>
            <footer>
              <button class="primary-btn small" type="button" :disabled="busyLibraryId === item.id" @click="saveKnowledgeLibraryItem(item)">保存</button>
              <button class="ghost-btn small" type="button" :disabled="busyLibraryId === item.id" @click="cancelEditLibraryItem">取消</button>
              <button class="danger-btn small" type="button" :disabled="busyLibraryId === item.id" @click="offlineKnowledgeLibraryItem(item)">下线</button>
              <button class="danger-btn small" type="button" :disabled="busyLibraryId === item.id" @click="deleteKnowledgeLibraryItem(item)">删除</button>
            </footer>
          </div>
        </article>
        <p v-if="filteredKnowledgeLibraryRows.length === 0" class="empty-state">暂无匹配的知识内容。</p>
      </div>

      <p v-if="actionMessage" class="message" :class="actionMessageType">{{ actionMessage }}</p>
    </section>
  </main>
</template>

<script setup lang="ts">
definePageMeta({
  layout: 'admin',
})

type LibraryKey = 'spot' | 'faq' | 'route' | 'service'

const route = useRoute()
const router = useRouter()
const rawLibrary = computed(() => String(route.params.library || 'faq'))
const activeLibraryKey = computed<LibraryKey>(() => {
  const value = rawLibrary.value
  return value === 'spot' || value === 'faq' || value === 'route' || value === 'service' ? value : 'faq'
})
const libraryApiPath = computed(() => {
  const limit = '80'
  if (activeLibraryKey.value === 'spot') {
    return `/api/admin/scenic-spots?limit=${limit}`
  }
  return `/api/admin/knowledge/items?item_type=${activeLibraryKey.value}&limit=${limit}`
})
const { data, refresh, pending } = useFetch(libraryApiPath, {
  lazy: true,
  server: false,
  default: () => ({
    items: [],
  }),
  watch: [libraryApiPath],
})
const libraryKeyword = ref('')
const libraryStatusFilter = ref('all')
const expandedLibraryItemId = ref<string | null>(null)
const editingLibraryItemId = ref<string | null>(null)
const editingSpotId = ref<string | null>(null)
const busyLibraryId = ref<string | null>(null)
const actionMessage = ref('')
const actionMessageType = ref<'info' | 'error'>('info')
const knowledgeLibraryEdits = reactive<Record<string, Record<string, any>>>({})
const spotLibraryEdits = reactive<Record<string, Record<string, any>>>({})

const knowledgeItems = computed<any[]>(() => activeLibraryKey.value === 'spot' ? [] : (data.value?.items ?? []))
const scenicSpots = computed<any[]>(() => activeLibraryKey.value === 'spot' ? (data.value?.items ?? []) : [])
const spotLibraryItems = computed(() => scenicSpots.value)
const faqLibraryItems = computed(() => knowledgeItems.value.filter((item) => item.item_type === 'faq' || item.item_type === 'narrative'))
const routeLibraryItems = computed(() => knowledgeItems.value.filter((item) => item.item_type === 'route'))
const serviceLibraryItems = computed(() => knowledgeItems.value.filter((item) => item.item_type === 'service'))
const boards = computed(() => [
  { key: 'spot' as const, title: '景点资产表', description: '管理结构化表格发布后的景点主数据。' },
  { key: 'faq' as const, title: '常见问答', description: '管理游客常见问题、讲解问答和咨询内容。' },
  { key: 'route' as const, title: '路线推荐库', description: '管理主题路线、适合人群、路线规划与体验重点。' },
  { key: 'service' as const, title: '基础信息表', description: '管理开放时间、交通、门票、停车、服务说明。' },
])
const activeLibraryMeta = computed(() => boards.value.find((board) => board.key === activeLibraryKey.value) ?? boards.value[1])
const filteredSpotLibraryRows = computed(() => {
  return spotLibraryItems.value.filter((spot) => {
    return matchesLibraryStatus(spot.status) && matchesLibraryKeyword([
      spot.spot_code,
      spot.spot_name,
      spot.name,
      spot.scenic_area_name,
      spot.location,
      spot.structure_parameters,
      spot.core_function,
      spot.cultural_meaning,
      spot.detailed_description,
      spot.highlights,
      spot.performance_opening_info,
      spot.remarks,
    ])
  })
})
const filteredKnowledgeLibraryRows = computed(() => {
  return libraryItemsByKey(activeLibraryKey.value).filter((item) => {
    return matchesLibraryStatus(item.status) && matchesLibraryKeyword([
      item.question,
      item.category,
      item.answer,
      item.answerPreview,
      item.scenicSpotName,
    ])
  })
})

watchEffect(() => {
  if (!['spot', 'faq', 'route', 'service'].includes(rawLibrary.value)) {
    router.replace('/admin/knowledge-libraries/faq')
  }
  for (const spot of spotLibraryItems.value) {
    ensureSpotEdit(spot)
  }
  for (const item of knowledgeItems.value) {
    ensureKnowledgeEdit(item)
  }
})

function ensureSpotEdit(spot: any) {
  if (!spotLibraryEdits[spot.id]) {
    spotLibraryEdits[spot.id] = createSpotFields(spot)
  }
  return spotLibraryEdits[spot.id]
}

function ensureKnowledgeEdit(item: any) {
  if (!knowledgeLibraryEdits[item.id]) {
    knowledgeLibraryEdits[item.id] = createKnowledgeItemFields(item)
  }
  return knowledgeLibraryEdits[item.id]
}

function createSpotFields(spot: any) {
  return {
    scenic_area_name: spot.scenic_area_name || spot.fields?.scenic_area_name || '灵山胜境',
    spot_name: spot.spot_name || spot.name || '',
    spot_code: spot.spot_code || '',
    location: spot.location || '',
    structure_parameters: spot.structure_parameters || '',
    core_function: spot.core_function || '',
    cultural_meaning: spot.cultural_meaning || '',
    detailed_description: spot.detailed_description || '',
    highlights: spot.highlights || '',
    performance_opening_info: spot.performance_opening_info || '',
    remarks: spot.remarks || '',
  }
}

function displaySpotField(spot: any, field: string) {
  const fields = ensureSpotEdit(spot)
  return fields[field] || '-'
}

function createKnowledgeItemFields(item: any) {
  return {
    question: stripListPrefix(item.question || ''),
    answer: stripListPrefix(item.answer || ''),
    category: stripListPrefix(item.category || ''),
    keywords: Array.isArray(item.keywords) ? item.keywords.join('，') : '',
    priority: item.priority ?? 0,
    status: item.status || 'published',
  }
}

function libraryItemsByKey(key: LibraryKey | string) {
  if (key === 'faq') {
    return faqLibraryItems.value
  }
  if (key === 'route') {
    return routeLibraryItems.value
  }
  if (key === 'service') {
    return serviceLibraryItems.value
  }
  return []
}

function matchesLibraryStatus(status: string | null | undefined) {
  if (libraryStatusFilter.value === 'all') {
    return true
  }
  if (libraryStatusFilter.value === 'published') {
    return normalizeSpotLibraryStatus(status) === 'active'
  }
  if (libraryStatusFilter.value === 'inactive') {
    return normalizeSpotLibraryStatus(status) === 'inactive'
  }
  return status === libraryStatusFilter.value
}

function matchesLibraryKeyword(values: Array<unknown>) {
  const keyword = libraryKeyword.value.trim().toLowerCase()
  if (!keyword) {
    return true
  }
  return values.some((value) => String(value ?? '').toLowerCase().includes(keyword))
}

function displayKnowledgeTitle(item: any) {
  return stripListPrefix(item.question || item.category || item.answerPreview || item.answer || '未命名知识')
}

function displayKnowledgeAnswer(item: any) {
  return stripListPrefix(item.answer || item.answerPreview || '')
}

function displayKnowledgePreview(item: any) {
  return stripListPrefix(item.answerPreview || item.answer || '')
}

function knowledgeItemTitle(item: any) {
  return displayKnowledgeTitle(item)
}

function toggleLibraryItem(item: any) {
  expandedLibraryItemId.value = expandedLibraryItemId.value === item.id ? null : item.id
  if (expandedLibraryItemId.value !== item.id && editingLibraryItemId.value === item.id) {
    editingLibraryItemId.value = null
  }
}

function startEditLibraryItem(item: any) {
  expandedLibraryItemId.value = item.id
  editingLibraryItemId.value = item.id
  ensureKnowledgeEdit(item)
}

function cancelEditLibraryItem() {
  editingLibraryItemId.value = null
}

function startEditSpot(spot: any) {
  spotLibraryEdits[spot.id] = createSpotFields(spot)
  editingSpotId.value = spot.id
}

function cancelEditSpot(spot: any) {
  spotLibraryEdits[spot.id] = createSpotFields(spot)
  editingSpotId.value = null
}

async function saveKnowledgeLibraryItem(item: any) {
  const fields = ensureKnowledgeEdit(item)
  busyLibraryId.value = item.id
  setActionMessage('')
  try {
    await $fetch(`/api/admin/knowledge/items/${item.id}`, {
      method: 'PUT',
      body: {
        question: fields.question || null,
        answer: fields.answer || '',
        category: fields.category || null,
        keywords: parseKeywordText(fields.keywords),
        priority: Number(fields.priority ?? 0),
        status: fields.status || item.status || 'published',
      },
    })
    await refresh()
    editingLibraryItemId.value = null
    setActionMessage(`已保存：${knowledgeItemTitle({ ...item, ...fields })}`)
  } catch (error) {
    setActionMessage(normalizeKnowledgeError(error, '知识内容保存失败'), 'error')
  } finally {
    busyLibraryId.value = null
  }
}

async function offlineKnowledgeLibraryItem(item: any) {
  busyLibraryId.value = item.id
  setActionMessage('')
  try {
    await $fetch(`/api/admin/knowledge/items/${item.id}/offline`, {
      method: 'POST',
      body: { operator_name: '管理员' },
    })
    ensureKnowledgeEdit(item).status = 'inactive'
    await refresh()
    setActionMessage(`已下线：${knowledgeItemTitle(item)}`)
  } catch (error) {
    setActionMessage(normalizeKnowledgeError(error, '知识内容下线失败'), 'error')
  } finally {
    busyLibraryId.value = null
  }
}

async function deleteKnowledgeLibraryItem(item: any) {
  const title = knowledgeItemTitle(item)
  if (!window.confirm(`确认从数据库删除“${title}”？删除后不可恢复。`)) {
    return
  }

  busyLibraryId.value = item.id
  setActionMessage('')
  try {
    await $fetch(`/api/admin/knowledge/items/${item.id}`, {
      method: 'DELETE',
    })
    delete knowledgeLibraryEdits[item.id]
    if (editingLibraryItemId.value === item.id) {
      editingLibraryItemId.value = null
    }
    if (expandedLibraryItemId.value === item.id) {
      expandedLibraryItemId.value = null
    }
    await refresh()
    setActionMessage(`已删除知识内容：${title}`)
  } catch (error) {
    setActionMessage(normalizeKnowledgeError(error, '知识内容删除失败'), 'error')
  } finally {
    busyLibraryId.value = null
  }
}

async function saveLibrarySpot(spot: any) {
  const fields = ensureSpotEdit(spot)
  busyLibraryId.value = spot.id
  setActionMessage('')
  try {
    await $fetch(`/api/admin/scenic-spots/${spot.id}`, {
      method: 'PUT',
      body: buildSpotPayloadFromFields(spot, fields, normalizeSpotLibraryStatus(spot.status)),
    })
    await refresh()
    editingSpotId.value = null
    setActionMessage(`已保存景点资产：${fields.spot_name || spot.spot_name || spot.name}`)
  } catch (error) {
    setActionMessage(normalizeKnowledgeError(error, '景点资产保存失败'), 'error')
  } finally {
    busyLibraryId.value = null
  }
}

async function offlineLibrarySpot(spot: any) {
  const fields = ensureSpotEdit(spot)
  busyLibraryId.value = spot.id
  setActionMessage('')
  try {
    await $fetch(`/api/admin/scenic-spots/${spot.id}`, {
      method: 'PUT',
      body: buildSpotPayloadFromFields(spot, fields, 'inactive'),
    })
    spot.status = 'inactive'
    await refresh()
    setActionMessage(`已下线景点资产：${fields.spot_name || spot.spot_name || spot.name}`)
  } catch (error) {
    setActionMessage(normalizeKnowledgeError(error, '景点资产下线失败'), 'error')
  } finally {
    busyLibraryId.value = null
  }
}

async function deleteLibrarySpot(spot: any) {
  const fields = ensureSpotEdit(spot)
  const title = fields.spot_name || spot.spot_name || spot.name || spot.spot_code || '未命名景点'
  if (!window.confirm(`确认从数据库删除“${title}”？删除后不可恢复。`)) {
    return
  }

  busyLibraryId.value = spot.id
  setActionMessage('')
  try {
    await $fetch(`/api/admin/scenic-spots/${spot.id}`, {
      method: 'DELETE',
    })
    delete spotLibraryEdits[spot.id]
    await refresh()
    setActionMessage(`已删除景点资产：${title}`)
  } catch (error) {
    setActionMessage(normalizeKnowledgeError(error, '景点资产删除失败'), 'error')
  } finally {
    busyLibraryId.value = null
  }
}

function buildSpotPayloadFromFields(spot: any, fields: Record<string, any>, status: string) {
  return {
    scenic_area_id: spot.scenic_area_id,
    scenic_area_name: fields.scenic_area_name || spot.scenic_area_name || null,
    spot_code: fields.spot_code || spot.spot_code || null,
    spot_name: fields.spot_name || spot.spot_name || spot.name || '未命名景点',
    location: fields.location || null,
    structure_parameters: fields.structure_parameters || spot.structure_parameters || null,
    core_function: fields.core_function || spot.core_function || null,
    cultural_meaning: fields.cultural_meaning || spot.cultural_meaning || null,
    detailed_description: fields.detailed_description || spot.detailed_description || null,
    highlights: fields.highlights || spot.highlights || null,
    performance_opening_info: fields.performance_opening_info || spot.performance_opening_info || null,
    remarks: fields.remarks || spot.remarks || null,
    sort_order: spot.sort_order ?? 0,
    status,
    source_document_id: spot.source_document_id || null,
    alias_names: spot.alias_names || [],
    operator_name: '管理员',
  }
}

function parseKeywordText(value: unknown) {
  if (Array.isArray(value)) {
    return value
  }
  return String(value ?? '')
    .split(/[，,\s]+/)
    .map((item) => item.trim())
    .filter(Boolean)
}

function stripListPrefix(value: unknown) {
  return String(value ?? '')
    .replace(/^\s*(?:第?[一二三四五六七八九十]+[、.．]|[（(]?[0-9]+[）).．、]|[A-Za-z][).．、])\s*/gm, '')
    .trim()
}

function formatDateTime(value: string | null | undefined) {
  if (!value) {
    return '未知'
  }
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return value
  }
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}

function spotStatusLabel(value: string) {
  return normalizeSpotLibraryStatus(value) === 'inactive' ? '已下线' : '已发布'
}

function normalizeSpotLibraryStatus(value: string | null | undefined) {
  return value === 'inactive' ? 'inactive' : 'active'
}

function knowledgeStatusLabel(value: string) {
  const labels: Record<string, string> = {
    draft: '草稿',
    published: '已发布',
    active: '已发布',
    inactive: '已下线',
  }
  return labels[value] || value
}

function setActionMessage(message: string, type: 'info' | 'error' = 'info') {
  actionMessage.value = message
  actionMessageType.value = type
}

function normalizeKnowledgeError(error: unknown, fallback: string) {
  if (error && typeof error === 'object') {
    const maybeError = error as {
      data?: { statusMessage?: string, message?: string }
      statusMessage?: string
      message?: string
    }
    return maybeError.data?.statusMessage || maybeError.data?.message || maybeError.statusMessage || maybeError.message || fallback
  }
  return fallback
}
</script>

<style scoped>
.library-page {
  min-height: 100%;
  padding: 24px;
  background: #f7f8fa;
  color: #111;
  font-family: "Microsoft YaHei", "PingFang SC", sans-serif;
}

.library-detail {
  display: grid;
  gap: 16px;
  border: 1px solid #e5e7eb;
  border-radius: 16px;
  padding: 18px;
  background: #fff;
  box-shadow: 0 12px 32px rgba(15, 23, 42, 0.04);
}

.library-detail-header {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 18px;
  border-bottom: 1px solid #edf0f3;
  padding-bottom: 16px;
}

.library-detail-header > div:first-child {
  display: grid;
  gap: 9px;
}

.library-detail-header h1 {
  margin: 0;
  font-size: 24px;
}

.library-detail-header p {
  margin: 0;
  color: #666;
}

.library-tools {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: min(520px, 100%);
}

.library-tools input {
  min-width: 260px;
}

.library-tools select {
  max-width: 140px;
}

label {
  display: grid;
  gap: 7px;
  color: #333;
  font-size: 14px;
  font-weight: 800;
}

input,
select,
textarea {
  box-sizing: border-box;
  width: 100%;
  border: 1px solid #d8dee5;
  border-radius: 10px;
  padding: 10px 12px;
  background: #fff;
  color: #111;
  font: inherit;
}

textarea {
  resize: vertical;
}

.primary-btn,
.ghost-btn,
.danger-btn {
  border-radius: 10px;
  padding: 10px 14px;
  font: inherit;
  font-weight: 900;
  cursor: pointer;
}

.primary-btn {
  border: 1px solid #0f766e;
  background: #0f766e;
  color: #fff;
}

.ghost-btn {
  border: 1px solid #d8dee5;
  background: #fff;
  color: #111;
}

.danger-btn {
  border: 1px solid #fecaca;
  background: #fff;
  color: #b91c1c;
}

.small {
  padding: 7px 10px;
  font-size: 13px;
}

.back-link {
  width: fit-content;
  text-decoration: none;
}

button:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

.message {
  margin: 0;
  border: 1px solid #bfdbfe;
  border-radius: 12px;
  padding: 11px 13px;
  background: #eff6ff;
  color: #1d4ed8;
}

.message.error {
  border-color: #fecaca;
  background: #fef2f2;
  color: #991b1b;
}

.library-table-wrap {
  overflow-x: auto;
}

.library-table {
  width: 100%;
  min-width: 3000px;
  border-collapse: collapse;
  table-layout: fixed;
}

.library-table th,
.library-table td {
  border-bottom: 1px solid #edf0f3;
  padding: 12px;
  vertical-align: top;
  text-align: left;
}

.library-table th {
  color: #333;
  font-size: 13px;
  white-space: nowrap;
}

.library-table td:first-child {
  color: #555;
  font-weight: 800;
}

.library-table th:first-child,
.library-table td:first-child {
  width: 150px;
}

.library-table th:nth-child(2),
.library-table th:nth-child(3),
.library-table td:nth-child(2),
.library-table td:nth-child(3) {
  width: 200px;
}

.library-table th:nth-child(4),
.library-table th:nth-child(5),
.library-table th:nth-child(6),
.library-table th:nth-child(7),
.library-table th:nth-child(8),
.library-table th:nth-child(9),
.library-table th:nth-child(10),
.library-table th:nth-child(11),
.library-table td:nth-child(4),
.library-table td:nth-child(5),
.library-table td:nth-child(6),
.library-table td:nth-child(7),
.library-table td:nth-child(8),
.library-table td:nth-child(9),
.library-table td:nth-child(10),
.library-table td:nth-child(11) {
  width: 300px;
}

.library-table th:nth-last-child(2),
.library-table td:nth-last-child(2) {
  width: 96px;
  color: #555;
  font-weight: 800;
}

.library-table th:last-child,
.library-table td:last-child {
  width: 120px;
}

.library-table input,
.library-table textarea {
  width: 100%;
  border-radius: 8px;
}

.library-table input {
  min-height: 64px;
  font-weight: 800;
}

.library-table textarea {
  min-height: 136px;
  line-height: 1.65;
  resize: vertical;
}

.table-cell-text {
  display: block;
  min-height: 64px;
  margin: 0;
  color: #222;
  line-height: 1.7;
  white-space: pre-wrap;
}

.table-cell-text.strong {
  font-weight: 900;
}

.library-row-actions {
  display: grid;
  gap: 8px;
}

.library-list {
  display: grid;
  gap: 12px;
}

.library-item-card {
  display: grid;
  gap: 12px;
  border: 1px solid #edf0f3;
  border-radius: 14px;
  padding: 14px;
  background: #fff;
}

.library-item-card header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 14px;
}

.library-item-card header div {
  display: grid;
  gap: 5px;
}

.library-item-card header span {
  color: #666;
  font-size: 13px;
}

.library-card-actions {
  display: flex;
  gap: 8px;
  white-space: nowrap;
}

.library-item-card p,
.library-read-panel p {
  margin: 0;
  color: #444;
  line-height: 1.7;
  white-space: pre-wrap;
}

.library-item-preview {
  display: -webkit-box;
  overflow: hidden;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.library-read-panel {
  display: grid;
  gap: 10px;
  border-top: 1px solid #edf0f3;
  padding-top: 12px;
}

.library-read-panel strong {
  font-size: 15px;
}

.library-edit-panel {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  border-top: 1px solid #edf0f3;
  padding-top: 12px;
}

.library-edit-panel footer {
  display: flex;
  grid-column: 1 / -1;
  justify-content: flex-end;
  gap: 10px;
}

.wide {
  grid-column: 1 / -1;
}

.empty-state {
  margin: 0;
  color: #777;
  text-align: center;
}

@media (max-width: 1180px) {
  .library-detail-header,
  .library-edit-panel {
    grid-template-columns: 1fr;
  }

  .library-detail-header {
    display: grid;
  }

  .library-tools {
    display: grid;
    min-width: 0;
  }

  .library-tools input,
  .library-tools select {
    min-width: 0;
    max-width: none;
  }
}

@media (max-width: 720px) {
  .library-page {
    padding: 14px;
  }

  .library-item-card header {
    display: grid;
  }
}
</style>
