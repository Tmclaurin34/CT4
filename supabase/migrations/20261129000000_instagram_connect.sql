-- Connect Instagram (PREVIEW, 2026-11-29)
-- One row per business that connected Instagram. No Meta tokens are stored anywhere:
-- the token is used once, in memory, to copy the owner's own photos, then dropped.
create table if not exists public.instagram_connections (
  user_id uuid primary key references auth.users(id) on delete cascade,
  ig_user_id text not null,
  username text not null default '',
  url_key text not null,
  meta_user_id text not null default '',
  client_business_id text not null default '',
  photo_count int not null default 0,
  connected_at timestamptz not null default now()
);
create index if not exists instagram_connections_meta_user on public.instagram_connections (meta_user_id);
alter table public.instagram_connections enable row level security;
revoke all on public.instagram_connections from anon, authenticated;

-- rate limits for Instagram imports share the scan log
alter table public.site_scan_log drop constraint if exists site_scan_log_kind_check;
alter table public.site_scan_log add constraint site_scan_log_kind_check check (kind in ('scan', 'enhance', 'instagram'));
