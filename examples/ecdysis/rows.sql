BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY;

DO $bounds$
DECLARE
  books_ms bigint := current_setting('gaiap.books_ms')::bigint;
  from_ms bigint := current_setting('gaiap.from_ms')::bigint;
  until_ms bigint := current_setting('gaiap.until_ms')::bigint;
  epoch text := current_setting('gaiap.epoch');
BEGIN
  IF books_ms <= 0 OR from_ms < books_ms OR until_ms <= from_ms THEN
    RAISE EXCEPTION 'gaiap.books_ms, gaiap.from_ms and gaiap.until_ms are out of order';
  END IF;
  IF books_ms % 3600000 <> 0 OR from_ms % 3600000 <> 0 OR until_ms % 3600000 <> 0 THEN
    RAISE EXCEPTION 'gaiap.books_ms, gaiap.from_ms and gaiap.until_ms must be whole hours';
  END IF;
  IF epoch <> '' AND NOT EXISTS (SELECT 1 FROM game_epochs WHERE epoch_id = epoch) THEN
    RAISE EXCEPTION 'gaiap.epoch names no known epoch';
  END IF;
END
$bounds$;

SELECT row_to_json(line)::text AS line
FROM (SELECT
    'gaiap-ecdysis/1' AS format,
    current_setting('gaiap.epoch') AS epoch,
    current_setting('gaiap.books_ms') AS books_ms,
    current_setting('gaiap.from_ms') AS from_ms,
    current_setting('gaiap.until_ms') AS until_ms,
    floor(extract(epoch FROM transaction_timestamp()) * 1000)::bigint::text AS snapshot_ms,
    (SELECT last_seq::text FROM game_fact_stream WHERE singleton) AS last_fact_seq,
    (SELECT line_no::text FROM journal_cursors WHERE journal_key = 'holder') AS booked_fact_seq,
    (SELECT max(treasury_observed_at_ms)::text FROM journal_cursors) AS treasury_seen_ms,
    (SELECT min(at_ms)::text FROM postings) AS oldest_posting_ms,
    (SELECT min(at_ms)::text FROM events) AS oldest_event_ms
  ) r
CROSS JOIN LATERAL (SELECT 'export' AS "table", r AS "row") line;

SELECT row_to_json(line)::text AS line
FROM game_epochs e
CROSS JOIN LATERAL (SELECT
    e.epoch_id,
    e.game_version,
    e.started_at_ms::text AS started_at_ms,
    e.ended_at_ms::text AS ended_at_ms
  ) r
CROSS JOIN LATERAL (SELECT 'game_epochs' AS "table", r AS "row") line
ORDER BY e.started_at_ms, e.epoch_id COLLATE "C";

SELECT row_to_json(line)::text AS line
FROM accounts a
CROSS JOIN LATERAL (SELECT
    a.account_id,
    a.unit,
    a.kind,
    a.owner_scope,
    a.base_id,
    a.pilot_id,
    a.evidenced_scaled::text AS evidenced_scaled,
    a.reserved_out_scaled::text AS reserved_out_scaled,
    a.reserved_in_scaled::text AS reserved_in_scaled,
    a.survival_floor_scaled::text AS survival_floor_scaled,
    a.capacity_cap_scaled::text AS capacity_cap_scaled,
    a.updated_at_ms::text AS updated_at_ms
  ) r
CROSS JOIN LATERAL (SELECT 'accounts' AS "table", r AS "row") line
ORDER BY a.account_id COLLATE "C";

SELECT row_to_json(line)::text AS line
FROM (SELECT
    account_id,
    unit,
    basis,
    epoch_key,
    coalesce(sum(delta_scaled) FILTER (WHERE bucket_start_ms < current_setting('gaiap.books_ms')::bigint), 0) AS opening_scaled,
    coalesce(sum(delta_scaled) FILTER (WHERE bucket_start_ms >= current_setting('gaiap.books_ms')::bigint
                                         AND bucket_start_ms < current_setting('gaiap.from_ms')::bigint), 0) AS before_scaled,
    coalesce(sum(delta_scaled) FILTER (WHERE bucket_start_ms >= current_setting('gaiap.from_ms')::bigint
                                         AND bucket_start_ms < current_setting('gaiap.until_ms')::bigint), 0) AS within_scaled,
    coalesce(sum(delta_scaled) FILTER (WHERE bucket_start_ms >= current_setting('gaiap.until_ms')::bigint), 0) AS after_scaled,
    coalesce(sum(posting_count) FILTER (WHERE bucket_start_ms >= current_setting('gaiap.from_ms')::bigint
                                          AND bucket_start_ms < current_setting('gaiap.until_ms')::bigint), 0) AS within_count
  FROM rollup_posting_hourly
  GROUP BY account_id, unit, basis, epoch_key) b
