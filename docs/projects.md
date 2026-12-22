# Accounting for initiatives, projects and orders

The [work register](../examples/faction/work.json) describes authority, responsibility and planned outputs. The [journal](ledger.md) supplies the amounts and the delivery records. The [work report](../crates/topics/src/projects.rt) joins them at the closing date and the evidence cutoff. An allocation authorizes spending within a scope. It creates no cash, income, inventory or evidence of completion.

## Define the work

An initiative is a root. A project belongs to one initiative. An order belongs to one project or another order. Nested orders can capture successive assignments within the same project. The register rejects missing parents, cycles, skipped levels and changes to a work ID's parent, kind or output unit. For example, setting the fixture's `haul.parent` to `build` is valid. Also setting `build.parent` to `haul` produces a cycle and fails validation.

Each register row is a complete authorization. Append rows for changes, starting at revision 1 for each ID and increasing by one. The following closes an existing order in the fixture.

```json
{
  "id": "haul", "kind": "order", "parent": "project",
  "revision": 2, "effective": 90, "admitted": 93, "status": "closed",
  "officer": "quartermaster", "authority": "close-vote-2",
  "ceiling": 300000, "unit": "bundle", "planned": 10
}
```

- `effective` is the first economic instant covered by the revision. It must increase. `admitted` records when the authorization entered the books and cannot decrease. An authorization can be recorded in advance.
- `officer` names the responsible role or person. `authority` points to the decision to open, revise, pause, close or reopen the work. The register checks the reference. Its validity and the decision maker's authority require separate evidence.
- `status` is `active`, `paused` or `closed`. A change in status, plan or ceiling preserves all earlier charges, commitments and deliveries. `planned` and `ceiling` are cumulative targets.
- For an event, use the latest revision effective by `at` and admitted by that event's `admitted`. The example still uses revision 1 for work at 91 booked at 92. At a knowledge cutoff of 93, the report flags that earlier posting as `lateRevision`. Work at 91 booked at 94 uses revision 2 and triggers `afterClose`. Work at 89 booked at 94 still uses revision 1.
- An unknown work ID or stale revision fails attribution. Use null for both `work` and `revision` on genuinely unassigned transactions. The [Ecdysis adapter](ecdysis-work.md) keeps one attribution per posted leg. A journal correction and a work revision have independent numbers.

## Read the report

`direct` measures transactions assigned to the node itself. `inclusive` adds all descendants exactly once. The faction-wide partition is **assigned plus overhead**. Adding the inclusive rows together would count an order again at each ancestor. The overhead bucket includes every unassigned movement, including capital contributions and treasury transfers. Each bucket reports `period` for `start < at <= end` and `cumulative` from inception through `end`, subject to `knowledge`. An opening balance is cumulative less period.

All monetary fields use integer hundredths of a credit. The reference profile uses the following conventions.

| Fields | Meaning |
| --- | --- |
| `debits`, `credits` | Gross credit-unit posting amounts, including both sides of internal movements. |
| `cash` | Net movement in treasury, protected funds, escrow, wallets and the adapter's cash account. The financial close distinguishes freely available funds. |
| `revenue`, `expenses` | Revenue credits and expense debits net of reversals, including noncash costs, grants and disposal results in their respective accounts. |
| `earned`, `grants` | Service and market-sale revenue on a cash or accrual basis, and grant income shown separately. The former excludes recoveries and disposal gains. It makes no promise about future demand. |
| `collections` | Gross cash received against sales, services or existing customer receivables in the same transaction and attribution. Customer deposits remain advances until earned. Borrowing, grants and transfers contribute no collections. |
| `liabilities`, `services` | Net liabilities and the separate remaining customer performance commitment. A period value describes the change. |
| `quantities` | Signed non-financial movements by native unit and account, excluding contra accounts. The list includes item custody, time, serials, memo commitments and output. |

When importing [posting dimensions](ecdysis-work.md), keep related legs together wherever the source supports it. Splitting a cash leg from its purchase or collection across work, revision, pilot or site leaves their match unproved. In that case the allocation preserves the legs, can show unequal work debits and credits, and can understate matched purchases or collections. Imported reports remain provisional. Reconcile the entity ledger separately and map other account names to the published chart before using these controls.

## Test the spending limit

A node's `delegated` amount is the sum of its immediate children's ceilings. These must fit within the node's ceiling. A child budget is already part of the parent budget. Any direct spending or commitments on the parent must fit in the undelegated portion.

```text
charged   = cumulative operating + cumulative capital
remaining = ceiling − charged − outstanding commitments
```

- `operating` includes paid inventory, mining and conversion costs, plus expense charges such as agreed stipends, repairs, fees, interest, taxes and accepted vendor services. A stipend or invoice is charged when accrued. Payment settles the obligation.
- `capital` includes cash paid for fixed assets, construction and improvements. Issuing existing materials, commissioning an asset and moving inventory between depots transfer previously recorded costs. Consumption, cost of sales, loss, depreciation, impairment and disposal remain in expenses without a second budget charge.
- `commitments` sums debit balances in `memo:cr` accounts beginning with `commitment:`. Both purchase contracts and open market bids consume spending authority. Escrow prefunding transfers cash. A fill releases the reservation at its limit and charges actual landed cost including fees. A cancellation releases only the unused commitment. Outstanding supplier liabilities are already represented in accrued costs.
- `remaining` can be negative. It measures budget headroom. Liquidity, borrowing capacity and the ability to replace consumed resources require separate tests.

For example, start with the fixture's `haul` limit of 300,000. Bid for two units at 50 each before the reporting window, then fill one at 43 with a fee of 1 in the window. The opening commitment is 100. The period change is −50, the closing commitment is 50, the charge is 44 and the remaining authority is **299,906**. Both project and initiative include that same 44. Faction spending is 44.

## Record completion separately

Use a distinct acceptance receipt for each incremental delivery. In this event the ordering party accepted two bundles.

```json
{
  "id": "delivery-2", "at": 8, "observed": 8, "admitted": 9,
  "ref": "acceptance-2", "work": "haul", "revision": 1,
  "pilot": "ace", "site": "port",
  "action": { "progress": { "unit": "bundle", "quantity": 2 } }
}
```

Only an order can record positive progress in its declared unit. The event debits `delivered:haul` and credits `contra:delivery` in `output:bundle`. It earns no credits. The fixture reports two delivered and eight outstanding on the order, and two delivered and thirteen outstanding on the project. Each node shows `periodDelivered`, cumulative `delivered` and `shortfall`. Different units remain visible separately. Use a common unit only for additive outputs and avoid claiming the same bundle at two stages. The model checks receipt identity and units. Physical acceptance still needs independent evidence.

## Resolve exceptions

The report preserves postings even when a control fails. A flag identifies the work, reason and first detected economic instant, or the cutoff for a closing check.

| Flag | Review |
| --- | --- |
| `budgetOverrun` | Cumulative charges and open commitments exceeded a ceiling during replay or at close. |
| `overAllocated` | The parent's direct charges and commitments consume funds delegated to children at close. |
| `afterClose`, `whilePaused` | A posting reached closed or paused work, including a settlement of a valid obligation. |
| `closedObligations` | Closed work still carries liabilities, a purchase commitment or undelivered service. |
| `closedParent` | An open or paused child remains under a closed parent. |
| `lateRevision` | Later evidence changed the revision applicable to a posting or one of its ancestors. |

An exception makes the faction close provisional. Investigate the receipt and authorization before changing the register. Closing an order cannot extinguish its debts.
