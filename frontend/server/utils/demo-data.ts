export interface DemoScenicArea {
  id: string
  name: string
  theme: string
  cover_image_url: string
}

export interface DemoScenicSpot {
  id: string
  scenic_area_id: string
  name: string
  slug: string
  short_description: string
  tags: string[]
  recommended_duration_minutes: number
  opening_hours: string
  hero_image_url?: string
  cultural_highlights?: string[]
  play_highlights?: string[]
  status?: string
}

export interface DemoRoute {
  id: string
  scenic_area_id: string
  name: string
  slug: string
  description: string
  theme: string
  suitable_for: string[]
  estimated_duration_minutes: number
  nodes: Array<{
    title: string
    description: string
    duration_minutes?: number
    tips?: string[]
  }>
  difficulty_level?: number
  is_active?: boolean
}

export interface DemoFaq {
  id: string
  scenic_area_id?: string
  scenic_spot_id?: string | null
  question: string
  answer: string
  priority: number
}

export interface DemoAvatarAssetPackage {
  id: string
  package_id: string
  avatar_key: string
  profile_key: string
  name: string
  gender: 'female' | 'male'
  label: string
  appearance_name: string
  costume_name: string
  hair_style: string
  costume_style: string
  voice_id: string
  voice_name: string
  preview_image_url: string
  stage_image_url: string
  assets: {
    idle: {
      kind: 'image'
      url: string
    }
    listening: {
      kind: 'image'
      url: string
    }
    speaking: {
      kind: 'image'
      url: string
    }
    greeting: {
      kind: 'image'
      url: string
    }
  }
}

export interface DemoKnowledgeDocument {
  id: string
  title: string
  source_type: string
  summary: string
  status: string
}

export interface DemoKnowledgeChunk {
  id: string
  document_id: string
  scenic_spot_id: string | null
  title: string
  content: string
  keywords: string[]
}

export interface DemoServiceItem {
  scenic_area_id: string
  service_type: 'ticket' | 'opening' | 'performance' | 'transport' | 'general'
  title: string
  rows: Array<{
    label: string
    value: string
    extra?: string
  }>
}

export const demoScenicAreas: DemoScenicArea[] = [
  {
    id: 'lingshan',
    name: '灵山胜境',
    theme: 'buddhist-solemn',
    cover_image_url: 'https://images.unsplash.com/photo-1528127269322-539801943592?auto=format&fit=crop&w=1200&q=80',
  },
  {
    id: 'nianhuawan',
    name: '拈花湾禅意小镇',
    theme: 'zen-leisure',
    cover_image_url: 'https://images.unsplash.com/photo-1506744038136-46273834b3fb?auto=format&fit=crop&w=1200&q=80',
  },
]

