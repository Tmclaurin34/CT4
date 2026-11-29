-- "Your win-back plan is ready" card (2026-11-29): read-only totals over the signed-in owner's own
-- customers, using the rhythm engine's own verdict (customer_rhythm.status drifting / at_risk),
-- so the card counts the same people the win-back sends would reach. No customer rows leave the
-- database: only counts and sums. Same guard pattern as clicktide_winback_stats.
create or replace function public.clicktide_plan_estimate()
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
  if uid is null then
    return json_build_object('error', 'unauthorized');
  end if;
  if not public.clicktide_owner_mfa_ok() then
    return json_build_object('error', 'mfa_required');
  end if;

  with c as (
    select cu.id,
           greatest(coalesce(cu.visits, cu.order_count, 0), 0) as v,
           coalesce(cu.total_spent, 0)::numeric as sp,
           r.status,
           greatest(coalesce(r.expected_interval, 30), 7)::numeric as iv,
           ((coalesce(cu.email, '') <> '' and cu.email_unsubscribed_at is null)
             or (coalesce(cu.phone, '') <> '' and coalesce(cu.sms_consent, false) and cu.sms_unsubscribed_at is null)) as reachable
      from customers cu
      left join customer_rhythm r on r.customer_id = cu.id and r.user_id = uid
     where cu.user_id = uid
  ),
  s as (select c.*, c.sp / c.v as tick from c where c.v > 0 and c.sp > 0),
  d as (select s.*, s.tick * (90 / s.iv) as worth, s.tick * (365 / s.iv) as yr
          from s where s.status in ('drifting', 'at_risk')),
  e as (select * from d where d.v >= 3)
  select json_build_object(
    'total',         (select count(*) from c),
    'slipping',      (select count(*) from d),
    'worth',         (select count(*) from e),
    'reachable',     (select count(*) from d where d.reachable),
    'median_ticket', (select coalesce(round(percentile_cont(0.5) within group (order by tick)::numeric, 2), 0) from s),
    'elig_worth',    (select coalesce(round(sum(worth), 2), 0) from e),
    'elig_year',     (select coalesce(round(sum(yr)), 0) from e),
    'low_n',         (select count(*) from d where d.v < 3),
    'low_worth',     (select coalesce(round(sum(worth), 2), 0) from d where d.v < 3),
    'computed_at',   now()
  ) into res;
  return res;
end;
$function$;

revoke all on function public.clicktide_plan_estimate() from public, anon;
grant execute on function public.clicktide_plan_estimate() to authenticated;
