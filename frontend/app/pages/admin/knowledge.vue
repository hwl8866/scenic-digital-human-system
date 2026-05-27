<template>
  <main class="knowledge-page">
    <section class="workflow-shell">
      <div class="step-track" aria-label="处理数据流程">
        <button
          v-for="step in flowSteps"
          :key="step.key"
          type="button"
          class="step-card"
          :class="{ active: currentStep === step.key }"
          @click="currentStep = step.key"
        >
          <span>{{ step.index }}</span>
          <strong>{{ step.label }}</strong>
          <small>{{ step.hint }}</small>
        </button>
      </div>

      <p v-if="actionMessage" class="message" :class="actionMessageType">
        {{ actionMessage }}
      </p>
      <section v-if="currentStep === 'upload'" class="stage-panel single">
        <form class="upload-form" @submit.prevent="createDocument">
          <div class="type-switch">
            <label
              v-for="type in documentTypes"
              :key="type.value"
              :class="{ active: documentForm.source_type === type.value }"
            >
              <input v-model="documentForm.source_type" type="radio" :value="type.value">
              <strong>{{ type.label }}</strong>
              <span v-if="type.hint">{{ type.hint }}</span>
            </label>
          </div>

          <label class="drop-zone">
            <input type="file" accept=".docx,.txt,.md" @change="handleDocumentFileChange">
            <strong>{{ selectedDocumentFile?.name || '选择 DOCX / TXT / Markdown 文件' }}</strong>
            <span>{{ selectedTypeDescription }}</span>
          </label>

          <div class="form-grid">
            <label>
              文档标题
              <input v-model.trim="documentForm.title" required maxlength="120" placeholder="例如：灵山胜境 景点结构化数据集">
            </label>
            <label>
              备注说明
              <input v-model.trim="documentForm.summary" maxlength="300" placeholder="可选，说明本次上传资料范围">
            </label>
          </div>

          <footer>
            <button class="ghost-btn" type="button" :disabled="isCreatingDocument" @click="resetDocumentForm">清空</button>
            <button class="primary-btn" type="submit" :disabled="isCreatingDocument">
              {{ isCreatingDocument ? '上传中...' : '上传文件' }}
            </button>
          </footer>
        </form>
      </section>

      <section v-else-if="currentStep === 'parse'" class="stage-panel single">
        <div class="stage-copy">
          <h2>解析</h2>
          <p>解析过程会根据文件类型自动分流，完成后进入审核阶段。</p>
        </div>

        <div class="task-list scroll-list">
          <article v-for="doc in documents" :key="doc.id" class="task-row">
            <div>
              <strong>{{ doc.title }}</strong>
              <span>{{ sourceTypeLabel(doc.source_type) }} · {{ displayDocumentFileName(doc) }}</span>
              <span>上传时间：{{ formatDateTime(doc.created_at) }}</span>
            </div>
            <span class="status-pill">{{ documentStatusLabel(doc.status) }}</span>
            <button class="ghost-btn small" type="button" @click="selectReviewDocument(doc)">查看</button>
            <button class="primary-btn small" type="button" :disabled="busyDocumentId === doc.id" @click="parseDocument(doc)">
              {{ busyDocumentId === doc.id ? '解析中...' : '解析' }}
            </button>
            <button class="danger-btn small" type="button" :disabled="busyDocumentId === doc.id" @click="deleteDocument(doc)">删除</button>
          </article>

          <p v-if="documents.length === 0" class="empty-state">暂无文件，请先上传资料。</p>
        </div>
      </section>

      <section v-else-if="currentStep === 'review'" class="stage-panel single">
        <div class="stage-copy">
          <h2>审核</h2>
          <p>对解析数据进行核对与增删改查。</p>
        </div>

        <div v-if="spotReviewRows.length" class="structured-review">
          <div class="table-toolbar">
            <strong>景点资产表</strong>
            <div class="table-toolbar-actions">
              <span>{{ activeReviewDocument?.title || '结构化数据' }} · 默认发布到景点资产表</span>
              <button class="primary-btn small" type="button" :disabled="isPublishingAllSpots" @click="publishAllSpotRows">
                {{ isPublishingAllSpots ? '发布中...' : '一键发布' }}
              </button>
            </div>
          </div>

          <div class="table-scroll">
            <table class="spot-review-table">
              <thead>
                <tr>
                  <th>景区名称</th>
                  <th>景点ID</th>
                  <th>景点名称</th>
                  <th>详情</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="row in spotReviewRows" :key="row.id">
                  <td><input v-model="row.fields.scenic_area_name" class="center-input" aria-label="景区名称"></td>
                  <td><input v-model="row.fields.spot_code" aria-label="景点ID"></td>
                  <td><input v-model="row.fields.spot_name" aria-label="景点名称"></td>
                  <td>
                    <div class="row-actions">
                      <button class="ghost-btn small" type="button" @click="openSpotReviewDrawer(row)">展开</button>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <Teleport to="body">
            <div v-if="selectedSpotReviewRow" class="spot-drawer-backdrop" @click.self="closeSpotReviewDrawer">
              <aside class="spot-review-drawer" aria-label="景点详情">
                <header>
                  <div>
                    <span>{{ selectedSpotReviewRow.fields.spot_code || '未填写ID' }}</span>
                    <strong>{{ selectedSpotReviewRow.fields.spot_name || '未命名景点' }}</strong>
                  </div>
                  <button class="ghost-btn small" type="button" @click="closeSpotReviewDrawer">关闭</button>
                </header>

                <div class="drawer-fields">
                  <label>
                    景区名称
                    <input v-model="selectedSpotReviewRow.fields.scenic_area_name">
                  </label>
                  <label>
                    景点ID
                    <input v-model="selectedSpotReviewRow.fields.spot_code">
                  </label>
                  <label>
                    景点名称
                    <input v-model="selectedSpotReviewRow.fields.spot_name">
                  </label>
                  <label>
                    具体位置
                    <textarea v-model="selectedSpotReviewRow.fields.location" rows="4" />
                  </label>
                  <label>
                    建筑/景观参数
                    <textarea v-model="selectedSpotReviewRow.fields.structure_parameters" rows="4" />
                  </label>
                  <label>
                    核心功能
                    <textarea v-model="selectedSpotReviewRow.fields.core_function" rows="4" />
                  </label>
                  <label>
                    文化内涵
                    <textarea v-model="selectedSpotReviewRow.fields.cultural_meaning" rows="4" />
                  </label>
                  <label>
                    详细介绍
                    <textarea v-model="selectedSpotReviewRow.fields.detailed_description" rows="5" />
                  </label>
                  <label>
                    游玩亮点
                    <textarea v-model="selectedSpotReviewRow.fields.highlights" rows="4" />
                  </label>
                  <label>
                    演艺/开放信息
                    <textarea v-model="selectedSpotReviewRow.fields.performance_opening_info" rows="4" />
                  </label>
                  <label>
                    备注
                    <textarea v-model="selectedSpotReviewRow.fields.remarks" rows="3" />
                  </label>
                </div>

                <footer>
                  <button class="ghost-btn small" type="button" :disabled="busyReviewId === selectedSpotReviewRow.id" @click="saveReviewRow(selectedSpotReviewRow)">保存</button>
                  <button class="primary-btn small" type="button" :disabled="busyReviewId === selectedSpotReviewRow.id" @click="publishReviewRow(selectedSpotReviewRow)">发布</button>
                  <button class="danger-btn small" type="button" :disabled="busyReviewId === selectedSpotReviewRow.id" @click="removeReviewRow(selectedSpotReviewRow)">删除</button>
                </footer>
              </aside>
            </div>
          </Teleport>
        </div>

        <div v-if="showCandidateReview && candidateReviewRows.length" class="candidate-review-toolbar">
          <strong>候选知识</strong>
          <div class="table-toolbar-actions">
            <span>当前共 {{ candidateReviewRows.length }} 条，可按右侧选择的目标板块一键发布</span>
            <button class="primary-btn small" type="button" :disabled="isPublishingAllCandidates" @click="publishAllCandidateRows">
              {{ isPublishingAllCandidates ? '发布中...' : '一键发布' }}
            </button>
          </div>
        </div>

        <div v-if="showCandidateReview && candidateReviewRows.length" class="review-table">
          <article v-for="row in candidateReviewRows" :key="row.id" class="review-card">
            <header>
              <div>
                <strong>候选知识</strong>
                <span>{{ candidateTypeLabel(row.raw.candidate_type) }}</span>
              </div>
              <select v-model="publishTargetById[row.id]" aria-label="目标板块">
                <option value="faq">常见问答</option>
                <option value="route">路线推荐库</option>
                <option value="service">基础信息表</option>
              </select>
            </header>

            <div class="field-grid candidate-fields">
              <label>
                标题/问题
                <input v-model="row.fields.question">
              </label>
              <label>
                分类
                <input v-model="row.fields.category">
              </label>
              <label class="wide">
                内容
                <textarea v-model="row.fields.answer" rows="4" />
              </label>
            </div>

            <footer>
              <button class="ghost-btn small" type="button" :disabled="busyReviewId === row.id" @click="saveReviewRow(row)">保存</button>
              <button class="primary-btn small" type="button" :disabled="busyReviewId === row.id || isPublishingAllCandidates" @click="publishReviewRow(row)">发布</button>
              <button class="danger-btn small" type="button" :disabled="busyReviewId === row.id" @click="removeReviewRow(row)">删除</button>
            </footer>
          </article>

        </div>

        <p v-if="visibleReviewRows.length === 0" class="empty-state">暂无待审核数据，请先解析文件。</p>
      </section>

      <section v-else class="stage-panel single">
        <div class="stage-copy">
          <h2>发布</h2>
          <p>发布前由管理员人工确认目标板块。发布后，内容会进入下方对应知识板块。</p>
        </div>

        <div class="publish-summary">
          <article v-for="board in boards" :key="board.key" role="button" tabindex="0" @click="openLibrary(board.key)" @keydown.enter="openLibrary(board.key)">
            <strong>{{ board.title }}</strong>
            <span>{{ board.count }} 条</span>
          </article>
        </div>
      </section>
    </section>

    <section class="board-grid" aria-label="知识库目标板块">
      <KnowledgeBoard
        v-for="board in boards"
        :key="board.key"
        class="clickable-board"
        :title="board.title"
        :description="board.description"
        :count="board.count"
        :empty-text="board.emptyText"
        @click="openLibrary(board.key)"
      >
        <template v-if="board.key === 'spot'">
          <article v-for="spot in spotLibraryItems.slice(0, 6)" :key="spot.id" class="asset-row">
            <div>
              <strong>{{ spot.spot_name || spot.name || '未命名景点' }}</strong>
              <span>{{ spot.spot_code || '-' }} · {{ spot.scenic_area_name || '未关联景区' }}</span>
            </div>
            <small>{{ spotStatusLabel(spot.status) }}</small>
          </article>
        </template>
        <template v-else>
          <article v-for="item in libraryItemsByKey(board.key).slice(0, 5)" :key="item.id" class="library-preview-row">
            <div>
              <strong>{{ displayKnowledgeTitle(item) }}</strong>
              <span>{{ item.category || item.scenicSpotName || '未分类' }} · {{ knowledgeStatusLabel(item.status) }}</span>
              <p>{{ displayKnowledgePreview(item) }}</p>
            </div>
          </article>
        </template>
      </KnowledgeBoard>
    </section>
  </main>
