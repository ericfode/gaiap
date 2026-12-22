BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY;

DO $bounds$
DECLARE
  from_ms bigint := current_setting('gaiap.from_ms')::bigint;
  until_ms bigint := current_setting('gaiap.until_ms')::bigint;
BEGIN
  IF from_ms <= 0 OR until_ms <= from_ms OR from_ms % 3600000 <> 0 OR until_ms % 3600000 <> 0 THEN
    RAISE EXCEPTION 'gaiap.from_ms and gaiap.until_ms are whole hours in milliseconds, the later one last';
  END IF;
END
$bounds$;

SELECT '{"table":"export","row":' || row_to_json(r)::text || '}' AS line
FROM (SELECT
    'gaiap-ecdysis/1' AS format,
    current_setting('gaiap.from_ms')::bigint AS from_ms,
    current_setting('gaiap.until_ms')::bigint AS until_ms,
    floor(extract(epoch FROM transaction_timestamp()) * 1000)::bigint AS snapshot_ms,
    (SELECT max(treasury_observed_at_ms) FROM journal_cursors) AS treasury_seen_ms
  ) r;

SELECT '{"table":"game_epochs","row":' || row_to_json(r)::text || '}' AS line
FROM game_epochs e, LATERAL (SELECT e.epoch_id, e.started_at_ms) r
ORDER BY e.started_at_ms, e.epoch_id COLLATE "C";

SELECT '{"table":"balances","row":' || row_to_json(b)::text || '}' AS line
FROM (SELECT
    account_id,
    unit,
    basis,
    coalesce(sum(delta_scaled) FILTER (WHERE bucket_start_ms < current_setting('gaiap.from_ms')::bigint), 0) AS before_scaled,
    coalesce(sum(delta_scaled) FILTER (WHERE bucket_start_ms >= current_setting('gaiap.from_ms')::bigint), 0) AS within_scaled
  FROM rollup_posting_hourly
  WHERE bucket_start_ms < current_setting('gaiap.until_ms')::bigint
  GROUP BY account_id, unit, basis) b
ORDER BY b.account_id COLLATE "C", b.unit COLLATE "C", b.basis COLLATE "C";

SELECT '{"table":"pilot_checkpoints","row":' || row_to_json(r)::text || '}' AS line
FROM pilot_checkpoints p, LATERAL (SELECT p.pilot_id, p.name) r
ORDER BY p.pilot_id COLLATE "C";

SELECT '{"table":"sights","row":' || row_to_json(r)::text || '}' AS line
FROM (SELECT DISTINCT ON (e.pilot_id) e.pilot_id, e.event_id, e.at_ms, e.payload_json->'state' AS state
  FROM events e
  WHERE e.at_ms >= current_setting('gaiap.from_ms')::bigint
    AND e.at_ms < current_setting('gaiap.until_ms')::bigint
    AND e.pilot_id IS NOT NULL
    AND jsonb_typeof(e.payload_json->'state') = 'object'
    AND coalesce(e.payload_json->>'signal', '') NOT IN ('command_uncertain', 'command_resolved', 'cancel_reconciled')
  ORDER BY e.pilot_id, e.at_ms DESC, substring(e.event_id FROM '[0-9]+$')::bigint DESC) s,
LATERAL (SELECT
    s.pilot_id,
    s.event_id,
    s.at_ms,
    s.state->>'creditsCenti' AS credits_centi,
    s.state->>'fuel' AS fuel,
    s.state->'cargo' AS cargo_json
  ) r
ORDER BY s.pilot_id COLLATE "C";

SELECT '{"table":"storage_observation_latest","row":' || row_to_json(r)::text || '}' AS line
FROM storage_observation_latest o, LATERAL (SELECT o.base_id, o.custody, o.owner_id, o.observed_at_ms, o.source_fact_id, o.quantities_json) r
WHERE o.observed_at_ms < current_setting('gaiap.until_ms')::bigint
ORDER BY o.base_id COLLATE "C", o.custody COLLATE "C", o.owner_id COLLATE "C", o.observed_at_ms;

SELECT '{"table":"orders","row":' || row_to_json(r)::text || '}' AS line
FROM orders o, LATERAL (SELECT
    o.order_id,
    o.parent_order_id,
    o.title,
    o.kind,
    o.status,
    o.budget_pilots,
    o.budget_cr_scaled,
    o.given_by,
    o.given_at_ms,
    o.ended_at_ms,
    o.withdrawn_at_ms
  ) r
WHERE o.given_at_ms < current_setting('gaiap.until_ms')::bigint
ORDER BY o.order_id COLLATE "C";

SELECT '{"table":"order_revisions","row":' || row_to_json(r)::text || '}' AS line
FROM order_revisions v, LATERAL (SELECT
    v.order_id,
    v.order_revision_id,
    v.status,
    v.created_by,
    v.created_at_ms,
    v.activated_at_ms,
    coalesce(v.spec_json->'resourceFlowsPerPilot', v.params_json->'resourceFlowsPerPilot') AS flows_json
  ) r
