-- Win-back autopilot (2026-11-29). Owner: "build autopilot" (connect once, tap Start, it runs itself).
-- ADDITIVE ONLY. Nothing live calls these functions and no cron job is created here: the hourly job
-- (clicktide_autopilot_tick(true)) is switched on after the Shopify review (outputs/winback-autopilot/RUNBOOK.md).
-- Until then it can be run by hand in test mode (p_live = false): it records what it WOULD do and changes
-- nothing that a business or its customers can see.
--
-- The one rule kept: nothing is sent or spent until the owner taps Start. The autopilot never creates or
-- switches on a campaign and never raises spending. It only:
--   1. learns visit rhythms right after the first sync (so the "plan is ready" card appears in minutes, not the next night)
--   2. tracks each business: waiting_for_data -> ready -> running (-> paused when the owner pauses)
--   3. notices when a business's sales-system connection breaks (needs_attention)
--   4. reminds an owner whose plan is ready but not started (after 3 days, then 7, then stops)
--   5. pauses a PAID step (postcard / mailed gift) that is losing the business money
--   6. writes a plain-numbers monthly review
-- Every action is written to autopilot_log in plain words.

create table if not exists public.autopilot_state (
  user_id             uuid primary key,
  status              text not null default 'waiting_for_data'
                      check (status in ('waiting_for_data', 'ready', 'running', 'paused')),
  ready_at            timestamptz,
  started_at          timestamptz,
  paused_at           timestamptz,
  reminders_sent      integer not null default 0,
  last_reminder_at    timestamptz,
  last_review_at      timestamptz,
  needs_attention     text,          -- not_connected | sync_failing | sync_stale | null
  needs_attention_at  timestamptz,
  updated_at          timestamptz not null default now()
);

create table if not exists public.autopilot_log (
  id           bigint generated always as identity primary key,
  user_id      uuid not null,
  at           timestamptz not null default now(),
  kind         text not null,        -- rhythm_ready | plan_ready | started | paused_by_owner | resumed | reminder
                                     -- | step_paused | review | needs_attention | fixed
  campaign_id  bigint,
  dry_run      boolean not null default true,
  message      text not null,
  detail       jsonb not null default '{}'::jsonb
);
create index if not exists autopilot_log_user_at_idx on public.autopilot_log (user_id, at desc);

-- Server-only tables: owners read them through clicktide_autopilot_status().
alter table public.autopilot_state enable row level security;
alter table public.autopilot_log enable row level security;
revoke all on public.autopilot_state from anon, authenticated;
revoke all on public.autopilot_log from anon, authenticated;

-- Profit margin by business type (same table as the cost model / spending rules; cautious 40% otherwise).
create or replace function public.clicktide_type_margin(p_type text)
returns numeric
language sql
immutable
set search_path to 'public'
as $function$
  select case
    when lower(coalesce(p_type, '')) ~ '(salon|nail|barber|spa|beauty|hair|yoga|gym|fitness|studio|massage|lash|brow|tattoo|pilates|dance|martial)' then 0.60
    when lower(coalesce(p_type, '')) ~ '(cafe|café|coffee|restaurant|food|bakery|bar|pizza|deli|juice|tea|dessert)' then 0.65
    when lower(coalesce(p_type, '')) ~ '(auto|car|mechanic|tire|detail)' then 0.50
    when lower(coalesce(p_type, '')) ~ '(retail|boutique|shop|store|clothing|gift|florist|book|pet)' then 0.45
    else 0.40
  end
$function$;

-- One log row, without repeating the same note for the same thing within 20 hours (test runs repeat hourly).
create or replace function public.clicktide_autopilot_note(p_user uuid, p_kind text, p_campaign bigint,
                                                           p_dry boolean, p_message text, p_detail jsonb,
                                                           p_now timestamptz)
returns boolean
language plpgsql
security definer
set search_path to 'public'
as $function$
begin
  if exists (select 1 from autopilot_log l
              where l.user_id = p_user and l.kind = p_kind
                and l.campaign_id is not distinct from p_campaign
                and l.dry_run = p_dry
                and l.at > p_now - interval '20 hours') then
    return false;
  end if;
  insert into autopilot_log (user_id, at, kind, campaign_id, dry_run, message, detail)
  values (p_user, p_now, p_kind, p_campaign, p_dry, p_message, coalesce(p_detail, '{}'::jsonb));
  return true;
