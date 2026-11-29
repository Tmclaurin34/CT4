-- Subscription / membership businesses (2026-11-29, PREVIEW feature, additive only).
-- Owner: "does this work for subscription businesses, how will it determine?"
-- A monthly payment is not a visit. For members we look at two separate signals:
--   1. the subscription itself (from the business's own Stripe, read-only): cancelled, card failed,
--      cancelling at period end, paused, active;
--   2. check-ins only (the Clicktide check-in page), never payments, for "paying but not coming in".
-- A person is judged by ALL of their subscriptions together, so a new card or a re-signup (a new
-- Stripe subscription matched to the same Clicktide customer by email/phone) counts as active again.
-- Nothing here changes the existing rhythm engine, win-back sends or any live table.

create table if not exists public.member_subscriptions (
  user_id              uuid        not null,
  platform             text        not null default 'stripe' check (platform in ('stripe')),
  subscription_id      text        not null,
  customer_id          bigint      references public.customers(id) on delete cascade,
  platform_customer_id text,
  status               text        not null,
  monthly_amount       numeric     not null default 0,
  currency             text,
  cancel_at_period_end boolean     not null default false,
  started_at           timestamptz,
  canceled_at          timestamptz,
  ended_at             timestamptz,
  current_period_end   timestamptz,
  payment_failed_at    timestamptz,
  pay_url              text,
  updated_at           timestamptz not null default now(),
  primary key (user_id, platform, subscription_id)
);
create index if not exists member_subscriptions_customer_idx on public.member_subscriptions (customer_id);

-- Server-only: pay_url is a bearer link to the member's open invoice.
alter table public.member_subscriptions enable row level security;
revoke all on public.member_subscriptions from anon, authenticated;

-- One verdict per member (server-side helper; not callable by browsers).
--   active      paying, and check-ins (if any) are on their own rhythm
--   not_coming  paying, but late for their own check-in rhythm (>= 3 check-ins needed)
--   card_failed past_due / unpaid, no other active subscription
--   cancelling  active but set to cancel at period end
--   paused      paused in Stripe
--   cancelled   cancelled in the last 180 days, no other subscription active
-- Older cancellations ("former") and never-started (incomplete) subscriptions are left out.
create or replace function public.clicktide_member_status(p_user uuid, p_now timestamptz default now())
returns table (customer_id bigint, member_status text, monthly_amount numeric, pay_url text,
               status_since timestamptz, checkins integer, checkin_status text)
language plpgsql
stable
security definer
set search_path to 'public'
as $function$
declare
  v_tz text; v_today date;
  m record; r record; v_days date[]; v_st text; v_ci text;
begin
  select clicktide_state_tz(b.state) into v_tz from clicktide b where b.user_id = p_user limit 1;
  v_tz := coalesce(v_tz, 'America/New_York');
  v_today := (p_now at time zone v_tz)::date;

  for m in
    select s.customer_id cid,
           bool_or(s.status in ('active','trialing') and not s.cancel_at_period_end) act,
           bool_or(s.status in ('active','trialing') and s.cancel_at_period_end)     ending,
           bool_or(s.status in ('past_due','unpaid'))                                failed,
           bool_or(s.status = 'paused')                                              paused,
           bool_or(s.status = 'canceled' and coalesce(s.ended_at, s.canceled_at, s.updated_at) > p_now - interval '180 days') recent_cancel,
           max(s.monthly_amount) filter (where s.status in ('active','trialing','past_due','unpaid','paused')) amt_live,
           max(s.monthly_amount) filter (where s.status = 'canceled') amt_gone,
           max(s.pay_url) filter (where s.status in ('past_due','unpaid')) pay,
           max(s.payment_failed_at) failed_at,
           max(coalesce(s.ended_at, s.canceled_at)) gone_at,
           max(s.current_period_end) filter (where s.cancel_at_period_end) ends_at
      from member_subscriptions s
     where s.user_id = p_user and s.customer_id is not null
       and s.status not in ('incomplete','incomplete_expired')
     group by s.customer_id
  loop
    v_st := case when m.act then 'active' when m.ending then 'cancelling' when m.failed then 'card_failed'
                 when m.paused then 'paused' when m.recent_cancel then 'cancelled' else null end;
    continue when v_st is null;

    select array_agg(v.visited_on order by v.visited_on) into v_days
      from customer_visits v
     where v.customer_id = m.cid and v.user_id = p_user and 'checkin' = any(v.sources) and v.visited_on <= v_today;
    v_ci := null;
    if v_st = 'active' and coalesce(array_length(v_days, 1), 0) >= 3 then
      select * into r from clicktide_rhythm_core(v_days, array_length(v_days, 1), v_days[1],
                                                 v_days[array_length(v_days, 1)], 7, 'category', v_today);
      v_ci := r.base_status;
      if r.base_status in ('drifting', 'at_risk') then v_st := 'not_coming'; end if;
    end if;

    customer_id := m.cid; member_status := v_st;
    monthly_amount := coalesce(m.amt_live, m.amt_gone, 0);
    pay_url := case when v_st = 'card_failed' then m.pay end;
    status_since := case v_st when 'card_failed' then m.failed_at when 'cancelled' then m.gone_at
                              when 'cancelling' then m.ends_at else null end;
    checkins := coalesce(array_length(v_days, 1), 0); checkin_status := v_ci;
    return next;
  end loop;
end;
$function$;
revoke all on function public.clicktide_member_status(uuid, timestamptz) from public, anon, authenticated;

-- The dashboard's "Your members" card: counts and sums only, for the signed-in owner.
create or replace function public.clicktide_member_summary()
returns json
language plpgsql
stable
security definer
set search_path to 'public'
as $function$
declare
  uid uuid := auth.uid();
  res json;
begin
  if uid is null then return json_build_object('error', 'unauthorized'); end if;
  if not public.clicktide_owner_mfa_ok() then return json_build_object('error', 'mfa_required'); end if;

  with ms as (
    select x.*, (coalesce(cu.email,'') <> '' and cu.email_unsubscribed_at is null)
             or (coalesce(cu.phone,'') <> '' and coalesce(cu.sms_consent,false) and cu.sms_unsubscribed_at is null) reachable
      from public.clicktide_member_status(uid) x join customers cu on cu.id = x.customer_id
  )
  select json_build_object(
    'members',      (select count(*) from ms),
    'active',       (select count(*) from ms where member_status = 'active'),
    'not_coming',   (select count(*) from ms where member_status = 'not_coming'),
    'card_failed',  (select count(*) from ms where member_status = 'card_failed'),
    'cancelled',    (select count(*) from ms where member_status in ('cancelled','cancelling','paused')),
    'cancelling',   (select count(*) from ms where member_status = 'cancelling'),
    'paused',       (select count(*) from ms where member_status = 'paused'),
    'at_risk_monthly', (select coalesce(round(sum(monthly_amount)), 0) from ms where member_status <> 'active'),
    'median_price', (select coalesce(round(percentile_cont(0.5) within group (order by monthly_amount)::numeric, 2), 0) from ms where monthly_amount > 0),
    'reachable',    (select count(*) from ms where member_status <> 'active' and reachable),
    'with_checkins',(select count(*) from ms where checkins >= 3),
    'synced_at',    (select max(updated_at) from member_subscriptions where user_id = uid),
    'stripe',       exists (select 1 from platform_connections p where p.user_id = uid and p.platform = 'stripe' and p.is_active),
    'computed_at',  now()
  ) into res;
  return res;
end;
$function$;
revoke all on function public.clicktide_member_summary() from public, anon;
grant execute on function public.clicktide_member_summary() to authenticated;
