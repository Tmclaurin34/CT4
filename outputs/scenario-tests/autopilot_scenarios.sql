-- Win-back autopilot scenarios (2026-11-29). Runs inside one transaction that is always rolled back
-- (the block ends with raise exception 'RESULT ...'), so nothing is left behind.
-- Made-up barber: 30 regulars every 14 days who stopped 50 days ago, 10 on schedule, $40 a visit.
do $$
declare
  u1 uuid := gen_random_uuid();
  u2 uuid := gen_random_uuid();
  t0 timestamptz := now();
  ids bigint[] := '{}';
  cid bigint; i int; k int;
  c_msg bigint; c_card bigint; c_gift bigint;
  r json; out jsonb := '{}'::jsonb;
  n int; s text;
begin
  set local session_replication_role = replica;   -- skip plan-cap / profile guard triggers for the fake rows

  insert into clicktide (user_id, business_name, business_type, plan, email)
  values (u1, 'Autopilot Test Barber', 'barber', 'Growth', 'autopilot-test@example.invalid');
  insert into platform_connections (user_id, platform, merchant_id, access_token, is_active, connected_at,
                                    sync_backfill_done_at, last_synced_at, sync_status)
  values (u1, 'square', 'TEST-AP', 'not-a-token', true, t0 - interval '2 days', t0 - interval '1 day', t0 + interval '60 days', 'ok');  -- keeps syncing while the test moves time forward

  for i in 1..40 loop
    insert into customers (user_id, name, email, visits, total_spent)
    values (u1, 'AP Customer ' || i, 'ap' || i || '@example.invalid', 6, 240) returning id into cid;
    ids := ids || cid;
    for k in 0..5 loop
      insert into customer_visits (user_id, customer_id, visited_on, first_at, last_at, txn_count, amount)
      values (u1, cid,
              (t0 - ((case when i <= 30 then 50 else 5 end) + k * 14) * interval '1 day')::date,
              t0 - ((case when i <= 30 then 50 else 5 end) + k * 14) * interval '1 day',
              t0 - ((case when i <= 30 then 50 else 5 end) + k * 14) * interval '1 day', 1, 40);
    end loop;
  end loop;

  -- 1. Test mode right after the first sync: says what it would do, changes nothing.
  r := clicktide_autopilot_tick(false, t0, u1);
  select count(*) into n from customer_rhythm where user_id = u1;
  out := out || jsonb_build_object('1_dry_rhythm_rows', n,
    '1_dry_state', (select status from autopilot_state where user_id = u1),
    '1_dry_log', (select string_agg(kind || case when dry_run then '(test)' else '' end, ',') from autopilot_log where user_id = u1));

  -- 2. Live: rhythm learned at once, plan ready.
  r := clicktide_autopilot_tick(true, t0, u1);
  select count(*) into n from customer_rhythm where user_id = u1;
  out := out || jsonb_build_object('2_rhythm_rows', n,
    '2_slipping', (select count(*) from customer_rhythm where user_id = u1 and status in ('drifting', 'at_risk')),
    '2_state', (select status from autopilot_state where user_id = u1),
    '2_ready_msg', (select message from autopilot_log where user_id = u1 and kind = 'plan_ready' and not dry_run));

  -- 3. Reminders: day 4 (1st), day 5 (none), day 8 (2nd), day 12 (none, stops).
  r := clicktide_autopilot_tick(true, t0 + interval '4 days', u1);
  r := clicktide_autopilot_tick(true, t0 + interval '5 days', u1);
  r := clicktide_autopilot_tick(true, t0 + interval '8 days', u1);
  r := clicktide_autopilot_tick(true, t0 + interval '12 days', u1);
  out := out || jsonb_build_object('3_reminders', (select count(*) from autopilot_log where user_id = u1 and kind = 'reminder' and not dry_run),
    '3_reminders_sent', (select reminders_sent from autopilot_state where user_id = u1));

  -- 4. Owner taps Start (the dashboard installs the Playbook campaigns).
  insert into campaigns (user_id, name, trigger, campaign_type, status, created_at)
  values (u1, 'Playbook: Rhythm friendly message', 'Win-back: drifting from their usual rhythm', 'message_only', 'active', t0 + interval '13 days')
  returning id into c_msg;
  insert into campaigns (user_id, name, trigger, campaign_type, status, created_at)
  values (u1, 'Playbook: Rhythm postcard', 'Win-back: at risk, well past their usual rhythm', 'postcard', 'active', t0 + interval '13 days')
  returning id into c_card;
  insert into campaigns (user_id, name, trigger, campaign_type, status, gift_cost, created_at)
  values (u1, 'Playbook: Rhythm thank-you gift', 'Win-back: at risk, still away after the postcard', 'physical_gift', 'active', 12, t0 + interval '13 days')
  returning id into c_gift;
  r := clicktide_autopilot_tick(true, t0 + interval '13 days', u1);
  out := out || jsonb_build_object('4_state', (select status from autopilot_state where user_id = u1),
    '4_started_msg', (select message from autopilot_log where user_id = u1 and kind = 'started' and not dry_run));

  -- 5. Results: postcards to customers 1-20 (only #1 came back), gifts to 21-40 (16 came back). Judged at day 43 (30 days after Start, when the hourly job first reviews).
  for i in 1..40 loop
    insert into campaign_sends (user_id, campaign_id, customer_id, channel, status, sent_at)
    values (u1, case when i <= 20 then c_card else c_gift end, ids[i], case when i <= 20 then 'postcard' else 'gift' end,
            'sent', t0 + interval '15 days');
    insert into campaign_sends (user_id, campaign_id, customer_id, channel, status, sent_at)
    values (u1, c_msg, ids[i], 'email', 'sent', t0 + interval '14 days');
    if i = 1 or i between 21 and 36 then
      insert into customer_visits (user_id, customer_id, visited_on, first_at, last_at, txn_count, amount)
      values (u1, ids[i], (t0 + interval '24 days')::date, t0 + interval '24 days', t0 + interval '24 days', 1, 40);
    end if;
  end loop;
  -- Test mode first: nothing paused.
  r := clicktide_autopilot_tick(false, t0 + interval '43 days', u1);
  out := out || jsonb_build_object('5_dry_postcard_status', (select status from campaigns where id = c_card),
    '5_dry_would_pause', (select count(*) from autopilot_log where user_id = u1 and kind = 'step_paused' and dry_run));
  r := clicktide_autopilot_tick(true, t0 + interval '43 days', u1);
  out := out || jsonb_build_object('5_postcard_status', (select status from campaigns where id = c_card),
    '5_gift_status', (select status from campaigns where id = c_gift),
    '5_message_status', (select status from campaigns where id = c_msg),
    '5_pause_msg', (select message from autopilot_log where user_id = u1 and kind = 'step_paused' and not dry_run),
    '5_state_after', (select status from autopilot_state where user_id = u1));

  -- 6. Monthly review (started day 13, so due on day 43).
  out := out || jsonb_build_object('6_review_msg', (select message from autopilot_log where user_id = u1 and kind = 'review' and not dry_run));

  -- 7. Connection breaks, then is fixed.
  update platform_connections set sync_status = 'error', sync_fail_count = 4, sync_error = 'token expired' where user_id = u1;
  r := clicktide_autopilot_tick(true, t0 + interval '51 days', u1);
  out := out || jsonb_build_object('7_attention', (select needs_attention from autopilot_state where user_id = u1),
    '7_attention_msg', (select message from autopilot_log where user_id = u1 and kind = 'needs_attention' and not dry_run));
  update platform_connections set sync_status = 'ok', sync_fail_count = 0, last_synced_at = t0 + interval '52 days' where user_id = u1;
  r := clicktide_autopilot_tick(true, t0 + interval '52 days', u1);
  out := out || jsonb_build_object('7_after_fix', coalesce((select needs_attention from autopilot_state where user_id = u1), 'none'),
    '7_fixed_logged', (select count(*) from autopilot_log where user_id = u1 and kind = 'fixed'));

  -- 8. Owner pauses everything, then turns it back on.
  update campaigns set status = 'paused' where user_id = u1;
  r := clicktide_autopilot_tick(true, t0 + interval '53 days', u1);
  out := out || jsonb_build_object('8_state_paused', (select status from autopilot_state where user_id = u1));
  update campaigns set status = 'active' where id = c_msg;
  r := clicktide_autopilot_tick(true, t0 + interval '54 days', u1);
  out := out || jsonb_build_object('8_state_resumed', (select status from autopilot_state where user_id = u1),
    '8_resumed_logged', (select count(*) from autopilot_log where user_id = u1 and kind = 'resumed'));

  -- 9. The owner's status call sees only their own business.
  perform set_config('request.jwt.claims', json_build_object('sub', u1, 'role', 'authenticated')::text, true);
  r := clicktide_autopilot_status();
  out := out || jsonb_build_object('9_owner_status', r->'state'->>'status', '9_owner_log_rows', json_array_length(r->'log'));
  out := out || jsonb_build_object(
    '9_owner_sees_sync_error', (select count(*) from json_array_elements(r->'log') e where (e->'detail')::jsonb ? 'sync_error'),
    '9_owner_paused_detail', (select (e->'detail')::jsonb - 'campaign' - 'baseline' - 'margin' - 'ticket' from json_array_elements(r->'log') e where e->>'kind' = 'step_paused' and not (e->>'test')::boolean limit 1));
  perform set_config('request.jwt.claims', json_build_object('sub', u2, 'role', 'authenticated')::text, true);
  r := clicktide_autopilot_status();
  out := out || jsonb_build_object('9_other_user_state', coalesce(r->'state'->>'status', 'none'), '9_other_user_log_rows', json_array_length(r->'log'));
  perform set_config('request.jwt.claims', '', true);
  r := clicktide_autopilot_status();
  out := out || jsonb_build_object('9_no_login', r->>'error');

  raise exception 'RESULT %', out;
end $$;
