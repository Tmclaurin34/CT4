-- Tenant isolation sweep (2026-11-29). For EVERY public table that has a user_id column, a signed-in
-- owner of business B tries to read business A's rows. Read-only; runs in one transaction that rolls back.
do $$
declare
  A uuid := '675f5e6d-2de0-43e3-91f9-8126b5e6967a';
  B uuid;
  t record; n bigint; mine bigint; res jsonb := '[]'::jsonb; outcome text;
begin
  select user_id into B from clicktide where user_id::text like 'bcf3570f%';
  for t in
    select c.table_name from information_schema.columns c
      join information_schema.tables tb on tb.table_schema = c.table_schema and tb.table_name = c.table_name and tb.table_type = 'BASE TABLE'
     where c.table_schema = 'public' and c.column_name = 'user_id' order by 1
  loop
    execute format('select count(*) from public.%I where user_id = $1', t.table_name) into mine using A;  -- as postgres: A's real row count
    begin
      perform set_config('request.jwt.claims', json_build_object('sub',B,'role','authenticated')::text, true);
      execute 'set local role authenticated';
      execute format('select count(*) from public.%I where user_id = $1', t.table_name) into n using A;
      execute 'reset role';
      outcome := n || ' of ' || mine || ' visible';
    exception when others then
      execute 'reset role';
      n := 0; outcome := 'denied (' || left(sqlerrm, 40) || ')';
    end;
    res := res || jsonb_build_object('table', t.table_name, 'a_rows', mine, 'seen_by_b', n, 'outcome', outcome, 'pass', n = 0);
  end loop;
  raise exception 'RESULT %', res;
end $$;
