INSERT INTO publish_names (kind, private_id, public_id) VALUES
  ('epoch', 'private-round', 'season-1'),
  ('account', 'wallet', 'asset:cash'),
  ('account', 'buy', 'expense:purchase'),
  ('account', 'shelf', 'stock:depot-a'),
  ('account', 'received', 'contra:external'),
  ('account', 'holding', 'equity:unidentified'),
  ('account', 'earned', 'revenue:service'),
  ('account', 'fee', 'expense:fee');

INSERT INTO publish_evidence (at_ms, event_id, public_id) VALUES
  (100, 'invoice', 'receipt-a'),
  (300, 'service', 'receipt-b');

INSERT INTO publish_groups (at_ms, group_id, public_id, observed_ms, admitted_ms) VALUES
  (100, 'water', 'purchase', 101, 102),
  (200, 'held', 'deposit', NULL, NULL),
  (300, 'resolved', 'resolution', 300, 301),
  (100, 'amended', 'correction', 450, 451);
