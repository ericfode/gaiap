# Run a faction close

A faction wants a working outpost. Its initiative delegates a project to a lead. One order hauls supplies and fulfills a customer contract. Another builds a mill, commissions it and starts a second batch. The treasury pays some bills directly. One shared bill is allocated to both orders. An officer changes the build order's budget partway through. At the close the pilot has left, a supplier is waiting for payment and some stock is still on the market.

The [complete input](../examples/faction/initiative.json) is a private workpaper with synthetic IDs. The [Rattle implementation](../crates/topics/src/faction.rt) replays 49 events into 50 balanced groups. The [integration tests](../tests/operations.py) reconcile the general ledger, eight counts, work register and subledgers, then export the group and work files and read them back. Every number below is in credits unless the column says otherwise.

## Read the position before funding another order

| Line | Result | Why it matters |
|---|---:|---|
| Treasury available | 976.44 | Cash in the treasury outside separately protected and escrowed balances |
| Protected cash and funded bids | 110.00 | 100 protected and 10 committed to a buy order |
| Uncollected customer bill | 20.00 | Overdue and excluded from cash |
| Supplies and goods | 10.25 | Fuel at the port and in a tank, ore, and one plate held against a sell order |
| Work in progress | 1.80 | One unit of ore consumed with 0.80 conversion cost. The job has no finished output yet. |
| Mill | 99.00 | 90 cash and 9 of own plates transferred at cost |
| **Total assets** | **1,217.49** | Reconciles to cash, open bills and the asset registers |
| Debt, supplier bills, retention and stipend | 175.00 | 150 principal, 18 overdue, 5 retained and 2 owed after pilot release |
| **Net assets** | **1,042.49** | 1,000 contributed plus 42.49 earned |

The faction earned 168.00 of revenue and incurred 125.51 of expenses. Operating cash increased by 26.44, investing used 90.00 and financing supplied 1,150.00. Closing cash is 1,086.44 including protected funds and escrow. One customer still owes 20.00 while the faction owes a different party 18.00. Netting those would hide a collection problem and a past-due obligation.

### What did the initiative deliver?

| Work | Output / plan | Revenue | Expense | Charged to budget | Open purchase commitments |
|---|---:|---:|---:|---:|---:|
| Haul | 6 / 10 | 162.00 | 24.42 | 30.67 | 0 |
| Build | 4 / 5 | 6.00 | 96.59 | 201.39 | 72.00 |
| **Initiative, inclusive** | **10 / 15** | **168.00** | **121.01** | **232.06** | **72.00** |

The project has the same inclusive amounts as the initiative in this example. Adding those two rows would count every order twice. The work generated 46.99 of earnings before 4.50 of central interest and overhead. Its direct children have five distinct bundles left. The remaining service promise is 90.00. Completion requires more evidence than a spending total.

The initiative has 7,695.94 of unused budget authority. A stress test of the treasury gives a much smaller figure. Reserve **all** recorded liabilities immediately and the unpaid, unbilled portion of committed purchases. Cash needed for existing obligations is 175 + 62. The bid's 10 is already outside the treasury. The remaining 739.44 is a stress scenario before future restoration costs. It excludes incoming receivables, recoveries and pilot cash. Customer deposits are protected as refundable in this scenario. Apply advances only to the same contract. Neither budget authority nor residual cash proves that work is self-funding. Use the [dated funding test](funding.md) with operational floors and physically deliverable replacements. Avoid recharging amounts already reserved.

## Reproduce it

