# Productive assets across orders

When one order builds a ship and another flies it, the first pays for the ship. Each operating order bears the cost of its own measured use. Both can trace the same serial through the [§300 productive asset register](../STANDARD.md#300--earnings-capital-and-custody).

Use [the fleet event stream](../examples/faction/fleet.json) with [the example work hierarchy](../examples/faction/work.json) and a central `capital` event of 1,000,000 before tick 10. Amounts below use hundredths of a credit. This example is synthetic.

## Following a ship

| Event | Change in the books | Kestrel carrying amount |
| --- | --- | ---: |
| 10–12 | `build` pays 12,000 and 3,000 into construction and commissions the ship | 15,000 |
| 13–15 | A separately registered module costs 1,600. Fitting it leaves the two bases distinct | 15,000 |
| 16–20 | `haul` uses three of fourteen estimated jumps, reserving 1,000 for residual value. A repair costs another 500 in cash | 12,000 |
| 21 | `build` improves the ship for 2,000 and estimates thirteen more jumps | 14,000 |
| 22–23 | The meter advances from three to five. This order absorbs 2,000 | 12,000 |
| 24–26 | An impairment removes 1,100. The sixth jump costs 900 with eleven jumps left at the time of impairment | 10,000 |

The lens module records two cycles and 400 of depreciation on `haul`. Its sale for 1,300 releases 1,200 of remaining basis, leaving a gain of 100. A facility with 2,000 left on its books is lost. The next event separately records 1,400 of insurance cash. A zero-proceeds retirement removes another 500.

Across all 26 events, `build` bears a net loss of 4,400 and `haul` bears 5,000. Capital spending is 27,600 and cash repairs cost 500. Net investing cash flow is −26,300 after the sale. Operating cash flow is +900 after the recovery. Closing treasury of 974,600 plus the ship at 10,000 and station at 6,000 gives net assets of **990,600**. A close can compare these three balances to independent observations of treasury, `serial:kestrel` and `serial:lift`. Both serials are in `stock:ready:port`.

## Event contract

Every action names the asset by its `serial` in the faction register. Keep that serial across orders. A retired serial remains in the history. The event envelope supplies the effective time, evidence reference, site, work, revision and pilot. Use null work and revision for a shared purchase or expense with no direct order.

| Action | Additional fields and effect |
| --- | --- |
| `constructAsset` | `class` and `amount`. Open a build or add cash cost at the same site and work. Only the first payment may be explicitly zero to open a materials-only build. |
| `buildWithStock` | `place`, `item`, `units`. The inventory register releases the original basis directly into open construction. `materialsInCost` is part of `cost`. |
| `commissionAsset` | `life`. Transfer cost from construction to fixed assets after positive cost and commissioning evidence. |
| `acquireAsset` | `class`, `amount`, `life`. Buy an asset ready for service at its positive landed cash cost. |
| `fitModule`, `unfitModule` | `host`. Change the physical attachment of an idle module to an idle ship, facility or station at the same site. Keep its own cost and meter. |
| `improveAsset` | `amount`, `life`. Capitalize a supported cash improvement while idle and re-estimate future output. |
| `deployAsset`, `returnAsset` | Reserve or release the asset and all fitted modules together. A returning ship can change berth. Other assets retain their site. |
| `useAsset` | `meter`. Record the new cumulative reading on a deployed serial. Record each fitted module’s actual usage separately. |
| `repairAsset` | `amount`. Expense cash maintenance immediately. |
| `impairAsset` | `amount`. Write off an evidenced decline up to carrying value and recalculate the cost of remaining use. |
| `loseAsset` | Remove remaining basis as a casualty, even on deployment. Account for every attached component before closing its host. |
| `retireAsset`, `sellAsset` | Retire for zero proceeds or report positive net cash `proceeds` on sale. Release remaining basis and recognize only the difference as gain or loss. Return and detach before voluntary disposal. |
| `recoverAsset` | `loss` names the earlier loss event on this serial. `amount` is actual positive cash received, on the work that bore the loss. Each installment needs its own receipt. |

Allowed classes are `ship`, `module`, `station` and `facility`. A deployment requires work. A named pilot can have only one deployed ship. Usage must match the deployment’s work, revision and pilot. Return the asset and redeploy before changing assignments. A later revision of the same work can release it or record a casualty. Site denotes the accountable berth until the ship returns.

## Service cost and checks

Supply `life` as an object such as `{"measure":"jumps","remaining":14,"residual":1000}`. The meter starts at zero on entry to service. Keep the same unit throughout. The cost per reading follows the change in this cumulative allocation over the current estimate.

```text
cost to date = round((basis at estimate − residual)
                     × min(units since estimate, estimated units) / estimated units)
```

The [allocation function](../crates/witness/src/lib.rt) rounds to the nearest centi-credit with ties up. Splitting a reading into several events gives the same cumulative charge. Improvement and impairment reset the calculation prospectively. Impairment caps residual value at the remaining basis. Use beyond estimated output sets `pastEstimate` and leaves the residual in place for review. This profile requires a supported finite life at entry to service. Preserve uncertain or unpriced cases in the exceptions schedule until measurable. A residual estimate creates no receipt.

Each cash purchase debits `asset:construction:<serial>` or `asset:fixed:<serial>`. Each depreciation debit to `expense:depreciation:<serial>` reduces fixed assets. Transfers and later allocation of paid basis leave the spending budget unchanged. Check each row with `cost + improvements − depreciation − impairment − retiredBasis = carrying`. Repairs, sale proceeds and recoveries stay outside this equation.

The unit `serial:<serial>` moves one physical unit between `contra:register` and stock accounts for construction, ready, fitted or deployed assets. A separate `usage:<serial>` ledger pairs measured service by work with `contra:meter`. Terminal rows carry zero and retain the exit event. Preserve source evidence for control, availability, usage, impairment and actual settlement. A public ship listing alone cannot establish any of these or prove readiness.