WHERE v.created_at_ms < current_setting('gaiap.until_ms')::bigint
ORDER BY v.order_id COLLATE "C", v.revision_num;

SELECT '{"table":"postings","row":' || row_to_json(r)::text || '}' AS line
FROM postings p, LATERAL (SELECT
    p.posting_id,
    p.group_id,
    p.at_ms,
    p.unit,
    p.line_no,
    p.account_id,
    p.delta_scaled,
    p.order_id,
    p.base_id,
    p.pilot_id,
    p.basis,
    p.suspense_root_id
  ) r
WHERE p.at_ms >= current_setting('gaiap.from_ms')::bigint
  AND p.at_ms < current_setting('gaiap.until_ms')::bigint
ORDER BY p.at_ms, p.group_id COLLATE "C", p.unit COLLATE "C", p.line_no;

SELECT '{"table":"events","row":' || row_to_json(r)::text || '}' AS line
FROM events e, LATERAL (SELECT
    e.event_id,
    e.at_ms,
    e.kind,
    e.order_id,
    e.pilot_id,
    e.base_id,
    e.payload_json->'state'->>'systemId' AS system_id,
    e.payload_json->'state'->>'poiId' AS poi_id,
    e.payload_json->'state'->>'shipClass' AS ship_class,
    CASE WHEN e.kind = 'read' AND e.payload_json->>'tool' NOT IN ('spacemolt_shipping', 'spacemolt_ship')
         THEN e.payload_json - 'state' - 'reply'
         ELSE e.payload_json - 'state' END AS payload_json
  ) r
WHERE e.at_ms >= current_setting('gaiap.from_ms')::bigint
  AND e.at_ms < current_setting('gaiap.until_ms')::bigint
ORDER BY e.at_ms, e.event_id COLLATE "C";

SELECT '{"table":"rollup_revision_pilot_hourly","row":' || row_to_json(r)::text || '}' AS line
FROM rollup_revision_pilot_hourly h, LATERAL (SELECT
    h.bucket_start_ms,
    h.order_revision_id,
    h.order_id,
    h.pilot_id,
    h.assigned_berth_ms,
    h.active_socket_ms,
    h.tokens_total,
    h.direct_cash_usd_micro
  ) r
WHERE h.bucket_start_ms >= current_setting('gaiap.from_ms')::bigint - 86400000
  AND h.bucket_start_ms < current_setting('gaiap.until_ms')::bigint
ORDER BY h.bucket_start_ms, h.order_revision_id COLLATE "C", h.pilot_id COLLATE "C";

SELECT '{"table":"order_cycles","row":' || row_to_json(r)::text || '}' AS line
FROM order_cycles c, LATERAL (SELECT c.cycle_id, c.order_id, c.pilot_id, c.is_washout, c.ended_at_ms) r
WHERE c.ended_at_ms >= current_setting('gaiap.from_ms')::bigint
  AND c.ended_at_ms < current_setting('gaiap.until_ms')::bigint
ORDER BY c.ended_at_ms, c.cycle_id COLLATE "C";

SELECT '{"table":"rollup_base_hourly","row":' || row_to_json(r)::text || '}' AS line
FROM rollup_base_hourly b, LATERAL (SELECT b.bucket_start_ms, b.base_id, b.rent_centi, b.tourism_delta_centi) r
WHERE b.bucket_start_ms >= current_setting('gaiap.from_ms')::bigint
  AND b.bucket_start_ms < current_setting('gaiap.until_ms')::bigint
ORDER BY b.bucket_start_ms, b.base_id COLLATE "C";

SELECT '{"table":"combat_conflicts","row":' || row_to_json(r)::text || '}' AS line
FROM combat_conflicts c, LATERAL (SELECT
    c.conflict_id,
    c.status,
    c.outcome,
    c.system_id,
    c.last_event_at_ms,
    c.enemy_kills,
    c.friendly_losses,
    c.ships_captured,
    c.ships_lost_to_capture
  ) r
WHERE c.last_event_at_ms >= current_setting('gaiap.from_ms')::bigint
  AND c.last_event_at_ms < current_setting('gaiap.until_ms')::bigint
ORDER BY c.last_event_at_ms, c.conflict_id COLLATE "C";

SELECT '{"table":"market_books","row":' || row_to_json(r)::text || '}' AS line
FROM market_books m, LATERAL (SELECT m.base_id, m.observed_at_ms, m.book_json) r
WHERE m.observed_at_ms < current_setting('gaiap.until_ms')::bigint
ORDER BY m.base_id COLLATE "C";

SELECT '{"table":"end","row":' || row_to_json(r)::text || '}' AS line
FROM (SELECT
    (SELECT count(*) FROM postings
      WHERE at_ms >= current_setting('gaiap.from_ms')::bigint AND at_ms < current_setting('gaiap.until_ms')::bigint) AS postings,
    (SELECT count(*) FROM events
      WHERE at_ms >= current_setting('gaiap.from_ms')::bigint AND at_ms < current_setting('gaiap.until_ms')::bigint) AS events
  ) r;

COMMIT;
