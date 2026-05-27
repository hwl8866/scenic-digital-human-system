<template>
  <main class="overview-page">
    <section class="weather-row">
      <article class="weather-main">
        <i aria-hidden="true">{{ environment.icon }}</i>
        <div>
          <span>{{ environment.date }} {{ environment.weekday }}</span>
          <strong>{{ environment.weather }} · {{ environment.temperature }}</strong>
          <small>{{ environment.precipitation }}</small>
        </div>
      </article>
      <article v-for="item in weatherWidgets" :key="item.label" class="weather-widget">
        <i :class="item.tone" aria-hidden="true">{{ item.icon }}</i>
        <div>
          <span>{{ item.label }}</span>
          <strong>{{ item.value }}</strong>
          <small>{{ item.hint }}</small>
        </div>
      </article>
    </section>

    <section class="overview-block">
      <div class="filter-row">
        <label>
          景区
          <select v-model="selectedArea">
            <option v-for="area in scenicAreaOptions" :key="area.value" :value="area.value">
              {{ area.label }}
            </option>
          </select>
        </label>
        <div class="time-tabs">
          <button
            v-for="item in timeWindows"
            :key="item.value"
            type="button"
            :class="{ active: selectedWindow === item.value }"
            @click="selectedWindow = item.value"
          >
            {{ item.label }}
          </button>
        </div>
      </div>

      <div class="core-panel">
        <div class="core-left">
          <button
            type="button"
            class="core-card"
            :class="{ active: activeCoreView === 'traffic' }"
            @click="activeCoreView = 'traffic'"
          >
            <span>总服务人数</span>
            <strong>{{ formatNumber(totalServiceCount) }}</strong>
            <small>{{ activeWindowLabel }}累计服务游客</small>
          </button>

          <button
            type="button"
            class="core-card rank-card"
            :class="{ active: activeCoreView === 'spots' }"
            @click="activeCoreView = 'spots'"
          >
            <span>景点人数排行</span>
            <strong>{{ rankedSpots.length }}</strong>
            <small>点击查看景点人数柱状图</small>
          </button>
        </div>

        <article class="chart-card">
        <header>
          <h2>{{ activeCoreView === 'traffic' ? '总服务人数趋势' : '景点人数排行' }}</h2>
          <span>{{ activeCoreView === 'traffic' ? '' : '按人数由多到少排序' }}</span>
        </header>

          <svg v-if="activeCoreView === 'traffic'" class="chart-svg" viewBox="0 0 760 360" role="img" aria-label="总服务人数趋势折线图">
            <defs>
              <linearGradient id="trafficAreaGradient" x1="0" x2="0" y1="0" y2="1">
                <stop offset="0%" stop-color="#14b8a6" stop-opacity="0.22" />
                <stop offset="100%" stop-color="#14b8a6" stop-opacity="0.04" />
              </linearGradient>
            </defs>
            <line class="axis-line" :x1="trafficSvg.left" :y1="trafficSvg.top" :x2="trafficSvg.left" :y2="trafficSvg.bottom" />
            <line class="axis-line" :x1="trafficSvg.left" :y1="trafficSvg.bottom" :x2="trafficSvg.right" :y2="trafficSvg.bottom" />
            <g v-for="tick in trafficSvg.yTicks" :key="tick.label">
              <line class="grid-line key" :x1="trafficSvg.left" :y1="tick.y" :x2="trafficSvg.right" :y2="tick.y" />
              <text class="axis-text y-label" :x="trafficSvg.left - 14" :y="tick.y + 5">{{ tick.label }}</text>
            </g>
            <g v-for="point in trafficSvg.points" :key="point.label">
              <text class="axis-text x-label" :x="point.x" :y="trafficSvg.bottom + 30">{{ point.label }}</text>
            </g>
            <path class="traffic-area" :d="trafficSvg.areaPath" />
            <path class="traffic-line" :d="trafficSvg.curvePath" />
            <circle v-for="point in trafficSvg.points" :key="`dot-${point.label}`" class="traffic-dot" :cx="point.x" :cy="point.y" r="4">
              <title>{{ point.label }}：{{ point.value }}人</title>
            </circle>
          </svg>
          <p v-if="activeCoreView === 'traffic'" class="chart-caption">{{ trafficXAxisHint }}</p>

          <svg v-else class="chart-svg" viewBox="0 0 760 360" role="img" aria-label="景点人数排行柱状图">
            <line class="axis-line" :x1="spotSvg.left" :y1="spotSvg.top" :x2="spotSvg.left" :y2="spotSvg.bottom" />
            <line class="axis-line" :x1="spotSvg.left" :y1="spotSvg.bottom" :x2="spotSvg.right" :y2="spotSvg.bottom" />
            <g v-for="tick in spotSvg.yTicks" :key="tick.label">
              <line class="grid-line key" :x1="spotSvg.left" :y1="tick.y" :x2="spotSvg.right" :y2="tick.y" />
              <text class="axis-text y-label" :x="spotSvg.left - 14" :y="tick.y + 5">{{ tick.label }}</text>
            </g>
            <g v-for="bar in spotSvg.bars" :key="bar.name">
              <rect class="bar-rect vertical" :fill="bar.color" :x="bar.x" :y="bar.y" :width="bar.width" :height="bar.height" rx="0" ry="0" />
              <text class="bar-value" :fill="bar.color" :x="bar.center" :y="bar.y - 10">{{ bar.count }}</text>
              <text class="axis-text x-label" :x="bar.center" :y="spotSvg.bottom + 30">{{ bar.name }}</text>
            </g>
          </svg>
          <p v-if="activeCoreView === 'spots'" class="chart-caption">横坐标：景点名称 / 纵坐标：人数</p>
        </article>
      </div>
    </section>

    <section class="two-column">
      <article class="small-panel">
        <header>
          <h2>TOP5 热点问题</h2>
        </header>
        <svg class="keyword-chart" viewBox="0 0 680 260" role="img" aria-label="TOP5 热点问题排行柱状图">
          <line class="axis-line" :x1="keywordSvg.left" :y1="keywordSvg.bottom" :x2="keywordSvg.right" :y2="keywordSvg.bottom" />
          <g v-for="tick in keywordSvg.xTicks" :key="tick.label">
            <text class="axis-text x-label" :x="tick.x" :y="keywordSvg.bottom + 26">{{ tick.label }}</text>
          </g>
          <g v-for="bar in keywordSvg.bars" :key="bar.term" class="keyword-bar" @click="openHotTerm(bar.term)">
            <text class="axis-text keyword-label" :x="keywordSvg.left - 14" :y="bar.y + 18">{{ bar.term }}</text>
            <rect class="bar-rect horizontal" :fill="bar.color" :x="keywordSvg.left" :y="bar.y" :width="bar.width" height="22" rx="0" ry="0" />
            <text class="bar-value keyword-value" :fill="bar.color" :x="keywordSvg.left + bar.width + 10" :y="bar.y + 17">{{ bar.count }}</text>
          </g>
        </svg>
      </article>

      <article class="small-panel">
        <header>
          <h2>运营提醒</h2>
          <span>由当前总览数据生成</span>
        </header>
        <ol class="alert-list">
          <li v-for="item in operationAlerts" :key="item.title">
            <i :class="item.tone" aria-hidden="true">{{ item.icon }}</i>
            <strong>{{ item.title }}</strong>
            <p>{{ item.copy }}</p>
          </li>
        </ol>
      </article>
    </section>

    <section class="two-column bottom-row">
      <article class="small-panel">
        <header>
          <h2>游客满意度趋势</h2>
          <span>按周展示</span>
        </header>
        <svg class="chart-svg small-chart" viewBox="0 0 680 280" role="img" aria-label="游客满意度趋势折线面积图">
          <defs>
            <linearGradient id="satisfactionAreaGradient" x1="0" x2="0" y1="0" y2="1">
              <stop offset="0%" stop-color="#14b8a6" stop-opacity="0.22" />
              <stop offset="100%" stop-color="#14b8a6" stop-opacity="0.04" />
            </linearGradient>
          </defs>
          <line class="axis-line" :x1="satisfactionSvg.left" :y1="satisfactionSvg.top" :x2="satisfactionSvg.left" :y2="satisfactionSvg.bottom" />
          <line class="axis-line" :x1="satisfactionSvg.left" :y1="satisfactionSvg.bottom" :x2="satisfactionSvg.right" :y2="satisfactionSvg.bottom" />
          <g v-for="tick in satisfactionSvg.yTicks" :key="tick.label">
            <line class="grid-line" :x1="satisfactionSvg.left" :y1="tick.y" :x2="satisfactionSvg.right" :y2="tick.y" />
            <text class="axis-text y-label" :x="satisfactionSvg.left - 14" :y="tick.y + 5">{{ tick.label }}</text>
          </g>
          <g v-for="point in satisfactionSvg.points" :key="point.label">
            <text class="axis-text x-label" :x="point.x" :y="satisfactionSvg.bottom + 30">{{ point.label }}</text>
          </g>
          <path class="satisfaction-area" :d="satisfactionSvg.areaPath" />
          <path class="traffic-line" :d="satisfactionSvg.curvePath" />
          <circle v-for="point in satisfactionSvg.points" :key="`satisfaction-${point.label}`" class="traffic-dot" :cx="point.x" :cy="point.y" r="4">
            <title>{{ point.label }}：{{ point.value }}分</title>
          </circle>
        </svg>
        <p class="chart-caption">横坐标：周次 / 纵坐标：满意度</p>
      </article>

      <article class="small-panel">
        <header>
          <h2>情绪分布</h2>
        </header>
        <div class="emotion-grid">
          <svg class="pie-chart" viewBox="-110 -110 220 220" role="img" aria-label="情绪分布饼图">
            <path
              v-for="slice in emotionPieSlices"
              :key="slice.key"
              :d="slice.path"
              :fill="slice.color"
              stroke="#fff"
              stroke-width="2"
            />
          </svg>
          <div class="emotion-list">
            <button
              v-for="item in sentimentItems"
              :key="item.key"
              type="button"
              :class="{ active: selectedSentiment === item.key }"
              @click="selectedSentiment = item.key"
            >
              <i :style="{ background: item.color }" />
              <span>{{ item.label }}</span>
              <strong>{{ item.percent }}%</strong>
            </button>
          </div>
        </div>
        <div class="sentiment-keywords">
          <strong>{{ selectedSentimentLabel }}关键词</strong>
          <span v-for="keyword in selectedSentimentKeywords" :key="keyword">{{ keyword }}</span>
        </div>
      </article>
    </section>

    <aside v-if="hotTermDialog" class="dialog-mask" @click.self="hotTermDialog = ''">
      <section class="hot-dialog" role="dialog" aria-modal="true" aria-label="热点词具体问题">
        <header>
          <h2>{{ hotTermDialog }}相关问题</h2>
          <button type="button" @click="hotTermDialog = ''">关闭</button>
        </header>
        <ol>
          <li v-for="question in selectedTermQuestions" :key="question.text">
            <span>{{ question.text }}</span>
            <strong>{{ question.count }} 次</strong>
          </li>
        </ol>
      </section>
    </aside>
  </main>
