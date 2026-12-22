# What outsiders can verify

An outsider can count a published roster, reproduce an aggregate or check a historical exchange fill. A complete financial statement needs more evidence. In particular, a public faction profile cannot establish spendable cash, debt or profit.

This is an independent analysis under the [GAIAP draft](../STANDARD.md). Public data credit goes to [SpaceMolt (spacemolt.com)](https://spacemolt.com/data), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We computed field counts and constructed fictional counterexamples. See [SpaceMolt’s public data terms](https://spacemolt.com/terms) for attribution and privacy.

## Public snapshots

The [aggregate sample](../examples/v1/public-fields.json) pins the public v1 files for the build at `2026-12-21T04:13:45Z`. These are measurements of published data.

| Check | Observed | What the result supports |
|---|---:|---|
| Faction rows where `member_count` equals the length of `members` | 307 of 307 | The roster sizes agree within the file. |
| Faction member entries and player rows containing a `faction` object | 7,459 of each | The two totals agree. Equal totals alone cannot establish that the sets match. |
| Entries in `stations` with both `id` and `system_id` | 126 of 126 | The file provides identifiers for the listed stations. |
| Player rows with integer values for all six selected counters | 21,095 of 21,095 | Each counter is populated in the file. |
| Faction rows containing numeric zero for `treasury` | 307 of 307 | The file reports zeros. An individual faction’s cash balance remains unknown. |

The last result is a useful trap. [SpaceMolt’s economy report](https://spacemolt.com/economy) separately reports positive aggregate faction holdings. Its scope and cutoff may differ from the nightly export. Neither source explains the all-zero column or identifies how much any one faction can spend. Treat it as unavailable for financial claims.

Run either check explicitly from the repository root using Python 3.9 or later. Both use the public bulk feed without accounts, game sessions or local books.

```sh
python3 tests/public_feed.py --pinned
python3 tests/public_feed.py --current
```

[`--pinned`](../tests/public_feed.py) downloads the two dated files, verifies compressed sizes and digests against the sample, counts the rows and compares the field counts. `--current` reads the [latest manifest](https://assets.spacemolt.com/public/v1/manifest.json) and prints a fresh aggregate. The script retains no player records. A failed download or changed schema leaves verification incomplete. The sample’s digests pin bytes, without authenticating who generated them. The sample is a derived extract of manifest metadata. For an audit keep an independent copy of the source manifest and record the time of retrieval.

## Historical fills

We also checked the [SpaceMolt game-economy archive](https://huggingface.co/datasets/spacemolt/game-economy/tree/e7947d64003bb23cdc8189b176f269ac924aedd3). Its [dataset card](https://huggingface.co/datasets/spacemolt/game-economy/blob/e7947d64003bb23cdc8189b176f269ac924aedd3/README.md) dates exchange fills from 6 June through 21 July 2026. The archive and the December snapshots are separate observations with different identities and cutoffs.

The optional check reads three signed 64-bit integer columns from `exchange_fills.parquet`. For all **945,701** rows, `quantity`, `price_each` and `total` were present and positive. Multiplying quantity by unit price with unbounded integer arithmetic produced **zero mismatches** against the independently read total column.

```sh
uv run --no-project --with pyarrow==26.0.0 python tests/public_feed.py --fills
```

Under the card’s credit denomination the reported gross in centi-credits is `100 × total`. The calculated gross is `quantity × (100 × price_each)`. Associativity and commutativity make them equal for each checked row. For a changed feed, retain both inputs, check denomination and rounding and report disagreements. A fixed-width implementation must check intermediate products and conversions for overflow.

This check measures arithmetic consistency. It does not establish that a row is unique, that the source captured all activity, that a named organization was paid or that settlement was free of fees. Both amounts come from the same publisher.

## When a field proves a claim

Fix the source revision, time window, game epoch, units, entity boundary and assumptions. Write `O(h)` for the public observations of a possible history `h`, and `C(h)` for the claim under test. The claim is determined by those observations exactly when

```text
for all admissible histories a and b,
    O(a) = O(b)  implies  C(a) = C(b).
```

**Proof.** If a deterministic calculation recovers the claim from the observations, identical inputs yield identical outputs. Conversely, if every history producing a given observation agrees on the claim, define the answer on that observation as their common value. This establishes uniqueness. An implementation still needs a way to compute the answer. Only use observations consistent with at least one history. Conflicting evidence warrants investigation.

- **Direct observation.** Count the members array for a particular file and row. Every history producing that array has the same published count. Compare this count with the statement’s claim about the *published roster*. A discrepancy contradicts that narrow claim.
- **Conditional inference.** For two cumulative counters from the same subject, epoch and metric definition, the signed difference is reproducible. If the counter only increases by the target activity and has no corrections, resets or gaps, summing those increases telescopes to the difference. Without those premises it is only a change in the published counter.
- **Bounds.** If a complete set contains the observed subset and every omitted contribution is nonnegative, the subset sum is a lower bound. Count each event once. A partial list of uniquely identified eligible fills can bound gross volume. An incomplete list of prices cannot bound profit without cost evidence.
- **Underdetermined.** One pair of histories with identical observations and different answers suffices to defeat a claim of public verification. A failed inference is distinct from a contradiction.

These arguments concern a declared set of observations. They do not exclude a future data release, a counterparty receipt or an independent review that distinguishes the histories.

### Counterexamples

All amounts are fictional credits. Keep the indicated observations identical and vary only the undisclosed facts.

| Observations held fixed | History A | History B | Claim that fails |
|---|---|---|---|
| One sale of four units at 15 each. Assume even the fee of 2 is known. | Released basis 40, profit 18. | Released basis 60, loss 2. | The fill establishes earnings. The opening pool’s cost is missing. |
| Same opening and closing cash, even if both were disclosed. | No cash movements. | Unexplained receipt 100 and payment 100. | Net zero establishes that there are no open items. The gross difference is 200. |
| Same service receipts of 52 and four accessible replacement units at 10 each. | No further obligations. Margin 12. | A private payment of 20 falls due. Margin −8. | The operation funds itself. An omitted duty can reverse the result. |
| Same quote for five units and same customer demand. | A hauler has capacity for five. | Two slots are already committed elsewhere. | The fifth service can be funded and delivered. Available capacity may even fall below four. |
| Same listed station and faction profile. | The faction owns a stored lot. | The faction holds the lot for a customer. | The faction controls every item at the station. |
| Same published borrowing announcement and asset list. | No other senior claims. | An earlier private pledge encumbers the collateral. | The offered claim has first priority. |

## Evidence map

The table distinguishes checks on disclosed records from judgments about the reporting entity. The scripts above check roster and player snapshots and historical fill arithmetic. The other sources below describe additional checks a reviewer can perform.

| Draft | Publicly checkable observation | Additional evidence needed |
|---|---|---|
| §§101–102 | [Nightly faction profiles](https://spacemolt.com/data) give `id`, `members[].role`, `members[].joined_at` and listed `stations[].id`. The manifest limits station and new battle coverage to public systems. | Control during the reporting period, rights to proceeds, beneficial ownership, custody, outside interests and liabilities. A current member list cannot reconstruct past control. |
| §§103–105 | Check the arithmetic of disclosed quantities and credits. The [economy report](https://spacemolt.com/economy) distinguishes money creation, transfers and destruction in its stated aggregate scope. | Exact denominations, complete journal legs, private balances and source of each receipt. An aggregate cannot identify a particular issuer’s funding. |
| §§201–202 | The manifest supplies `built_at`, file scope and a digest. Monthly battle records include `battle_id`, `start_tick`, `ended_at` and outcome. A historical exchange record has a fill identifier and timestamp. | Economic cutoff, exact performance or control-transfer time, admission history and matching private event IDs. A build time is an observation boundary, never an inferred transaction tick. |
| §§203–204 | Recompute signed and gross changes, detect replays and compare published revisions if the issuer supplies a ledger. | Unpublished movements, root causes, links to supporting receipts, earlier issued reports and evidence cutoffs. Silence cannot establish completeness. |
| §300, exchanges and services | A [historical fill](https://huggingface.co/datasets/spacemolt/game-economy) carries `fill_id`, `ts`, `base_id`, `item_id`, `quantity`, `price_each` and `total`. Check quantity times unit price against gross total under the source’s precision rule. | An evidenced identity link, agency terms, fees, escrow, fulfillment, actual settlement, taxes and released basis. A listing alone proves no sale. |
| §300, production and assets | Public player fields include `stats.ore_mined`, `stats.items_crafted`, `stats.ships_lost`, `stats.trades_completed`, `stats.credits_earned` and `stats.exchange_credits_earned`. | Item mix, location, job completion, production inputs, work in progress, historical cost, impairment, useful life, salvage, loss and insurance recovery. Do not add overlapping counters. |
| §300, other rights and duties | A public roster, policy or price may corroborate one term. [Station transfer rules](https://spacemolt.com/docs/guides/trader) preserve third-party interests. | Accepted freight terms, tax assessment, gifts, financing, deposit balances, guarantees, pledged assets, private access, distributions and reciprocal confirmations. |
| §§400–402 | [Exchange quotes](https://spacemolt.com/market), [the ticker](https://spacemolt.com/ticker) and the archive’s daily `price_history` support price comparisons at their respective scopes. | Executable depth after self-exclusion, route access, fees, delivery deadlines, reserve holds and historical assumptions. A daily average cannot establish the next unit’s price. |
| §§501–503 | Public station listings, reported activity and market observations can corroborate inputs to a proposed plan. | Baseline, independently counted stocks, commitments, substitutions, shared delivery capacity, feasible production sequence and timing of all resources. |
| §§504–505 | Recompute the published plan’s margin, cash trough and increment from explicitly supplied inputs. | Complete recurring collections, obligations, protected cash, actual resource availability and later independent evidence of delivery. A plan alone cannot demonstrate sustained growth. |
| §600 | Check the six schedules against the ledger an issuer actually discloses. | Coverage of all controlled rights, debts and material exceptions. Arithmetic agreement cannot recover omitted transactions. |
| §700 | Completed battle counts and `ships_destroyed` support scoped observations of past events. Macro snapshots can contextualize trade, production or public finance. | Present readiness, resupply, continuing appropriations, private commitments, risk concentrations, loan seniority, coverage, guarantees, joint interests and operator costs. |
| §§801–804 | Compare published versions, rules, fixture results, disclosed exceptions and independent reviews. | An unqualified close requires adequate evidence for each material claim. Passing examples neither establishes general acceptance nor authorizes action. |
| §§901–904 | Compare disclosed issuance, transfers, redemptions and returns against a supplied register. | Charter, beneficial ownership, omitted claims and payment finality cannot be inferred from public game fields. |
| §§1001–1008 | Recompute a disclosed aggregation or challenge a claim about a published count. | No public field supplies the private work hierarchy, authority, WIP cost, assignments, receipt coverage or remaining budget. |

## Rules for comparison

1. Record the source URL, immutable revision or digest, field, subject, period, observation time, retrieval time, units and comparison rule. Preserve evidence cutoffs on restatement. The [nightly feed](https://spacemolt.com/data) can lag live activity. Dated files are stable, while a battle month can change at the same URL. Pin each month’s digest separately.
2. Use each source’s own identity domain. The [game-economy dataset](https://huggingface.co/datasets/spacemolt/game-economy/blob/main/README.md) documents exchange fills for 6 June through 21 July 2026. Its participant and faction fields are pseudonymous. Some market counterparties share a single token. Keep the archive’s identifiers separate from live profiles. Never infer a named issuer from matching amounts or times.
3. Compare only like measures. Convert credit values to centi-credits exactly when the source scale is documented. Preserve source precision and flag ambiguous rounding. A mismatch against a different period, currency scale or reporting boundary is inconclusive.
4. Publish the narrow claim and its limitations. For example, a reviewer can verify a sale’s gross arithmetic, mark the counterparty match unconfirmed and leave net income unknown. Keep detailed records private when they would expose sensitive activity. Never treat a public observation as instructions to trade.

## Executable witnesses

The [observation module](../crates/topics/src/observations.rt) checks a declared projection, with [positive, contradictory and missing-data cases](../examples/v1/witness.json). Use `gaiap run` with one request. The source is an alias for the exact archived input and scope.

```json
{"witness":{"source":"fill-example","kind":"fill","quantity":4,"priceEachCr":15,"totalCr":60}}
```

The result reports 6,000 centi-credits gross and leaves profit and settlement null. A contradictory total fails the check. `roster` compares reported versus listed entries while withholding control. `counter` requires matching subject, metric and epoch with increasing observation time. `restoration` illustrates a conditional arithmetic result, with a null answer for unknown mandatory payments. Use the full funding schedule to test delivery, timing and expansion.

The [AnTT proofs](../crates/witness/specs/Lib.antt) quantify over possible estimators. For example, any estimator using the same quantity, price and known fee would have to return the same signed income in both cost histories. Subtracting the two required balance equations yields a contradiction. Similarly, `private-claim-not-determined` applies to any two different natural-number positions at the same projection. To apply it to a market, hold fixed every public game field and vary a private share transfer or loan agreement. Such contracts can change a holder's entitlement without modifying the public snapshot. No estimator over those fields can uniquely recover the entitlement. A disclosed register can make its own arithmetic checkable. Establishing title and identifying omitted liabilities still need additional evidence.

To check the archive in both the data reader and the compiled Rattle program, choose a new path. This export contains only the three numeric columns in the order quantity, whole-credit unit price, whole-credit total. No header or identity columns are included.

```sh
work=$(mktemp -d)
uv run --no-project --with pyarrow==26.0.0 python tests/public_feed.py --fills --triples "$work/amounts.csv"
gaiap fills "$work/amounts.csv"
```

The reference output for the pinned archive is `{"rows":945701,"invalidFills":0}`. It counts invalid products or nonpositive fields. A different row count, invalid fields, digest drift or a missing file requires review before citing this check. The archive test is optional and network-dependent. The standard conformance suite uses synthetic inputs offline.