After [building the reference](../MODEL.md#reproduce-a-checked-executable), run from the repository root. Keep the generated files together in a private directory.

```sh
work=$(mktemp -d)
demo=examples/faction/initiative.json
gaiap faction "$demo" > "$work/close.json"
gaiap post "$demo" > "$work/ledger.ndjson"
gaiap dimensions "$demo" > "$work/dimensions.ndjson"
gaiap validate "$work/ledger.ndjson"
python3 -c 'import json,sys; x=json.load(open(sys.argv[1])); print(json.dumps({k:x[k] for k in ("entity","source","epoch","start","end","knowledge","work")}))' "$demo" > "$work/scope.json"
gaiap allocate "$work/scope.json" "$work/ledger.ndjson" "$work/dimensions.ndjson"
```

The commands read files and write results to standard output. Persist the source events and issued snapshots in your own store. The reference recomputes from inception. A failure produces no partial ledger. Use one authorized, complete snapshot. The private journal and dimensions can identify a fleet's operations even with aliases.

### Using Ecdysis as the source

An existing posting system can start at the journal boundary. Read the [ledger adapter](ecdysis.md) and [private work attribution](ecdysis-work.md). The latter maps a leg to order, order revision, pilot, site and procedure without publishing private IDs. Supply a reviewed register linking orders to their projects and initiatives. Then run the same allocation code on the two files.

```sh
gaiap allocate examples/faction/allocation.json examples/ecdysis/export.ndjson examples/ecdysis/dimensions.ndjson
```

This fixture contains ten legs. Six go to haul, two to build and two to unassigned activity. A missing admission clock prevents an as-issued claim. Imported reporting is provisional. The command preserves the supplied chart and can only attribute the events it sees. To obtain all of the operating schedules, Ecdysis would also need to export the underlying acquisition pools, rights, commitments, job histories, registers, delivery evidence and dated counts. No game login is involved.

## Prepare an operating file

Use `gaiap-faction/1` with `entity`, `source`, `epoch`, `start`, `end`, `knowledge`, `work`, `events` and `counts`. Use whole milliseconds on a disclosed timeline, centi-credits and native integer quantities. Inputs are nonnegative JSON integer literals through 2⁶³−1. Use an integer-preserving parser. Event and dimension IDs are 1–48 ASCII letters, digits, dots, underscores or hyphens. Keep composite public journal references within their own limits.

1. **Authorize work.** Append complete [work revisions](projects.md) for initiatives, projects, orders and optional suborders. Keep work revision, accounting correction and receipt identity separate. A delegated budget is part of its parent's ceiling.
2. **Admit events.** Start at inception. Keep original economic, observed and admitted times. Sort by economic time, preserving input order for ties. Use stable IDs and one receipt reference per economic consequence. For one receipt supporting several consequences use stable line references. Exact replays of the same ID are ignored. Conflicts fail. A different ID with the same reference fails.
3. **Attribute once.** Give each event one direct work ID and revision, or set both to null. Identify pilot, site and optional procedure when known. Null work remains in the overhead or unallocated report. No later reassignment moves an earlier expense. A shared invoice uses explicit weights and a policy reference.
4. **Select the close.** Use events at or before the economic end that were admitted by the knowledge cutoff. Events through the start form opening balances. Movements cover the interval after the start through the end. To continue, retain history and move the cutoffs. Repeat the comparison with the original knowledge date to reproduce an issued view. Explain any changed opening balance from later evidence. The [exchange journal](ledger.md) handles append-only corrections. The event compiler accepts original economic facts and linked cash identifications. General restatement deltas must be carried in the exchange journal with separately preserved issued files.
5. **Observe counts.** Enter a dated observation at the end for every nonzero treasury, wallet, protected cash, funded bid, held item and serial position. Include extra observed positions as well. Give each a reference, admission date, account, unit and quantity. Missing, unexplained and late counts remain exceptions. Counts never silently overwrite the book.
6. **Review.** Investigate open differences, near-term bills, unfulfilled promises, exhausted budgets, post-close activity and pilot time gaps. Check the trial balance and compare opening positions to the previous close. The result `reconciled` means the specified checks on this input pass. Delinquency can appear in reconciled books. It does not mean the faction is solvent or the evidence is complete.

### One spending event

```json
{"id":"charge-1","at":40,"observed":41,"admitted":42,"ref":"dock-bill","work":null,"revision":null,"site":"port","pilot":null,"action":{"sharedBill":{"amount":1001,"policy":"machine-hours","weights":[{"work":"haul","revision":1,"weight":2},{"work":"build","revision":1,"weight":1}]}}}
```

The 10.01 bill becomes 6.67 on haul and 3.34 on build. Round the cumulative charge in declared weight order, half up, then subtract the preceding rounded amount. Each generated group uses the event ID followed by the work ID, so keep the combined key short and unique. The treasury is charged once in total.

## Posting rules

| Operation | Debit | Credit | Additional control |
|---|---|---|---|
| `capital`, `borrow`, `grant`, `service` | Treasury | Paid-in capital, named loan, grant or earned service | Supply `amount` and a `loan` for borrowing. Keep grants outside repeatable collections. |
| `repay`, `interest`, `distribute`, `taxPaid`, `overhead` | Named loan principal, interest, distribution, current tax or direct expense | Treasury | Principal cannot go below zero. Distinguish simple cash tax from the separate assessed [tax schedule](activities.md). |
| `reserve`, `unreserve` | Protected cash or treasury | Treasury or protected cash | Internal cash movement. No income. |
| `unidentifiedIn`, `unidentifiedOut` | Treasury or clearing | Clearing or treasury | Supply `amount`, `owner` and `needed`. Track every open amount and its age. |
| `identify` | Clearing or supported expense | Supported income, capital or clearing | Give original `entry`, `amount` and `classification`. Receipts support service, grant or capital. Payments support fee, tax or overhead. Preserve both legs' link. |
| [Contracts](contracts.md) | Advance, incurred service, retention release, receivable or settlement | Supplier duty, deposit, earned service, cash or settled receivable | Match advances, performance, partial billing, due dates, retentions and payments. |
| [Inventory and jobs](stores.md) | Stock, restricted inputs, job cost, cost of sales or loss | Cash, stock, job or released cost | Track physical quantities and basis independently. Consume confirmed inputs and move normal costs into finished stock once. |
| [Fixed assets](fleet.md) | Construction, productive asset, repair, depreciation, impairment or loss | Cash, construction or carrying amount | `buildWithStock` moves the carrying cost of `units` of `item` at `place` into a named construction `serial`. |
| [Pilot work](assignments.md) | Assignment wallet, stipend expense or direct payment | Treasury, stipend liability or wallet | Track idle and productive time, tokens, actual spend and imputed cost separately. |
| `progress` | Delivered output to the order | Delivery control | `unit` and `quantity` track accepted output, without revenue. |

### Exchange orders

`placeOrder` takes an order ID, side, place, item, units and limit per unit. Keep the market order ID distinct from the management work ID. A buy reserves the full limit in cash and memo commitments. A sell moves stock and carrying cost to a protected place. `fillOrder` supplies the same order, actual units, price and fee. A buy returns price improvement, capitalizes the acquisition fee and reduces the limit reservation. A sell releases cost and recognizes actual revenue and fees. `cancelOrder` returns just the unfilled balance. Each fill or cancellation needs its own receipt, original work and matching venue. A closed or overfilled order fails. Escrow locations cannot be used by ordinary stock actions.

## Scope of the reference

The [control checks](../crates/topics/src/controls.rt) tie the work partition to the financial totals and the monetary registers to the trial. They compare wallet custody, stipends, stock, jobs, fixed assets, open invoices, retainage, advances, deposits, market holds, promises and unresolved cash. The independent count checks concern cash and physical balances. Review contract existence, original evidence, control over locations and serials, completeness and valuations separately. Cash stress is conservative. The reference has no live posting authority, automatic banking integration or private proof of title.
