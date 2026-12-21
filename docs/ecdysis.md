# Exporting an Ecdysis journal

[The PostgreSQL adapter](../examples/ecdysis/export.sql) produces one `gaiap-ledger/1` JSON object per posting group. It reads the journal and its suspense references in one snapshot. It creates three session-local mapping tables and a temporary function. It changes no source balances or postings.

Use a private, authorized reporting copy scoped to one entity. Establish which accounts and counterparties belong to that entity before exporting. A membership list alone cannot establish control. Never filter individual legs out of a group to make it public.

## Try the synthetic example

[Four entries](../examples/ecdysis/export.ndjson) represent a 100 cr purchase of ten units of water, a later reclassification of 1.50 cr as a fee, an unexplained 8 cr receipt, and its subsequent identification as service revenue. The reclassification changes the purchase allocation. Neither correction moves cash a second time. The example shows a 92 cr net cash outflow. It is a slice of a journal with no opening balances.

In a disposable PostgreSQL database, run from the repository root. [The fixture](../examples/ecdysis/fixture.sql) creates temporary stand-ins for both input tables. [The alias list](../examples/ecdysis/aliases.sql) illustrates private publication metadata.

```sh
psql -X -qAt -v ON_ERROR_STOP=1 -d "$DEMO_DATABASE_URL" \
  -f examples/ecdysis/fixture.sql \
  -f examples/ecdysis/export.sql \
  -f examples/ecdysis/aliases.sql \
  -c "SELECT * FROM pg_temp.export_ledger('cooperative', 'books', 0, 400)"
```

The result is newline-delimited JSON. Compare parsed values with the fixture, since whitespace can differ. A failed statement invalidates the batch. Save only successful, complete output.

For an in-memory test with Node.js 22 and PGlite, run the following. The test compares both exports to the fixture and exercises precision, broken links and malformed groups.

```sh
deps=$(mktemp -d)
npm install --prefix "$deps" --no-save --ignore-scripts @electric-sql/pglite@0.6.1
NODE_PATH="$deps/node_modules" node --test examples/ecdysis/check.cjs
```

## Mapping a reporting copy

Keep an issuer-controlled alias register outside the public ledger. Assign an opaque ID to each previously unseen private key once. Reuse those IDs across every report, replay and correction. Load the relevant records into the three temporary tables in the same session as the export. The example assumes one source namespace per session.

| Output | Source and policy |
|---|---|
| `entity`, `source` | Public reporting entity and journal namespace supplied to the function. |
| `epoch` | Map `postings.epoch_id` through `publish_names`. A null or unmapped epoch blocks export. |
| `id`, `effectiveMs` | Map the pair `(at_ms, group_id)` through `publish_groups`. The posting time is the source’s economic timestamp in milliseconds. It does not establish an exact game tick. |
| `observedMs`, `admittedMs` | Supply independent observation and original admission times in `publish_groups` if available. Use null for missing times. Posting sequence, export time and the last edit of an interpretation cannot reconstruct either clock. |
| `evidence` | Distinct aliases from `publish_evidence` keyed by the pair `(at_ms, event_id)` for each non-null event reference. One receipt may cover several groups. An alias only identifies a reference. It does not authenticate the event. |
| `revision`, `corrects` | Group by the original `correction_of_group_id` or original group ID at the same effective time and epoch. Order by `interpretation_version` and number actual posting groups from 1. Link each delta to the preceding exported ID. Keep the source version in the private crosswalk. |
| `legs[].line`, `unit`, `delta` | Keep `line_no` within each unit and preserve the sign of `delta_scaled` as an exact decimal string. Positive is debit and negative is credit. `cr` counts centi-credits, `usd` becomes `micro_usd`, and `tokens` and `item:<id>` keep native counts. |
| `legs[].account`, `basis` | Map `account_id` to a public chart alias. Preserve the source’s measurement tag per leg. Separate observed cash, estimates, adjustments, transfers and physical flows before preparing statements. |
| `legs[].clears` | Resolve `suspense_root_id` through `suspense_roots` to the opening adjustment leg. Split the public reference at its last colon into entry ID and line number within the same entity, source, epoch and unit. Both legs of a clearing pair must cite the same root. Count the settlement once. |

The query selects a half-open effective interval, including the lower bound and excluding the upper bound. It orders groups by effective time and first posting sequence, and legs by unit and line. It rejects unmapped identities, inconsistent group metadata and any nonzero sum per unit. Use the original journal’s unique constraint on `(at_ms, group_id, unit, line_no)` when preparing a reporting copy.

A source revision may have no financial effect. For example, source versions 1, 2 and 5 that reference one original become ledger revisions 1, 2 and 3. A duplicate source version, a missing original or mixed epochs fail export. Preserve the version order on every extraction. A late amendment can change an old interval. Preserve each issued file and its evidence cutoff. Revisit affected groups when new evidence arrives. A receiver needs any referenced roots outside the interval from a prior batch. If an observation or admission clock is missing, disclose the affected cutoff as provisional.

## What a market may infer

An alias for a purchase-expense account records source classification. A GAIAP close still needs to match quantity and payment, carry acquisition cost into inventory and release it on sale or use. A positive stock adjustment alone supplies no purchase price. Cash movements, replacement scenarios and quoted marks belong in separate measures.

Exact quantities, timestamps, item IDs and repeated aliases can reveal trading patterns. Review the intended audience before releasing any entries. Keep account mappings, routes, operators and raw receipts private. A public market can receive an aggregate statement and narrowly scoped, agreed trade references. Readers need the opening schedule, disclosed rights, missing evidence and independent observations to evaluate stronger claims.
