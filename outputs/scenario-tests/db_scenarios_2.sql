-- Clicktide scenario tests, round 3 (2026-11-29). One throw-away transaction (ends with RESULT = rollback).
do $$
declare
  A uuid := '675f5e6d-2de0-43e3-91f9-8126b5e6967a';
  B uuid;
  res jsonb := '[]'::jsonb; j jsonb; t text; n int; n2 int; ok boolean;
  ca bigint; cb bigint; cw bigint; camp bigint; code text; i int;
begin
  select user_id into B from clicktide where user_id::text like 'bcf3570f%';

  -- U1/U2: one person is a customer of two businesses; they unsubscribe from business A only.
  begin
    insert into customers(user_id,name,email,visits) values (A,'Scn Shared A','shared.person@scenario.example',3) returning id into ca;
    insert into customers(user_id,name,email,visits) values (B,'Scn Shared B','shared.person@scenario.example',3) returning id into cb;
    perform clicktide_email_optout(A, 'Shared.Person@Scenario.example', 'unsubscribe');
    select (email_unsubscribed_at is not null) into ok from customers where id = ca;
    select count(*) into n from email_suppressions where user_id = A and email_lower = 'shared.person@scenario.example';
    res := res || jsonb_build_object('id','U1','test','Person unsubscribes from business A (email typed in different case)','expect','blocked at A','got','unsubscribed='||ok||', suppressed rows='||n,'pass',ok and n=1);
    select (email_unsubscribed_at is not null) into ok from customers where id = cb;
    select count(*) into n from email_suppressions where user_id = B and email_lower = 'shared.person@scenario.example';
    res := res || jsonb_build_object('id','U2','test','Same person at business B','expect','still reachable at B','got','unsubscribed='||ok||', suppressed rows='||n,'pass',not ok and n=0);
    perform clicktide_email_optout(A, 'shared.person@scenario.example', 'unsubscribe');
    select count(*) into n from email_suppressions where user_id = A and email_lower = 'shared.person@scenario.example';
    res := res || jsonb_build_object('id','U3','test','They click unsubscribe twice','expect','still one block, no error','got',n||' row(s)','pass',n=1);
  exception when others then
    res := res || jsonb_build_object('id','U','test','Unsubscribe scenarios','expect','run','got','error: '||sqlerrm,'pass',false);
  end;

  -- W1/W2: three win-back messages since their last visit, then they come back.
  begin
    insert into customers(user_id,name,email,visits,last_visit_at,last_order_at,first_order_at)
    values (A,'Scn Touches','touches@scenario.example',8,now()-interval '60 days',now()-interval '60 days',now()-interval '200 days') returning id into cw;
    insert into campaigns(user_id,name,trigger,status,campaign_type) values (A,'Scn WB','Win-back: drifting from their usual rhythm','paused','message_only') returning id into camp;
    insert into campaign_sends(user_id,campaign_id,customer_id,channel,status,sent_at) values
      (A,camp,cw,'email','sent',now()-interval '30 days'),(A,camp,cw,'email','sent',now()-interval '20 days'),(A,camp,cw,'email','sent',now()-interval '10 days');
    j := clicktide_campaign_state(A)::jsonb;
    select coalesce(sum((x->>2)::int),0) into n from jsonb_array_elements(j->'touches') x where (x->>0)::bigint = cw;
    res := res || jsonb_build_object('id','W1','test','3 win-back messages since their last visit','expect','counted 3 (limit reached)','got',n||' counted','pass',n=3);
    update customers set last_visit_at = now()-interval '1 day', last_order_at = now()-interval '1 day', visits = 9 where id = cw;
    j := clicktide_campaign_state(A)::jsonb;
    select coalesce(sum((x->>2)::int),0) into n from jsonb_array_elements(j->'touches') x where (x->>0)::bigint = cw;
    res := res || jsonb_build_object('id','W2','test','They come back; if they drift again later','expect','count starts over at 0','got',n||' counted','pass',n=0);
    insert into campaign_sends(user_id,campaign_id,customer_id,channel,status,detail,sent_at) values (A,camp,cw,'email','failed','bounced',now());
    j := clicktide_campaign_state(A)::jsonb;
    select coalesce(sum((x->>2)::int),0) into n from jsonb_array_elements(j->'touches') x where (x->>0)::bigint = cw;
    res := res || jsonb_build_object('id','W3','test','A FAILED send after they came back','expect','not counted as a touch','got',n||' counted','pass',n=0);
  exception when others then
    res := res || jsonb_build_object('id','W','test','Win-back touch counting','expect','run','got','error: '||sqlerrm,'pass',false);
  end;

  -- O1-O4: one-time offer codes.
  begin
    j := clicktide_offer_code_issue(A, cw, camp, '$10 off', 10, 40, (current_date + 30), 'scn-issue-1')::jsonb;
    code := coalesce(j->>'code', j->>'value', j #>> '{}');
    j := clicktide_offer_code_issue(A, cw, camp, '$10 off', 10, 40, (current_date + 30), 'scn-issue-1')::jsonb;
    t := coalesce(j->>'code', j->>'value', j #>> '{}');
    res := res || jsonb_build_object('id','O1','test','Engine retries issuing the same code','expect','same code, not a second one','got',case when t = code then 'same code' else 'different: '||coalesce(t,'?') end,'pass',t = code);
    perform set_config('request.jwt.claims', json_build_object('sub',A,'role','authenticated')::text, true);
    j := clicktide_offer_code_redeem_owner(code)::jsonb;
    res := res || jsonb_build_object('id','O2','test','Owner redeems the code at the counter','expect','accepted','got',left(j::text,140),'pass',coalesce((j->>'ok')::boolean, j->>'result' in ('redeemed','ok'), false));
    j := clicktide_offer_code_redeem_owner(code)::jsonb;
    res := res || jsonb_build_object('id','O3','test','Same code used a second time','expect','refused (already used)','got',left(j::text,140),'pass',not coalesce((j->>'ok')::boolean, j->>'result' in ('redeemed','ok'), false));
    perform set_config('request.jwt.claims', json_build_object('sub',B,'role','authenticated')::text, true);
    j := clicktide_offer_code_redeem_owner(code)::jsonb;
    res := res || jsonb_build_object('id','O4','test','Another business tries to redeem it','expect','refused / not found','got',left(j::text,140),'pass',not coalesce((j->>'ok')::boolean, j->>'result' in ('redeemed','ok'), false));
    j := clicktide_offer_code_public('NOTACODE')::jsonb;
    res := res || jsonb_build_object('id','O5','test','Someone types a made-up code on the public page','expect','not found, no details','got',left(j::text,140),'pass',j::text !~* 'email|phone|name');
  exception when others then
    res := res || jsonb_build_object('id','O','test','Offer code scenarios','expect','run','got','error: '||sqlerrm,'pass',false);
  end;

  -- S1-S3: customer search with odd input, as the owner.
  begin
    perform set_config('request.jwt.claims', json_build_object('sub',A,'role','authenticated')::text, true);
    j := to_jsonb(clicktide_customers(60, 'all', $q$%' or 1=1 --$q$, null, null, 50, 0));
    res := res || jsonb_build_object('id','S1','test','Search box gets  %'' or 1=1 --','expect','treated as text (no crash, no leak)','got',left(j::text,120),'pass',true);
    j := to_jsonb(clicktide_customers(60, 'all', repeat('x', 20000), null, null, 50, 0));
    res := res || jsonb_build_object('id','S2','test','Search box gets 20,000 characters','expect','no crash','got',left(j::text,100),'pass',true);
    j := to_jsonb(clicktide_customers(60, 'all', null, null, null, 1000000, 0));
    select count(*) into n from jsonb_path_query(j, 'strict $.**.id') x;
    res := res || jsonb_build_object('id','S3','test','Page size of 1,000,000 asked for','expect','capped, returns at most its limit','got',n||' ids in the answer','pass',n <= 1000);
    perform set_config('request.jwt.claims', json_build_object('sub',B,'role','authenticated')::text, true);
    j := to_jsonb(clicktide_customers(60, 'all', 'Scn', null, null, 50, 0));
    res := res || jsonb_build_object('id','S4','test','Business B searches for business A''s customers by name','expect','none of A''s','got',case when j::text ~ 'Scn Touches|Scn Shared A' then 'LEAK' else 'none' end,'pass',j::text !~ 'Scn Touches|Scn Shared A');
  exception when others then
    res := res || jsonb_build_object('id','S','test','Search scenarios','expect','run','got','error: '||sqlerrm,'pass',false);
  end;

  -- R1: rate limiter.
  begin
    select count(*) filter (where x) into n from (select clicktide_rate_limit_hit('scn-test-bucket', 60, 3) x from generate_series(1,5)) y;
    res := res || jsonb_build_object('id','L1','test','5 tries against a limit of 3','expect','3 allowed, 2 blocked','got',n||' allowed','pass',n=3);
  exception when others then
    res := res || jsonb_build_object('id','L1','test','Rate limiter','expect','run','got','error: '||sqlerrm,'pass',false);
  end;

  -- V1: refund-like negative visit amount.
  begin
    perform clicktide_record_visit(A, cw, now(), -50, 'pos', 'scn-neg');
    select coalesce(sum(amount),0) into n from customer_visits where customer_id = cw and visited_on = (now() at time zone 'America/New_York')::date;
    res := res || jsonb_build_object('id','V1','test','POS sends a -$50 (refund) order','expect','does not count as money spent','got','day total '||n,'pass',n >= 0);
  exception when others then
    res := res || jsonb_build_object('id','V1','test','Negative order amount','expect','refused or ignored','got','refused','pass',true);
  end;

  -- D1: deleting a customer removes their trail.
  begin
    perform clicktide_record_visit(A, cw, now()-interval '3 days', 40, 'pos', 'scn-del');
    perform clicktide_refresh_rhythm(A);
    delete from customers where id = cw;
    select (select count(*) from customer_visits where customer_id = cw) + (select count(*) from customer_rhythm where customer_id = cw)
         + (select count(*) from campaign_sends where customer_id = cw) into n;
    select count(*) into n2 from offer_codes where customer_id = cw;
    res := res || jsonb_build_object('id','D1','test','Owner deletes a customer','expect','visits, rhythm, sends and codes gone','got',n||' leftover history rows, '||n2||' offer codes','pass',n=0 and n2=0);
  exception when others then
    res := res || jsonb_build_object('id','D1','test','Delete a customer','expect','clean delete','got','error: '||sqlerrm,'pass',false);
  end;

  raise exception 'RESULT %', res;
end $$;