CROSS JOIN LATERAL (SELECT
    b.account_id,
    b.unit,
    b.basis,
    b.epoch_key,
    b.opening_scaled::text AS opening_scaled,
    b.before_scaled::text AS before_scaled,
    b.within_scaled::text AS within_scaled,
    b.after_scaled::text AS after_scaled,
    b.within_count::text AS within_count
  ) r
CROSS JOIN LATERAL (SELECT 'balances' AS "table", r AS "row") line
ORDER BY b.account_id COLLATE "C", b.basis COLLATE "C", b.epoch_key COLLATE "C";

SELECT row_to_json(line)::text AS line
FROM pilot_checkpoints p
CROSS JOIN LATERAL (SELECT
    p.pilot_id,
    p.name
  ) r
CROSS JOIN LATERAL (SELECT 'pilot_checkpoints' AS "table", r AS "row") line
ORDER BY p.pilot_id COLLATE "C";

WITH seen AS (
  SELECT
    e.pilot_id,
    e.event_id,
    e.at_ms,
    substring(e.event_id FROM '[0-9]+$')::bigint AS seq
  FROM events e
  WHERE e.at_ms >= current_setting('gaiap.from_ms')::bigint
    AND e.at_ms < current_setting('gaiap.until_ms')::bigint
    AND (current_setting('gaiap.epoch') = '' OR e.epoch_id = current_setting('gaiap.epoch'))
    AND e.pilot_id IS NOT NULL
    AND jsonb_typeof(e.payload_json->'state') = 'object'
    AND coalesce(e.payload_json->>'signal', '') NOT IN ('command_uncertain', 'command_resolved', 'cancel_reconciled')
), ends AS (
  SELECT
    s.*,
    row_number() OVER (PARTITION BY s.pilot_id ORDER BY s.at_ms, s.seq) AS from_first,
    row_number() OVER (PARTITION BY s.pilot_id ORDER BY s.at_ms DESC, s.seq DESC) AS from_last
  FROM seen s
)
SELECT row_to_json(line)::text AS line
FROM ends s
JOIN events e ON e.at_ms = s.at_ms AND e.event_id = s.event_id
CROSS JOIN LATERAL (SELECT
    s.pilot_id,
    s.event_id,
    s.at_ms::text AS at_ms,
    e.payload_json->'state'->>'creditsCenti' AS credits_centi,
    e.payload_json->'state'->>'fuel' AS fuel,
    e.payload_json->'state'->'cargo' AS cargo_json
  ) r
CROSS JOIN LATERAL (SELECT 'sights' AS "table", r AS "row") line
WHERE s.from_first = 1 OR s.from_last = 1
ORDER BY s.pilot_id COLLATE "C", s.at_ms, s.seq;

SELECT row_to_json(line)::text AS line
FROM storage_observation_latest o
CROSS JOIN LATERAL (SELECT
    o.epoch_id,
    o.base_id,
    o.custody,
    o.owner_id,
    o.observed_at_ms::text AS observed_at_ms,
    o.source_fact_id,
    o.continuity,
    o.quantities_json
  ) r
CROSS JOIN LATERAL (SELECT 'storage_observation_latest' AS "table", r AS "row") line
WHERE o.observed_at_ms < current_setting('gaiap.until_ms')::bigint
  AND (current_setting('gaiap.epoch') = '' OR o.epoch_id = current_setting('gaiap.epoch'))
ORDER BY o.epoch_id COLLATE "C", o.base_id COLLATE "C", o.custody COLLATE "C", o.owner_id COLLATE "C";