</template>

<script setup lang="ts">
definePageMeta({
  layout: 'admin',
})

type TimeWindow = 'day' | 'week' | 'month'
type CoreView = 'traffic' | 'spots'

interface DashboardOverview {
  total_sessions?: number
  total_messages?: number
  total_feedback?: number
  avg_rating?: number
  totalSessions?: number
  totalMessages?: number
  totalFeedback?: number
  avgRating?: number
}

interface HotQuestionItem {
  normalized_question?: string
  question?: string
  ask_count?: number
}

interface DashboardSentimentItem {
  sentiment: string
  total_count: number
}

interface DashboardSpotItem {
  id: string
  name: string
  tags?: string[]
  scenic_area_id?: string
}

interface DashboardRouteItem {
  id: string
  name: string
  scenic_area_id?: string
}

interface DashboardData {
  source: string
  sourceMeta?: Record<string, unknown>
  overview?: DashboardOverview
  hotQuestions?: HotQuestionItem[]
  sentimentSummary?: DashboardSentimentItem[]
  scenicSpots?: DashboardSpotItem[]
  routes?: DashboardRouteItem[]
}

const { data } = await useFetch<DashboardData>('/api/admin/dashboard')

const selectedArea = ref('')
const selectedWindow = ref<TimeWindow>('day')
const activeCoreView = ref<CoreView>('traffic')
const selectedTerm = ref('')
const hotTermDialog = ref('')
const selectedSentiment = ref('positive')

