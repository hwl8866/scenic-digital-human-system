insert into public.scenic_spots (
  id,
  name,
  slug,
  short_description,
  full_description,
  history_content,
  culture_content,
  tags,
  latitude,
  longitude,
  recommended_duration_minutes,
  opening_hours,
  status
)
values
  (
    '11111111-1111-1111-1111-111111111111',
    '灵山大照壁',
    'lingshan-zhaobi',
    '景区入口处的标志性门户景观，是游客进入灵山胜境后的第一视觉地标。',
    '灵山大照壁位于景区入口，面朝太湖，背靠景区核心区域，是灵山胜境最具代表性的入口景观之一。照壁本身既承担迎宾与文化展示功能，也为游客开启整个佛教文化之旅。',
    '照壁所在区域是游客进入灵山胜境后的第一站，长期被视为景区空间叙事的序章，与后续中轴线景观形成完整的朝圣递进关系。',
    '赵朴初先生亲笔题写“灵山胜境”四字，背面的《小灵山》诗刻将无锡小灵山与印度灵鹫山相对照，奠定了整个景区的佛教文化基调。',
    array['入口地标','佛教文化','拍照打卡'],
    31.4231000,
    120.1012000,
    20,
    '08:00-17:00',
    'published'
  ),
  (
    '22222222-2222-2222-2222-222222222222',
    '五明桥',
    'wuming-bridge',
    '横跨香水海的五座石拱桥，是进入灵山胜境核心区域的必经节点。',
    '五明桥位于大照壁北侧，桥群连接入口区域与核心朝圣区，是灵山胜境中兼具通行功能与佛教象征意义的重要景观。',
    '作为景区中轴线的重要过渡空间，五明桥长期承载游客从入口走向朝圣主线的动线转换。',
    '五桥分别寓意佛教中的五种核心智慧，桥栏雕刻莲花、飞天等佛教图案，游客在行走之间即可感受“由凡入圣、启智入境”的文化表达。',
    array['中轴线','佛教智慧','步行体验'],
    31.4238000,
    120.1019000,
    25,
    '08:00-17:00',
    'published'
  ),
  (
    '33333333-3333-3333-3333-333333333333',
    '佛足坛',
    'fozu-altar',
    '位于景区中轴线之上的重要朝圣节点，以复刻佛祖足印为核心意象。',
    '佛足坛位于五明桥北侧、菩提大道起点，是灵山胜境最具宗教象征意义的景观节点之一。游客常在此驻足祈福，感受佛教圣迹的庄严。',
    '佛足坛所处位置与后方景观共同构成朝圣路径中的重要精神转换点，是灵山胜境宗教体验序列中的关键一环。',
    '佛足坛复刻佛祖释迦牟尼真身脚印，足心刻有千辐轮相、宝瓶鱼纹等吉祥图案，象征佛足所至、佛光普照，也承载了祈福与朝圣意味。',
    array['朝圣','祈福','佛教圣迹'],
    31.4244000,
    120.1023000,
    25,
    '08:00-17:00',
    'published'
  ),
  (
    '44444444-4444-4444-4444-444444444444',
    '五智门',
    'wuzhi-gate',
    '灵山胜境核心景区入口，是区分外围区域与朝圣核心区的重要标志。',
    '五智门位于佛足坛北侧，是游客正式进入核心景区的重要空间界标。门体气势恢宏，与灵山胜境中轴线景观形成庄严统一的仪式感。',
    '五智门长期被视为游客由外部游览区进入核心佛教文化场域的象征性入口，是灵山胜境中轴线叙事的重要转折节点。',
    '五门象征五方五佛，六柱寓意佛教“六度波罗蜜”，门柱与门楣上的佛教纹样强化了智慧、修行与庄严感，是佛教建筑语言与景区动线设计的结合点。',
    array['核心门户','佛教建筑','中轴线'],
    31.4250000,
    120.1028000,
    20,
    '08:00-17:00',
    'published'
  ),
  (
    '55555555-5555-5555-5555-555555555555',
    '灵山大佛',
    'lingshan-buddha',
    '灵山胜境最具代表性的核心景观，为世界著名的大型露天青铜释迦牟尼立像。',
    '灵山大佛是灵山胜境的地标性景观，也是整个景区空间与文化叙事的核心。游客可通过登云道逐级接近大佛，获得强烈的仪式感与景观震撼。',
    '灵山大佛于1997年落成开光，是现代灵山胜境建设中的标志性成果，象征着佛教文化在当代景区语境中的再表达。',
    '大佛右手施无畏印、左手施与愿印，传递除却痛苦与赐予安乐的佛教精神。216级登云道寓意烦恼尽除、愿望圆满，是极具象征性的体验路径。',
    array['地标景观','朝圣核心','登高观景'],
    31.4261000,
    120.1037000,
    45,
    '08:00-17:00',
    'published'
  )