</template>

<script setup lang="ts">
definePageMeta({
  layout: 'admin',
})

type StageKey = 'upload' | 'parse' | 'review' | 'publish'
type DocumentSourceType = 'structured_spot_dataset' | 'guide_narrative_document'
type LibraryKey = 'overview' | 'spot' | 'faq' | 'route' | 'service'
type ReviewRow = {
  id: string
  raw: any
  type: 'spot' | 'candidate'
  fields: Record<string, any>
}

const { data, refresh, pending } = useFetch('/api/admin/knowledge', {
  lazy: true,
  server: false,
  default: () => ({
    documents: [],
    candidates: [],
    items: [],
    scenicSpots: [],
  }),
})

const route = useRoute()
const router = useRouter()
const currentStep = ref<StageKey>(resolveInitialStageKey(route.query.step))
const busyDocumentId = ref<string | null>(null)
const busyReviewId = ref<string | null>(null)
const selectedSpotReviewRowId = ref<string | null>(null)
const activeReviewDocumentId = ref<string | null>(null)
const activeReviewSourceType = ref<DocumentSourceType | null>(null)
const actionMessage = ref('')
const actionMessageType = ref<'info' | 'error'>('info')
const isCreatingDocument = ref(false)
const isPublishingAllSpots = ref(false)
const isPublishingAllCandidates = ref(false)
const selectedDocumentFile = ref<File | null>(null)
const publishTargetById = reactive<Record<string, string>>({})
const localHiddenReviewIds = ref<Set<string>>(new Set())
const parsedSpotRowsByDocumentId = reactive<Record<string, any[]>>({})
const editedRows = reactive<Record<string, Record<string, any>>>({})
const documentForm = reactive({
  title: '',
  source_type: 'structured_spot_dataset' as DocumentSourceType,
  summary: '',
})