const timeWindows = [
  { label: '当日', value: 'day' as const },
  { label: '当周', value: 'week' as const },
  { label: '当月', value: 'month' as const },
]

const overview = computed(() => data.value?.overview ?? {})
const hotQuestions = computed(() => data.value?.hotQuestions ?? [])
const scenicSpots = computed(() => data.value?.scenicSpots ?? [])

const scenicAreaOptions = computed(() => {
  const routes = data.value?.routes ?? []
  const ids = [...scenicSpots.value, ...routes]
    .map(item => item.scenic_area_id)
    .filter((item): item is string => Boolean(item))

  const options = Array.from(new Set(ids)).map(value => ({
    value,
    label: value === 'lingshan' ? '灵山胜境' : value === 'nianhuawan' ? '拈花湾' : value,
  }))

  return options.length > 0
    ? options
    : [
        { value: 'lingshan', label: '灵山胜境' },
        { value: 'nianhuawan', label: '拈花湾' },
      ]
})

watch(scenicAreaOptions, (options) => {
  if (!selectedArea.value && options[0]) {
    selectedArea.value = options[0].value
  }
}, { immediate: true })

const activeWindowLabel = computed(() => {
  const item = timeWindows.find(item => item.value === selectedWindow.value)
  return item?.label ?? '当日'
})

const baseSessions = computed(() => Number(overview.value.total_sessions ?? overview.value.totalSessions ?? 0))
const totalMessages = computed(() => Number(overview.value.total_messages ?? overview.value.totalMessages ?? 0))
const totalFeedback = computed(() => Number(overview.value.total_feedback ?? overview.value.totalFeedback ?? 0))
const averageRating = computed(() => Number(overview.value.avg_rating ?? overview.value.avgRating ?? 4.7))

const totalServiceCount = computed(() => {
  const multiplier: Record<TimeWindow, number> = {
    day: 128,
    week: 760,
    month: 3260,
  }

  return baseSessions.value * 12 + multiplier[selectedWindow.value]
})

const weatherWidgets = computed(() => [
  { label: '客流状态', value: totalServiceCount.value > 1000 ? '较高' : '平稳', hint: '结合当前时间窗口', icon: '●', tone: 'green' },
  { label: '适游指数', value: '良好', hint: '小雨，建议增加室内引导', icon: '●', tone: 'blue' },
])

const averageRounds = computed(() => {
  if (baseSessions.value <= 0) {
    return '0.0'
  }

  return (totalMessages.value / baseSessions.value).toFixed(1)
})

const environment = computed(() => {
  const now = new Date()
  const weekdays = ['星期日', '星期一', '星期二', '星期三', '星期四', '星期五', '星期六']

  return {
    date: now.toISOString().slice(0, 10),
    weekday: weekdays[now.getDay()],
    weather: '小雨',
    temperature: '23°C',
    precipitation: '降水概率 70%',
    icon: resolveWeatherIcon('小雨'),
  }
})