SELECT row_to_json(line)::text AS line
FROM station_ops_latest s
CROSS JOIN LATERAL (SELECT
    s.base_id,
    s.base_name,
    s.system_id,
    s.owned_by_faction,
    s.lifecycle,
    s.daily_rent_centi::text AS daily_rent_centi,
    s.daily_labor_centi::text AS daily_labor_centi,
    s.scheduled_daily_mro_centi::text AS scheduled_daily_mro_centi,
    s.active_daily_mro_centi::text AS active_daily_mro_centi,
    s.observed_at_ms::text AS observed_at_ms,
    s.storage_observed_at_ms::text AS storage_observed_at_ms
  ) r
CROSS JOIN LATERAL (SELECT 'station_ops_latest' AS "table", r AS "row") line
ORDER BY s.base_id COLLATE "C";

SELECT row_to_json(line)::text AS line
FROM orders o
CROSS JOIN LATERAL (SELECT
    o.order_id,
    o.title,
    o.kind,
    o.status,
    o.authority,
    o.parent_order_id,
    o.root_order_id,
    o.program,
    o.target_base_id,
    o.continuation_claim_json,
    o.compounding_claim_json,
    o.budget_pilots::text AS budget_pilots,
    o.budget_cr_scaled::text AS budget_cr_scaled,
    o.budget_usd_micro::text AS budget_usd_micro,
    o.budget_tokens::text AS budget_tokens,
    o.given_by,
    o.given_why,
    o.given_at_ms::text AS given_at_ms,
    o.ended_at_ms::text AS ended_at_ms,
    o.withdrawn_at_ms::text AS withdrawn_at_ms
  ) r
CROSS JOIN LATERAL (SELECT 'orders' AS "table", r AS "row") line
WHERE o.given_at_ms < current_setting('gaiap.until_ms')::bigint
ORDER BY o.order_id COLLATE "C";

SELECT row_to_json(line)::text AS line
FROM order_revisions v
CROSS JOIN LATERAL (SELECT
    v.order_revision_id,
    v.order_id,
    v.epoch_id,
    v.revision_num::text AS revision_num,
    v.parent_revision_id,
    v.procedure_key,
    v.status,
    v.stage,
    v.created_by,
    v.created_why,
    v.created_at_ms::text AS created_at_ms,
    v.activated_at_ms::text AS activated_at_ms,
    v.ended_at_ms::text AS ended_at_ms
  ) r
CROSS JOIN LATERAL (SELECT 'order_revisions' AS "table", r AS "row") line
WHERE v.created_at_ms < current_setting('gaiap.until_ms')::bigint
ORDER BY v.order_id COLLATE "C", v.revision_num;

SELECT row_to_json(line)::text AS line
FROM postings p
CROSS JOIN LATERAL (SELECT
    p.posting_id::text AS posting_id,
    p.group_id,
    p.at_ms::text AS at_ms,
    p.epoch_id,
    p.unit,
    p.line_no::text AS line_no,
    p.account_id,
    p.delta_scaled::text AS delta_scaled,
    p.order_id,
    p.order_revision_id,
    p.base_id,
    p.pilot_id,
    p.procedure_key,
    p.basis,
    p.event_id,
    p.interpretation_version::text AS interpretation_version,
    p.correction_of_group_id,
    p.suspense_root_id
  ) r
CROSS JOIN LATERAL (SELECT 'postings' AS "table", r AS "row") line
WHERE p.at_ms >= current_setting('gaiap.from_ms')::bigint
  AND p.at_ms < current_setting('gaiap.until_ms')::bigint
  AND (current_setting('gaiap.epoch') = '' OR p.epoch_id = current_setting('gaiap.epoch'))
ORDER BY p.at_ms, p.group_id COLLATE "C", p.unit COLLATE "C", p.line_no;

SELECT row_to_json(line)::text AS line
FROM suspense_roots s
CROSS JOIN LATERAL (SELECT
    s.root_id,
    s.scope_kind,
    s.scope_key,
    s.unit,
    s.direction,
    s.suspense_account_id,
    s.source_group_id,
    s.opened_at_ms::text AS opened_at_ms,
    s.epoch_id,
    s.original_scaled::text AS original_scaled,
    s.remaining_scaled::text AS remaining_scaled,
    s.reconciled_at_ms::text AS reconciled_at_ms
  ) r