const flowSteps = [
  { key: 'upload' as const, index: '01', label: '上传文件', hint: '选择资料类型' },
  { key: 'parse' as const, index: '02', label: '解析', hint: '按类型提取内容' },
  { key: 'review' as const, index: '03', label: '审核', hint: '人工增删改查' },
  { key: 'publish' as const, index: '04', label: '发布', hint: '写入目标板块' },
]

const documentTypes = [
  { value: 'structured_spot_dataset' as const, label: '结构化数据文件', hint: '' },
  { value: 'guide_narrative_document' as const, label: '游览指南', hint: '' },
]

const documents = computed<any[]>(() => data.value?.documents ?? [])
const candidates = computed<any[]>(() => data.value?.candidates ?? [])
const knowledgeItems = computed<any[]>(() => data.value?.items ?? [])
const scenicSpots = computed<any[]>(() => data.value?.scenicSpots ?? [])
const draftParsedSpots = computed(() => Object.values(parsedSpotRowsByDocumentId).flat())
const displayedScenicSpots = computed(() => {
  const byId = new Map<string, any>()
  for (const spot of scenicSpots.value) {
    byId.set(spot.id, spot)
  }
  for (const spot of draftParsedSpots.value) {
    if (!byId.has(spot.id)) {
      byId.set(spot.id, spot)
    }
  }
  return [...byId.values()]
})
const faqCandidates = computed(() => candidates.value.filter((item) => ['faq', 'narrative'].includes(item.candidate_type)))
const routeCandidates = computed(() => candidates.value.filter((item) => item.candidate_type === 'route'))
const baseCandidates = computed(() => candidates.value.filter((item) => item.candidate_type === 'service'))
const spotLibraryItems = computed(() => scenicSpots.value.filter((spot) => spot.status !== 'inactive'))
const faqLibraryItems = computed(() => knowledgeItems.value.filter((item) => item.item_type === 'faq' || item.item_type === 'narrative'))
const routeLibraryItems = computed(() => knowledgeItems.value.filter((item) => item.item_type === 'route'))
const serviceLibraryItems = computed(() => knowledgeItems.value.filter((item) => item.item_type === 'service'))
const activeReviewDocument = computed(() => documents.value.find((doc) => doc.id === activeReviewDocumentId.value) ?? null)
const isViewingReviewDocument = computed(() => Boolean(activeReviewDocumentId.value))
const publishedItemByCandidateId = computed(() => {
  const byCandidateId = new Map<string, any>()
  for (const item of knowledgeItems.value) {
    if (item.source_candidate_id) {
      byCandidateId.set(item.source_candidate_id, item)
    }
  }
  return byCandidateId
})
const latestStructuredDocument = computed(() => documents.value.find((doc) => doc.source_type === 'structured_spot_dataset') ?? null)
const latestGuideDocument = computed(() => documents.value.find((doc) => doc.source_type === 'guide_narrative_document') ?? null)
const effectiveReviewSourceType = computed<DocumentSourceType>(() => {
  if (activeReviewSourceType.value) {
    return activeReviewSourceType.value
  }
  if (spotReviewSourceDocumentId.value) {
    return 'structured_spot_dataset'
  }
  return 'guide_narrative_document'
})
const spotReviewSourceDocumentId = computed(() => {
  if (activeReviewSourceType.value === 'structured_spot_dataset') {
    return activeReviewDocumentId.value
  }
  if (!activeReviewSourceType.value) {
    return latestStructuredDocument.value?.id ?? null
  }
  return null
})
const candidateReviewSourceDocumentId = computed(() => {
  if (activeReviewSourceType.value === 'guide_narrative_document') {
    return activeReviewDocumentId.value
  }
  if (!activeReviewSourceType.value && !spotReviewSourceDocumentId.value) {
    return latestGuideDocument.value?.id ?? null
  }
  return null
})
const directParsedSpotRows = computed(() => {
  if (!spotReviewSourceDocumentId.value) {
    return []
  }
  return parsedSpotRowsByDocumentId[spotReviewSourceDocumentId.value] ?? []
})
const currentStructuredSpotRows = computed(() => {
  if (directParsedSpotRows.value.length > 0) {
    return directParsedSpotRows.value
  }
  if (spotReviewSourceDocumentId.value) {
    return scenicSpots.value.filter((spot) => spot.source_document_id === spotReviewSourceDocumentId.value)
  }
  return scenicSpots.value
})
const reviewRows = computed<ReviewRow[]>(() => {
  const hidden = localHiddenReviewIds.value
  const spotRows = effectiveReviewSourceType.value === 'structured_spot_dataset'
    ? sortStructuredSpots(currentStructuredSpotRows.value)
    : []
  return [
    ...spotRows
      .filter((spot) => {
        if (spot.status === 'inactive' || hidden.has(spot.id)) {
          return false
        }
        if (isBlankValue(spot.spot_code)) {
          return false
        }
        return !spotReviewSourceDocumentId.value || spot.source_document_id === spotReviewSourceDocumentId.value
      })
      .map((spot) => ({
        id: spot.id,
        raw: spot,
        type: 'spot' as const,
        fields: editedRows[spot.id] ?? createSpotFields(spot),
      })),
    ...candidates.value
      .filter((item) => {
        if (effectiveReviewSourceType.value === 'structured_spot_dataset') {
          return false
        }
        if (item.review_status === 'rejected') {
          return false
        }
        if (hidden.has(item.id) && !isViewingReviewDocument.value) {
          return false
        }
        if (item.review_status === 'approved' && !isViewingReviewDocument.value) {
          return false
        }
        return !candidateReviewSourceDocumentId.value || item.document_id === candidateReviewSourceDocumentId.value
      })
      .map((item) => ({
        id: item.id,
        raw: item,
        type: 'candidate' as const,
        fields: editedRows[item.id] ?? createCandidateFields(item),
      })),
  ]
})
const spotReviewRows = computed(() => reviewRows.value.filter((row) => row.type === 'spot'))
const candidateReviewRows = computed(() => reviewRows.value.filter((row) => row.type === 'candidate'))
const selectedSpotReviewRow = computed(() => spotReviewRows.value.find((row) => row.id === selectedSpotReviewRowId.value) ?? null)
const showCandidateReview = computed(() => effectiveReviewSourceType.value !== 'structured_spot_dataset')
const visibleReviewRows = computed(() => [
  ...spotReviewRows.value,
  ...(showCandidateReview.value ? candidateReviewRows.value : []),
])
const boards = computed(() => [
  { key: 'spot' as const, title: '景点资产表', description: '管理结构化表格发布后的景点主数据。', count: spotLibraryItems.value.length, emptyText: '暂无景点资产。' },
  { key: 'faq' as const, title: '常见问答', description: '管理游客常见问题、讲解问答和咨询内容。', count: faqLibraryItems.value.length, emptyText: '暂无常见问答。' },
  { key: 'route' as const, title: '路线推荐库', description: '管理主题路线、适合人群、路线规划与体验重点。', count: routeLibraryItems.value.length, emptyText: '暂无路线推荐。' },
  { key: 'service' as const, title: '基础信息表', description: '管理开放时间、交通、门票、停车、服务说明。', count: serviceLibraryItems.value.length, emptyText: '暂无基础信息。' },
])