const trafficSeries = computed(() => {
  if (selectedWindow.value === 'day') {
    return [
      { label: '08:00', value: 86 },
      { label: '10:00', value: 168 },
      { label: '12:00', value: 226 },
      { label: '14:00', value: 298 },
      { label: '16:00', value: 342 },
      { label: '18:00', value: 280 },
      { label: '20:00', value: 192 },
    ]
  }

  if (selectedWindow.value === 'week') {
    return ['周一', '周二', '周三', '周四', '周五', '周六', '周日'].map((label, index) => ({
      label,
      value: [620, 690, 710, 760, 860, 1180, 1040][index] ?? 0,
    }))
  }

  return Array.from({ length: 30 }, (_, index) => ({
    label: String(index + 1),
    value: 360 + Math.round(Math.sin(index / 3) * 80) + index * 12,
  }))
})

const trafficMax = computed(() => Math.max(...trafficSeries.value.map(item => item.value), 1))
const trafficYAxis = computed(() => ({
  max: formatNumber(roundUp(trafficMax.value)),
  mid: formatNumber(Math.round(roundUp(trafficMax.value) / 2)),
}))
const trafficXAxisHint = computed(() => {
  if (selectedWindow.value === 'day') {
    return '横坐标：时间 / 纵坐标：人数'
  }

  if (selectedWindow.value === 'week') {
    return '横坐标：7 天 / 纵坐标：人数'
  }

  return '横坐标：1-30 日 / 纵坐标：人数'
})

const trafficPoints = computed(() => {
  const count = trafficSeries.value.length
  const denominator = Math.max(count - 1, 1)

  return trafficSeries.value.map((item, index) => ({
    ...item,
    left: (index / denominator) * 100,
    bottom: (item.value / trafficMax.value) * 78 + 10,
  }))
})

const trafficPolyline = computed(() => trafficPoints.value.map(point => `${point.left},${100 - point.bottom}`).join(' '))
const trafficAreaPath = computed(() => {
  const points = trafficPoints.value
  const first = points[0]
  const last = points[points.length - 1]

  if (!first || !last) {
    return ''
  }

  const line = points.map(point => `${point.left},${100 - point.bottom}`).join(' L ')
  return `M ${first.left},100 L ${line} L ${last.left},100 Z`
})

const chartFrame = {
  left: 70,
  right: 720,
  top: 34,
  bottom: 300,
}

const smallChartFrame = {
  left: 68,
  right: 640,
  top: 30,
  bottom: 220,
}

const trafficSvg = computed(() => {
  const max = roundUp(trafficMax.value)
  const points = mapLinePoints(trafficSeries.value, max, chartFrame)

  return {
    ...chartFrame,
    points,
    polyline: points.map(point => `${point.x},${point.y}`).join(' '),
    curvePath: buildSmoothPath(points),
    areaPath: buildAreaPath(points, chartFrame.bottom),
    yTicks: buildTicks(max, chartFrame),
  }
})

const rankedSpots = computed(() => {
  const source = scenicSpots.value.length > 0
    ? scenicSpots.value
    : [
        { id: 'fallback-1', name: '梵宫' },
        { id: 'fallback-2', name: '灵山大佛' },
        { id: 'fallback-3', name: '五智门' },
        { id: 'fallback-4', name: '拈花湾' },
      ]
  const selectedIndexOffset = selectedWindow.value === 'month' ? 600 : selectedWindow.value === 'week' ? 260 : 80
  const counts = source.map((item, index) => ({
    name: item.name,
    count: selectedIndexOffset + Math.max(0, source.length - index) * 42 + index * 13,
  })).sort((a, b) => b.count - a.count)
  const max = Math.max(...counts.map(item => item.count), 1)

  return counts.map(item => ({
    ...item,
    height: Math.max(12, Math.round((item.count / max) * 90)),
  }))
})

const spotMax = computed(() => Math.max(...rankedSpots.value.map(item => item.count), 1))
const spotYAxis = computed(() => ({
  max: formatNumber(roundUp(spotMax.value)),
  mid: formatNumber(Math.round(roundUp(spotMax.value) / 2)),
}))

const spotSvg = computed(() => {
  const max = roundUp(spotMax.value)

  return {
    ...chartFrame,
    yTicks: buildTicks(max, chartFrame),
    bars: mapVerticalBars(rankedSpots.value.slice(0, 6).map(item => ({
      label: item.name,
      value: item.count,
    })), max, chartFrame, 32).map((bar, index) => ({
      ...bar,
      color: heatColors[index] ?? heatColors[heatColors.length - 1],
    })),
  }
})

const hotTerms = computed(() => {
  const grouped = new Map<string, number>()

  for (const item of hotQuestions.value) {
    const question = item.normalized_question || item.question || ''
    const term = extractTerm(question)
    grouped.set(term, (grouped.get(term) ?? 0) + Number(item.ask_count ?? 1))
  }

  const fallbackTerms: Array<[string, number]> = [
    ['门票', 8],
    ['演出', 7],
    ['停车', 5],
    ['路线', 5],
    ['亲子', 4],
    ['夜游', 3],
    ['开放', 3],
    ['梵宫', 6],
  ]
  const source: Array<[string, number]> = grouped.size > 0
    ? Array.from(grouped.entries())
    : fallbackTerms

  return source
    .map(([term, count]) => ({
      term,
      count,
      size: Math.min(8, Math.max(1, count)),
      light: Math.min(90, 42 + count * 4),
    }))
    .sort((a, b) => b.count - a.count)
})

const heatColors = ['#15803d', '#16a34a', '#22c55e', '#4ade80', '#86efac', '#dcfce7']

