# The report: what is going on, and what to do next

One page for the one who decides what every ship does. It answers ten questions, in this order.

```mermaid
flowchart LR
  J["<b>Journal</b><br/>what happened"] --> A
  P["<b>Policy</b><br/>jobs, goals, prices,<br/>ways, limits"] --> A
  subgraph page["gaiap report"]
    direction LR
    A["Can I rely on it?<br/>What did we earn?<br/>Where did it go?"] --> B["Which jobs earn?<br/>Do we craft at a loss?<br/>What lies where?<br/>What stands idle?"] --> C["What do I do next?<br/>Does it grow by itself?<br/>What do I find out first?"]
  end
  C -- "ships do something else" --> J
```

| Run | Get |
|---|---|
| `gaiap book EVENTS.ndjson POLICY.json > JOURNAL.ndjson` | The journal, from [events](events.md) that you write or that [`gaiap import`](ecdysis.md) makes out of a game |
| `gaiap report JOURNAL.ndjson POLICY.json --brief` | Text of at most 80 lines, for a person in a terminal and for an agent at the start of its turn |
| `gaiap report JOURNAL.ndjson POLICY.json` | The same and more as data, [`gaiap-report/2`](formats.md#gaiap-report2) |
| `--rows N`, `--rows all` | Lists of N rows. Without it, 25. What a list leaves out is always summed. `went` always stops at 20 arrows a side, and `wheel` at 25 rows |

## One week of Lantern

Two haulers. One mines ore, one carries plates to Vega. The numbers come from [four weeks of plates](../examples/plates/README.md).

```text
Lantern, 2 to 9 November 2026.

You can rely on this page. Everything was counted, and nothing went missing.
Net income is 700.00 this week: revenue 1,200.00 less expenses 500.00. All of it can come again. The week
before is not in the books.
Cash is 2,000.00, as much as at the start. Nothing is free above your reserve of 2,000.00.
Assets are 6,100.00 at cost, liabilities 0.00. Equity is 6,100.00, 700.00 more than at the start.

WHERE THE CREDITS WENT
  1,200.00 came in for plates.
  1,200.00 went out: 700.00 for a hauler, 400.00 for fuel and 100.00 for fees.

WHAT EACH JOB EARNED
  400.00  Sell plates at Aurora  1 hauler  10.00 an hour, 2.50 above usual
          You planned to receive 1,200.00, and so it is.
  200.00  Bring ore to Foundry   1 hauler  5.00 an hour, 2.50 below usual
  100.00  Make plates            no ships
  Goods that one job hands to the next count at what they would have cost outside.
  A hauler usually earned 7.50 an hour. All ships together were at work for 23% of their hours.

DO WE CRAFT AT A LOSS?
  No. 100 plates at Foundry added 140.00: they would bring 560.00, the ore in them would have brought 320.00,
  and the fees were 100.00. Buying them would have cost 300.00 more.
  These prices come from what others paid less 20%.

WHAT STANDS IDLE
  1 hauler without work: hauler-3, for 8 hours. Usually it would have earned 60.00.

WHAT TO DO NEXT
  1. +500.00 a week: sell 100 more plates at Aurora for 12.00 each. Buy 200 ore at Foundry for it. Send
     hauler-3. It needs 700.00 for goods and fees first, and ends when the bid is filled. It needs the same
     bid as 2.
  2. +300.00 a week: take hauler-1 off Bring ore to Foundry for 40 hours, which earned 200.00 there, and sell
     100 more plates at Aurora for 12.00 each. Buy 200 ore at Foundry for it. Also buy the 200 ore at Foundry
     that hauler-1 no longer brings. It needs 900.00 for goods and fees first, and ends when the bid is
     filled. It needs the same bid as 1.
  Do 1. This week would have ended at 1,200.00 instead of 700.00.

DOES IT GROW BY ITSELF?
  Nobody can say yet: this is the first week. 700.00 was left over.
  700.00 went into a hauler. Ships hold you back: a bid for 100 more plates at Aurora waits.
  4,000.00 is the price of Second smelter, and nothing of it is saved. The rest takes 6 more weeks like this
  one, if nothing else is bought.

WHAT TO FIND OUT FIRST
  Nobody recorded plates sold for Sell plates at Aurora. The goal is 100.
```

## Where these numbers come from

```mermaid
flowchart LR
  F(["Fuel<br/>200"]) --> O["Bring ore<br/><b>+200</b>"]
  O -- "200 ore<br/>count 400" --> S["Make plates<br/><b>+100</b>"]
  E(["Fees<br/>100"]) --> S
  S -- "100 plates<br/>count 600" --> C["Sell plates<br/><b>+400</b>"]
  G(["Fuel<br/>200"]) --> C
  C -- "100 plates" --> V(["Vega<br/>pays 1,200"])
```

| The page says | Because |
|---|---|
| Net income is 700.00 | Revenue is 1,200. Expenses are 400 for fuel and 100 for fees. The new hauler is no expense. It is an asset, because it is still there |
| 400.00, 200.00 and 100.00 | At Foundry ore costs 2.00 and plates cost 6.00. At these prices one job hands its goods to the next |
| 7.50 is the usual hour | Two haulers earned 600 in 80 hours |
| Crafting added 140.00 | At Foundry plates bring 5.60 and ore brings 1.60, both a fifth below what others paid. 560 − 320 − 100 fees |
| +500.00 for 100 more plates | 1,200 − 400 for ore − 100 fees − 200 fuel, in 40 hours. That is 12.50 an hour, more than usual |
| +300.00 if hauler-1 does it | 500 − the 200 that it earned with ore. First it needs the same 700, and 400 for the ore that it no longer brings. It saves 200 of fuel there: 900 |
| Do 1, not 1 and 2 | Vega takes only 100 more plates |

## How it counts

| Question | Rule |
|---|---|
| What did a job earn? | Received + gave − took − spent − lost + kept. `kept` is how much more its goods and ships cost at the end than at the start, had nothing been lost: a new ship, or ore on a shelf |
| What does a hand-over count? | What the taker would have paid outsiders there (`outside`). Units that nobody sells count at what outsiders would pay (`brings`), then at what a way of our own takes (`gets`), then at their cost (`cost`). `mixed` is some of each. All hand-overs of a good at a place count at one price. What one job gains another pays, so the jobs still add up. Units that the taker still has at the end, as they are or inside things that it made of them, are `held` and count at their cost: nobody earns on them before they are used or sold |
| What is the usual hour? | All that a kind of ship earned ÷ all its hours at work. A job with two kinds of ships shares its result by hours. Gifts and rewards that come only once stay out of it. `above` is the result − the usual hour × hours. Over all jobs it is what came only once |
| What is a trip? | One run of one ship that ended in the period. A craft made aboard from goods of the trip is part of it. What a job earned outside its trips is `apart` |
| Which ship is idle? | It is there at the end, had no hour at work and no run. Its `worth`: the hours it was there, at most as many as such a ship usually works, at the usual hour |
| Where do goods aboard a ship or in a store count? | At the station where the ship or store is: the `parent` of a place of kind `ship` or `storage`. What was sold, bought or made aboard counts where it happened. For growth, goods aboard count where the ship loaded them until it sells them |
| Which goods are stuck? | All units that are neither set aside nor under way nor stock to `keep`, if none has left in the period and for at least `limits.idleMs`, or since the books began if that is later, they are no supply, and somebody pays for them, there or where our own ways reach. The costs of the way come off |
| What if unused stock has no priced sale? | When a buyer elsewhere could take it for more than the materiality threshold, `ask` names the missing delivery cost. The buyer first takes spare stock already there. A possible sale stays out of the plan until its costs are known |
| What runs out first? | Goods that a job of ours uses up there, if the shelf is empty within a turn at this pace: units ÷ (what left − what came), losses apart. If more than nine tenths of what was used up came back, it is not told. And all goods below the stock to `keep` |
| Which orders and jobs? | A bid that nothing filled for a day (`limits.freshMs`). A job open for twice its usual time, or for `limits.idleMs` |
| Which numbers are guesses? | All that rest on a price, and the worth of goods found or missing that never had a cost. They name their source and are never in the profit. A price that nobody knows is `null`, and the page asks for it |
| How is it rounded? | A share goes to the nearest hundredth, and the shares of an amount always make the whole. The share of the gaps goes up |

## What to do next

| Lever | When | Adds |
|---|---|---|
| `open` | A bid pays more than its units cost to get there | The bid − what the units cost, for all that the bid still takes. Bids of one price count as one. What lies there free, beyond the stock to `keep`, is not counted: it serves the best bid first. It comes each turn if the units are at most half of what the bid still takes, or no more than all sellers together sold there in one turn. Else it comes once, and no new ship is told to serve it |
| `move` | The same, with ships from the job that is furthest below the usual hour. Others can buy outside what it gave | The same − what the ships earned there |
| `stop` | A job lost credits even without its lost ships, and others can buy outside what it gave | Its loss − what nobody else would pay for the goods it took |
| `stop`, `buy` | Goods that we make bring less than their parts and fees, wherever our own ways carry them. Where another job needs them, they cost less to buy | The difference |
| `make` | We bought what a way of our own gives for less | The difference |
| `sell` `collect` `free` | Stuck goods, a late claim, credits in an order that does not fill | What it brings after the costs of the way, once |

- A job that serves is never told to stop or to give up ships: `build`, `defend`, `serve`, `explore`, `support`.
- `adds` is for one turn. The amounts in `evidence` make it up. A lever that adds no more than `materiality` is left out.
- Ships needed = hours of the lever ÷ the hours that such a ship usually works. Idle ships go first, then the ships of a job that stops. The rest is a lever of its own, `with new ships`. It says what they cost and how soon that is back.
- Levers that want the same bid, offer, way, craft or ship name each other.
- A bid whose goods lack a price or a way is no lever. The page asks for what is missing if you sell such goods there, make them or have a way to get them, or if the wheel names the bid. The same holds for goods that you buy and could get yourself.

```mermaid
flowchart LR
  L["All levers"] --> T["Take one after the other,<br/>as much of each as is left:<br/>bids, offers, ways, ships, credits"] --> S["Add up"] --> M{"More than<br/>before?"}
  M -- yes --> K["Keep this plan"]
  S -- "try again, with another<br/>lever in front" --> T
```

The plan uses nothing twice, spends no more than the purse holds and buys no ship. It starts with what adds most in all, for each ship or for each credit. It is the best that was tried. No proof says that there is no better one.

## The fields

| In | Fields | Meaning |
|---|---|---|
| the top | `format` `entity` `source` `epoch` | Whose books |
| | `period` `turnMs` | `fromMs` to `toMs`, with what was known at `knownByMs`. The length of one turn |
| `trust` | `status` `share` `limit` | `sound` if the gaps are at most `limit`, else `unsure`, here and on every part. Parts of 10,000 |
| | `gaps` `moved` `credits` `goods` `unknown` | `share` = `gaps` ÷ all that `moved`. Credits and goods `found` and `missing`, never set against each other. `unknown`: gaps without a known worth |
| | `counted` `failing` | For `what`: what the `books` say, how much of it was `counted` near the end, from `firstMs` to `lastMs`. Rules of the books that do not hold |
| `result` | `revenue` `expenses` | What the period earned, and what that cost with all losses |
| | `costs` | Fees and tax already included in `expenses`, by `what` and `amount`. A row appears only for a separate expense posted this period. Charges included in a purchase stay in the cost of the goods. A later payment of tax settles the debt |
| | `netIncome` `before` `more` | `revenue` − `expenses` = `repeats` + `once`, what need not come again. As long a time `before` this one, `null` if it is not in the books, and the difference |
| | `cash` | `start` + `received` − `paid` + `unexplained` = `end`. Less `setAside` and `reserve` = `free` |
| | `assets` `liabilities` | What the faction owns at the end, at cost, and what it owes |
| | `equity` | `assets` − `liabilities`: `start` + `netIncome` + `contributions` + `unexplained` = `end`. `contributions`: what owners and members put in less what they took out |
| | `stock` | What all goods `cost`, what they would bring, how much of that has no buyer and is what it takes to have them again (`gets`), and the cost of those whose price is `unknown` |
| `went` | `credits` | `in`: from a `source` to a `job`. `out`: from a `job` to a `use`. With `item`, `amount` and the `count` of entries |
| | `goods` | The five largest, in units: `start` + `in` = `out` + `end`, and what went `between` two jobs, `from` and `to` |
| `jobs` | `usual` | Each `kind` of ship: `ships` at work, `hoursMs` of `ofMs`, `result`, `perHour` |
| a job | `id` `title` `parent` `aim` | A purpose of the policy. `shared`: costs without a job, and goods from before the period |
| | `ships` `pilots` `hoursMs` | Who worked, and how long |
| | `once` | What of `received` comes only once: gifts and rewards |
| | `received` `spent` `lost` | With `what` in `receivedFor`, `spentOn`, `lostBy`, and the `units` in `lostGoods`. The cost of a ship that was sold comes off `spent` |
| | `gave` `took` `kept` | Goods to and from other jobs, each with `units`, how many the taker still `held`, `cost`, `price` and `source` |
| | `books` `result` | Without and with the hand-overs |
| | `perHour` `usual` `above` | A ship hour here, the usual one, and the difference over all hours |
| | `plan` | For each `measure` the `plan` and the `actual`. `more` = `quantity` + `price`: what more or fewer units did, and what more or less for each did. The units are the one `units:` of the plan, else its `hours`, else its one `metric:`. Without them both are `null` |
| | `goals` | For each `metric` the `goal`, what was `reached`, and what `each` cost. A job that builds counts what it built as cost. `reached` is `null` if nobody recorded it |
| | `trip` | The average trip: how many (`count`), and its `steps` in the order of time, each with `place`, `what`, `as`, `afterMs` since the start, the `amount` of all trips and of `each` |
| | `trips` | `id`, `ship` and the same amounts for each trip. With `--rows all` also its `parts`, one for each step. `apart` |
| | `whole` | The job with all `jobs` below it |
| | `verdict` `reason` | `earns`: `above-usual`, `below-usual`, `no-ships`. `serves`: `as-planned`, `goal-missed`, `no-record`, `no-plan`. `costs`: `more-than-it-earns`. `unfinished`: `still-running`. `quiet`: `nothing-yet` |
| `crafts` | `recipe` `item` `place` `job` `count` | What was made where, for whom, how often |
| | `parts` `fees` `cost` `brings` `from` | What went in, what `parts` and product would bring, and the sources of these prices |
| | `adds` `raises` `saves` `loses` | `brings` − parts − `fees`. The same as a ratio in parts of 10,000. What buying would have cost more. `true` at a loss |
| | `best` | The same if our own ways carry the goods to where they bring most: `amount` = `sales` − `chain`, the costs of the way. `short`: units that nobody takes |
| `stock` | `units` `setAside` `underWay` `unpriced` | On the shelf, of them promised, on the way or with a carrier, and of unknown cost |
| | `gets` `brings` `from` | What it takes to get them again, what they would bring, and the sources of that price |
| | `stillMs` `lastsMs` `usedBy` | Since the last move. How long they last if as much leaves the place as in this period, losses apart. Who takes most |
| | `runsOut` | Goods that will be missed first: `units` there, how many at the `start`, how many to `keep`, and when the shelf is empty (`emptyMs`) |
| `stuck` | `ships` `goods` | Idle ships with `names`, and goods that nobody uses, with the places `at` which they sell best and the sources of these prices, `from` |
| | `orders` `claims` `unfinished` `unresolved` | `lot` `kind` `party` `amount`, its age (`ageMs`), since the last word (`quietMs`), when it is due (`dueMs`) |
| `levers` | `kind` `name` `says` `units` | What to do, in one sentence |
| | `adds` `per` `once` `perHour` `ends` | For each `turn` or `once`. What new ships cost once. When it ends |
| | `needs` `after` `shares` `evidence` | Credits that go out first, also for goods that a moved ship no longer brings. Ships that are `idle`, taken `from` a job or left to `buy`. Levers that come first. The `lever` that wants the same |
| | `plan` | Each `lever` taken, with its `units` `of` all, what they add together, and the `netIncome` that this period would have had |
| `wheel` | `turns` `loops` `target` `lots` | The last eight turns of [`gaiap-wheel/1`](formats.md#gaiap-wheel1) |
| `ask` | `says` `worth` `sinceMs` `whom` | What to find out, the largest amount first |
| `checks` | `says` `left` `right` | Sums that must be equal. If one is not, there is an error and no page |
| a list | `rows` `rest` | The 25 that weigh most. `rest` sums the others: their `count` and their amounts. `null` if all are shown |

## More pages

| Page | Shows |
|---|---|
| Plates, week [1](../examples/manager/plates/week-1.txt) [2](../examples/manager/plates/week-2.txt) [3](../examples/manager/plates/week-3.txt) [4](../examples/manager/plates/week-4.txt) | The faction grows until Vega wants no more plates |
| [312 ships in eight jobs](../examples/manager/faction/report.txt), [data](../examples/manager/faction/report.json), [script](../examples/manager/faction.py) | A faction of real size. One job loses more than the others can bear |
| [Ten days of Lantern](../examples/manager/lantern/report.txt) | Tea, water, loans, a raid and lost answers |
| [A pilot with one ship](../examples/manager/pilot/report.txt) | A short page |
