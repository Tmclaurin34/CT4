-- Customer groups (2026-11-29). Owner: "we should organize customers better" -> one set of groups,
-- every customer in exactly ONE: best regulars, regulars, new, slipping, at risk, came back, gone.
-- ADDITIVE: a new read-only RPC for the redesigned Customers page (preview). Nothing live calls it yet;
-- clicktide_customers / clicktide_customer_intelligence are unchanged.
--
-- Groups, first match wins:
--   gone       at risk and away 180+ days (the plan has finished; Clicktide stops sending)
--   came_back  rhythm status 'recovered' (back after slipping)
--   new        2 or fewer visits and first visit in the last 120 days, or no visits yet
--   at_risk    rhythm 'at_risk'
--   slipping   rhythm 'drifting'
--   best       on rhythm, 3+ visits, and in the top 20% of the business by yearly value
--              (average visit x 365 / their own usual gap) -- the same people "Both" mails the self-mailer
--   regular    everyone else
-- Flags (not groups): cant_reach (no usable email or text), no_address (no full mailing address),
--   unhappy (last rating 1-2 stars).
create or replace function public.clicktide_customer_groups(p_group text default 'all', p_q text default '',
                                                            p_limit integer default 50, p_offset integer default 0)
returns json
language plpgsql
stable
security definer
set search_path to 'public'
as $function$
declare
  uid    uuid := auth.uid();
  v_g    text := coalesce(nullif(btrim(p_group), ''), 'all');
  v_q    text := nullif(lower(btrim(coalesce(p_q, ''))), '');
  v_lim  int  := least(greatest(coalesce(p_limit, 50), 1), 200);
  v_off  int  := greatest(coalesce(p_offset, 0), 0);
  v_top  numeric;
  result json;