const keywordSvg = computed(() => {
  const frame = {
    left: 96,
    right: 620,
    bottom: 232,
  }
  const items = hotTerms.value.slice(0, 5).map(item => ({
    term: item.term,
    count: item.count,
  }))
  const max = Math.max(...items.map(item => item.count), 1)
  const xTicks = [0, 25, 50, 75, 100].map((value) => ({
    label: String(value),
    x: frame.left + (value / 100) * (frame.right - frame.left),
  }))

  return {
    ...frame,
    xTicks,
    bars: items.map((item, index) => ({
      ...item,
      y: 34 + index * 38,
      width: Math.max(8, (item.count / max) * (frame.right - frame.left)),
      color: heatColors[index] ?? heatColors[heatColors.length - 1],
    })),
  }
})

const selectedTermQuestions = computed(() => {
  const term = String(selectedTerm.value || hotTerms.value[0]?.term || '')
  const fallbackQuestions: Record<string, { text: string, count: number }[]> = {
    门票: [
      { text: '门票能不能当天线上购买？', count: 26 },
      { text: '老人和儿童有没有优惠票？', count: 18 },
      { text: '演出票需要单独购买吗？', count: 12 },
    ],
    演出: [
      { text: '今天梵宫演出几点开始？', count: 21 },
      { text: '雨天演出会不会取消？', count: 14 },
      { text: '演出座位需要提前预约吗？', count: 9 },
    ],
    停车: [
      { text: '自驾停车场离入口远不远？', count: 17 },
      { text: '停车费怎么收费？', count: 12 },
    ],
    路线: [
      { text: '半日游推荐先去哪里？', count: 16 },
      { text: '带老人怎么走比较省力？', count: 11 },
    ],
  }

  const matched = hotQuestions.value
    .filter((item) => {
      const question = item.normalized_question || item.question || ''
      return question.includes(term) || extractTerm(question) === term
    })
    .map(item => ({
      text: item.normalized_question || item.question || '游客提问',
      count: Number(item.ask_count ?? 1),
    }))
    .slice(0, 8)

  return matched.length > 0
    ? matched
    : fallbackQuestions[term] ?? [
        { text: `${term}相关问题咨询量上升，建议补充 FAQ 说明。`, count: 8 },
        { text: `游客希望了解${term}的开放时间和推荐路线。`, count: 5 },
      ]
})

const sentimentColors: Record<string, string> = {
  positive: '#86efac',
  neutral: '#fde68a',
  negative: '#fca5a5',
}

const sentimentKeywords: Record<string, string[]> = {
  positive: ['开心', '顺畅', '满意', '舒服', '惊喜'],
  neutral: ['一般', '还行', '等待', '咨询', '了解'],
  negative: ['烦躁', '排队久', '找不到', '拥挤', '失望'],
}

const sentimentItems = computed(() => {
  const raw = data.value?.sentimentSummary ?? []
  const total = raw.reduce((sum, item) => sum + Number(item.total_count || 0), 0) || 1
  const labels: Record<string, string> = {
    positive: '正向',
    neutral: '中性',
    negative: '负向',
  }

  const fallback: Record<string, number> = {
    positive: 68,
    neutral: 24,
    negative: 8,
  }

  return ['positive', 'neutral', 'negative'].map((key) => {
    const count = Number(raw.find(item => item.sentiment === key)?.total_count ?? 0)
    const percent = raw.length > 0
      ? Math.round((count / total) * 100)
      : fallback[key] ?? 0

    return {
      key,
      label: labels[key] ?? key,
      count,
      percent,
      color: sentimentColors[key] ?? '#999',
    }
  })
})

const negativePercent = computed(() => sentimentItems.value.find(item => item.key === 'negative')?.percent ?? 0)

const satisfactionWeeks = computed(() => [
  { label: '第1周', value: 4.1 },
  { label: '第2周', value: 4.3 },
  { label: '第3周', value: 4.2 },
  { label: '第4周', value: averageRating.value },
].map(item => ({
  ...item,
  height: Math.max(18, Math.round((item.value / 5) * 92)),
})))

const satisfactionSvg = computed(() => ({
  ...smallChartFrame,
  yTicks: buildTicks(5, smallChartFrame),
  points: mapLinePoints(satisfactionWeeks.value.map(item => ({
    label: item.label,
    value: item.value,
  })), 5, smallChartFrame),
  curvePath: buildSmoothPath(mapLinePoints(satisfactionWeeks.value.map(item => ({
    label: item.label,
    value: item.value,
  })), 5, smallChartFrame)),
  areaPath: buildAreaPath(mapLinePoints(satisfactionWeeks.value.map(item => ({
    label: item.label,
    value: item.value,
  })), 5, smallChartFrame), smallChartFrame.bottom),
}))

const selectedSentimentLabel = computed(() => sentimentItems.value.find(item => item.key === selectedSentiment.value)?.label ?? '情绪')
const selectedSentimentKeywords = computed(() => sentimentKeywords[selectedSentiment.value] ?? [])

const emotionPieSlices = computed(() => {
  let start = -90

  return sentimentItems.value.map((item) => {
    const end = start + (item.percent / 100) * 360
    const path = describePieSlice(0, 0, 86, start, end)
    start = end

    return {
      key: item.key,
      color: item.color,
      path,
    }
  })
})