CROSS JOIN LATERAL (SELECT 'suspense_roots' AS "table", r AS "row") line
WHERE s.opened_at_ms < current_setting('gaiap.until_ms')::bigint
  AND (NOT s.reconciled OR s.reconciled_at_ms >= current_setting('gaiap.from_ms')::bigint)
ORDER BY s.opened_at_ms, s.root_id COLLATE "C";

SELECT row_to_json(line)::text AS line
FROM fact_interpretations f
CROSS JOIN LATERAL (SELECT
    f.source_group_id,
    f.fact_seq::text AS fact_seq,
    f.effective_at_ms::text AS effective_at_ms,
    f.epoch_id,
    f.interpretation_version::text AS interpretation_version,
    f.updated_at_ms::text AS updated_at_ms
  ) r
CROSS JOIN LATERAL (SELECT 'fact_interpretations' AS "table", r AS "row") line
WHERE f.effective_at_ms >= current_setting('gaiap.from_ms')::bigint
  AND f.effective_at_ms < current_setting('gaiap.until_ms')::bigint
  AND (current_setting('gaiap.epoch') = '' OR f.epoch_id = current_setting('gaiap.epoch'))
ORDER BY f.effective_at_ms, f.source_group_id COLLATE "C";

SELECT row_to_json(line)::text AS line
FROM events e
CROSS JOIN LATERAL (SELECT
    e.event_id,
    e.at_ms::text AS at_ms,
    e.epoch_id,
    e.source,
    e.kind,
    e.order_id,
    e.order_revision_id,
    e.procedure_key,
    e.pilot_id,
    e.base_id,
    e.payload_json->'state'->>'systemId' AS system_id,
    e.payload_json->'state'->>'poiId' AS poi_id,
    CASE WHEN e.kind = 'read' AND e.payload_json->>'tool' NOT IN ('spacemolt_shipping', 'spacemolt_ship')
         THEN e.payload_json - 'state' - 'reply'
         ELSE e.payload_json - 'state' END AS payload_json
  ) r
CROSS JOIN LATERAL (SELECT 'events' AS "table", r AS "row") line
WHERE e.at_ms >= current_setting('gaiap.from_ms')::bigint
  AND e.at_ms < current_setting('gaiap.until_ms')::bigint
  AND (current_setting('gaiap.epoch') = '' OR e.epoch_id = current_setting('gaiap.epoch'))
ORDER BY e.at_ms, e.event_id COLLATE "C";

WITH named AS (
  SELECT substring(e.event_id FROM '^postgres:([0-9]+)$')::bigint AS seq
  FROM events e
  WHERE e.at_ms >= current_setting('gaiap.from_ms')::bigint
    AND e.at_ms < current_setting('gaiap.until_ms')::bigint
    AND (current_setting('gaiap.epoch') = '' OR e.epoch_id = current_setting('gaiap.epoch'))
  UNION
  SELECT m[1]::bigint
  FROM postings p
  CROSS JOIN LATERAL regexp_matches(p.group_id, 'postgres:([0-9]+)', 'g') m
  WHERE p.at_ms >= current_setting('gaiap.from_ms')::bigint
    AND p.at_ms < current_setting('gaiap.until_ms')::bigint
    AND (current_setting('gaiap.epoch') = '' OR p.epoch_id = current_setting('gaiap.epoch'))
  UNION
  SELECT substring(o.source_fact_id FROM '^postgres:([0-9]+)$')::bigint
  FROM storage_observation_latest o
  WHERE o.observed_at_ms >= current_setting('gaiap.from_ms')::bigint
    AND o.observed_at_ms < current_setting('gaiap.until_ms')::bigint
    AND (current_setting('gaiap.epoch') = '' OR o.epoch_id = current_setting('gaiap.epoch'))
)
SELECT row_to_json(line)::text AS line
FROM game_facts g
CROSS JOIN LATERAL (SELECT
    g.seq::text AS seq,
    g.received_at_ms::text AS received_at_ms
  ) r