end;
$function$;

-- The hourly pass. p_live = false: test mode (records what it would do; changes nothing businesses see).
-- p_only: one business (for tests).
create or replace function public.clicktide_autopilot_tick(p_live boolean default false,
                                                           p_now timestamptz default now(),
                                                           p_only uuid default null)
returns json
language plpgsql
security definer
set search_path to 'public'
as $function$
declare
  dry        boolean := not coalesce(p_live, false);
  b          record;
  st         autopilot_state%rowtype;
  cn         record;
  c          record;
  v_visits   integer;
  v_rhythm   integer;
  v_slip     integer;
  v_worth_n  integer;
  v_year     numeric;
  v_running  boolean;
  v_paused   boolean;
  v_first    timestamptz;
  v_status   text;
  v_attn     text;
  v_ticket   numeric;
  v_margin   numeric;
  v_n        integer;
  v_back     integer;
  v_extra    numeric;
  v_profit   numeric;
  v_cost     numeric;
  v_unit     numeric;
  v_msgs     integer;
  v_cards    integer;
  v_gifts    integer;
  v_spent    numeric;
  v_rev      numeric;
  v_note     boolean;
  v_from     timestamptz;
  v_new      boolean;
  actions    jsonb := '[]'::jsonb;
  n_biz      integer := 0;
  c_baseline constant numeric := 0.08;   -- "would have come back anyway" (cost model B7; test biz 675f measured 7.7%)
  c_min_n    constant integer := 15;     -- judge a paid step only after 15 customers got it
  c_wait     constant interval := '21 days';
