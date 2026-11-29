-- Customer-rhythm scenarios (2026-11-29). One throw-away transaction (ends with RESULT ... = rollback).
-- Each scenario = a made-up customer of the test business with a visit history ("days ago" list),
-- and what a business owner would EXPECT Clicktide to say about them today.
do $$
declare
  A uuid := '675f5e6d-2de0-43e3-91f9-8126b5e6967a';
  s record; cid bigint; d int; res jsonb := '[]'::jsonb; r record; tz text := 'America/New_York';
  rec bigint;
begin
  create temp table scn(k text, label text, days int[], expect text, why text) on commit drop;
  insert into scn values
  -- steady regulars at different speeds
  ('R1','Weekly regular, last visit 5 days ago',            array(select 5+7*g from generate_series(0,11) g),  'healthy',  'on schedule'),
  ('R2','Weekly regular, 10 days away',                     array(select 10+7*g from generate_series(0,11) g), 'healthy',  'a few days late is normal'),
  ('R3','Weekly regular, 2 weeks away',                     array(select 14+7*g from generate_series(0,11) g), 'drifting', 'missed a week'),
  ('R4','Weekly regular, a month away',                     array(select 30+7*g from generate_series(0,11) g), 'at_risk',  'missed 4 weeks'),
  ('R5','Monthly regular, 20 days away',                    array(select 20+30*g from generate_series(0,7) g), 'healthy',  'not due yet'),
  ('R6','Monthly regular, 50 days away',                    array(select 50+30*g from generate_series(0,7) g), 'drifting', 'missed one month'),
  ('R7','Monthly regular, 3 months away',                   array(select 90+30*g from generate_series(0,7) g), 'at_risk',  'missed 2+ months'),
  ('R8','Every-3-months regular, 100 days away',            array(select 100+90*g from generate_series(0,4) g),'healthy',  'just slightly past due'),
  ('R9','Every-3-months regular, 200 days away',            array(select 200+90*g from generate_series(0,4) g),'drifting', 'missed one cycle'),
  ('R10','Daily coffee regular, 3 days away',               array(select 3+g from generate_series(0,37) g),    'drifting', 'daily habit broken'),
  ('R11','Daily coffee regular, 2 weeks away',              array(select 14+g from generate_series(0,37) g),   'at_risk',  'habit clearly broken'),
  -- messy real life
  ('R12','Irregular customer (gaps 3-60 days), 10 days away',array[10,13,53,60,120,130],                        'healthy',  'irregular people get more slack'),
  ('R13','Irregular customer, 5 months away',               array[150,153,193,200,260,270],                     'at_risk',  'gone longer than any normal gap'),
  ('R14','Weekly regular who took a 4-month break last year, 10 days away',
                                                            array(select 10+7*g from generate_series(0,10) g) || array(select 200+7*g from generate_series(0,14) g),
                                                                                                                   'healthy',  'the break should not change their weekly rhythm'),
  ('R15','Summer-only customer (weekly Jun-Aug, 2 years), now November',
                                                            array(select 90+7*g from generate_series(0,13) g) || array(select 455+7*g from generate_series(0,13) g),
                                                                                                                   'seasonal', 'should be recognised as seasonal'),
  ('R16','Was weekly, slowed to every 3 weeks, 25 days away',
                                                            array[25,46,67,88] || array(select 95+7*g from generate_series(0,15) g),
                                                                                                                   'drifting', 'recent habit is every 3 weeks; 25 days is only a bit late'),
  ('R17','Was monthly, now weekly, 20 days away',           array(select 20+7*g from generate_series(0,9) g) || array(select 110+30*g from generate_series(0,9) g),
                                                                                                                   'drifting', 'new weekly habit broken, but within old monthly habit'),
  ('R18','Burst: 5 visits in one week, a year ago',         array[360,361,362,363,364],                         'at_risk',  'gone a year'),
  -- thin data
  ('R19','Only two visits (30 and 60 days ago)',            array[30,60],                                       'low',      'not enough history to be sure'),
  ('R20','One visit, 60 days ago',                          array[60],                                          'insufficient','no rhythm yet; not chased by default'),
  ('R21','Weekly regular with a bad future-dated visit',    array[-10] || array(select 5+7*g from generate_series(0,11) g),
                                                                                                                   'healthy',  'future date ignored');

  for s in select * from scn loop
    insert into customers(user_id,name,email,visits,total_spent,first_order_at,last_visit_at,last_order_at)
    values (A, 'Scn '||s.k, lower(s.k)||'@scenario.example', array_length(s.days,1), 40*array_length(s.days,1),
            now()-make_interval(days=>(select max(x) from unnest(s.days) x)),
            now()-make_interval(days=>(select min(x) from unnest(s.days) x where x >= 0)),
            now()-make_interval(days=>(select min(x) from unnest(s.days) x where x >= 0)))
    returning id into cid;
    foreach d in array s.days loop
      perform clicktide_record_visit(A, cid, now()-make_interval(days=>d), 40, 'pos', 'scn-'||s.k||'-'||d);
    end loop;
  end loop;

  -- Summary-only customer (POS gave totals, no visit-by-visit history): 10 visits over 300 days, 20 days away.
  insert into customers(user_id,name,email,visits,total_spent,first_order_at,last_visit_at,last_order_at)
  values (A,'Scn R22','r22@scenario.example',10,400,now()-interval '300 days',now()-interval '20 days',now()-interval '20 days');
  insert into scn values ('R22','Totals only from the POS (10 visits / 300 days), 20 days away', null, 'healthy', 'averages ~33 days, not due');

  -- Recovery: weekly regular goes quiet (at risk), then comes back yesterday.
  insert into customers(user_id,name,email,visits,total_spent,first_order_at,last_visit_at,last_order_at)
  values (A,'Scn R23','r23@scenario.example',12,480,now()-interval '110 days',now()-interval '33 days',now()-interval '33 days') returning id into rec;
  for d in 0..11 loop perform clicktide_record_visit(A, rec, now()-make_interval(days=>33+7*d), 40, 'pos', 'scn-R23-'||d); end loop;
  perform clicktide_refresh_rhythm(A);
  select status into r from customer_rhythm where customer_id = rec;
  res := res || jsonb_build_object('k','R23a','label','Weekly regular, a month away (before coming back)','expect','at_risk','got',r.status,'pass',r.status='at_risk');
  perform clicktide_record_visit(A, rec, now()-interval '1 day', 40, 'pos', 'scn-R23-back');
  update customers set visits = 13, last_visit_at = now()-interval '1 day', last_order_at = now()-interval '1 day' where id = rec;

  perform clicktide_refresh_rhythm(A);
  select status into r from customer_rhythm where customer_id = rec;
  res := res || jsonb_build_object('k','R23b','label','Same customer, came back yesterday','expect','recovered','got',r.status,'pass',r.status='recovered');

  for s in select * from scn order by length(k), k loop
    select cr.status, cr.confidence, cr.expected_interval iv, cr.drift_after_days da, cr.at_risk_after_days ra,
           cr.days_since ds, cr.seasonal_hint sh, cr.breaks_excluded be, cr.data_basis db, cr.interval_source src
      into r from customer_rhythm cr join customers c on c.id = cr.customer_id
     where c.user_id = A and c.name = 'Scn '||s.k;
    res := res || jsonb_build_object('k',s.k,'label',s.label,'expect',s.expect,'why',s.why,
      'got', r.status, 'conf', r.confidence, 'every', r.iv, 'late_after', r.da, 'at_risk_after', r.ra, 'days', r.ds,
      'seasonal', r.sh, 'breaks', r.be, 'basis', r.db, 'src', r.src,
      'pass', case s.expect when 'seasonal' then r.sh
                            when 'low' then r.confidence = 'low'
                            when 'insufficient' then r.confidence = 'insufficient'
                            else r.status = s.expect end);
  end loop;

  raise exception 'RESULT %', res;
end $$;
