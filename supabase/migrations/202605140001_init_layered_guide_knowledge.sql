create table if not exists public.scenic_areas (
  id uuid primary key default gen_random_uuid(),
  code text not null unique,
  name text not null,
  theme text,
  description text,
  cover_image_url text,
  status text not null default 'active',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

drop trigger if exists trg_scenic_areas_updated_at on public.scenic_areas;
create trigger trg_scenic_areas_updated_at
before update on public.scenic_areas
for each row execute procedure public.set_updated_at();

alter table public.scenic_spots
  add column if not exists scenic_area_id uuid references public.scenic_areas(id) on delete set null,
  add column if not exists spot_code text,
  add column if not exists location text,
  add column if not exists structure_parameters text,
  add column if not exists core_function text,
  add column if not exists cultural_meaning text,
  add column if not exists detailed_description text,
  add column if not exists highlights text,
  add column if not exists performance_opening_info text,
  add column if not exists remarks text,
  add column if not exists source_document_id uuid references public.knowledge_documents(id) on delete set null,
  add column if not exists updated_by uuid references public.user_profiles(id) on delete set null,
  add column if not exists sort_order integer not null default 0;

create unique index if not exists uk_scenic_spots_area_code
on public.scenic_spots(scenic_area_id, spot_code)
where scenic_area_id is not null and spot_code is not null;

create unique index if not exists uk_scenic_spots_area_name
on public.scenic_spots(scenic_area_id, name)
where scenic_area_id is not null;

create index if not exists idx_scenic_spots_area_id on public.scenic_spots(scenic_area_id);
create index if not exists idx_scenic_spots_area_status on public.scenic_spots(scenic_area_id, status);
create index if not exists idx_scenic_spots_spot_code on public.scenic_spots(spot_code);

create table if not exists public.scenic_spot_aliases (
  id uuid primary key default gen_random_uuid(),
  scenic_spot_id uuid not null references public.scenic_spots(id) on delete cascade,
  alias_name text not null,
  alias_type text not null default 'short_name',
  status text not null default 'active',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists idx_scenic_spot_aliases_spot_id on public.scenic_spot_aliases(scenic_spot_id);
create index if not exists idx_scenic_spot_aliases_alias_name on public.scenic_spot_aliases(alias_name);

drop trigger if exists trg_scenic_spot_aliases_updated_at on public.scenic_spot_aliases;
create trigger trg_scenic_spot_aliases_updated_at
before update on public.scenic_spot_aliases
for each row execute procedure public.set_updated_at();

create table if not exists public.scenic_spot_edit_logs (
  id uuid primary key default gen_random_uuid(),
  scenic_spot_id uuid not null references public.scenic_spots(id) on delete cascade,
  operation_type text not null,
  before_json jsonb not null default '{}'::jsonb,
  after_json jsonb not null default '{}'::jsonb,
  operator_id uuid references public.user_profiles(id) on delete set null,
  operator_name text,
  created_at timestamptz not null default now()
);

create index if not exists idx_scenic_spot_edit_logs_spot_id on public.scenic_spot_edit_logs(scenic_spot_id);

alter table public.knowledge_documents
  add column if not exists scenic_area_id uuid references public.scenic_areas(id) on delete set null,
  add column if not exists file_name text,
  add column if not exists document_type text,
  add column if not exists review_status text not null default 'not_required',
  add column if not exists parse_error_message text,
  add column if not exists uploaded_by_name text;

create index if not exists idx_knowledge_documents_area_id on public.knowledge_documents(scenic_area_id);
create index if not exists idx_knowledge_documents_review_status on public.knowledge_documents(review_status);

create table if not exists public.knowledge_candidates (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references public.knowledge_documents(id) on delete cascade,
  scenic_area_id uuid references public.scenic_areas(id) on delete set null,
  scenic_spot_id uuid references public.scenic_spots(id) on delete set null,
  candidate_type text not null,
  category text,
  question text,
  answer text,
  summary text,
  source_excerpt text,
  llm_confidence numeric(5, 2),
  review_status text not null default 'pending',
  review_comment text,
  reviewed_by uuid references public.user_profiles(id) on delete set null,
  reviewed_by_name text,
  reviewed_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists idx_knowledge_candidates_document_id on public.knowledge_candidates(document_id);
create index if not exists idx_knowledge_candidates_area_id on public.knowledge_candidates(scenic_area_id);
create index if not exists idx_knowledge_candidates_spot_id on public.knowledge_candidates(scenic_spot_id);
create index if not exists idx_knowledge_candidates_review_status on public.knowledge_candidates(review_status);
create index if not exists idx_knowledge_candidates_candidate_type on public.knowledge_candidates(candidate_type);

drop trigger if exists trg_knowledge_candidates_updated_at on public.knowledge_candidates;
create trigger trg_knowledge_candidates_updated_at
before update on public.knowledge_candidates
for each row execute procedure public.set_updated_at();

create table if not exists public.knowledge_items (
  id uuid primary key default gen_random_uuid(),
  source_document_id uuid references public.knowledge_documents(id) on delete set null,
  source_candidate_id uuid references public.knowledge_candidates(id) on delete set null,
  scenic_area_id uuid references public.scenic_areas(id) on delete set null,
  scenic_spot_id uuid references public.scenic_spots(id) on delete set null,
  item_type text not null,
  category text,
  question text,
  answer text not null,
  keywords text[] not null default '{}',
  priority integer not null default 0,
  status text not null default 'draft',
  published_at timestamptz,
  published_by uuid references public.user_profiles(id) on delete set null,
  created_by uuid references public.user_profiles(id) on delete set null,
  updated_by uuid references public.user_profiles(id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists idx_knowledge_items_area_id on public.knowledge_items(scenic_area_id);
create index if not exists idx_knowledge_items_spot_id on public.knowledge_items(scenic_spot_id);
create index if not exists idx_knowledge_items_status on public.knowledge_items(status);
create index if not exists idx_knowledge_items_item_type on public.knowledge_items(item_type);
create index if not exists idx_knowledge_items_area_status on public.knowledge_items(scenic_area_id, status);

drop trigger if exists trg_knowledge_items_updated_at on public.knowledge_items;
create trigger trg_knowledge_items_updated_at
before update on public.knowledge_items
for each row execute procedure public.set_updated_at();

create table if not exists public.knowledge_item_chunks (
  id uuid primary key default gen_random_uuid(),
  knowledge_item_id uuid not null references public.knowledge_items(id) on delete cascade,
  scenic_area_id uuid references public.scenic_areas(id) on delete set null,
  scenic_spot_id uuid references public.scenic_spots(id) on delete set null,
  chunk_text text not null,
  chunk_order integer not null default 0,
  embedding_provider text,
  embedding_model text,
  embedding_ref text,
  created_at timestamptz not null default now(),
  unique (knowledge_item_id, chunk_order)
);

create index if not exists idx_knowledge_item_chunks_item_id on public.knowledge_item_chunks(knowledge_item_id);
create index if not exists idx_knowledge_item_chunks_area_id on public.knowledge_item_chunks(scenic_area_id);
create index if not exists idx_knowledge_item_chunks_spot_id on public.knowledge_item_chunks(scenic_spot_id);

create table if not exists public.service_info_items (
  id uuid primary key default gen_random_uuid(),
  scenic_area_id uuid not null references public.scenic_areas(id) on delete cascade,
  service_type text not null,
  title text not null,
  content text not null,
  effective_start_at timestamptz,
  effective_end_at timestamptz,
  priority integer not null default 0,
  status text not null default 'draft',
  created_by uuid references public.user_profiles(id) on delete set null,
  updated_by uuid references public.user_profiles(id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists idx_service_info_items_area_id on public.service_info_items(scenic_area_id);
create index if not exists idx_service_info_items_type on public.service_info_items(service_type);
create index if not exists idx_service_info_items_area_status on public.service_info_items(scenic_area_id, status);

drop trigger if exists trg_service_info_items_updated_at on public.service_info_items;
create trigger trg_service_info_items_updated_at
before update on public.service_info_items
for each row execute procedure public.set_updated_at();

alter table public.guide_messages
  add column if not exists recognized_text text,
  add column if not exists route_type text,
  add column if not exists answer_source_type text,
  add column if not exists response_language text,
  add column if not exists scenic_area_id uuid references public.scenic_areas(id) on delete set null,
  add column if not exists scenic_spot_id uuid references public.scenic_spots(id) on delete set null,
  add column if not exists knowledge_item_ids uuid[] not null default '{}',
  add column if not exists structured_field_names text[] not null default '{}',
  add column if not exists fallback_reason text,
  add column if not exists latency_ms integer;

create index if not exists idx_guide_messages_route_type on public.guide_messages(route_type);
create index if not exists idx_guide_messages_area_id on public.guide_messages(scenic_area_id);
create index if not exists idx_guide_messages_spot_id on public.guide_messages(scenic_spot_id);
