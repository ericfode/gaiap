# Replacement, growth and value

The [draft](../STANDARD.md) asks whether an organization could repeat its work, replace what it used and still grow. The [reference implementation](../crates/topics/src/funding.rt) checks submitted plans. A failed plan can coexist with a feasible alternative. No result instructs a pilot to trade.

Use one `input` object from the [original cases](../examples/cases.json) or [extended cases](../examples/v1/funding.json). Amounts use integer centi-credits. Quantities, prices and ticks range from zero to 9,223,372,036,854,775,807. The model uses signed 128-bit intermediates. All simultaneous uses of a resource must appear in the same request with the same resource identifier.

## Comparing values under §§400–402

`valuation` covers one item and site at two counts. Give each count a source, tick, units, available units after restrictions, reference price per unit and total valuation discount. Retain the sources and policies alongside the result.

- The closing carrying amount comes from the books. The ordinary recovery estimate multiplies closing units by proceeds per unit less total completion, transport and selling costs per unit.
- Liquidity allocates the available units to bids in submitted order. Each bid has one ID, depth, quote tick, expected arrival, unit price, fee and haulage per unit. A bid must be external, accessible, current at close and reachable from close through the deadline. Negative net bids are skipped. The result lists age, eligibility and fill by bid, net proceeds and unmatched units. A zero fill can reflect missing evidence.
- Replacement prices the entire closing position at one supplied all-in unit cost. Use `null` if that quote cannot cover every unit. Strategic value is the difference between the objective with and without the marginal unit. Its units belong to the objective. Unknown carrying amount, ordinary recovery and strategic value can each be `null`.
- The bridge uses the opening price first. Change total units, then unavailable units, then reprice the closing available units, then change the discount. The opening mark plus these four changes equals the closing mark. A change of site requires new counts and a transfer record. The bridge cannot infer the reason for a restriction.

The measures describe the same stock. Never sum them. The smaller `bid` request splits one already eligible gross bid across competing lots and tracks unmet volume. Combine all eligible sites in this request before allocating a shared external bid.

## A funding plan under §§501–504

A `plan` supplies limits, claims, opening `free` cash above the reserve floor and ordered cash steps. Every limit names a resource and a supply. Use `{"exactCount":{"quantity":2}}` for an exhaustive count, `{"atLeast":{"quantity":2}}` for a verified lower bound and `"unknown"` for missing evidence. Combine all claims for a given resource. An exact deficit proves a shortage. An insufficient lower bound leaves capacity uncertain.

At each cash step, count repeatable collections when usable. Deduct recurring payments, replacement outlays, mandatory payments and increases to protected reserves exactly once. Record usable outside support separately. Exclude financing, asset liquidation and extraordinary receipts from collections. If a payment precedes a receipt, split the steps even within a tick. A missing price requires a `null` cash step instead of a guessed zero.

The margin sums those net flows. The interim gap is the largest amount by which opening free cash plus cumulative flows falls below zero, including the opening balance. A negative margin or a positive interim gap rules out self-funding. Unpriced plans and plans without proven physical coverage withhold the margin and gap. `includingSupport` shows the closing result with support. In `continuity`, `supportedGap` checks the timing of that support as well.

For one station, `station` tests the four inputs in the draft example or any declared count. Use delivered marginal prices in execution order, plus demand-backed service slots. Mark the offer list complete only when all accessible sources are known. A `null` required count means the baseline cannot be established. One funded extra unit demonstrates one feasible increment.

## Dated plans and growth under §§501–505

`continuity` names a service, baseline, proposed increment, deadline and free cash. Each stock ID identifies its item, place and custody state. Include each usable unit once. Give its unit, opening count or `null`, a minimum floor and a closing target at least as high as both the floor and known opening count. This comparison conserves opening stock. A deliberate reduction requires a separate disclosed policy comparison.

Every step has a unique ID, tick, action, claims and cash. Use nondecreasing ticks no later than the deadline. Supply all competing capacity claims, such as a named seller’s depth, plant power, a route or a shared pilot. Include the tick in the key when capacity renews. Each purchase, job and movement needs a capacity claim.

| Action | Effect |
|---|---|
| `buy` | Schedule outputs for their ready tick. Include the delivered purchase cost once in cash. |
| `make` | Withdraw inputs now, then schedule outputs. A recipe cannot bootstrap itself on its own future output. |
| `move` | Remove units at departure, count them in transit, then release the same units at the destination. |
| `serve` | Consume inputs and count delivered services. Each service automatically claims one `crew` and one `demand` unit. |
| `loss`, `sale` | Withdraw the specified lots. Enter actual eligible cash separately. |
| `due` | Check cumulative service delivery at this point in the schedule. |
| `cash` | Record a payment or collection with no physical change. Its action payload is `null`. |

Receipts due by a step arrive before its withdrawals. Outputs created by the step first become usable at the next step or the final count. `pending` includes `inTransit`. A negative scheduled closing quantity shows an unmet requirement. The result retains simultaneous capacity, floor, final count and deadline failures. The caller must establish rights, prices, route feasibility, recipe yields, lead times and completeness of costs and claims. Use unknown limits or cash when evidence is insufficient.

Alternative schedules reuse the same resources, horizon, opening positions, baseline and dated service commitments. Each supplies an ID, increment and complete steps. The frontier reports the largest demonstrated self-funded increment. Its upper bound is the tighter of the known exhaustive crew and demand counts less the baseline. Only a matching feasible plan earns `maximum: true`, conditional on those supplied limits. A different technology or a revised limit requires a new comparison.

Growth is assessed for the primary plan alone. A funded increment remains a forecast until supported by subsequent observation. An observation must reference its source and cover delivery, dated commitments, own funding, closing capacity, minimum and closing free cash, and each stock’s use, minimum and closing count. `countDifference` and `useDifference` subtract the scheduled value from the independent observation. A discrepancy blocks the achievement verdict in this conservative model. The checker cannot authenticate the source or certify continued growth beyond the declared horizon.