const selectedTypeDescription = computed(() => {
  if (documentForm.source_type === 'structured_spot_dataset') {
    return '适合上传景点结构化数据信息。'
  }
  return '适合上传游览指南、问答、路线和基础信息。'
})

watchEffect(() => {
  for (const row of reviewRows.value) {
    if (!editedRows[row.id]) {
      editedRows[row.id] = row.fields
      if (row.type === 'spot') {
        editedRows[row.id].scenic_area_name = fallbackScenicAreaDisplayName(row.raw)
      }
    } else if (row.type === 'spot') {
      mergeBlankSpotFields(editedRows[row.id], createSpotFields(row.raw))
      if (isBlankValue(editedRows[row.id].scenic_area_name)) {
        editedRows[row.id].scenic_area_name = fallbackScenicAreaDisplayName(row.raw)
      }
    }
    if (!publishTargetById[row.id]) {
      publishTargetById[row.id] = defaultPublishTarget(row.raw)
    }
  }
})

onMounted(() => {
  restoreDraftReviewState()
  if (currentStep.value === 'publish') {
    refresh()
  }
})

watch(currentStep, (step) => {
  if (import.meta.client) {
    window.localStorage.setItem('admin-knowledge-current-step', step)
  }
  const nextQuery = { ...route.query, step }
  router.replace({ query: nextQuery })
  if (step === 'publish') {
    refresh()
  }
})

watch(
  () => ({
    activeReviewDocumentId: activeReviewDocumentId.value,
    activeReviewSourceType: activeReviewSourceType.value,
    parsedSpotRowsByDocumentId: parsedSpotRowsByDocumentId,
    editedRows: editedRows,
    hiddenIds: [...localHiddenReviewIds.value],
  }),
  () => {
    saveDraftReviewState()
  },
  { deep: true },
)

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

function isBlankValue(value: unknown) {
  return value === undefined || value === null || String(value).trim() === ''
}

function sortStructuredSpots(spots: any[]) {
  return [...spots].sort((left, right) => {
    const leftOrder = Number(left.sort_order ?? Number.MAX_SAFE_INTEGER)
    const rightOrder = Number(right.sort_order ?? Number.MAX_SAFE_INTEGER)
    if (leftOrder !== rightOrder) {
      return leftOrder - rightOrder
    }
    return String(left.spot_code || '').localeCompare(String(right.spot_code || ''), 'zh-Hans-CN', { numeric: true })
  })
}

function mergeBlankSpotFields(target: Record<string, any>, source: Record<string, any>) {
  for (const [key, value] of Object.entries(source)) {
    if (isBlankValue(target[key]) && !isBlankValue(value)) {
      target[key] = value
    }
  }
}

function openSpotReviewDrawer(row: ReviewRow) {
  selectedSpotReviewRowId.value = row.id
}

function closeSpotReviewDrawer() {
  selectedSpotReviewRowId.value = null
}

function fallbackScenicAreaName(spot: any) {
  return spot?.scenic_area_name || spot?.fields?.scenic_area_name || '灵山胜境'
}

function fallbackScenicAreaDisplayName(spot: any) {
  return spot?.scenic_area_name || spot?.fields?.scenic_area_name || '\u7075\u5c71\u80dc\u5883'
}