begin
  for b in
    select k.user_id, k.business_type, coalesce(nullif(k.business_name, ''), 'this business') as name
      from clicktide k
     where k.user_id is not null
       and (p_only is null or k.user_id = p_only)
  loop
    n_biz := n_biz + 1;
    select * into st from autopilot_state s where s.user_id = b.user_id;
    v_new := not found;   -- first time we look at this business: record where it is, don't announce old news
    if v_new then
      st.user_id := b.user_id; st.status := 'waiting_for_data'; st.reminders_sent := 0;
    end if;

    select pc.* into cn from platform_connections pc
     where pc.user_id = b.user_id and coalesce(pc.is_active, true)
       and pc.disconnected_at is null and pc.revoked_at is null
     order by pc.connected_at desc nulls last limit 1;

    select count(*) into v_visits from customer_visits v where v.user_id = b.user_id;
    select count(*) into v_rhythm from customer_rhythm r where r.user_id = b.user_id;

    -- 1. Rhythm right after the first sync.
    if cn.user_id is not null and cn.sync_backfill_done_at is not null and v_visits > 0 and v_rhythm = 0 then
      if not dry then
        perform clicktide_refresh_rhythm(b.user_id, p_now);
        select count(*) into v_rhythm from customer_rhythm r where r.user_id = b.user_id;
      end if;
      v_note := clicktide_autopilot_note(b.user_id, 'rhythm_ready', null, dry,
        'Learned each customer''s own visit rhythm from your sales history.',
        jsonb_build_object('visits', v_visits), p_now);
      if v_note then actions := actions || jsonb_build_object('user', b.user_id, 'kind', 'rhythm_ready', 'dry', dry); end if;
    end if;

    -- 3. Connection health.
    v_attn := case
      when cn.user_id is null and v_visits > 0 then 'not_connected'
      when cn.user_id is not null and (cn.sync_status = 'error' or coalesce(cn.sync_fail_count, 0) >= 3) then 'sync_failing'
      when cn.user_id is not null and cn.sync_backfill_done_at is not null
           and coalesce(cn.last_synced_at, cn.sync_backfill_done_at) < p_now - interval '26 hours' then 'sync_stale'
      else null end;
    if v_attn is distinct from st.needs_attention then
      if v_attn is not null then
        v_note := clicktide_autopilot_note(b.user_id, 'needs_attention', null, dry,
          case v_attn
            when 'not_connected' then 'Your sales system is disconnected, so new visits aren''t coming in. Reconnect it to keep the plan accurate.'
            when 'sync_failing'  then 'We can''t read new sales from your sales system right now. Reconnect it in Settings.'
            else 'No new sales have come in for over a day. If your shop was open, reconnect your sales system.' end,
          jsonb_build_object('problem', v_attn, 'platform', cn.platform, 'sync_error', left(coalesce(cn.sync_error, ''), 200)), p_now);
      elsif st.needs_attention is not null then
        v_note := clicktide_autopilot_note(b.user_id, 'fixed', null, dry,
          'Your sales system is connected again.', jsonb_build_object('was', st.needs_attention), p_now);
      end if;
      actions := actions || jsonb_build_object('user', b.user_id, 'kind', 'needs_attention', 'problem', v_attn, 'dry', dry);
      st.needs_attention := v_attn; st.needs_attention_at := p_now;
    end if;

    -- 2. Where the business is.
    select bool_or(cp.status = 'active'), bool_or(cp.status = 'paused'), min(cp.created_at) filter (where cp.status = 'active')
      into v_running, v_paused, v_first
      from campaigns cp
     where cp.user_id = b.user_id
       and (cp.name like 'Playbook:%' or cp.name like 'Plan:%' or cp.name like 'Welcome Journey:%');
    v_running := coalesce(v_running, false); v_paused := coalesce(v_paused, false);

    with x as (
      select greatest(coalesce(cu.visits, cu.order_count, 0), 0) as vis, coalesce(cu.total_spent, 0)::numeric as sp,
             greatest(coalesce(r.expected_interval, 30), 7)::numeric as iv
        from customer_rhythm r join customers cu on cu.id = r.customer_id
       where r.user_id = b.user_id and r.status in ('drifting', 'at_risk')
    )
    select count(*), count(*) filter (where vis >= 3),
           coalesce(round(sum(case when vis >= 3 and sp > 0 then (sp / vis) * (365 / iv) else 0 end)), 0)
      into v_slip, v_worth_n, v_year from x;

    v_status := case when v_running then 'running'
                     when v_paused then 'paused'
                     when v_rhythm > 0 and v_slip > 0 then 'ready'
                     else 'waiting_for_data' end;

    if v_status is distinct from st.status then
      if v_status = 'ready' then
        st.ready_at := p_now; st.reminders_sent := 0;
        v_note := clicktide_autopilot_note(b.user_id, 'plan_ready', null, dry,
          format('Your win-back plan is ready: %s customers are slipping away%s. Tap Start to turn it on.',
                 v_slip, case when v_year > 0 then format(', worth about $%s a year to you', to_char(v_year, 'FM999,999,990')) else '' end),
          jsonb_build_object('slipping', v_slip, 'worth_winning', v_worth_n, 'year_value', v_year), p_now);
      elsif v_status = 'running' then
        st.started_at := coalesce(v_first, p_now);
        if not v_new then v_note := clicktide_autopilot_note(b.user_id, case when st.status = 'paused' then 'resumed' else 'started' end, null, dry,
          case when st.status = 'paused' then 'Your plan is running again.'
               else 'Your plan is on. From here it runs by itself: new orders sync every hour and customers who come back stop getting messages.' end,
          '{}'::jsonb, p_now); end if;
      elsif v_status = 'paused' then
        st.paused_at := p_now;
        if not v_new then v_note := clicktide_autopilot_note(b.user_id, 'paused_by_owner', null, dry,
          'Your plan is paused. Nothing is sent until you turn it back on.', '{}'::jsonb, p_now); end if;
      end if;
      actions := actions || jsonb_build_object('user', b.user_id, 'kind', 'status', 'from', st.status, 'to', v_status, 'dry', dry);
      st.status := v_status;
    end if;

    -- 4. Reminders: plan ready, not started. After 3 days, then after 7, then stop.
    if st.status = 'ready' and st.ready_at is not null
       and ((st.reminders_sent = 0 and st.ready_at <= p_now - interval '3 days')
         or (st.reminders_sent = 1 and st.ready_at <= p_now - interval '7 days')) then
      v_note := clicktide_autopilot_note(b.user_id, 'reminder', null, dry,
        format('Reminder: your win-back plan is ready and waiting for one tap. %s customers are slipping away.', v_slip),
        jsonb_build_object('reminder', st.reminders_sent + 1, 'delivery', 'queued_after_shopify'), p_now);
      if not dry then st.reminders_sent := st.reminders_sent + 1; st.last_reminder_at := p_now; end if;
      if v_note then actions := actions || jsonb_build_object('user', b.user_id, 'kind', 'reminder', 'dry', dry); end if;
    end if;

    -- 5. Pause a paid step that is losing the business money.
    if st.status = 'running' then
      v_margin := clicktide_type_margin(b.business_type);
      select coalesce(avg(v.amount) filter (where v.amount > 0), 0) into v_ticket
        from customer_visits v where v.user_id = b.user_id and v.visited_on > (p_now - interval '365 days')::date;
      for c in
        select cp.id, cp.name, cp.campaign_type, cp.gift_cost
          from campaigns cp
         where cp.user_id = b.user_id and cp.status = 'active'
           and cp.campaign_type in ('postcard', 'physical_gift')
           and (cp.name like 'Playbook:%' or cp.name like 'Plan:%' or cp.name like 'Welcome Journey:%')
      loop
        with s as (
          select cs.customer_id, min(cs.sent_at) as sent_at
            from campaign_sends cs
           where cs.campaign_id = c.id and cs.user_id = b.user_id and cs.status = 'sent' and cs.customer_id is not null
             and cs.channel in ('postcard', 'gift')
             and cs.sent_at <= p_now - c_wait and cs.sent_at > p_now - interval '150 days'
           group by cs.customer_id
        )
        select count(*),
               count(*) filter (where exists (select 1 from customer_visits v
                                               where v.user_id = b.user_id and v.customer_id = s.customer_id
                                                 and v.visited_on > s.sent_at::date
                                                 and v.visited_on <= (s.sent_at + interval '45 days')::date))
          into v_n, v_back from s;
        continue when v_n < c_min_n;
        v_unit := case when c.campaign_type = 'postcard' then 1.50 else greatest(coalesce(c.gift_cost, 0), 0) end;
        v_cost := v_n * v_unit;
        v_extra := greatest(v_back - v_n * c_baseline, 0);
        v_profit := round(v_extra * v_ticket * v_margin, 2);
        continue when v_profit >= v_cost;
        if not dry then
          update campaigns set status = 'paused' where id = c.id and user_id = b.user_id and status = 'active';
        end if;
        v_note := clicktide_autopilot_note(b.user_id, 'step_paused', c.id, dry,
          format('Paused the %s step to protect your money: %s customers got it, %s came back. It cost $%s and brought about $%s in extra profit. Messages keep going. You can turn it back on any time.',
                 case when c.campaign_type = 'postcard' then 'postcard' else 'mailed gift' end,
                 v_n, v_back, to_char(v_cost, 'FM999,990'), to_char(v_profit, 'FM999,990')),
          jsonb_build_object('step', case when c.campaign_type = 'postcard' then 'postcard' else 'gift' end,
                             'campaign', c.name, 'sent', v_n, 'came_back', v_back, 'cost', v_cost, 'profit', v_profit,
                             'baseline', c_baseline, 'ticket', round(v_ticket, 2), 'margin', v_margin), p_now);
        if v_note then actions := actions || jsonb_build_object('user', b.user_id, 'kind', 'step_paused', 'campaign', c.id, 'dry', dry); end if;
      end loop;

      -- 6. Monthly review (plain numbers; any increase still needs the owner's tap).
      if (st.last_review_at is null and st.started_at <= p_now - interval '30 days')
         or st.last_review_at <= p_now - interval '30 days' then
        -- the period since the last review (or since Start), so every send and comeback is counted once
        v_from := greatest(coalesce(st.last_review_at, st.started_at, p_now - interval '30 days'), p_now - interval '31 days');
        select count(*) filter (where cs.channel in ('email', 'sms')),
               count(*) filter (where cs.channel = 'postcard'),
               count(*) filter (where cs.channel = 'gift')
          into v_msgs, v_cards, v_gifts
          from campaign_sends cs
         where cs.user_id = b.user_id and cs.status = 'sent' and cs.sent_at > v_from and cs.sent_at <= p_now;
        with s as (
          select cs.customer_id, min(cs.sent_at) as sent_at from campaign_sends cs
           where cs.user_id = b.user_id and cs.status = 'sent' and cs.customer_id is not null
             and cs.sent_at > v_from and cs.sent_at <= p_now
           group by cs.customer_id
        )
        select count(*), coalesce(sum(fv.amount), 0) into v_back, v_rev
          from s
          join lateral (select v.amount from customer_visits v
                         where v.user_id = b.user_id and v.customer_id = s.customer_id
                           and v.visited_on > s.sent_at::date and v.visited_on <= p_now::date
                         order by v.visited_on limit 1) fv on true;
        v_spent := v_cards * 1.50 + coalesce((select sum(greatest(coalesce(cp.gift_cost, 0), 0)) from campaign_sends cs
                                                join campaigns cp on cp.id = cs.campaign_id
                                               where cs.user_id = b.user_id and cs.status = 'sent'
                                                 and cs.channel = 'gift'
                                                 and cs.sent_at > v_from and cs.sent_at <= p_now), 0);
        if v_msgs + v_cards + v_gifts > 0 then   -- nothing went out: no review to show
        v_note := clicktide_autopilot_note(b.user_id, 'review', null, dry,
          format('Since %s: %s messages, %s postcards and %s gifts went out. %s of those customers came back and spent about $%s. Postcards and gifts cost $%s.',
                 to_char(v_from, 'FMMon FMDD'), v_msgs, v_cards, v_gifts, v_back, to_char(v_rev, 'FM999,990'), to_char(v_spent, 'FM999,990.00')),
          jsonb_build_object('messages', v_msgs, 'postcards', v_cards, 'gifts', v_gifts, 'came_back', v_back,
                             'revenue', v_rev, 'spent', v_spent, 'from', v_from), p_now);
        if v_note then actions := actions || jsonb_build_object('user', b.user_id, 'kind', 'review', 'dry', dry); end if;
        end if;
        if not dry then st.last_review_at := p_now; end if;
      end if;
    end if;

    st.updated_at := p_now;
    insert into autopilot_state as t (user_id, status, ready_at, started_at, paused_at, reminders_sent, last_reminder_at,
                                      last_review_at, needs_attention, needs_attention_at, updated_at)
    values (st.user_id, st.status, st.ready_at, st.started_at, st.paused_at, coalesce(st.reminders_sent, 0), st.last_reminder_at,
            st.last_review_at, st.needs_attention, st.needs_attention_at, st.updated_at)
    on conflict (user_id) do update set
      status = excluded.status, ready_at = excluded.ready_at, started_at = excluded.started_at,
      paused_at = excluded.paused_at, reminders_sent = excluded.reminders_sent,
      last_reminder_at = excluded.last_reminder_at, last_review_at = excluded.last_review_at,
      needs_attention = excluded.needs_attention, needs_attention_at = excluded.needs_attention_at,
      updated_at = excluded.updated_at;
  end loop;

  return json_build_object('live', not dry, 'businesses', n_biz, 'actions', actions, 'at', p_now);
end;
$function$;

-- What the owner's dashboard shows: where the plan is, what needs attention, and what the autopilot did.
create or replace function public.clicktide_autopilot_status()
returns json
language plpgsql
stable
security definer
set search_path to 'public'
as $function$
declare
  uid uuid := auth.uid();
begin
  if uid is null then
    return json_build_object('error', 'unauthorized');
  end if;
  if not public.clicktide_owner_mfa_ok() then
    return json_build_object('error', 'mfa_required');
  end if;
  return json_build_object(
    'state', (select json_build_object('status', s.status, 'ready_at', s.ready_at, 'started_at', s.started_at,
                                       'needs_attention', s.needs_attention, 'reminders_sent', s.reminders_sent,
                                       'last_review_at', s.last_review_at)
                from autopilot_state s where s.user_id = uid),
    -- detail = the numbers behind each note (for the one-line view); the raw sync error stays server-side
    'log', (select coalesce(json_agg(json_build_object('at', l.at, 'kind', l.kind, 'message', l.message,
                                                        'detail', l.detail - 'sync_error',
                                                        'test', l.dry_run) order by l.at desc), '[]'::json)
              from (select * from autopilot_log l where l.user_id = uid order by l.at desc limit 15) l)
  );
end;
$function$;

revoke all on function public.clicktide_autopilot_tick(boolean, timestamptz, uuid) from public, anon, authenticated;
revoke all on function public.clicktide_autopilot_note(uuid, text, bigint, boolean, text, jsonb, timestamptz) from public, anon, authenticated;
revoke all on function public.clicktide_autopilot_status() from public, anon;
grant execute on function public.clicktide_autopilot_status() to authenticated;
