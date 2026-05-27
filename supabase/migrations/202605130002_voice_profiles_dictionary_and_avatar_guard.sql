create table if not exists public.voice_profiles (
  id uuid primary key default gen_random_uuid(),
  voice_code text not null unique,
  name text not null,
  gender text not null,
  language text not null default 'zh-CN',
  provider text not null default 'system',
  provider_voice_id text,
  status text not null default 'active',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists idx_voice_profiles_status on public.voice_profiles(status);

drop trigger if exists trg_voice_profiles_updated_at on public.voice_profiles;
create trigger trg_voice_profiles_updated_at
before update on public.voice_profiles
for each row execute procedure public.set_updated_at();

insert into public.voice_profiles (
  voice_code,
  name,
  gender,
  language,
  provider,
  provider_voice_id,
  status
)
values
  ('voice_warm_female', '温暖女声', 'female', 'zh-CN', 'system', 'warm_female', 'active'),
  ('voice_steady_male', '沉稳男声', 'male', 'zh-CN', 'system', 'steady_male', 'active'),
  ('voice_default', '默认讲解声线', 'neutral', 'zh-CN', 'system', 'default', 'active')
on conflict (voice_code) do update
set
  name = excluded.name,
  gender = excluded.gender,
  language = excluded.language,
  provider = excluded.provider,
  provider_voice_id = excluded.provider_voice_id,
  status = excluded.status,
  updated_at = now();

update public.avatar_configs
set voice_id = 'voice_default'
where voice_id is null or btrim(voice_id) = '' or voice_id = 'default';

create index if not exists idx_avatar_configs_voice_id on public.avatar_configs(voice_id);

do $$
begin
  if not exists (
    select 1
    from pg_constraint
    where conname = 'avatar_configs_voice_id_fkey'
  ) then
    alter table public.avatar_configs
      add constraint avatar_configs_voice_id_fkey
      foreign key (voice_id) references public.voice_profiles(voice_code) on delete restrict;
  end if;
end $$;