on conflict (slug) do update
set
  name = excluded.name,
  short_description = excluded.short_description,
  full_description = excluded.full_description,
  history_content = excluded.history_content,
  culture_content = excluded.culture_content,
  tags = excluded.tags,
  latitude = excluded.latitude,
  longitude = excluded.longitude,
  recommended_duration_minutes = excluded.recommended_duration_minutes,
  opening_hours = excluded.opening_hours,
  status = excluded.status,
  updated_at = now();

insert into public.scenic_spot_assets (
  id,
  scenic_spot_id,
  asset_type,
  title,
  file_path,
  public_url,
  sort_order
)
values
  (
    '51111111-1111-1111-1111-111111111111',
    '11111111-1111-1111-1111-111111111111',
    'image',
    '灵山大照壁主视觉',
    'demo-images/lingshan-zhaobi.jpg',
    '/demo-images/lingshan-zhaobi.jpg',
    1
  ),
  (
    '52222222-2222-2222-2222-222222222222',
    '22222222-2222-2222-2222-222222222222',
    'image',
    '五明桥桥群视角',
    'demo-images/wuming-bridge.jpg',
    '/demo-images/wuming-bridge.jpg',
    1
  ),
  (
    '53333333-3333-3333-3333-333333333333',
    '33333333-3333-3333-3333-333333333333',
    'image',
    '佛足坛祈福节点',
    'demo-images/fozu-altar.jpg',
    '/demo-images/fozu-altar.jpg',
    1
  ),
  (
    '54444444-4444-4444-4444-444444444444',
    '44444444-4444-4444-4444-444444444444',
    'image',
    '五智门正立面',
    'demo-images/wuzhi-gate.jpg',
    '/demo-images/wuzhi-gate.jpg',
    1
  ),
  (
    '55555555-4444-4444-4444-444444444444',
    '55555555-5555-5555-5555-555555555555',
    'image',
    '灵山大佛远景',
    'demo-images/lingshan-buddha.jpg',
    '/demo-images/lingshan-buddha.jpg',
    1
  )
on conflict (id) do nothing;

insert into public.scenic_routes (
  id,
  name,
  slug,
  description,
  theme,
  suitable_for,
  estimated_duration_minutes,
  difficulty_level,
  is_active
)
values
  (
    '61111111-1111-1111-1111-111111111111',
    '朝圣文化主线',
    'pilgrimage-culture-route',
    '适合首次到访、希望完整体验灵山胜境佛教文化空间递进与朝圣仪式感的游客。',
    'culture',
    array['首次来访游客','佛教文化爱好者','讲解体验'],
    150,
    2,
    true
  ),
  (
    '62222222-2222-2222-2222-222222222222',
    '经典打卡精华线',
    'classic-landmark-route',
    '适合时间有限、希望快速覆盖灵山胜境核心地标与拍照点位的游客。',
    'landmark',
    array['短时游览','拍照打卡','家庭游客'],
    90,
    1,
    true
  )
on conflict (slug) do update
set
  name = excluded.name,
  description = excluded.description,
  theme = excluded.theme,
  suitable_for = excluded.suitable_for,
  estimated_duration_minutes = excluded.estimated_duration_minutes,
  difficulty_level = excluded.difficulty_level,
  is_active = excluded.is_active,
  updated_at = now();

insert into public.route_spots (
  id,
  route_id,
  scenic_spot_id,
  stop_order,
  stay_duration_minutes,
  narration_focus
)
values
  (
    '71111111-1111-1111-1111-111111111111',
    '61111111-1111-1111-1111-111111111111',
    '11111111-1111-1111-1111-111111111111',
    1,
    15,
    '从景区入口开始讲述灵山胜境整体定位与佛教文化序章'
  ),
  (
    '72222222-2222-2222-2222-222222222222',
    '61111111-1111-1111-1111-111111111111',
    '22222222-2222-2222-2222-222222222222',
    2,
    20,
    '讲解五明智慧与游客步行过程中对应的佛教象征'
  ),
  (
    '73333333-3333-3333-3333-333333333333',
    '61111111-1111-1111-1111-111111111111',
    '33333333-3333-3333-3333-333333333333',
    3,
    20,
    '讲解佛足坛的祈福意味与佛教圣迹体验'
  ),
  (
    '74444444-4444-4444-4444-444444444444',
    '61111111-1111-1111-1111-111111111111',
    '44444444-4444-4444-4444-444444444444',
    4,
    15,
    '讲解五智门的建筑象征与核心区入口意义'
  ),
  (
    '75555555-5555-5555-5555-555555555555',
    '61111111-1111-1111-1111-111111111111',
    '55555555-5555-5555-5555-555555555555',
    5,
    35,
    '围绕灵山大佛讲解五方五佛理念与现代灵山建设'
  ),
  (
    '76666666-6666-6666-6666-666666666666',
    '62222222-2222-2222-2222-222222222222',
    '11111111-1111-1111-1111-111111111111',
    1,
    10,
    '快速完成景区总体介绍与入口打卡'
  ),
  (
    '77777777-7777-7777-7777-777777777777',
    '62222222-2222-2222-2222-222222222222',
    '44444444-4444-4444-4444-444444444444',
    2,
    15,
    '在核心区入口位置完成建筑与中轴线说明'
  ),
  (
    '78888888-8888-8888-8888-888888888888',
    '62222222-2222-2222-2222-222222222222',
    '55555555-5555-5555-5555-555555555555',
    3,
    30,
    '聚焦灵山大佛拍照、登高与标志性讲解体验'
  )
