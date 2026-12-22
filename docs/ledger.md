# GAIAP Ledger 1

A ledger is a stream of posting groups. Keep your native database. Use this profile to exchange a replayable journal with an accountant or reviewer. An issuer can publish [aggregate capital and financial schedules](capital.md) while keeping the underlying entries private.

[Entry schema](../schema/ledger-v1.schema.json) · [Sample export](../examples/ecdysis/export.ndjson) · [PostgreSQL mapping](ecdysis.md) · [Rattle reader](../crates/topics/src/exchange.rt)

## Smallest useful record

One UTF-8 JSON object per line. This illustrative payment settles a 12 cr receivable. It earns no new revenue.

```json
{"format":"gaiap-ledger/1","entity":"aurora","source":"books","epoch":"s1","id":"e42","effectiveMs":"900","observedMs":"901","admittedMs":"905","revision":1,"corrects":null,"evidence":["receipt-42"],"legs":[{"unit":"cr","line":0,"account":"asset:cash","delta":"1200","basis":"cash_realized","clears":null},{"unit":"cr","line":1,"account":"asset:receivable","delta":"-1200","basis":"accrual","clears":null}]}
```

## Wire contract

- Each line is complete. Use LF or CRLF with no blank lines, duplicate object keys, extra fields or comments. JSON field order has no meaning. Array order is significant. Keep it stable on re-export. Use nonnegative JSON integer literals through 2⁶³−1 for indices and revision numbers. Use decimal strings for clocks and posting amounts so ordinary JSON tools preserve every digit. No exponent, leading plus, leading zeros or negative zero.
- Scope a stream to one `(entity, source, epoch)`. Choose stable opaque IDs in the ASCII set `A-Z a-z 0-9 : _ . / -`, 1–192 characters. Keep the mapping private. Reserve enough length for composite references. A season reset opens a new epoch. Sources sharing a transaction need an explicit crosswalk before consolidation.
- Within the scope, `id` names one immutable group. Export the entire group including all currencies, assets and balancing accounts. The same parsed record with the same ID is one event. Two versions of the same ID with different contents conflict. Reusing a receipt as supporting evidence does not authorize a second recognition.
- `effectiveMs`, `observedMs` and `admittedMs` denote economic effect, observation and first admission. Use nonnegative signed 64-bit milliseconds on a disclosed timeline, Unix UTC by default. Synthetic examples use elapsed milliseconds. Known times must be in this order. Use null for missing times. Retain any game tick, interval and conversion assumptions in the linked evidence. Never infer the original admission time from export order.
- `evidence` is an array of distinct references. An empty array discloses a gap. Keep a separate evidence index binding each reference to source, revision, field, rights, units, applicable period, evidence access and reviewer. The program cannot authenticate aliases.
- `revision` starts at 1 with `corrects: null`. Append corrections as new IDs carrying only the balanced **delta**, with the same effective date and a later or equal admission time. Point to the immediate predecessor and increment by one. No forks. A full reversal negates the earlier effect. The source's estimate changes get a new economic date. Issued exports remain immutable.
- Every leg has a unique `(unit, line)` within its group. Positive `delta` is debit and negative is credit. A leg is nonzero and fits signed 64 bits. Sum signed legs to zero independently for **each unit in each group**. Aggregate in a wider type. Separate a monetary recognition from a linked physical movement. Do not net ore against plates, or cash against shares.
- `basis` is the source measurement tag. Publish the chart and tag dictionary with the report. Use `cash_realized` for actual cash movements, `accrual` for recognized rights, costs or duties, `internal_transfer` for a change in custody or register position and `audit_adjustment` for reconciling observations. The generic reader preserves other tags as supplied. An estimate cannot silently become realized cash.
- `clears` is null unless the leg resolves a particular unidentified amount. For this profile, open a credit-denominated difference in `equity:unidentified` against cash. This is temporary clearing, excluded from earnings and contributed capital. On identification, cite `<id>:<line>` on both the opposite clearing leg and the classification leg. Split on the last colon. Each referenced set must balance separately. Allow partial resolution up to the original amount. Never post that receipt or payment to cash again. Missing, forward-dated, reversed-direction or exhausted roots fail validation.

| Unit | One count | Example accounts |
|---|---|---|
| `cr` | 0.01 game credits | `asset:cash`, `asset:supplies`, `revenue:service` |
| `item:<id>` | One native unit | `stock:<place>`, `contra:consumed`, `contra:external` |
| `share:<class>` | One whole share in the issuer | `holder:<alias>`, `contra:outstanding` |
| `debt:<series>` | 0.01 cr of principal | Same register accounts, separate from monetary liability |
| `tokens`, `micro_usd` | One token or one millionth of a US dollar | Separate operator schedules |

Additional units need a documented issuer or catalog, scale and meaning. Preserve custody, restrictions and distinct cost pools in account IDs or linked subledgers. Unit IDs do not encode beneficial ownership.

## Reading a slice

```sh
gaiap validate examples/ecdysis/export.ndjson
```

The output is provisional movement by unit, account and basis. It counts duplicates, missing clocks, unreferenced groups and gross open clearing items in each direction. To compute an as-issued view, call `gaiap run` with `{"exchange":{"entries":[...],"cutoff":{"economicMs":100,"knowledgeMs":110}}}`. Both upper bounds are inclusive. The reader needs effective and admission clocks for every supplied group and all referenced ancestors. Supply prior batches as needed. All records are validated before filtering.

To close the books, supply a reconciled opening balance, normalize the source chart and measurement basis, run the appropriate recognition schedules, and reconcile the six statements. A balanced export by itself cannot establish completeness, control, ownership or earnings. The JSON Schemas check structure. The Rattle reader also enforces integer bounds, chronology, identity, links and balance.