export const demoScenicSpots: DemoScenicSpot[] = [
  {
    id: '11111111-1111-1111-1111-111111111111',
    scenic_area_id: 'lingshan',
    name: '灵山大照壁',
    slug: 'lingshan-zhaobi',
    short_description: '景区入口的重要视觉地标，也是游客进入灵山胜境后的第一处文化序章。',
    tags: ['入口地标', '佛教文化', '拍照打卡'],
    recommended_duration_minutes: 20,
    opening_hours: '08:00-17:00',
    hero_image_url: 'https://images.unsplash.com/photo-1518005020951-eccb494ad742?auto=format&fit=crop&w=1200&q=80',
    cultural_highlights: ['入口迎客象征', '佛教文化序章'],
    play_highlights: ['适合拍照留影', '适合快速进入景区氛围'],
  },
  {
    id: '22222222-2222-2222-2222-222222222222',
    scenic_area_id: 'lingshan',
    name: '五明桥',
    slug: 'wuming-bridge',
    short_description: '横跨香水海的桥梁景观，是通往核心区域的重要过渡节点。',
    tags: ['中轴线', '佛教智慧', '步行体验'],
    recommended_duration_minutes: 25,
    opening_hours: '08:00-17:00',
    hero_image_url: 'https://images.unsplash.com/photo-1493246507139-91e8fad9978e?auto=format&fit=crop&w=1200&q=80',
    cultural_highlights: ['五明智慧象征', '空间过渡节点'],
    play_highlights: ['适合步行体验', '适合中轴线讲解'],
  },
  {
    id: '33333333-3333-3333-3333-333333333333',
    scenic_area_id: 'lingshan',
    name: '佛足坛',
    slug: 'fozu-altar',
    short_description: '灵山胜境中轴线上的重要朝圣节点，以佛足印意象为核心。',
    tags: ['朝圣', '祈福', '佛教圣迹'],
    recommended_duration_minutes: 25,
    opening_hours: '08:00-17:00',
    hero_image_url: 'https://images.unsplash.com/photo-1524492412937-b28074a5d7da?auto=format&fit=crop&w=1200&q=80',
    cultural_highlights: ['佛足印象征', '朝圣礼敬'],
    play_highlights: ['适合祈福停留', '适合讲解佛教礼仪'],
  },
  {
    id: '44444444-4444-4444-4444-444444444444',
    scenic_area_id: 'lingshan',
    name: '五智门',
    slug: 'wuzhi-gate',
    short_description: '灵山胜境核心景区的重要门户，是进入朝圣核心区的标志性节点。',
    tags: ['核心门户', '佛教建筑', '中轴线'],
    recommended_duration_minutes: 20,
    opening_hours: '08:00-17:00',
    hero_image_url: 'https://images.unsplash.com/photo-1548013146-72479768bada?auto=format&fit=crop&w=1200&q=80',
    cultural_highlights: ['五方五佛象征', '六度波罗蜜寓意'],
    play_highlights: ['适合拍照与礼佛', '适合中轴线讲解'],
  },
  {
    id: '55555555-5555-5555-5555-555555555555',
    scenic_area_id: 'lingshan',
    name: '灵山大佛',
    slug: 'lingshan-buddha',
    short_description: '灵山胜境最具代表性的核心景观，是世界著名的大型露天青铜释迦牟尼立像。',
    tags: ['地标景观', '朝圣核心', '登高观景'],
    recommended_duration_minutes: 45,
    opening_hours: '08:00-17:00',
    hero_image_url: 'https://images.unsplash.com/photo-1473448912268-2022ce9509d8?auto=format&fit=crop&w=1200&q=80',
    cultural_highlights: ['无畏印', '与愿印', '佛教慈悲精神'],
    play_highlights: ['适合登高观景', '适合核心讲解和打卡'],
  },
  {
    id: '66666666-6666-6666-6666-666666666666',
    scenic_area_id: 'nianhuawan',
    name: '拈花塔',
    slug: 'nianhua-tower',
    short_description: '拈花湾禅意小镇的核心地标之一，适合夜景观赏和禅意拍照。',
    tags: ['夜游', '禅意地标', '拍照打卡'],
    recommended_duration_minutes: 30,
    opening_hours: '全天开放',
    hero_image_url: 'https://images.unsplash.com/photo-1500530855697-b586d89ba3ee?auto=format&fit=crop&w=1200&q=80',
    cultural_highlights: ['禅意象征', '夜景核心'],
    play_highlights: ['适合夜游', '适合拍照与慢游'],
  },
]

export const demoRoutes: DemoRoute[] = [
  {
    id: '61111111-1111-1111-1111-111111111111',
    scenic_area_id: 'lingshan',
    name: '历史文化爱好者路线',
    slug: 'history-culture-route',
    description: '适合第一次到访、希望系统了解灵山佛教文化与中轴线空间秩序的游客。',
    theme: 'culture',
    suitable_for: ['首次到访', '历史文化爱好者', '讲解体验'],
    estimated_duration_minutes: 360,
    nodes: [
      { title: '景区南门入园', description: '从整体空间序列开始建立游览节奏。', duration_minutes: 15 },
      { title: '灵山大照壁', description: '了解景区文化序章。', duration_minutes: 20 },
      { title: '五智门', description: '理解中轴线与佛教建筑象征。', duration_minutes: 20 },
      { title: '佛足坛', description: '体验朝圣礼敬与祈福。', duration_minutes: 25 },
      { title: '灵山大佛', description: '进入核心讲解与观景时段。', duration_minutes: 45 },
    ],
  },
  {
    id: '62222222-2222-2222-2222-222222222222',
    scenic_area_id: 'lingshan',
    name: '亲子家庭 4 小时轻松游',
    slug: 'family-relaxed-route',
    description: '适合时间有限、希望兼顾代表性景点与轻松节奏的亲子游客。',
    theme: 'family',
    suitable_for: ['亲子家庭', '轻松游览', '打卡体验'],
    estimated_duration_minutes: 240,
    nodes: [
      { title: '灵山大照壁', description: '快速进入景区氛围。', duration_minutes: 15 },
      { title: '五明桥', description: '适合边走边讲解。', duration_minutes: 20 },
      { title: '五智门', description: '适合拍照和短讲解。', duration_minutes: 20 },
      { title: '灵山大佛', description: '完成核心打卡。', duration_minutes: 40 },
    ],
  },
  {
    id: '63333333-3333-3333-3333-333333333333',
    scenic_area_id: 'nianhuawan',
    name: '禅意夜游路线',
    slug: 'zen-night-route',
    description: '适合夜游、慢逛和拍照体验，突出拈花湾的禅意休闲氛围。',
    theme: 'night',
    suitable_for: ['夜游游客', '拍照打卡', '慢节奏体验'],
    estimated_duration_minutes: 180,
    nodes: [
      { title: '小镇主街', description: '从整体氛围进入夜游节奏。', duration_minutes: 30 },
      { title: '拈花塔', description: '观看灯光和夜景。', duration_minutes: 30, tips: ['建议傍晚后停留'] },
      { title: '禅意水街', description: '适合散步与拍照。', duration_minutes: 40 },
    ],
  },
]