CROSS JOIN LATERAL (SELECT 'game_facts' AS "table", r AS "row") line
WHERE g.seq IN (SELECT seq FROM named)
ORDER BY g.seq;

SELECT row_to_json(line)::text AS line
FROM rollup_revision_pilot_hourly h
CROSS JOIN LATERAL (SELECT
    h.bucket_start_ms::text AS bucket_start_ms,
    h.order_revision_id,
    h.order_id,
    h.root_order_id,
    h.epoch_id,
    h.pilot_id,
    h.assigned_berth_ms::text AS assigned_berth_ms,
    h.active_socket_ms::text AS active_socket_ms,
    h.tokens_total::text AS tokens_total,
    h.defect_tokens::text AS defect_tokens,
    h.direct_cash_usd_micro::text AS direct_cash_usd_micro,
    h.direct_shadow_usd_micro::text AS direct_shadow_usd_micro,
    h.cycles_completed::text AS cycles_completed,
    h.refusals::text AS refusals,
    h.casualties::text AS casualties
  ) r
CROSS JOIN LATERAL (SELECT 'rollup_revision_pilot_hourly' AS "table", r AS "row") line
WHERE h.bucket_start_ms >= current_setting('gaiap.from_ms')::bigint
  AND h.bucket_start_ms < current_setting('gaiap.until_ms')::bigint
  AND (current_setting('gaiap.epoch') = '' OR h.epoch_id = current_setting('gaiap.epoch'))
ORDER BY h.bucket_start_ms, h.order_revision_id COLLATE "C", h.pilot_id COLLATE "C";

SELECT row_to_json(line)::text AS line
FROM order_cycles c
CROSS JOIN LATERAL (SELECT
    c.cycle_id,
    c.epoch_id,
    c.is_washout,
    c.order_revision_id,
    c.order_id,
    c.root_order_id,
    c.pilot_id,
    c.started_at_ms::text AS started_at_ms,
    c.ended_at_ms::text AS ended_at_ms,
    c.assigned_berth_ms::text AS assigned_berth_ms,
    c.active_socket_ms::text AS active_socket_ms,
    c.refusals::text AS refusals,
    c.casualties::text AS casualties
  ) r
CROSS JOIN LATERAL (SELECT 'order_cycles' AS "table", r AS "row") line
WHERE c.ended_at_ms >= current_setting('gaiap.from_ms')::bigint
  AND c.ended_at_ms < current_setting('gaiap.until_ms')::bigint
  AND (current_setting('gaiap.epoch') = '' OR c.epoch_id = current_setting('gaiap.epoch'))
ORDER BY c.ended_at_ms, c.cycle_id COLLATE "C";

SELECT row_to_json(line)::text AS line
FROM rollup_base_hourly b
CROSS JOIN LATERAL (SELECT
    b.bucket_start_ms::text AS bucket_start_ms,
    b.base_id,
    b.rent_centi::text AS rent_centi,
    b.labor_centi::text AS labor_centi,
    b.active_mro_centi::text AS active_mro_centi,
    b.scheduled_mro_centi::text AS scheduled_mro_centi,
    b.mro_variance_centi::text AS mro_variance_centi,
    b.tourism_delta_centi::text AS tourism_delta_centi,
    b.starved_minutes::text AS starved_minutes
  ) r
CROSS JOIN LATERAL (SELECT 'rollup_base_hourly' AS "table", r AS "row") line
WHERE b.bucket_start_ms >= current_setting('gaiap.from_ms')::bigint
  AND b.bucket_start_ms < current_setting('gaiap.until_ms')::bigint
ORDER BY b.bucket_start_ms, b.base_id COLLATE "C";

SELECT row_to_json(line)::text AS line
FROM combat_conflicts c
CROSS JOIN LATERAL (SELECT
    c.conflict_id,
    c.epoch_id,
    c.kind,
    c.status,
    c.outcome,
    c.initiator,
    c.system_id,
    c.started_at_ms::text AS started_at_ms,
    c.ended_at_ms::text AS ended_at_ms,
    c.last_event_at_ms::text AS last_event_at_ms,
    c.friendly_pilots_count::text AS friendly_pilots_count,
    c.opponent_count::text AS opponent_count,
    c.enemy_kills::text AS enemy_kills,
    c.friendly_losses::text AS friendly_losses,
    c.ships_captured::text AS ships_captured,
    c.ships_lost_to_capture::text AS ships_lost_to_capture
  ) r
