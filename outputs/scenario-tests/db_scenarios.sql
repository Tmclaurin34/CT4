-- Clicktide scenario tests (2026-11-29). Runs as ONE transaction that always rolls back
-- (it ends by raising RESULT ...), so nothing is saved. Each test runs in its own sub-block.
do $$
declare
  A uuid := '675f5e6d-2de0-43e3-91f9-8126b5e6967a';   -- test business (attacker in the security tests)
  B uuid := 'bcf3570f-0000-0000-0000-000000000000';   -- replaced below with the real Shopify install-test id
  W uuid;                                               -- website business for wallet tests
  res jsonb := '[]'::jsonb;
  n int; t text; j jsonb; bal0 numeric; bal1 numeric;
  cx bigint; cy bigint; cz bigint; cw bigint; cv bigint; camp bigint;
  d int;
  procedure_ok boolean;
begin
  select user_id into B from clicktide where user_id::text like 'bcf3570f%';
  select user_id into W from clicktide where user_id::text like '1540daa6%';

  -- ---------- A. Security: an owner acting against another business ----------
  begin
    perform set_config('request.jwt.claims', json_build_object('sub',A,'role','authenticated')::text, true);
    execute 'set local role authenticated';
    select count(*) into n from customers where user_id = B;
    execute 'reset role';
    res := res || jsonb_build_object('id','A1','test','Owner reads another business''s customers','expect','0 rows','got',n||' rows','pass',n=0);
  exception when others then execute 'reset role';
    res := res || jsonb_build_object('id','A1','test','Owner reads another business''s customers','expect','0 rows','got','error: '||sqlerrm,'pass',true);
  end;

  begin
    execute 'set local role authenticated';
    update customers set name = name where user_id = B;
    get diagnostics n = row_count;
    execute 'reset role';
    res := res || jsonb_build_object('id','A2','test','Owner edits another business''s customer','expect','0 changed','got',n||' changed','pass',n=0);
  exception when others then execute 'reset role';
    res := res || jsonb_build_object('id','A2','test','Owner edits another business''s customer','expect','0 changed','got','error: '||sqlerrm,'pass',true);
  end;

  begin
    execute 'set local role authenticated';
    insert into campaigns(user_id,name,trigger,status) values (B,'evil','Welcome — New Customer','active');
    execute 'reset role';
    res := res || jsonb_build_object('id','A3','test','Owner creates a campaign inside another business','expect','refused','got','inserted','pass',false);
  exception when others then execute 'reset role';
    res := res || jsonb_build_object('id','A3','test','Owner creates a campaign inside another business','expect','refused','got','refused','pass',true);
  end;

  begin
    execute 'set local role authenticated';
    update clicktide set plan = 'Scale', stripe_subscription_status = 'active' where user_id = A;
    execute 'reset role';
    select plan||'/'||coalesce(stripe_subscription_status,'') into t from clicktide where user_id = A;
    res := res || jsonb_build_object('id','A4','test','Owner gives themselves the Scale plan','expect','unchanged (Growth/trialing)','got',t,'pass',t='Growth/trialing');
  exception when others then execute 'reset role';
    res := res || jsonb_build_object('id','A4','test','Owner gives themselves the Scale plan','expect','refused','got','refused','pass',true);
  end;

  begin
    execute 'set local role authenticated';
    insert into wallet(user_id, amount, balance, transaction_type, "desc") values (A, 500, 500, 'topup', 'free money');
    execute 'reset role';
    res := res || jsonb_build_object('id','A5','test','Owner adds $500 to their own wallet','expect','refused','got','inserted','pass',false);
  exception when others then execute 'reset role';
    res := res || jsonb_build_object('id','A5','test','Owner adds $500 to their own wallet','expect','refused','got','refused','pass',true);
  end;

  begin
    execute 'set local role authenticated';
    select count(access_token) into n from platform_connections;
    execute 'reset role';
    res := res || jsonb_build_object('id','A6','test','Owner reads POS connection keys','expect','refused','got','read '||n,'pass',false);
  exception when others then execute 'reset role';
    res := res || jsonb_build_object('id','A6','test','Owner reads POS connection keys','expect','refused','got','refused','pass',true);
  end;

  begin
    execute 'set local role authenticated';
    delete from customers where user_id = B;
    get diagnostics n = row_count;
    execute 'reset role';
    res := res || jsonb_build_object('id','A7','test','Owner deletes another business''s customers','expect','0 deleted','got',n||' deleted','pass',n=0);
  exception when others then execute 'reset role';
    res := res || jsonb_build_object('id','A7','test','Owner deletes another business''s customers','expect','0 deleted','got','refused','pass',true);
  end;

  -- 2-step login: a verified factor on the account, signed in WITHOUT the code (aal1) vs WITH it (aal2).
  begin
    insert into auth.mfa_factors(id, user_id, friendly_name, factor_type, status, created_at, updated_at)
    values (gen_random_uuid(), A, 'scenario-test', 'totp', 'verified', now(), now());
    perform set_config('request.jwt.claims', json_build_object('sub',A,'role','authenticated','aal','aal1')::text, true);
    j := clicktide_plan_estimate()::jsonb;
    execute 'set local role authenticated';
    select count(*) into n from customers where user_id = A;
    execute 'reset role';
    res := res || jsonb_build_object('id','A8','test','2-step on, signed in without the code','expect','plan data + customers refused','got',coalesce(j->>'error','data')||', '||n||' customers visible','pass',(j->>'error')='mfa_required' and n=0);
    perform set_config('request.jwt.claims', json_build_object('sub',A,'role','authenticated','aal','aal2')::text, true);
    j := clicktide_plan_estimate()::jsonb;
    execute 'set local role authenticated';
    select count(*) into n from customers where user_id = A;
    execute 'reset role';
    res := res || jsonb_build_object('id','A9','test','2-step on, signed in WITH the code','expect','works','got',coalesce(j->>'error','data ok')||', '||n||' customers visible','pass',j->>'error' is null and n>0);
    delete from auth.mfa_factors where friendly_name = 'scenario-test' and user_id = A;
  exception when others then execute 'reset role';
    res := res || jsonb_build_object('id','A8','test','2-step login checks','expect','run','got','error: '||sqlerrm,'pass',false);
  end;

  begin
    perform set_config('request.jwt.claims', '{"role":"anon"}', true);
    execute 'set local role anon';
    j := clicktide_member_summary()::jsonb;
    execute 'reset role';
    res := res || jsonb_build_object('id','A10','test','Signed-out visitor asks for member numbers','expect','refused','got',j::text,'pass',false);
  exception when others then execute 'reset role';
    res := res || jsonb_build_object('id','A10','test','Signed-out visitor asks for member numbers','expect','refused','got','refused','pass',true);
  end;

  -- ---------- B. Money ----------
  begin
    bal0 := clicktide_wallet_balance(W);
    j := clicktide_wallet_apply(W, -(coalesce(bal0,0) + 250), 'gift_debit', 'scenario: gift bigger than balance', 'scenario', 'scenario-over-'||gen_random_uuid());
    bal1 := clicktide_wallet_balance(W);
    res := res || jsonb_build_object('id','B1','test','Gift costs more than the wallet holds','expect','refused, balance unchanged','got',j::text||' balance '||bal0||'→'||bal1,'pass',coalesce((j->>'ok')::boolean,false)=false and bal0=bal1);
  exception when others then
    res := res || jsonb_build_object('id','B1','test','Gift costs more than the wallet holds','expect','refused','got','error: '||sqlerrm,'pass',true);
  end;

  begin
    bal0 := clicktide_wallet_balance(W);
    perform clicktide_wallet_apply(W, 25, 'topup', 'scenario top-up', 'scenario', 'scenario-dup-key');
    j := clicktide_wallet_apply(W, 25, 'topup', 'scenario top-up (retry)', 'scenario', 'scenario-dup-key');
    bal1 := clicktide_wallet_balance(W);
    res := res || jsonb_build_object('id','B2','test','Same $25 top-up arrives twice (retry)','expect','counted once (+25)','got','+'||(bal1-bal0)||', second call duplicate='||coalesce(j->>'duplicate','false'),'pass',bal1-bal0=25);
  exception when others then
    res := res || jsonb_build_object('id','B2','test','Same top-up arrives twice','expect','counted once','got','error: '||sqlerrm,'pass',false);
  end;

  begin
    j := clicktide_wallet_apply(W, 25, 'gift_debit', 'scenario: positive debit', 'scenario', null);
    res := res || jsonb_build_object('id','B3','test','A "debit" that would ADD money','expect','refused','got',j::text,'pass',coalesce((j->>'ok')::boolean,false)=false);
  exception when others then
    res := res || jsonb_build_object('id','B3','test','A "debit" that would ADD money','expect','refused','got','error','pass',true);
  end;

  -- ---------- C. Retention engine: customers' own rhythm ----------
  begin
    insert into customers(user_id,name,email,visits,total_spent,first_order_at,last_visit_at,last_order_at)
    values (A,'Scn Weekly','scn.weekly@example.com',10,400,now()-interval '84 days',now()-interval '21 days',now()-interval '21 days') returning id into cx;
    insert into customers(user_id,name,email,visits,total_spent,first_order_at,last_visit_at,last_order_at)
    values (A,'Scn Quarterly','scn.quarter@example.com',5,500,now()-interval '381 days',now()-interval '21 days',now()-interval '21 days') returning id into cy;
    insert into customers(user_id,name,email,visits,total_spent,first_order_at,last_visit_at,last_order_at)
    values (A,'Scn OneVisit','scn.one@example.com',1,40,now()-interval '60 days',now()-interval '60 days',now()-interval '60 days') returning id into cz;
    insert into customers(user_id,name,email,visits,total_spent,first_order_at,last_visit_at,last_order_at)
    values (A,'Scn Returned','scn.back@example.com',9,360,now()-interval '90 days',now()-interval '2 days',now()-interval '2 days') returning id into cw;
    insert into customers(user_id,name,email,visits,total_spent,first_order_at,last_visit_at,last_order_at)
    values (A,'Scn Regular','scn.reg@example.com',9,360,now()-interval '58 days',now()-interval '2 days',now()-interval '2 days') returning id into cv;

    for d in 0..9 loop perform clicktide_record_visit(A, cx, now()-make_interval(days=>21+7*d), 40, 'pos', 'scn-x-'||d); end loop;
    for d in 0..4 loop perform clicktide_record_visit(A, cy, now()-make_interval(days=>21+90*d), 100, 'pos', 'scn-y-'||d); end loop;
    perform clicktide_record_visit(A, cz, now()-interval '60 days', 40, 'pos', 'scn-z-0');
    -- "Returned": weekly, went quiet for 5 weeks, got a win-back 10 days ago, came back 2 days ago.
    for d in 0..7 loop perform clicktide_record_visit(A, cw, now()-make_interval(days=>40+7*d), 40, 'pos', 'scn-w-'||d); end loop;
    perform clicktide_record_visit(A, cw, now()-interval '2 days', 40, 'pos', 'scn-w-back');
    for d in 0..8 loop perform clicktide_record_visit(A, cv, now()-make_interval(days=>2+7*d), 40, 'pos', 'scn-v-'||d); end loop;
    insert into campaigns(user_id,name,trigger,status,campaign_type) values (A,'Scn win-back','Win-back: drifting from their usual rhythm','paused','message_only') returning id into camp;
    insert into campaign_sends(user_id,campaign_id,customer_id,channel,status,sent_at) values (A,camp,cw,'email','sent',now()-interval '10 days');

    -- same-day double scan
    perform clicktide_record_visit(A, cv, now()-interval '2 days' + interval '1 hour', 0, 'checkin', null);
    select count(*) into n from customer_visits where customer_id = cv and visited_on = ((now()-interval '2 days') at time zone 'America/New_York')::date;
    res := res || jsonb_build_object('id','C5','test','Customer scans twice the same day','expect','1 visit that day','got',n||' visit rows','pass',n=1);

    perform clicktide_refresh_rhythm(A);
    select status into t from customer_rhythm where customer_id = cx;
    res := res || jsonb_build_object('id','C1','test','Weekly regular, 3 weeks away','expect','drifting or at risk','got',t,'pass',t in ('drifting','at_risk'));
    select status into t from customer_rhythm where customer_id = cy;
    res := res || jsonb_build_object('id','C2','test','Every-3-months regular, 3 weeks away','expect','healthy (not chased)','got',t,'pass',t='healthy');
    select status||'/'||confidence into t from customer_rhythm where customer_id = cz;
    res := res || jsonb_build_object('id','C3','test','One-visit customer, 2 months away','expect','no personal rhythm (not chased by default)','got',t,'pass',t like '%insufficient%');
    select status||'/'||coalesce(reason,'') into t from customer_rhythm where customer_id = cw;
    res := res || jsonb_build_object('id','C4','test','Came back after a win-back message','expect','recovered (credited to win-back)','got',left(t,120),'pass',t like 'recovered%');
    select status into t from customer_rhythm where customer_id = cv;
    res := res || jsonb_build_object('id','C6','test','Regular who never left','expect','healthy, no credit','got',t,'pass',t='healthy');
  exception when others then
    res := res || jsonb_build_object('id','C','test','Retention engine scenarios','expect','run','got','error: '||sqlerrm,'pass',false);
  end;

  raise exception 'RESULT %', res;
end $$;