const operationAlerts = computed(() => [
  {
    title: `${hotTerms.value[0]?.term || '热点问题'}关注度较高`,
    copy: '建议检查对应 FAQ 与服务说明，减少重复咨询。',
    icon: '票',
    tone: 'good',
  },
  {
    title: `负向情绪占比 ${negativePercent.value}%`,
    copy: negativePercent.value > 10 ? '建议关注排队、拥挤、找路等高频负向关键词。' : '当前整体可控，继续观察趋势变化。',
    icon: '!',
    tone: 'warn',
  },
  {
    title: `${rankedSpots.value[0]?.name || '核心景点'}人数最高`,
    copy: '可结合现场人流安排路线分流和数字人主动提醒。',
    icon: '人',
    tone: 'info',
  },
])

watch(hotTerms, (terms) => {
  if (!selectedTerm.value && terms[0]) {
    selectedTerm.value = String(terms[0].term)
  }
}, { immediate: true })

function formatNumber(value: number) {
  return new Intl.NumberFormat('zh-CN').format(value)
}

function roundUp(value: number) {
  if (value <= 100) {
    return 100
  }

  const magnitude = 10 ** Math.max(1, Math.floor(Math.log10(value)) - 1)
  return Math.ceil(value / magnitude) * magnitude
}

function buildTicks(max: number, frame: { top: number, bottom: number }) {
  return [max, Math.round(max / 2), 0].map(value => ({
    label: formatNumber(value),
    y: frame.bottom - (value / max) * (frame.bottom - frame.top),
  }))
}

function mapLinePoints(
  items: Array<{ label: string, value: number }>,
  max: number,
  frame: { left: number, right: number, top: number, bottom: number },
) {
  const denominator = Math.max(items.length - 1, 1)

  return items.map((item, index) => ({
    ...item,
    x: frame.left + (index / denominator) * (frame.right - frame.left),
    y: frame.bottom - (item.value / max) * (frame.bottom - frame.top),
  }))
}

function buildSmoothPath(points: Array<{ x: number, y: number }>) {
  if (points.length === 0) {
    return ''
  }

  const firstPoint = points[0]
  if (!firstPoint) {
    return ''
  }

  if (points.length === 1) {
    return `M ${firstPoint.x},${firstPoint.y}`
  }

  return points.reduce((path, point, index) => {
    if (index === 0) {
      return `M ${point.x},${point.y}`
    }

    const previous = points[index - 1]
    if (!previous) {
      return path
    }
    const controlX = (previous.x + point.x) / 2
    return `${path} C ${controlX},${previous.y} ${controlX},${point.y} ${point.x},${point.y}`
  }, '')
}

function buildAreaPath(points: Array<{ x: number, y: number }>, bottom: number) {
  if (points.length === 0) {
    return ''
  }

  const first = points[0]
  const last = points[points.length - 1]
  if (!first || !last) {
    return ''
  }

  return `${buildSmoothPath(points)} L ${last.x},${bottom} L ${first.x},${bottom} Z`
}

function mapVerticalBars(
  items: Array<{ label: string, value: number }>,
  max: number,
  frame: { left: number, right: number, top: number, bottom: number },
  width: number,
) {
  const slot = (frame.right - frame.left) / Math.max(items.length, 1)

  return items.map((item, index) => {
    const center = frame.left + slot * index + slot / 2
    const height = Math.max(2, (item.value / max) * (frame.bottom - frame.top))

    return {
      name: item.label,
      label: item.label,
      value: item.value,
      count: formatNumber(item.value),
      x: center - width / 2,
      center,
      y: frame.bottom - height,
      width,
      height,
    }
  })
}

function polarToCartesian(centerX: number, centerY: number, radius: number, angleInDegrees: number) {
  const angleInRadians = (angleInDegrees - 90) * Math.PI / 180

  return {
    x: centerX + radius * Math.cos(angleInRadians),
    y: centerY + radius * Math.sin(angleInRadians),
  }
}

function describePieSlice(centerX: number, centerY: number, radius: number, startAngle: number, endAngle: number) {
  const start = polarToCartesian(centerX, centerY, radius, endAngle)
  const end = polarToCartesian(centerX, centerY, radius, startAngle)
  const largeArcFlag = endAngle - startAngle <= 180 ? '0' : '1'

  return [
    `M ${centerX} ${centerY}`,
    `L ${start.x} ${start.y}`,
    `A ${radius} ${radius} 0 ${largeArcFlag} 0 ${end.x} ${end.y}`,
    'Z',
  ].join(' ')
}

function extractTerm(question: string) {
  const candidates = ['梵宫', '灵山大佛', '五智门', '开放', '路线', '演出', '门票', '夜游', '停车', '亲子']
  const matched = candidates.find(item => question.includes(item))

  return matched ?? (question.replace(/[？?，,。.]/g, '').slice(0, 4) || '热点')
}

function resolveWeatherIcon(weather: string) {
  if (weather.includes('雨')) {
    return '🌧'
  }

  if (weather.includes('晴')) {
    return '☀'
  }

  if (weather.includes('云') || weather.includes('阴')) {
    return '☁'
  }

  return '◎'
}

function openHotTerm(term: string) {
  selectedTerm.value = term
  hotTermDialog.value = term
}
</script>

