# What the GAIAP model checks

The [draft](STANDARD.md) defines the accounting practices. This document describes one executable interpretation of a subset of those practices. All examples use invented data. Amounts use arbitrary-precision integers in centi-credits. Counts are natural numbers. Each journal models a single entity and a single pool of fungible inventory with known cost.

## Three questions

1. **What did we know at close?** Admit evidence once, then select entries by effective and admission times.
2. **What changed?** Apply those events to the books. Check credits and physical units independently.
3. **What could we repeat?** Evaluate a specified plan against available resources and the cash balance at every deadline.

Market quotes enter the third calculation. A change to the price of tomorrow’s water leaves yesterday’s service revenue and released cost unchanged.

## Trace the rules to proofs

| Draft | Claim checked by Lean | Scope |
|---|---|---|
| §§103–104 | [`run_reconciles`](GAIAP/Books.lean) | Every successful event sequence preserves the accounting equation from a balanced opening and reconciles the change in units. |
| §§201–204 | [`replay_once`, `preserves_issued_close`, `cannot_resolve_twice`](GAIAP/Evidence.lean) | Replaying an accepted event leaves the journal unchanged. Later evidence preserves an earlier knowledge cutoff. A second receipt cannot resolve the same root. |
| §300 | [`release_le_basis`, `release_all`, `purchase_preserves_earnings`](GAIAP/Books.lean) | An eligible withdrawal cannot release more than the pool holds. Full depletion releases all remaining cost. A paid purchase leaves income unchanged. |
| §§102, 300 | [`handoff_preserves_ownership`, `assignment_preserves_obligation`](GAIAP/Evidence.lean) | Changing a custodian leaves ownership intact. Ending an assignment retains the job’s reservation and accountable party. |
| §§101, 300 | [`delivery_reconciles`, `settlement_once`, `eliminates_internal_margin`](GAIAP/Freight.lean) | Seller and buyer agree on the claim. Settlement clears it once. Consolidating a controlled pair removes the internal margin. |
| §§401, 503 | [`fills_total`, `funded_plan_sound`, `unpriced_shortage`](GAIAP/Capacity.lean) | Total fills equal the smaller of depth and demand. Every funded plan respects each shared limit. A proven shortfall withholds the cash margin. |
| §504 | [`lowPoint_spec`, `bridge_minimal`, `selfFunding_spec`](GAIAP/Funding.lean) | The computed bridge is the least additional opening liquidity needed for every prefix of the dated flows. Self-funding also preserves opening capital at the end. |
| §§504–505 | [`service_to_replacement`, `next_unit`, `funded_requires_extra_unit`](GAIAP/Station.lean) | A service’s earnings reconcile to replacement margin. The marginal unit consumes its own price and depth. Funding an increment requires enough units and collections. |
| §505 | [`restoration_threshold`, `expansion_threshold`](GAIAP/Thresholds.lean) | Both thresholds in the station example hold in both directions for any uniform price. |

## Recognition and measurement

The reduced balance sheet has cash, restricted funds, inventory at incurred cost and loan principal. Positive unexplained receipts and payments are tracked separately. For a balanced opening and any successful close, the model enforces

```text
cash + restricted cash + inventory basis − debt
  = contributions + earnings + pending receipts − pending payments

earnings = revenue − cost of sales − supplies used − selling fees
closing units = opening units + purchases − sales − use
```

A purchase adds its landed cost. Releasing `n` units from a pool of `q > 0` with basis `b` costs `floor((n × b + floor(q / 2)) / q)`. Half a centi-credit rounds up. The pool retains the remainder for later releases. A zero price must be evidenced. Missing acquisition costs fall outside this known-cost model.

The journal key is a source, epoch and event ID. A repeated key must agree on effective time and payload. A new entry must have ordered effective, observation and admission times, and admission must be chronological. The two cutoffs are inclusive. The close processes effective time first, then admission order within a tick. Seal an issued report’s knowledge cutoff before adding new evidence.

