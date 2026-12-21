CREATE TEMP TABLE postings (
  posting_id bigint GENERATED ALWAYS AS IDENTITY,
  group_id text NOT NULL,
  at_ms bigint NOT NULL,
  epoch_id text,
  unit text NOT NULL,
  line_no smallint NOT NULL CHECK (line_no >= 0),
  account_id text NOT NULL,
  delta_scaled bigint NOT NULL CHECK (delta_scaled <> 0),
  basis text NOT NULL CHECK (basis <> ''),
  event_id text,
  interpretation_version integer NOT NULL CHECK (interpretation_version > 0),
  correction_of_group_id text,
  suspense_root_id text,
  UNIQUE (at_ms, group_id, unit, line_no)
);

CREATE TEMP TABLE suspense_roots (
  root_id text PRIMARY KEY,
  epoch_id text,
  opened_at_ms bigint NOT NULL,
  source_group_id text NOT NULL,
  suspense_account_id text NOT NULL,
  unit text NOT NULL
);

INSERT INTO suspense_roots VALUES ('held:1', 'private-round', 200, 'held', 'holding', 'cr');

INSERT INTO postings (group_id, at_ms, epoch_id, unit, line_no, account_id, delta_scaled, basis,
                      event_id, interpretation_version, correction_of_group_id, suspense_root_id)
VALUES
  ('water', 100, 'private-round', 'cr', 1, 'wallet', -10000, 'cash_realized', 'invoice', 1, NULL, NULL),
  ('water', 100, 'private-round', 'cr', 0, 'buy', 10000, 'cash_realized', 'invoice', 1, NULL, NULL),
  ('water', 100, 'private-round', 'item:water', 0, 'shelf', 10, 'cash_realized', 'invoice', 1, NULL, NULL),
  ('water', 100, 'private-round', 'item:water', 1, 'received', -10, 'cash_realized', 'invoice', 1, NULL, NULL),
  ('held', 200, 'private-round', 'cr', 0, 'wallet', 800, 'audit_adjustment', NULL, 1, NULL, NULL),
  ('held', 200, 'private-round', 'cr', 1, 'holding', -800, 'audit_adjustment', NULL, 1, NULL, NULL),
  ('resolved', 300, 'private-round', 'cr', 0, 'holding', 800, 'cash_realized', 'service', 1, NULL, 'held:1'),
  ('resolved', 300, 'private-round', 'cr', 1, 'earned', -800, 'cash_realized', 'service', 1, NULL, 'held:1'),
  ('amended', 100, 'private-round', 'cr', 0, 'fee', 150, 'cash_realized', 'invoice', 2, 'water', NULL),
  ('amended', 100, 'private-round', 'cr', 1, 'buy', -150, 'cash_realized', 'invoice', 2, 'water', NULL);