on conflict (route_id, scenic_spot_id) do update
set
  stop_order = excluded.stop_order,
  stay_duration_minutes = excluded.stay_duration_minutes,
  narration_focus = excluded.narration_focus;

insert into public.digital_avatars (
  id,
  name,
  appearance_name,
  costume_name,
  style_prompt,
  avatar_image_url,
  is_default,
  is_active
)
values
  (
    '81111111-1111-1111-1111-111111111111',
    '灵汐',
    '亲切青年女性导游',
    '新中式佛文化讲解服',
    '亲切、平稳、具文化讲解能力，适合佛教文化景区导览',
    '/avatars/lingxi.png',
    true,
    true
  )
on conflict (id) do update
set
  name = excluded.name,
  appearance_name = excluded.appearance_name,
  costume_name = excluded.costume_name,
  style_prompt = excluded.style_prompt,
  avatar_image_url = excluded.avatar_image_url,
  is_default = excluded.is_default,
  is_active = excluded.is_active,
  updated_at = now();

insert into public.avatar_voice_profiles (
  id,
  avatar_id,
  provider,
  voice_name,
  language_code,
  speaking_style,
  speed,
  pitch,
  is_default
)
values
  (
    '91111111-1111-1111-1111-111111111111',
    '81111111-1111-1111-1111-111111111111',
    'edge-tts',
    'zh-CN-XiaoxiaoNeural',
    'zh-CN',
    'calm-cultural-guide',
    1.00,
    1.00,
    true
  )
on conflict (id) do update
set
  provider = excluded.provider,
  voice_name = excluded.voice_name,
  language_code = excluded.language_code,
  speaking_style = excluded.speaking_style,
  speed = excluded.speed,
  pitch = excluded.pitch,
  is_default = excluded.is_default,
  updated_at = now();

insert into public.knowledge_documents (
  id,
  title,
  source_type,
  file_path,
  content_type,
  summary,
  status
)
values
  (
    'a1111111-1111-1111-1111-111111111111',
    '灵山胜境 景点结构化数据集',
    'official-docx',
    'data/示范景区公开资料包/灵山胜境 景点结构化数据集.docx',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    '包含灵山胜境核心景点的位置、功能、文化内涵、详细介绍与开放信息。',
    'ready'
  ),
  (
    'a2222222-2222-2222-2222-222222222222',
    '灵山胜境：历史、文化、景点特色与个性化游览指南',
    'official-docx',
    'data/示范景区公开资料包/灵山胜境：历史、文化、景点特色与个性化游览指南.docx',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    '包含灵山胜境历史渊源、佛教文化、核心景点特色与个性化游览建议。',
    'ready'
  )
on conflict (id) do update
set
  title = excluded.title,
  source_type = excluded.source_type,
  file_path = excluded.file_path,
  content_type = excluded.content_type,
  summary = excluded.summary,
  status = excluded.status,
  updated_at = now();

