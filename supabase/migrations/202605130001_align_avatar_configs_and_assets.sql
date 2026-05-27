create table if not exists public.avatar_assets (
  id uuid primary key default gen_random_uuid(),
  asset_code text not null unique,
  gender text not null,
  hair_style text not null,
  costume_style text not null,
  preview_image_url text,
  idle_asset_url text,
  listening_asset_url text,
  speaking_asset_url text,
  greeting_asset_url text,
  lip_sync_mode text not null default 'viseme',
  status text not null default 'active',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.avatar_configs (
  id uuid primary key default gen_random_uuid(),
  scenic_area_id text,
  name text not null,
  gender text not null,
  avatar_asset_id uuid not null,
  hair_style text,
  costume_style text,
  voice_id text,
  appearance_name text,
  costume_name text,
  avatar_image_url text,
  is_active boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint avatar_configs_avatar_asset_id_fkey
    foreign key (avatar_asset_id) references public.avatar_assets(id) on delete restrict
);

create index if not exists idx_avatar_configs_active on public.avatar_configs(is_active);
create index if not exists idx_avatar_configs_scenic_area_id on public.avatar_configs(scenic_area_id);
create index if not exists idx_avatar_assets_status on public.avatar_assets(status);

drop trigger if exists trg_avatar_assets_updated_at on public.avatar_assets;
create trigger trg_avatar_assets_updated_at
before update on public.avatar_assets
for each row execute procedure public.set_updated_at();

drop trigger if exists trg_avatar_configs_updated_at on public.avatar_configs;
create trigger trg_avatar_configs_updated_at
before update on public.avatar_configs
for each row execute procedure public.set_updated_at();

insert into public.avatar_assets (
  id,
  asset_code,
  gender,
  hair_style,
  costume_style,
  preview_image_url,
  idle_asset_url,
  listening_asset_url,
  speaking_asset_url,
  greeting_asset_url,
  lip_sync_mode,
  status
)
values
  (
    '81111111-aaaa-aaaa-aaaa-111111111111',
    'avatar_female_bun_zen_v1',
    'female',
    'bun',
    'zen',
    '/avatars/lingxi-placeholder.svg',
    '/avatars/lingxi-placeholder.svg',
    '/avatars/lingxi-placeholder.svg',
    '/avatars/lingxi-placeholder.svg',
    '/avatars/lingxi-placeholder.svg',
    'viseme',
    'active'
  ),
  (
    '82222222-bbbb-bbbb-bbbb-222222222222',
    'avatar_male_short_buddhist_v1',
    'male',
    'short',
    'buddhist',
    '/avatars/lingxi-placeholder.svg',
    '/avatars/lingxi-placeholder.svg',
    '/avatars/lingxi-placeholder.svg',
    '/avatars/lingxi-placeholder.svg',
    '/avatars/lingxi-placeholder.svg',
    'viseme',
    'active'
  )
on conflict (asset_code) do update
set
  gender = excluded.gender,
  hair_style = excluded.hair_style,
  costume_style = excluded.costume_style,
  preview_image_url = excluded.preview_image_url,
  idle_asset_url = excluded.idle_asset_url,
  listening_asset_url = excluded.listening_asset_url,
  speaking_asset_url = excluded.speaking_asset_url,
  greeting_asset_url = excluded.greeting_asset_url,
  lip_sync_mode = excluded.lip_sync_mode,
  status = excluded.status,
  updated_at = now();

insert into public.avatar_configs (
  id,
  scenic_area_id,
  name,
  gender,
  avatar_asset_id,
  hair_style,
  costume_style,
  voice_id,
  appearance_name,
  costume_name,
  avatar_image_url,
  is_active
)
values
  (
    '81111111-1111-1111-1111-111111111111',
    null,
    '灵汐',
    'female',
    '81111111-aaaa-aaaa-aaaa-111111111111',
    'bun',
    'zen',
    'voice_warm_female',
    '亲切青年女性导游',
    '新中式佛文化讲解服',
    '/avatars/lingxi-placeholder.svg',
    true
  ),
  (
    '82222222-2222-2222-2222-222222222222',
    null,
    '行远',
    'male',
    '82222222-bbbb-bbbb-bbbb-222222222222',
    'short',
    'buddhist',
    'voice_steady_male',
    '沉稳青年男性导游',
    '禅风景区讲解服',
    '/avatars/lingxi-placeholder.svg',
    true
  )
on conflict (id) do update
set
  scenic_area_id = excluded.scenic_area_id,
  name = excluded.name,
  gender = excluded.gender,
  avatar_asset_id = excluded.avatar_asset_id,
  hair_style = excluded.hair_style,
  costume_style = excluded.costume_style,
  voice_id = excluded.voice_id,
  appearance_name = excluded.appearance_name,
  costume_name = excluded.costume_name,
  avatar_image_url = excluded.avatar_image_url,
  is_active = excluded.is_active,
  updated_at = now();

insert into public.avatar_assets (
  asset_code,
  gender,
  hair_style,
  costume_style,
  preview_image_url,
  idle_asset_url,
  listening_asset_url,
  speaking_asset_url,
  greeting_asset_url,
  lip_sync_mode,
  status
)
select
  concat(
    case
      when coalesce(da.avatar_image_url, '') like '%male%' or coalesce(da.appearance_name, '') ~ '男'
        then 'avatar_male'
      else 'avatar_female'
    end,
    '_',
    case
      when coalesce(da.appearance_name, '') ~ '马尾' then 'ponytail'
      when coalesce(da.avatar_image_url, '') like '%male%' or coalesce(da.appearance_name, '') ~ '男' then 'short'
      else 'bun'
    end,
    '_',
    case
      when coalesce(da.costume_name, '') ~ '禅|佛' and (coalesce(da.avatar_image_url, '') like '%male%' or coalesce(da.appearance_name, '') ~ '男')
        then 'buddhist'
      when coalesce(da.costume_name, '') ~ '禅|佛'
        then 'zen'
      else 'default'
    end,
    '_v1'
  ) as asset_code,
  case
    when coalesce(da.avatar_image_url, '') like '%male%' or coalesce(da.appearance_name, '') ~ '男' then 'male'
    else 'female'
  end as gender,
  case
    when coalesce(da.appearance_name, '') ~ '马尾' then 'ponytail'
    when coalesce(da.avatar_image_url, '') like '%male%' or coalesce(da.appearance_name, '') ~ '男' then 'short'
    else 'bun'
  end as hair_style,
  case
    when coalesce(da.costume_name, '') ~ '禅|佛' and (coalesce(da.avatar_image_url, '') like '%male%' or coalesce(da.appearance_name, '') ~ '男')
      then 'buddhist'
    when coalesce(da.costume_name, '') ~ '禅|佛'
      then 'zen'
    else 'default'
  end as costume_style,
  coalesce(da.avatar_image_url, '/avatars/lingxi-placeholder.svg') as preview_image_url,
  coalesce(da.avatar_image_url, '/avatars/lingxi-placeholder.svg') as idle_asset_url,
  coalesce(da.avatar_image_url, '/avatars/lingxi-placeholder.svg') as listening_asset_url,
  coalesce(da.avatar_image_url, '/avatars/lingxi-placeholder.svg') as speaking_asset_url,
  coalesce(da.avatar_image_url, '/avatars/lingxi-placeholder.svg') as greeting_asset_url,
  'viseme' as lip_sync_mode,
  case when da.is_active then 'active' else 'inactive' end as status
from public.digital_avatars da
where not exists (
  select 1
  from public.avatar_configs ac
  where ac.id = da.id
)
on conflict (asset_code) do nothing;

insert into public.avatar_configs (
  id,
  scenic_area_id,
  name,
  gender,
  avatar_asset_id,
  hair_style,
  costume_style,
  voice_id,
  appearance_name,
  costume_name,
  avatar_image_url,
  is_active
)
select
  da.id,
  null,
  da.name,
  aa.gender,
  aa.id,
  aa.hair_style,
  aa.costume_style,
  coalesce(avp.voice_name, 'default') as voice_id,
  da.appearance_name,
  da.costume_name,
  coalesce(da.avatar_image_url, aa.preview_image_url),
  da.is_active
from public.digital_avatars da
join public.avatar_assets aa
  on aa.asset_code = concat(
    case
      when coalesce(da.avatar_image_url, '') like '%male%' or coalesce(da.appearance_name, '') ~ '男'
        then 'avatar_male'
      else 'avatar_female'
    end,
    '_',
    case
      when coalesce(da.appearance_name, '') ~ '马尾' then 'ponytail'
      when coalesce(da.avatar_image_url, '') like '%male%' or coalesce(da.appearance_name, '') ~ '男' then 'short'
      else 'bun'
    end,
    '_',
    case
      when coalesce(da.costume_name, '') ~ '禅|佛' and (coalesce(da.avatar_image_url, '') like '%male%' or coalesce(da.appearance_name, '') ~ '男')
        then 'buddhist'
      when coalesce(da.costume_name, '') ~ '禅|佛'
        then 'zen'
      else 'default'
    end,
    '_v1'
  )
left join public.avatar_voice_profiles avp
  on avp.avatar_id = da.id
 and avp.is_default = true
where not exists (
  select 1
  from public.avatar_configs ac
  where ac.id = da.id
)
on conflict (id) do nothing;
