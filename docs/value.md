# What a good takes, and what it brings

Before you buy, mine, make, carry or sell something, you want to know five numbers. `gaiap value` works them out for each good and place, and prints [`gaiap-value/1`](formats.md#gaiap-value1).

| Number | Answers | Used for |
|---|---|---|
| **gets** | What are the fewest credits that put the units there? | Stock, and what to do next |
| **full** | The same, when each ship hour also costs what such a ship usually earns | Is this a better use of a ship than the average one? |
| **outside** | The same, only bought and carried, nothing mined or made | Goods that one job hands to another, and making or buying |
| **brings** | What would outsiders pay there, seen with caution? | Stock, crafting, selling |
| **best** | The same, there or wherever your own ways can carry the units, less what the way takes | Where to sell, and which work to stop |

They stand beside the books and never enter a profit.

## One week of plates

Lantern mines ore, makes plates and sells them to Vega ([the example](../examples/plates/README.md)). In week 1 an hour of a hauler usually earned 7.50. Each arrow is a way of the policy.

```mermaid
flowchart LR
  F["<b>Fuel at Foundry</b><br/>for sale at 5.00<br/><br/>gets 5.00"]
  O["<b>Ore at Foundry</b><br/>for sale at 2.00<br/><br/>gets 1.00<br/>full 2.00<br/>brings 1.60"]
  P["<b>Plate at Foundry</b><br/>for sale at 6.00<br/><br/>gets 3.00<br/>full 5.00<br/>brings 5.60"]
  A["<b>Plate at Aurora</b><br/>Vega pays 12.00<br/><br/>gets 5.00<br/>full 10.00<br/>brings 12.00"]
  F -- "<b>mine</b><br/>4 fuel, 4 hours<br/>= 20 ore" --> O
  O -- "<b>make</b><br/>2 ore, fee 1.00<br/>= 1 plate" --> P
  P -- "<b>carry</b><br/>4 fuel, 4 hours<br/>= 10 plates" --> A
```

| One | gets | full | brings |
|---|---|---|---|
| Ore at Foundry | Mine it: 4 × 5.00 ÷ 20 = 1.00 | Buy it: 2.00. Mining takes 1.00 + 4 × 7.50 ÷ 20 = 2.50 | 80% of the 2.00 that others paid = 1.60 |
| Plate at Foundry | 2 × 1.00 + 1.00 = 3.00 | 2 × 2.00 + 1.00 = 5.00 | 80% of 7.00 = 5.60 |
| Plate at Aurora | 3.00 + 4 × 5.00 ÷ 10 = 5.00 | 5.00 + 2.00 + 4 × 7.50 ÷ 10 = 10.00 | Vega's bid = 12.00 |

## What it takes

| Rule | Example |
|---|---|
| A price counts if it is fresh (`limits.freshMs`) and the newest for this good and place. The policy lists offers of outsiders only | The empty shelf of today hides the full one of yesterday |
| An offer has a depth, a way may have a `most` for each turn. Both get used up. A depth that nobody wrote down counts as one unit | 15 ore, 10 for 1.00 each and more for 2.00 each, take 20.00 |
| All units are planned together, so a scarce good goes where it saves most | The next table |
| A way counts if all that it needs can be had | No coal, no steel |
| Ways may feed each other, if they give more than they eat. The first units come from your stock and go back there | 1 fuel mines 10 gas, 2 gas and 1.60 make 1 fuel. So 5 fuel take 8.00 and 1 fuel, and each of the 4 new ones takes 2.00 |
| What nobody can give is `short`. If that is all of it, the price is `null` | 40 ore, but only 30 for sale: 10 are `short` |
| Rounded once, at the end, and up | A trip for 10.00 brings 3 ore, so 100 ore take 333.34 |
| One more offer or way, or a cheaper or deeper one, never makes a price rise | |

200 plates at Aurora, when only 100 fuel cost 5.00 and the rest 15.00:

| Plan | Fuel to carry | 400 ore | Fees | Together |
|---|---:|---:|---:|---:|
| Buy all ore | 80 × 5 = 400 | 800 | 200 | 1,400 |
| Plate by plate, each time what is cheapest just then | 50 × 5 + 30 × 15 = 700 | 250 for 250 mined, 300 for 150 bought | 200 | 1,450 |
| **All together**: cheap fuel carries first, the last 20 mine ore | 80 × 5 = 400 | 100 for 100 mined, 600 for 300 bought | 200 | **1,300** |

## What it brings

| From the highest price to the lowest | Units | 300 plates at Aurora in week 1 |
|---|---|---:|
| Fresh bids | Their depth | 100 × 12.00 = 1,200 |
| The mean of what outsiders really paid, less the `haircut` of 20%. The `sold` rows of the policy and your own sales to outsiders in the period count, by units. Sales inside the group do not | As many as they took | 100 × 9.60 = 960 |
| Then what it takes to get one, but never more than the row before | The rest | 100 × 5.00 = 500 |
| Each row is rounded down | | **2,660** |

**Best** looks at all places that the ways of the policy reach from here.

| 250 plates at Foundry in week 1 | | |
|---|---|---:|
| Carried to Aurora: the bid, then what others paid | 100 × 12.00 + 100 × 9.60 | 2,160 |
| 80 fuel for the way | 80 × 5.00 | −400 |
| Left at Foundry | 50 × 5.60 | 280 |
| **Best**. All sold at Foundry they bring 1,400 | | **2,040** |

## Do we craft at a loss?

One row for each recipe, product, place and job that was finished in the period. The profit comes with the sale, not here.

| 100 plates of week 1 | At Foundry | If ore brought 2.40 | At **best** |
|---|---:|---:|---:|
| What the plates bring | 560 | 560 | 1,200 − 200 = 1,000 |
| − what their 200 ore would have brought | −320 | −480 | −320 |
| − fees | −100 | −100 | −100 |
| **`adds`** | **140** | **−20**, so it `loses` | **580** |
| `raises` = what comes out ÷ what goes in | 560 ÷ 420 = 1.33 | 560 ÷ 580 = 0.97 | |
| `saves` = 100 plates bought outside − what they cost to make | 600 − 300 = 300 | 300 | |

A forge often stands where nobody buys. Look at the last column before you stop it, and name in the policy the ways on which you carry its goods. Several products of one job share its parts and fees by their cost in the books.

## Openings

One row for each fresh bid that you can serve with a gain, the best use of ships first.

| Field | | Vega's bid in week 1 |
|---|---|---|
| `units` of `left` | Each unit that brings more than it takes at **full** | 100 of 100 |
| `chain` | What to do | Buy 40 fuel and 200 ore, make 100 plates, carry them for 40 hours |
| `first` | Credits you need before the bid pays | 700.00 |
| `gain` `each` `perHour` | For the bid, a unit, a ship hour | 500.00, 5.00, 12.50 |
| `above` | `gain` − hours × the usual hour. If no unit pays at **full**, the row counts credits only and this is below zero | 500 − 40 × 7.50 = 200.00 |
| `ends` | What runs out first | `bid` |

| `ends` | Then |
|---|---|
| `bid` | The whole bid is served |
| `credits` | The treasury holds less than `first` |
| `ore at foundry` | Nobody sells more of it at a price that pays |
| `most of make-plate` | This way gives no more in a turn |
| `price` | The next unit takes more than the bid pays |

## How each number is checked

```mermaid
flowchart LR
  M["Offers<br/>and ways"] --> S["<b>Search</b>"]
  S -- "a plan: what to buy<br/>and what to do" --> C["<b>Check</b><br/>The plan works, and<br/>at these prices no way<br/>gives more than it takes"]
  S -- "a price for<br/>each good" --> C
  C -- yes --> A["The number"]
  C -- no --> E["An error that<br/>names the good"]
```

If no way gives more than it takes, then no plan can cost less than the units at these prices, less a rent for what is scarce. The plan costs just that, so it is the cheapest.

| [Proven](../crates/value/src/plan.rt) for every input, as a rule | Tried against [a second method](../tests/value.py) | Not proven |
|---|---|---|
| The plan brings the units, keeps to each depth and `most` and lacks no good, but for a millionth of a unit | All five numbers and the openings, on random markets | The search. It may fail, but not print a wrong number |
| No other plan is a hundredth cheaper, none brings one unit more | Mistakes planted in each rule. All are refused | Which offers, sales and jobs are read from the policy and the journal |
| Steps, chains and shares of a job add up. A better market never makes a price rise | | |

## Run it

```sh
gaiap book examples/plates/events.ndjson examples/plates/week-1.policy.json > journal.ndjson
gaiap value journal.ndjson examples/plates/week-1.policy.json hauler=750
gaiap value journal.ndjson examples/plates/week-1.policy.json hauler=750 plate@aurora=300
```

| Word | Does |
|---|---|
| `hauler=750` | Gives the usual hour of a kind of ship. `gaiap report` works it out. The hours of a ship without this word cost nothing |
| `plate@aurora=300` | Asks for these units only, with **outside** and **best**. Without such a word you get one unit of each good and place, the crafts and the openings |
