# Contract accounts by work item

The [contract register](../crates/topics/src/contracts.rt) follows a faction’s purchases of operating services and its promises to customers. It uses the same journal as the rest of the faction. The [worked sequence](../examples/faction/contracts.json) contains 21 events for two orders under one project. Amounts are centi-credits. Dates use the report clock.

Every event carries the original work ID. A later revision of the same work item can settle a bill. The register retains the agreement’s originating revision. A reassignment or a cancelled work order leaves existing advances, invoices and retention on the books until a separate event resolves them. Contract, delivery and invoice identifiers must each be unique within their respective registers. Use a new event ID and independent evidence reference for each actual payment.

## Buying services

For a purchase of 12,000, acceptance of the first 6,600 of work leaves 5,400 committed. The expense and remaining commitment together still equal the original 12,000. A vendor advance changes cash and a prepayment asset. It consumes no additional budget in this calculation.

| Action | Fields besides `contract` | Posting and evidence |
|---|---|---|
| `purchaseCommit` | `party`, `amount`, `deadline` | Record agreed consideration including nonrecoverable taxes. Debit `commitment:purchase:<contract>` in `memo:cr` against a matching contra account. The contract alone changes no cash, expense or financial liability. |
| `vendorAdvance` | `amount` | Move treasury funds to a vendor advance asset. |
| `vendorRefund` | `amount` | Reverse the unapplied advance actually returned. |
| `vendorInvoice` | `delivery`, `invoice`, `expense`, `tax`, `applyAdvance`, `retained`, `due` | Use when accepted service and its invoice are evidenced together. Recognize expense plus nonrecoverable tax once. Reduce the commitment by the gross amount. Credit the advance applied, retention liability and ordinary payable for the rest. |
| `releaseRetention` | `invoice`, `amount` | On verified approval, move withheld consideration to ordinary payable. The invoice retains its contractual due date. |
| `vendorPayment` | `invoice`, `amount` | Pay only the outstanding ordinary payable. Partial payments are allowed. |
| `releaseCommitment` | `amount` | Cancel undelivered consideration. Refund any advance that the remaining commitment cannot absorb first. |

Use inventory, production or construction postings for materials and capital work. The vendor schedule covers operating services with expensed tax. It assumes each accepted portion has one invoice and one distinct receipt. Split a larger document into uniquely referenced portions when its deliveries are accepted separately.

## Providing services

| Action | Fields besides `contract` | Posting and evidence |
|---|---|---|
| `serviceContract` | `party`, `amount`, `deadline` | Debit `service:remaining:<contract>` against the corresponding contra account in `memo:cr`. Keep these promises separate from purchase commitments. |
| `customerDeposit` | `amount` | Credit a customer deposit liability when cash arrives. |
| `customerRefund` | `amount` | Reduce that liability when cash is returned. |
| `performService` | `delivery`, `amount`, `applyDeposit` | Record verified performance at the agreed consideration and reduce the remaining promise. Debit the deposit applied and recognize an unbilled claim for the rest. This is the revenue event. |
| `billCustomer` | `delivery`, `invoice`, `amount`, `due` | Move part or all of that specific unbilled claim to a dated receivable. |
| `collectInvoice` | `invoice`, `amount` | Exchange the open receivable for treasury cash. No second revenue arises. |
| `releaseService` | `amount` | Cancel an unperformed portion. Refund any deposit that cannot be carried against the remaining promise first. |

Amounts must be positive for a transfer or commitment. Specify zero explicitly for absent tax, advances applied, deposits applied and retained amounts. An outstanding prepayment must never exceed the remaining work. The model keeps contracts gross. It does not offset invoices across contracts, even when they involve the same party.

## How to read the close

The register checks the following identities on each contract. `cashSettled` is cumulative cash paid to a vendor or received from a customer, net of refunds. It is positive on either side.

```text
agreed = recognized + cancelled + remaining
recognized + prepaid = cashSettled + unsettled
purchase unsettled = payable + retained
sale unsettled = receivable + earnedUnbilled
```

`remaining` measures work outstanding. Subtract `prepaid` to find the portion of that future work still requiring cash. A cash forecast must also consider earlier unpaid invoices and future releases of retention. In the spending budget, count incurred expenses plus the gross remaining purchase commitment once. Paying the bill changes neither amount.

`openInvoices` reports each invoice’s age from issuance and overdue interval from its due date. A balance is overdue only after the due date. Withheld retention is excluded until approved for release. Unbilled service ages from performance and has no invoiced due date. The order-level `late` flag uses the delivery deadline independently of invoice aging.

For the sample alone at cutoff 100, the purchase agreement has 8,800 of expense including 800 of tax, 1,200 cancelled and 2,000 committed. The seller has earned 14,000, cancelled 3,000 and still owes 5,000 of service. Both performance deadlines have passed.

| Reconciliation | Purchase on `build` | Sale on `haul` |
|---|---:|---:|
| Net cash paid or collected | 6,900 | 7,500 |
| Unapplied advance or deposit | 200 | 500 |
| Outstanding ordinary invoices | 1,900 | 5,000 |
| Of which overdue | 200 | 1,500 |
| Retained or unbilled | 200 | 2,000 |
| Effect on earnings | −8,800 | +14,000 |

The two orders increased treasury cash by 600 and earnings by 5,200. The 4,600 difference equals the 7,200 increase in noncash assets less 2,600 in additional liabilities. The memo balances are excluded from the financial equation.
