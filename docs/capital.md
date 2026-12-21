# Shares, debt and an issuer filing

The market proposed here would trade **claims on organizations**. A share represents an interest governed by an issuer's charter. A note represents promised principal and interest. The reference register is a way to check an issuer's account of those claims. It has no control over the game, the parties or their assets.

[Terms schema](../schema/capital-v1.schema.json) · [Terms and actions](../examples/market/terms.json) · [Journal](../examples/market/issuer.ndjson) · [Issuer summary](../examples/market/public.json) · [Statements](../examples/market/report.json)

## Worked decision

Aurora issues 100 common shares for 100 cr and borrows 50 cr at par. It spends 100 cr on ten supplies, earns 52 cr from services and consumes four supplies costing 40 cr. It declares and pays 2 cr of dividends. The 5% single coupon costs 2.50 cr. Aurora pays 1 cr of that coupon and redeems 30 cr of principal. Both remaining obligations are past due.

| Question | Reconciliation | Answer |
|---|---|---:|
| What did operations earn before interest? | 52 − 40 | 12 cr |
| What did the issuer earn after interest? | 12 − 2.50 | 9.50 cr |
| How much cash remains? | 150 − 100 + 52 − 2 − 1 − 30 | 69 cr |
| What do owners have on the books? | 69 cash + 60 inventory − 20 principal − 1.50 interest | 107.50 cr |
| Can collections restore supplies and pay creditors? | 52 − 40 − 20 − 1.50 | **−9.50 cr** |

The opening cash for the next cycle covers the timing gap. Restoring service and honoring creditors still consumes 9.50 cr of capital. Skipping the note would turn the same plan into an apparent 12 cr surplus. A proposed fifth service cannot be justified from that surplus.

```sh
gaiap capital examples/market/terms.json examples/market/issuer.ndjson
gaiap filing examples/market/report.json examples/market/terms.json examples/market/issuer.ndjson
```

The first command checks the register and emits the aggregate issuer assertion. The second reconciles the same journal to the first financial report and enforces a funding test. [The regression](../tests/conformance.py) removes debt service while leaving the standalone report internally consistent. The linked filing rejects it.

## Register profile

Use one `gaiap-capital/1` document for a register from inception. Bind it to `issuer`, `source`, `epoch`, `asOfMs` and `knowledgeMs`. Use the [ledger](ledger.md) string encodings for integer amounts and timestamps. Stable instrument identity is the issuer, epoch, kind and class or series ID. IDs are unique within the register and contain no colon. Keep a single authoritative register for a class. A revised contract needs a new version and traceable transition.

Each instrument has an immutable `reference` to published rights and a lifetime `authorized` issuance ceiling. Share quantities count whole units. Debt quantities are centi-credits of face value. Lower `priority` claims earlier payment in this proposal. Disclose governing terms, voting and distribution rights, dilution, restrictions, collateral, subordination, related parties, remedies, dispute process and material amendments alongside the reference. The program cannot authenticate those terms or prove seniority.

Actions are ordered by effective date, with array order breaking ties. One action consumes one unique, fully evidenced entry within the two cutoffs. Every in-scope capital entry must be used. Use `internal_transfer` on register legs, `cash_realized` on issuer cash and `accrual` on financial counterparts. All credit amounts below are centi-credits.

| Action | Required journal effects |
|---|---|
| `issue` | Debit a holder, credit `contra:outstanding` in the instrument unit. Debit issuer cash, credit `equity:paid-in:<id>` or `liability:principal:<id>` in credits. No income. |
| `transfer` | Credit the old holder and debit the new holder in the same instrument. Neither proceeds nor issuer cash changes. Buyers and sellers keep their own consideration, basis, fees and settlement evidence. |
| `retire` | Reduce the holder and reverse the outstanding units. Credit cash against `equity:retired:<id>` or principal. The register prohibits negative holdings and reuse of the authorization. |
| `dividend` | At declaration fix the entitlement as `perShare` times each then-current holding. Debit `equity:distribution:<id>`, credit each `liability:due:<id>:holder:<alias>`. Specify `dueMs`. |
| `coupon` | Record once at `recordMs`, due at `maturityMs`. Debit `expense:interest:<id>`, credit holder payables. Multiply each holder's outstanding principal by `couponBps` and divide by 10,000, rounding half up. |
| `pay` | Reference the `declaration` entry. Debit the named original holder's unpaid claim and credit cash. Partial payments cannot exceed the remaining claim. |

The example's second holder sells all 40 shares after the record date and still receives 0.80 cr. A subsequent buyer receives no part of that dividend. At any close the sum of holdings must equal issues less retirements. Declared returns must equal payments plus unpaid amounts. Only dates strictly before the close count as overdue. Arrears are an observation about due dates. Formal default and enforcement depend on terms and evidence.

The note profile covers issuance at par before the record date, one fixed coupon from 0 to 10,000 basis points for the stated period and a single maturity. Early principal repayment reduces the balance at the record date. A missing positive coupon leaves returns unknown. Use a different profile for discounts, periodic accruals across reporting dates, zero-rounded positive coupons, conversions or restructurings. The register rejects capital corrections it cannot reconcile. Preserve the old issue and supply a reviewed restatement before relying on changed rights.

## Filing boundary

`filing` is a strict, zero-opening, first-period profile for a service issuer. Use the worked chart, one timeline and one fully evidenced register through close. It checks all credit legs against the reported position, cash flows, net asset changes and performance. `asset:supplies`, `revenue:service`, `expense:consumption` and `expense:operating` are the operating accounts. Interest payments are operating cash flows. Issuance, redemption and dividends are financing. A balanced relabeling of revenue and expense fails if it differs from this ledger.

Use a `plan` in the report. The first cash step must reserve at least all unpaid principal and recorded entitlements due through the horizon. The reference rejects a material unresolved coupon. Show the actual timing separately when this conservative reserve differs from contractual timing. The bridge removes the single past coupon from repeatable activity and adds back the historical cost of supplies. The plan then charges replacement and unpaid claims once. Other organizations can use the general journal, register, activity schedules and comparative reports separately. More complex charts need an explicit mapping and their own reconciliation.

## Publication and investor checks

Publish the issuer identity, period, policy, rights, terms, aggregate outstanding units, debt maturity and arrears, reconciled statements, notes and limitations. Review every field for sensitive information, including references. Keep the holder register, source evidence, precise movements and operational assets private by default. An investor can request their opening and closing holding, dated transfers, record-date entitlements and payments against their own receipts. Disputed amounts stay disclosed.

The issuer summary says `issuer_asserted` and `publicOwnershipVerified: false`. Two counterparties can agree on a trade while a lien, undisclosed class or duplicate register still exists. A public market would also need identity and authority checks, independent confirmations, a registry for conflicting transfers, custody, settlement and dispute resolution. No order matching, transfer authorization or claim of game-native securities is part of this proposal.
