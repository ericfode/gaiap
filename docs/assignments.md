# Pilot assignments, time and custody

A faction attributes pilot work to one order. The project and initiative include those postings through the order hierarchy. A new budget or order revision cannot erase a cost, liability or cash advance. A pilot can leave an assignment before its financial balances clear.

[Event example](../examples/faction/assignments.json) · [Order hierarchy](../examples/faction/work.json) · [Reference implementation](../crates/topics/src/assignments.rt)

## Event contract

Use the faction event envelope with a pilot, order, current revision and distinct receipt reference. Keep the same assignment ID across its events. An ID is unique within the entity, source and epoch. The receipt must identify the specific economic movement or metering interval. Record a transfer between treasury and pilot once, even when two balances confirm it.

| Action | Required body in addition to `assignment` | Effect |
|---|---|---|
| `assignPilot` | None | Open one assignment on the order. A pilot already assigned to any order must first be released. |
| `advanceWallet` | `amount` | Transfer unrestricted treasury cash to pilot custody. |
| `spendWallet` | `amount`, `purpose` | Recognize one direct expense against the cash held for this assignment. |
| `recordDuty` | `productiveMs`, `idleMs`, `tokens`, `microUsd`, `imputedCenti`, `stipendCenti` | Post an evidenced interval and accrue the stipend earned. |
| `releasePilot` | None | Close the assignment clock, free the pilot and retain the wallet and stipend balances. |
| `settleStipend` | `amount` | Pay some or all of the recorded liability from treasury. |
| `returnWallet` | `amount` | Move unused cash back to treasury. |

Use positive amounts in centi-credits for wallet payments, returns and stipends settled. A direct expense must be a fee, routine repair, rent, service or immediately consumed fuel. The allowed purpose codes are `fee`, `repair`, `rent`, `service`, `fuel`. Buying inventory, building an asset or consuming a job input belongs to the corresponding asset schedule. Keep those movements out of direct expense.

Duty measurements are nonnegative integers. Supply zero only when the evidence supports it. The first checkpoint begins at assignment time. Each subsequent checkpoint starts at the last duty record and ends at the new event time. Productive plus idle time must be positive and fit the interval. Report uncovered milliseconds separately. A missing meter reading cannot establish that a pilot was idle or that a service was free. Split a measurement at a fiscal boundary to place charges into the right period. Checkpoints post at their end. When a final reading shares a timestamp with release, put the reading first.

A new duty, advance or direct expense requires the active assignment's original order revision. To continue under a changed revision, release and assign a new ID. The original pilot and order may still release, settle or return against the old assignment using the current revision. Reassigning the pilot never moves a prior order's advance into the next order's spending balance.

## Paired postings

Every row below balances in its own unit. The time, operator spend and modeled cost schedules cannot change game-credit income.

| Evidence | Unit | Debit | Credit |
|---|---|---|---|
| Assign, reversed on release | `assignment` | `usage:assignment:<pilot>` | `contra:assignment:<assignment>` |
| Productive or idle time | `ms` | `usage:productive` or `usage:idle` | `contra:productive` or `contra:idle` |
| Measured tokens | `tokens` | `usage:tokens` | `contra:tokens` |
| Actual operator spend | `micro_usd` | `expense:operator` | `contra:operator` |
| Estimated opportunity cost | `memo:cr` | `expense:imputed` | `contra:imputed` |
| Stipend earned | `cr` | `expense:stipend` | `liability:stipend:<assignment>` |
| Stipend paid | `cr` | `liability:stipend:<assignment>` | `asset:treasury` |
| Wallet advance, reversed on return | `cr` | `asset:wallet:<pilot>` | `asset:treasury` |
| Direct purchase of a service | `cr` | `expense:pilot:<purpose>` | `asset:wallet:<pilot>` |

## Reading the example

The assignment begins at 10 ms and ends at 30 ms. The two receipts account for 15 productive and 5 idle milliseconds, 1,400 tokens, 200 millionths of a US dollar and 35 centi-credits of imputed cost. The pilot spent 600 of a 1,000 centi-credit advance and returned 250. The pilot also earned a 100 centi-credit stipend, of which treasury paid 60.

The organization incurred **700 centi-credits of expense**. Treasury fell 810, the wallet still holds 150, and total cash fell 660. The remaining 40 is payable. All of these facts can coexist after release.

The assignment summary covers history through the close. Use the order's period totals for a single reporting window. `openAfterRelease` counts released assignments with money still in custody or owed. To finish the example, record a further return of 150 and a stipend settlement of 40, each supported by a new receipt. This clears both balances without adding any expense.
