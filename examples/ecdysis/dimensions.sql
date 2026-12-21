CREATE TEMP TABLE publish_dimensions (
  kind text CHECK (kind IN ('work', 'pilot', 'site', 'procedure')),
  private_id text CHECK (btrim(private_id) <> ''),
  public_id text NOT NULL CHECK (public_id COLLATE "C" ~ '^[A-Za-z0-9_.-]{1,48}$'),
  PRIMARY KEY (kind, private_id),
  UNIQUE (kind, public_id)
);

CREATE TEMP TABLE publish_work_revisions (
  order_id text NOT NULL CHECK (btrim(order_id) <> ''),
  order_revision_id text PRIMARY KEY CHECK (btrim(order_revision_id) <> ''),
  revision integer NOT NULL CHECK (revision >= 1),
  UNIQUE (order_id, revision)
);

CREATE FUNCTION pg_temp.export_dimensions(entity_name text, source_name text, from_ms bigint, until_ms bigint)
RETURNS SETOF text LANGUAGE plpgsql STABLE AS $$
DECLARE
  row_data record;
BEGIN
  FOR row_data IN
    WITH exported AS (
      SELECT payload::jsonb AS doc, sequence_no
      FROM pg_temp.export_ledger(entity_name, source_name, from_ms, until_ms)
           WITH ORDINALITY AS t(payload, sequence_no)
    ), legs AS (
      SELECT doc->>'id' AS entry_id, leg->>'unit' AS unit, (leg->>'line')::integer AS line_no,
             sequence_no, position_no
      FROM exported
      CROSS JOIN LATERAL jsonb_array_elements(doc->'legs') WITH ORDINALITY AS t(leg, position_no)
    )
    SELECT p.posting_id IS NOT NULL
           AND l.entry_id COLLATE "C" ~ '^[A-Za-z0-9_.-]{1,48}$'
           AND ((p.order_id IS NULL AND p.order_revision_id IS NULL)
                OR (w.public_id IS NOT NULL AND r.revision IS NOT NULL))
           AND (p.pilot_id IS NULL OR pilot.public_id IS NOT NULL)
           AND (p.base_id IS NULL OR site.public_id IS NOT NULL)
           AND (p.procedure_key IS NULL OR proc.public_id IS NOT NULL) AS valid,
           json_build_object(
             'entry', l.entry_id, 'unit', l.unit, 'line', l.line_no,
             'work', w.public_id, 'revision', r.revision, 'pilot', pilot.public_id,
             'site', site.public_id, 'procedure', proc.public_id
           )::text AS payload
    FROM legs l
    LEFT JOIN pg_temp.publish_groups g ON g.public_id = l.entry_id
    LEFT JOIN postings p ON p.at_ms = g.at_ms AND p.group_id = g.group_id AND p.line_no = l.line_no
      AND p.at_ms >= from_ms AND p.at_ms < until_ms
      AND p.unit = CASE WHEN l.unit = 'micro_usd' THEN 'usd' ELSE l.unit END
    LEFT JOIN pg_temp.publish_dimensions w ON w.kind = 'work' AND w.private_id = p.order_id
    LEFT JOIN pg_temp.publish_work_revisions r ON r.order_id = p.order_id AND r.order_revision_id = p.order_revision_id
    LEFT JOIN pg_temp.publish_dimensions pilot ON pilot.kind = 'pilot' AND pilot.private_id = p.pilot_id
    LEFT JOIN pg_temp.publish_dimensions site ON site.kind = 'site' AND site.private_id = p.base_id
    LEFT JOIN pg_temp.publish_dimensions proc ON proc.kind = 'procedure' AND proc.private_id = p.procedure_key
    ORDER BY l.sequence_no, l.position_no
  LOOP
    IF row_data.valid IS NOT TRUE THEN
      RAISE EXCEPTION 'Missing or inconsistent leg attribution';
    END IF;
    RETURN NEXT row_data.payload;
  END LOOP;
END
$$;
