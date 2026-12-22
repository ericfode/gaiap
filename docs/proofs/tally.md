# Proven arithmetic

[Standard](../../STANDARD.md) · [Formats](../formats.md) · [What every proof rests on](../../MODEL.md#trusted-base)

These functions divide, close and group amounts. Nothing is created or lost in them. Each promise on this page is proven for every input that the types allow, not for a sample.

| Question | Answer | Details |
|---|---|---|
| Do rounded parts still add up to the whole? | Yes | [Dividing one amount](#dividing-one-amount) |
| Does a pool give back all of its cost? | Yes, with its last unit | [The cost of a pool](#the-cost-of-a-pool) |
| Can one bid, ship or batch serve two uses in full? | Only if it is deep enough for both | [Queues](#queues) |
| Can a write-off come back, or wear go below the salvage? | No | [Cost that falls](#cost-that-falls-and-counts) |
| Does every amount end exactly once? | Yes, in each unit | [Moves and balances](#moves-and-balances) |
| Does each period start where the last one ended? | Yes | [Periods](#periods) |
| Is a cost counted twice when work is added up? | No | [Statement lines and work](#statement-lines-and-work) |
| Do the origins of all credits still add up after every move? | Yes, as long as no cell gives more than it holds | [Where each credit came from](#where-each-credit-came-from) |
| Is a report true because of this? | No. The sums hold. The entries can still be wrong or missing. | [What no proof here says](#what-no-proof-here-says) |

```mermaid
flowchart LR
  B["Price of a bundle<br/>Cost of a job"] -- split --> M
  P["Pool of units<br/>and their cost"] -- release --> M
  O["Open amounts,<br/>oldest first"] -- clear --> M
  S["Stock for sale"] -- lower --> M
  A["Permit, ship<br/>or facility"] -- wear --> M
  C["Books and a count"] -- gap --> M
  M["Moves<br/>one amount, from one cell<br/>to one other cell"] -- "balances, period" --> L["Balance of each cell"]
  L -- gather --> T["Statement lines"]
  L -- rollup --> W["Each order and<br/>all work above it"]
  D["Depth of one bid,<br/>ship or batch"] -- cover --> U["What each use gets"]
```

| A proof named like | Is | Look in |
|---|---|---|
| `split.conserved` | A clause of the contract of `split` | `crates/tally/src`, `crates/posting/src`, `crates/views/src` |
| `Releases.emptied` | A theorem in the module `Releases` | `specs/Theorems` in the same three crates |

## Functions

`tally` offers all of them. Amounts are whole numbers: centi-credits, units, milliseconds.

| Call | Answer | Refuses exactly when |
|---|---|---|
| `split(total, weights)` | One part of `total` for each weight | All weights are zero, or there are none |
| `release(cost, stock, out)` | The cost that leaves with `out` of the `stock` units of a pool | The pool has no units, or `out` is more than `stock` |
| `clear(open, asked)` | What is cleared of each open amount, and what is left of `asked` | Never |
| `cover(depth, wants)` | What each use gets, and what is left of `depth` | Never |
| `lower(cost, net)` | What stays on the books, and what is written off | Never |
| `wear(cost, salvage, life, used)` | The wear so far, after `used` of `life` | `life` is zero, or `salvage` is more than `cost` |
| `gap(books, count)` | What was found, and what is missing | Never |
| `balances(moves, cells)` | The closing amount of each cell. `cells` holds the opening amounts. | A move names a cell that is not there, or a closing amount does not fit |
| `period(moves, since, until, cells)` | Opening, in, out and closing of each cell | It ends before it starts, a move up to its end names a cell that is not there, or an opening or closing amount does not fit |
| `gather(amounts, lines, count)` | The sum of each of `count` lines. `lines` names the line of each amount. | The two lists differ in length, a line is not there, or the amounts are too large together |
| `rollup(direct, parents)` | For each piece of work, its own amount and all work below it. `parents` names the piece above. The top names itself. | The two lists differ in length, a parent stands after its child, or the amounts are too large together |

A refusal is the answer `None`, so that the caller can name the entry and stop. The last column is proven in both directions: `split.refused`, `release.refused`, `wear.refused`, `balances.answered`, `period.answered`, `gather.answered`, `rollup.answered`. [Edges](#edges) says what fits.

Every function ends. None stops on an overflow, a division by zero or a wrong index.

## Dividing one amount

| Promise | Function | Proof | Does not cover |
|---|---|---|---|
| The parts add up to the amount. | `split` | `split.conserved` | Whether the weights are right |
| There is one part for each weight. | `split` | `split.aligned` | |
| A weight of zero gets nothing. | `split` | `split.idle` | |
| The first parts together are the nearest whole number to their exact share, wherever you stop. Halves go up. | `split` | `split.exact` `split.running` `Releases.released-near` | The order. Another order can move one unit from one part to another. |
| Each part is less than one unit away from its exact share. | `split` | `split.near` | Equal parts for equal weights. They can differ by one unit. |
| When the amount is at most the sum of the weights, no part is larger than its weight. | `split` | `split.capped` | Larger amounts |

## The cost of a pool

| Promise | Function | Proof | Does not cover |
|---|---|---|---|
| The cost that leaves is the nearest whole number to the share of the units. Halves go up. | `release` | `release.exact` `release.near` | What belongs in the cost, and which units form one pool |
| It is never more than the cost of the pool. | `release` | `release.bounded` | |
| The last units take all cost that is left. No units take none. | `release` | `release.whole` `release.nothing` | |
| More units never take less cost. | `release` | `Releases.released-grows` | |
| Over any list of receipts and releases, opening cost plus cost received is cost released plus cost left. | `release` | `Releases.conserved` | A cost that arrives when no units are there. It may not join the pool. |
| A pool that has given out its last unit holds no cost. | `release` | `Releases.emptied` | The same |
| Unpriced units leave in the same share. Never more of them leave than units leave, and never more stay than units stay. | `release` | `release.fitting` | Which units are unpriced |
| Taking units out is a `split` into what leaves and what stays. | `release` `split` | `Splits.shared-released` | |

## Queues

| Promise | Function | Proof | Does not cover |
|---|---|---|---|
| Never more of an amount is cleared than is open. | `clear` | `clear.capped` | |
| When enough is open, exactly what was asked is cleared. | `clear` | `clear.enough` | |
| When too little is open, all of it is cleared and the answer says how much is left over. | `clear` | `clear.short` `clear.rest` `clear.whole` | What the caller does with the rest |
| An amount gets something only when every amount before it is cleared in full. | `clear` | `clear.exact` `clear.ordered` | That the list runs from old to new |
| All uses together never take more than the depth. | `cover` | `cover.whole` `cover.left` | A second call with the same depth. Pass it what the first call left. |
| No use gets more than it wants. | `cover` | `cover.capped` | |
| While depth is left, no use goes short. | `cover` | `cover.served` | |
| A use gets something only when every use before it has all it wants. | `cover` | `cover.exact` `cover.ordered` | Which use should come first |

## Cost that falls, and counts

| Promise | Function | Proof | Does not cover |
|---|---|---|---|
| Stock for sale stands at its cost or at what it would bring, whichever is lower. | `lower` | `lower.carried` | Where the net price comes from |
| The rest is written off, and never more than the cost. | `lower` | `lower.written` `lower.whole` `lower.limited` | |
| Over any number of tests, what stands on the books plus all write-offs is the cost. | `lower` | `Limits.tests-whole` | |
| A write-off never comes back. After any tests, the stock stands no higher than before them, and no higher than the lowest price seen. | `lower` | `Limits.tests-fall` `Limits.tests-lowest` | |
| Wear so far is the nearest whole number to the used share of cost less salvage. | `wear` | `wear.exact` `wear.near` | Whether life and salvage are good estimates |
| It is nothing before the first use, and exactly cost less salvage from the end of life on. It is never more. | `wear` | `wear.unused` `wear.finished` `wear.bounded` | |
| However a life is cut into periods, the charges add up to the wear so far, and at the end to cost less salvage. | `wear` | `Limits.charges-worn` `Limits.charges-bounded` `Limits.charges-finished` | |
| When life or salvage is estimated anew, old and new charges still end at cost less the new salvage. | `wear` | `Limits.charges-revised` | A new salvage above what is still on the books |
| Books plus found is count plus missing. Found or missing is always zero. | `gap` | `gap.level` `gap.single` | Why they differ |

## Moves and balances

A cell counts what comes in as plus. Liabilities, equity, revenue and other sources are read with the sign turned round.

| Promise | Function | Proof | Does not cover |
|---|---|---|---|
| Each cell closes at opening plus in less out. | `balances` | `balances.exact` | A move that nobody wrote down |
| The sum of all cells stays the same. | `balances` | `balances.conserved` | |
| The sum stays the same in any group of cells that no move enters or leaves. The cells of one unit are such a group. | `balances` | `balances.apart` | That each move keeps its unit. The journal checks it when an entry is added. |
| Any other group changes by what came in from outside it less what went out. | `balances` | `Conservation.boundary` | |
| In each unit, what was there plus what came in is what ended plus what is still held. Every amount ends exactly once. | `balances` | `Statements.ends-once` | A cell that is not held, not a source and not one of the ends |
| In each unit, assets are liabilities plus equity plus revenue less expense, whichever of the five each cell is. | `balances` | `Statements.equation` | A cell that is none of the five, and opening amounts that do not sum to zero |
| The order of the moves changes no balance. | `balances` | `Journals.ordered` | Pools and queues. There the order counts. |
| Moves followed by the same moves turned round leave every cell as it was. | `balances` | `Journals.reversed` | |
| One move and several smaller ones between the same two cells that sum to it give the same balances. | `balances` | `Journals.merged` | |
| Two journals read one after the other add up. | `balances` | `Journals.tallied-append` | An entry that stands in both |

## Periods

| A move at time `at` | Counts in |
|---|---|
| `at` ≤ `since` | Opening and closing |
| `since` < `at` ≤ `until` | In, out and closing |
| `until` < `at` | Nothing. The function does not look at its cells. |

| Promise | Function | Proof | Does not cover |
|---|---|---|---|
| Opening plus in less out is closing, for every cell. | `period` | `period.rolled` | |
| Opening, in, out and closing hold exactly the moves in the table above. | `period` | `period.opening` `period.into` `period.out` `period.closing` | Whether the times are right |
| The closing is the opening after exactly the moves of the period. So for cash, net assets or any other group: opening, plus what came in, less what went out, is closing. | `period` | `period.during` `Conservation.boundary` | |
| Movements of periods that follow each other add up to the movement of the long period. | `period` | `Periods.between-parts` | Periods with a gap or an overlap |
| The closing of one period is the opening of the next. | `period` | `Periods.closes-once` | Moves added to the list between the two closes |

## Statement lines and work

| Promise | Function | Proof | Does not cover |
|---|---|---|---|
| Each amount lands on the one line named for it, and a line is the sum of its amounts. | `gather` | `gather.exact` | Which line is right |
| The lines add up to the amounts. | `gather` | `gather.conserved` | |
| A line is the group of its cells. What is promised for groups of cells above holds for the printed lines. | `gather` | `Lines.drawn-debit` | |
| A piece of work shows its own amount plus the totals of the pieces directly under it. | `rollup` | `rollup.exact` | |
| The totals at the top add up to all direct amounts. Nothing is counted twice. | `rollup` | `rollup.conserved` | Adding a parent and its child together afterwards |

## Where each credit came from

```mermaid
flowchart LR
  A["Till of Aurora: 64<br/>60 from water service<br/>4 from a grant"] -- "48 for fuel<br/>split 48 over 60, 4" --> B["Fuel: 48<br/>45 from water service<br/>3 from a grant"]
  A -- "16 stay" --> C["Till of Aurora: 16<br/>15 from water service<br/>1 from a grant"]
```

The rule: take the moves in order. For each move, `split` its amount over what the giving cell holds of each origin, take those parts out, and add them to the receiving cell. A move out of a source, such as revenue, adds its whole amount to one origin instead.

| Promise | Function | Proof | Does not cover |
|---|---|---|---|
| All cells together hold of each origin what they held before plus what its sources gave. | `split` | `Origins.origins-kept` | A cell that gives more than it holds, or that is empty |
| The origins in a cell add up to its balance, if they did at the start. | `split` `balances` | `Origins.tanks-booked` `Origins.tanks-close` | The same, and the sources themselves |
| No origin in a cell falls below zero. | `split` | `split.capped` | The same |

These theorems speak about the rule. They use the parts that `split` really returns. A program that follows the rule with its own loop still needs tests.

## Edges

| Number | Accepted | Otherwise |
|---|---|---|
| Amounts, units, weights, life, use and times | Every value from 0 to 2⁶⁴ − 1 | The type holds nothing else. The journal reader takes amounts from 1 to 2⁶³ − 1. |
| Sum of the weights in `split` | Any that a list can have | No list is long enough to overflow. |
| Products inside `split`, `release` and `wear` | All | Taken in 128 bits, or step by step when the weights sum to 2⁶⁴ or more |
| In and out of a cell | Any that a list of moves can have | No list is long enough to overflow. |
| Opening and closing of a cell | −2¹²⁷ to 2¹²⁷ − 1 | `None`. Never cut to the limit, never wrapped round. |
| All amounts given to `gather` or `rollup`, added without their signs | 0 to 2¹²⁷ − 1 | `None` |

## Numbers to try

A move is written as its amount, the cell it leaves and the cell it enters. In `period` its time comes first.

| Question | Call | Answer |
|---|---|---|
| Ten units cost 10.05 cr. A job uses six, one is wasted, one goes back and two are left. | `["split", 1005, [6, 1, 1, 2]]` | `[603, 101, 100, 201]` |
| The till holds 60 from water service and 4 from a grant. 48 leave. | `["split", 48, [60, 4]]` | `[45, 3]` |
| Two units cost 5. One leaves. | `["release", 5, 2, 1]` | `3` |
| The other one leaves. | `["release", 2, 1, 1]` | `2` |
| Bills of 5, 3 and 9 are open. 7 are paid. | `["clear", [5, 3, 9], 7]` | `[[5, 2, 0], 0]` |
| One bid takes 10 units. Aurora and Borealis each want to sell 10. | `["cover", 10, [10, 10]]` | `[[10, 0], 0]` |
| Goods cost 48 and would bring 36. | `["lower", 48, 36]` | `[36, 12]` |
| A permit for 30 days costs 60 cr. 10 days are over. | `["wear", 6000, 0, 30, 10]` | `2000` |
| The books say 200 ore. The count says 100. | `["gap", 200, 100]` | `[0, 100]` |
| 10 go from the first cell to the second, then 4 to the third. | `["balances", [[10, 0, 1], [4, 1, 2]], [100, 0, 0]]` | `[90, 6, 4]` |
| The same moves at times 5 and 6, for the period after 5 up to 8. | `["period", [[5, 10, 0, 1], [6, 4, 1, 2]], 5, 8, [100, 0, 0]]` | `[[90, 10, 0], [0, 0, 4], [0, 4, 0], [90, 6, 4]]` |
| 300 cr are there. Sales bring 60 and support 5. Then 40 are sold, 57 used and 11 lost. | `["balances", [[6000, 1, 0], [500, 2, 0], [4000, 0, 3], [5700, 0, 4], [1100, 0, 5]], [30000, 0, 0, 0, 0, 0]]` | `[25700, -6000, -500, 4000, 5700, 1100]` |
| Cells of 5, −3 and 8 go to the lines 0, 1 and 0. | `["gather", [5, -3, 8], [0, 1, 0], 2]` | `[13, -3]` |
| Two orders cost 150.00 and 82.06 cr. Both belong to one initiative of one programme. | `["rollup", [0, 0, 15000, 8206], [0, 0, 1, 1]]` | `[23206, 23206, 15000, 8206]` |

## What no proof here says

| Open point | What covers it |
|---|---|
| A program passes the right amounts, weights, order, cells, times and lines | Tests of that program |
| Every program calls these functions when it divides an amount | `grep -rlE "(tally\|posting)::" crates` lists the files that use them |
| Files are read and written correctly | Tests |
| There is enough memory. A program that runs out stops without an answer. | Nothing |
| The compiler, the proof checker and the machine are right | [Trusted base](../../MODEL.md#trusted-base) |

## Check it yourself

`RATTLE` is the full path of the source tree with the compiler, and `CACHE` the full path of a directory that starts empty. [MODEL.md](../../MODEL.md) says how to get the compiler.

| Command | Shows |
|---|---|
| `python3 toolchain/build.py RATTLE --cache CACHE prove tally` | Every proof on this page holds |
| `python3 toolchain/build.py RATTLE --cache CACHE build --output gaiap` | The program links |
| `python3 tests/tally.py gaiap` | The compiled functions agree with Python's integers on worked, random and extreme numbers. Every number and every proof name on this page is right. |
| `python3 tests/tally.py --planted python3 toolchain/build.py RATTLE --cache CACHE` | Each mistake planted in the code still compiles, and a proof refuses it |
