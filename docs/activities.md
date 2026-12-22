# Recognition schedules

These [Rattle calculations](../crates/topics/src/activities.rt) apply the proposed §300 treatments to one transaction, lot, period or contract at a time. The [test cases](../examples/v1/activities.json) give the input fields and exact results, including malformed submissions. Each request consists of one named object. Amounts are integer centi-credits. Quantities, allocation weights and time intervals use their own whole units. `null` means that evidence is missing where the schedule permits uncertainty.

Use the originating event and its evidence to identify each schedule in the workpapers. Store the approved postings once in the ledger. The schedules show calculations for review. Combining the same sale in a bundle calculation and again as a cash receipt does not earn additional income.

## Sales and production

**`bundle`** allocates contract price among promises in stable order using their documented relative weights. Only a transferred promise contributes to seller revenue and releases its basis. A missing transferred basis leaves total cost and profit unknown. The customer has paid `collected` to the agent, who has earned and withheld `agentFee` on the seller's behalf. The seller accounts for the gross sale, the fee and the net remittance separately. Excess collections create a duty to perform. A short collection leaves a receivable. This assumes one contract with enforceable net settlement.

**`production`** processes confirmed changes to one job during the period. Each input is one identified lot. Split its quantity in order among productive use, abnormal waste, returns and the amount still held. Productive use enters the job. Abnormal waste goes to expense. Only the unused, unreturned remainder stays restricted. A final close rejects any remainder still held.

The job pool adds productive inputs, incremental fuel, earned labor and normal overhead to opening work in progress. Charge a cost in one place only. Mining can start without material inputs. Split the pool among confirmed outputs, including by-products, and unfinished work using documented weights. A positive `wipWeight` reserves a share for unfinished work. When nothing has completed, omit output rows and provide a positive unfinished weight. Carry only the resulting `wip` into the next period. A forecast supplies no output.

Both schedules round cumulative allocations to the nearest centi-credit, with ties up. Each row gets the difference between consecutive rounded amounts. The final destination receives the remainder. All positive weights together must fit the nonnegative signed 64-bit input range. For an input basis of 1,005 and ten identical units, six used, one wasted, one returned and two held receive 603, 101, 100 and 201 respectively. The job receives 603. These amounts reconcile independently of the number of finished units.

**`stockReview`** tests one previously classified position. Sale inventory uses the lower of cost and evidenced ordinary proceeds after completion, transport and selling costs, floored at zero. Supplies held for use retain cost less `provenLoss`. Enter zero only if service utility is intact. A missing valuation input withholds the affected result. Keep executable bids and emergency replacement quotes in their own schedules.

## Long-lived assets and insurance

**`asset`** rolls one identified asset from opening carrying value through capital additions, service cost, impairment and any retirement. Provide a separate row for each period or change in service conditions. `building` blocks depreciation. For a `commissioned` asset, `life` supplies supported residual value and service units used and remaining at the period's start. Time-based straight-line allocation uses elapsed and remaining periods in the same fields. Capital additions take effect before service. For a life that cannot be determined, `null` records the uncertainty and leaves depreciation unallocated. A `lost` or `disposed` asset retires all remaining basis. Established disposal proceeds affect the result, salvage estimates stay separate and routine maintenance is expensed. Insurance claims belong in the coverage schedule.

**`coverage`** shows the policyholder and insurer views separately, assuming a prepaid premium earned uniformly over the term. `established` includes payments already received. Only the outstanding balance remains a receivable. Possible additional recoveries have no effect on the recognized asset or earnings. The insurer adds supported unreported losses to unpaid established claims. `stress` is an incremental simultaneous loss scenario beyond reserves. If the unreported amount is unknown, total claim liability, underwriting result and the stress gap remain unresolved. An assessed default payable is a separate duty in the ledger, even when a corresponding recovery is possible.

## Credit, tax and treasury

**`credit`** reconciles one loan together with an optional guarantee and the lender's demand liquidity. Supply cumulative principal, accrued interest and their respective settlements. The allowance reduces the lender's carrying value and leaves the borrower's obligation unchanged. This example assumes one maturity date with the full outstanding balance due at that date. Use the same clock for `maturity` and `asOf`. The withdrawal test uses free cash after restrictions. Pledged assets and loans due now provide no immediate cash. Record the maximum guarantee separately. A binding, probable obligation requires a measured loss or an explicit unknown. For no guarantee, use zero maximum and loss and set both flags to false.

**`tax`** reconciles signed pre-tax income by jurisdiction. The example estimates a flat basis-point rate on positive adjusted income, and a supplied assessment supersedes that estimate. Only documented application reduces prepayments. Direct cash payment further reduces the payable. The calculation assumes no carryforwards or deferred taxes. It accepts the preparer's evidenced terms and supplies no jurisdiction-specific rate.

**`funds`** classifies distinct external receipts by source, economic terms, restrictions and origin. Select `earned`, `appropriation`, `contribution`, `advance`, `gift` or `starter` based on the underlying rights. Refundable advances are liabilities. Only unrestricted repeatable earnings enter the self-funding column. Recurring appropriations appear separately. The `creation`, `transfer` and `unknown` origin tags describe the money supply independently of revenue. Group totals require elimination of internal flows and selection of a single side of each external transfer.

**`access`** capitalizes an identifiable, controlled and continuing right at supported cost. An unpriced qualifying right remains disclosed. Other activities, including reputation building, report operational benefit and expense supported outlays. Record termination conditions and dependency in either case.

## Evidence limits

Contract terms, control, service potential, useful life, supportability of estimates, source identity and allocation weights require evidence outside these calculations. The [draft](../STANDARD.md) also requires notes on material aging, concentration and dependencies. Numeric agreement establishes consistency with the supplied facts. It cannot establish their completeness, prove rights to an asset or authorize an order.
