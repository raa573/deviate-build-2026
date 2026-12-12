-- LLC accounts for email signup/login.
-- Run this in the Supabase SQL Editor. Safe to run again if llc_accounts already exists.

create table if not exists public.llc_accounts (
  id uuid primary key references auth.users (id) on delete cascade,
  email text not null,
  legal_name text not null,
  formation_state text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint llc_accounts_email_unique unique (email),
  constraint llc_accounts_legal_name_present check (char_length(trim(legal_name)) > 0)
);

create index if not exists llc_accounts_email_idx on public.llc_accounts (email);

revoke all on table public.llc_accounts from anon, authenticated;
grant select on table public.llc_accounts to authenticated;
-- Not email: it is unique, so a user could claim someone else's and block their signup.
grant update (legal_name, formation_state) on table public.llc_accounts to authenticated;
grant select, insert, update, delete on table public.llc_accounts to service_role;

alter table public.llc_accounts enable row level security;

do $$
begin
  if not exists (
    select 1 from pg_policies
    where schemaname = 'public'
      and tablename = 'llc_accounts'
      and policyname = 'llc_accounts_select_own'
  ) then
    create policy "llc_accounts_select_own"
      on public.llc_accounts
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
      and tablename = 'llc_accounts'
      and policyname = 'llc_accounts_update_own'
  ) then
    create policy "llc_accounts_update_own"
      on public.llc_accounts
      for update
      to authenticated
      using ((select auth.uid()) = id)
      with check ((select auth.uid()) = id);
  end if;
end $$;

create or replace function public.handle_new_llc_account()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  insert into public.llc_accounts (id, email, legal_name, formation_state)
  values (
    new.id,
    new.email,
    coalesce(nullif(trim(new.raw_user_meta_data ->> 'legal_name'), ''), 'LLC'),
    nullif(trim(new.raw_user_meta_data ->> 'formation_state'), '')
  );
  return new;
end;
$$;

revoke all on function public.handle_new_llc_account() from public, anon, authenticated;

do $$
begin
  if not exists (
    select 1
    from pg_trigger t
    join pg_class c on c.oid = t.tgrelid
    join pg_namespace n on n.oid = c.relnamespace
    where t.tgname = 'on_auth_user_created'
      and n.nspname = 'auth'
      and c.relname = 'users'
      and not t.tgisinternal
  ) then
    create trigger on_auth_user_created
      after insert on auth.users
      for each row execute procedure public.handle_new_llc_account();
  end if;
end $$;
