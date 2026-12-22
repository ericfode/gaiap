# Transactions, custody and commitments

[The accounting module](../crates/topics/src/books.rt) accepts one JSON request at a time. [The worked cases](../examples/v1/books.json) include both exact results and transactions the implementation must reject. Each case uses a single reporting entity, one fungible inventory pool, and integer centi-credits. The request names below describe calculations. The portable exchange ledger uses its own envelope for sharing evidence across entities.

## A single set of books

The `ledger` request begins with zero balances. Supply distinct transactions in economic order. The required `estimatedValue` field is a separate estimate of stock value or `null`. It never enters earnings.

```json
{
  "ledger": {
    "events": [
      {"capital": {"amount": 10000}},
      {"buy": {"units": 10, "landed": 10000}},
      {"sale": {"units": 4, "gross": 6000, "fee": 200}}
    ],
    "estimatedValue": null
  }
}
```

The seller retains 58 cr in cash and 60 cr of inventory. The sale earned 18 cr. The buyer's payment, released basis and selling fee appear separately.

| Event | Fields | Effect |
|---|---|---|
| `capital`, `loan` | `amount` for capital, `principal` for a loan | Increase cash and the corresponding financing balance. |
| `restrictCash`, `freeCash` | `amount` | Move cash between available and restricted funds. |
| `buy` | `units`, `landed` | Acquire stock at the total cost including attributable inbound costs. |
| `sale` | `units`, `gross`, `fee` | Recognize a settled sale, release the sold units’ cost and expense the fee. |
| `service` | `units`, `collected` | Recognize a completed, collected service and release the inputs used. |
| `unidentifiedIn`, `unidentifiedOut` | `amount` | Move cash once. Retain separate gross open amounts outside earnings. |
| `identifyRevenue`, `identifyFee` | `original`, `amount` | In a journal, classify one previously unexplained receipt or payment without moving cash again. |

Every posting must preserve the following equation.

```text
cash + restricted + basis − debt
  = contributions + earnings + pendingIn − pendingOut

earnings = revenue − costOfSales − used − fees
```

Inputs and stored balances range from 0 to 9,223,372,036,854,775,807. Computed differences may be negative. For a release of `n` out of `q` units with total basis `b`, the module computes `floor((n × b + floor(q / 2)) / q)` with unsigned 128-bit intermediates. The product fits because both factors are bounded by the maximum signed 64-bit input. Half units round up. The balance stays in the pool and the last release takes the remaining basis. The example `books-wide-multiply` needs an intermediate product of 2⁶⁴.

Only use these calculations for evidenced costs. An unknown cost cannot be represented as a zero purchase price. An invalid transaction fails the request without issuing a partial statement.

## Dated evidence

A `journal` contains `entries` in admission order and a list of `cutoffs`. Every new row provides a key, an event, and three times on the same declared clock. The key consists of a nonempty `source`, an integer `epoch` and a nonempty `eventId`. The `effective` time must be no later than `observed`, and observation must precede or coincide with `admitted`.

For each cutoff, include rows at or before both the `economic` and `knowledge` limits. Replay in effective order, preserving admission order within a tick. Seal the knowledge cutoff of an issued statement before admitting later evidence. A matching duplicate contributes no posting. Conflicting payloads or effective times for the same key fail the request.

A classification must name the full original key and match the original economic tick, epoch, amount and direction. Its evidence may arrive later. Two corrections cannot clear the same root. The examples `books-resolve-fee` and `books-backdated-purchase` show original and revised statements. This small journal handles whole-item classifications. Use explicit linked postings for partial corrections and other restatements.

## Suspense and follow-up

The `suspense` request uses the same `entries` with one `opening` and one `closing` cutoff. Both clocks must move forward or stay fixed. Supply exactly one `followUp` record for each open movement at the closing cutoff. Each record contains the `original` key, the responsible `owner`, a description of `evidenceNeeded` and a `due` time on the same clock. Public reports can use role names here.

The statement reconciles opening plus new movements less newly identified movements to closing, independently for receipts and payments. Movements reflect everything newly visible between the two cutoffs, including late evidence for earlier economic ticks. An item's age runs from its effective tick to the closing knowledge time. It becomes overdue after the due tick. With no open items, `oldestAge` is `null`.

In `books-gross-open-net-zero`, an unexplained receipt and payment of 150 centi-credits each give zero net movement outstanding. The report retains both items, their combined 300 centi-credits of uncertainty and a 150 centi-credit overdue payment. The disclosed net can be zero while the change in the net since opening is negative.

## Escrow and partial fills

An `orderBook` request follows one funded listing. Provide `orderId`, `side` (`buy` or `sell`), per-unit `limit`, number of units `offered`, `listingFee`, `openingCash`, `openingUnits`, `openingBasis` and an ordered array of `events`. Opening net assets enter as contributed capital in this isolated example.

- A buy restricts limit price times offered units. A sell restricts the units while retaining their basis in the pool. The listing fee is expensed immediately.
- A `fill` takes an `id`, `units`, per-unit `price` and total `fee`. The trade must respect the limit and unfilled quantity. Buy fills release the funded portion of escrow, return any price improvement to free cash and capitalize the attributable incoming fee. Sell fills release basis and expense the selling fee.
- A `cancel` takes an `id`. In this request it denotes **confirmed cancellation and return of remaining escrow**. A cancellation request alone has no effect. Previously incurred fees stay charged.
- A matching event ID and payload replay once. Conflicting duplicates and new fills after closure are rejected.

`books.units` includes restricted stock. `freeUnits` and `restrictedUnits` explain its availability. After cancellation, `unfilledUnits` is the unexecuted portion of the original order.

## Jobs and custody

A `jobLedger` follows a reservation from one input pool. Provide `jobId`, `item`, `accountable`, `openingUnits`, `reserved` and an ordered list of events. Each event has a stable `id` within the job.

| Event | Required evidence or effect |
|---|---|
| `assign`, `endAssignment` | Set the current `operator` or release the previous one. The accountable party and restricted stock persist. |
| `transfer` | A documented transfer names the new `accountable` party. |
| `consume` | Move the confirmed `units` from the reservation to consumed inputs. Use those inputs once when calculating production cost. |
| `cancel`, `complete` | End the job and its assignment. Retain unused inputs as restricted until returned. |
| `return` | Move evidenced `units` back to available stock. A return may arrive after the job closes. |

Each accepted history reconciles opening units to available, reserved and consumed units. A job closure alone cannot create output. The `endAssignment` request also accepts a single open job with `accountable`, `operator` and `reserved` for the original minimum case.

A `handoff` request moves a lot to a named carrier. The lot’s owner retains the units. If the carrier is the owner, the two role counts refer to the same goods. A `freight` request evaluates the [§300 shipment](../STANDARD.md) using total `basis`, `price` and `freight` inside `terms`. Delivery creates reciprocal claims. Full payment clears them with no second sale. The consolidated column assumes an independent carrier, controlled seller and buyer, unsold stock and necessary inbound freight. It eliminates the internal margin and carries original basis plus freight.
