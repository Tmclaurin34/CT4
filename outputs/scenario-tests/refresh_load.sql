-- Full rhythm refresh under load (2026-11-29). Adds N made-up customers (about 20 visits each) to the
-- test business inside ONE transaction, times clicktide_refresh_rhythm, then rolls everything back.
-- __N__ is replaced by the caller.
do $$
declare
  A uuid := '675f5e6d-2de0-43e3-91f9-8126b5e6967a';
  t0 timestamptz; t1 timestamptz; nv bigint; st jsonb;
begin
  -- The plan's customer cap (a trigger) would stop the test above 1,000; skip triggers for THIS session only
  -- (no table lock, rolled back with everything else).
  set local session_replication_role = replica;
  insert into customers(user_id,name,email,visits,total_spent,first_order_at,last_visit_at,last_order_at)
  select A, 'Load '||g, 'load'||g||'@scenario.example', 20, 800, now()-make_interval(days=>300), now()-make_interval(days=>(g % 60)), now()-make_interval(days=>(g % 60))
    from generate_series(1, __N__) g;
  insert into customer_visits(user_id, customer_id, visited_on, first_at, last_at, txn_count, amount, sources)
  select A, c.id, (current_date - (c.id % 60)::int - k * (7 + (c.id % 5)::int)), now(), now(), 1, 40, array['pos']
    from customers c cross join generate_series(0, 19) k
   where c.user_id = A and c.email like 'load%@scenario.example'
  on conflict do nothing;
  get diagnostics nv = row_count;
  t0 := clock_timestamp();
  st := clicktide_refresh_rhythm(A);
  t1 := clock_timestamp();
  raise exception 'RESULT % customers (+61 real), % visits, refresh % s, statuses %', __N__, nv, round(extract(epoch from t1 - t0)::numeric, 2), st->'statuses';
end $$;