insert into public.knowledge_chunks (
  id,
  document_id,
  scenic_spot_id,
  chunk_index,
  title,
  content,
  keywords,
  source_page
)
values
  (
    'b1111111-1111-1111-1111-111111111111',
    'a1111111-1111-1111-1111-111111111111',
    '11111111-1111-1111-1111-111111111111',
    1,
    '灵山大照壁讲解',
    '灵山大照壁位于景区入口处，是灵山胜境的第一道视觉屏障。赵朴初题写的“灵山胜境”与背面的《小灵山》诗刻，共同构成景区佛教文化序章。',
    array['灵山大照壁','入口景观','赵朴初'],
    1
  ),
  (
    'b2222222-2222-2222-2222-222222222222',
    'a1111111-1111-1111-1111-111111111111',
    '22222222-2222-2222-2222-222222222222',
    2,
    '五明桥讲解',
    '五明桥由五座石拱桥并列构成，寓意佛教中的五种智慧。游客跨桥前行的过程，也象征着从凡俗空间走向禅意圣境。',
    array['五明桥','五明智慧','佛教象征'],
    2
  ),
  (
    'b3333333-3333-3333-3333-333333333333',
    'a1111111-1111-1111-1111-111111111111',
    '33333333-3333-3333-3333-333333333333',
    3,
    '佛足坛讲解',
    '佛足坛复刻佛祖足印，足心包含多种吉祥图案，是灵山胜境的重要祈福节点。游客常在这里停留，寄托平安与圆满心愿。',
    array['佛足坛','祈福','佛足'],
    3
  ),
  (
    'b4444444-4444-4444-4444-444444444444',
    'a1111111-1111-1111-1111-111111111111',
    '44444444-4444-4444-4444-444444444444',
    4,
    '五智门讲解',
    '五智门是灵山胜境核心区入口。五门象征五方五佛，六柱寓意六度波罗蜜，是佛教建筑语言与景区空间叙事的重要结合点。',
    array['五智门','五方五佛','核心区入口'],
    4
  ),
  (
    'b5555555-5555-5555-5555-555555555555',
    'a2222222-2222-2222-2222-222222222222',
    '55555555-5555-5555-5555-555555555555',
    5,
    '灵山大佛讲解',
    '灵山大佛是灵山胜境最具代表性的核心景观。大佛右手施无畏印、左手施与愿印，216级登云道则寓意烦恼尽除、愿望圆满。',
    array['灵山大佛','登云道','无畏印'],
    5
  ),
  (
    'b6666666-6666-6666-6666-666666666666',
    'a2222222-2222-2222-2222-222222222222',
    null,
    6,
    '灵山胜境历史概览',
    '灵山胜境位于无锡马山，佛教文化渊源可追溯至唐代。现代景区建设自1994年启动，经历灵山大佛、九龙灌浴、灵山梵宫等阶段，逐步形成当代大型佛教文化景区。',
    array['灵山胜境','历史','佛教文化'],
    6
  )
on conflict (id) do update
set
  document_id = excluded.document_id,
  scenic_spot_id = excluded.scenic_spot_id,
  chunk_index = excluded.chunk_index,
  title = excluded.title,
  content = excluded.content,
  keywords = excluded.keywords,
  source_page = excluded.source_page;

insert into public.faq_items (
  id,
  question,
  answer,
  scenic_spot_id,
  tags,
  priority,
  is_active
)
values
  (
    'c1111111-1111-1111-1111-111111111111',
    '灵山胜境几点开放？',
    '当前首批资料中可统一按 08:00 至 17:00 作为白天游览时段参考，正式运营时间仍建议以后台配置或现场公告为准。',
    null,
    array['开放时间','基础服务'],
    10,
    true
  ),
  (
    'c2222222-2222-2222-2222-222222222222',
    '第一次来灵山胜境推荐走哪条路线？',
    '如果您希望完整体验灵山胜境的佛教文化与朝圣动线，推荐优先选择“朝圣文化主线”；如果时间有限，可以先体验“经典打卡精华线”。',
    null,
    array['路线推荐','首次来访'],
    9,
    true
  ),
  (
    'c3333333-3333-3333-3333-333333333333',
    '灵山大照壁有什么看点？',
    '灵山大照壁是景区入口处的重要文化地标，正面有赵朴初先生题写的“灵山胜境”，背面还有《小灵山》诗刻，适合拍照和了解景区文化序章。',
    '11111111-1111-1111-1111-111111111111',
    array['入口景观','文化讲解'],
    8,
    true
  ),
  (
    'c4444444-4444-4444-4444-444444444444',
    '五明桥为什么叫五明桥？',
    '五明桥对应佛教中的五明智慧，分别与语言、逻辑、哲学、医学和工艺相关，是游客从入口走向核心区途中非常有代表性的文化节点。',
    '22222222-2222-2222-2222-222222222222',
    array['五明桥','佛教智慧'],
    8,
    true
  ),
  (
    'c5555555-5555-5555-5555-555555555555',
    '佛足坛适合祈福吗？',
    '适合。佛足坛是灵山胜境的重要朝圣与祈福节点，很多游客会在这里停留，寄托平安、健康与圆满的心愿。',
    '33333333-3333-3333-3333-333333333333',
    array['祈福','朝圣'],
    7,
    true
  ),
  (
    'c6666666-6666-6666-6666-666666666666',
    '灵山大佛值得登上去看吗？',
    '值得。灵山大佛不仅是景区核心地标，登云道和抱佛脚体验也非常有代表性，适合完整感受灵山胜境的空间气势和佛教文化氛围。',
    '55555555-5555-5555-5555-555555555555',
    array['灵山大佛','打卡体验'],
    7,
    true
  )
on conflict (id) do update
set
  question = excluded.question,
  answer = excluded.answer,
  scenic_spot_id = excluded.scenic_spot_id,
  tags = excluded.tags,
  priority = excluded.priority,
  is_active = excluded.is_active,
  updated_at = now();
