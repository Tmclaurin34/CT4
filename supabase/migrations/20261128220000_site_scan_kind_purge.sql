-- Mailer Studio security review fixes (2026-11-28):
-- 4) separate rate-limit counting for website scans and photo sharpening
-- 7) run the 30-day purge nightly
alter table public.site_scan_log add column if not exists kind text not null default 'scan';
update public.site_scan_log set kind = 'enhance' where url_key like 'enhance:%' and kind <> 'enhance';
alter table public.site_scan_log drop constraint if exists site_scan_log_kind_check;
alter table public.site_scan_log add constraint site_scan_log_kind_check check (kind in ('scan', 'enhance'));
create index if not exists site_scan_log_kind_actor_time on public.site_scan_log (kind, actor, created_at desc);

select cron.unschedule('clicktide-site-scan-purge') where exists (select 1 from cron.job where jobname = 'clicktide-site-scan-purge');
select cron.schedule('clicktide-site-scan-purge', '35 4 * * *', $$select public.clicktide_site_scan_purge()$$);