The modeled correction reclassifies one entire unidentified receipt as earned revenue. It names its original event and must match the amount, epoch and economic tick. Only the original receipt moves cash. The low-level `post` function checks amounts. Use `admitEntry` before `close` to enforce identity and evidence rules. A rejected close has no partial balance.

Freight uses the terms of the §300 example. An independent carrier is paid on delivery. The price becomes a reciprocal receivable and payable. When consolidating a controlled seller and buyer, the stock remains unsold and the carrier’s work is necessary inbound freight. Under those assumptions, group inventory is the seller’s basis plus freight. Cash changes are measured from before reward funding.

## Capacity and liquidity

Give each shared resource one key for its entire usable capacity over the horizon. Submit all competing claims together. A plan can include several claims for a single hauler, sale order or batch. An exact count below the combined claims proves a shortage. A lower bound below the claims leaves capacity unknown. A sufficient lower bound proves coverage for this plan.

Split cash flows at every due date. Within one step, collections are usable when payments fall due. Split the step if a bill must be paid first. Use disjoint payments and include any additions to protected reserves. The model computes

```text
net = collections − other recurring outlays − replacement − mandatory payments − reserve increases
margin = sum of net flows
interim gap = max(0, −opening free cash − minimum cumulative net flow)
```

The minimum includes the empty prefix. Opening free cash is the amount **above** the opening floor. A plan can end with a positive margin while needing a bridge. A negative margin can have a zero bridge if capital is available. Recurring outside support appears separately. Its inclusion in a closing total does not establish timely funding.

The station model assumes one input and one demand-backed slot per service. It spends the period’s repeatable collections once, then buys the baseline plus any proposed increment from the same sequence of delivered marginal prices. The caller supplies prices in execution order, including fees and transport. Exclude owned orders, expired offers and quantities that cannot arrive in time. Set `complete` only when the available sources are exhaustive.

## Running another implementation

[The cases](examples/cases.json) supply independent expected outputs for all ten minimum examples in §800 and additional boundary cases. Compare JSON values ignoring object key order. Arrays preserve order. Use explicit `null` when evidence is missing. An unknown margin and a zero margin answer different questions.

The [runner](Main.lean) accepts one request with `lake exe gaiap run FILE.json`. Copy any fixture’s `input` object or edit [station.json](examples/station.json). Use `lake exe gaiap check FILE.json` for an array of cases with unique IDs and exact expected outputs. Malformed inputs, impossible ledger posts and conflicting evidence cause a failed check.

| Request | Interpretation |
|---|---|
| `ledger` | Zero opening and a sequence of distinct events with synthetic IDs. Include opening funding explicitly. A separate estimate never enters the books. |
| `journal` | Entries in admission order and one or more economic and knowledge cutoffs. Use for duplicate observations and late receipts. |
| `handoff`, `endAssignment` | Move the custody of a lot or end an assignment on an open job. |
| `freight` | Evaluate a shipment at delivery, payment and hypothetical consolidation. |
| `bid` | Allocate a single eligible bid among lots in list order, before fees. |
| `plan` | Supply shared limits, claims, opening free cash and chronological steps. Missing limits mean unknown. Use `cash: null` for an unpriced plan. |
| `station` | Compare baseline and one extra service. Supply `required: null` if the baseline cannot be established. |

## Limits of the result

The proofs apply to the definitions above. The reference model does not authenticate evidence, establish control, discover missing resources, choose the cheapest route or certify that management supplied a complete plan. A failed proposed plan alone cannot rule out every alternative. The station example tests one increment over one horizon. Sustained growth and growth achieved require further evidence.

The current formal scope excludes partial corrections, production cost allocation, impairment, taxes, long-lived assets, multi-period depreciation, complex consolidation and mission readiness. These remain part of the written draft where applicable. The JSON runner and the case expectations are executable checks. The named theorems are checked separately by Lean.
