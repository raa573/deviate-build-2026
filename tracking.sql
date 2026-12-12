-- Counting and introduction requests for Deviate.
-- This is the proof we show a provider before asking them to pay: how many founders
-- saw them, clicked them, and asked to be introduced.
--
-- Run this once in the Supabase SQL Editor. Safe to run again.
-- Only the server writes or reads these tables, using SUPABASE_SECRET_KEY.
-- Visitors and signed-in founders can never read them.

-- Nameless counts. No names, emails or internet addresses are stored here.
create table if not exists public.site_events (
  id bigint generated always as identity primary key,
  at timestamptz not null default now(),
  kind text not null,
  visitor text not null default '',      -- a random id kept in the visitor's own browser
  business text not null default '',
  place text not null default '',
  area text not null default '',
  step_id text not null default '',
  provider text not null default '',
  provider_url text not null default '',
  source text not null default '',       -- where the provider came from
  sponsored boolean not null default false,
  constraint site_events_kind_allowed check (
    kind in ('visit', 'plan', 'step', 'search', 'shown', 'click')
  ),
  constraint site_events_source_allowed check (source in ('', 'plan', 'listed', 'search'))
);

create index if not exists site_events_at_idx on public.site_events (at);
create index if not exists site_events_provider_idx on public.site_events (provider) where provider <> '';

-- A founder asking Deviate to introduce them to one provider. Holds contact details,
-- so treat it as private: never copy rows into GitHub, the team board or a chat.
create table if not exists public.intro_requests (
  id uuid primary key default gen_random_uuid(),
  at timestamptz not null default now(),
  name text not null,
  email text not null,
  phone text not null default '',
  note text not null default '',
  consent boolean not null,              -- they agreed to share these details with the provider
  provider text not null,
  provider_url text not null default '',
  source text not null default '',
  sponsored boolean not null default false,
  step_id text not null default '',
  business text not null default '',
  place text not null default '',
  area text not null default '',
  visitor text not null default '',
  status text not null default 'new',    -- new, sent (we passed it on), closed
  constraint intro_requests_consent_given check (consent),
  constraint intro_requests_name_present check (char_length(trim(name)) > 1),
  constraint intro_requests_status_allowed check (status in ('new', 'sent', 'closed'))
);

create index if not exists intro_requests_at_idx on public.intro_requests (at);

revoke all on table public.site_events from anon, authenticated;
revoke all on table public.intro_requests from anon, authenticated;
grant select, insert on table public.site_events to service_role;
grant select, insert, update, delete on table public.intro_requests to service_role;

-- Row level security with no policies: nobody but the server's secret key gets in.
alter table public.site_events enable row level security;
alter table public.intro_requests enable row level security;
