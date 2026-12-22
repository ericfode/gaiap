# Stock and work in process

A faction can hold the same commodity at a depot, in a ship’s cargo and in its tank. Each `(place, item)` has its own physical quantity and carrying amount. Use stable aliases such as `port`, `cargo.ace` and `tank.ace`. The event’s `site` records where the action happened. The `place` identifies the actual holding. Keep third-party goods outside owned stock. The market module controls places beginning with `escrow.`.

Replay the faction’s history through the reporting cutoff, including events before the opening date. A transfer changes custody and carries the same cost to the receiving pool. It has no effect on profit. An open batch keeps its identity across changes in work revision, pilot assignment and reporting period.

## Event actions

Each row below gives the single key inside `action` and the fields in its value. Use integral positive units, nonnegative amounts in centi-credits and a distinct receipt reference on each economic event. Record an evidenced zero explicitly. If basis or proceeds are unknown, resolve that gap before posting a priced event. A public price or a plan cannot supply the missing cost.

| Action | Fields | What the evidence establishes |
| --- | --- | --- |
| `purchase` | `place, item, units, landed` | Received goods and total cash paid, including necessary inbound charges. |
| `mine` | `place, item, units, cost` | Recovered output and the attributable extraction cost paid from treasury in this event. |
| `transferStock` | `from, to, item, units` | Units moved between distinct holdings under the same control. |
| `useStock` | `place, item, units` | Units consumed in operations. |
| `loseStock` | `place, item, units` | Loss established by evidence. A count discrepancy alone stays open for investigation. |
| `sellStock` | `place, item, units, gross, fee` | A settled direct sale, with total proceeds before the separate selling fee. Use the market module for an escrowed fill. |
| `issueStock` | `job, place, item, units` | Materials assigned to this work’s batch. The first issue opens it. |
| `returnStock` | `job, place, item, units` | Unused material actually recovered into the specified holding. |
| `convertJob` | `job, cost` and optional `inputs` | Additional cash conversion cost and any irreversible material consumption. Each input has `item, units`. Name each item once. At least one movement is required. |
| `completeJob` | `job, place, item, units` | One finished output received. Completion confirms consumption of all remaining assigned inputs. Return unused inputs first. |
| `cancelJob` | `job` and conditional `writeOff` | Cancellation with confirmation of any irreversible loss. Held materials await separate return. |

The job key is the pair `(work, job)`. A closed key cannot be reopened. Only recovery of still-held units can follow cancellation. The report keeps `awaitingReturn` true until the last unit returns, including zero-cost units. If any material was consumed or any conversion cost incurred, supply `writeOff` equal to the consumed basis plus conversion cost, including an explicit zero for consumed material with zero basis. Keep the batch open if the loss has yet to be established. Charge neither recoverable inputs nor expected future costs to the loss.

The cash fields capture new payments. For example, when a batch burns fuel already in stock, issue the fuel and record its consumption in `inputs`. Charge only additional cash to `cost`. This also works for extraction jobs with existing inputs. A direct `mine` receipt is for extraction settled in the same event. Recording the output again as `completeJob` would duplicate it. The replay checks repeated receipts and job closure. It cannot identify the same economic event deliberately filed under unrelated receipt aliases. Use one authoritative receipt per event.

## Accounts and valuation

For each item the unit is `item:<item>`. Positive balances in `stock:<place>:<item>` count physical units. `stock:wip:<work>:<job>:<item>` counts held job inputs. A transfer credits the source and debits the destination. Receipts credit `contra:received`, use, sales and loss debit `contra:issued`, and material consumption debits `contra:consumed`. A cancellation debits `memo:cancelled:<work>:<job>` and credits `contra:cancelled` for one `memo:jobs`, even when no monetary loss occurs.

The paired monetary balances use unit `cr`. A zero carrying amount leaves the physical movement intact and creates no zero-valued monetary line.

| Movement | Debit | Credit |
| --- | --- | --- |
| Direct purchase or extraction | `asset:stock:<place>:<item>` | `asset:treasury` |
| Transfer | Destination stock asset | Source stock asset |
| Issue to a job | `asset:wip:<work>:<job>` | Source stock asset |
| Conversion payment | Job asset | `asset:treasury` |
| Return or completion | Destination stock asset | Job asset |
| Confirmed cancellation loss | `expense:loss` | Job asset |
| Operating use or loss | `expense:consumables` or `expense:loss` | Source stock asset |
| Settled sale | `asset:treasury` | `revenue:market_sale` |
| Selling fee | `expense:selling_fees` | `asset:treasury` |
| Goods sold | `expense:cost_of_sales` | Source stock asset |

The model calls the [verified release calculation](../crates/witness/src/lib.rt) for every withdrawal. For a pool with quantity `Q` and carrying amount `B`, issuing `q` units releases `floor((q × B + floor(Q / 2)) / Q)`. The remaining pool retains exactly the difference. A final withdrawal releases the entire residual. The same rule applies to partial consumption and returns of materials held by a job. For example, three units carried at 100 release 33, then 34, then 33 on successive single-unit withdrawals.

Consumption within a batch moves physical quantities out of held inputs. The monetary basis was already assigned on issue. Completion transfers it once with conversion costs to finished stock. The job report retains historical `consumed`, `materialsUsed`, `conversion`, `released` and `writtenOff` amounts. Only `carrying` contributes to `wipBasis`. The `inventoryBasis` total includes restricted sell-order stock while it remains owned. Do not treat every holding as spendable.

## Worked replay

The [sample events](../examples/faction/stores.json) use [two work orders](../examples/faction/work.json). With 1,000,000 opening treasury and no other events, the haul order buys 20 fuel for 2,400. Two units burned, one lost and two sold leave 15 units worth 1,800 across three places. The sale earns 400 gross and incurs 20 of fees. After 240 of fuel use, 120 of loss and 240 of goods sold, the order loses 220.

The build order’s kiln consumes ore worth 450 and catalyst worth 30. It adds 120 of conversion cost and finishes three plates worth 600 in total. At tick 26, cancellation of the trial batch writes off 75 and leaves one ore worth 50 in custody. The tick 27 return restores that ore to port. At tick 29, the brace batch still carries one consumed plate worth 200 and 40 of conversion cost.

| Closing measure | Centi-credits |
| --- | ---: |
| Treasury | 997,185 |
| Stock | 2,280 |
| Work in process | 240 |
| Total assets | 999,705 |
| Revenue | 400 |
| Expenses | 695 |
| Net result | −295 |

This example tests the postings. Independent cutoff counts are still needed to reconcile the balances. The model checks quantity availability, receipt identity, arithmetic and lifecycle. It relies on the evidence provider for physical custody, normal cost eligibility, actual process yield and irreversible loss. A batch supports one output line. Joint products require a documented allocation before admission.
