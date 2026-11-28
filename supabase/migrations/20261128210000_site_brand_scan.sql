-- Mailer Studio (PREVIEW, 2026-11-28): website brand scans for the "here's what you could get" sample mailer.
-- Service-role only: no client policies. Nothing in the live app reads or writes these tables.

-- Cached scan results, one per normalized website, reused for 7 days so repeat views cost nothing.
create table if not exists public.site_scans (
  url_key     text primary key,           -- lower-case host + path, no query or trailing slash
  result      jsonb not null,
  created_at  timestamptz not null default now()
);

-- One row per scan request, for rate limits. actor is a user id or a SHA-256 of the caller's IP (never the raw IP).
create table if not exists public.site_scan_log (
  id          bigint generated always as identity primary key,
  actor       text not null,
  url_key     text not null,
  cached      boolean not null default false,
  created_at  timestamptz not null default now()
);
create index if not exists site_scan_log_actor_time on public.site_scan_log (actor, created_at desc);
create index if not exists site_scan_log_time on public.site_scan_log (created_at desc);

alter table public.site_scans enable row level security;
alter table public.site_scan_log enable row level security;
revoke all on public.site_scans, public.site_scan_log from anon, authenticated;

-- Keep 30 days of request log; scans older than 30 days are dropped.
create or replace function public.clicktide_site_scan_purge() returns void
language sql security definer set search_path = public as $$
  delete from public.site_scan_log where created_at < now() - interval '30 days';
  delete from public.site_scans where created_at < now() - interval '30 days';
$$;
revoke all on function public.clicktide_site_scan_purge() from public, anon, authenticated;
