create table if not exists public.scenic_spots (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  slug text unique,
  short_description text,
  full_description text,
  history_content text,
  culture_content text,
  tags text[] not null default '{}',
  latitude numeric(10, 7),
  longitude numeric(10, 7),
  recommended_duration_minutes integer,
  opening_hours text,
  status text not null default 'draft',
  created_by uuid references public.user_profiles(id),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.scenic_spot_assets (
  id uuid primary key default gen_random_uuid(),
  scenic_spot_id uuid not null references public.scenic_spots(id) on delete cascade,
  asset_type public.asset_type not null,
  title text,
  file_path text not null,
  public_url text,
  sort_order integer not null default 0,
  created_at timestamptz not null default now()
);

create table if not exists public.scenic_routes (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  slug text unique,
  description text,
  theme text,
  suitable_for text[] not null default '{}',
  estimated_duration_minutes integer,
  difficulty_level integer not null default 1,
  is_active boolean not null default true,
  created_by uuid references public.user_profiles(id),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.route_spots (
  id uuid primary key default gen_random_uuid(),
  route_id uuid not null references public.scenic_routes(id) on delete cascade,
  scenic_spot_id uuid not null references public.scenic_spots(id) on delete cascade,
  stop_order integer not null,
  stay_duration_minutes integer,
  narration_focus text,
  created_at timestamptz not null default now(),
  unique (route_id, scenic_spot_id),
  unique (route_id, stop_order)
);

create table if not exists public.digital_avatars (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  appearance_name text,
  costume_name text,
  style_prompt text,
  avatar_image_url text,
  is_default boolean not null default false,
  is_active boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.avatar_voice_profiles (
  id uuid primary key default gen_random_uuid(),
  avatar_id uuid not null references public.digital_avatars(id) on delete cascade,
  provider text not null,
  voice_name text not null,
  language_code text not null default 'zh-CN',
  speaking_style text,
  speed numeric(4, 2) not null default 1.00,
  pitch numeric(4, 2) not null default 1.00,
  is_default boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists idx_scenic_spots_slug on public.scenic_spots(slug);
create index if not exists idx_scenic_routes_slug on public.scenic_routes(slug);
create index if not exists idx_route_spots_route_id on public.route_spots(route_id);
create index if not exists idx_spot_assets_spot_id on public.scenic_spot_assets(scenic_spot_id);

drop trigger if exists trg_scenic_spots_updated_at on public.scenic_spots;
create trigger trg_scenic_spots_updated_at
before update on public.scenic_spots
for each row execute procedure public.set_updated_at();

drop trigger if exists trg_scenic_routes_updated_at on public.scenic_routes;
create trigger trg_scenic_routes_updated_at
before update on public.scenic_routes
for each row execute procedure public.set_updated_at();

drop trigger if exists trg_digital_avatars_updated_at on public.digital_avatars;
create trigger trg_digital_avatars_updated_at
before update on public.digital_avatars
for each row execute procedure public.set_updated_at();

drop trigger if exists trg_avatar_voice_profiles_updated_at on public.avatar_voice_profiles;
create trigger trg_avatar_voice_profiles_updated_at
before update on public.avatar_voice_profiles
for each row execute procedure public.set_updated_at();
