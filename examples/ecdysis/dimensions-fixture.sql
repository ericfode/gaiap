ALTER TABLE pg_temp.postings
  ADD COLUMN order_id text,
  ADD COLUMN order_revision_id text,
  ADD COLUMN pilot_id text,
  ADD COLUMN base_id text,
  ADD COLUMN procedure_key text;

UPDATE pg_temp.postings SET
  order_id = 'o1', order_revision_id = 'r1',
  pilot_id = 'p1', base_id = 'b1', procedure_key = 'task-a'
WHERE group_id IN ('water', 'amended');

UPDATE pg_temp.postings SET
  order_id = 'o2', order_revision_id = 'r2',
  pilot_id = 'p1', base_id = 'b1', procedure_key = 'task-b'
WHERE group_id = 'resolved';

INSERT INTO pg_temp.publish_dimensions (kind, private_id, public_id) VALUES
  ('work', 'o1', 'haul'),
  ('work', 'o2', 'build'),
  ('pilot', 'p1', 'ace'),
  ('site', 'b1', 'port'),
  ('procedure', 'task-a', 'deliver'),
  ('procedure', 'task-b', 'assemble');

INSERT INTO pg_temp.publish_work_revisions (order_id, order_revision_id, revision) VALUES
  ('o1', 'r1', 1),
  ('o2', 'r2', 1);
