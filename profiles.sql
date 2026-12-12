-- Business profiles and paid provider listings for Deviate.
-- Why: each signed-in food founder keeps one profile, and the matching step
-- can show providers that fit that profile. Providers pay to appear; founders
-- pay nothing. Owners read and write only their own profile. Signed-in users
-- can read providers; only the team writes them in the table editor.
-- Run this in the Supabase SQL Editor after schema.sql. Safe to run again if
-- business_profiles already exists. Leaves providers empty.

create table if not exists public.business_profiles (
  id uuid primary key references auth.users (id) on delete cascade,
  name text not null,
  food_type text not null,
  area_kind text not null,
  neighborhood text,
  status text not null,
  vibe text,
  typical_customer text,
  price_range text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint business_profiles_name_present check (char_length(trim(name)) > 0),
  constraint business_profiles_food_type_allowed check (
    food_type in (
      'restaurant or cafe',
      'food truck',
      'caterer',
      'bakery',
      'home-based cottage food',
      'packaged food maker'
    )
  ),
  constraint business_profiles_area_kind_allowed check (
    area_kind in ('chicago', 'suburban_cook')
  ),
  constraint business_profiles_status_allowed check (status in ('planning', 'open')),
  constraint business_profiles_price_range_allowed check (
    price_range is null or price_range in ('$', '$$', '$$$', '$$$$')
  )
);

revoke all on table public.business_profiles from anon, authenticated;
grant select, insert, update on table public.business_profiles to authenticated;
grant select, insert, update, delete on table public.business_profiles to service_role;

alter table public.business_profiles enable row level security;

do $$
begin
  if not exists (
    select 1 from pg_policies
    where schemaname = 'public'
      and tablename = 'business_profiles'
      and policyname = 'business_profiles_select_own'
  ) then
    create policy "business_profiles_select_own"
      on public.business_profiles
      for select
      to authenticated
      using ((select auth.uid()) = id);
  end if;
end $$;

do $$
begin
  if not exists (
    select 1 from pg_policies
    where schemaname = 'public'
      and tablename = 'business_profiles'
      and policyname = 'business_profiles_insert_own'
  ) then
    create policy "business_profiles_insert_own"
      on public.business_profiles
      for insert
      to authenticated
      with check ((select auth.uid()) = id);
  end if;
end $$;

do $$
begin
  if not exists (
    select 1 from pg_policies
    where schemaname = 'public'
      and tablename = 'business_profiles'
      and policyname = 'business_profiles_update_own'
  ) then
    create policy "business_profiles_update_own"
      on public.business_profiles
      for update
      to authenticated
      using ((select auth.uid()) = id)
      with check ((select auth.uid()) = id);
  end if;
end $$;

create table if not exists public.providers (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  step text not null,
  website text,
  source_url text,
  food_types text[] not null default '{}',
  areas text[] not null default '{}',
  sponsored boolean not null default false,
  created_at timestamptz not null default now(),
  constraint providers_name_present check (char_length(trim(name)) > 0),
  constraint providers_step_allowed check (
    step in (
      'kitchen',
      'insurance',
      'food safety training',
      'accounting',
      'legal',
      'real estate',
      'equipment',
      'point of sale',
      'distribution',
      'funding'
    )
  ),
  constraint providers_food_types_allowed check (
    food_types <@ array[
      'restaurant or cafe',
      'food truck',
      'caterer',
      'bakery',
      'home-based cottage food',
      'packaged food maker'
    ]::text[]
  )
);

create index if not exists providers_step_idx on public.providers (step);

revoke all on table public.providers from anon, authenticated;
grant select on table public.providers to authenticated;
grant select, insert, update, delete on table public.providers to service_role;

alter table public.providers enable row level security;

do $$
begin
  if not exists (
    select 1 from pg_policies
    where schemaname = 'public'
      and tablename = 'providers'
      and policyname = 'providers_select_signed_in'
  ) then
    create policy "providers_select_signed_in"
      on public.providers
      for select
      to authenticated
      using (true);
  end if;
end $$;
