-- Members (2026-11-29, follow-up): owner: "take the card feature out, that's just internal".
-- A failed renewal is between the business and its member (Stripe already handles it), so Clicktide
-- no longer has a "card failed" group or a pay link: a past_due / unpaid member is simply still a
-- member (judged by check-ins like any active member). Same signatures; pay_url is always null now.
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
           bool_or(s.status in ('active','trialing','past_due','unpaid') and not s.cancel_at_period_end) act,
           bool_or(s.status in ('active','trialing','past_due','unpaid') and s.cancel_at_period_end)     ending,
           bool_or(s.status = 'paused')                                              paused,
           bool_or(s.status = 'canceled' and coalesce(s.ended_at, s.canceled_at, s.updated_at) > p_now - interval '180 days') recent_cancel,
           max(s.monthly_amount) filter (where s.status in ('active','trialing','past_due','unpaid','paused')) amt_live,
           max(s.monthly_amount) filter (where s.status = 'canceled') amt_gone,
           max(coalesce(s.ended_at, s.canceled_at)) gone_at,
           max(s.current_period_end) filter (where s.cancel_at_period_end) ends_at
      from member_subscriptions s
     where s.user_id = p_user and s.customer_id is not null
       and s.status not in ('incomplete','incomplete_expired')
     group by s.customer_id
  loop
    v_st := case when m.act then 'active' when m.ending then 'cancelling'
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
    pay_url := null;
    status_since := case v_st when 'cancelled' then m.gone_at when 'cancelling' then m.ends_at else null end;
    checkins := coalesce(array_length(v_days, 1), 0); checkin_status := v_ci;
    return next;
  end loop;
end;
$function$;
revoke all on function public.clicktide_member_status(uuid, timestamptz) from public, anon, authenticated;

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