<style scoped>
.overview-page {
  --ink: #1f2933;
  --muted: #8a96a3;
  --line: #e6eaee;
  --primary: #14b8a6;
  --primary-dark: #0f766e;
  --primary-soft: #e6fffb;
  --blue: #42a5f5;
  --green: #22c55e;
  --orange: #f59e0b;
  --bar-blue: #bbdefb;
  min-height: 100%;
  padding: 24px;
  background: #f6f8fa;
  color: var(--ink);
  font-family: "Microsoft YaHei", "PingFang SC", sans-serif;
}

.weather-row,
.overview-block,
.small-panel {
  border: 1px solid var(--line);
  border-radius: 16px;
  background: #fff;
  box-shadow: 0 10px 28px rgba(15, 23, 42, 0.05);
}

.weather-row {
  display: grid;
  grid-template-columns: 1.55fr repeat(2, minmax(180px, 0.75fr));
  gap: 14px;
  padding: 14px;
}

.weather-main,
.weather-widget {
  display: flex;
  min-height: 106px;
  align-items: center;
  justify-content: center;
  gap: 16px;
  border-radius: 14px;
  background: #fff;
}

.weather-main {
  justify-content: flex-start;
}

.weather-main i,
.weather-widget i {
  display: grid;
  width: 38px;
  height: 38px;
  place-items: center;
  border-radius: 999px;
  background: var(--primary-soft);
  color: var(--primary-dark);
  font-style: normal;
  font-weight: 800;
}

.weather-widget i.green {
  background: #eaf8ef;
  color: var(--green);
}

.weather-widget i.blue {
  background: #eaf4ff;
  color: var(--blue);
}

.weather-main div,
.weather-widget div {
  display: grid;
  gap: 7px;
}

.weather-main span,
.weather-widget span,
.weather-widget small,
.core-card small,
.chart-card header span,
.small-panel header span {
  color: var(--muted);
  font-size: 14px;
}

.weather-main strong {
  color: var(--ink);
  font-size: 28px;
}

.weather-widget strong {
  color: var(--ink);
  font-size: 24px;
}

.overview-block {
  margin-top: 18px;
  padding: 18px;
}

.filter-row {
  display: flex;
  justify-content: space-between;
  gap: 14px;
  align-items: center;
  margin-bottom: 18px;
}

.filter-row label {
  display: flex;
  gap: 12px;
  align-items: center;
  color: var(--ink);
  font-size: 14px;
  font-weight: 700;
}

.filter-row select {
  height: 40px;
  min-width: 188px;
  border: 1px solid var(--line);
  border-radius: 999px;
  padding: 0 36px 0 14px;
  background: #fff;
  color: var(--ink);
  outline: none;
}

.time-tabs {
  display: flex;
  gap: 4px;
  overflow: hidden;
  border-radius: 999px;
  padding: 4px;
  background: #f1f5f9;
}

.time-tabs button,
.core-card {
  cursor: pointer;
}

.time-tabs button {
  border: 0;
  border-radius: 999px;
  padding: 9px 20px;
  background: transparent;
  color: var(--muted);
  font-weight: 700;
  transition: transform 0.16s ease, background 0.16s ease;
}

.time-tabs button:hover {
  transform: scale(1.04);
}

.time-tabs button.active {
  background: var(--primary);
  color: #fff;
}

.core-panel {
  display: grid;
  grid-template-columns: minmax(0, 2.5fr) minmax(0, 7.5fr);
  gap: 18px;
}

.core-left {
  display: grid;
  align-content: start;
  grid-template-rows: repeat(2, 200px);
  gap: 12px;
}

.core-card {
  display: grid;
  gap: 6px;
  align-content: center;
  border: 1px solid var(--line);
  border-radius: 14px;
  min-height: 200px;
  padding: 16px 22px;
  background: #fff;
  color: var(--ink);
  text-align: left;
  box-shadow: 0 8px 18px rgba(15, 23, 42, 0.05);
  transition: transform 0.16s ease, box-shadow 0.16s ease, border-color 0.16s ease;
}

.core-card:hover {
  box-shadow: 0 12px 24px rgba(15, 23, 42, 0.09);
  transform: translateY(-2px);
}

.core-card.active {
  border-color: var(--primary);
}

.core-card span {
  color: var(--ink);
  font-size: 18px;
  font-weight: 800;
}

.core-card strong {
  font-size: 44px;
  letter-spacing: -0.04em;
}

.chart-card {
  min-height: 412px;
  border: 1px solid var(--line);
  border-radius: 14px;
  padding: 20px;
  background: #fff;
}

.chart-card header,
.small-panel header {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: center;
  margin-bottom: 18px;
}

.chart-card h2,
.small-panel h2 {
  margin: 0;
  color: var(--ink);
  font-size: 18px;
}

.two-column {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 18px;
  margin-top: 18px;
}

.small-panel {
  min-height: 274px;
  padding: 20px;
}

.small-panel header a {
  color: var(--primary-dark);
  font-size: 13px;
  font-weight: 700;
  text-decoration: none;
}

.chart-svg,
.keyword-chart {
  display: block;
  width: 100%;
  height: 366px;
}

.small-chart,
.keyword-chart {
  height: 260px;
}

.axis-line {
  stroke: #d5dce3;
  stroke-width: 1.2;
}

.grid-line {
  stroke: #eeeeee;
  stroke-width: 1;
}