CROSS JOIN LATERAL (SELECT 'combat_conflicts' AS "table", r AS "row") line
WHERE c.last_event_at_ms >= current_setting('gaiap.from_ms')::bigint
  AND c.last_event_at_ms < current_setting('gaiap.until_ms')::bigint
  AND (current_setting('gaiap.epoch') = '' OR c.epoch_id = current_setting('gaiap.epoch'))
ORDER BY c.last_event_at_ms, c.conflict_id COLLATE "C";

SELECT row_to_json(line)::text AS line
FROM market_books m
CROSS JOIN LATERAL (SELECT
    m.base_id,
    m.observed_at_ms::text AS observed_at_ms,
    m.book_json
  ) r
CROSS JOIN LATERAL (SELECT 'market_books' AS "table", r AS "row") line
WHERE m.observed_at_ms < current_setting('gaiap.until_ms')::bigint
ORDER BY m.base_id COLLATE "C";

SELECT row_to_json(line)::text AS line
FROM gaiap_cost_pool g
CROSS JOIN LATERAL (SELECT
    g.unit,
    g.qty::text AS qty,
    g.carrying_centi::text AS carrying_centi,
    g.last_at_ms::text AS last_at_ms
  ) r
CROSS JOIN LATERAL (SELECT 'gaiap_cost_pool' AS "table", r AS "row") line
ORDER BY g.unit COLLATE "C";

SELECT row_to_json(line)::text AS line
FROM audit_actions a
CROSS JOIN LATERAL (SELECT
    a.action_id,
    a.at_ms::text AS at_ms,
    a.actor,
    a.actor_role,
    a.authority,
    a.tool,
    a.phase,
    a.why,
    a.args_json,
    a.result_summary
  ) r
CROSS JOIN LATERAL (SELECT 'audit_actions' AS "table", r AS "row") line
WHERE a.tool IN ('config_station', 'reclassify_prior_cash', 'reclassify_detention_bounties')
  AND a.phase = 'completed'
  AND a.ok
  AND NOT a.dry_run
  AND a.at_ms >= current_setting('gaiap.from_ms')::bigint
ORDER BY a.at_ms, a.action_id COLLATE "C";