function createCandidateFields(item: any) {
  return {
    question: item.question || item.summary || '',
    answer: item.answer || item.source_excerpt || item.summary || '',
    category: item.category || candidateTypeLabel(item.candidate_type),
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

function openLibrary(key: LibraryKey | string) {
  if (key === 'spot' || key === 'faq' || key === 'route' || key === 'service') {
    navigateTo(`/admin/knowledge-libraries/${key}`)
  }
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

function stripListPrefix(value: unknown) {
  return String(value ?? '')
    .replace(/^\s*(?:第?[一二三四五六七八九十]+[、.．]|[（(]?[0-9]+[）).．、]|[A-Za-z][).．、])\s*/gm, '')
    .trim()
}

function markLocalSpotStatus(row: ReviewRow, status: string) {
  row.raw.status = status
  const documentId = row.raw.source_document_id
  if (!documentId || !parsedSpotRowsByDocumentId[documentId]) {
    return
  }
  const index = parsedSpotRowsByDocumentId[documentId].findIndex((spot) => spot.id === row.id)
  if (index >= 0) {
    parsedSpotRowsByDocumentId[documentId][index] = {
      ...parsedSpotRowsByDocumentId[documentId][index],
      ...row.raw,
      ...row.fields,
      scenic_area_name: row.fields.scenic_area_name,
      spot_name: row.fields.spot_name,
      name: row.fields.spot_name,
      status,
    }
  }
}

function saveDraftReviewState() {
  if (!import.meta.client) {
    return
  }
  window.localStorage.setItem('admin-knowledge-review-draft', JSON.stringify({
    activeReviewDocumentId: activeReviewDocumentId.value,
    activeReviewSourceType: activeReviewSourceType.value,
    parsedSpotRowsByDocumentId,
    editedRows,
    hiddenIds: [...localHiddenReviewIds.value],
  }))
}

function restoreDraftReviewState() {
  if (!import.meta.client) {
    return
  }
  const raw = window.localStorage.getItem('admin-knowledge-review-draft')
  if (!raw) {
    return
  }
  try {
    const draft = JSON.parse(raw)
    activeReviewDocumentId.value = draft.activeReviewDocumentId ?? activeReviewDocumentId.value
    activeReviewSourceType.value = draft.activeReviewSourceType ?? activeReviewSourceType.value
    Object.assign(parsedSpotRowsByDocumentId, draft.parsedSpotRowsByDocumentId ?? {})
    Object.assign(editedRows, draft.editedRows ?? {})
    for (const spots of Object.values(parsedSpotRowsByDocumentId)) {
      for (const spot of spots) {
        if (editedRows[spot.id] && isBlankValue(editedRows[spot.id].scenic_area_name)) {
          editedRows[spot.id].scenic_area_name = fallbackScenicAreaDisplayName(spot)
        }
      }
    }
    localHiddenReviewIds.value = new Set(draft.hiddenIds ?? [])
  } catch {
    window.localStorage.removeItem('admin-knowledge-review-draft')
  }
}

function handleDocumentFileChange(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0] ?? null
  selectedDocumentFile.value = file
  if (file && !documentForm.title) {
    documentForm.title = file.name.replace(/\.[^.]+$/, '')
  }
}

function resetDocumentForm() {
  documentForm.title = ''
  documentForm.source_type = 'structured_spot_dataset'
  documentForm.summary = ''
  selectedDocumentFile.value = null
}

async function createDocument() {
  if (!selectedDocumentFile.value) {
    setActionMessage('请先选择要上传的文件。', 'error')
    return
  }
  isCreatingDocument.value = true
  setActionMessage('')
  try {
    const formData = new FormData()
    formData.append('file', selectedDocumentFile.value)
    formData.append('title', documentForm.title || selectedDocumentFile.value.name.replace(/\.[^.]+$/, ''))
    formData.append('source_type', documentForm.source_type)
    formData.append('uploaded_by_name', '管理员')
    if (documentForm.summary) {
      formData.append('summary', documentForm.summary)
    }
    const createdDocument = await $fetch<any>('/api/admin/knowledge/documents/upload', { method: 'POST', body: formData })
    activeReviewDocumentId.value = createdDocument?.id ?? null
    activeReviewSourceType.value = documentForm.source_type
    resetDocumentForm()
    currentStep.value = 'parse'
    await refresh()
    setActionMessage('文件已上传，请在解析模块中点击“解析”。')
  } catch (error) {
    setActionMessage(normalizeKnowledgeError(error, '文件上传失败'), 'error')
  } finally {
    isCreatingDocument.value = false
  }
}

async function parseDocument(document: any) {
  busyDocumentId.value = document.id
  activeReviewDocumentId.value = document.id
  activeReviewSourceType.value = normalizeDocumentSourceType(document.source_type)
  clearDraftRowsForDocument(document.id)
  setActionMessage('')
  try {
    const result = await $fetch<any>(`/api/admin/knowledge/documents/${document.id}/parse`, { method: 'POST' })
    if (Array.isArray(result?.parsed_spots) && result.parsed_spots.length > 0) {
      parsedSpotRowsByDocumentId[document.id] = result.parsed_spots
    }
    currentStep.value = 'review'
    setActionMessage(result?.message || `已完成解析：${document.title}`)
    await refresh()
  } catch (error) {
    setActionMessage(normalizeKnowledgeError(error, '文件解析失败'), 'error')
  } finally {
    busyDocumentId.value = null
  }
}

function clearDraftRowsForDocument(documentId: string) {
  for (const item of candidates.value) {
    if (item.document_id === documentId) {
      delete editedRows[item.id]
      delete publishTargetById[item.id]
    }
  }
  const next = new Set(localHiddenReviewIds.value)
  for (const item of candidates.value) {
    if (item.document_id === documentId) {
      next.delete(item.id)
    }
  }
  localHiddenReviewIds.value = next
  if (parsedSpotRowsByDocumentId[documentId]) {
    delete parsedSpotRowsByDocumentId[documentId]
  }
  saveDraftReviewState()
}

function selectReviewDocument(document: any) {
  activeReviewDocumentId.value = document.id
  activeReviewSourceType.value = normalizeDocumentSourceType(document.source_type)
  currentStep.value = 'review'
  setActionMessage('')
}

async function deleteDocument(document: any) {
  busyDocumentId.value = document.id
  setActionMessage('')
  try {
    await $fetch(`/api/admin/knowledge/documents/${document.id}`, { method: 'DELETE' })
    if (activeReviewDocumentId.value === document.id) {
      activeReviewDocumentId.value = null
      activeReviewSourceType.value = null
    }
    await refresh()
    setActionMessage(`已删除文件：${document.title}`)
  } catch (error) {
    setActionMessage(normalizeKnowledgeError(error, '文件删除失败'), 'error')
  } finally {
    busyDocumentId.value = null
  }
}

async function saveReviewRow(row: ReviewRow) {
  busyReviewId.value = row.id
  setActionMessage('')
  try {
    await persistReviewRow(row)
    markLocalSpotStatus(row, row.raw.status || 'draft')
    setActionMessage(`已保存：${reviewRowTitle(row)}`)
    refresh()
  } catch (error) {
    setActionMessage(normalizeKnowledgeError(error, '保存失败'), 'error')
  } finally {
    busyReviewId.value = null
  }
}

async function removeReviewRow(row: ReviewRow) {
  busyReviewId.value = row.id
  setActionMessage('')
  try {
    if (row.type === 'spot') {
      await $fetch(`/api/admin/scenic-spots/${row.id}`, {
        method: 'DELETE',
        body: { operator_name: '管理员' },
      })
    } else {
      await $fetch(`/api/admin/knowledge/candidates/${row.id}/review`, {
        method: 'PUT',
        body: buildCandidateReviewPayload(row, 'rejected'),
      })
    }
    const next = new Set(localHiddenReviewIds.value)
    next.add(row.id)
    localHiddenReviewIds.value = next
    await refresh()
    setActionMessage(`已删除/驳回：${reviewRowTitle(row)}`)
  } catch (error) {
    setActionMessage(normalizeKnowledgeError(error, '删除失败'), 'error')
  } finally {
    busyReviewId.value = null
  }
}

function jumpToReview(item: any) {
  activeReviewDocumentId.value = item.document_id ?? null
  activeReviewSourceType.value = 'guide_narrative_document'
  publishTargetById[item.id] = defaultPublishTarget(item)
  currentStep.value = 'review'
  setActionMessage('请在审核阶段确认内容，并选择目标板块发布。')
}

async function publishReviewRow(row: ReviewRow) {
  const target = publishTargetById[row.id] || defaultPublishTarget(row.raw)
  if (target === 'spot') {
    await publishScenicSpot(row)
    return
  }
  await publishCandidate(row, target)
}

async function publishAllCandidateRows() {
  if (!candidateReviewRows.value.length) {
    setActionMessage('暂无可发布的候选知识。', 'error')
    return
  }

  const rows = [...candidateReviewRows.value]
  if (rows.some((row) => isPublishedCandidateRow(row)) && !confirmOverwritePublishedCandidates()) {
    return
  }

  isPublishingAllCandidates.value = true
  busyReviewId.value = 'bulk-candidate-publish'
  setActionMessage('')
  try {
    const result = await $fetch<any>('/api/admin/knowledge/candidates/bulk-publish', {
      method: 'POST',
      body: {
        items: rows.map((row) => {
          const target = publishTargetById[row.id] || defaultPublishTarget(row.raw)
          return {
            candidate_id: row.id,
            question: row.fields.question || row.raw.question || null,
            answer: row.fields.answer || row.raw.answer || row.raw.summary || row.fields.question,
            category: row.fields.category || row.raw.category || null,
            scenic_area_id: row.raw.scenic_area_id ?? null,
            scenic_spot_id: row.raw.scenic_spot_id ?? null,
            item_type: mapPublishTarget(target),
            keywords: [],
            priority: 0,
            published_by: null,
            status: 'published',
            overwrite_existing: true,
          }
        }),
      },
    })

    const publishedCandidateIds = new Set((result?.items ?? []).map((item: any) => item.source_candidate_id).filter(Boolean))
    const next = new Set(localHiddenReviewIds.value)
    for (const row of rows) {
      if (publishedCandidateIds.has(row.id)) {
        next.add(row.id)
      }
    }
    localHiddenReviewIds.value = next

    const publishedCount = Number(result?.published_count ?? publishedCandidateIds.size)
    const failedCount = Number(result?.failed_count ?? Math.max(0, rows.length - publishedCount))
    currentStep.value = 'publish'
    await refresh()
    if (failedCount > 0) {
      setActionMessage(`已发布 ${publishedCount} 条候选知识，${failedCount} 条失败。`, 'error')
      return
    }
    setActionMessage(`已一键发布 ${publishedCount} 条候选知识。`)
  } catch (error) {
    setActionMessage(normalizeKnowledgeError(error, '一键发布失败'), 'error')
  } finally {
    busyReviewId.value = null
    isPublishingAllCandidates.value = false
  }
}

async function publishAllSpotRows() {
  if (!spotReviewRows.value.length) {
    setActionMessage('暂无可发布的景点资产。', 'error')
    return
  }

  isPublishingAllSpots.value = true
  busyReviewId.value = 'bulk-publish'
  setActionMessage('')
  try {
    const result = await $fetch<any>('/api/admin/scenic-spots/bulk-publish', {
      method: 'POST',
      body: {
        items: spotReviewRows.value.map((row) => buildSpotPayload(row, 'active')),
        operator_name: '管理员',
      },
    })
    for (const row of spotReviewRows.value) {
      markLocalSpotStatus(row, 'active')
    }
    currentStep.value = 'publish'
    setActionMessage(`已一键发布 ${result?.published_count ?? spotReviewRows.value.length} 条景点资产。`)
    refresh()
  } catch (error) {
    setActionMessage(normalizeKnowledgeError(error, '一键发布失败'), 'error')
  } finally {
    busyReviewId.value = null
    isPublishingAllSpots.value = false
  }
}

async function publishCandidate(row: ReviewRow, target: string, options: { stayOnReview?: boolean, silent?: boolean } = {}) {
  if (isPublishedCandidateRow(row) && !confirmOverwritePublishedCandidates()) {
    return
  }
  if (!options.silent) {
    busyReviewId.value = row.id
    setActionMessage('')
  }
  try {
    await $fetch(`/api/admin/knowledge/candidates/${row.id}/publish`, {
      method: 'POST',
      body: {
        question: row.fields.question || row.raw.question || null,
        answer: row.fields.answer || row.raw.answer || row.raw.summary || row.fields.question,
        category: row.fields.category || row.raw.category || null,
        scenic_area_id: row.raw.scenic_area_id ?? null,
        scenic_spot_id: row.raw.scenic_spot_id ?? null,
        item_type: mapPublishTarget(target),
        keywords: [],
        priority: 0,
        published_by: null,
        status: 'published',
        overwrite_existing: true,
      },
    })
    if (!options.stayOnReview) {
      currentStep.value = 'publish'
    }
    if (!options.silent) {
      await refresh()
      setActionMessage(`已发布到${publishTargetLabel(target)}。`)
    }
  } catch (error) {
    if (!options.silent) {
      setActionMessage(normalizeKnowledgeError(error, '发布失败'), 'error')
    }
    throw error
  } finally {
    if (!options.silent) {
      busyReviewId.value = null
    }
  }
}

async function publishScenicSpot(row: ReviewRow, options: { stayOnReview?: boolean, silent?: boolean } = {}) {
  if (!options.silent) {
    busyReviewId.value = row.id
    setActionMessage('')
  }
  try {
    await persistReviewRow(row)
    await $fetch(`/api/admin/scenic-spots/${row.id}/publish`, { method: 'POST' })
    markLocalSpotStatus(row, 'active')
    if (!options.stayOnReview) {
      currentStep.value = 'publish'
    }
    if (!options.silent) {
      setActionMessage(`已发布到景点资产表：${reviewRowTitle(row)}`)
      refresh()
    }
  } catch (error) {
    setActionMessage(normalizeKnowledgeError(error, '景点资产发布失败'), 'error')
  } finally {
    if (!options.silent) {
      busyReviewId.value = null
    }
  }
}

async function persistReviewRow(row: ReviewRow) {
  if (row.type === 'spot') {
    await $fetch(`/api/admin/scenic-spots/${row.id}`, {
      method: 'PUT',
      body: buildSpotPayload(row),
    })
    return
  }

  await $fetch(`/api/admin/knowledge/candidates/${row.id}/review`, {
    method: 'PUT',
    body: buildCandidateReviewPayload(row, 'edited'),
  })
}

function buildSpotPayload(row: ReviewRow, status = row.raw.status || 'draft') {
  return {
    scenic_area_id: row.raw.scenic_area_id,
    scenic_area_name: row.fields.scenic_area_name || row.raw.scenic_area_name || null,
    spot_code: row.fields.spot_code || null,
    spot_name: row.fields.spot_name || '未命名景点',
    location: row.fields.location || null,
    structure_parameters: row.fields.structure_parameters || null,
    core_function: row.fields.core_function || null,
    cultural_meaning: row.fields.cultural_meaning || null,
    detailed_description: row.fields.detailed_description || null,
    highlights: row.fields.highlights || null,
    performance_opening_info: row.fields.performance_opening_info || null,
    remarks: row.fields.remarks || null,
    sort_order: row.raw.sort_order ?? 0,
    status,
    source_document_id: row.raw.source_document_id || null,
    alias_names: row.raw.alias_names || [],
    operator_name: '管理员',
  }
}

function buildCandidateReviewPayload(row: ReviewRow, reviewStatus: 'edited' | 'rejected') {
  return {
    review_status: reviewStatus,
    question: row.fields.question || null,
    answer: row.fields.answer || null,
    category: row.fields.category || null,
    scenic_spot_id: row.raw.scenic_spot_id || null,
    review_comment: reviewStatus === 'rejected' ? '管理员在审核阶段删除' : '管理员在审核阶段修改',
    reviewed_by_name: '管理员',
  }
}

function parseProcessText(document: any) {
  if (document.source_type === 'structured_spot_dataset') {
    return '读取 DOCX -> 提取 Word 表格 -> 按表头匹配字段 -> 按行生成景点审核数据'
  }
  return '读取正文 -> 提炼 FAQ/路线/基础信息 -> 生成候选知识 -> 进入审核'
}

function normalizeDocumentSourceType(value: string): DocumentSourceType {
  return value === 'structured_spot_dataset' ? 'structured_spot_dataset' : 'guide_narrative_document'
}

function normalizeStageKey(value: unknown): StageKey {
  const stage = Array.isArray(value) ? value[0] : value
  if (stage === 'parse' || stage === 'review' || stage === 'publish') {
    return stage
  }
  return 'upload'
}

function resolveInitialStageKey(value: unknown): StageKey {
  const routeStage = normalizeStageKey(value)
  if (routeStage !== 'upload') {
    return routeStage
  }
  if (import.meta.client) {
    return normalizeStageKey(window.localStorage.getItem('admin-knowledge-current-step'))
  }
  return routeStage
}

function displayDocumentFileName(document: any) {
  const rawName = String(document.file_name || document.file_path || '已上传文件')
  const fileName = rawName.split(/[\\/]/).pop() || rawName
  return fileName.replace(/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}-/i, '')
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

function defaultPublishTarget(item: any) {
  if (item?.type === 'spot' || item?.spot_code || item?.status === 'draft') {
    return 'spot'
  }
  if (item?.candidate_type === 'route') {
    return 'route'
  }
  if (item?.candidate_type === 'service') {
    return 'service'
  }
  return 'faq'
}

function mapPublishTarget(value: string) {
  if (value === 'route') {
    return 'route'
  }
  if (value === 'service') {
    return 'service'
  }
  return 'faq'
}

function publishTargetLabel(value: string) {
  const labels: Record<string, string> = {
    faq: '常见问答',
    route: '路线推荐库',
    service: '基础信息表',
    spot: '景点资产表',
  }
  return labels[value] || value
}

function isPublishedCandidateRow(row: ReviewRow) {
  return row.type === 'candidate'
    && (row.raw.review_status === 'approved' || publishedItemByCandidateId.value.has(row.id))
}

function confirmOverwritePublishedCandidates() {
  if (!import.meta.client) {
    return true
  }
  return window.confirm('这批数据已经发布过。是否覆盖原数据？选择“取消”将不会重复发布。')
}

function reviewRowTitle(row: ReviewRow) {
  return row.type === 'spot' ? row.fields.spot_name : row.fields.question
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

function sourceTypeLabel(value: string) {
  return value === 'structured_spot_dataset' ? '结构化数据文件' : '游览指南'
}

function documentStatusLabel(value: string) {
  const labels: Record<string, string> = {
    uploaded: '待解析',
    parsing: '解析中',
    parsed: '已解析',
    failed: '解析失败',
  }
  return labels[value] || value
}

function spotStatusLabel(value: string) {
  const labels: Record<string, string> = {
    draft: '待发布',
    active: '已发布',
    published: '已发布',
    inactive: '已下线',
  }
  return labels[value] || value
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

function candidateTypeLabel(value: string) {
  const labels: Record<string, string> = {
    faq: 'FAQ',
    narrative: 'FAQ',
    route: '路线推荐',
    service: '基础信息',
    spot: '景点资产',
  }
  return labels[value] || value
}
</script>

<script lang="ts">
export default {
  components: {
    KnowledgeBoard: {
      props: {
        title: { type: String, required: true },
        description: { type: String, required: true },
        count: { type: Number, required: true },
        emptyText: { type: String, required: true },
      },
      template: `
        <article class="board-card">
          <header>
            <div>
              <h2>{{ title }}</h2>
              <p>{{ description }}</p>
            </div>
            <span class="panel-count">{{ count }}</span>
          </header>
          <div class="board-content">
            <slot />
            <p v-if="count === 0" class="empty-state">{{ emptyText }}</p>
          </div>
        </article>
      `,
    },
    CandidateRow: {
      props: {
        item: { type: Object, required: true },
      },
      emits: ['publish'],
      template: `
        <article class="candidate-row">
          <div>
            <strong>{{ item.question || item.summary || '未命名候选内容' }}</strong>
            <span>{{ item.documentTitle || '来源文档' }} · {{ item.review_status }}</span>
            <p>{{ item.answerPreview || item.answer || item.source_excerpt }}</p>
          </div>
          <button class="ghost-btn small" type="button" @click="$emit('publish', item)">去审核</button>
        </article>
      `,
    },
  },
}
</script>

<style scoped>
.knowledge-page {
  min-height: 100%;
  padding: 24px;
  background: #f7f8fa;
  color: #111;
  font-family: "Microsoft YaHei", "PingFang SC", sans-serif;
}

.workflow-shell,
.board-card {
  border: 1px solid #e5e7eb;
  border-radius: 16px;
  background: #fff;
  box-shadow: 0 12px 32px rgba(15, 23, 42, 0.04);
}

.workflow-shell {
  padding: 18px;
  margin-bottom: 16px;
}

.step-track {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 16px;
}

.step-card {
  display: grid;
  gap: 8px;
  min-height: 92px;
  border: 1px solid #e5e7eb;
  border-radius: 14px;
  padding: 15px;
  background: #fff;
  color: #8a8f98;
  text-align: left;
  cursor: pointer;
}

.step-card span {
  font-size: 18px;
  font-weight: 900;
}

.step-card strong {
  font-size: 18px;
}

.step-card.active {
  border-color: #0f766e;
  color: #0f766e;
  background: #f4fbfa;
}

.step-card small,
.stage-copy p,
.stage-copy li,
.task-row span,
.task-row small,
.table-toolbar span,
.candidate-row span,
.asset-row span,
.board-card p {
  color: #666;
}

.message {
  margin: 0 0 16px;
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

.stage-panel {
  display: grid;
  grid-template-columns: minmax(260px, 0.42fr) minmax(0, 1fr);
  gap: 16px;
  border: 1px solid #edf0f3;
  border-radius: 14px;
  padding: 16px;
}

.stage-panel.single {
  grid-template-columns: 1fr;
}

.stage-copy h2 {
  margin: 0 0 10px;
  color: #0f766e;
  font-size: 22px;
}

.stage-copy p {
  margin: 0;
  line-height: 1.7;
}

.stage-copy ol {
  margin: 14px 0 0;
  padding-left: 20px;
  line-height: 1.8;
}

.upload-form,
.task-list,
.review-table,
.board-content {
  display: grid;
  gap: 12px;
}

.type-switch,
.form-grid,
.publish-summary {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.type-switch label,
.publish-summary article {
  display: grid;
  gap: 6px;
  border: 1px solid #e5e7eb;
  border-radius: 14px;
  padding: 14px;
  cursor: pointer;
}

.publish-summary article,
.clickable-board {
  transition: transform 0.16s ease, box-shadow 0.16s ease, border-color 0.16s ease;
}

.publish-summary article:hover,
.clickable-board:hover {
  border-color: #0f766e;
  box-shadow: 0 16px 36px rgba(15, 23, 42, 0.08);
  transform: translateY(-2px);
}

.type-switch label.active {
  border-color: #0f766e;
  background: #f4fbfa;
}

.type-switch input,
.drop-zone input {
  display: none;
}

.drop-zone {
  display: grid;
  place-items: center;
  gap: 8px;
  min-height: 128px;
  border: 1px dashed #aeb6c2;
  border-radius: 14px;
  background: #fbfcfd;
  text-align: center;
  cursor: pointer;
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

footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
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

button:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

.panel-count,
.status-pill {
  border: 1px solid #d8dee5;
  border-radius: 999px;
  padding: 6px 10px;
  color: #333;
  background: #fff;
  font-size: 13px;
  font-weight: 900;
  white-space: nowrap;
}

.task-row,
.asset-row,
.candidate-row,
.review-card {
  display: grid;
  gap: 10px;
  border: 1px solid #edf0f3;
  border-radius: 14px;
  padding: 13px;
}

.task-row {
  grid-template-columns: minmax(0, 1fr) auto auto auto auto;
  align-items: center;
}

.task-row div,
.asset-row div,
.candidate-row div {
  display: grid;
  gap: 5px;
}

.scroll-list {
  max-height: 520px;
  overflow-y: auto;
  padding-right: 4px;
}

.review-card header,
.board-card header,
.asset-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 14px;
}

.review-card header div {
  display: grid;
  gap: 4px;
}

.review-card header span {
  color: #777;
  font-size: 13px;
}

.review-card header select {
  max-width: 180px;
}

.structured-review {
  display: grid;
  gap: 12px;
}

.table-toolbar {
  display: flex;
  justify-content: space-between;
  gap: 14px;
  align-items: center;
}

.table-toolbar strong {
  font-size: 18px;
}

.table-toolbar-actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 10px;
}

.table-scroll {
  overflow: hidden;
  border: 1px solid #e5e7eb;
  border-radius: 14px;
  background: #fff;
}

.spot-review-table {
  width: 100%;
  border-collapse: collapse;
  table-layout: fixed;
}

.spot-review-table th,
.spot-review-table td {
  border-bottom: 1px solid #edf0f3;
  border-right: 1px solid #edf0f3;
  padding: 0;
  text-align: left;
  vertical-align: top;
}

.spot-review-table th {
  position: sticky;
  top: 0;
  z-index: 1;
  background: #f8fafc;
  color: #111;
  font-size: 13px;
  padding: 12px;
  white-space: nowrap;
}

.spot-review-table td {
  padding: 0;
}

.spot-review-table td:first-child {
  color: #333;
  font-weight: 800;
}

.spot-review-table td:nth-child(2) {
  width: 180px;
}

.spot-review-table td:nth-child(3) {
  width: 260px;
}

.spot-review-table td:last-child {
  width: 120px;
  background: #fff;
}

.spot-review-table input {
  display: block;
  width: 100%;
  height: 54px;
  border-color: transparent;
  border-radius: 0;
  padding: 0 14px;
  background: transparent;
  box-shadow: none;
}

.spot-review-table tbody tr {
  height: 54px;
}

.spot-review-table tbody td > input {
  display: block;
}

.spot-review-table .center-input {
  text-align: center;
  font-weight: 800;
}

.spot-review-table input:focus {
  border-color: #0f766e;
  outline: none;
  background: #fff;
}

.row-actions {
  display: grid;
  gap: 8px;
  align-content: center;
  height: 100%;
  padding: 12px;
}

.spot-drawer-backdrop {
  position: fixed;
  inset: 0;
  z-index: 50;
  display: flex;
  justify-content: flex-end;
  background: rgba(15, 23, 42, 0.18);
}

.spot-review-drawer {
  display: grid;
  grid-template-rows: auto minmax(0, 1fr) auto;
  width: min(560px, 100vw);
  height: 100vh;
  background: #fff;
  box-shadow: -18px 0 42px rgba(15, 23, 42, 0.18);
}

.spot-review-drawer header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 14px;
  border-bottom: 1px solid #edf0f3;
  padding: 18px;
}

.spot-review-drawer header div {
  display: grid;
  gap: 6px;
}

.spot-review-drawer header span {
  color: #666;
  font-size: 13px;
  font-weight: 800;
}

.spot-review-drawer header strong {
  color: #0f766e;
  font-size: 22px;
}

.drawer-fields {
  display: grid;
  gap: 14px;
  overflow-y: auto;
  padding: 18px;
}

.drawer-fields textarea {
  min-height: 104px;
  line-height: 1.65;
}

.spot-review-drawer footer {
  border-top: 1px solid #edf0f3;
  padding: 14px 18px;
}

.field-grid {
  display: grid;
  gap: 12px;
}

.spot-fields {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.candidate-fields {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.wide {
  grid-column: 1 / -1;
}

.board-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.board-card {
  min-height: 300px;
  padding: 18px;
}

.board-card h2 {
  margin: 0;
  font-size: 20px;
}

.candidate-row p {
  margin: 0;
  color: #444;
  line-height: 1.6;
}

.library-preview-row {
  display: grid;
  gap: 6px;
  border: 1px solid #edf0f3;
  border-radius: 12px;
  padding: 12px;
  background: #fff;
}

.library-preview-row div {
  display: grid;
  gap: 5px;
}

.library-preview-row span {
  color: #666;
  font-size: 13px;
}

.library-preview-row p {
  display: -webkit-box;
  margin: 0;
  overflow: hidden;
  color: #444;
  line-height: 1.6;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.empty-state {
  margin: 0;
  color: #777;
  text-align: center;
}

@media (max-width: 1180px) {
  .step-track,
  .stage-panel,
  .board-grid,
  .spot-fields,
  .candidate-fields,
  .task-row {
    grid-template-columns: 1fr;
  }

  .review-card header {
    display: grid;
  }

  .review-card header select {
    max-width: none;
  }

  .table-toolbar {
    display: grid;
  }

}

@media (max-width: 720px) {
  .knowledge-page {
    padding: 14px;
  }

  .type-switch,
  .form-grid,
  .publish-summary {
    grid-template-columns: 1fr;
  }
}
</style>