export const demoFaqs: DemoFaq[] = [
  {
    id: 'c1111111-1111-1111-1111-111111111111',
    scenic_area_id: 'lingshan',
    question: '灵山胜境主要景点通常在什么时间开放？',
    answer: '当前资料中可优先按白天游览时段参考，核心开放信息建议以后台配置或景区公告为准。',
    priority: 10,
  },
  {
    id: 'c2222222-2222-2222-2222-222222222222',
    scenic_area_id: 'lingshan',
    question: '第一次来灵山胜境推荐走哪条路线？',
    answer: '如果希望完整体验灵山佛教文化与朝圣动线，推荐优先选择历史文化爱好者路线。',
    priority: 9,
  },
  {
    id: 'c3333333-3333-3333-3333-333333333333',
    scenic_area_id: 'lingshan',
    scenic_spot_id: '44444444-4444-4444-4444-444444444444',
    question: '五智门有什么看点？',
    answer: '五智门是灵山胜境核心景区的重要门户，建筑象征意味浓厚，也很适合拍照和做中轴线讲解。',
    priority: 9,
  },
  {
    id: 'c4444444-4444-4444-4444-444444444444',
    scenic_area_id: 'lingshan',
    scenic_spot_id: '55555555-5555-5555-5555-555555555555',
    question: '灵山大佛值得登上去看吗？',
    answer: '值得。灵山大佛是景区核心地标，登高体验和观景视野都非常有代表性。',
    priority: 8,
  },
  {
    id: 'c5555555-5555-5555-5555-555555555555',
    scenic_area_id: 'nianhuawan',
    question: '拈花湾适合白天去还是夜游？',
    answer: '如果更看重氛围和灯光体验，夜游更有特色；如果更喜欢慢节奏散步，白天和傍晚也很适合。',
    priority: 8,
  },
]

export const demoAvatarPackages: DemoAvatarAssetPackage[] = [
  {
    id: '81111111-1111-1111-1111-111111111111',
    package_id: 'avatar_female_bun_zen_v1',
    avatar_key: 'female_guide',
    profile_key: 'female_bun_zen',
    name: '灵汐',
    gender: 'female',
    label: '女导游',
    appearance_name: '亲切青年女性导游',
    costume_name: '新中式佛文化讲解服',
    hair_style: 'bun',
    costume_style: 'zen',
    voice_id: 'voice_warm_female',
    voice_name: '温柔讲解女声',
    preview_image_url: '/avatars/lingxi-placeholder.svg',
    stage_image_url: '/avatars/lingxi-placeholder.svg',
    assets: {
      idle: { kind: 'image', url: '/avatars/lingxi-placeholder.svg' },
      listening: { kind: 'image', url: '/avatars/lingxi-placeholder.svg' },
      speaking: { kind: 'image', url: '/avatars/lingxi-placeholder.svg' },
      greeting: { kind: 'image', url: '/avatars/lingxi-placeholder.svg' },
    },
  },
  {
    id: '82222222-2222-2222-2222-222222222222',
    package_id: 'avatar_male_short_buddhist_v1',
    avatar_key: 'male_guide',
    profile_key: 'male_short_buddhist',
    name: '行远',
    gender: 'male',
    label: '男导游',
    appearance_name: '沉稳青年男性导游',
    costume_name: '禅风景区讲解服',
    hair_style: 'short',
    costume_style: 'buddhist',
    voice_id: 'voice_steady_male',
    voice_name: '沉稳讲解男声',
    preview_image_url: '/avatars/lingxi-placeholder.svg',
    stage_image_url: '/avatars/lingxi-placeholder.svg',
    assets: {
      idle: { kind: 'image', url: '/avatars/lingxi-placeholder.svg' },
      listening: { kind: 'image', url: '/avatars/lingxi-placeholder.svg' },
      speaking: { kind: 'image', url: '/avatars/lingxi-placeholder.svg' },
      greeting: { kind: 'image', url: '/avatars/lingxi-placeholder.svg' },
    },
  },
]

