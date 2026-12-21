# Connecting ledger entries to faction work

[The work sidecar](../examples/ecdysis/dimensions.ndjson) adds one attribution record to each leg of [the synthetic journal](../examples/ecdysis/export.ndjson). Keep the two files together for the same reporting entity, source, epoch, interval and snapshot. Each sidecar row is a label on an existing posting. It creates no new amount, authority or assignment.

```json
{"entry":"purchase","unit":"cr","line":0,"work":"haul","revision":1,"pilot":"ace","site":"port","procedure":"deliver"}
```

Join each row by **all three** of `entry`, `unit` and `line`. The purchase has a line 0 in credits and another line 0 in water. Joining on the entry alone, or omitting the unit, can count a posting twice. Require one sidecar row per leg and reject missing, duplicate or extra rows.

Use the [private attribution schema](../schema/dimensions-v1.schema.json) and [work register schema](../schema/work-v1.schema.json) to validate file structure. The Rattle allocation command adds identity, cutoff and hierarchy checks.

## From orders to projects

Use the recorded order and its revision to look up the [work register](../examples/faction/work.json) at the economic and evidence cutoffs. Assign a leg directly to its order once. Aggregate through the project and initiative hierarchy without creating additional postings for ancestors. Keep unassigned movements visible. A work tag alone cannot turn a payment into an expense or a forecast into revenue.

In the example, six legs belong to `haul` revision 1. They describe the purchase and its fee correction. Although the correction is version 2 in the journal, it still belongs to version 1 of the order. The two deposit legs have no work information. The two later classification legs belong to `build` revision 1. They recognize 8 cr of service income without moving cash again. No later attribution is copied back to the original receipt.

## Private extraction

Load [the ledger adapter](ecdysis.md) first. [The extension](../examples/ecdysis/dimensions.sql) creates two temporary tables and a session-local function. It reads the keys emitted by the validated ledger query, then looks up the corresponding source leg. The example uses the same private group aliases and effective-time bounds as the ledger.

| Output | Mapping |
|---|---|
| `entry`, `unit`, `line` | The published group ID, exported unit including any conversion of the unit name, and original line number. |
| `work`, `revision` | Map `order_id` to a stable order alias. Map the pair `(order_id, order_revision_id)` to the positive revision number in the work register. |
| `pilot`, `site`, `procedure` | Map each recorded `pilot_id`, `base_id` and `procedure_key` independently. Preserve nulls. |

Load `publish_dimensions` and `publish_work_revisions` from a maintained private register. Use one source per session. A revision mapping can come from `order_revisions.revision_num` when the published register uses those same numbers. Never use the current assignment, latest revision or ledger amendment count as a substitute. The exporter rejects incomplete order and revision pairs, mismatched revisions, unmapped IDs and alias collisions. This work profile uses 1–48 ASCII letters, digits, underscores, periods or hyphens for entry and dimension aliases.

Export both files in one repeatable-read transaction and discard both on error. Repeated aliases can reveal staffing patterns. Share detailed attribution only with authorized reviewers. A market can use aggregated project disclosures without seeing private mappings or the work sidecar.

## Reproduce the synthetic example

In a disposable PostgreSQL database, run from the repository root. The [fixture extension](../examples/ecdysis/dimensions-fixture.sql) modifies only the temporary example table. An Ecdysis reporting copy already has the five source columns.

```sh
psql -X -qAt -v ON_ERROR_STOP=1 -d "$DEMO_DATABASE_URL" \
  -f examples/ecdysis/fixture.sql \
  -f examples/ecdysis/export.sql \
  -f examples/ecdysis/aliases.sql \
  -f examples/ecdysis/dimensions.sql \
  -f examples/ecdysis/dimensions-fixture.sql \
  -c "SELECT * FROM pg_temp.export_dimensions('cooperative', 'books', 0, 400)"
```

For the offline tests, use the PGlite setup in [the ledger adapter guide](ecdysis.md) and run the following.

```sh
NODE_PATH="$deps/node_modules" node --test examples/ecdysis/dimensions-check.cjs
```