WITH w AS (
  SELECT
    current_setting('gaiap.from_ms')::bigint AS from_ms,
    current_setting('gaiap.until_ms')::bigint AS until_ms,
    current_setting('gaiap.epoch') AS epoch
), named AS (
  SELECT substring(e.event_id FROM '^postgres:([0-9]+)$')::bigint AS seq
  FROM w, events e
  WHERE e.at_ms >= w.from_ms AND e.at_ms < w.until_ms AND (w.epoch = '' OR e.epoch_id = w.epoch)
  UNION
  SELECT m[1]::bigint
  FROM w, postings p
  CROSS JOIN LATERAL regexp_matches(p.group_id, 'postgres:([0-9]+)', 'g') m
  WHERE p.at_ms >= w.from_ms AND p.at_ms < w.until_ms AND (w.epoch = '' OR p.epoch_id = w.epoch)
  UNION
  SELECT substring(o.source_fact_id FROM '^postgres:([0-9]+)$')::bigint
  FROM w, storage_observation_latest o
  WHERE o.observed_at_ms >= w.from_ms AND o.observed_at_ms < w.until_ms AND (w.epoch = '' OR o.epoch_id = w.epoch)
)
SELECT row_to_json(line)::text AS line
FROM w
CROSS JOIN LATERAL (SELECT
    (SELECT count(*) FROM game_epochs)::text AS game_epochs,
    (SELECT count(*) FROM accounts)::text AS accounts,
    (SELECT count(*) FROM (SELECT 1 FROM rollup_posting_hourly GROUP BY account_id, unit, basis, epoch_key) b)::text AS balances,
    (SELECT count(*) FROM pilot_checkpoints)::text AS pilot_checkpoints,
    (SELECT coalesce(sum(least(sights, 2)), 0) FROM (
      SELECT count(*) AS sights FROM events
      WHERE at_ms >= w.from_ms AND at_ms < w.until_ms AND (w.epoch = '' OR epoch_id = w.epoch)
        AND pilot_id IS NOT NULL AND jsonb_typeof(payload_json->'state') = 'object'
        AND coalesce(payload_json->>'signal', '') NOT IN ('command_uncertain', 'command_resolved', 'cancel_reconciled')
      GROUP BY pilot_id) p)::text AS sights,
    (SELECT count(*) FROM storage_observation_latest
      WHERE observed_at_ms < w.until_ms AND (w.epoch = '' OR epoch_id = w.epoch))::text AS storage_observation_latest,
    (SELECT count(*) FROM station_ops_latest)::text AS station_ops_latest,
    (SELECT count(*) FROM orders WHERE given_at_ms < w.until_ms)::text AS orders,
    (SELECT count(*) FROM order_revisions WHERE created_at_ms < w.until_ms)::text AS order_revisions,
    (SELECT count(*) FROM postings
      WHERE at_ms >= w.from_ms AND at_ms < w.until_ms AND (w.epoch = '' OR epoch_id = w.epoch))::text AS postings,
    (SELECT count(*) FROM postings
      WHERE at_ms >= w.from_ms AND at_ms < w.until_ms AND w.epoch <> '' AND epoch_id IS DISTINCT FROM w.epoch)::text AS postings_in_other_epochs,
    (SELECT count(*) FROM suspense_roots
      WHERE opened_at_ms < w.until_ms AND (NOT reconciled OR reconciled_at_ms >= w.from_ms))::text AS suspense_roots,
    (SELECT count(*) FROM fact_interpretations
      WHERE effective_at_ms >= w.from_ms AND effective_at_ms < w.until_ms AND (w.epoch = '' OR epoch_id = w.epoch))::text AS fact_interpretations,
    (SELECT count(*) FROM events
      WHERE at_ms >= w.from_ms AND at_ms < w.until_ms AND (w.epoch = '' OR epoch_id = w.epoch))::text AS events,
    (SELECT count(*) FROM events
      WHERE at_ms >= w.from_ms AND at_ms < w.until_ms AND w.epoch <> '' AND epoch_id IS DISTINCT FROM w.epoch)::text AS events_in_other_epochs,
    (SELECT count(*) FROM game_facts WHERE seq IN (SELECT seq FROM named))::text AS game_facts,
    (SELECT count(*) FROM rollup_revision_pilot_hourly
      WHERE bucket_start_ms >= w.from_ms AND bucket_start_ms < w.until_ms AND (w.epoch = '' OR epoch_id = w.epoch))::text AS rollup_revision_pilot_hourly,
    (SELECT count(*) FROM order_cycles
      WHERE ended_at_ms >= w.from_ms AND ended_at_ms < w.until_ms AND (w.epoch = '' OR epoch_id = w.epoch))::text AS order_cycles,
    (SELECT count(*) FROM rollup_base_hourly
      WHERE bucket_start_ms >= w.from_ms AND bucket_start_ms < w.until_ms)::text AS rollup_base_hourly,
    (SELECT count(*) FROM combat_conflicts
      WHERE last_event_at_ms >= w.from_ms AND last_event_at_ms < w.until_ms AND (w.epoch = '' OR epoch_id = w.epoch))::text AS combat_conflicts,
    (SELECT count(*) FROM market_books WHERE observed_at_ms < w.until_ms)::text AS market_books,
    (SELECT count(*) FROM gaiap_cost_pool)::text AS gaiap_cost_pool,
    (SELECT count(*) FROM audit_actions
      WHERE tool IN ('config_station', 'reclassify_prior_cash', 'reclassify_detention_bounties')
        AND phase = 'completed' AND ok AND NOT dry_run AND at_ms >= w.from_ms)::text AS audit_actions
  ) r
CROSS JOIN LATERAL (SELECT 'end' AS "table", r AS "row") line;

COMMIT;