.traffic-area {
  fill: url(#trafficAreaGradient);
}

.satisfaction-area {
  fill: url(#satisfactionAreaGradient);
}

.traffic-line {
  fill: none;
  stroke: var(--primary);
  stroke-linejoin: round;
  stroke-linecap: round;
  stroke-width: 2.5;
}

.traffic-dot {
  fill: var(--primary);
  stroke: none;
}

.traffic-dot:hover {
  r: 7;
}

.axis-text,
.axis-name,
.bar-value {
  fill: var(--muted);
  font-size: 14px;
  font-weight: 600;
}

.bar-value {
  fill: var(--ink);
  font-size: 16px;
}

.section-note,
.trend-note {
  fill: var(--ink);
  font-size: 16px;
  font-weight: 800;
}

.trend-note {
  fill: var(--primary-dark);
  font-size: 14px;
}

.y-label {
  text-anchor: end;
}

.x-label,
.bar-value {
  text-anchor: middle;
}

.axis-name {
  fill: var(--muted);
  font-size: 14px;
}

.bar-rect {
  transition: fill 0.16s ease;
}

.bar-rect:hover {
  opacity: 0.86;
}

.keyword-bar {
  cursor: pointer;
}

.keyword-label {
  text-anchor: end;
}

.keyword-value {
  text-anchor: start;
  font-weight: 800;
}

.chart-caption {
  margin: -8px 0 0;
  color: var(--muted);
  font-size: 13px;
  text-align: center;
}

.emotion-grid {
  display: grid;
  grid-template-columns: 220px 1fr;
  gap: 28px;
  align-items: center;
}

.pie-chart {
  width: 220px;
  height: 220px;
}

.pie-chart path {
  transition: transform 0.16s ease;
}

.pie-chart path:hover {
  transform: scale(1.03);
}

.emotion-list {
  display: grid;
  gap: 14px;
}

.emotion-list button {
  display: grid;
  grid-template-columns: 18px 70px 1fr;
  gap: 10px;
  align-items: center;
  border: 1px solid transparent;
  border-radius: 10px;
  padding: 8px 10px;
  background: #fff;
  color: var(--ink);
  font-size: 15px;
  text-align: left;
  cursor: pointer;
}

.emotion-list button.active {
  border-color: var(--line);
  background: #f8fafc;
}

.emotion-list i {
  display: block;
  width: 14px;
  height: 14px;
  border-radius: 3px;
}

.sentiment-keywords {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 18px;
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: 12px;
  background: #fff;
}

.sentiment-keywords strong {
  margin-right: 4px;
  color: var(--ink);
}

.sentiment-keywords span {
  border-radius: 999px;
  padding: 5px 10px;
  background: #f1f5f9;
  color: var(--ink);
  font-size: 13px;
}

.alert-list {
  display: grid;
  gap: 12px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.alert-list li {
  display: grid;
  grid-template-columns: 34px 1fr;
  gap: 4px 12px;
  align-items: start;
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 13px 14px;
  background: #fff;
}

.alert-list li:has(.warn) {
  border-color: #fed7aa;
}

.alert-list li:has(.good) {
  border-color: #bbf7d0;
}

.alert-list li:has(.info) {
  border-color: #bae6fd;
}

.alert-list i {
  grid-row: 1 / span 2;
  display: grid;
  width: 26px;
  height: 26px;
  place-items: center;
  border-radius: 999px;
  font-style: normal;
  font-size: 13px;
  font-weight: 800;
}

.alert-list i.good {
  background: #dcfce7;
  color: #15803d;
}

.alert-list i.warn {
  background: #ffedd5;
  color: #c2410c;
}

.alert-list i.info {
  background: #e0f2fe;
  color: #0369a1;
}

.alert-list strong {
  color: var(--primary-dark);
}

.alert-list p {
  grid-column: 2;
  margin: 6px 0 0;
  overflow: hidden;
  color: var(--muted);
  line-height: 1.6;
  text-overflow: ellipsis;
}

.dialog-mask {
  position: fixed;
  z-index: 30;
  inset: 0;
  display: grid;
  place-items: center;
  background: rgba(0, 0, 0, 0.28);
}

.hot-dialog {
  width: min(560px, calc(100vw - 32px));
  max-height: min(620px, calc(100vh - 48px));
  overflow: auto;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: #fff;
}

.hot-dialog header {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  border-bottom: 1px solid var(--line);
  padding: 18px 20px;
}

.hot-dialog h2 {
  margin: 0;
  font-size: 18px;
}

.hot-dialog button {
  border: 1px solid var(--line);
  border-radius: 999px;
  padding: 8px 14px;
  background: #fff;
  color: var(--ink);
  font-weight: 700;
  cursor: pointer;
}

.hot-dialog ol {
  display: grid;
  gap: 12px;
  margin: 0;
  padding: 18px 18px 22px 38px;
}

.hot-dialog li {
  line-height: 1.7;
}

.hot-dialog li strong {
  margin-left: 10px;
  color: var(--primary-dark);
}

@media (max-width: 1180px) {
  .weather-row,
  .core-panel,
  .two-column,
  .emotion-grid {
    grid-template-columns: 1fr;
  }

  .core-left {
    grid-template-rows: auto;
  }
}

@media (max-width: 720px) {
  .overview-page {
    padding: 14px;
  }

  .filter-row {
    display: grid;
  }

  .filter-row label {
    display: grid;
    align-items: stretch;
  }
}
</style>