begin
  if uid is null then
    return json_build_object('error', 'unauthorized');
  end if;
  if not public.clicktide_owner_mfa_ok() then
    return json_build_object('error', 'mfa_required');
  end if;

  -- The line for "best regulars": top 20% of yearly value among customers with 3+ visits and a rhythm.
  select percentile_cont(0.8) within group (order by yv) into v_top
    from (select (coalesce(c.total_spent, 0)::numeric / greatest(coalesce(c.visits, c.order_count, 0), 1))
                 * (365 / greatest(coalesce(r.expected_interval, 30), 7)) as yv
            from customers c join customer_rhythm r on r.customer_id = c.id and r.user_id = uid
           where c.user_id = uid and coalesce(c.visits, c.order_count, 0) >= 3 and coalesce(c.total_spent, 0) > 0) t;

  with base as (
    select c.id, c.name, c.email, c.phone, c.address, c.city, c.state, c.zip, c.created_at,
           c.first_order_at, c.sms_consent, c.sms_unsubscribed_at,
           coalesce(c.total_spent, 0)::numeric as spend,
           greatest(coalesce(c.visits, c.order_count, 0), 0) as vis,
           coalesce(c.last_visit_at, c.last_order_at) as lv,
           r.status as rs, r.status_since, r.expected_interval,
           case when r.days_since is null then null
                else r.days_since + greatest(0, (now()::date - r.computed_at::date)) end as days_live,
           (coalesce(btrim(c.email), '') <> '' and c.email_unsubscribed_at is null) as can_email,
           (length(regexp_replace(coalesce(c.phone, ''), '[^0-9]', '', 'g')) >= 10
             and coalesce(c.sms_consent, false) and c.sms_unsubscribed_at is null) as can_text,
           (coalesce(btrim(c.address), '') <> '' and coalesce(btrim(c.city), '') <> ''
             and coalesce(btrim(c.state), '') <> '' and coalesce(btrim(c.zip), '') <> '') as can_mail,
           (coalesce(c.satisfaction_score, 0) between 1 and 2) as unhappy
      from customers c
      left join customer_rhythm r on r.customer_id = c.id and r.user_id = uid
     where c.user_id = uid
  ), grouped as (
    select b.*,
           coalesce(b.days_live, (now()::date - b.lv::date)) as days_since,
           (b.spend / greatest(b.vis, 1)) * (365 / greatest(coalesce(b.expected_interval, 30), 7)) as yearly,
           case
             when b.rs = 'at_risk' and coalesce(b.days_live, (now()::date - b.lv::date)) >= 180 then 'gone'
             when b.rs = 'recovered' then 'came_back'
             when b.vis = 0 or (b.vis <= 2 and coalesce(b.first_order_at, b.lv, b.created_at) >= now() - interval '120 days') then 'new'
             when b.rs = 'at_risk' then 'at_risk'
             when b.rs = 'drifting' then 'slipping'
             when b.vis >= 3 and v_top is not null and b.spend > 0
                  and (b.spend / greatest(b.vis, 1)) * (365 / greatest(coalesce(b.expected_interval, 30), 7)) >= v_top then 'best'
             else 'regular'
           end as grp,
           not (b.can_email or b.can_text) as cant_reach,
           not b.can_mail as no_address
      from base b
  ), searched as (
    select * from grouped g
     where v_q is null or lower(coalesce(g.name, '') || ' ' || coalesce(g.email, '') || ' ' || coalesce(g.phone, '')) like '%' || v_q || '%'
  ), matched as (
    select * from searched s
     where v_g = 'all' or s.grp = v_g
        or (v_g = 'cant_reach' and s.cant_reach) or (v_g = 'no_address' and s.no_address) or (v_g = 'unhappy' and s.unhappy)
  ), page as (
    select * from matched m
     order by case when m.grp in ('slipping', 'at_risk', 'best', 'regular', 'gone') then m.spend end desc nulls last,
              case when m.grp = 'came_back' then m.status_since end desc nulls last,
              case when m.grp = 'new' then coalesce(m.first_order_at, m.created_at) end desc nulls last,
              m.id
     limit v_lim offset v_off
  )
  select json_build_object(
    'engine', 'groups',
    'groups', (select json_build_object(
        'all', count(*),
        'best', count(*) filter (where grp = 'best'), 'regular', count(*) filter (where grp = 'regular'),
        'new', count(*) filter (where grp = 'new'), 'slipping', count(*) filter (where grp = 'slipping'),
        'at_risk', count(*) filter (where grp = 'at_risk'), 'came_back', count(*) filter (where grp = 'came_back'),
        'gone', count(*) filter (where grp = 'gone'),
        'cant_reach', count(*) filter (where cant_reach), 'no_address', count(*) filter (where no_address),
        'unhappy', count(*) filter (where unhappy)) from searched),
    'total', (select count(*) from matched),
    'rows', coalesce((select json_agg(json_build_object(
        'id', p.id, 'name', p.name, 'email', p.email, 'phone', p.phone,
        'address', p.address, 'city', p.city, 'state', p.state, 'zip', p.zip,
        'group', p.grp, 'visits', p.vis, 'total_spent', p.spend,
        'last_visit_at', p.lv, 'days_since', p.days_since,
        'usual_days', case when p.expected_interval is not null then round(p.expected_interval)::int end,
        'cant_reach', p.cant_reach, 'no_address', p.no_address, 'unhappy', p.unhappy,
        'reach', case when p.cant_reach then 'nocontact' when p.no_address then 'noaddress' else 'full' end)
      order by case when p.grp in ('slipping', 'at_risk', 'best', 'regular', 'gone') then p.spend end desc nulls last,
               case when p.grp = 'came_back' then p.status_since end desc nulls last,
               case when p.grp = 'new' then coalesce(p.first_order_at, p.created_at) end desc nulls last,
               p.id) from page p), '[]'::json)
  ) into result;
  return result;
end;
$function$;

revoke all on function public.clicktide_customer_groups(text, text, integer, integer) from public, anon;
grant execute on function public.clicktide_customer_groups(text, text, integer, integer) to authenticated;