export const demoAvatar: DemoAvatarAssetPackage = demoAvatarPackages[0]

export const demoKnowledgeDocuments: DemoKnowledgeDocument[] = [
  {
    id: 'a1111111-1111-1111-1111-111111111111',
    title: '灵山胜境景点结构化资料',
    source_type: 'official-docx',
    summary: '包含灵山胜境核心景点的位置、文化内涵、游玩亮点和开放信息。',
    status: 'ready',
  },
  {
    id: 'a2222222-2222-2222-2222-222222222222',
    title: '灵山胜境历史、文化与个性化游览指南',
    source_type: 'official-docx',
    summary: '包含历史渊源、核心文化内涵、特色景点和个性化路线建议。',
    status: 'ready',
  },
]

export const demoKnowledgeChunks: DemoKnowledgeChunk[] = [
  {
    id: 'b1111111-1111-1111-1111-111111111111',
    document_id: 'a1111111-1111-1111-1111-111111111111',
    scenic_spot_id: '11111111-1111-1111-1111-111111111111',
    title: '灵山大照壁概览',
    content: '灵山大照壁位于景区入口处，是游客进入灵山胜境后的第一处重要文化界面。',
    keywords: ['灵山大照壁', '入口景观', '文化序章'],
  },
  {
    id: 'b2222222-2222-2222-2222-222222222222',
    document_id: 'a1111111-1111-1111-1111-111111111111',
    scenic_spot_id: '44444444-4444-4444-4444-444444444444',
    title: '五智门文化内涵',
    content: '五智门既是重要门户，也承载五方五佛与六度波罗蜜等佛教建筑象征。',
    keywords: ['五智门', '五方五佛', '六度波罗蜜'],
  },
  {
    id: 'b3333333-3333-3333-3333-333333333333',
    document_id: 'a1111111-1111-1111-1111-111111111111',
    scenic_spot_id: '33333333-3333-3333-3333-333333333333',
    title: '佛足坛讲解',
    content: '佛足坛是灵山胜境的重要朝圣节点，适合讲解礼敬、祈福与佛教象征。',
    keywords: ['佛足坛', '朝圣', '礼敬'],
  },
  {
    id: 'b4444444-4444-4444-4444-444444444444',
    document_id: 'a2222222-2222-2222-2222-222222222222',
    scenic_spot_id: '55555555-5555-5555-5555-555555555555',
    title: '灵山大佛讲解',
    content: '灵山大佛是灵山胜境最具代表性的核心景观，佛像手印和登临体验都具有鲜明讲解价值。',
    keywords: ['灵山大佛', '无畏印', '与愿印'],
  },
]

export const demoServiceItems: DemoServiceItem[] = [
  {
    scenic_area_id: 'lingshan',
    service_type: 'ticket',
    title: '票务信息',
    rows: [
      { label: '成人票', value: '210 元' },
      { label: '半价票', value: '105 元', extra: '以景区当日政策为准' },
    ],
  },
  {
    scenic_area_id: 'lingshan',
    service_type: 'opening',
    title: '开放信息',
    rows: [
      { label: '白天游览时段', value: '08:00-17:00' },
      { label: '说明', value: '正式安排以景区公告为准' },
    ],
  },
  {
    scenic_area_id: 'lingshan',
    service_type: 'performance',
    title: '演艺时刻表',
    rows: [
      { label: '吉祥颂', value: '10:35 / 11:30 / 14:00 / 16:00' },
    ],
  },
  {
    scenic_area_id: 'nianhuawan',
    service_type: 'general',
    title: '游览贴士',
    rows: [
      { label: '推荐时段', value: '傍晚至夜间', extra: '更适合夜景和氛围体验' },
      { label: '游览节奏', value: '慢逛为主' },
    ],
  },
]

export const demoStats = {
  totalScenicAreas: demoScenicAreas.length,
  totalScenicSpots: demoScenicSpots.length,
  totalRoutes: demoRoutes.length,
  totalFaqs: demoFaqs.length,
  totalSessions: 18,
  totalMessages: 126,
  totalFeedback: 12,
  avgRating: 4.7,
}
