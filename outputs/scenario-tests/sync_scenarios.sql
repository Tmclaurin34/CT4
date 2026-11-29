-- POS sync + comeback credit scenarios (2026-11-29). One throw-away transaction (ends with RESULT = rollback).
-- Uses the real clicktide_pos_apply_orders (what platform-sync calls) and clicktide_winback_stats.
do $$
declare
  A uuid := '675f5e6d-2de0-43e3-91f9-8126b5e6967a';
  conn uuid := gen_random_uuid();
  res jsonb := '[]'::jsonb; j jsonb; j2 jsonb; c record; n int; cid bigint; camp bigint; w0 jsonb; w1 jsonb;
  o1 jsonb;
begin
  insert into platform_connections(id,user_id,platform,merchant_id,access_token,is_active,connected_at)
  values (conn, A, 'square', 'scn-merchant', 'scn-token', true, now());

  o1 := jsonb_build_array(jsonb_build_object('id','scn-ord-1','email','Sync.Test@Scenario.example','phone','+12125550177','name','Sync Test','amount',42.50,'at',(now()-interval '20 days')));

  -- Y1: the same order arrives twice (sync re-reads a page)
  j := clicktide_pos_apply_orders(conn, o1);
  j2 := clicktide_pos_apply_orders(conn, o1);
  select id, visits, total_spent into c from customers where user_id = A and lower(email) = 'sync.test@scenario.example';
  cid := c.id;
  res := res || jsonb_build_object('id','Y1','test','Same order synced twice','expect','1 visit, $42.50','got',c.visits||' visit(s), $'||c.total_spent||' (2nd run: '||coalesce(j2->>'duplicates','?')||' duplicate)','pass',c.visits=1 and c.total_spent=42.5);

  -- Y2: next order, phone written differently, no email
  j := clicktide_pos_apply_orders(conn, jsonb_build_array(jsonb_build_object('id','scn-ord-2','phone','(212) 555-0177','amount',30,'at',(now()-interval '10 days'))));
  select count(*) into n from customers where user_id = A and (lower(email) = 'sync.test@scenario.example' or phone like '%2125550177');
  select visits into c from customers where id = cid;
  res := res || jsonb_build_object('id','Y2','test','Next order has the phone typed differently, no email','expect','same customer, 2 visits','got',n||' customer(s), '||c.visits||' visits','pass',n=1 and c.visits=2);

  -- Y3: email with different case and spaces
  j := clicktide_pos_apply_orders(conn, jsonb_build_array(jsonb_build_object('id','scn-ord-3','email','  SYNC.TEST@scenario.EXAMPLE ','amount',20,'at',(now()-interval '8 days'))));
  select count(*) into n from customers where user_id = A and clicktide_email_norm(email) = 'sync.test@scenario.example';
  res := res || jsonb_build_object('id','Y3','test','Email in capitals with spaces','expect','same customer','got',n||' customer(s)','pass',n=1);

  -- Y4: two different orders on the same day
  j := clicktide_pos_apply_orders(conn, jsonb_build_array(
        jsonb_build_object('id','scn-ord-4a','email','sync.test@scenario.example','amount',10,'at',(now()-interval '5 days')),
        jsonb_build_object('id','scn-ord-4b','email','sync.test@scenario.example','amount',15,'at',(now()-interval '5 days' + interval '2 hours'))));
  select count(*) into n from customer_visits where customer_id = cid and visited_on = ((now()-interval '5 days') at time zone 'America/New_York')::date;
  select visits, total_spent into c from customers where id = cid;
  res := res || jsonb_build_object('id','Y4','test','Two orders on the same day','expect','1 visit day for rhythm, both amounts counted','got',n||' visit day, customer.visits='||c.visits||', $'||c.total_spent,'pass',n=1 and c.total_spent=117.5);

  -- Y5: a refund arrives as its own order with a negative amount
  j := clicktide_pos_apply_orders(conn, jsonb_build_array(jsonb_build_object('id','scn-refund-1','email','sync.test@scenario.example','amount',-15,'at',(now()-interval '1 day'))));
  select visits, total_spent, last_visit_at::date lv into c from customers where id = cid;
  select count(*) into n from customer_visits where customer_id = cid and visited_on = ((now()-interval '1 day') at time zone 'America/New_York')::date;
  res := res || jsonb_build_object('id','Y5','test','A refund arrives (-$15, new order id)','expect','money adjusted, NOT counted as a visit','got','visits='||c.visits||', $'||c.total_spent||', refund-day visit rows='||n||', last visit '||c.lv,'pass',n=0 and c.total_spent=102.5);

  -- Y6: a voided order
  j := clicktide_pos_apply_orders(conn, jsonb_build_array(jsonb_build_object('id','scn-void-1','email','sync.test@scenario.example','amount',60,'void',true,'at',(now()-interval '2 hours'))));
  select count(*) into n from customer_visits where customer_id = cid and visited_on = (now() at time zone 'America/New_York')::date;
  select total_spent into c from customers where id = cid;
  res := res || jsonb_build_object('id','Y6','test','A voided / cancelled order','expect','no visit, no money','got','today visit rows='||n||', $'||c.total_spent,'pass',n=0 and c.total_spent in (102.5,117.5));

  -- Y7: a delayed sync delivers an OLDER order after newer ones
  j := clicktide_pos_apply_orders(conn, jsonb_build_array(jsonb_build_object('id','scn-ord-old','email','sync.test@scenario.example','amount',25,'at',(now()-interval '60 days'))));
  select last_visit_at::date lv, first_order_at::date fo into c from customers where id = cid;
  res := res || jsonb_build_object('id','Y7','test','Delayed sync brings an older order last','expect','last visit stays the newest; first visit moves back','got','last '||c.lv||', first '||c.fo,'pass',c.lv >= (now()-interval '6 days')::date and c.fo <= (now()-interval '59 days')::date);

  -- Y8: order with no email and no phone
  j := clicktide_pos_apply_orders(conn, jsonb_build_array(jsonb_build_object('id','scn-anon','amount',9,'at',now())));
  res := res || jsonb_build_object('id','Y8','test','Cash order with no email or phone','expect','skipped, no customer','got',j::text,'pass',coalesce((j->>'failed')::int,0)=1 and coalesce((j->>'created')::int,0)=0);

  -- Y9: connection was disconnected mid-run
  update platform_connections set is_active = false where id = conn;
  j := clicktide_pos_apply_orders(conn, jsonb_build_array(jsonb_build_object('id','scn-late','email','late@scenario.example','amount',9,'at',now())));
  select count(*) into n from customers where user_id = A and email = 'late@scenario.example';
  res := res || jsonb_build_object('id','Y9','test','Owner disconnected the POS while a sync was running','expect','refused, nothing saved','got',coalesce(j->>'reason','?')||', '||n||' customer','pass',j->>'reason'='inactive' and n=0);
  update platform_connections set is_active = true where id = conn;

  -- K1-K3: who gets credit for a comeback (owner's "won back" numbers)
  perform set_config('request.jwt.claims', json_build_object('sub',A,'role','authenticated')::text, true);
  w0 := clicktide_winback_stats(30)::jsonb;
  insert into campaigns(user_id,name,trigger,status,campaign_type) values (A,'Scn WB credit','Win-back: drifting from their usual rhythm','paused','message_only') returning id into camp;
  -- K1: got a win-back 12 days ago, came back 3 days ago spending $80
  insert into customers(user_id,name,email,visits,total_spent,first_order_at,last_visit_at,last_order_at)
  values (A,'Scn Credit Yes','credit.yes@scenario.example',6,240,now()-interval '200 days',now()-interval '60 days',now()-interval '60 days') returning id into cid;
  insert into campaign_sends(user_id,campaign_id,customer_id,channel,status,sent_at) values (A,camp,cid,'email','sent',now()-interval '12 days');
  perform clicktide_pos_apply_orders(conn, jsonb_build_array(jsonb_build_object('id','scn-back-yes','email','credit.yes@scenario.example','amount',80,'at',(now()-interval '3 days'))));
  -- K2: came back on their own, never messaged
  insert into customers(user_id,name,email,visits,total_spent,first_order_at,last_visit_at,last_order_at)
  values (A,'Scn Credit No','credit.no@scenario.example',6,240,now()-interval '200 days',now()-interval '60 days',now()-interval '60 days');
  perform clicktide_pos_apply_orders(conn, jsonb_build_array(jsonb_build_object('id','scn-back-no','email','credit.no@scenario.example','amount',95,'at',(now()-interval '3 days'))));
  -- K3: came back BEFORE the message was sent
  insert into customers(user_id,name,email,visits,total_spent,first_order_at,last_visit_at,last_order_at)
  values (A,'Scn Credit Before','credit.before@scenario.example',6,240,now()-interval '200 days',now()-interval '60 days',now()-interval '60 days') returning id into cid;
  perform clicktide_pos_apply_orders(conn, jsonb_build_array(jsonb_build_object('id','scn-back-before','email','credit.before@scenario.example','amount',70,'at',(now()-interval '9 days'))));
  insert into campaign_sends(user_id,campaign_id,customer_id,channel,status,sent_at) values (A,camp,cid,'email','sent',now()-interval '5 days');
  w1 := clicktide_winback_stats(30)::jsonb;
  res := res || jsonb_build_object('id','K0','test','Won-back numbers before / after (raw)','expect','info','got',left(w0::text,160)||'  ->  '||left(w1::text,160),'pass',true);
  res := res || jsonb_build_object('id','K1','test','Messaged, then came back and spent $80','expect','+1 won back, +$80','got','won_back '||coalesce(w0->>'won_back','?')||'->'||coalesce(w1->>'won_back','?')||', revenue '||coalesce(w0->>'recovered_revenue','?')||'->'||coalesce(w1->>'recovered_revenue','?'),
    'pass', coalesce((w1->>'won_back')::int,0) - coalesce((w0->>'won_back')::int,0) = 1 and coalesce((w1->>'recovered_revenue')::numeric,0) - coalesce((w0->>'recovered_revenue')::numeric,0) = 80);
  res := res || jsonb_build_object('id','K2','test','Came back on their own / before any message','expect','NOT credited to Clicktide','got','covered by K1 delta (only +1 / +$80 allowed)','pass', coalesce((w1->>'won_back')::int,0) - coalesce((w0->>'won_back')::int,0) = 1);

  raise exception 'RESULT %', res;
end $$;
