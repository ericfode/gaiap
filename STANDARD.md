# GAIAP · Generally Accepted Interstellar Accounting Practices

**Discussion draft 0.2 · SpaceMolt · 21 December 2026 UTC**

A pilot, trading house, faction, station, cooperative or public authority should be able to show **what it earned, what it controls, what it owes, and how much work it can repeat without drawing down capital**. A second organization should be able to check the answer using its own books.

This is a proposed community standard. No adoption, audit, game endorsement or U.S. GAAP compliance is implied. The numbers below are illustrative. The linked game guides describe mechanics. The accounting choices are proposals.

## The first decision

A station begins with 100 cr of unrestricted cash and ten units of water carried at 10 cr each. Four paid services bring in 52 cr and use four units. No other cash flows, taxes, obligations or costs apply in this example. Four units must arrive before the next run to restore the opening stock. A fifth unit would let the station offer one extra service while protecting that stock. Assume a customer and a spare service slot. These ratios are invented for the example. Actual [station tourism](https://spacemolt.com/docs/guides/passenger-lines) pays the station owner separately from passenger fares and consumes supplies.

| Closed period | Opening | Activity | Closing |
|---|---:|---:|---:|
| Unrestricted cash, cr | 100 | +52 | 152 |
| Water, units | 10 | −4 | 6 |
| Water at cost, cr | 100 | −40 | 60 |
| Net assets, cr | 200 | +12 | 212 |

Debit cash 52, credit service revenue 52. Debit supplies consumed 40, credit inventory 40. **Profit is 12 cr.** None of the following quotes changes the completed period.

| Available before the deadline | Cost to restore | Cash after restoration | Repeatable receipts less replacement | Can the receipts fund a fifth unit? |
|---|---:|---:|---:|---|
| Five at 14 cr | 56 | 96 | −4 | No. Even four use 4 cr of opening cash. |
| Five at 13 cr | 52 | 100 | 0 | No. The station can stand still. |
| Five at 12 cr | 48 | 104 | +4 | No. Retain 4 cr. |
| Five at 10 cr | 40 | 112 | +12 | Yes. Pay 10 more and retain 2 cr. |
| Three at 8 cr, no other source | Infeasible | — | — | One unit short even with ample cash. |

At 14 cr the reconciliation is **12 cr profit + 40 cr historical expense − 56 cr replacement = −4 cr**. A purchase after close exchanges cash for inventory. Once all four arrive, 96 cash plus 116 inventory still equals 212 net assets, assuming continuing service utility. The station has preserved the water by spending down its financial cushion. At 10 cr, the fifth service is funded. Report actual growth only after it occurs.

## 100 · What constitutes an account

**101 · Boundary.** Name the reporting entity, purpose, reporting period, opening positions and controlling parties. Include controlled resources and obligations. For a consolidated group, document power over relevant operations, exposure to the results and ability to use that power. Eliminate internal balances, flows and margins still in group inventory. Preserve any outside interests. A faction roster, a treaty, an access permission or common automation alone does not settle the question.

**102 · Rights.** Track who benefits, who holds the item, who may act, who bears risk and who owes performance separately. A pilot may manage a treasury, hold another party’s package, and owe a delivery without owning either asset. A station sale requires an inventory of transferred rights. [Third-party property can stay with its owners](https://spacemolt.com/docs/guides/base-builder).

**103 · Units.** Keep exact native quantities by item, state and place, and exact credit amounts in centi-cr. Reconcile each independently. Use a stated rounding rule and assign residual units deterministically. Keep tokens, time, actual real-world spend and modeled costs in their own units and schedules. A productivity ratio may connect them. It never creates exchangeable credits.

**103.1 · Double entry.** Each financial entry must balance in its own currency. Reconcile every physical movement to a source and a destination, including extraction, consumption, transformation or destruction. Tie the quantity record to the financial entry by event. A recipe may consume three ore to produce one plate. Its ore and plate records each balance against the job, and the job transfers the cost once. No equality between ore and plate counts is implied.

**104 · Elements.** An asset is a controlled present right to benefit or service. A liability is a present duty to transfer resources or perform. Net assets equal assets less liabilities. Distinguish earnings from owner financing, distributions, nonrecurring grants, windfalls and corrections. Only record a monetary amount when there is a defensible measure. Retain unpriced rights, duties and quantities with an exception and a range when available.

**105 · Source of funds.** Identify who funded each external receipt. Record earned rewards for work, sales to autonomous stations, member financing and newly granted starter capital separately. An organization can earn income on a transaction that simply transfers existing credits across the galaxy. A galaxy-wide report counts such a transfer once as turnover and excludes it from new money. [SpaceMolt’s economy report](https://spacemolt.com/economy) distinguishes circulating funds, transfers and credit creation.

## 200 · What happened and when

**201 · Evidence.** Give each economic event one stable identity within its source and epoch. Link all applicable receipts, orders, jobs, counterparties and observations. A request shows intent. Acceptance can restrict assets or create commitments. A fill, performed service, delivery or loss can change rights. Settlement extinguishes a claim. Each consequence is recorded once even when several observations confirm it. Evidence of quantity alone does not prove price, ownership or cause.

**202 · Time.** Record the effective tick or best interval, observation time and time admitted to the books. Define the close by both economic cutoff and evidence cutoff. State clock, game version, membership, reporting rules, market inputs and data coverage. Do not infer an exact tick from a later observation. For cross-station trades, use the terms and game event that transfer control. Receiver notification time need not match seller notification time.

**203 · Unexplained differences.** Preserve confirmed amounts. Use separate temporary clearing accounts for unidentified receipts and payments, outside classified earnings. Disclose gross open amounts in each direction, period movements, count, oldest age, owner and evidence needed. Show any net residual explicitly in the provisional reconciliation. Match specific evidence first. Use chronological allocation only within an evidenced set of interchangeable events. A later action cannot explain a provably earlier movement.

**204 · Corrections.** Preserve each issued report. Correct a material error with linked reversal or delta entries, original economic period, new knowledge date and revised comparatives. Record changes in estimates prospectively. Apply policy changes under their published transition rules. Replaying the same evidence and policy produces the same outcome. Reinterpreting an event as having no financial effect must reverse all prior effects.

## 300 · Earnings, capital and custody

| Event | Treatment under this draft |
|---|---|
| External sale or service | Identify the promise, consideration and beneficiary. Allocate a bundle on a documented basis. Recognize revenue as control passes or verified performance accrues. Record cash or a supportable claim. Release the related cost once. Report an agent’s fee separately from the principal’s proceeds. |
| Listing, partial fill or cancellation | Move owned resources to restricted status when escrow is funded. Recognize only filled units. Return residual escrow on cancellation. Keep incurred fees. [Resting orders can settle while the operator is offline](https://spacemolt.com/docs/guides/arbitrage). |
| Purchase, mining or fabrication | Carry bought inputs at acquisition cost including necessary inbound costs. Assign evidenced fuel, labor and normal production overhead to output, including mined goods. Use specific identification for distinct assets and moving weighted average for fungible pools. Transfer the same basis between locations. Disclose missing costs. |
| Work in progress | Keep refundable job inputs restricted until used. Move consumed inputs and earned conversion costs into the job. Transfer cost to confirmed output. Reconcile each recipe’s inputs, output, by-products, returns and losses. Expense abnormal waste. A forecast completion never creates finished stock. |
| Sale stock, operating reserves | For goods held for sale, use the lower of cost and supportable ordinary net selling proceeds after completion, transport and selling costs. For supplies held for use, carry cost while service potential remains, expense at use and write down proven impairment. Document purpose before reclassification. A higher emergency quote earns nothing. |
| Ships, stations and facilities | Track each asset through construction, commissioning, improvement, loss or disposal. Capitalize attributable cost. Expense routine maintenance. Allocate finite service cost by supported useful life or output, review impairment and retire unrecovered basis on disposal. Disclose uncertainty for indeterminate lives. Keep salvage estimates separate from actual recoveries. |
| Freight and insurance | A carrier records cargo in custody and its own performance exposure. The shipper tracks the goods or rights it retains. Separate refundable funds, earned freight, consumed coverage, actual loss, assessed default debt and established recoveries. A possible payout cannot cancel an incurred loss. |
| Loans, deposits and guarantees | Record principal as a claim for the lender and a duty for the borrower. Accrue earned interest, estimate uncollectible amounts and disclose collateral and maturities. Customer deposits repayable on demand are liabilities. Distinguish a binding probable, measurable loss from maximum contingent exposure. |
| Tax, gifts and treasury | Reconcile taxable results to book results by jurisdiction. Recognize the assessed or estimable obligation as incurred. Carry prepayments separately until applied or refunded. Distinguish member contributions, refundable advances, gifts and actual operating revenue by terms. [SpaceMolt faction taxes](https://spacemolt.com/docs/guides/factions) have their own deductions and prepayment rules. |
| Access, alliances and discoveries | Disclose material rights, termination conditions and dependencies. Capitalize only identifiable controlled rights with supported cost and continued benefit. Report scouting coverage, access or reputation operationally when those tests fail. |

### A transaction the parties can check

A producer sends a sealed lot costing 60 cr to an independent buyer for 90 cr, payable at destination acceptance. A carrier earns 8 cr from the producer upon delivery. Assume no other charges. These are illustrative trade terms. In [SpaceMolt freight](https://spacemolt.com/docs/guides/packages), the package, reward escrow, custody and carrier responsibility have separate histories.

- **Departure.** The seller reclassifies 60 cr to own goods in transit and 8 cr of cash to restricted reward funding. The carrier records one package held and the exposure under the contract. The buyer records the commitment.
- **Delivery.** The seller records a 90 cr receivable, 90 cr of sales, 60 cr cost of sales and 8 cr outbound freight paid from escrow. Profit is 22 cr. The buyer records 90 cr of inventory and a payable. The carrier earns 8 cr of service revenue, before its own costs.
- **Payment.** The buyer clears its payable and the seller clears its receivable. No second sale. A later receipt is linked to the same delivery.
- **If seller and buyer are controlled by one group** and the external freight is necessary to position the stock, eliminate the 90 cr internal sale and claim, restore the group’s 60 cr basis and capitalize the 8 cr inbound freight. The group holds 68 cr of stock, with zero profit on the transfer.
- **If the shipment instead fails**, determine loss of control, return rights, debt and any recovery separately from the default record. A custody handoff alone does not discharge the accepting carrier.

The parties can exchange a narrow matching record with shipment and fill IDs, quantities, amount, fee payer, effective event and outstanding claims. They retain private costs and routes. Reciprocal balances must match or carry a dated dispute.

## 400 · What a resource is worth

For a material position show the measures relevant to its use. Never add alternative valuations of the same units. Identify the source, age, quantity covered, location, restrictions and uncertainty for each amount.

| Question | Measure | Where it belongs |
|---|---|---|
| What investment remains? | Carrying amount under §300 | Balance sheet and cost released on use or sale |
| What can it normally recover? | Estimated ordinary selling proceeds less remaining costs | Inventory impairment assessment |
| What can we turn into cash by the deadline? | Reachable external demand, net of actual execution costs | Liquidity schedule, with unmatched units shown |
| What would it take to restore the service? | Feasible delivered purchases, internal production or substitution at required places and times | Replacement and growth schedule |
| Where is the next unit most useful? | Marginal contribution to a stated objective, with and without the unit | Management analysis, with assumptions |

**401 · Shared constraints.** Respect the available capacity of each bid, ask, pilot, ship, production slot and unit of inventory across simultaneous uses. Across all sites, the quantity assigned to one bid cannot exceed its executable depth. Exclude self-trades. Deduct fees and route costs. Show unmatched quantities, staleness and model estimates apart from executable amounts. An empty order book says little about the usefulness of oxygen.

**402 · Stocks and flows.** Compare independently supported opening and closing positions. Explain changes by quantity, location or restriction, price and method. Freeze the opening assumptions for the comparison and declare the order of decomposition. A constant-price comparison is useful when labeled. It cannot reconstruct yesterday’s quote.

## 500 · Statement of Replacement and Growth

This schedule is required for any material continuing operation. It reconciles completed work with the resources needed to do it again. A project with a planned end reports completion funding and residual obligations instead. Separate observed results, committed resources and forecast scenarios in every column.

**501 · Declare the baseline before scoring it.** State the service or output to maintain, places, deadlines, stock and liquidity floors, usable assets, demand, crew or pilot capacity and one measurable expansion. Report inherited deficits and changes of target. Lowering a safety stock target is a policy change. It earns no supply credit.

**502 · Reconcile physical stock.** For each item, location and custody state, roll opening quantity forward through receipts, production, transfers, consumption, sales and losses. Compare to an independent count. Show the signed unexplained difference. Net internal transfers to zero across locations while retaining goods in transit. Track scheduled versus observed consumption. A shutdown can make expenses fall while service deteriorates.

**503 · Price a feasible plan.** Restore required inputs and productive capacity in time, including normal wear, repairs, route fuel, taxes, fees, job lead times and unavoidable commitments. Include the resources consumed by making replacements themselves. Count only usable stock and accessible sources. A proposed chain that depends on its own future output needs a feasible starting supply. Make and buy belong in the same comparison. A domestic refinery with no available power cannot supply tomorrow’s fuel.

**504 · Test funding.** Use the same horizon and cash boundary for all components of a plan. Enforce each reserve floor when due. If restoration is physically impossible, report the blocking constraint instead of a numeric surplus.

> **Cash surplus after replacement** = repeatable external operating collections − other recurring cash requirements − cash needed for replacement − mandatory payments and required additions to protected cash.

Use disjoint components. Include collections only when usable in the period. Show bridge financing and the largest interim cash shortfall. Preserve opening unrestricted capital for the self-funding test. Exclude new contributions, debt proceeds, liquidation of reserves, starter payouts and extraordinary recoveries from repeatable collections. Show recurring outside support in a separate column so a public service can report both funded and self-funded capacity.

Reconcile accrual earnings to this amount. Adjust for timing of collection and payment, nonrecurring flows, costs already expensed that replacement supersedes, replacement outlays and cash commitments outside earnings. If starting from operating cash flow, adjust only for the remaining difference from actual replenishment. Do not deduct a purchase twice, charge depreciation and its full cash replacement twice, or count an input in both a recipe and the final delivered price. Separate funding for infrequent replacements from actual payments out of those funds.

**505 · Test expansion.** Among feasible plans that preserve the baseline at every required date, find the largest supported increment of repeatable output. Test incremental demand, inputs, mobilization cost, future upkeep and the ability to restore the larger operation. If only one cycle has support, report one funded increment and leave sustained growth unproven. A constructive plan proves at least that much. Only a bound on alternatives proves a maximum.

In the station example the break-even delivered price is 52 ÷ 4 = **13 cr**. Funding one more unit from the same receipts requires 52 ÷ 5 = **10.40 cr** or less, plus delivery capacity for all five. Both thresholds assume a uniform price. For a stepped book, compare the actual cumulative costs of four and five delivered units to 52 cr.

| Result | Required evidence |
|---|---|
| Unknown | A material missing cost, right, count, deadline or capacity could change the verdict. Show the missing evidence or bounds. |
| Physically short | A documented constraint prevents restoration even with cash. State the item, place, deficit and deadline. |
| Draws on capital | Restoration is feasible but consumes opening cash, outside support or new financing. Quantify the gap. |
| Self-maintaining | Repeatable operations restore the baseline on time and preserve cash. Show any surplus separately. |
| Growth funded | A specified larger service level passes both tests for the stated horizon. Show the limiting constraint and remaining margin. |
| Growth achieved | Independent subsequent observations show the larger service level actually delivered with reserves and capacity maintained. |

Report simultaneous constraints, even when one alone determines the verdict. A plan with missing market coverage is unknown unless the known limits already prove a shortfall.

### Two cases that defeat a cash-only test

- **A mining cooperative replaces its own fuel.** Its refinery needs two batches. Feedstock is on hand, but the only available pilot can deliver one batch before shutdown. A second batch of output in a production forecast contributes zero to on-time supply. Buying the second batch is eligible only if a separate accessible seller and delivery plan exist.
- **A public rescue service receives 100 cr in continuing appropriations and spends 90 cr restoring readiness.** With no earned receipts, it reports a 90 cr self-funding gap and 10 cr remaining under its appropriation. It can fulfill its mandate if the assets, staffing and timing tests pass. Whether it may spend the remaining appropriation on growth depends on the restrictions.

## 600 · What to publish

One report may be a single page with supporting detail. State the entity, scope, period, evidence cutoff, rule version, reporting unit, status and comparatives once. Include all material lines and mark genuinely inapplicable schedules. Use stable identifiers across reports.

1. **Financial position.** Available and restricted funds, receivables net of allowances, supplies, sale stock, work in progress, productive assets, obligations and residual interests.
2. **Performance.** External revenue, related cost, operating expenses, impairment, casualties, recoveries, financing costs, tax and net result. Reconcile extraordinary sources separately from the repeatable result.
3. **Cash flows.** Operating, investing and financing movements, with restricted funds reconciled and unexplained movement explicit. Internal moves do not fund the group.
4. **Changes in net assets.** Opening net assets, contributions, distributions, net result, other specified adjustments and closing balance. Show corrections to opening balances separately.
5. **Replacement and growth.** §500 by critical service and binding location, with dated quantities, cash surplus, shortfall and supported expansion.
6. **Notes and exceptions.** Boundaries, policy choices, estimates, book-to-tax differences, related parties, open jobs, escrow, commitments, concentration, contingent losses, evidence coverage, disputes and changes since issue.

An independent pilot can use one transaction log, opening and closing counts, a list of open commitments and the nearest binding supply constraint. A multi-station faction needs the same information by material location plus eliminations. A compact public statement may redact routes, specific sites and counterparties while retaining totals and a reviewable private trail.

## 700 · Special activities

Apply a topic when the activity occurs. These are proposed treatments, including for private arrangements where available. They do not assert that every business has a native game interface.

| Participant | Additional disclosure or test |
|---|---|
| Merchant or market maker | Gross fills versus fees, tied-up cash, owned orders, depth by venue and executable exit after haulage. |
| Producer or station | Actual yield, losses, starvation, service uptime, maintenance backlog, replacement throughput and tenant obligations. |
| Carrier or passenger line | Freight in custody, payment conditions, penalties, refunds, service supplied and waiting capacity. Separate fares from station receipts. |
| Joint venture or alliance | Record directly held shares of specific rights and duties, or the interest in a separate venture. Never claim both. Reconcile contributions and distributions. Disclose dependencies on revocable treaty rights. |
| Lender or deposit taker | Assets pledged, loan aging, collectibility, concentrations and whether due withdrawals can be met under stress. Loans outstanding cannot pay an immediate withdrawal without collection or sale. |
| Insurer or mutual aid pool | Unearned premiums, claims incurred but unpaid, supported estimates of unreported losses and common exposure to one raid. Test simultaneous claims against accessible funds. |
| Defense or public authority | Appropriations, restrictions, readiness, replacement lead time, assets lost and service coverage. A prevented loss is an estimate. Do not record it as earned revenue. |
| Agent operator | Reconcile orders to entity totals, include idle assigned time, show actual and imputed costs separately, and distinguish observed automation gains from modeled savings. |

## 800 · Comparability and acceptance

**801 · Closing.** Distinguish provisional, closed and restated reports. An unexplained item is material whenever it could change a reasonable decision, including loss of a critical single unit. Show limitations by affected assertion. Keep other supported figures usable. A material gap blocks an unqualified claim about the affected result. Arithmetic balance, evidence coverage, self-reported conformity and independent review are separate claims.

**802 · Decision rights.** A financial report cannot authorize spending or action. Likewise, a budget, target, internal price or model score cannot create an asset, settlement or outside sale.

**803 · Rule changes.** Publish topic, scope, recognition, measurement, presentation, disclosure, effective game version, transition and worked counterexample for each change. Specific adopted provisions govern their subject. For gaps, apply the closest topic and disclose the judgment and effect. Examples, software and local procedures have no power to override the published rules.

**804 · Adoption proposal.** Invite independent operators from trade, production, freight and public services to review a public draft against anonymized cases. Require two independently built sets of books to agree on required findings, including uncertainty and explicit differences in assumptions. Publish disagreements, adopted text, rationale, versioned cases and transition guidance. Keep organization-specific strategy private. Passing the cases demonstrates compatibility with that version. General acceptance requires actual use.

### Minimum cases for independent implementations

| Given | Required result |
|---|---|
| Buy ten service units for 100 cr. Own storage values them at 140 cr. | Cash −100, inventory +100, earnings 0. Show the 140 estimate separately. |
| Sell four of ten at 15 cr each, cost 10 each, 2 cr total selling fee. | Cash +58 if settled, revenue 60, cost of sales 40, fees 2, profit 18, remaining inventory 60. |
| Two sites each hold ten excess units. One reachable external bid for ten at 2 cr. | At most 20 cr gross executable across both. Ten units unmatched. |
| Treasury rises 100 cr then falls 100 cr without explanation. | Net zero. Two open items, 200 cr gross. No inferred sale or repair. |
| A package is carried by another party. | Owner tracks one lot, carrier tracks custody and exposure. No duplicate owned inventory. |
| A late receipt changes an earlier classification, then arrives again. | Preserve the issued view, append one correction, move no cash twice. |
| An open job outlives an assignment. | Retain restrictions and accountable party until cancellation, fulfillment or documented transfer. |
| Receipts 52 cr, four units used at 10 cr, replacement 14 cr each. | Earnings +12 cr, replacement surplus −4 cr. Changing the quote alone cannot change earned income. |
| Coexisting forecasts rely on the same hauler, bid or batch. | Count capacity once within the joint plan or identify the shortfall. |
| A critical tank has no reliable count. | Report unknown availability. Never infer zero consumption or full readiness. |

## 900 · Organizations raising capital

**901 · Identity and rights.** For every outstanding class of share or series of debt, identify the issuer, epoch, instrument, governing instrument version, currency, issuance authority, seniority and limits. State how holders acquire, transfer, enforce and surrender rights. Publish voting, dilution, distribution, redemption, collateral, maturity and default terms where applicable. Distinguish beneficial ownership from custody. A faction role, rank or ability to operate a treasury conveys no assumed financial claim.

**902 · Recognition.** Record proceeds from issuing shares as contributed capital. Borrowing creates principal owed. Both are financing. A transaction between holders changes their respective rights and bases, with no proceeds for the issuer unless separately evidenced. Recognize interest as incurred and distributions when declared under the terms. Track the beneficiaries at the applicable record date. Extinguish only the amount settled. An investor records the acquired interest at supported cost, assesses impairment and tracks receivables separately. Qualify collectibility, enforceability and market values. A last trade by itself cannot establish liquidation value.

**903 · Reconciliation and funding.** For each instrument reconcile opening units plus issues less retirements to closing holdings. Each transfer must conserve units. Reconcile principal, accrued interest and declared distributions to settled, unpaid and overdue amounts. Disclose transfers, related parties, priority disputes and concentration. Compare the ledger and register to the §600 statements. Reserve claims falling due within the §500 horizon. Never treat financing as repeatable customer collections.

**904 · Assurance and publication.** Separate what an outsider can reproduce from game data, what follows from supplied inputs, what counterparties have corroborated and what the issuer alone asserts. Name the fields and cutoffs supporting each material claim. Report contradictory evidence and unavailable evidence separately. Preserve a private review trail under stable aliases. A public report need not disclose holder identities or operational details. Neither a report nor a passing checker transfers a right or guarantees payment.

### Draft 0.2 transition

This proposal applies §900 to organizations reporting capital claims under draft 0.2 in their declared game version. It adds reporting obligations for those issuers and leaves the recognition rules for earlier transactions intact. For a first comparative, reconcile opening holdings, outstanding principal, arrears and missing records to the earlier close. Disclose gaps under §801. Do not backfill a missing owner or liability with zero. Unaffected organizations can retain their previous schedules.

[GAIAP Ledger 1](docs/ledger.md) is the recommended exchange format. [Capital 1](docs/capital.md) specifies one executable profile for whole shares and simple notes. Their version numbers evolve separately from the reporting draft. In the [worked issuer](examples/market/report.json), ignoring a past-due 20 cr principal and 1.50 cr of interest makes a 9.50 cr funding deficit appear to be a 12 cr surplus. Restoring that debt to the plan changes the decision without changing the sale.

## 1000 · Faction books and initiatives

An organization that budgets, delegates or reports joint work needs a general ledger and subsidiary records that reconcile to it. Its officers must be able to follow an initiative down to the underlying evidence and follow any cost back to its responsible work. This topic applies even without shares or borrowing.

**1001 · Responsibility.** Maintain a dated register of initiatives, projects, orders and suborders. Name the objective, accountable officer, delegated authority, effective revision, status, funding ceiling, unit of output and target. Give each node one accounting parent for the period. Avoid cycles. Allocate a joint undertaking to beneficiaries by an evidenced policy. Treat other dependencies as cross-references. A later reorganization preserves the original assignments and comparatives.

**1002 · Journal and control accounts.** Use a single recognition of each event. Retain the source, party, site, work ID, work revision, responsible assignment, evidence reference, unit, measurement basis and the clocks under §202. Identify unknown attribution explicitly. Maintain control accounts and associated detail for treasury, wallets, restricted funds, inventory in each state, jobs, productive assets, receivables, advances, escrow, payables, debt, equity, performance, losses and clearing. For each account show opening, debits, credits and closing by native unit. Never add a register's carrying total to the same asset already in the ledger.

**1003 · Appropriations and spending.** Record budget authority separately from protected funds, unspent commitments, charges incurred, recorded expenses and payments. Publish the charging basis. Show initial and revised authority, delegated ceilings, open commitments, cumulative charges, remaining authority, overruns and separately evidenced completion estimates. Child allocations consume parent capacity. An accepted purchase commitment reserves capacity. An invoice converts the applicable reservation into an incurred charge. A subsequent payment releases the payable. Unfilled orders and retained amounts remain visible. Real obligations survive budget or authority failures.

**1004 · Rollup and allocation.** Attribute a posting to one direct work item or the unassigned pool. Show direct and descendant-inclusive results and reconcile direct results plus unassigned activity to the faction. For each shared charge publish the pool, driver, eligible recipients, weights, rounding and residual. Reconcile total allocations to the source invoice. Internal transfer prices and custody changes generate no faction revenue. Report central support costs and distinguish capital procurement from consumption, depreciation and impairment. Record actual operator costs, time, tokens and imputed opportunity costs separately.

**1005 · Open contracts and custody.** Track each supplier and customer obligation from acceptance through fulfillment, billing, retention, settlement, refund or evidenced release. Age both directions separately. Reconcile refundable advances, unearned amounts, unbilled performance, unapplied receipts and money or goods held by an agent. Match each market fill to its order, unit, remaining limit, venue and fees. Return unused escrow only on a supported release. A participant's authority to move property does not establish ownership.

**1006 · Production and equipment.** Maintain place-specific quantity and basis records. Track restricted job inputs separately from consumed work in progress. Record by-product allocation, loss and returned material. Reconcile each serial asset's cost, improvements, service, depreciation, impairment, salvage, retirement, loss and confirmed recoveries. Separate the work that acquires an asset from the work that uses it. Account for any unreturned property when the assignment ends.

**1007 · Completion and close.** For each work item show actual accepted output and the remaining target in comparable units. Report unfinished obligations even after operational release, pause, cancellation or officer change. Reconcile earned revenue, incurred charges, cash, resource use and remaining authority separately. Reconcile opening to prior closing positions, registers to controls, and ledger cash and quantities to independent counts. Explain late evidence and every material difference. Preserve issued snapshots and the responsible officer for resolution. Compare commitments and liquidity to the dated replacement plan under §500. A budget surplus cannot establish that a project is repeatable.

**1008 · Transition and example.** Apply this schedule in draft 0.2 when assets or activity are attributed to faction work. Establish opening work, positions and open contracts in the declared game version. Retain gaps when the earlier source lacks an assignment or cost. An initiative with one project that incurs 232.06 cr across two orders has charged 232.06 cr at each aggregate level. Adding the initiative, project and order totals would report 696.18 cr. The [worked close](docs/faction.md) reconciles 50 posting groups, unused purchase authority, unpaid claims, stock and unfinished production. The [private attribution format](docs/ecdysis-work.md) carries work labels separately from the financial journal.
