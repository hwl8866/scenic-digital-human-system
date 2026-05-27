create table if not exists public.knowledge_documents (
  id uuid primary key default gen_random_uuid(),
  title text not null,
  source_type text not null default 'upload',
  file_path text,
  content_type text,
  summary text,
  status public.knowledge_status not null default 'uploaded',
  uploaded_by uuid references public.user_profiles(id),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.knowledge_chunks (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references public.knowledge_documents(id) on delete cascade,
  scenic_spot_id uuid references public.scenic_spots(id) on delete set null,
  chunk_index integer not null,
  title text,
  content text not null,
  keywords text[] not null default '{}',
  source_page integer,
  embedding vector(1536),
  created_at timestamptz not null default now(),
  unique (document_id, chunk_index)
);

create table if not exists public.faq_items (
  id uuid primary key default gen_random_uuid(),
  question text not null,
  answer text not null,
  scenic_spot_id uuid references public.scenic_spots(id) on delete set null,
  tags text[] not null default '{}',
  priority integer not null default 0,
  is_active boolean not null default true,
  created_by uuid references public.user_profiles(id),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists idx_knowledge_documents_status on public.knowledge_documents(status);
create index if not exists idx_knowledge_chunks_document_id on public.knowledge_chunks(document_id);
create index if not exists idx_knowledge_chunks_spot_id on public.knowledge_chunks(scenic_spot_id);
create index if not exists idx_faq_items_spot_id on public.faq_items(scenic_spot_id);

drop trigger if exists trg_knowledge_documents_updated_at on public.knowledge_documents;
create trigger trg_knowledge_documents_updated_at
before update on public.knowledge_documents
for each row execute procedure public.set_updated_at();

drop trigger if exists trg_faq_items_updated_at on public.faq_items;
create trigger trg_faq_items_updated_at
before update on public.faq_items
for each row execute procedure public.set_updated_at();
