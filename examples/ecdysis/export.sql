CREATE TEMP TABLE publish_names (
  kind text CHECK (kind IN ('account', 'epoch')),
  private_id text,
  public_id text NOT NULL CHECK (btrim(public_id) <> ''),
  PRIMARY KEY (kind, private_id),
  UNIQUE (kind, public_id)
);

CREATE TEMP TABLE publish_evidence (
  at_ms bigint,
  event_id text,
  public_id text NOT NULL UNIQUE CHECK (btrim(public_id) <> ''),
  PRIMARY KEY (at_ms, event_id)
);

CREATE TEMP TABLE publish_groups (
  at_ms bigint CHECK (at_ms >= 0),
  group_id text,
  public_id text NOT NULL UNIQUE CHECK (btrim(public_id) <> ''),
  observed_ms bigint CHECK (observed_ms >= at_ms),
  admitted_ms bigint CHECK (admitted_ms >= at_ms AND admitted_ms >= observed_ms),
  PRIMARY KEY (at_ms, group_id)
);

CREATE FUNCTION pg_temp.export_ledger(entity_name text, source_name text, from_ms bigint, until_ms bigint)
RETURNS SETOF text LANGUAGE plpgsql STABLE AS $$
DECLARE
  entry record;
  stream_epoch text;
BEGIN
  IF (btrim(entity_name) <> '' AND btrim(source_name) <> ''
      AND from_ms >= 0 AND from_ms < until_ms) IS NOT TRUE THEN
    RAISE EXCEPTION 'Invalid scope or interval';
  END IF;
  FOR entry IN
    WITH versions AS (
      SELECT DISTINCT at_ms, epoch_id, group_id, interpretation_version,
             coalesce(correction_of_group_id, group_id) AS root_id,
             correction_of_group_id IS NULL AS initial
      FROM postings
      WHERE at_ms >= from_ms AND at_ms < until_ms
    ), chain AS (
      SELECT *,
             row_number() OVER history AS revision,
             lag(group_id) OVER history AS predecessor,
             count(*) OVER (PARTITION BY at_ms, epoch_id, root_id, interpretation_version) AS candidates
      FROM versions
      WINDOW history AS (PARTITION BY at_ms, epoch_id, root_id ORDER BY interpretation_version, group_id)
    ), mapped AS (
      SELECT p.at_ms, p.group_id, p.posting_id, p.line_no, p.basis, p.delta_scaled,
             c.revision, g.public_id AS id,
             g.observed_ms, g.admitted_ms, ep.public_id AS epoch,
             a.public_id AS account, ev.public_id AS evidence, prev.public_id AS corrects,
             CASE WHEN p.unit = 'usd' THEN 'micro_usd'
                  WHEN p.unit IN ('cr', 'tokens') OR p.unit LIKE 'item:_%' THEN p.unit END AS unit,
             original.public_id || ':' || opening.line_no::text AS clears,
             (p.event_id IS NULL OR ev.public_id IS NOT NULL)
             AND c.candidates = 1
             AND ((c.initial AND c.revision = 1)
                  OR (NOT c.initial AND c.revision > 1 AND prev.public_id IS NOT NULL))
             AND (p.suspense_root_id IS NULL OR original.public_id IS NOT NULL) AS linked,
             sum(p.delta_scaled) OVER (PARTITION BY p.at_ms, p.group_id, p.unit) AS imbalance
      FROM postings p
      LEFT JOIN chain c ON c.at_ms = p.at_ms AND c.group_id = p.group_id
        AND c.epoch_id = p.epoch_id AND c.interpretation_version = p.interpretation_version
        AND c.root_id = coalesce(p.correction_of_group_id, p.group_id)
      LEFT JOIN publish_names ep ON ep.kind = 'epoch' AND ep.private_id = p.epoch_id
      LEFT JOIN publish_names a ON a.kind = 'account' AND a.private_id = p.account_id
      LEFT JOIN publish_evidence ev ON ev.at_ms = p.at_ms AND ev.event_id = p.event_id
      LEFT JOIN publish_groups g ON g.at_ms = p.at_ms AND g.group_id = p.group_id
      LEFT JOIN publish_groups prev ON prev.at_ms = p.at_ms AND prev.group_id = c.predecessor
      LEFT JOIN suspense_roots r ON r.root_id = p.suspense_root_id AND r.epoch_id = p.epoch_id AND r.unit = p.unit
      LEFT JOIN postings opening ON opening.at_ms = r.opened_at_ms AND opening.group_id = r.source_group_id
        AND opening.unit = p.unit AND opening.epoch_id = p.epoch_id AND opening.basis = 'audit_adjustment'
        AND opening.account_id = r.suspense_account_id AND opening.at_ms <= p.at_ms
        AND opening.group_id || ':' || opening.line_no::text = r.root_id
      LEFT JOIN publish_groups original ON original.at_ms = opening.at_ms AND original.group_id = opening.group_id
      WHERE p.at_ms >= from_ms AND p.at_ms < until_ms
    )
    SELECT min(epoch) AS epoch, bool_and(imbalance = 0 AND linked IS TRUE AND account IS NOT NULL AND epoch IS NOT NULL
                    AND id IS NOT NULL AND unit IS NOT NULL)
           AND count(*) = count(DISTINCT (unit, line_no))
           AND count(DISTINCT (epoch, revision, corrects)) = 1 AS valid,
           json_build_object(
             'format', 'gaiap-ledger/1', 'entity', entity_name, 'source', source_name,
             'epoch', min(epoch), 'id', min(id), 'effectiveMs', at_ms::text,
             'observedMs', min(observed_ms)::text, 'admittedMs', min(admitted_ms)::text,
             'revision', min(revision), 'corrects', min(corrects),
             'evidence', coalesce(json_agg(DISTINCT evidence COLLATE "C" ORDER BY evidence COLLATE "C")
                           FILTER (WHERE evidence IS NOT NULL), '[]'::json),
             'legs', json_agg(json_build_object(
               'unit', unit, 'line', line_no, 'account', account, 'delta', delta_scaled::text,
               'basis', basis, 'clears', clears
             ) ORDER BY unit COLLATE "C", line_no)
           )::text AS payload
    FROM mapped
    GROUP BY at_ms, group_id
    ORDER BY at_ms, min(posting_id)
  LOOP
    IF entry.valid IS NOT TRUE OR stream_epoch <> entry.epoch THEN
      RAISE EXCEPTION 'Unmapped, ambiguous or unbalanced entry';
    END IF;
    stream_epoch := entry.epoch;
    RETURN NEXT entry.payload;
  END LOOP;
END
$$;
