# Statement: what was there, what changed, what is still open

**One period, one cutoff, one document.** `gaiap close` reads a journal and a policy and prints everything that section [600](../STANDARD.md#600--what-to-publish) of the standard asks for. Every number names the entries behind it. Whoever has the same two files gets the same bytes.

```mermaid
flowchart LR
  J["journal"] --> C{{"gaiap close"}}
  P["policy"] --> C
  C --> A["<b>what is there</b><br/>position, resources, open"]
  C --> B["<b>what changed</b><br/>performance, cash, equity"]
  C --> O["<b>what came of it</b><br/>purposes, places, parties"]
  C --> D["<b>what could be wrong</b><br/>notes, doubts, verdicts"]
  C --> K["<b>checks</b><br/>both sides of every sum"]
```

```sh
gaiap close journal.ndjson policy.json > week-2.json
gaiap close journal.ndjson policy.json --prior week-1.json > week-2.json
gaiap close --compare week-1.json week-2.json
gaiap close --check week-2.json
```

| A leader asks | Look at |
|---|---|
| Is this final? What could still change the answer? | `status`, `reasons` and `doubts`. [Status](#status) |
| What do we have, and what do we owe? | `position`. [Position](#position) |
| Did we earn? Would we without luck, and without our friends? | `result` and the first `verdicts`. [Performance](#performance) |
| Where did the money come from, and where did it go? | `cash`, `liquidity` and `funds`. [Cash](#cash) |
| Which order, station or customer brings it in? | `purposes`, `places` and `parties`. [Cuts](#purposes-places-and-parties) |
| What is on the shelves, and is it worth what it cost? | `resources`, `values` and `jobs`. [Goods](#goods) |
| Who owes us, since when, and will it come? | `open` and `ageing`. [Open contracts](#open-contracts) |
| Did friends pay a fair price? Would a debt to us hold if they left? | `friends`, `trust`, `dear` and `favors`. [Friends](#friends-and-strangers) |
| What was not counted? | `counts`. [Counts](#counts) |
| What do we not know, and what did the policy leave open? | `notes` and `lists`. [Notes](#notes-and-lists) |
| What changed since last week, and why? | `--compare`. [Two weeks](#compare-two-statements) |
| Would an outsider see the same? | `public`. [Public totals](#public-totals) |
| May I trust these numbers? | `checks`, and `--check`. [Checks](#checks) |

The page counts in credits, the files in hundredths: 152 cr is `"15200"`. All fields are listed in [formats](formats.md#gaiap-statement1) and in the [schema](../schema/statement-v1.schema.json). The stories are in [examples/close](../examples/close), and every number that a table of this page takes from one of them is checked against the program.

## One week at a station

Aurora opens the week with 100 cr and 10 water that cost 10 cr each. Four guests pay 13 cr each and drink one water each. The story is [station](../examples/close/station).

| What | Where | cr |
|---|---|---:|
| Cash, first and last day | `position/cash/opening` | 100 |
| | `position/cash/closing` | 152 |
| Water, at what it cost | `position/stock/opening` | 100 |
| | `position/stock/closing` | 60 |
| Paid by the guests: 4 × 13 | `performance/services/amount` | 52 |
| Water they drank: 4 × 10 | `performance/supplies/amount` | 40 |
| Result: 52 − 40 | `result/net` | 12 |
| Net assets: 200 + 12 | `equity/opening/amount` | 200 |
| | `equity/closing/amount` | 212 |

| What | Where | Number |
|---|---|---:|
| Water: 10 − 4 = 6, and a count agrees | `resources/water\|aurora/opening` | 10 |
| | `resources/water\|aurora/out/used` | 4 |
| | `resources/water\|aurora/closing` | 6 |
| | `resources/water\|aurora/counted` | 6 |
| The goal was four guests | `outcomes/guest-water\|guests/achieved` | 4 |
| | `outcomes/guest-water\|guests/state` | `reached` |
| All gaps together change no answer | `status` | `closed` |

## How the parts hold together

Nothing in a statement stands alone. Each arrow is a [check](#checks) that the program makes before it prints, with both sides shown.

```mermaid
flowchart TD
  J["journal"] -- "every-move-counted-once" --> T["trial"]
  T -- "lines-equal-trial" --> L["position"]
  T -- "lines-equal-trial" --> P["performance"]
  L -- "assets-equal-claims" --> E["equity"]
  P -- "result-explains-net-assets" --> E
  C["cash"] -- "cash-flow-explains-cash" --> L
  R["resources"] -- "stock-cost-equals-line" --> L
  O["open"] -- "contracts-equal-lines" --> L
  K["counts"] -- "counts-face-the-books" --> R
  K -- "counts-face-the-books" --> L
  U["purposes<br/>places<br/>parties"] -- "cuts-sum-to-result" --> P
  D["doubts"] -- "doubts-explain-verdicts" --> V["verdicts"]
  L -- "verdicts-match-statement" --> V
  P -- "verdicts-match-statement" --> V
```

| Every row has | Meaning |
|---|---|
| `count` `entries` | How many journal entries stand behind it, and the ids of those that moved most. `--refs` says how many are listed |
| `basis` | How much of the amount was `observed`, `agreed`, `allocated`, `estimated`, `asserted` or `unexplained`. The six add up to the amount |
| `evidenced` | How much of it comes from entries with a record. The id of another entry is no record |
| `detail` | The same amount by account, place, item, lot, purpose, actor and party. If `--rows` cuts the list, its last row says in `merged` how many it stands for |
| `prior` | The period before: `then` is what its own report could know, `now` is what is known today. `null` if the policy names no prior period |

## Position

`position` has a row for each line with `opening` and `closing`. What is taken off a line stands beside it: `gross` − `contra` = `closing`.

| `line` | What it holds | Taken off |
|---|---|---|
| `cash` | Free money in every purse | |
| `restricted` | Money that is yours and may be used for one thing only, such as escrow | |
| `receivables` | What customers and others owe | What will probably not come |
| `advances` | Paid before the goods or the work came | |
| `loans` | Money lent | |
| `stock` | Goods at cost, by item, place and lot. Goods on the way and with others too | What bids no longer cover |
| `work-in-progress` | What went into jobs, trips and sites that are not finished | |
| `plant` | Ships, machines and facilities, also those that are being built | Wear |
| `rights` | Licences and cover paid for ahead | |
| `payables` | What the group owes for goods and work | |
| `deposits` | Money that others left with the group. It goes back | |
| `unearned` | Paid by customers before they got anything | |
| `tax-due` | Owed to an authority | |
| `borrowings` `interest-due` | Owed to lenders | |
| `distributions-due` | Promised to owners and not paid | |
| `provisions` | A loss that is likely, set aside | |
| `opening` | What the books began with | |
| `contributed` `distributed` | Put in by owners, given to owners | |
| `unidentified` | Money and goods that nobody can explain yet, both ways | |
| `result` | All that was ever earned, less all that was used | |

`within` splits two of the lines:

| Line | `part` | Meaning |
|---|---|---|
| `stock` | `supply` | For use, by the policy |
| | `sale` | For sale, by the policy |
| | `undesignated` | The policy does not say. The tests treat it as for sale |
| | `with-others` | It lies with somebody else |
| `plant` | `in-service` `under-construction` | Ready, or not ready yet |
| | `wear` | Taken off both |

## Performance

`performance` has a row for each line with an amount in the period or the one before. Revenue and cost are both positive numbers; `element` says which one a line is.

| `line` | What it is | `group` | Without history |
|---|---|---|---|
| `sales` | Goods sold, less those that came back | `revenue` | repeats |
| `services` | Fares, missions, water for guests, carrying for others | `revenue` | repeats |
| `support` | Help from outside that creates no debt | `support` | once |
| `grants` | Money for a stated aim | `support` | once |
| `cost-of-sales` | What the sold goods cost | `cost-of-sales` | repeats |
| `fuel` `supplies` `upkeep` | Goods used up in the work | `operating-cost` | repeats |
| `labor` | Pay for work, also in kind | `operating-cost` | repeats |
| `fees` | Exchange, dock and service fees | `operating-cost` | repeats |
| `freight` `insurance` | Carried by others, covered by others | `operating-cost` | repeats |
| `depreciation` | Wear of ships, machines and facilities | `operating-cost` | repeats |
| `idle-capacity` `waste` | Paid for and not used, spoiled in the work | `operating-cost` | repeats |
| `uncollectible` | Claims that will probably not be paid | `operating-cost` | repeats |
| `aid-given` `other-costs` | Help for outsiders, and what fits no other line | `operating-cost` | repeats |
| `penalties` | Fines | `operating-cost` | once |
| `impairment` | Assets that no longer bring back what they cost | `impairment` | once |
| `casualties` | Lost to raids, accidents and theft | `loss` | once |
| `shrinkage` | Goods that a count did not find, once that is accepted as a loss | `loss` | once |
| `recoveries` | Paid back by insurers and others for such losses | `recovery` | once |
| `disposal-gains` | A ship or facility sold above what it stood at | `windfall` | once |
| `finance-income` `finance-cost` | Interest earned and paid | `finance` | repeats |
| `tax` | Tax of the period | `tax` | repeats |

| Field of a line | Meaning |
|---|---|
| `related` `unknown` | How much of it was with friends, and with parties that the policy does not list |
| `repeats` `repeatsBy` | Can it be expected again? Decided by its own `history`, by all the odd costs `together`, or by the `chart` (last column above) |
| `before` | The same line in the three periods before, oldest first. `null` if the journal does not reach back that far |

**Does it repeat?** The three periods before are as long as this one, and at least a week each. A line repeats if two of them had an amount with the same sign that was at least a tenth of this one. The story is [habits](../examples/close/habits), one week with four odd amounts:

| Line | Three weeks before | This week | Repeats? |
|---|---|---:|---|
| `casualties` | 40, 0, 35 | 55 | yes: 40 and 35 are more than 5.50 |
| `recoveries` | 0, 0, 30 | 25 | no: only one week |
| `support` | 0.01, 0.01, 0 | 100 | no: far below 10 |
| `grants` | 10, 10, 0 | 100 | yes: both are a tenth |

Costs that never fall on the same line twice hide a habit. So all cost lines that do not repeat alone are added up, also those with nothing this week, and tested as one. The sum and its lines are in `result.together`.

| `result` | Meaning |
|---|---|
| `repeatable` + `once` = `net` | The result, split by the test above |
| `withoutFriends` | The result without any deal with friends, and without what their cheap goods saved. `null` if nobody knows the price |
| `friends` | The three parts that were taken out. `deals`: what the deals brought. `stays`: what the goods had lost before a friend bought them. `favors`: what cheap goods of friends saved |
| `groups` | The result by the ten groups of the table above. Costs are negative here |
| `paidBy` | Revenue by who paid it: `self`, `member`, `related`, `independent`, `autonomous`, `authority`, `unknown` |
| `together` | The odd costs, tested as one |

## Cash

The other end of each move decides the activity. Nobody has to label a payment.

```mermaid
flowchart LR
  subgraph own["cash of the group"]
    F["cash"] <-->|"in no activity"| R["restricted"]
  end
  own <-->|"operating"| O["sales, services, costs, stock,<br/>jobs, claims, bills, tax"]
  own <-->|"investing"| I["loans, plant, rights,<br/>disposal-gains"]
  own <-->|"financing"| N["borrowings, deposits, interest-due,<br/>contributed, distributed"]
  own <-->|"unidentified"| U["nobody can say"]
  own <-->|"brought-in"| B["books of a newcomer"]
```

| Section | One row for each | Fields |
|---|---|---|
| `cash` | Activity and line at the other end | `in` and `out` gross, `amount` = `in` − `out` |
| `liquidity` | One object | `opening` + `operating` + `investing` + `financing` + `unidentified` + `brought-in` = `closing` = `free` + `restricted`. `lowest` is the least free cash of the period and the moment of it |
| `funds` | Restricted fund: `fund`, `place`, `lot`, `party` | `opening` + `received` − `paid` + `moved` = `closing`, with its `lowest` and its last count |

Money between two own purses is no flow of the group, and a flow without cash is none either: goods for goods stand only in performance.

The story is [purchase-and-sale](../examples/close/purchase-and-sale): ten meals bought for 100 cr, four sold for 60 cr with a fee of 2 cr.

| What | Where | cr |
|---|---|---:|
| Sold | `performance/sales/amount` | 60 |
| Four meals at 10 | `performance/cost-of-sales/amount` | 40 |
| Fee | `performance/fees/amount` | 2 |
| Result | `result/net` | 18 |
| Paid for the ten | `cash/operating\|stock/amount` | −100 |
| Free cash moved by 60 − 100 − 2 | `liquidity/operating` | −42 |
| Six meals are left | `position/stock/closing` | 60 |

Who earns in a chain of deals depends on who reports. The story is [freight](../examples/close/freight): a mine sells ore that cost 60 cr for 90 cr, and a carrier takes 8 cr to bring it.

```mermaid
flowchart LR
  Q["producer<br/>90 − 60 − 8 = <b>22</b>"] -- "ore, 90" --> B["buyer<br/>stock <b>90</b>, result 0"]
  K["carrier<br/><b>8</b>"] -- "trip, 8" --> Q
  subgraph one["the same three as one group"]
    G["nothing sold, nothing earned<br/>ore 60 + trip 8 = stock <b>68</b>"]
  end
```

## Net assets

`equity` is a walk from the opening to the closing. Each step has a cause.

| `line` | Meaning |
|---|---|
| `opening` | As the prior report had it, if there is one that ends where this one begins |
| `corrections` | What is known now about the time before, and was not known then. `null` without such a report |
| `change-of-rules` | Effect of a new rule on the time before (entries of the kind `method`). `null` without such a report |
| `brought-in` | Assets and debts of a pilot or station that joined |
| `contributed` `distributed` | From owners and to owners |
| `result` | `result/net` |
| `unidentified` | What nobody could explain, both ways added up here and shown gross in the notes |
| `closing` | Assets less liabilities |

| Section | One row for each | Fields |
|---|---|---|
| `instruments` | Unit such as `share:class-a`, and lot | `opening` + `issued` − `retired` + `other` = `closing`, the sum of its `holders`. Moves between holders are `transferred` |
| `outsiders` | One object | `amount` = `netAssets` × `held` ÷ `shares`: what belongs to holders that are no members. 0 without shares, `null` if the register does not say |

## Goods

`resources` has a row for each item and place. Units and cost roll forward side by side, and over all places nothing but real arrivals and departures is left.

```mermaid
flowchart LR
  O["opening"] --> H
  subgraph in["in"]
    I1["bought, mined, made,<br/>salvaged, looted, given,<br/>found, opening"]
  end
  subgraph out["out"]
    U1["sold, used, spent,<br/>lost, given, missing"]
  end
  in --> H["held here"]
  H --> out
  H <-->|"moved: 0 over all places"| P["other own places"]
  H --> C["closing<br/>= free + reserved + transit<br/>+ job + service + away"]
```

| Field | Meaning |
|---|---|
| `in` | `bought`, `mined`, `made`, `salvaged`, `looted`, `given` (a gift), `found` (more than the books knew), `opening` (books of a newcomer) |
| `out` | `sold`, `used` (used up in the work), `spent` (went into a product), `lost`, `given`, `missing` (less than the books knew) |
| `states` | Where the closing stands: `free`, `reserved` for something, in `transit`, in a `job`, in `service`, `away` with others |
| `counted` `countedMs` `difference` | The last count of the free goods, and what it found: count less books at that moment |
| `lowest` | The least that was free in the period, and when. A shortage in the middle of a week shows here and in no closing |
| `cost` | What the goods stand at in the books |
| `value` | The same walk in money: `opening` + `added` − `released` + `moved` = `closing` |
| `earned` `released` | What the item earned, and what it cost to earn it |
| `unpriced` `unpricedOut` | Units here, and units that left, whose cost nobody knows. Their cost is missing in `cost`, not zero |
| `aside` | Units without a cost of their own that are reserved, on the way or with others, and their share of the cost |
| `use` | `supply`, `sale` or `null`, from the policy |

Goods set aside keep their cost in the pool of their place. The story is a tank of ore of which a part waits for a job:

| At Foundry | Units | cr |
|---|---:|---:|
| In the pool | 40 | 100 |
| Reserved for the job: 28 of 40 | 28 | 70 |

`custody` holds goods of others by item, place, lot and owner: `opening` + `received` − `returned` = `closing`. They are no asset of the group and in none of the sums above.

### What would the goods bring?

`values` compares goods with offers that others made, near enough to the end. Nothing here is booked. A write-down that nobody made is a [doubt](#doubts).

```mermaid
flowchart TD
  G["goods at the end"] --> U{"what for,<br/>by the policy?"}
  U -- "for sale, or not said" --> P["one pool for each item and place,<br/>and one for each lot with a cost of its own"]
  U -- "for use" --> S["compared with the use<br/>of three periods"]
  P --> T["the pool with the highest cost<br/>takes the best bids first"]
  T --> E["covered: brings less than it cost?<br/><b>impairment</b>"]
  T --> N["nobody bids for the rest:<br/><b>untested</b>"]
  S --> N
```

| Field of an item | Meaning |
|---|---|
| `units` `free` `cost` | Held in all places, how many of them are free, and what they cost |
| `reachable` `proceeds` `unmatched` | What all bids together would take of the free units, what is left of the price after fee and tax, and the units that nobody wants |
| `forSale` `forSaleCost` | Goods for sale, and goods for which the policy says nothing |
| `offered` `offeredCost` | Ships and facilities that the policy offers for sale |
| `pools` | One row for each pool in the order of the test, see below |
| `forUse` `forUseCost` `supply` | Goods for use. `supply` has a row for each scope of the policy: `used` in three periods, `untested` beyond that, and `making` and `makingUntested` for open jobs that make more of it |
| `covered` `charges` `travels` `brings` | Sums of the pools: units that found a bid, fee and tax on them, units that would have to travel to it, and what is left of the price |
| `untested` `untestedCost` | Units without a bid or a use, and their cost |
| `impairment` | Cost of the covered units less what they bring, less what was written off before. `null` if nothing is covered |
| `atMost` | `true` if a sale could bring less: no rate is known for the place, or the way there costs something |
| `bids` | Offers to buy, best first by `net` (`price` less the rate of the place), with their `depth` and how much of it was `used`. `stale` ones are never used |
| `asks` | Offers to sell |

| Field of a pool or job | Meaning |
|---|---|
| `written` | Written off before. The same low bid takes nothing twice |
| `pastAmount` | The part that waited past its limit. It is doubted for that already |

`rates` shows how fee and tax are known: at each place with a bid, `fee` and `tax` of the last own sale there, on what it `sold` for.

The story is [bid-less-fee](../examples/close/bid-less-fee). Ten plates cost 80 cr. Somebody bids 8.20 cr for each, and the last sale at that place cost 5 %.

| What | Where | cr |
|---|---|---:|
| Fee on a sale of 10 | `rates/aurora/fee` | 0.50 |
| Fee on 82 | `values/plate/charges` | 4.10 |
| A sale would bring | `values/plate/brings` | 77.90 |
| Less than they cost by | `values/plate/impairment` | 2.10 |

### What would an open job bring?

`jobs` has a row for each lot with work in progress. A job may have to be written down although nothing is finished.

| Field | Meaning |
|---|---|
| `cost` | What went in so far |
| `aside` `toPay` | Goods set aside for it, and bills that are agreed and not yet paid |
| `products` | What will come out, with the bids that the shelf leaves for it. If it is for use: the use of three periods that the shelf leaves |
| `worth` | What the products would bring |
| `impairment` | The part of the loss that belongs to what already went in |
| `untestedCost` | The part of the cost that no bid and no use covers. `null` if nobody said what the job makes |

The story is [open-work](../examples/close/open-work). The job needs 5 cr more and will bring 60 cr:

| What | Where | cr |
|---|---|---:|
| Went in | `jobs/job-1/cost` | 70 |
| Still to pay | `jobs/job-1/toPay` | 5 |
| The ten plates would bring | `jobs/job-1/worth` | 60 |
| 70 + 5 − 60 | `jobs/job-1/impairment` | 15 |

## Purposes, places and parties

Three cuts of the same result. In each of them the rows without a parent add up to `result/net`. The row with the `id` `null` is what nobody assigned.

| Field | In | Meaning |
|---|---|---|
| `revenue` − `cost` = `net` | all | With everything below it. `lines` has the same by line |
| `direct` | all | Only what names this row itself |
| `listed` | all | `false` if the policy does not know the name |
| `friendly` | purposes, places | What friends paid above the independent price. `null` if nobody knows how much |
| `parent` `level` `aim` `title` `officer` `authority` `ceiling` `standing` | purposes | From the policy, as in force at the end. `standing` is `active`, `paused` or `closed` |
| `inherited` | purposes | What came from losses that name no purpose, see [below](#whose-loss-whose-work). It is part of `lines` and `net`. The row `null` holds the opposite |
| `elsewhere` | purposes | Losses of its goods that name another purpose. They are not in `net`, and lower the `low` of its verdict |
| `committed` | purposes | Promised to pay and not yet paid |
| `span` | purposes | `start`: judged by everything since the first entry, for orders and projects. `period`: judged by the period |
| `toDate` `active` | purposes | The same sums since the first entry, and whether anything happened in the period |
| `case` | purposes | The numbers behind [its answer](#did-it-pay). `null` if its aim is not `earn` |
| `holds` `directHolds` | places | Assets at the end, less what is taken off |
| `average` `directAverage` | places | Assets on average over the period. `net` ÷ `average` is what a place earns on what it ties up |
| `owedToUs` `owedByUs` | parties | Claims and debts, never netted |
| `gained` `lost` `above` `tied` | parties | See [friends](#friends-and-strangers) |

### Did it pay?

A purpose with the aim `earn` is asked the same questions three times: with the numbers of the books, at the worst and at the best that the open items allow. Only if all three give one word, the answer is `firm`.

```mermaid
%%{init: {"flowchart": {"rankSpacing": 28, "nodeSpacing": 24}}}%%
flowchart TD
  P(["A purpose that is to earn,<br/>with all that is below it"]) --> H{{"happened?"}}
  H -- no --> Q["quiet"]
  H -- yes --> F{{"feeds: nothing sold, no goal,<br/>and all its cost went on?"}}
  F -- yes ---> E["feeds"]
  F -- no --> S{{"sales above 0, and<br/>net at least 0?"}}
  S -- yes --> Y["yes"]
  S -- no --> R{{"runs, and could what it holds<br/>close the gap?"}}
  R -- yes --> U["unfinished"]
  R -- no --> C{{"cost, worked,<br/>or net below 0?"}}
  C -- yes --> N["no"]
  C -- no --> J["quiet"]
```

`yes` is what the standard calls `pays`, and `no` is `costs`. The numbers stand in `purposes[].case`:

| Field | Meaning |
|---|---|
| `happened` | Something was used, sold, lost, reached or worked for it in the period |
| `runs` `endsMs` | An order or project runs for 30 days from its first entry, or until somebody closes it. The others have no end and are never `unfinished` |
| `sales` | Goods, services, interest, ships, rights, and gains on goods that went to and fro. Support, grants and recoveries are no sales |
| `goodsSales` `goodsCost` | The part that was goods or ships, and what these had cost |
| `returnGains` | The part that was gained on goods, ships or rights that went to and fro with one party |
| `rightsSales` | The part that somebody paid for a right. One that goes back to its giver is a return |
| `cost` `worked` | What it used in credits. Whether it used hours, or goods that nobody priced |
| `feeds` | It has no goal, and goods of it went to another purpose. Goods that came back feed nobody |
| `holds` | What it can still sell, by cost |
| `fromFriends` | The part of `sales` that friends paid above the independent price |

`net` and these sums are those of the `span`. The story is [does-it-pay](../examples/close/does-it-pay):

| What happened | Where | Answer |
|---|---|---|
| A patron gives 39 cr, and nobody buys | `patron-alone/verdicts/pays:purpose:shop/answer` | `quiet` |
| The shop also pays 30 cr of rent | `patron-and-rent/verdicts/pays:purpose:shop/answer` | `no` |
| One guest pays 1 cr | `patron-and-a-guest/verdicts/pays:purpose:shop/answer` | `yes` |
| Nobody can show that guest. At worst there was none | `guest-without-a-record/verdicts/pays:purpose:shop/firm` | `false` |
| An order is 15 cr short. It holds crates for 40 cr, and at the margin so far they bring 20 cr more | `order-that-holds-enough/verdicts/pays:purpose:order-1/answer` | `unfinished` |
| It holds crates for 20 cr, and they bring 10 cr more | `order-that-holds-too-little/verdicts/pays:purpose:order-1/answer` | `no` |
| It holds enough, but its 30 days are over | `order-after-its-month/verdicts/pays:purpose:order-1/answer` | `no` |
| One purpose bought water, and the shop sold it | `supply-for-the-shop/verdicts/pays:purpose:supply/answer` | `feeds` |

A sale can matter although it earns nothing. In [just-its-cost](../examples/close/just-its-cost) a patron gives 5 cr, and plates that cost 80 cr go for 76 cr. Nobody can show that sale. Without it the shop has more, but it sold nothing.

| What | Where | cr |
|---|---|---:|
| With the sale: 5 + 76 − 80 | `a-typed-sale/verdicts/pays:purpose:shop/low` | 1.00 |
| Without it | `a-typed-sale/verdicts/pays:purpose:shop/high` | 5.00 |
| Sales that may not be there | `a-typed-sale/doubts/asserted\|-\|-\|shop/shifts/pays:purpose:shop/fewer` | 76.00 |

### Whose loss, whose work?

A loss follows the goods, not the purpose that somebody typed. In [whose-loss](../examples/close/whose-loss) an order buys crates for 100 cr, writes 60 cr off, and sells them for 50 cr.

| What | Where | cr |
|---|---|---:|
| The write-off names no purpose: 50 − 40 − 60 | `written-off/purposes/order-1/net` | −50.00 |
| of which it took over from the goods | `written-off/purposes/order-1/inherited` | −60.00 |
| The write-off names another purpose: 50 − 40 | `under-the-watch/purposes/order-1/net` | 10.00 |
| The loss of its goods, shown beside it | `under-the-watch/purposes/order-1/elsewhere` | 60.00 |
| At worst it is a loss of this order | `under-the-watch/verdicts/pays:purpose:order-1/low` | −50.00 |
| It earned 10 cr with half of the crates. Nobody counted the others, which cost 50 cr | `never-counted/verdicts/pays:purpose:order-1/low` | −40.00 |
| They are there, but bids bring only 20 cr, and nobody wrote off the rest | `not-written-off/verdicts/pays:purpose:order-1/low` | −20.00 |

A cost that names no purpose may belong to the one that its pilot worked for. In [forgotten-purpose](../examples/close/forgotten-purpose) a shop earns 20 cr, and somebody burns fuel for 25 cr.

| Who burned it, and whose fuel was it? | Where | cr |
|---|---|---:|
| The pilot of the shop: at worst it was for the shop | `by-the-shops-pilot/verdicts/pays:purpose:shop/low` | −5.00 |
| Another pilot, and nobody's fuel | `by-another-pilot/verdicts/pays:purpose:shop/low` | 20.00 |
| Nobody burned it. The pilot of the shop counted the tank and found it empty | `counted-by-the-shops-pilot/verdicts/pays:purpose:shop/low` | 20.00 |
| Another pilot, and the shop had bought it | `bought-by-the-shop/verdicts/pays:purpose:shop/low` | −5.00 |
| Nobody knows who, from the ship of the shop's pilot | `from-the-pilots-ship/verdicts/pays:purpose:shop/low` | −5.00 |
| The pilot of an order, after its approval and before its first entry | `on-the-way-out/verdicts/pays:purpose:order-1/low` | −5.00 |
| The order was approved only after that | `approved-after-the-way-out/verdicts/pays:purpose:order-1/low` | 20.00 |

What came for nothing has no price in the books. At worst it costs what others ask, and the purpose that got it pays. In [lost-without-a-price](../examples/close/lost-without-a-price) a shop earns 20 cr and mines 10 units of water. Others ask 6 cr for one.

| What became of the water? | Where | cr |
|---|---|---:|
| 5 units are missing: 20 − 30 | `missing/verdicts/pays:purpose:shop/low` | −10.00 |
| Raiders took 5 units, and the entry names nobody | `raided/verdicts/pays:purpose:shop/low` | −10.00 |
| Nobody counted any of the 10: 20 − 60 | `never-counted/verdicts/pays:purpose:shop/low` | −40.00 |
| Somebody sold all of it for 50 cr and did not say for whom: 20 + 50 − 60 | `sold-for-nobody/verdicts/pays:purpose:shop/low` | 10.00 |
| At best that sale was for the shop: 20 + 50 | `sold-for-nobody/verdicts/pays:purpose:shop/high` | 70.00 |
| Another 10 units cost an order 40 cr. Of the 20 in the store 10 are missing. The shop loses its half of them | `two-suppliers/verdicts/pays:purpose:shop/low` | −10.00 |
| and the order its own | `two-suppliers/verdicts/pays:purpose:order-1/low` | −20.00 |
| The shop used 5 units, and 5 are missing. Others ask 6 cr for five units and 8 cr for more: 20 − 30 − 40 | `two-asks/verdicts/pays:purpose:shop/low` | −50.00 |

If nobody asks a price, `low` is `null`: nobody knows how much was lost.

### What was reached?

`outcomes` puts what was reached beside the goal, in units of the goal:

| `state` | Meaning |
|---|---|
| `reached` `short` | At least the goal, or less |
| `no-goal` | The policy names no number for it |
| `set-late` | The goal was set after the work began. It is no test |
| `unknown` | Nobody recorded how much was reached |

`claimed` is what somebody said without a record. It never counts as `achieved`.

| Field | Meaning |
|---|---|
| `achieved` `claimed` `cost` | In the period |
| `toDate` `claimedToDate` `costToDate` | Since the first entry of the purpose |
| `span` | Which of the two the goal is held against: `start` for orders and projects, else `period` |
| `missing` | How much is left to the goal |
| `setMs` `begunMs` | When the goal was set, and when the work began |

### Who worked?

| Section | One row for each | Fields |
|---|---|---|
| `members` | `member`: pilot of the policy | `paidIn` − `takenOut` = `net` in the period, `paidForWork`, `owed` to them, `holds` (assets at the places that the policy lists for them, else `null`), `gained` and `lost` against the independent price, the `purposes` they worked on |
| `effort` | Line that is neither money nor goods | Hours worked, model credits by receipt or by estimate, goals reached. `amount` in its own `unit`. Nothing here is turned into credits |
| `hours` | `pilot` | `working`, `travelling`, `waiting`, `idle` and `offline` add up to `recorded`. With `notRecorded` they fill the `span` |

## Friends and strangers

A friend may pay any price, and may leave. Four sections show what depends on that. A party that the policy does not list counts as one until somebody says who it is.

```mermaid
flowchart LR
  F(["friend or stranger"]) -- "bought or sold" --> A["<b>friends</b><br/>against the independent price"]
  F -- "owes, holds for us,<br/>paid shortly before the end" --> B["<b>trust</b><br/>what if they left?"]
  G(["pilot or owner"]) -- "paid in shortly<br/>before the end" --> B
  F -- "sold us a thing<br/>above that price" --> C["<b>dear</b><br/>where it stands now"]
  F -- "sold to us<br/>below that price" --> D["<b>favors</b><br/>what it saved, when used"]
```

| `friends`: one row for each kind, `way`, party, line, item, place and purpose | Meaning |
|---|---|
| `way` | `sold` to the party, `bought` from it, or `brought-in` by it for a share or as a gift |
| `paid` | The price of the deal, or the value at which goods were brought in. Fee and tax of a purchase are in it |
| `units` `priced` | How many, and for how many of them there is an independent offer |
| `elsewhere` | Units priced at another place. Then the independent price is at least that |
| `compared` `independent` | What was paid for the priced units, and what others offer for them |
| `gained` − `lost` | The difference, seen from the group |
| `above` | Sales only: what the friend paid more than others would. All of it if nobody else bids. On line `disposal-gains`: what it gave up on goods that it sold back for less |
| `cost` `stays` | Sales only: what the goods had cost, and how much of that is above the bids. That loss was there before the friend came, so it stays in the third answer |

The independent price of a sale is what the bids at that place would have paid, highest first. That of a purchase is what the asks would have cost, those of the same place first. Bids and asks count that were seen nearest to the deal and within the age limit.

| `trust`: one row for each related or unknown party, for each independent one that owes for what it took, and for whoever else paid in lately | Meaning |
|---|---|
| `owes` | What it owes and what it holds, by line. `came` is what arrived after the end and before the cutoff. `rest` adds up what is still open |
| `unpaid` | The part of the period's result that rests on such a claim. `fair` is the part of it that is not above the independent price. On line `uncollectible`: what it still owes for goods that it brought back, and that the group paid for. On line `disposal-gains`: what it gave up on them. `claimPlace` and `claimPurpose` say whose claim it is, if the goods came back to another one |
| `owesForSales` `paidForSales` | For an `independent` party, else `null`. What it still owes for goods, services, ships and rights that it took, and all that it ever paid for such by the cutoff, as far as a record shows it. If it owes more than it ever paid, all of that may never come, and stands in `owes`, `rest` and `unpaid` too |
| `paidIn` | Paid in as capital within the last 7 days, or within the idle limit if that is longer. Anybody could ask it back: a pilot who joined, an owner, a friend |
| `paidAbove` | What a related or unknown party paid or gave up beyond independent prices in the same days, whatever it is called: a price, support, a grant, insurance, a gain |
| `paidInMoney` `paidAboveMoney` | The part of both that lies in free cash at the end |

| `dear`: one row for each party and thing | Meaning |
|---|---|
| `above` | Paid for it above the independent price |
| `written` | Written off of the thing since |
| `open` | What could still be too much. 0 if the thing is for sale, because the bids test it already |

| `favors`: one row for each `way`, item, place and purpose | Meaning |
|---|---|
| `amount` | What a low price of a friend saved, counted when the goods were sold, used, lost or given away |
| `unpriced` | Units for which nobody else asks. Then `withoutFriends` is `null` |
| `toFriend` | The goods went back to a friend. That is no gain |

The story is [friends](../examples/close/friends):

| What | Where | cr |
|---|---|---:|
| Water sold to a related party | `friends/related\|lantern-works/paid` | 20 |
| Nobody else bids for it | `friends/related\|lantern-works/above` | 20 |
| Result | `result/net` | 12 |
| Result without that party | `result/withoutFriends` | −2 |

A friend can also hide a loss. In the story [old-stock](../examples/close/old-stock) ten plates cost 80 cr, and bids would bring 1 cr for each:

| What | Where | cr |
|---|---|---:|
| A friend pays | `plates/friends/related\|pilot-5\|sales\|plate/paid` | 80 |
| Result | `plates/result/net` | 0 |
| What the plates had lost before | `plates/result/friends/stays` | 70 |
| Result without the friend | `plates/result/withoutFriends` | −70 |

A friend can also sell goods back for less than it paid. In the story [sold-back](../examples/close/sold-back) a shop loses 20 cr on water. A friend buys ten crates from it for 100 cr and sells them back for 60 cr:

| What | Where | cr |
|---|---|---:|
| Result of the shop: 40 − 20 | `a-friend/verdicts/pays:purpose:shop/value` | 20 |
| What the friend gave up | `a-friend/friends/related\|pilot-5\|disposal-gains\|crate/above` | 40 |
| At worst there is no gain | `a-friend/verdicts/pays:purpose:shop/low` | −20 |
| and the friend asks its money back: 1,130 − 40 | `a-friend/verdicts/solvent/low` | 1,090 |
| If somebody independent did the same, the gain is real | `somebody-independent/verdicts/pays:purpose:shop/low` | 20 |

Money that came an hour before the end may leave an hour after it. In the story [one-night](../examples/close/one-night) the group has 100 cr and owes 300 cr:

| What | Where | cr |
|---|---|---:|
| Pilot 7 joins on the last evening and pays in | `joins/trust/pilot-7/paidIn` | 500 |
| Assets less debts | `joins/verdicts/solvent/value` | 300 |
| The same if the pilot leaves again | `joins/verdicts/solvent/low` | −200 |
| A friend pays as much and calls it insurance | `insurance/trust/pilot-5/paidAbove` | 500 |
| The same if the friend asks it back | `insurance/verdicts/solvent/low` | −200 |

An outsider may never pay either. In the story [owes-more-than-it-paid](../examples/close/owes-more-than-it-paid) Vega takes plates that cost 80 cr and owes 500 cr for them:

| What | Where | cr |
|---|---|---:|
| Result of the shop: 500 − 80 | `never-paid/verdicts/pays:purpose:shop/value` | 420 |
| Vega never paid for anything. At worst nothing comes: 420 − 500 | `never-paid/verdicts/pays:purpose:shop/low` | −80 |
| It once paid 5 cr. That says little about 500 cr | `paid-a-little-before/verdicts/pays:purpose:shop/low` | −80 |
| Somebody only says that it paid 600 cr | `only-typed/verdicts/pays:purpose:shop/low` | −80 |
| It once paid 300 cr and then 200 cr, as much as it owes now | `paid-as-much/verdicts/pays:purpose:shop/low` | 420 |
| It pays an hour after the end, before the cutoff | `pays-in-time/verdicts/pays:purpose:shop/low` | 420 |
| It pays 200 cr at once and owes 300 cr: 420 − 300 | `pays-two-fifths/verdicts/pays:purpose:shop/low` | 120 |

## Open contracts

`open` lists what is not finished at the end, each contract by itself. `ageing` adds them up by age. A debt is never taken off a claim, also with the same party.

| `kind` | What it is | Doubted when it waits too long |
|---|---|---|
| `owed-to-us` | Claims, advances, loans | yes |
| `allowance` | What will probably not come of them | |
| `tied-up` | Escrow, jobs and sites, goods reserved, on the way or with others | yes |
| `work` | Jobs, trips, bids and offers that are not finished | yes |
| `claimed` | Asked for, for example from an insurer, and not agreed | yes |
| `found` `missing` | Money and goods that nobody can explain, each way by itself | yes |
| `owed-by-us` | Bills, deposits, prepaid work, tax, loans, dividends | |
| `promised-to-pay` `promised-to-deliver` | Agreed, and neither side has done anything | |
| `exposed` | The most that a contract could still cost | |
| `held-for-others` | Goods of others | |
| `pledged` | A thing behind a debt or a claim. It is no claim itself and has no age | |

```mermaid
flowchart LR
  A["booked<br/><code>sinceMs</code>"] --> B{"is there a record<br/>from outside?"}
  B -- "no" --> R["the age runs<br/>from the booking"]
  B -- "yes, the last one<br/><code>evidenceMs</code>" --> D{"was a date<br/>agreed?"}
  D -- "no" --> E["from the record"]
  D -- "yes<br/><code>dueMs</code>" --> M["from the date, but at most<br/>30 days after the record"]
```

| Field | Meaning |
|---|---|
| `sinceMs` `ageMs` | When it was booked, and how long ago that is |
| `evidenceMs` `dueMs` | The last record from outside, and the agreed date |
| `runsFromMs` `idleMs` | Where the diagram ends, and how long ago that is |
| `past` `pastAmount` | It waited longer than the idle limit, 7 days or what the policy says, and how much of it. What came by the cutoff is not in it |
| `came` | What was paid, came back or was finished after the end and by the cutoff |
| `renewed` | The part of a new loan that only replaces an old one of the same party. It keeps the age of the old one |
| `cost` `pastCost` | The share of the cost of goods that are set aside without a cost of their own |
| `wrongSide` | A claim that became a debt, or the other way round |
| `ages` | In `ageing`: the amounts by age, `day`, `three-days`, `week`, `month`, `older`. `contracts` is how many there are |

The story is [rise-and-fall](../examples/close/rise-and-fall). One wallet shows 100 cr too much, a day later 100 cr too little. The sum is zero, and nothing is explained:

| What | Where | cr |
|---|---|---:|
| Net change | `equity/unidentified/amount` | 0 |
| Came in | `open/found/amount` | 100 |
| Went out | `open/missing/amount` | 100 |

## Counts

`counts` puts the last count beside the books, wherever the thing is. What nobody saw with a record may be gone.

| `kept` | What stands there | How it is counted |
|---|---|---|
| `free` | A purse, a shelf, a hold | By amount |
| `set-aside` | Money in an order. Goods that wait for a job, are on offer, travel, or lie with others | By amount, for each lot |
| `in-service` | Ships and machines | One by one |
| `in-work` | A job, or a building site | As one thing, by its lot |
| `right` | A berth, a permit, a pass | As one thing, by its lot and without a place |

```mermaid
stateDiagram-v2
  [*] --> missing: nobody counted
  [*] --> late: known only after the cutoff
  [*] --> counted: known in time, with a record
  counted --> open: another number than the books, and nobody booked it
  counted --> stale: farther from the end than the fresh limit
  counted --> differs: another number, booked
  counted --> agrees: the same number
```

| Rule | |
|---|---|
| The count nearest to the end counts, also one shortly after it | `countedMs` says when. It is compared with the books of its own moment, and `since` is what moved in between |
| A count without a record is no count | The row still names its entry. A difference that it booked stays booked |
| `cost` | What the books carry for all that the row counts. For a job that is everything that went into it, goods and fees |
| `difference` `unbooked` | What the count found, and the part that nobody booked |

The story is [out-of-sight](../examples/close/out-of-sight). The shop earns 20 cr and sets 900 cr aside in an order. At the end somebody counts the purse, and nobody looks at the order. An order of the workshop puts 105 cr into a job:

| What | Where | cr |
|---|---|---:|
| The order in the books | `an-order-that-nobody-saw/counts/cr\|aurora\|order-7\|set-aside/cost` | 900 |
| The shop, if the order is gone: 20 − 900 | `an-order-that-nobody-saw/verdicts/pays:purpose:shop/low` | −880 |
| The group has that much for sure | `an-order-that-nobody-saw/verdicts/solvent/low` | 120 |
| The order is on the game's list | `an-order-on-the-list/verdicts/pays:purpose:shop/low` | 20 |
| Somebody only says that it is there | `an-order-that-somebody-typed/verdicts/pays:purpose:shop/low` | −880 |
| Nobody saw the job: its ore and its fee are lost | `in-a-job/verdicts/pays:purpose:order-1/low` | −105 |
| The job is on the game's list | `in-a-job-on-the-list/verdicts/pays:purpose:order-1/low` | 0 |

## Public totals

An outsider sees counters: credits earned, ships lost, trades. `public` says what each counter must show if the books are right, for every subject that the policy names. The table of all metrics is [below](#rules-for-a-second-program).

| Field | Meaning |
|---|---|
| `metric` `subject` | The counter, and whose it is: the group, one pilot (`actor`) or one place |
| `of` `line` | Where the number stands in this statement, and the number |
| `bridge` | What the counter counts and the line does not, or the other way round. `stated` rows come from the policy, the others from the journal |
| `amount` | `line` + all of `bridge` |
| `notRecorded` | What the journal cannot know, such as sales that no exchange saw |
| `mustShow` | The same as `amount` if nothing is unknown, else `null` |

The story is [public-bridge](../examples/close/public-bridge). The exchange counts a sale also when the goods come back, does not count what the faction sold by its own orders, and does count what a pilot sold on the side:

| What | Where | cr |
|---|---|---:|
| Sales in the books | `public/exchange_credits_earned\|faction:lantern/line` | 90 |
| Came back: `taken-back` | `public/exchange_credits_earned\|faction:lantern/bridge/0/amount` | 20 |
| Sold to members: `between-members` | `public/exchange_credits_earned\|faction:lantern/bridge/2/amount` | 12 |
| Sold by orders of the faction: `by-faction-orders` | `public/exchange_credits_earned\|faction:lantern/bridge/3/amount` | −30 |
| Sold by a pilot for themself: `own-account` | `public/exchange_credits_earned\|faction:lantern/bridge/4/amount` | 8 |
| The counter must show | `public/exchange_credits_earned\|faction:lantern/mustShow` | 100 |

## Status

A statement tells how far it can be trusted. It asks a few questions of its own numbers, moves every open item to its worst and to its best end, and looks whether an answer changes.

```mermaid
flowchart TD
  A{"does every check hold?"} -- "no" --> N["status <b>null</b><br/>a-check-fails"]
  A -- "yes" --> B{"could an open item<br/>change an answer?"}
  B -- "yes" --> P["<b>provisional</b><br/>an-open-item-could-change-a-decision"]
  B -- "no" --> C{"was it made<br/>before the cutoff?"}
  C -- "yes" --> Q["<b>provisional</b><br/>the-cutoff-is-not-past"]
  C -- "no" --> D{"was the same period reported<br/>before, with other numbers?"}
  D -- "yes" --> R["<b>restated</b><br/>restates-the-prior-report"]
  D -- "no" --> E["<b>closed</b>"]
```

| `reason` | `names` |
|---|---|
| `a-check-fails` | The checks that fail |
| `an-open-item-could-change-a-decision` | The doubts that are [material](#doubts) |
| `the-cutoff-is-not-past` | `knownByMs`. A program cannot know what time it is, so `--at` tells it when the statement is issued |
| `restates-the-prior-report` | The lines that changed |

### Verdicts

| `id` | `asks` | `value` | Bar | A friend's high price |
|---|---|---|---|---|
| `earned` | Did the period add to net assets? | The result | above 0 | stays |
| `repeats` | Would it without the one-time items? | The repeatable part | above 0 | stays |
| `without-friends` | Would it without the deals with related parties? | `result/withoutFriends` | above 0 | is out |
| `solvent` | Are the assets worth at least the debts? | Assets less debts | at least 0 | stays |
| `pays-debts` | Does free cash cover every debt? | Free cash less debts | at least 0 | stays |
| `pays:purpose:<id>` | Does this purpose bring back what it uses? | Its `net`, or that since its start | at least 0, and [more questions](#did-it-pay) | lowers `low` |
| `pays:place:<id>` | Does this place bring back what it uses? | Its `net` | at least 0 | lowers `low` |
| `reached:<purpose>:<metric>` | Is the goal reached? | What was reached | the goal | |
| `in-stock:<item>:<place>` | Is any of this supply left? | Units held | at least 1 | |

| Field | Meaning |
|---|---|
| `answer` | `yes`, `no`, `even` (exactly 0) or `unknown`. For purposes also `quiet` (nothing happened there), `unfinished` (it still runs) and `feeds` (another purpose earns with its goods) |
| `low` `high` | The value if every open item ends in the worst way, and in the best |
| `atLow` `atHigh` | The answer there |
| `firm` | All three answers are the same |
| `friendly` | How much of the value is what friends paid above the independent price. It is part of `low` |
| `elsewhere` | Losses of the goods of this purpose that name another purpose. They are part of `low` |
| `together` | What the open entries do all at once, less what their rows add up to: `low`, `high`, `fewer`, `more`. See [below](#what-follows-from-an-open-entry) |
| `doubts` | How many open items touch it |
| `span` | `period`, `start` (everything since the first entry) or `end` |

### Doubts

Each open item stands in `doubts` once, with its worst and its best end for every verdict (`shifts`), and with what would settle it (`needs`).

| `kind` | At worst | At best | What settles it |
|---|---|---|---|
| `unidentified-receipt` | It was a loan and goes back | It was income | The receipt |
| `unidentified-payment` | It was a cost | It comes back | The receipt |
| `missing-goods` | They are lost | They turn up | A record of where they went |
| `uncounted` | Nothing is there. What was set aside, a job, a site or a right is gone too | All that ever came in is still there | A first count, for what has a lot one by that lot |
| `stale-count` | Gone since the count | What was counted, and all that came since | A younger count |
| `count-not-booked` | The number that is worse | The number that is better | An entry for the difference |
| `no-clock` | It belongs here, or does not | the other way round | The times |
| `asserted` | It did not happen as somebody says | It did | A record |
| `no-evidence` | The entry did not happen, or a change of it did not | It did | A record |
| `suspected-repeat` | It is the same event booked twice | Two events | Proof that they are two |
| `late-opening` | Money of the start that nobody saw then was found later, and goes back | It was there, or it was income of the week in which it was seen | A count of the first day, or its balance in a log |
| `unknown-party` | A friend who paid too much, owes and never pays, and takes back what it paid in | An independent party | Its kind in the policy |
| `friend-owes` | It never comes, and what was earned with it neither | It comes | The payment by the cutoff |
| `outsider-owes` | An independent party owes more for what it took than it ever paid. It never comes, and what was earned with it neither | It comes | The payment by the cutoff |
| `friend-paid` | What a friend paid in or paid too much goes back | It stays | A record, or a later close |
| `paid-in-lately` | What a pilot, an owner or somebody without a tie paid in goes back. It counts only if it turns an answer, whatever its size | It stays | A record, or a later close |
| `dear-from-friend` | The thing is worth the independent price | It is worth what was paid | An independent price, or a write-down |
| `round-trip` | Sale and purchase were one return: the gain of the sale is gone | They were two deals | The purchase booked as the return |
| `unpriced-cost` | Goods that left or are missing cost what others ask, or nobody knows what | They cost nothing | What they cost |
| `impairment-indicated` | The bids are right: they bring less than they cost | They bring back their cost | A write-down, or a better price |
| `price-not-tested` | Nobody wants it: worth nothing | Worth its cost | An independent bid, or use |
| `sits-still` | What waits past its limit is lost | It comes back | Evidence from outside, or a write-down |
| `claimed-result` | What was only told is not true | It is | A record |
| `no-purpose` | A cost that names no purpose was for this one | Income that names none was for it too | What the work was for |
| `late-receipts` | This period will be corrected as the last ones were | It will not | A later cutoff |

| Field | Meaning |
|---|---|
| `amount` `unit` `worth` | The size in its own unit, and in credits. `worth` is `null` if nobody knows the price |
| `lines` | The lines it stands on |
| `inputs` | Units without a price in it |
| `sinceMs` | The oldest entry of it |
| `earlier` | It lies before the period and matters only for an order that began then |
| `owner` | The officer of its purpose |
| `low` `high` of a shift | What it does to that value at its worst and at its best. `null` if nobody knows how much |
| `fewer` `more` `stuck` | For the answer of a purpose: sales that are gone at worst, sales that come on top at best, and what it no longer holds at worst |
| `wakes` | It is an entry for this purpose that may or may not have happened. `hours` if it logged hours, else `work` |
| `takes` | What it takes from which thing. A minus sign: it gives that back. A thing can be lost only once: if several items take from it, `things` says how much there is |
| `merged` | How many small items this row stands for |

**What is material.** Not a percentage alone. An item is `material` for the first of these reasons that fits, printed in `why`:

| `why` | The item |
|---|---|
| `turns` | changes an answer all by itself. `turns` lists which |
| `jointly` | changes an answer together with others. The largest go first, until what they take turns it |
| `amount` | is worth more than the limit of the policy, or nobody knows its worth |
| `sum` | belongs to a kind, a line or a party that adds up to more than the limit. `over` lists which |

Three kinds count only by the first two:

| `kind` | Why its size does not matter |
|---|---|
| `price-not-tested` | Nearly every group holds goods that nobody bids for. No report could ever be closed |
| `paid-in-lately` | The money is there. Only whether it stays is open |
| `no-purpose` | The cost is certain. Only whose it is is open |

The story is [small-gaps](../examples/close/small-gaps): three purses miss 0.80 cr each. No gap is large, and no answer changes. With a limit of 2 cr the kind as a whole is over it, with 2.40 cr it is not.

| Limit | Three gaps | `status` |
|---:|---:|---|
| 2.00 | 2.40 | `provisional` |
| 2.40 | 2.40 | `closed` |

The other story is [uncounted-tank](../examples/close/uncounted-tank): three oxygen worth 6 cr, and a limit of 100 cr. But nobody counted them, and it is the only oxygen at the station.

| What | Where | Number |
|---|---|---:|
| Oxygen in the books | `verdicts/in-stock:oxygen:aurora/value` | 3 |
| If the tank is empty | `verdicts/in-stock:oxygen:aurora/low` | 0 |
| The reason | `doubts/uncounted\|aurora\|oxygen/why` | `turns` |
| The status | `status` | `provisional` |

In [typed-away](../examples/close/typed-away) a shop sells for 20 cr and owes 50 cr for a repair. Then somebody takes the bill back and shows only the old receipt. That receipt proves the bill.

| What | Where | cr |
|---|---|---:|
| The books after that: 20 | `on-the-old-receipt/verdicts/earned/value` | 20.00 |
| At worst the bill stands: 20 − 50 | `on-the-old-receipt/verdicts/earned/low` | −30.00 |
| With a note that shows why | `with-a-note/verdicts/earned/low` | 20.00 |
| Lowered to 5 cr on the same receipt: 20 − 5 | `lower-on-the-same-receipt/verdicts/earned/low` | 15.00 |

**One deal, two reasons to doubt it.** A friend pays 152 cr for crates that cost 80 cr, and nobody can show the sale. Either reason alone takes all that the shop could lose. So the row of the entry gets only what it adds to the rows about the friend and the price.

```mermaid
flowchart LR
  D["one deal"] --> F["<b>rows about the party and the price</b><br/>paid too much, owes, may take it back,<br/>waits too long, no price"]
  D --> E["<b>rows about the entry</b><br/>no record, no clock, asserted, booked twice"]
  F --> S["what these rows take at worst"]
  E --> T["what each possible truth of the entry takes,<br/>with all that the party could still do in it"]
  S --> N["the row of the entry gets only<br/>what the worst truth takes beyond"]
  T --> N
```

The story is [worst-of-both](../examples/close/worst-of-both):

| What | Where | cr |
|---|---|---:|
| The shop: 152 − 80 | `no-record/verdicts/pays:purpose:shop/value` | 72.00 |
| At worst the friend would not have come, and the crates are gone | `no-record/verdicts/pays:purpose:shop/low` | −80.00 |
| The result of the group at worst: no such sale | `no-record/verdicts/earned/low` | 0.00 |
| The record of the friend's price alone: 1,152 − 152 | `no-record/verdicts/solvent/low` | 1,000.00 |
| With no time instead, the sale is not in the books: 0 | `no-time/verdicts/pays:purpose:shop/value` | 0.00 |
| At worst it happened, and to a friend | `no-time/verdicts/pays:purpose:shop/low` | −80.00 |

An entry that did not happen also gives something back. In [never-counted](../examples/close/never-counted) nobody ever counted the purse or the plates. Five plates that cost 40 cr were sold for 60 cr, without a record.

| What | Where | cr |
|---|---|---:|
| Without the sale the purse holds 60 cr less | `no-record/doubts/no-evidence\|-\|-\|-/shifts/earned/takes/0/amount` | 60.00 |
| and the shelf 40 cr more | `no-record/doubts/no-evidence\|-\|-\|-/shifts/earned/takes/1/amount` | −40.00 |
| All of both may be gone: 20 − 1,060 − 40, or 0 − 1,000 − 80 | `no-record/verdicts/earned/low` | −1,080.00 |
| The same as with a record | `shown/verdicts/earned/low` | −1,080.00 |

`late` shows how much the last three periods were corrected after their cutoffs, for each verdict. If that repeats, this period is expected to be corrected too.

### What follows from an open entry

An entry that nobody can show may never have happened. One without a time may belong to another moment. What comes later then costs something else. So the program books the rest again for each case, and the worst and the best case count.

```mermaid
%%{init: {"flowchart": {"rankSpacing": 28, "nodeSpacing": 24}}}%%
flowchart LR
  E(["an open entry"]) --> C["<b>each case</b><br/>it did not happen,<br/>or at another moment"]
  C --> P["<b>its pools</b><br/>what leaves them later<br/>costs more or less"]
  C --> D["<b>deals with its party</b><br/>what came back or went back<br/>is matched again"]
  P --> J["<b>jobs</b><br/>what they made<br/>costs more or less"]
  P --> A["every answer that moves,<br/>for every purpose"]
  J --> A
  D --> A
```

**Its pools.** In [what-follows](../examples/close/what-follows) ten plates cost 100 cr. An order buys 90 more for 9 cr, and the shop sells ten for 50 cr.

| What | Where | cr |
|---|---|---:|
| With a record: ten of 100 plates cost 10.90 cr | `with-a-record/verdicts/pays:purpose:shop/value` | 39.10 |
| Nobody can show the purchase. Without it ten cost 100 cr: 50 − 100 | `nobody-can-show-it/verdicts/pays:purpose:shop/low` | −50.00 |
| Two purchases of ten for 10 cr show the same receipt. If there was only one, ten cost 55 cr: 50 − 55 | `booked-twice/verdicts/pays:purpose:shop/low` | −5.00 |
| Nobody saw the end of a job that made ten plates. Without it they have no price, and others ask 90 cr: 20 + 50 − 90 | `a-product-that-nobody-saw/verdicts/pays:purpose:shop/low` | −20.00 |
| Raiders take 30 of 60 plates. The shop bought half of the 60: 200 − 150 | `whose-goods-were-lost/verdicts/pays:purpose:shop/value` | 50.00 |
| Nobody can show who bought the other half. Without it all 30 were the shop's: 200 − 300 | `whose-goods-were-lost/verdicts/pays:purpose:shop/low` | −100.00 |

**Its moment.** An entry without a time is not in the books. At its worst it is, at any moment from the start of what is judged until somebody saw it. The program tries those at which an answer can change:

| Tried | Because |
|---|---|
| Right after each entry in its pools, and after each deal with its party | The pool costs something else, and other goods come back |
| Where the idle limit to such a deal begins or ends | The two deals are one return, or they are not |
| Where another offer counts | The price of a friend is held against that one |
| Right after another entry without a time | One may need the other |

| [without-a-time](../examples/close/without-a-time) | Where | cr |
|---|---|---:|
| Guests paid 10 cr. Nobody noted when nine water were sold for 60 cr. Before cheap water came: 10 + 60 − 72 | `the-pool-changes/verdicts/pays:purpose:shop/low` | −2.00 |
| After it: 10 + 60 − 36 | `the-pool-changes/verdicts/pays:purpose:shop/high` | 34.00 |
| Ten plates went to Vega for 200 cr on day 12. Nobody noted when ten had come from Vega for 210 cr. If less than 7 days before: 200 − 210 | `a-limit-begins/verdicts/pays:purpose:shop/low` | −10.00 |
| A friend paid 100 cr for crates that cost 80 cr. On some days nobody else bid, and all of it may be a gift: 0 − 80 | `a-price-ends/verdicts/pays:purpose:shop/low` | −80.00 |

**Its party.** What is sold to somebody and comes back within the idle limit was not sold, and what is bought and goes back was not bought. Only the difference of the two prices counts.

| [to-and-fro](../examples/close/to-and-fro) | Where | cr |
|---|---|---:|
| Ten crates that cost 80 cr went to Kestrel for 200 cr. Nobody noted when ten came back for 150 cr. If later than the limit: 200 − 80 | `back-nobody-noted-when/verdicts/pays:purpose:shop/value` | 120.00 |
| Within the limit: 200 − 150 | `back-nobody-noted-when/verdicts/pays:purpose:shop/low` | 50.00 |
| Ten plates in the store cost 100 cr. Vega sells ten for 10 cr and takes ten back for 90 cr | `goes-back-to-its-seller/verdicts/pays:purpose:shop/value` | 80.00 |
| Nobody can show what Vega sold. Then ten from the store were sold: 90 − 100 | `the-purchase-is-typed/verdicts/pays:purpose:shop/low` | −10.00 |
| Vega takes ten plates at Aurora for 200 cr and sells ten at Borealis for 210 cr. With an outsider these are two deals: 200 − 100 | `at-another-station/verdicts/pays:purpose:shop/value` | 100.00 |
| With a friend it is one return: 200 − 210 | `a-friend-at-another-station/verdicts/pays:purpose:shop/value` | −10.00 |

A ship in the dock belongs to its station, with its hold. A right goes to and fro like goods.

| [at-the-dock](../examples/close/at-the-dock) | Where | cr |
|---|---|---:|
| A friend pays 200 cr for plates out of the hold. Others bid 90 cr at the station, and they cost 100 cr: 90 − 100 | `out-of-the-hold/verdicts/pays:purpose:shop/low` | −10.00 |
| Vega takes ten plates at the station for 200 cr and sells ten into the hold for 210 cr | `into-the-hold/verdicts/pays:purpose:shop/value` | −10.00 |

| [a-right](../examples/close/a-right) | Where | cr |
|---|---|---:|
| A berth for 80 cr goes to somebody else for 120 cr: a sale of | `sold-to-another/purposes/shop/case/rightsSales` | 120.00 |
| It goes back to the one who gave it, for 120 cr: a gain of | `given-back/purposes/shop/case/returnGains` | 40.00 |

**All of them at once.** One entry may hurt only beside another one. So the program also turns them together.

```mermaid
%%{init: {"flowchart": {"rankSpacing": 28, "nodeSpacing": 24}}}%%
flowchart TD
  S(["Twice: with every open entry in the books,<br/>and with none of them"]) --> A["Turn each one alone,<br/>in each of its cases"]
  A --> B["Turn every two that share<br/>a pool or a party"]
  B --> C["Keep the worse of the two:<br/>all that hurt alone,<br/>or the worst pair"]
  C --> D{"does the answer<br/>get worse?"}
  D -- "yes" --> A
  D -- "no" --> E(["the worst that was seen<br/>on the way counts"])
```

| [without-a-time](../examples/close/without-a-time) | Where | cr |
|---|---|---:|
| Nobody noted when ten dear water came for 110 cr, and when ten were sold for 40 cr. Neither hurts alone | `two-that-only-hurt-together/doubts/no-clock\|-\|-\|shop/shifts/pays:purpose:shop/low` | 0.00 |
| Together, on a shelf where ten more had cost 10 cr: 10 + 40 − 60 | `two-that-only-hurt-together/verdicts/pays:purpose:shop/low` | −10.00 |
| So `together` holds what the rows do not | `two-that-only-hurt-together/verdicts/pays:purpose:shop/together/low` | −20.00 |

**What was not tried.** Some entries cannot be followed. A note `not-followed` names them, and no answer that they could move has a limit: `low` and `high` are `null`.

| `side` of the note | Why |
|---|---|
| `late-sale` | The sale was booked after the purchase that came back for it. Its entry shows only the return, and not what the sale would be without it |
| `too-many` | Too many open entries for one search. The cheapest go first: 1,000,000 steps for each one alone, and 3,000,000 for all pairs. A step is one entry that is booked again, and each case costs 20 more |

## Notes and lists

`notes` has one row for each fact that a sum would hide. `lists` puts them in the order of section [606](../STANDARD.md#606--notes-and-exceptions), and says `none` where a list is empty, so that a reader can tell empty from forgotten. `notKept` names what neither file can say.

| List (`about`) | Notes (`kind`, and `side` in brackets) |
|---|---|
| `boundary` Who belongs to the group? | `policy-gap` (`party-not-listed`, `member-without-place`) |
| `choices` Which rules were chosen or changed? | `policy-gap` (`place-not-listed`, `stock-without-use`, `no-materiality`, `no-baseline`, `no-public-subjects`, `no-prior`), `high-limit` (`materiality`), `policy-change` (`period-gap`, `period-length`, `standard`, `pools`, `materiality`, `fresh-limit`, `idle-limit`) |
| `purposes` What was it all for? | `attribution` (`cost-with-a-purpose`, `revenue-with-a-known-party`), `other-purpose` (goods bought for one purpose and used for another), `policy-gap` (`purpose-not-listed`, `purpose-without-goal`, `purpose-without-date`, `goal-without-result`, `goal-set-late`) |
| `gaps` What can nobody explain or price? | `unidentified` (`in`, `out`), `unexplained-goods` (`in`, `out`), `unpriced` (`held`, `used`), `policy-gap` (`price-not-tested`, `bid-at-most`, `bid-without-depth`, `bid-below-half`) |
| `evidence` What was not seen? | `count` (`missing`, `late`, `stale`, `open`, `differs`), `stale-price` (`bid`, `ask`), `clock-missing` (`effective`, `admitted`, `observed`), `no-evidence`, `suspected-repeat`, `repeated-lines`, `uncertain`, [`not-followed`](#what-follows-from-an-open-entry) (`late-sale`, `too-many`) |
| `judgment` What was judged, and by whom? | `estimated`, `asserted`, `unexplained`, by line |
| `friends` Which deals were with friends? | `related-party` (`self`, `member`, `related`, `authority`, `unknown`), `both-ways` (bought and sold with one party), `round-trip` (`sold-and-bought-back`, `sold-before`, `undone-after-the-end`, and `already-taken-out` if the books show no sale any more), `with-others` |
| `open-items` What waits, and for how long? | `sits-still` (`claimed`, `found`, `missing`, `owed-to-us`, `tied-up`, `work`), `wrong-side`, `insurance-claims` (`asked-for`), `pledged` (`behind-our-debts`, `behind-claims`) |
| `exposure` What could still be lost? | `commitments` (`to-pay`, `to-deliver`), `exposure` (`at-most`, `not-stated`), `concentration` (`revenue-by-party`, `owed-to-us-by-party`, `owed-by-us-by-party`, `revenue-by-place`, `held-by-place`), `deposits` |
| `equipment` What wears out? | `without-wear` |
| `tax-and-penalties` | `tax`: the result of the books beside what was paid and owed |
| `free-help` What was done and not paid? | `help` |
| `calendar` What came late, what was corrected, what followed? | `correction`, `prior-needs-restating` (`amount`, `verdict`), `seen-and-not-said`, `admitted-late`, `known-later`, `after-the-period` (`asset-lost`, `loan-repaid`, `came-back`, `went-back`, `counted-otherwise`, `other`) |
| `capital` Who holds what claim on the group? | `falls-due` (`past-due`, `not-yet-due`, `no-date`) |
| `joint-work` | |
| `withheld` What does this print leave out? | `folded`: small rows that share one |
| none | `not-applicable` (parts without a row), `not-reported` (`replacement`) |

| Field | Meaning |
|---|---|
| `amount` `of` | The amount, and what it is a part of |
| `count` `oldestMs` | How many entries, and the time of the oldest |
| `needs` | What would remove the note |
| `opening` `arisen` `identified` `explained` | The walk of what nobody can explain |
| `sold` `bought` `cost` `paid` `change` | The two sides of a round trip, and what the result would lose |
| `then` `now` | A rule before and after |
| `leadMs` | How long before the cutoff of the prior report it was known |
| `uncovered` | The part of a debt or claim that the pledged thing does not cover |
| `bookResult` `taxable` `paidDirect` `dueOpening` `dueClosing` | Tax beside the books |
| `goods` `names` `parties` `method` `reason` | Units by item, names, how many parties, the `method` entries, the reason that the policy gives |

`says` is `none` or `listed`. `sections` of a list counts the rows of the sections that belong to it, and `rules` names the sections of the standard that ask for it.

## Checks

The program recomputes each sum from the finished document and prints both sides. A row counts its `parts`, how many are `failing`, and names the worst ones in `fails`. If one check fails, `status` is `null` and nobody may rely on the page.

| `id` | Left side | Right side |
|---|---|---|
| **The journal** | | |
| `every-entry-balances` | What each entry takes from its cells, by unit | What it puts into others |
| `every-move-counted-once` | Every opening, closing and turnover | The journal, added up once more |
| `books-stay-apart` | Moves between money, goods, custody, hours and registers | 0 |
| **Position and result** | | |
| `assets-equal-claims` | Assets | Liabilities and net assets |
| `position-equals-detail` `performance-equals-detail` `cash-flows-equal-detail` | Each line | Its detail |
| `contra-reduces-its-line` | `gross` − `contra` | `closing` |
| `nothing-below-zero` | Cash, goods, jobs, ships, rights and counts | At least 0 |
| `basis-equals-line` | The six kinds of `basis` | The line |
| `weak-parts-equal-their-notes` | Estimated, asserted and unexplained parts of a line | The notes about them |
| `result-equals-performance` | `result` and its groups, habits and payers | The lines |
| `payers-equal-detail` | `paidBy`, `related`, `unknown` | The parties in the detail |
| `trial-balances` | Debits | Credits, by unit |
| `listed-entries-match-counts` | Entries that a row lists | Its `count`, up to `--refs` |
| `lines-equal-trial` | Every line of every section | The accounts of `trial` |
| **Cash and net assets** | | |
| `cash-flow-explains-cash` | Opening + all flows | Closing cash, free and restricted |
| `funds-roll-forward` | Each fund | Its own walk |
| `result-explains-net-assets` | Opening + every step of `equity` | Closing |
| `lowest-is-lowest` | `lowest` | Not above opening or closing |
| `opening-equals-prior-closing` | Opening of this period | Closing of the prior one, as known now |
| `corrections-explain-the-prior` | What was known then + corrections | What is known now |
| `prior-columns-add-up` | Sums of the `prior` columns | Their totals |
| `prior-report-comes-out-again` | Every number of the prior report (`--prior`) | The same journal, closed again |
| **Goods** | | |
| `items-roll-forward` | Opening + in − out + moved | Closing, and the sum of its states |
| `own-transfers-cancel` | Moved between own places | 0 over all places |
| `stock-cost-equals-line` | Cost of all goods | `stock`, and `plant` in service |
| `goods-results-equal-lines` | `earned` and `released` | Sales and cost of sales |
| `unpriced-within-stock` | Units without a cost | Not more than there are |
| `custody-rolls-forward` | Goods of others | Their own walk |
| `counts-face-the-books` | The count, and the `cost` of what is set aside, in work or a right | The books at that moment, and their lines at the end |
| `prices-face-the-stock` | Pools, bids, rates and jobs | The goods and the stock line |
| `unpriced-cost-is-the-ask` | A doubt about goods without a cost | What others ask for them |
| **Purposes, people and contracts** | | |
| `cuts-sum-to-result` | Purposes, places, parties | `result/net` |
| `parts-add-up-to-their-parents` | A purpose or place | Itself and all below it |
| `losses-follow-their-goods` | What each purpose took over from losses without one | Its lines less those that name it. 0 over all purposes |
| `outcomes-face-their-goals` | What was reached | The goal, the state, the cost |
| `cases-fit-their-purposes` | The `case` of a purpose | Its cost, its lines, what friends paid, and when it ends |
| `members-equal-lines` | Members | The lines with their names |
| `own-dealings-eliminated` | Sales to own places | 0 |
| `effort-sums-to-zero` `hours-fit-the-period` | Hours and model credits | 0, and not more than the period has |
| `registers-agree` | Holdings of an instrument | What was issued, and what outsiders hold |
| `contracts-equal-lines` | Open contracts | The lines of claims and debts |
| `what-came-in-ended-or-is-held` | Opening, and all that came in | All that ended, and the closing. In credits and for each item |
| `ages-fit-the-period` | Ages | Times, limits and buckets |
| `open-items-equal-unidentified` | Unexplained amounts, both ways | `unidentified` |
| **Friends** | | |
| `friends-face-the-price` | Paid, gained and lost | The prices, the parties and `withoutFriends` |
| `trust-faces-the-books` | What friends owe and paid lately | The lines and the doubts |
| `dear-things-face-their-cost` | What a dear thing could lose | What it costs |
| **Doubts** | | |
| `verdicts-match-statement` | Value of a verdict | The number it asks about |
| `doubts-explain-verdicts` | `low` and `high` | The value and all shifts, each thing lost once |
| `small-doubts-turn-nothing` | Doubts that are not material | No answer changes, no sum is over the limit |
| `late-receipts-repeat` | `late` | The same rule as `before` |
| `notes-equal-lines` | Notes | The lines and sections they speak of |
| `lists-cover-the-notes` | The sixteen lists | Every note, once |
| `public-totals-equal-lines` | A public total | Its line and its bridge |

```sh
gaiap close --check week-2.json
```

`--check` reads a statement that somebody else made and prints a `gaiap-check/1`: the same checks, made again from the page alone, and the status that follows from them. Three of them need the journal; for those it repeats what the page says (`from` is `statement` or `journal`). `says` is the status on the page, `status` the one that follows, and `holds` is `true` if the page passes and says the right one.

Change any number of a statement, and a check notices, except for numbers that only the journal can prove:

| Only the journal proves | |
|---|---|
| Moments | When it was lowest, seen, due, began, was corrected |
| How many entries a note or a goal rests on | |
| Amounts of the policy or of single entries | Ceilings, claimed results, depths of bids, rates, what was paid for dear things, losses that name another purpose than their goods |
| What was known at another cutoff | Late receipts, corrections of a verdict |
| History | The three periods before |

Whoever has the journal and the policy makes the statement again and compares the bytes.

## Compare two statements

`gaiap close --compare a.json b.json` explains why a number changed. The parts are taken in a fixed order, and they add up to the change exactly.

| Part | What it compares |
|---|---|
| `altered` | The prior report itself with what the books say it was. Anything but 0 means that history was changed without a trace |
| `restated` | The old figure as reported, with the old figure as known now |
| `method` | The effect of new rules |
| `started` `stopped` | Items present in only one of the two |
| `quantity` | New units less old units, at the old average price of the item |
| `mix` | For a result: the quantity of dear and cheap goods did not change alike |
| `place` | New units of each place at the old price of that place, less the same units at the old average |
| `price` | New units at new prices, less new units at old prices |
| `cost` | The same for what they cost |
| `other` | Every other line of the result by itself, such as `other:fuel` |

The story is [better-week](../examples/close/better-week). Water sold in two weeks at two stations:

| Measure | `restated` | `quantity` | `mix` | `place` | `price` | `cost` | Change |
|---|---:|---:|---:|---:|---:|---:|---:|
| `sales`: 118 to 147 | 2 | 24 | | −12 | 15 | | 29 |
| `net-result`: 98 to 123 | 2 | 20 | 0 | −12 | 15 | 0 | 25 |

| Field | Meaning |
|---|---|
| `relation` | `next` (b begins where a ends), `later`, `restates` (the same period again) or `loose` (b does not name a as its prior report). In a loose pair nobody knows the first three parts: `null` |
| `a` `b` | The two statements: hash, status, period and length `spanMs`. Two lengths are never compared silently |
| `measures` | `sales`, `net-result`, `stock`, `cash`, `net-assets`, each with `from`, `to`, `change` and `parts` |
| `lines` | Every line of position and performance with `altered`, `restated`, `method` and what `moved` |
| `sales` `margin` `stock` | The same parts by item, with `unitsFrom` and `unitsTo` |
| `checks` | `parts-sum-to-change` and `history-unaltered` |

## Options

| Option | Meaning | Default |
|---|---|---|
| `--refs N` | How many entry ids each row lists: those that moved most. `count` is always the true number. `all` lists every one | 20 |
| `--rows N` | How many rows of detail, notes, contracts and doubts are printed one by one. The rest share a row that says how many they are. No sum, no check and no status depends on it. `all` prints every one | all |
| `--at MS` | When the statement is issued. Before the cutoff it can only be provisional | not checked |
| `--prior STATEMENT.json` | The report of the prior period. It is made again from this journal and compared number by number | not checked |
| `--compare A.json B.json` | Explains a change | |
| `--check STATEMENT.json` | Checks a page without its journal | |

## Rules for a second program

Two programs must print the same page, except for `left`, `right`, `parts` and `fails` of a check. The second one of this repository is [tests/close_reference.py](../tests/close_reference.py) with its neighbours, written in another language and from this page. The rules below are those that the tables above leave open.

### Time and order

| Topic | Rule |
|---|---|
| Which entries count | Those with an effective time at or before `toMs` and an admission time at or before `knownByMs`. Before the period: effective at or before `fromMs`. An entry without one of the two times is left out, and doubted as `no-clock` |
| Order | Effective time, admission time, then the id as text |
| One item, one deal | An entry with all its corrections. It takes the time, party and purpose of each move from the entry that holds the move |
| Record | An evidence id that is not the id of another entry. An entry is proven if any visible link of its chain has one |
| `entries` | The entries that changed the row, in the order above. An entry whose moves cancel out there is not counted. With a limit, those that moved most in the row, the earlier one of a tie. Doubts, contracts and the notes about them name the earliest |
| Rows | Lines in the order of the chart. Details by unit, account, place, item, lot, purpose, actor and party, by name, none first |

### Rounding

| Where | Rule |
|---|---|
| A cost, a share, an average | To the nearest hundredth, halves away from zero |
| Several shares of one whole | Each running total is rounded to the nearest hundredth, halves up, and a share is the difference of two running totals. So the last one takes the rest. Shares of purposes follow by name, and what names none comes last |
| Parts of a change | Each step nearest, halves away from zero. The last step takes the rest |

### Limits and look-back

| Limit | Value |
|---|---|
| Fresh: counts, bids, asks | `limits.freshMs`. A day without it, never less, at most three days, and above a day only with a `reason` |
| Idle: contracts that wait | `limits.idleMs`. 7 days without it, more only with a `reason` and at most 30 days |
| Idle: round trips, and what was paid shortly before the end | The same, but never less than 7 days |
| Look-back | As long as the period, at least 7 days. Three of them before the start for `before` and `late`, three that end at the end for the use of supplies |
| Materiality | `materiality` of the policy, in hundredths. `null` means 0 |
| Concentration | A party or place with at least a tenth of the sum |
| High limit | More than a hundredth of opening net assets |

### Does a line repeat?

| Case | Rule |
|---|---|
| The journal does not reach back three look-backs | The chart decides |
| This period has an amount | At least two of the three before have an amount of the same sign that is at least a tenth of it. If the look-back is longer than the period, the tenth is taken of this amount as it stands |
| This period has none | At least two of the three are not zero |
| `together` | All cost lines that do not repeat alone, with those that are nil now, are added up and tested the same way. If the sum repeats, each of them repeats |

### Counts

| Topic | Rule |
|---|---|
| Which one | The last one at or before the end, and the first one after it, both admitted by the cutoff. The nearer to the end counts, the earlier one of a tie |
| What it is held against | The books after every entry up to its own moment, without the difference that it booked itself |
| After the end | `since` = closing less the books at the count. If it is stale, the best end is what was seen and what left in between |
| Where it belongs | Without a lot: the free goods, else the thing in service. With a lot: the free goods of that lot, else the thing in service, else what is set aside. A mark without an amount is one of a job, a site or a right |
| Is a job there? | Yes if a count with a record finds anything under its name above zero, or all of the goods in work. A product counts too, as long as one is to come. If none is to come, the job is gone. None of the goods that wait says nothing about it |
| Goods in work | They are part of the job. A count that names them is taken for the goods that wait only as far as it is more |
| No record | An entry without a record, or a mark that is only asserted, is no count, also if it is the last one |
| `state` | The first that fits of `missing`, `late`, `open`, `stale`, `differs`, `agrees` |

### Prices

| Topic | Rule |
|---|---|
| Which quotes | For each item, place and side those of the moment nearest to the end that is known by the cutoff, the earlier one of a tie. None that is farther away than the fresh limit, and none without a depth |
| Bids that hope for a bargain | A bid below half of what others ask for as many units is no price. The asks are those known when the bid was seen, at most a day old: of its own place first, then the cheapest elsewhere. If nobody asked, the bid counts |
| Rate of a place | `(fee + tax) ÷ sold` of the last own sale there. `net` = `price` less that rate |
| Order of bids | `net` from high to low, place, `price` from high to low, depth |
| Order of pools | Cost and earlier write-offs per unit from high to low, place, lot, stock before ships. Ships and jobs take from the same bids; jobs come last, by lot |
| Charge | Taken once for each place on all that one pool sells there |
| Impairment of a pool | Share of `cost` + `written` for the covered units, less `brings`, less `written`, less `pastAmount`, never below 0 |
| One pool for the group (`pools: entity`) | Its cost, write-offs and overdue part are shared by units between what is for sale and what is for use |
| Job | `worth` = what the covered units bring, scaled to all units. Loss = `cost` + `written` + `aside` + `toPay` − `worth`, at most what went in. Several products share it by what they bring |
| Product for own use | Covered by what the shelf leaves of the use of three look-backs, jobs in the order of their lots |
| Use of supplies | Used, spent, put into service and put into jobs, less what came back, and sent to own places outside the scope if more went out than came back. Never more than the whole group used up |

### Friends

| Topic | Rule |
|---|---|
| Who | `related`, `member` and `self` are friends. `unknown` is a party that the policy does not list, or lists as unknown |
| Which offers | At the time nearest to the deal, within the fresh limit, known by the cutoff. Each offered unit counts once, in the order of the deals |
| Sale | The bids at the place of the sale, highest first |
| Purchase | The asks at the place of the purchase, cheapest first, then those of other places |
| Return | Goods that come back take back the same share of what was priced |
| Goods sold back | They return to their pool at the old cost. What a friend or somebody unknown took less than it had paid is a gain, and all of it is `above`. It is no sale of goods, but the gain counts among the `sales` of a purpose |
| Goods that went back to their seller | They never came. No offer is held against them, and what a friend had saved on them goes back too. Asks serve first the units that stay |
| Which place | The station, with its lockers and its docked ships. A ship on its way is at none. The place of an offer and that of a deal are compared this way |
| Where a favor goes | It stays with the units in the pool of their place, and leaves with them in proportion |
| `withoutFriends` | `net` − `friends.deals` − `friends.stays` − `friends.favors`, over all rows that are not `toFriend` |
| `stays` | For each sale: the cost of the units that others bid for, less those bids, never below 0. Without a bid the cost leaves with the deal |
| `unpaid` | At most what the party still owes for that very deal, and at most what the deal earned |
| `paidIn` | Contributions within the limit less what was paid out to the same party after them, never below 0. At one moment what comes in counts first. What is only promised does not count |
| `paidAbove` | At most what the party itself paid within the limit before the end or by the cutoff, and at most what lies above the independent price and is not owed. Support, grants, recoveries, gains without a ship or facility and the price of a right have no independent price |

### Whose goods, whose work

| Topic | Rule |
|---|---|
| What remembers a purpose | Stock and its write-downs, work in progress, plant and its wear, and rights: for each line, item, lot, and place if there is no lot. Each keeps its cost by purpose |
| The purpose of a move | That of the cell it goes to, else of the one it leaves, else of the entry |
| The owner of a lot | The purpose that the first entry about it names. Of several at one moment, one that names a purpose. Hours and goals reached are no entry about a lot |
| Order at one moment | What comes from outside, what goes into work, what comes out of work, the rest, then corrections |
| What arrives | From outside: the purpose of the entry, else the owner. In work, plant or a right: the owner. As another item: the purpose named. Else the shares as they were |
| What leaves | Takes its part of each share. What goes back to its seller or giver takes the purpose of its own entry first, with all that it cost. A gift is shared if some of it had not come from there |
| What a pool does not hold | Belongs to the purpose of the entry that takes it out |
| A write-down | Falls on the shares of the cost, which stay. Its release at the sale takes from them |
| Which losses | Casualties, impairment, uncollectible claims, waste and idle capacity, if they name no purpose |
| Recoveries | If they name none: by the losses of their lot, else of their item |
| `elsewhere` | The same shares of losses that name a purpose, unless the owner is that purpose or stands above it |
| Whose loss a doubt is | What is missing, not counted, not written down or waits too long moves the verdicts of the purposes that the goods came from, by the same shares. A claim that waits, and money that is set aside, belong to the owner of their lot |
| Who did it | The actor of the move, else of the entry. If the entry names none: the pilot whose name the place has from which money or goods left, or a place above it |
| Who only looked | A move of something unidentified, missing or found, a write-down, or a claim that is given up. It belongs to the pilot whose own place it is, or to nobody, whatever actor it names |
| Who worked for a purpose | Whoever has a move that names it, or one below it, in the time by which it is judged. For an order or project that time begins with its approval, if that came before its first entry |
| `no-purpose` | One row for each purpose. From every entry that names none, with its corrections: all of its result if somebody who worked for the purpose did it. Else the part of it that goods of the purpose have in all the goods it used, by cost, or by units if they cost nothing. Goods without a price bring what others ask |
| Its worst and best end | Only what costs, and only what earns. What a friend or somebody unknown paid above the independent price is no earning at the worst end |

### The answer of a purpose

| Topic | Rule |
|---|---|
| `sales` | Lines `sales`, `services` and `finance-income`, what ships, facilities and rights brought that were sold, and gains on what went to and fro. A right counts in the entry in which it leaves |
| `worked` | A move of time that is not idle, offline or available, or unpriced units that were sold, used, lost or given |
| `feeds` | No goal above 0, and in the span units of it were sold, used, lost or given under another purpose, went into another one's lot, or arrived at another place. What came back is taken off, and goods that only lie with others are at no other place |
| `holds` | The largest of three, at least 0. Its shares of stock and work, less write-offs. Its open lots, with the cost of what is set aside in them. The units it brought to a place less those that it took away there, as far as they still lie there, at the cost of that pool |
| Does it close the gap? | `holds` × (`goodsSales` − `goodsCost`) ≥ gap × `goodsCost`, with a margin above 0. If only services were sold, it is enough that it holds something |
| Nothing sold yet | It is `unfinished` while it runs, if it holds something or has no `cost` |
| At its worst | `net` + all `low` − `friendly` − `elsewhere`. `sales` − all `fewer` − `fromFriends`. `holds` − all `stuck`. `cost` + what each `low` takes beyond its `fewer`. Without a limit the net is below 0. The lowest net and the fewest sales count together, also if no single case has both |
| At its best | `net` + all `high`. `sales` + all `more`. `cost` − what each `high` adds beyond its `more` |
| `happened` at both ends | Also if an open item moves the net or `wakes` it. Only `no-purpose` does not |

### Ages

| Topic | Rule |
|---|---|
| Parts | A contract is a list of amounts with their entries. The oldest is settled first. A move from one contract to another of the same kind takes the parts along, with their age and record |
| A record | Speaks for the lot that it names. Without a lot only for the amount that it moved. A payment speaks for a claim only if it settles what it touches and nothing that is due is left |
| New loan for an old one | A loan to a party that paid one back within the idle limit before or after takes over the start of the old one, up to that amount, oldest first |
| What came by the cutoff | Settled by an entry with a record, not only asserted, against something solid: no claim, no allowance, no loss. What went out again to the same party is taken off |
| Goods set aside | A lot without a cost of its own takes its share by units from the pool of its place |

### Doubts

| Topic | Rule |
|---|---|
| `low` | `value` − `friendly` − `elsewhere` + all lows + `together`, but what several items take from one thing is at most the thing |
| An entry without a record | All of it is taken back. With a record, only the moves that are asserted |
| A changed entry | The truth is its last state with a record, with or without what is only asserted in it, or any later state. The worst and the best of them count. A change that leaves nothing needs a record that the entry did not name before |
| One deal, several rows | First, for each verdict, what the rows about its party and price take: paid too much, owes, may take back, waits past its limit, goods without a price. Then for each possible truth its effect, less what the party could still do in it. The row of the entry gets the difference to the worst truth, or nothing |
| `without-friends` of an unknown party | Two sums over its deals. `out`: what they brought and what stays without them, with the sign turned. `owes`: what may never come. At worst the lowest of `out`, −`owes` and 0, at best the higher of `out` and 0. Every case of an open entry changes the two sums, and the row of the entry gets the difference |
| What an undone entry gives back | If other rows doubt all of the thing, it is lost with the thing. `solvent` and `pays-debts` cannot lose more than there is |
| Owed for goods that came back | Lost as far as the group paid for the return or booked a gain on it, not as far as the return was a gift. What a friend waived is no payment while its claim is open. The gain is lost first, at the purpose that booked it, then what was paid, at the purpose of the sale |
| `outsider-owes` | Only for `independent` parties, not for those that the game runs. What is owed for goods, services, ships and rights and did not come by the cutoff, against all that the party ever paid for such: in money or by netting, in entries with a record. Money for a sale that was undone was no payment. If more is owed than was ever paid, all of it is lost at worst |
| An opening without a record | At worst every debt was there, and of the assets only what a count has found since |
| `late-opening` | Money from `equity:opening` that was seen later after the first entry than evidence stays fresh. A count of that place within the same time, with a record and with nothing missing, clears it |
| `suspected-repeat` | Same record, same kind, same moves. Another time or another purpose does not matter |
| `unpriced-cost` | One row for each item, purpose and place: units without a price that were sold, used, lost or given, or are missing, less those that came back. A product stands for its input |
| What an ask serves | For each answer every unit asked for serves once, the cheapest first: first the rows of `unpriced-cost`, then what nobody counted, then `no-purpose` |
| Who pays for them | The purpose of the entry. For lost and missing ones also the purpose that they came from, by units |
| Nobody counted them | The units without a price have the same part in what may be gone as in the store |
| `unknown-party` | One row for each party. It is tested by itself first. Only what turns nothing and stays below the limit may share a row |
| `round-trip` | The same goods, sold to a party and bought from it within the idle limit, the oldest sale first. With an outsider only at one station. The loss is what the purchase cost more than the goods stood at before |
| `jointly` | For an answer that no item turns alone: the items by size, until together they turn it. Repeated without them until the rest does not turn it |
| Sums | By kind, by line and by party, before anything is capped |
| `late-receipts` | For each of three slices as long as the period, back from the start: what was admitted after the cutoff of that slice. The cutoff is that of the prior report, or as far after the end of the slice as this one |

### Open entries, booked again

| Topic | Rule |
|---|---|
| Which | `no-clock`, `asserted`, `no-evidence` and `suspected-repeat`, each with its corrections. The cases of an entry are the possible truths above. One without a time is out, or at one of its moments |
| A correction that follows from others | Its records are all ids of other entries. It is no open item of its own and proves nothing. It stands or falls with those entries, and is worked out again as one with its entry |
| Pools | Goods of one item at one place, or in the group with `pools: entity`. A lot is a pool of its own if a cost names it, or if it is on its way or with others. A job or trip is one by its lot |
| What leaves | The share of the cost by units, to the nearest, halves up, and all of it with the last unit. From a job or trip all that is there. What goes back to its seller goes first in its moment, at the price at which it came, at most with all that the pool holds |
| What is not there | Units that a pool does not hold come in without a price in the moment in which they leave |
| What stays as it was booked | Money and claims, fees, a write-down as far as the pool still holds it, what a job used that made nothing, and every price |
| Which deals are matched | Those of one party and item in time order, for an outsider also of one station. What comes back looks for the sale that its entry names, then for one of the same lot, then for the oldest. What goes back does the same with purchases. Each unit counts once. Of a deal that came back in part, the units and the price are split return by return |
| Limits of a match | At most the idle limit apart, the later one after the earlier one. At one moment what comes in counts first |
| A deal with a friend that is matched again | Its plain part is held against the offers that all other deals leave. All of a gain is `above` |
| Moments of an entry without a time | From the opening of the books, and for what is judged from its start on, up to when it was seen: at that start, after each entry that moves one of its pools or is a deal with its party, at the first moment of an idle limit and at the first one after it, at the first moment at which other offers count, and after each other entry without a time where that one can stand. One at which goods would leave before they came counts only if there is no better one |
| Seen before the start of what is judged | It belongs to another period. For answers about the end it stands at its last moment, and an order that it names itself still counts it |
| Rounds | Every item alone, every two that share pools or parties, then all that hurt alone or the worst pair, whichever is worse, until nothing gets worse. Begun twice. Items whose pools and parties never meet need no pairs |
| `without-friends` | In each round also: for each unknown party, every item turned as is worst if that party leaves, if it never pays, and if neither counts |
| Equal neighbours | Entries that follow each other and are equal but for id and time count as one kind. It does not matter which of them is turned |
| `fewer` `more` | The largest loss and the largest gain of sales in any case, also if another case has the worse result |
| A row with a range of 0 | The entry changes this answer only beside another one |
| `together` | The worst of the rounds, less the sum of the rows of these entries |

### Public totals

`amount` = `line` + `bridge`. A minus sign means that the counter leaves it out, a plus sign that it counts it too.

| `metric` | Unit | Line | From the journal | From the policy |
|---|---|---|---|---|
| `battle_losses` | `ship` | ships written off | −`taken-not-destroyed` −`outside-battles` | −`cause-of-loss` +`kind-of-asset` +`own-account` |
| `credits_earned` | `cr` | sales and services | +`taken-back` −`other-services` +`assets-sold` | −`away-from-exchanges` +`between-members` −`by-faction-orders` −`kind-of-service` +`own-account` |
| `exchange_credits_earned` | `cr` | sales | +`taken-back` | −`away-from-exchanges` +`between-members` −`by-faction-orders` +`own-account` |
| `items_crafted` | `item` | made | −`assets-built` | −`by-facilities` +`own-account` |
| `missions_completed` | `mission` | deals with `revenue:service:mission` | | +`kind-of-service` +`own-account` +`paid-without-credits` |
| `ore_mined` | `item` | mined | | +`own-account` |
| `other_income` | `cr` | services | −`other-services` +`assets-sold` | −`kind-of-service` +`own-account` +`wrecks-sold` |
| `posted_purchases` | `cr` | paid for stock | +`bought-back` | −`away-from-exchanges` +`between-members` +`own-account` −`tax-and-fee` |
| `posted_sales` | `cr` | sales | +`taken-back` | −`away-from-exchanges` +`between-members` +`own-account` |
| `ships_lost` | `ship` | ships written off | −`taken-not-destroyed` | −`cause-of-loss` +`kind-of-asset` +`own-account` |
| `time_played` | `s` | hours except `offline` | | +`hours-not-recorded` |
| `trades_completed` | `trade` | deals in goods | +`taken-back` −`resting-orders` | −`away-from-exchanges` +`between-members` −`by-faction-orders` +`own-account` −`several-fills` |

| Word | Counts as |
|---|---|
| `battle` `fight` `pirates` `raid` `war` | Lost in a battle |
| `accident` `collision` `decay` `self-destruction` `starvation` | Destroyed, not in a battle |
| `boarding` `capture` `given-up` `robbery` `seizure` `theft` | Taken, not destroyed |
| any other cause, or none | `cause-of-loss` |
| `fare` `mission` `rescue` `salvage` | A service that the counter sees |
| plain `revenue:service` | `kind-of-service` |
| any other service | `other-services` |
| A lot named `ship` and a sign that is no letter, or an item of `public.ships` | A ship. If that list is given, nothing else is one |

`cause-of-loss`, `kind-of-asset` and `kind-of-service` are asked for only if the journal holds such a case.

## What it cannot say

| Question | Why not |
|---|---|
| What would it cost to replace what was used? | `replacement` is `null` with a note until the program for section [500](../STANDARD.md#500--statement-of-replacement-and-growth) is joined |
| Was a write-off too high? | A write-off that nobody needed makes this result worse and the next one better. The books keep the amount and not the bids of that day |
| What did a cheap ship from a friend save? | It counts when the ship is sold, lost or given away, and not with its wear |
| What would a sale be without a purchase that came back before the sale was booked? | Its entry shows only the return. The note `not-followed` names it |
| Would a pool be written down in another case? | The write-down of the books stays, and the bids are not asked again for each case |
| Would two deals be a round trip in another case? | A [round trip](#doubts) is looked for in the books as they are |
| What would a dear purchase from a friend be worth in another case? | Its price is tested once, as booked. A cheap one is tested again |
| Which of two friends' deals does a bid serve in another case? | Each bid and each ask serves the deals in the order of the books. A deal that falls away frees nothing for the others |
| What did a correction without a record do to the units of a deal? | The pools are worked out again, and the matching takes the units that a record shows |
| Is a job worth its cost if nobody said what it makes? | `untestedCost` is `null`, and the row is there |
| Does the game make a customer pay? | Neither file says it. Each claim on an independent party counts as one that nobody enforces |
| Is what a trip has cost so far, or a policy paid ahead, still worth something? | No count asks for them. A right without a lot stays `missing`, because nothing names it |
| Who controls the group, when did somebody join, what did pilots do for themselves? | Neither file says it. `notKept` of each list names all such questions |
