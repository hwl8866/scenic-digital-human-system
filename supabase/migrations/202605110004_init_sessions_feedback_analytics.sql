create table if not exists public.guide_sessions (
  id uuid primary key default gen_random_uuid(),
  visitor_id uuid references public.user_profiles(id) on delete set null,
  current_route_id uuid references public.scenic_routes(id) on delete set null,
  current_scenic_spot_id uuid references public.scenic_spots(id) on delete set null,
  status public.session_status not null default 'active',
  interest_tags text[] not null default '{}',
  started_at timestamptz not null default now(),
  ended_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.guide_messages (
  id uuid primary key default gen_random_uuid(),
  session_id uuid not null references public.guide_sessions(id) on delete cascade,
  role public.message_role not null,
  content text not null,
  source_type text not null default 'text',
  cited_chunk_ids uuid[] not null default '{}',
  created_at timestamptz not null default now()
);

create table if not exists public.voice_interactions (
  id uuid primary key default gen_random_uuid(),
  session_id uuid not null references public.guide_sessions(id) on delete cascade,
  input_audio_path text,
  recognized_text text,
  output_audio_path text,
  output_text text,
  latency_ms integer,
  created_at timestamptz not null default now()
);

create table if not exists public.visitor_feedback (
  id uuid primary key default gen_random_uuid(),
  session_id uuid not null references public.guide_sessions(id) on delete cascade,
  visitor_id uuid references public.user_profiles(id) on delete set null,
  rating integer not null check (rating between 1 and 5),
  comment text,
  issue_tags text[] not null default '{}',
  created_at timestamptz not null default now()
);

create table if not exists public.sentiment_reports (
  id uuid primary key default gen_random_uuid(),
  session_id uuid not null references public.guide_sessions(id) on delete cascade,
  feedback_id uuid references public.visitor_feedback(id) on delete set null,
  sentiment public.sentiment_label not null,
  confidence numeric(4, 3),
  concern_topics text[] not null default '{}',
  service_suggestions text[] not null default '{}',
  raw_summary text,
  created_at timestamptz not null default now(),
  unique (session_id)
);

create index if not exists idx_guide_sessions_visitor_id on public.guide_sessions(visitor_id);
create index if not exists idx_guide_messages_session_id on public.guide_messages(session_id);
create index if not exists idx_voice_interactions_session_id on public.voice_interactions(session_id);
create index if not exists idx_visitor_feedback_session_id on public.visitor_feedback(session_id);
create index if not exists idx_sentiment_reports_session_id on public.sentiment_reports(session_id);

drop trigger if exists trg_guide_sessions_updated_at on public.guide_sessions;
create trigger trg_guide_sessions_updated_at
before update on public.guide_sessions
for each row execute procedure public.set_updated_at();

create or replace view public.analytics_daily_overview as
select
  date_trunc('day', gs.created_at) as stat_date,
  count(distinct gs.id) as total_sessions,
  count(gm.id) as total_messages,
  count(vf.id) as total_feedback,
  round(avg(vf.rating)::numeric, 2) as avg_rating
from public.guide_sessions gs
left join public.guide_messages gm on gm.session_id = gs.id
left join public.visitor_feedback vf on vf.session_id = gs.id
group by 1;

create or replace view public.analytics_hot_questions as
select
  lower(trim(content)) as normalized_question,
  count(*) as ask_count
from public.guide_messages
where role = 'user'
group by 1
having lower(trim(content)) <> ''
order by ask_count desc;

create or replace view public.analytics_sentiment_summary as
select
  sentiment,
  count(*) as total_count
from public.sentiment_reports
group by sentiment;
