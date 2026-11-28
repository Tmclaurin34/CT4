-- Two-step verification before big wallet spending (owner-approved 2026-11-28).
--
-- A stolen business login can't withdraw money (there is no cash-out; refunds only go back to the
-- card that paid), but it could spend the prepaid wallet on gifts shipped to an address the thief
-- types in. So once a business has sent more than $50 of gifts BY HAND in the last 24 hours, the
-- next manual send needs a session that passed two-step verification (aal2). An owner who hasn't
-- set up two-step is asked to turn it on first.
--
-- Called by printify/gelato/customcat-fulfill-gift for MANUAL sends only, before anything is
-- claimed or charged. Exempt: automatic campaign sends (cron) and Shopify-billed businesses
-- (their spending beyond prepaid goes on the Shopify invoice, and Shopify-provisioned accounts
-- sign in from the Shopify admin).
--
-- Returns {ok:true, ...} or {ok:false, code:'mfa_required'|'mfa_setup_required', spent, limit}.
-- service_role only.

create or replace function public.clicktide_gift_spend_gate(p_user uuid, p_amount numeric, p_aal text)
returns jsonb
language plpgsql
stable
security definer
set search_path to ''
as $$
declare
  c_limit constant numeric := 50;
  v_spent numeric;
  v_has_factor boolean;
begin
  if p_user is null then
    raise exception 'user is required';
  end if;

  if exists (select 1 from public.clicktide k where k.user_id = p_user and k.billing_provider = 'shopify') then
    return jsonb_build_object('ok', true, 'exempt', 'shopify_billed');
  end if;

  select coalesce(sum(g.amount), 0) into v_spent
    from public.gift_send_claims g
   where g.user_id = p_user
     and g.origin = 'manual'
     and g.status in ('pending', 'placed')
     and g.created_at > now() - interval '24 hours';

  if v_spent + greatest(coalesce(p_amount, 0), 0) <= c_limit then
    return jsonb_build_object('ok', true, 'spent', v_spent, 'limit', c_limit);
  end if;

  if coalesce(p_aal, '') = 'aal2' then
    return jsonb_build_object('ok', true, 'spent', v_spent, 'limit', c_limit, 'verified', true);
  end if;

  select exists (select 1 from auth.mfa_factors f where f.user_id = p_user and f.status = 'verified')
    into v_has_factor;

  return jsonb_build_object(
    'ok', false,
    'code', case when v_has_factor then 'mfa_required' else 'mfa_setup_required' end,
    'spent', v_spent,
    'limit', c_limit);
end;
$$;

revoke all on function public.clicktide_gift_spend_gate(uuid, numeric, text) from public, anon, authenticated;
grant execute on function public.clicktide_gift_spend_gate(uuid, numeric, text) to service_role;
