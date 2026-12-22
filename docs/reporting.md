# Publishing and comparing a close

The [reporting module](../crates/topics/src/reporting.rt) accepts `report`, `disclosure` and `compareReports`. The [worked cases](../examples/v1/reporting.json) show each input, its result and examples of rejected submissions. Amounts are whole centi-credits in the signed 64-bit input range. Stocks, costs and counts are nonnegative except for the signed fields described below. Dates use one declared clock throughout a submission.

## Six schedules under §600

Submit the source schedules alongside the computed checks. The validator reports differences as **computed minus stated**. It keeps the evidence limitations separate from the arithmetic.

| Schedule | Required reconciliation |
|---|---|
| Position | Available and restricted cash, net receivables, supplies, sale stock, work in progress, productive assets and other assets less obligations equal closing net assets. Allowances cannot exceed claims. Outside interests are a signed portion of equity. |
| Performance | External revenue plus established recoveries and signed extraordinary results less related costs, other operating expenses, impairments, casualties, financing costs and signed tax equal the recorded result. |
| Cash flows | Opening cash including restrictions plus signed operating, investing and financing movements plus unidentified receipts less unidentified payments equals closing total cash. The signed change in restricted funds reconciles separately. |
| Net assets | Opening net assets plus signed opening corrections, owner contributions, recorded result, signed other adjustments and signed unexplained residuals less distributions equal closing net assets. Keep the unexplained residual outside earnings. |
| Replacement | Provide one joint scenario with the sites and deadline. The checker evaluates the actual [funding request](funding.md) through `plan`, `station` or `continuity`. A finite project can use `completion` with available resources, completion cost and residual duties. |
| Notes | Give policy and evidence coverage references. Supply references for estimates, book-to-tax differences, related parties, jobs, escrow, commitments, concentration, contingencies, disputes and changes since issue. Use explicit `null` for inapplicable notes. |

`summary.openingNetAssets`, `summary.closingNetAssets` and `summary.recordedResult` are signed totals from the measured books. A journal of movements alone lacks the opening stocks and recognition evidence needed to supply them. The issuer retains those supporting records.

The earnings bridge starts with the reported result less separately listed recoveries and extraordinary items, shown as `beforeSpecials`. Add signed `timing` adjustments, subtract the signed result of `otherNonrepeatable` activity, and add back `supersededCost` already expensed for supplies or wear that the replacement outlay will cover. The difference against planned collections less other recurring payments is `bridgeDifference`. The funding model then deducts replacement, mandatory payments and new reserves once. Omit the calculation by specifying `bridge: null` for finite projects or unavailable margins. A missing bridge to a numeric replacement margin or a nonzero difference prevents closing.

For example, the station earns 12 cr. Adding back 40 cr of water consumed reconciles earnings to 52 cr of receipts. Repurchasing water for 56 cr leaves a deficit of 4 cr. The first fixture closes with that deficit. The fifth fixture counts the released cost twice. Its financial schedules still balance, and its 40 cr bridge discrepancy keeps the report provisional.

Group members declare power, exposure to results and ability to exercise that power, together with a reference to the supporting evidence. The three conditions must hold for consolidation. A known negative condition rules control out. Missing support, undecidable control, a contradictory inclusion decision, residual internal balances, flows or margins, or a discrepancy in outside interests limits the scope claim. Missing entities cannot be detected from a declaration alone.

## Closing and evidence under §800

The period runs from the opening boundary through the economic close, with a separate knowledge cutoff at or after close. The first issue names the reason a comparative is unavailable. Otherwise link a distinct prior ID for the same entity. An ordinary comparative ends at the new opening with matching net assets before opening corrections. A restatement links the original period, a later knowledge cutoff and a changes reference. Preserve both reports.

When rules or game versions change, `ruleChange` records the topic, scope, recognition, measurement, presentation, disclosure, effective version, transition and worked counterexample. A change in an estimate belongs in the new period. The checker verifies references and dates, leaving the substantive policy decision to the reviewer.

Each exception names its stable ID, kind (`right`, `duty`, `evidence` or `dispute`), affected assertion, responsible party, evidence needed and materiality. Include both signed range endpoints when supportable or leave both null. A material gap limits the named assertion and keeps the overall report provisional. Other supported figures remain available. Unknown inflows and outflows keep a report provisional even if they offset. The same treatment applies to an unavailable replacement baseline, free cash above stated availability, inconsistent deadlines, unreconciled activity totals, a broken comparative or failed schedule reconciliation. A documented funding deficit alone does not block a close.

The result preserves the submitted status only when the checks pass. A self-declaration remains separate from an independent review reference. The latter requires a named scope, a distinct external reviewer and a declaration of independence. The checker cannot authenticate that declaration or establish an audit opinion. No output authorizes an action.

## Activity disclosures under §700

Supply one tagged `disclosure` per applicable activity, or include them together as the report's `activities`. Use one period and boundary. Different order or customer groupings must reconcile before publication.

| Topic | Interpretation |
|---|---|
| `merchant` | Deduct fees from realized gross fills. Each distinct venue supplies disjoint surplus stock and a single eligible price level. Remove owned bids and deduct selling and haulage costs for the matched quantity. Skip unprofitable exits. Restricted cash stays separate. |
| `producer` | Deduct abnormal waste in input units. Preserve actual output in its own units. Separate starvation from other downtime and show the gap between required and replacement throughput, backlog and tenant obligations. |
| `carrier` | Freight and fares less penalties and refunds belong to the carrier. Keep station receipts, terms and custody separate. Compare additional waiting demand with spare slots. |
| `venture` | Select exactly one of direct rights less duties or a separate venture interest. Compare the closing amount to opening plus contributions and signed result less distributions. Flag dependence on revocable access. |
| `lender` | Group each borrower once, recording principal, allowance and overdue balance at close. Compute the largest gross exposure and compare withdrawals due with cash less pledged cash. Uncollected loans provide no liquidity. |
| `insurer` | Add all incremental claims from the same raid to existing unpaid claims. Compare against available cash. Missing estimates of unreported losses leave the full gap unknown while preserving the minimum gap. Unearned premiums remain a liability. |
| `defense` | Separate usable appropriations, assigned pilots, owned assets, mission-ready assets and the subset with repeat service evidence. Use the report end as the assessment date. Require a dated observation with mission and evidence references valid on that date. Sustained counts also require encounter, resupply and repeat sortie references. Stale or missing observations give unknown readiness. Losses, lead time and unmet service are separate. Prevented damage earns zero. |
| `operator` | Reconcile distinct order costs to actual entity cost. Count idle assigned time. Keep imputed costs and signed modeled savings separate. A measured comparison needs an observed comparable baseline. |

For §804, submit two independently computed finding arrays for one named case and rule version. `compareReports` compares the ordered findings and assumptions separately, including nulls. Different implementation IDs with exact agreement pass that case. Authors must establish independence, explain disagreements and publish the adoption decision separately.
