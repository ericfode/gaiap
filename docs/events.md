# Events

Say what happened. `gaiap book` works out every cost by the [standard](../STANDARD.md) and writes the journal.

```mermaid
flowchart LR
  E["what happened<br/>gaiap-event/1"] --> B{{"gaiap book"}}
  P["policy"] --> B
  B --> J["journal with every cost<br/>gaiap-ledger/2"]
  J --> C["close"] & F["flows"] & S["seal"]
```

```sh
gaiap book EVENTS.ndjson POLICY.json > journal.ndjson
gaiap book --prior journal.ndjson EVENTS.ndjson POLICY.json >> journal.ndjson
```

| You want to | Look at |
|---|---|
| Find the event for something that happened in the game | [Event finder](../examples/book/README.md#event-finder) |
| See a rule of the standard with its numbers | [Worked examples](../examples/book/README.md#worked-examples) |
| Read ten days of a whole faction | [Lantern](../examples/lantern/README.md) |
| Check a file before you book it | [Schema](../schema/event-v1.schema.json) |

## The machine in one picture

Boxes hold value. Arrows are kinds of events.

```mermaid
flowchart LR
  X(("outside"))
  M["money"]
  D["claims and debts"]
  G["goods"]
  L["open work<br/>job, trip, shipment"]
  A["ships, stations,<br/>rights"]
  K["costs"]
  X -- "sell, earn" --> M
  X -- "gain" --> G
  M -- "buy" --> G
  M -- "buy" --> A
  M -- "spend" --> L
  M -- "spend" --> K
  M -- "pay" --> D
  D -- "collect" --> M
  G -- "use" --> L
  L -- "yield" --> G
  L -- "yield" --> A
  L -- "close" --> K
  G -- "sell, use, lose, impair" --> K
  G -- "begin" --> A
  A -- "wear, lose" --> K
```

## One event

```json
{"format":"gaiap-event/1","entity":"lantern","source":"books","epoch":"s1","id":"fill-2","kind":"sell",
 "effectiveMs":"900","observedMs":"901","admittedMs":"905","revision":1,"corrects":null,"evidence":["receipt-42"],
 "at":{"place":"aurora","purpose":"guest-water","actor":"pilot-1","party":"kestrel"},
 "data":{"goods":[{"item":"water","units":"4","amount":"6000"}],"charges":[{"as":"fee","amount":"200"}],
         "by":[{"as":"cash","place":"treasury"}]}}
```

| Field | Says |
|---|---|
| `id` | One name for one thing that happened. The same line twice counts once |
| `effectiveMs` | When it happened. `null` if nobody knows |
| `observedMs`, `admittedMs` | When it was seen, and when it entered the books |
| `revision`, `corrects` | 1 and `null` at first. A correction counts up and names the version before it |
| `evidence` | Receipts. Without one, the entry is `asserted` and closes no [open line](#what-nobody-can-explain) |
| `at` | Where, for what, by whom, with whom, and which lot. It holds for every line that says nothing else. A `count`, a `gap`, an `impair` and `shrinkage` name no `actor`: who looks, or gives up looking, did not do it ([108](../STANDARD.md)) |
| `data` | The lines of this kind. Every kind also takes `basis` and `note`. A note stays with the event: the journal does not carry it |

Amounts are whole centi-credits, units are whole numbers, both as text. `basis` is a word of the [journal format](formats.md) or `uncertain`. Without a receipt nothing is `observed` or `agreed`.

## The 24 kinds

| You want to say | Kind | Its lines, needed ones in bold |
|---|---|---|
| This is what we had when the books began | [`open`](#open) | balances goods plant into |
| We bought, for money, on credit or for other goods | [`buy`](#buy) | goods plant give charges by back to total |
| We sold goods or an asset | [`sell`](#sell) | **by** goods plant services charges from total |
| We finished a service | [`earn`](#earn) | **services by** charges total |
| We got something without paying | [`gain`](#gain) | **how** goods plant to |
| Own things changed their place | [`move`](#move) | goods plant cash from to |
| Something starts that will take time | [`begin`](#begin) | **as** goods cash from makes recipe with committed promised claimed exposed dueMs evenly life residual |
| Goods were used up | [`use`](#use) | **goods** from into |
| A cost was paid or is now owed | [`spend`](#spend) | **by** into back |
| Work brought something | [`yield`](#yield) | how goods plant used into left final to |
| It is over | [`close`](#close) | to cash into |
| Its terms changed | [`amend`](#amend) | makes pledged committed promised claimed exposed dueMs evenly life residual |
| Part of its life is used up | [`wear`](#wear) | **units** into |
| Money came in for something else than a sale | [`collect`](#collect) | **from to** |
| Money went out for something else than a cost | [`pay`](#pay) | **from to** |
| One claim or debt became another | [`apply`](#apply) | **from to** |
| Something was destroyed, stolen or given up | [`lose`](#lose) | **cause** goods plant cash from |
| Something is worth less than it cost | [`impair`](#impair) | goods plant claims cause |
| Pilots spent hours, tokens or dollars | [`work`](#work) | time spent imputed |
| A result was reached | [`achieve`](#achieve) | **results** |
| We counted | [`count`](#count) | goods cash |
| Something is there, or gone, and nobody knows why | [`gap`](#gap) | **how** goods cash |
| That event was wrong | [`void`](#void) | |
| None of these | [`post`](#post) | **moves** |

## Lines

| Line | Says | Example |
|---|---|---|
| goods | Which item, how many, for how much | `{"item":"water","units":"4","amount":"6000"}` |
| plant | One asset under its own name, with its life | `{"lot":"ship-1","item":"hauler","amount":"30000","life":{"in":"jumps","units":"100"},"residual":"6000"}` |
| `by`, `back`, `from`, `to`, `balances`, `claims` | A [money word](#money-words), and whose or which | `{"as":"payable","lot":"rent-1","party":"yard","amount":"1200","dueMs":"5000"}` |
| `into`, `charges` | A [cost word](#cost-words), or the lot that takes the cost | `{"as":"fuel"}`, `{"to":"job-1","as":"fee"}` |
| `services` | Any word for what you did | `{"as":"repair","amount":"3000"}` |
| `cash` | A till | `{"place":"treasury","amount":"900"}` |
| `cash` of a `move` | Also where it goes, if not with the goods | `{"place":"wallet:pilot-1","amount":"900","to":{"place":"treasury"}}` |
| `from`, `to` of goods | A place or a lot | `{"place":"aurora"}`, `{"lot":"job-1"}` |

| You write | It means |
|---|---|
| `"amount":"9600"` | 96.00 cr |
| No `amount` | The rest. Several such lines [share it](#how-a-cost-is-found) |
| `"amount":null` | Nobody knows. The units are unpriced |
| `"amount":"0"` on what you buy | [It came for nothing](../examples/book/cases/303-for-nothing.ndjson), so it is unpriced too. In `open` it says that the books carry it at zero |
| `"weight":"8"` on a cost | Its part of what is shared: 8 runs, 8 hours |
| `"weight":"8000"` on an asset, a service or `kind` | 80.00 cr: what its materials cost, its posted price, or what the trip earned |
| `"weight":"0"` on an asset | Nobody can say what it is worth. It takes no share and is unpriced |
| `weight` on goods | Refused. What you think goods are worth is no price |
| `"dueMs":"95000","evenly":"300"` | It falls due then, and until then 3.00 cr [build up](#what-builds-up-with-time) |
| `"of":"count-1"` | This explains part of what `count-1` could not |
| `"of":"fill-2"` on goods or a ship | They [come back](#it-comes-back) from that sale, gift or loss |

### Names on a line

A line may name its own place, item, lot, purpose, actor and party, as far as its [accounts](../STANDARD.md) take them. A name without room is refused.

| You want to say | Write |
|---|---|
| Two costs of one event had two purposes | `{"as":"fuel","purpose":"safety"}` on the line |
| With whom, by whom or what for cash moved | The name in `at`. Cash has only a place, and the entry keeps all of `at` |
| Somebody else carried what you bought | The freight as a [`spend`](#spend) `into` `stock`, with that party in `at` |
| A debt has parts that fall due on two days | Two lots. One lot has one `dueMs`, and [`amend`](#amend) changes it |
| Where something comes from or goes to | `from` and `to`, for all lines without a place of their own. If nothing leaves or reaches there, the event is refused |

### Where things are

A store, a locker and the hold of a ship each have a pool of their own. What comes back, and which deals belong together, is asked for the whole station, with its lockers and its docked ships ([108](../STANDARD.md)).

```mermaid
flowchart LR
  subgraph A["Aurora"]
    S["the store<br/>aurora"]
    L["a locker<br/>locker-1"]
    H["a docked ship<br/>hold:pilot-1"]
  end
  A <== "a trip" ==> B["Borealis"]
  S <-- "a move" --> H
  L <-- "a move" --> H
```

| A place in the policy | Its station |
|---|---|
| `kind` is `station` | It is one |
| It lies below a station: a store, a locker, a bunker | That station |
| `kind` is `ship`, or it lies below a ship or a pilot: a hold, a tank, a bag | The one in `at.place` of the event. If no station stands there, nobody knows |
| Anything else | The place itself |

So write the station in `at.place`, and the hold in `from` or `to`:

```text
"at":{"place":"aurora","party":"vega"},"data":{"goods":[{"item":"water","units":"10","amount":"9600"}],"to":{"place":"hold:pilot-1"},…
```

| An event at a station | Then |
|---|---|
| Puts goods into a hold: loaded, bought, dug, landed | They leave the station with the ship, for what they cost now |
| Takes goods out of a hold: unloaded, sold, used, lost | They have [come back](#how-a-cost-is-found) to this station |
| Names no station, only the hold | Nothing has left or come back |

| [10 crates cost 100.00 cr](../examples/book/cases/308-sold-from-the-hold.ndjson) at Aurora and go into a hold. A trip to Borealis costs 8.00 cr. Then they are sold out of the hold | Cost of sales | Freight |
|---|---|---|
| At `aurora` | 100.00 | 8.00 |
| At `borealis` | 100.00 + 8.00 = 108.00 | 0.00 |
| At a place that nobody names | 108.00 | 0.00 |

### Money words

| Assets | Debts | Owners | Income | Unknown |
|---|---|---|---|---|
| `cash` → `asset:cash`<br/>`escrow` → `asset:restricted`<br/>`receivable` → `asset:receivable`<br/>`allowance` → `asset:allowance`<br/>`advance` → `asset:advance`<br/>`lent` → `asset:lent`<br/>`right` → `asset:right` | `payable` → `liability:payable`<br/>`deposit` → `liability:deposit`<br/>`unearned` → `liability:unearned`<br/>`tax` → `liability:tax`<br/>`borrowed` → `liability:borrowed`<br/>`interest` → `liability:interest`<br/>`declared` → `liability:declared`<br/>`provision` → `liability:provision` | `contributed` → `equity:contributed`<br/>`distributed` → `equity:distributed` | `support` → `revenue:support`<br/>`grant` → `revenue:grant`<br/>`recovery` → `revenue:recovery`<br/>`gain` → `revenue:gain` | `gap` → `equity:unidentified` |

### Cost words

| Making and selling | Losses | Finance and state | Given away |
|---|---|---|---|
| `goods` → `expense:goods`<br/>`fuel` → `expense:fuel`<br/>`supplies` → `expense:supplies`<br/>`upkeep` → `expense:upkeep`<br/>`labor` → `expense:labor`<br/>`fee` → `expense:fee`<br/>`freight` → `expense:freight`<br/>`premium` → `expense:premium`<br/>`wear` → `expense:wear`<br/>`idle` → `expense:idle` | `waste` → `expense:waste`<br/>`loss` → `expense:loss`<br/>`shrinkage` → `expense:shrinkage`<br/>`disposal` → `expense:impairment:disposal`<br/>`credit` → `expense:credit` | `interest` → `expense:interest`<br/>`tax` → `expense:tax`<br/>`penalty` → `expense:penalty` | `aid` → `expense:aid`<br/>`distributed` → `equity:distributed`<br/>`other` → `expense:other` |

| Instead of a cost word | The cost |
|---|---|
| `"to":"job-1"` | Joins the lot |
| `"as":"stock","item":"ore"` | Joins the goods on the shelf |
| `"as":"kind"` | Leaves a lot by what it was: fuel as fuel, fees as fees |

In `services`, `interest`, `support`, `grant`, `unearned` and `deposit` have accounts of their own. Every other word is a service: `repair` → `revenue:service:repair`. After any word you may add a detail: `fee:listing` → `expense:fee:listing`.

### Gifts

What a gift is called depends on the other side ([312](../STANDARD.md)). The `parties` of the policy say who that is.

| The other side | Gives you | Gets from you |
|---|---|---|
| Your own circle: `self`, `member`, `related` | `contributed` | `distributed` |
| Outside: `independent`, `autonomous`, `authority` | `support`, `grant` | `aid` |
| Nobody knows: no name, `unknown`, or not in the list | `contributed`, `grant` | `aid` |

| | |
|---|---|
| Somebody joins or leaves | The policy is asked when an event enters the books. What stands in `--prior` is not judged again. A run without `--prior` judges every event by the policy of today |
| Somebody buys shares of the group | They have a right to a part of it now, so the policy calls them `related` ([101](../STANDARD.md)). Their money is `contributed`, what they get is `distributed` |
| The policy has no `parties` | Every name is good for every word. Only support and distributions without a name are refused |
| The other side gets back what it gave within a week | It was [a loan](#it-goes-back-to-its-giver), no gift |
| Somebody cannot pay what they owe you | No gift either. Giving up a claim is a cost, whoever owed it: `spend` `by` the claim `into` `credit` ([310](../examples/book/cases/310-nobody-pays.ndjson)) |

A friend gets no more than the goods would still have brought. The rest is a loss of the group.

| 10 plates that cost 80.00 cr go to a friend for nothing | `distributed` | `expense:impairment:price` |
|---|---|---|
| The bids take all 10 at 1.00 cr | 10.00 | 80.00 − 10.00 = 70.00 |
| The bids take 4 at 1.00 cr. Nobody bids for the other 6 | 4.00 + 48.00 = 52.00 | 32.00 − 4.00 = 28.00 |
| The bids take all 10 at 1.00 cr. The last sale there had paid 5 % of fee and tax | 10.00 − 0.50 = 9.50 | 80.00 − 9.50 = 70.50 |
| Nobody bids | 80.00 | |
| The bids take all 10 at 9.00 cr | 80.00 | |

| What it would have brought | |
|---|---|
| Fee and tax | Come off at the rate that the last own sale at the place of the bid had paid ([306](../STANDARD.md)). A sale of the same moment does not count. No sale there yet: nothing comes off |
| The way to the bid | Nothing comes off, because no record says what it costs. So the friend got this much at most |
| What no bid covers | Its cost, marked `allocated`: nobody tested it. What a bid tested is `estimated` |
| [Two gifts](../examples/book/cases/312-two-gifts.ndjson) and one bid | The bid serves each of its units once, the earlier gift first ([403](../STANDARD.md)). So two gifts of 10 give the same as one of 20. A later look at the place starts anew |
| Part of a gift [comes back](#it-comes-back) | What stays away is tested as a gift of its own, and the bids that it no longer needs are free for later gifts |
| A claim on somebody else | All of it, marked `allocated`: nobody tested whether it would have been paid |

## Lots

A lot is one job, trip, shipment, order, claim, ship or right. It begins, gathers goods, money and cost, and ends.

```mermaid
flowchart LR
  F["free<br/>held:free"] -- begin --> W["set aside<br/>held:reserved"]
  W -- "use: a run starts" --> R["in the job<br/>held:job"]
  R -- "yield: a run ends" --> D["made into something<br/>out:spent"]
  W -- "close: cancelled" --> F
  R -- "close: cancelled" --> L["wasted<br/>out:lost"]
```

| `begin` `as` | For | Goods wait as | Goods used become | Cost gathers in | What it brings came as |
|---|---|---|---|---|---|
| `job` | Crafting, refining, recycling | `held:reserved` | `held:job` | `asset:wip` | `in:made` |
| `run` | A trip: mining, hunting, hauling, searching | `held:transit` | `out:used` | `asset:wip` | `in:mined` |
| `build` | A station, facility or ship under construction | `held:reserved` | `out:spent` | `asset:plant` | `in:made` |
| `parcel` | Goods with a carrier or in someone's locker | `held:away` | `out:used` | `asset:wip` | landed |
| `bid` | A buy order | `held:reserved` | | | |
| `ask` | A sell order | `held:reserved` | | | |
| `reserve` | Goods or money kept for a purpose | `held:reserved` | | | |
| `contract` | A promise of either side | `held:reserved` | | | |
| `claim` | An insurance claim | `held:reserved` | | | |
| `custody` | Goods of others in your hands | `held:custody` | | | |
| `plant` | A drone, beacon or module put to use | `held:service` | `out:spent` | `asset:plant` | `in:salvaged` |
| `right` | A permit or berth that ends | | | `asset:right` | |
| `prepaid` | A policy or fee paid ahead | | | `asset:advance` | |

Every open job, trip, order and shipment leaves a mark in `memo:open`, so that the [close](formats.md) can list it with its age. It goes when the lot ends.

| `begin` can also say | Example | The mark | It goes |
|---|---|---|---|
| What a job or a building site gives if all goes well | `"makes":[{"item":"plate","units":"10"}]` | 10 plates in `memo:open:product` | With each `yield`, and at the end. A [count](#count-a-job) sets it to what is still to come |
| By which recipe | `"recipe":"plate-2"` | The plates wait in `memo:open:product:plate-2` | With the plates |
| What it still costs | `"committed":"500"` | 5.00 cr in `memo:committed` | With each payment that names the lot in `at`, and at the end |
| Which ship or machine does it | `"with":"ship-1"` | One for `ship-1` in `memo:open:busy` | When the job or trip ends, or the ship is lost |

These marks are neither stock nor cost. They are there so that a report can test a job by what its products would bring ([306](../STANDARD.md)), and find ships that nobody flies ([607](../STANDARD.md)). `amend` states anew what is still to come.

### What builds up with time

Interest, a berth and pay for staying grow evenly from day to day ([310](../STANDARD.md), [302](../STANDARD.md), [314](../STANDARD.md)). Say once, in `evenly`, how much it will be from this event until `dueMs`.

```mermaid
flowchart LR
  A["The event says it:<br/>evenly 10.00, due in 10 days"] -- "4 days" --> B["10.00 × 4 ÷ 10<br/>= 4.00 have built up"] -- "6 days" --> C["dueMs:<br/>all 10.00"]
```

| You agreed on | Say it with | When some of it has built up, book |
|---|---|---|
| [Interest of 10.00 cr](../examples/book/cases/310-loan.ndjson) on what you lend | `lent`, `"evenly":"1000"` | `earn` `interest` `by` `receivable` |
| Interest on what you borrow | `borrowed` | `spend` `by` `interest` `into` `interest` |
| [A berth for 30 days](../examples/book/cases/302-berth.ndjson), and 60.00 cr came in ahead | `unearned`, `"evenly":"6000"` | `earn` `berth` `by` `unearned` |
| [A hauler of 84.00 cr](../examples/book/cases/314-stay.ndjson) for a pilot who stays 28 days | `begin` `as` `contract`, `"committed":"8400","evenly":"8400"` | `spend` `by` `payable` `into` `labor` |
| A berth that you paid ahead | `begin` `as` `right` or `prepaid`, with a `life` | [`wear`](#wear) |

The books keep the figure in `memo:life:evenly`, beside the date in `memo:due`. They book nothing for it by themselves. A report can work out what has built up, and list what nobody has booked.

| Then | The terms |
|---|---|
| [`amend`](#amend) says `evenly` again | Start anew with this event. Book first what had built up before. `0` ends them |
| [`amend`](#amend) says only `dueMs` | The same amount since the same start, until the new date |
| The claim or debt is paid, or the lot ends | Are over |
| A second part has terms of its own | Need a second lot. One lot has one `evenly` and one `dueMs` |

## Each kind and its moves

The examples leave out the header. Each happens after the one before, and together they are one story that [`tests/book.py`](../tests/book.py) runs. The last column shows what the example gives. A row without a number is not part of the example.

| Word in a table | Stands for |
|---|---|
| *money* | The account of the money word |
| *cost* | The account of the cost word, or of the lot that takes it |
| *income* | The account of the service word |
| *state* | Where the goods are: free, or inside a lot |
| *till* | `asset:cash`, or `asset:restricted` for the money of a lot |

### `open`

```json
{"id":"start","kind":"open","data":{"balances":[{"as":"cash","place":"treasury","amount":"100000"}],"goods":[{"item":"water","units":"20","amount":"20000","place":"aurora"},{"item":"fuel","units":"100","amount":"5000","place":"aurora"},{"item":"ore","units":"40","amount":"8000","place":"foundry"}],"plant":[{"lot":"ship-1","item":"hauler","place":"aurora","amount":"30000","life":{"in":"jumps","units":"100"}}]}}
```

| What | From | To | Here |
|---|---|---|---|
| Money and claims | `equity:opening` | *money* | 1,000.00 cr |
| Debts and allowances | *money* | `equity:opening` | |
| Cost of goods | `equity:opening` | `asset:stock` | 330.00 cr |
| Goods | `in:opening` | *state* | 20 water, 100 fuel, 40 ore |
| Cost of an asset | `equity:opening` | `asset:plant` | 300.00 cr |
| Its wear so far | `asset:wear` | `equity:opening` | |
| The asset | `in:opening` | `held:service` | 1 hauler |
| Cost already inside a lot | `equity:opening` | *cost* | |

### `buy`

Charges of the purchase are part of the cost ([303](../STANDARD.md)): `fee`, `tax` and `freight`. Tell any other cost as [`spend`](#spend).

```json
{"id":"fill-1","kind":"buy","at":{"place":"aurora","party":"vega","purpose":"guest-water"},"data":{"goods":[{"item":"water","units":"10","amount":"9600"}],"charges":[{"as":"fee","amount":"100"},{"as":"tax","amount":"300"}],"by":[{"as":"cash","place":"treasury"}]}}
```

| What | From | To | Here |
|---|---|---|---|
| Price and charges | *money* | `asset:stock`, `asset:plant` | 100.00 cr |
| What comes back at once | *money* | *money* | |
| Goods | `in:bought` | *state* | 10 water |
| Goods given in return, their cost | `asset:stock`, `asset:plant` | `asset:stock`, `asset:plant`, *money* | |
| Goods given in return. If `of` names a gap, they had been missing | *state*, `out:missing` | `out:sold` | |
| More money back than they cost | `revenue:goods`, `revenue:gain` | *money* | |
| The same when the game made the swap, and `by` says `grant` | `revenue:grant` | *money* | |
| Goods found before (`of` the gap) | `in:bought` | `in:found` | |
| They are no longer unpriced | *state* | `in:found` | |

What this party had bought or got from you [comes back](#it-comes-back) at its old cost. What you give in return to who sold it to you [goes back](#it-goes-back-to-its-seller).

### `sell`

```json
{"id":"fill-2","kind":"sell","at":{"place":"aurora","party":"kestrel","purpose":"guest-water"},"data":{"goods":[{"item":"water","units":"4","amount":"6000"}],"charges":[{"as":"fee","amount":"200"}],"by":[{"as":"cash","place":"treasury"}]}}
```

| What | From | To | Here |
|---|---|---|---|
| Price of goods | `revenue:goods` | *money* | 60.00 cr |
| Price of a service in the bundle | *income* | *money* | |
| Price of a ship, facility or right, up to its carrying amount | `asset:plant`, `asset:right` | *money* | |
| Price above it | `revenue:gain` | *money* | |
| Carrying amount the price does not cover | `asset:plant`, `asset:right` | `expense:impairment` | |
| Charges | *money* | *cost* | 2.00 cr |
| Cost of the goods, 4 × 300 ÷ 30 | `asset:stock` | `expense:goods` | 40.00 cr |
| The goods or the asset | *state* | `out:sold` | 4 water |

What this party had sold you within a week was no purchase. It [goes back](#it-goes-back-to-its-seller) at the price it came for, and only the difference counts.

### `earn`

```json
{"id":"repair-1","kind":"earn","at":{"place":"aurora","party":"vega","purpose":"guest-water","lot":"bill-1"},"data":{"services":[{"as":"repair","amount":"3000"}],"by":[{"as":"receivable","dueMs":"90000"}]}}
```

| What | From | To | Here |
|---|---|---|---|
| Services | *income* | *money* | 30.00 cr |
| Charges | *money* | *cost* | |

### `gain`

`how` is `mined`, `salvaged`, `looted`, `given`, `contributed` or `recovered`. Only what an owner contributes has a stated cost.

```json
{"id":"gift-1","kind":"gain","at":{"place":"foundry","party":"kestrel"},"data":{"how":"given","goods":[{"item":"gas","units":"5","amount":null}]}}
```

| What | From | To | Here |
|---|---|---|---|
| Goods or assets | `in:mined`, `in:salvaged`, `in:looted`, `in:given` | *state* | 5 gas, 5 unpriced gas |
| Stated cost of what an owner contributes | `equity:contributed` | `asset:stock`, `asset:plant` | |
| Goods you had lost (`of` the loss), at the cost of that time | `revenue:recovery` | `asset:stock` | |

What this party had bought or got from you [comes back](#it-comes-back) at its old cost. Leave its amount out.

### `move`

A place, a hold, a wallet and a lot are all places to be.

```json
{"id":"carry-1","kind":"move","at":{"actor":"pilot-1","purpose":"haul"},"data":{"goods":[{"item":"water","units":"5"}],"from":{"place":"aurora"},"to":{"place":"borealis"}}}
```

| What | From | To | Here |
|---|---|---|---|
| Cost of goods and modules | `asset:stock`, `asset:plant` | `asset:stock`, `asset:plant` | 50.00 cr |
| Goods, modules, ships | *state* | *state* | 5 water |
| Wear of a ship goes along | `asset:wear` | `asset:wear` | |
| Money | *till* | *till* | |
| The price that one member pays another | *till* | *till* | |
| Goods missed before (`of` the gap), their cost | `equity:unidentified` | `asset:stock` | |
| Those goods | `out:missing` | *state* | |
| Goods of others come `to` their lot | `custody:owner` | `held:custody` | |
| Goods of others leave it | `held:custody` | `custody:owner` | |

A price inside the own books is no income. It stays in the same entry as the goods, so that you can look it up ([317](../STANDARD.md)):

```text
"goods":[{"item":"water","units":"2"}],"from":{"place":"aurora"},"to":{"place":"hold:pilot-1"},
"cash":[{"place":"wallet:pilot-1","amount":"900","to":{"place":"treasury"}}]
```

### `begin`

What waits for an order, a contract or a job stays in the pool of its place ([303](../examples/book/cases/303-set-aside.ndjson)). Only a trip, a shipment or a locker takes its cost along.

```json
{"id":"queue-1","kind":"begin","at":{"lot":"job-1","place":"foundry","purpose":"plates","actor":"pilot-2"},"data":{"as":"job","goods":[{"item":"ore","units":"30"}],"cash":[{"place":"treasury","amount":"900"}],"from":{"place":"foundry"},"makes":[{"item":"plate","units":"10"}]}}
```

| What | From | To | Here |
|---|---|---|---|
| Goods that wait, travel or become an asset | *state* | *state* | 30 ore |
| Cost of those that travel or become an asset | `asset:stock` | `asset:stock`, `asset:plant` | |
| Money set aside | `asset:cash` | `asset:restricted` | 9.00 cr |
| Price of a right or a policy | `asset:cash` | `asset:right`, `asset:advance` | |
| Goods of others | `custody:owner` | `held:custody` | |
| Mark of an open lot | `memo:contra` | `memo:open` | 1 lot |
| What a job or a building site will give, `makes` | `memo:contra` | `memo:open` | 10 plate |
| Mark of the ship or machine, `with` | `memo:contra` | `memo:open` | |
| Stated promises and exposures | `memo:contra` | `memo:committed`, `memo:promised`, `memo:claimed`, `memo:exposed` | |

Goods that lie on a shelf under the name of the new lot go into it, such as a drone that is put to use: `"goods":[{"item":"drone","units":"1","lot":"drone-1"}]`.

### `use`

Without `into`, the lot in `at` takes the cost.

```json
{"id":"start-1","kind":"use","at":{"lot":"job-1","actor":"pilot-2"},"data":{"goods":[{"item":"ore","units":"30"}],"from":{"lot":"job-1"}}}
```

| What | From | To | Here |
|---|---|---|---|
| Cost, 80 × 30 ÷ 40 | `asset:stock` | *cost* | 60.00 cr |
| Goods into a job | *state* | `held:job` | 30 ore |
| Goods into anything else | *state* | `out:used`, `out:spent`, `out:given`, `out:lost` | |
| Goods missed before (`of` the gap), their cost | `equity:unidentified` | *cost* | |
| Those goods | `out:missing` | `out:used`, `out:spent`, `out:given`, `out:lost` | |

A gift to who sold or gave it to you [goes back](#it-goes-back-to-its-seller). It leaves at the price it came for.

### `spend`

```json
{"id":"fee-1","kind":"spend","at":{"lot":"job-1","party":"yard"},"data":{"by":[{"as":"escrow","amount":"900"}],"into":[{"to":"job-1","as":"fee"}]}}
```

| What | From | To | Here |
|---|---|---|---|
| What was paid or is owed | *money* | *cost* | 9.00 cr |
| What comes back at once | *money* | *money* | |

### `yield`

Say `final`, or say in `left` how much of the lot is still to come.

| This event brings | `left` counts |
|---|---|
| Goods, or one asset | Units |
| Several assets, each with a `weight` | The same weights |
| Goods and other things together | Not possible. Give each an event of its own |

```json
{"id":"plates-1","kind":"yield","at":{"lot":"job-1","actor":"pilot-2"},"data":{"goods":[{"item":"plate","units":"10"}],"final":true}}
```

| What | From | To | Here |
|---|---|---|---|
| Cost of the lot, shared over what came, 60 + 9 | `asset:wip`, `asset:plant` | `asset:stock`, `asset:plant` | 69.00 cr |
| Part of it that no product takes | `asset:wip`, `asset:plant` | *cost* | |
| What came | `in:made`, `in:mined`, `in:looted`, `in:salvaged`, `in:given` | *state* | 10 plate |
| Inputs of the finished runs | `held:job` | `out:spent` | 30 ore |
| Inputs named in `used`, their cost | `asset:stock` | *cost* | |
| Those inputs | *state* | `held:job`, `out:used`, `out:spent` | |
| Own goods that landed, their cost | `asset:stock` | `asset:stock` | |
| Those goods | *state* | *state* | |
| An asset taken apart | `held:service` | `out:spent` | |
| Marks of what has come and of a lot that ends | `memo:open`, `memo:committed`, `memo:promised`, `memo:claimed`, `memo:exposed` | `memo:contra` | 10 plate, 1 lot |

### `close`

What still lies in the lot goes back. Cost that is left needs an `into`.

```json
{"id":"list-1","kind":"begin","at":{"lot":"ask-1","place":"aurora","purpose":"guest-water"},"data":{"as":"ask","goods":[{"item":"water","units":"5"}],"from":{"place":"aurora"}}}
{"id":"unlist-1","kind":"close","at":{"lot":"ask-1"},"data":{"to":{"place":"aurora"}}}
```

| What | From | To | Here |
|---|---|---|---|
| Goods still in the lot | *state* | *state* | 5 water |
| Their cost, if they had travelled | `asset:stock` | `asset:stock` | |
| Money still set aside | `asset:restricted` | `asset:cash` | |
| Cost so far | `asset:wip`, `asset:plant` | *cost* | |
| Goods already inside a job | `held:job` | `out:lost`, `out:used`, `out:given` | |
| Goods of others go back | `held:custody` | `custody:owner` | |
| An asset, right or policy ends, what is left of its cost | `asset:plant`, `asset:right`, `asset:advance` | *cost* | |
| The asset | `held:service` | `out:used`, `out:given`, `out:lost`, `held:job`, `held:free` | |
| Marks of the lot | `memo:open`, `memo:committed`, `memo:promised`, `memo:claimed`, `memo:exposed` | `memo:contra` | 1 lot |

### `amend`

The ship will last 60 more jumps and then bring 60 cr.

```json
{"id":"survey-1","kind":"amend","at":{"lot":"ship-1"},"data":{"life":{"in":"jumps","units":"60"},"residual":"6000"}}
```

| What | From | To | Here |
|---|---|---|---|
| A figure rises. What an asset will still be worth stands in `memo:life:end`, what [builds up evenly](#what-builds-up-with-time) in `memo:life:evenly` | `memo:contra` | `memo:committed`, `memo:promised`, `memo:claimed`, `memo:exposed`, `memo:due`, `memo:life`, `memo:open` | 60.00 cr |
| A figure falls | `memo:committed`, `memo:promised`, `memo:claimed`, `memo:exposed`, `memo:due`, `memo:life`, `memo:open` | `memo:contra` | 40 jumps |
| Something is `pledged` for a debt or a claim | `memo:contra` | `memo:exposed`, `memo:claimed` | |

| What stands behind `loan-1` ([310](../STANDARD.md)) | Say | The mark | It goes |
|---|---|---|---|
| Your ship, behind your debt | `"pledged":["ship-1"]` | One for `ship-1` in `memo:exposed:pledge:loan-1` | When the debt is settled, or the ship is gone |
| Something of theirs, behind your claim | `"pledged":["their-hauler"]` | One for `their-hauler` in `memo:claimed:pledge:loan-1` | When the claim is settled |
| Something else from now on | The new list, `[]` for nothing | | |

### `wear`

```json
{"id":"trip-5","kind":"wear","at":{"lot":"ship-1","purpose":"haul"},"data":{"units":"5","into":[{"as":"wear"}]}}
```

| What | From | To | Here |
|---|---|---|---|
| Share of the cost, (300 − 60) × 5 ÷ 60 | `asset:wear`, `asset:right`, `asset:advance` | *cost* | 20.00 cr |
| Life used up | `memo:life` | `memo:contra` | 5 jumps |

It takes no more than what is left: day 31 of a permit for 30 days costs nothing ([307](../STANDARD.md)). If the thing lasts longer than you thought, say so with [`amend`](#amend) before its end.

### `collect`

```json
{"id":"paid-1","kind":"collect","at":{"party":"vega","lot":"bill-1"},"data":{"from":[{"as":"receivable"}],"to":[{"as":"cash","place":"treasury","amount":"3000"}]}}
```

| What | From | To | Here |
|---|---|---|---|
| A claim, loan, deposit, advance, gift or contribution | *money* | *till* | 30.00 cr |

### `pay`

```json
{"id":"lend-1","kind":"pay","at":{"party":"vega","lot":"loan-1"},"data":{"from":[{"as":"cash","place":"treasury","amount":"5000"}],"to":[{"as":"lent","dueMs":"95000"}]}}
```

| What | From | To | Here |
|---|---|---|---|
| A debt, loan, deposit, advance or distribution | *till* | *money* | 50.00 cr |

### `apply`

Vega gives a berth instead of 20 cr of the loan.

```json
{"id":"swap-1","kind":"apply","at":{"party":"vega"},"data":{"from":[{"as":"lent","lot":"loan-1","amount":"2000"}],"to":[{"as":"right","lot":"berth-1"}]}}
```

| What | From | To | Here |
|---|---|---|---|
| One claim or debt becomes another | *money* | *money* | 20.00 cr |

### `lose`

A loss needs `evidence`, such as the private log ([309](../STANDARD.md)).

| No record shows what somebody calls a loss | Write |
|---|---|
| At first | A [`gap`](#gap): it is [missing](../examples/book/cases/309-robbed.ndjson) |
| Then the log turns up | The `lose`, with `of` on the goods, or with the `lot` of the ship |
| It never does | `lose` with `"cause":"shrinkage"`, on the day on which you give up |

An insurance payment is a `collect` from `recovery`. It never makes the loss smaller. If the goods come back after it, the payment is a debt again: `apply` from `payable` to `recovery`.

```json
{"id":"raid-1","kind":"lose","at":{"place":"foundry","purpose":"plates"},"data":{"cause":"raid","goods":[{"item":"plate","units":"2"}]}}
```

| What | From | To | Here |
|---|---|---|---|
| Cost of the goods, 69 × 2 ÷ 10 | `asset:stock` | `expense:loss`, `expense:shrinkage` | 13.80 cr |
| Carrying amount of an asset | `asset:plant` | `expense:loss`, `expense:shrinkage` | |
| The goods or the asset | *state* | `out:lost` | 2 plate |
| Money | *till* | `expense:loss` | |
| Goods of others | `held:custody` | `custody:owner` | |
| Goods missed before (`of` the gap), their cost | `equity:unidentified` | `expense:shrinkage`, `expense:loss` | |
| Those goods | `out:missing` | `out:lost` | |

### `impair`

```json
{"id":"price-1","kind":"impair","at":{"place":"foundry"},"data":{"cause":"price","goods":[{"item":"plate","units":"6","amount":"1000"}]}}
```

| What | From | To | Here |
|---|---|---|---|
| Goods for sale | `asset:writedown` | `expense:impairment` | 10.00 cr |
| An asset | `asset:wear` | `expense:impairment` | |
| A job, trip or building site, named in `plant` | `asset:wip`, `asset:plant` | `expense:impairment` | |
| A claim | `asset:allowance` | `expense:credit` | |

What the named units lose is no more than they carry: 6 of 10 plates that cost 80.00 cr can lose 48.00 cr.

### `work`

```json
{"id":"shift-1","kind":"work","at":{"actor":"pilot-1","purpose":"guest-water"},"data":{"time":[{"as":"work","amount":"7200000"},{"as":"wait","amount":"3600000"}],"spent":[{"unit":"tokens","amount":"1200"}]}}
```

| What | From | To | Here |
|---|---|---|---|
| Hours by what the pilot did | `time:available` | `time:work`, `time:travel`, `time:wait`, `time:idle`, `time:offline` | 2 h, 1 h |
| Tokens and dollars spent | `operator:budget` | `operator:spent` | 1,200 tokens |
| Work nobody was paid for, valued | `operator:budget` | `operator:imputed` | |

### `achieve`

```json
{"id":"guests-1","kind":"achieve","at":{"place":"aurora","purpose":"guest-water"},"data":{"results":[{"metric":"guests","amount":"4"}]}}
```

| What | From | To | Here |
|---|---|---|---|
| A result with a receipt | `outcome:measured` | `outcome:achieved` | 4 guests |
| A result that somebody only says | `outcome:measured` | `outcome:claimed` | |

### `count`

The books hold 21 water and 929 cr. `null` units mean that nobody could count.

```json
{"id":"count-1","kind":"count","at":{"place":"aurora"},"data":{"goods":[{"item":"water","units":"20"}],"cash":[{"place":"treasury","amount":"93700"}]}}
```

| What | From | To | Here |
|---|---|---|---|
| Goods missing | *state*, `held:job` | `out:missing` | 1 water |
| Their cost, and that of a job or a site that is gone | `asset:stock`, `asset:plant`, `asset:wip` | `equity:unidentified` | 10.00 cr |
| Goods found | `in:found` | *state* | |
| A ship or machine seen at another place, with its cost and its wear | `held:service`, `asset:plant`, `asset:wear` | `held:service`, `asset:plant`, `asset:wear` | |
| Money missing | *till* | `equity:unidentified` | |
| Money found | `equity:unidentified` | *till* | 8.00 cr |
| What was counted, and how often | `memo:contra` | `memo:counted` | 2 times, 20 water, 937.00 cr |
| Less than at the last count | `memo:counted` | `memo:contra` | |
| Nobody could count | `memo:contra` | `memo:unknown` | |
| Somebody counted after all | `memo:unknown` | `memo:contra` | |
| More is still to come out of a job than the books had | `memo:contra` | `memo:open` | |
| Less is still to come | `memo:open` | `memo:contra` | |

| The count has | Its marks are | So the amount |
|---|---|---|
| `evidence`, such as the answer of the game | `observed` | was checked |
| No `evidence`: [somebody typed it](../examples/book/cases/203-typed-count.ndjson) | `asserted` | was not checked ([203](../STANDARD.md)). The difference is booked all the same |

| Counted | A line says | Why |
|---|---|---|
| A purse, a store, a hold | `{"place":"treasury","amount":"93700"}`, `{"item":"water","units":"20"}` | |
| What an order, a job, a reserve or a posted mission holds | `{"lot":"bid-1","amount":"90000"}`, `{"item":"ore","units":"20","lot":"job-1"}` | It can be [cancelled and taken](../examples/book/cases/302-order-that-is-gone.ndjson), and the purse still agrees ([302](../STANDARD.md)) |
| Ships, facilities, rights and policies, one by one, by their number | `{"item":"hauler","units":"1","lot":"ship-1"}` | |
| [A job in work, a ship under construction](#count-a-job): what is still to come of it | `{"item":"plate","units":"10","lot":"job-1"}`, `{"item":"hauler","units":"1","lot":"slip-1"}` | The game lists what it still makes, not what has gone into it ([203](../STANDARD.md)) |

```mermaid
flowchart LR
  H["there"] -- "count 0, gap" --> M["missing<br/>its cost waits"]
  M -- "count 1, gap, or any<br/>event that uses it" --> H
  H -- "sell, lose, close" --> S["sold, lost, ended"]
  S -- "count 1" --> H
```

| The count says | The books have it | So |
|---|---|---|
| `"1"` | There | Both agree |
| `"1"` | At another place, or at none | It has moved, with its cost, its wear and its modules. So has a ship with goods in it that are seen there |
| `"1"` | Missing | It is back as it was: cost, wear, life and modules. Its line is cleared. This needs `evidence` |
| `"1"` | Sold, lost or ended | It is found, and nobody knows its price |
| `"0"` | There | It is [missing](../examples/book/cases/203-lost-ship.ndjson), with its modules. What is pledged stays pledged |
| `"0"` | At another place, sold, lost, ended or missing | Both agree |

A count without a `place` has looked everywhere. A right stays at its place, and one that has ended is not found again: a new one is a `begin`.

#### Count a job

```mermaid
flowchart LR
  C["a count names<br/>a job or a building site"] --> K{{"What does<br/>the line name?"}}
  K -- "what it makes" --> N{{"Is anything<br/>still to come?"}}
  N -- yes --> L["it is on the list,<br/>with what is to come"]
  N -- no --> G["it is gone"]
  K -- "what waits in it" --> S["goods, as on a shelf"]
  K -- "what is in work" --> A["all of it,<br/>or refused"]
```

| `job-1` still has to give 5 plates. A count says | So |
|---|---|
| `5` plates | Both agree |
| `4` plates | It is there, and 4 are still to come |
| `0` plates, and nothing else is to come | It is [gone](../examples/book/cases/203-job-that-is-gone.ndjson). What waited in it, what was in work, its money and what it had cost are [missing](#what-nobody-can-explain) |
| `0` plates, and slag is still to come | It is there, and only slag is to come |
| `1` hauler at `slip-1`, [where a yard builds it](../examples/book/cases/203-ship-in-the-yard.ndjson) | It is there, under construction |
| The ore that waits in it | It is counted like goods on a shelf |
| Ore that is in work | Only all of it can be counted. No list of the game shows it |
| Something that nobody said it holds or makes | Refused. Say it first in `makes` of a `begin` or an `amend` |
| Something at a place where it did not begin | Refused. A job cannot move. `0` there: both agree |

A missing job comes back as it was, with its cost, its goods and its money: when a count sees it again, when a `gap` finds all of it, or when an event uses it. This needs `evidence`.

### `gap`

A difference that came to light without a count.

```json
{"id":"leak-1","kind":"gap","at":{"place":"aurora"},"data":{"how":"missing","goods":[{"item":"fuel","units":"3"}]}}
```

| What | From | To | Here |
|---|---|---|---|
| Goods missing | *state*, `held:job` | `out:missing` | 3 fuel |
| Their cost, and that of a job or a site that is gone | `asset:stock`, `asset:plant`, `asset:wip` | `equity:unidentified` | 1.50 cr |
| Goods found | `in:found` | *state* | |
| A ship or machine found at another place, with its cost and its wear | `held:service`, `asset:plant`, `asset:wear` | `held:service`, `asset:plant`, `asset:wear` | |
| Money missing | *till* | `equity:unidentified` | |
| Money found | `equity:unidentified` | *till* | |

### `void`

```json
{"id":"toll-1","kind":"spend","at":{"purpose":"haul"},"data":{"by":[{"as":"cash","place":"treasury","amount":"500"}],"into":[{"as":"fee"}]}}
{"id":"toll-2","kind":"void","corrects":"toll-1","data":{}}
```

| What | From | To | Here |
|---|---|---|---|
| Every move of the event, back again | `expense:fee` | `asset:cash` | 5.00 cr |

### `post`

For what has no kind of its own, such as a list of holders. It cannot turn money into goods or a service into time.

```json
{"id":"issue-1","kind":"post","at":{"lot":"series-a"},"data":{"moves":[{"unit":"share:lantern","amount":"100","from":{"account":"holder:outstanding"},"to":{"account":"holder:register","party":"vega"}}]}}
```

| What | From | To | Here |
|---|---|---|---|
| The moves you write | `holder:outstanding` | `holder:register` | 100 lantern |

Finished work can get [another purpose](../examples/book/cases/1001-another-purpose.ndjson) this way. The move goes from an account with the old purpose to the same account with the new one, and `evidence` names the decision ([1001](../STANDARD.md)). What was booked first stays readable.

### Moves that any kind can add

| When | From | To |
|---|---|---|
| More goods leave than the books hold | `in:found` | *state* |
| More money leaves a till than it holds, or a claim or debt falls below zero | `equity:unidentified` | *money* |
| The same on the other side | *money* | `equity:unidentified` |
| Goods leave a pool that was written down | `asset:stock`, `asset:writedown` | `asset:writedown` |
| A worn asset leaves | `asset:plant` | `asset:wear` |
| Goods come back to a station they left, dearer by the trips. Missing goods too, once somebody says that they are there | `asset:stock`, `asset:wip`, `equity:unidentified` | `expense:freight` |
| A [missing](#count) ship, facility, right or job is used after all: its old cost and its money | `equity:unidentified` | `asset:plant`, `asset:right`, `asset:advance`, `asset:wip`, `asset:stock`, `asset:restricted` |
| The asset, and what the job holds | `out:missing` | `held:service`, `held:reserved`, `held:job` |
| What it had lost by wear | `asset:wear` | `asset:plant` |
| A ship or machine is used that [nobody saw come](#what-nobody-saw-begin). A count may have put it on a shelf | `in:found`, `held:free` | `held:service` |
| A claim or debt gets a due date, an asset a life, a promise its amount, an uncertain result its mark, and so does a job that [nobody saw begin](#what-nobody-saw-begin) | `memo:contra` | `memo:due`, `memo:life`, `memo:open` |
| It is settled, used up or over | `memo:due`, `memo:life`, `memo:open`, `memo:committed`, `memo:promised`, `memo:claimed`, `memo:exposed` | `memo:contra` |

## What comes back, and what goes back

Two deals with the same party can be one deal that never was. The books find it by themselves if a week or less lies between them, or as long as `limits.idleMs` of the policy says, if that is more.

```mermaid
flowchart LR
  S["You sell it or<br/>give it away"] -- "the same party<br/>brings it back" --> N(["Never sold, never given.<br/>The party only had it,<br/>and you owed the money"])
  B["You buy it"] -- "the same party<br/>gets it back" --> O(["Never bought.<br/>It leaves at the price<br/>it came for"])
  G["A party gives it<br/>or pays it in"] -- "the same party<br/>gets it back" --> L(["A loan<br/>from the start"])
```

| First you | Then the same party | It was | The first entry |
|---|---|---|---|
| Sell it or give it away | [Brings it back](#it-comes-back) | Neither sold nor given | Is corrected: the party only had it |
| Buy it | [Gets it back](#it-goes-back-to-its-seller) | Not bought | Stays as it is |
| Get it for nothing | [Gets it back](#it-goes-back-to-its-giver) | A loan | Is corrected: it was borrowed |

### It comes back

What the group gets back was neither sold nor given ([317](../STANDARD.md)). It keeps its old cost all the time. What it costs now, less what it had brought, is other cost or a gain of the day on which it comes back.

```mermaid
flowchart LR
  I["buy or gain,<br/>or a right with<br/>begin, pay or apply"] --> Q{{"Did this party buy or get<br/>such things from you<br/>within the limit?"}}
  Q -- "yes. The oldest deal first" --> K["back at the old cost"] --> D["what you pay now<br/>− what it had brought<br/>= other cost, or a gain"]
  Q -- "no, or more units<br/>than had left" --> P["an ordinary purchase<br/>or gift"]
```

| [On day 7](../examples/book/cases/806-next-day.ndjson) 10 plates that cost 80.00 cr go to Vega for 100.00 cr. On day 8 they come back for 101.00 cr | Result of the day | Stock | Of it with Vega | Owed to Vega |
|---|---|---|---|---|
| Day 7, as known on day 7 | 100.00 − 80.00 = 20.00 | 0.00 | 0.00 | 0.00 |
| Day 7, as known on day 8 | 0.00 | 80.00 | 80.00 | 100.00 |
| Day 8 | 100.00 − 101.00 = −1.00 | 80.00 | 0.00 | 0.00 |

So a report for days 1 to 7 shows no sale if it lets evidence in until day 8 ([806](../STANDARD.md)).

| 10 water that cost 100.00 cr went to Vega for 200.00 cr. Vega sells you | Sales left | Other cost | Gain | Stock |
|---|---|---|---|---|
| 10 for 210.00 cr | 0.00 | 210.00 − 200.00 = 10.00 | | 100.00 |
| 10 for 180.00 cr | 0.00 | | 200.00 − 180.00 = 20.00 | 100.00 |
| 4 for 90.00 cr | 120.00 | 90.00 − 80.00 = 10.00 | | 40.00 |
| 15 for 330.00 cr | 0.00 | 220.00 − 200.00 = 20.00 | | 100.00 + 110.00 = 210.00 |

| It left as | And comes back | What you pay now |
|---|---|---|
| A sale | With `buy`. A right with `begin`, `pay` or `apply` | Price and charges, as one amount |
| A sale | With `gain`, `given` or `contributed` | The price of the sale. That is what the party gave or [paid in](../examples/book/cases/317-joins.ndjson) |
| A gift | With `gain` | Nothing. The aid or the distribution is [taken back](../examples/book/cases/317-gift-returned.ndjson) |
| A gift | With `buy` | Price and charges. It had brought nothing, so all of it is other cost |
| Goods given for other goods and credits | With any of these | As after a sale. The credits [had been the price](../examples/book/cases/317-after-a-swap.ndjson), if they were more than the goods had cost |
| A ship, a facility or a right | As a thing of the same kind, also [under another name](../examples/book/cases/317-ship.ndjson) | As above |

| The first entry now says | From | To |
|---|---|---|
| The party only had the goods or the ship | *state* | `held:away` |
| They kept their cost | `asset:stock`, `asset:plant` | `asset:stock`, `asset:plant` |
| The money was owed | `liability:borrowed` | *money*, `asset:stock` |

All three name the same lot: the `id` of that entry, or the ship, facility or right itself.

| On the day it comes back | From | To |
|---|---|---|
| What it had brought goes back | *money*, `asset:stock`, `equity:contributed`, `revenue:support` | `liability:borrowed` |
| You pay more than that | *money*, `asset:stock` | `expense:other` |
| You pay less | `revenue:gain` | `liability:borrowed` |
| Its old cost | `asset:stock`, `asset:plant`, `asset:right` | `asset:stock`, `asset:plant`, `asset:right` |
| The goods, the ship | `held:away` | *state* |

What stays away was sold or given alone: of 10 crates that a friend bought for 80.00 cr and [half of which came back](../examples/book/cases/317-half.ndjson), 5 were sold for 40.00 cr.

| Not seen by itself | Then |
|---|---|
| It left longer ago | `of` on the goods names the event, which then comes back before all others |
| [Another friend](../examples/book/cases/317-go-between.ndjson) brings it | The same, if the policy calls both `related` |
| They come in at another [station](#where-things-are), and the policy calls the party `independent`, `autonomous` or `authority` | They are other goods, or another ship or facility, and both deals stand. From a friend or a party without a kind they come back anywhere. The same if [nobody named the station](#where-things-are). A right has no place in this |
| Nobody saved the name of the buyer, or it is `unknown` | It stays a sale. `gaiap close` lists both |
| Nobody knows the price, or the goods were found before | The same |
| It leaves and comes in the same moment | [What comes in counts first](#one-moment). So it was bought, and [goes back to its seller](#it-goes-back-to-its-seller) |
| The same ship leaves and comes in the same moment | It cannot come in while it is here. So it was sold and comes back, as on any other day |

### It goes back to its seller

What you bought from a party and hand back to it was not bought ([317](../STANDARD.md)). It leaves at the price it came for, not at the average of its pool. What it brings, less that price, is a gain or other cost of the day on which it goes back.

```mermaid
flowchart LR
  I["sell, use or close,<br/>or give in a swap"] --> Q{{"Did this party sell or give<br/>you such things<br/>within the limit?"}}
  Q -- "yes. The oldest deal first" --> K["it leaves at the price<br/>it came for"] --> D["what it brings now<br/>− that price<br/>= a gain, or other cost"]
  Q -- "no, or more units<br/>than had come" --> P["an ordinary sale<br/>or gift"]
```

| 10 plates cost 80.00 cr. Pilot-5 sells you 10 more for 210.00 cr. Then you sell | Sales | Cost of sales | Other cost | Gain | Stock |
|---|---|---|---|---|---|
| 10 to pilot-5 for 200.00 cr | 0.00 | 0.00 | 210.00 − 200.00 = 10.00 | | 290.00 − 210.00 = 80.00 |
| 10 to pilot-5 for 220.00 cr | 0.00 | 0.00 | | 220.00 − 210.00 = 10.00 | 80.00 |
| 4 to pilot-5 for 80.00 cr | 0.00 | 0.00 | 84.00 − 80.00 = 4.00 | | 290.00 − 84.00 = 206.00 |
| 15 to pilot-5 for 300.00 cr | 100.00 | 80.00 × 5 ÷ 10 = 40.00 | 210.00 − 200.00 = 10.00 | | 40.00 |
| 10 to somebody else for 200.00 cr | 200.00 | 290.00 × 10 ÷ 20 = 145.00 | | | 145.00 |

| It goes back | It leaves at the price it came for, and |
|---|---|
| With `sell` | The difference counts, as above. The fee of this sale is part of it |
| As `give` of a swap | What you get for it costs that much |
| [For nothing](../examples/book/cases/317-returned-for-nothing.ndjson), with `use` or `close` | That is what you gave: `aid`, or `distributed` to a friend. No bid tests it |

| Special case | Then |
|---|---|
| Its pool holds less than that price, or nothing stays in the pool | All that the pool holds leaves |
| You paid a fee, a tax or freight when you bought it | It is part of the price it came for |
| A ship, a facility or a module with a number of its own | It goes back for its own purchase first, then for the oldest one of its kind |
| [Another ship](../examples/book/cases/317-another-ship.ndjson) of the kind goes back | The one that stays takes over the old cost and, if it had one, the old mark "without a price" |
| The party gave it to you, and you sell it back | An ordinary sale. It had cost nothing, or it was paid in |
| The purchase had no price, was longer ago or from an outsider at another [station](#where-things-are), or nobody saved the name | An ordinary sale, as with what [comes back](#it-comes-back) |

| What goes back to its seller or giver | From | To |
|---|---|---|
| The goods, the ship | *state* | `in:bought`, `in:given` |
| What you get for it | `asset:stock`, `asset:plant`, `asset:right` | *money*, `asset:stock`, `asset:plant` |
| You get less than it had cost | `asset:stock`, `asset:plant`, `asset:right` | `expense:other` |
| You get more | `revenue:gain` | *money* |
| You get nothing | `asset:stock`, `asset:plant` | `expense:aid`, `equity:distributed` |
| Another one of its kind takes over the cost | `asset:plant`, `asset:right` | `asset:plant`, `asset:right` |
| Another one of its kind takes over the mark "without a price" | `held:service` | `held:service` |

### It goes back to its giver

What a party gave and gets back within the limit was a loan ([312](../STANDARD.md)). If somebody tells of the gift only afterwards, its entry says so at once. The same holds for a sale.

| Pilot-5, a friend, pays in 500.00 cr on day 2. On day 5 the friend gets back | `contributed` | `distributed` | `borrowed` on day 4 |
|---|---|---|---|
| 0.00 | 500.00 | 0.00 | 0.00 |
| 200.00 | 500.00 − 200.00 = 300.00 | 0.00 | 200.00 |
| 500.00 | 0.00 | 0.00 | 500.00 |
| 700.00 | 0.00 | 700.00 − 500.00 = 200.00 | 500.00 |

| It came in as | It goes back as |
|---|---|
| Money: `contributed`, `support` | Money: `distributed`, `aid`. A share for all owners counts too, from the day it is `declared` |
| Goods or a ship with a stated cost | As many units of the same item, or a ship of the same kind, [at the cost they came for](../examples/book/cases/312-borrowed-plates.ndjson) |

| What was a loan | From | To |
|---|---|---|
| It was not paid in or given | *money*, `asset:stock`, `asset:plant` | `equity:contributed`, `revenue:support` |
| It was borrowed | `liability:borrowed` | *money*, `asset:stock`, `asset:plant` |
| It goes back | *money*, `asset:stock`, `asset:plant` | `liability:borrowed` |
| Nothing stays in the pool, and it holds more than the goods came for | `asset:stock`, `asset:plant` | `expense:other` |
| The pool holds less than that | `revenue:gain` | `liability:borrowed` |

## How a cost is found

```mermaid
flowchart TD
  A{{"Do goods leave a place<br/>or a lot?"}}
  A -- yes --> B["Moving average of that item there,<br/>also of what waits there for an order:<br/>cost × units ÷ all units"]
  A -- "no, one amount belongs<br/>to several things" --> C{{"More than one<br/>kind of thing?"}}
  C -- no --> D["All of it, by units"]
  C -- yes --> E{{"Has any of them<br/>a price that counts?"}}
  E -- no --> F["All of it, by units"]
  E -- yes --> G{{"Is there more to share<br/>than those are worth?"}}
  G -- no --> H["They share it by worth,<br/>price × units. The others<br/>get nothing and are unpriced"]
  G -- yes --> I["Each gets what it is worth.<br/>The others share the rest by units"]
```

| To share | With a price | Without | Shares |
|---|---|---|---|
| [Trip, 50 cr](../examples/book/cases/304-mining.ndjson) | | 24 ore, 16 gas | 50 × 24 ÷ 40 = 30, and 20 |
| [Trip, 50 cr](../examples/book/cases/403-gravel.ndjson) | 10 crystals at 10 cr | 40 gravel | 50, and nothing. The gravel is unpriced |
| [Trip, 50 cr](../examples/book/cases/403-depth.ndjson) | 4 of 10 pearls at 10 cr | 6 pearls, 44 gravel | 40 + 10 × 6 ÷ 50 = 41.20, and 8.80 |
| [Job, 48 cr](../examples/book/cases/305-by-product.ndjson) | 8 plates at 7.50 cr, 2 scrap at 2 cr | | 48 × 60 ÷ 64 = 45, and 3 |
| [Job, 48 cr](../examples/book/cases/403-no-bid.ndjson) | 2 scrap at 2 cr | 10 beams | 4, and 48 − 4 = 44 |
| [Purchase, 96 cr](../examples/book/cases/403-one-price.ndjson) | 4 water at 10 cr, 2 tea at 20 cr | | 96 × 40 ÷ 80 = 48, and 48 |
| [Trip with own goods, 12 cr](../examples/book/cases/403-own-goods.ndjson) | 10 lamps at 8 cr | 20 crates that cost 40 cr | 12 × 80 ÷ 120 = 8, and 4 |
| [Mission trip, 46 cr](../examples/book/cases/304-mission-and-ore.ndjson) | 200 cr of reward, 5 silver ore at 6 cr | | 46 × 200 ÷ 230 = 40, and 6 |
| [Station, 840 cr](../examples/book/cases/307-station-bought.ndjson) | Farm and ship whose materials cost 500 and 100 cr, 10 water at 10 cr | | 840 × 5 ÷ 7 = 600, 120 and 120 |

| A price counts | |
|---|---|
| Goods | `quotes` of the policy. Bids for what you make, bring home or sell, asks for what you buy |
| Anything else | Its quote, else its `weight` |
| Where | Any place. The best first, each for as many units as its `depth` |
| When | Seen at most a day before the event, or up to three, if `limits.freshMs` says so. Of each place only the newest |
| Never | A price seen later, a price of zero, a price without a `depth`, any price for an event without a time |
| Again | To share an amount, a price is only a weight, so the same bid can weigh the goods of two trips. Only [gifts](#gifts) use it up |
| Nor | A bid that [only hopes for a bargain](../examples/book/cases/403-bargain.ndjson): below half of what others ask for as many units ([403](../STANDARD.md)) |

Keep old quotes in the policy. The books work out the past again and need the prices of that time.

| Rule | Example |
|---|---|
| Parts always sum to the whole | 10.05 cr over the weights 6, 1, 1, 2 are 6.03 + 1.01 + 1.00 + 2.01 |
| Fees and freight of a purchase follow what each thing took of the price. If nobody knows one of the prices, they are shared like a price | [0.90 cr](../examples/book/cases/303-one-fee.ndjson) over ore for 6.00 cr and gas for 3.00 cr are 0.60 + 0.30 |
| A ship with its modules, or several goods that leave in one swap, share their price in the same way. What has no price of its own takes part with what it had cost | A ship that cost 80 cr and two lasers of 10 cr are sold for 140 cr. A bid takes one laser for 50 cr. The lasers brought 50 + 10 = 60 cr, the ship 80 cr |
| A pool is one item at one place, [with what is set aside there](../examples/book/cases/303-set-aside.ndjson). With `"pools":"entity"` it is one item everywhere | 10 plates of 50 cr wait for a contract, 10 more cost 150 cr. Any 10 of them cost 200 × 10 ÷ 20 = 100 |
| What is on the way, with others, or on the shelf under a lot of its own is a pool by itself | [308](../examples/book/cases/308-freight-inside.ndjson) |
| Unpriced units leave a pool [in proportion](../examples/book/cases/303-unpriced-pool.ndjson). What a lot makes is as unpriced as its worst input, rounded up | [305](../examples/book/cases/305-input-without-a-cost.ndjson) |
| Goods that come back to a [station](#where-things-are) cost no more than when they left it. What the trips added is freight. It stays a part of their cost until then, also when they are sold, lost or missing and [come back](../examples/book/cases/308-sold-and-back.ndjson). This holds for a week, or for longer if `limits.idleMs` of the policy says so | [They come back](../examples/book/cases/308-coming-back.ndjson), also from [a dearer shelf](../examples/book/cases/308-dearer-shelf.ndjson). [The hold of a ship](../examples/book/cases/308-same-ship-twice.ndjson) is no station |
| For that, a cost of moving belongs to the trip or shipment. Put on the shelf with `stock` when the goods are back, it stays there | |

## One moment

Events of the same time have no order. The books find one, and the same events always give the same journal.

```mermaid
flowchart TD
  S["All events of the moment,<br/>except write-downs and counts"] --> Q{{"Which of them wait<br/>for nothing?"}}
  Q -- some --> T["take the smallest id"] --> H{{"Are its goods there?"}}
  H -- yes --> B["book it"] --> Q
  H -- no --> L["set it aside,<br/>try again later"] --> Q
  Q -- "none, they wait<br/>for each other" --> C["a circle: go by id<br/>and mark their costs as estimated"] --> H
  Q -- "only those<br/>set aside are left" --> F["book what is short<br/>as goods found"] --> W["write-downs"] --> N["counts"]
```

| An event waits for another one of its moment that |
|---|
| Brings goods to where it takes them |
| Adds cost to a lot whose cost it takes |
| Begins a lot, changes a term or books an event that it names |
| Needs a lot that it ends |
| Brings goods, a ship, a right or money from the party that it hands the same to |

Money has no order inside a moment. What is still below zero when it is over is unexplained.

| In one moment | Counts |
|---|---|
| Somebody buys from you, and others deliver to you | What comes in, first |
| Something goes back to its seller or giver | At the price it came for, before anything else takes the cost of its pool |
| Two sales, gifts or departures could both come back | The smaller id first ([103.2](../STANDARD.md)) |
| Two things could both go back for one purchase | The smaller id first |

## What nobody can explain

```mermaid
flowchart LR
  C["count or gap"] --> U["equity:unidentified<br/>in:found, out:missing"]
  U -- "a receipt, and<br/>a line with of" --> E["what it really was"]
  U -- "nobody finds out" --> O["stays open,<br/>with its age"]
  O -- "missing for too long" --> S["expense:shrinkage<br/>out:lost"]
```

The 8 cr of `count-1` were a guest who paid at the bar. The event has the time of the count:

```json
{"id":"guest-9","kind":"earn","at":{"place":"aurora","party":"guests","purpose":"guest-water"},"data":{"services":[{"as":"drinks"}],"by":[{"as":"gap","of":"count-1","place":"treasury","amount":"800"}]}}
```

| What | From | To | Here |
|---|---|---|---|
| It was income all along | *income* | *money* | 8.00 cr |

| It turns out that | Write |
|---|---|
| Something happened before a `count`, and you know when | The event itself, with its true time and without `of`. The difference closes by itself |
| The same before a `gap` | The event itself, and the `gap` again, `revision` + 1, with what is left of it. A `void` if nothing is left |
| Found money was a sale or a service | `sell` or `earn`, `by` a `gap` |
| Found money was a loan or a gift | `apply` from `borrowed` or `support` to a `gap` |
| Missing money paid a cost | `spend`, `by` a `gap` |
| Missing and found money were one own transfer | `apply` from one `gap` to the other |
| Found goods were bought or mined | `buy` or `gain`, `of` on the goods |
| Missing goods were used, sold, moved or stolen | `use`, `sell`, `move` or `lose`, `of` on the goods. For modules also the `lot` of their ship |
| A missing ship, facility or right was sold, moved, used or lost | [The event itself](../examples/book/cases/203-ship-notice.ndjson), with its `lot` and without `of`. If it is later than the count, the thing was there all along: first it comes back |
| A missing job had ended, or was cancelled | [Its `yield` or `close`](../examples/book/cases/203-job-had-ended.ndjson), with its time |
| Nobody will ever know where it went | `spend`, `by` a `gap`, `into` `shrinkage`. For goods `lose`, `cause` `shrinkage`, `of` on the goods. For a ship the same with its `lot`. For a job `close`, `into` `shrinkage`, and before it `lose` for what still waited in it |

| Who says what it was | The open line |
|---|---|
| A record, named in `evidence` | Closes, as far as the event goes |
| Somebody, without a record | [Stays open](#what-only-a-record-can-show), and the event is refused |
| Somebody without a record, about something from before the `count` | The count is compared again, and its correction names no receipt. What was said stays open until a record comes ([805](../STANDARD.md)) |
| Nobody ever will | Becomes a cost with `shrinkage`. That needs no record |

| `of` names | The event has the time of |
|---|---|
| A gap that it explains | The gap. A later action cannot be the cause, and nobody knows an earlier moment |
| Two gaps that it joins | The later one |
| A gap that it gives up | The day you give up |
| A sale, a gift or a loss whose goods come back | The day they come back |

What an event does not explain stays open and keeps its age. If several gaps fit alike, name the oldest ([203](../STANDARD.md)).

### What nobody saw begin

No event says how a ship came or when a job began, and yet an event uses it. The books find it at that moment, like goods that nobody saw come ([203](../STANDARD.md)), and go on.

```mermaid
flowchart LR
  U["an event uses<br/>ship-1 or job-1"] --> B{{"Did it begin?"}}
  B -- yes --> O["an ordinary event"]
  B -- no --> W{{"Does any event<br/>say what it is?"}}
  W -- "a ship or a machine" --> S["it is found<br/>in:found → held:service"]
  W -- "a job, a trip or<br/>a building site" --> J["it is open from now on<br/>memo:contra → memo:open"]
  W -- no --> R(["refused"])
  S --> P["basis unexplained,<br/>price unknown"]
  J --> P
```

| Some event | So it is | It is found |
|---|---|---|
| Sells, moves, loses or gives it away, flies `with` it, wears it, gives it a `life`, or brings it [without a time](#late-wrong-and-doubtful). One of them names its `item` | A ship or machine | Where a count had seen it, else where it is first used |
| Its `yield` builds a `plant` | A building site | At the place and for the purpose of the first event about it |
| Its `yield` brings goods that came in any other way than `made` | A trip | At no place. It has the purpose of the first event about it |
| Any other `yield` of it | A job | At the place and for the purpose of the first event about it |

| Then | The books show |
|---|---|
| The [found ship](../examples/book/cases/203-ship-nobody-saw.ndjson) is sold for 100.00 cr | A gain of 100.00 cr, "at most": one unpriced hauler left |
| It flies, and nobody has told its `life` | No wear ([307](../STANDARD.md)) |
| [Its receipt arrives](../examples/book/cases/203-ship-receipt.ndjson), with its time | A correction takes the finding back, and the sale gets its cost |
| It leaves once more, although it was sold, given away or lost before | It came back unseen and is found again, unpriced |
| 0.70 cr were paid into the found job, and it makes 10 plates | 10 unpriced plates that cost 0.70 cr. Nobody knows what else went in |
| A [count](#count-a-job) names the job before anybody said what it makes | Refused. An `amend` can say it, at the time of the count |

An order, a contract, a right, an insurance claim or a store of goods of others is never found: nobody knows what it was about. Its `begin` is missing, and the event is refused. What you owe and what others owe you needs no `begin`. A payment above it is [unexplained](#moves-that-any-kind-can-add).

## What only a record can show

An event without `evidence`, or with `"basis":"asserted"`, is somebody's word. Most of them are booked all the same: the entry is `asserted`, and a report judges with it and without it ([805](../STANDARD.md)). These are refused, because the standard says what the books show until a record comes:

| Somebody says | Until a record comes | So write | Rule |
|---|---|---|---|
| What explains an open line, or that a missing ship is back | The line stays open | Nothing | [203](../STANDARD.md) |
| Goods, a ship or money were lost | They are missing | [`gap`](#gap) | [309](../STANDARD.md) |
| Goods on the way have arrived | They are on the way, with their age | Nothing | [308](../STANDARD.md) |
| What an order, a contract or a job held is free again | It is still set aside. What you `reserve` for yourself is free whenever you say so | Nothing | [1005](../STANDARD.md) |
| Less is `committed`, `promised` or `exposed`, or a `contract` is over | It stays on the list. What a job still costs is an estimate and may change | Nothing | [1005](../STANDARD.md) |
| Goods in your hands belong to others | You found them | `gap`, `found` | [102](../STANDARD.md) |
| Goods of others went back, or were lost | You owe them to their owner | Nothing | [1005](../STANDARD.md) |
| What an owner paid for what they bring | Nobody knows what it cost | `null` for the amount | [101](../STANDARD.md) |
| A right lasts, and nobody can end it | Its price is a cost | [`spend`](#spend) | [313](../STANDARD.md) |
| Finished work was for another purpose | It keeps the first one | Nothing | [1001](../STANDARD.md) |

Goods of others and rights that are there at the moment when the books begin need no record of their own. They are part of the opening, and a report judges it as a whole ([805](../STANDARD.md)).

## Late, wrong and doubtful

| Situation | Write | The journal gets |
|---|---|---|
| It arrives late | The event, with its true time and today's `admittedMs` | Its entry, and one balanced correction for each later cost that it changes |
| An amount, a price or a purpose was wrong | The event again, `revision` + 1 | One correction with the difference. If who, where or what for changed, all of it back and again |
| It never happened, or its time or kind was wrong | `void`, and a new event | All of it back |
| It was given up, and then its cause turns up | `void`, and the event that explains it, with `of` | All of it back, then the cause. One more correction joins the two, if the cause arrives later |
| Nobody knows when it happened | `"effectiveMs":null` | An entry without a time, listed and in no total. Its job may have ended since, or its ship be gone: nobody knows what was there then, so the books do not ask |
| The server does not know whether it happened | `"basis":"uncertain"` | One mark in `memo:open:uncertain`, no value |
| Two records of one event disagree | What both support, with both in `evidence`. The rest is an event of its own, `"basis":"uncertain"` | [The sure part, and one open mark](../examples/book/cases/201-two-records.ndjson) |
| Many small sales are alike, and nothing else touched those goods and that money in between | One event at the time of the last, with every receipt in `evidence` | [One entry. Its receipts say how many](../examples/book/cases/201-summed.ndjson) |
| A machine leaves no record | A job by its recipe, `"basis":"estimated"`, between two counts | [The job, and what the recipe does not explain](../examples/book/cases/305-no-record.ndjson) |
| The same line comes twice | Nothing | Nothing |
| It changes nothing, like the use of a permit that has ended | The event | Nothing |
| Nobody could count | `count` with `"units":null` | A mark in `memo:unknown`. Never zero |
| A place that was yours all along is read for the first time | `open` with the time of the start: what is there, less what came in, plus what went out. Then the `count` | [The rest of the opening](../examples/book/cases/203-first-look.ndjson), unpriced. No income |
| The same with money | `open` with what the log of the game shows for the start. Then the `count` | [All above it is found](../examples/book/cases/203-unknown-purse.ndjson), and an open line |

```mermaid
sequenceDiagram
  participant E as events
  participant B as gaiap book
  participant J as journal
  E->>B: day 1 to 5
  B->>J: entries
  Note over E: a receipt from day 3 arrives on day 6
  E->>B: all events, --prior journal
  B->>B: works everything out again
  B->>B: the old journal must come out unchanged
  B->>J: only the new entry and its corrections
```

The old journal and what is added are together the same bytes as a fresh run.

### What stands behind a correction

```mermaid
flowchart LR
  R(["receipt-7"]) --> L["late<br/>10 more crates, dearer"]
  R --> F
  L --> F["sale/r2<br/>a higher average cost"]
  F -. corrects .-> S["sale"]
  Q(["receipt-4"]) --> S
```

| Why there is a correction | Its `evidence` in the journal | It has a record |
|---|---|---|
| Somebody told the event again or took it back | The receipts of the new version | If it names one. A `void` [without a receipt](../examples/book/cases/204-typed-away.ndjson) proves nothing, and the receipt of the old version only shows that it happened ([204](../STANDARD.md)) |
| It follows from another event, like a new average cost or a sale that [comes back](#it-comes-back) | The `id` of that event and its first receipt | If it names one |
| It follows from several | The same for each. If one of them has no receipt, it names no receipt at all | If it names one |
| It follows from an event that has no entry, like another name for a right that stands in the opening | The receipts of that event | If it names one |

A name that is no `id` of the journal is a receipt. If more than eight events are behind a correction, it names eight. An event without a receipt is always among them.

## What is refused

Nothing is guessed. The message names the line or the event. If one mistake makes other events fail, it names the event with the mistake.

| Mistake | Message |
|---|---|
| A name that the policy does not list | `Place place-9 is not in the policy` |
| A field or word that does not exist | `Unknown word wallet` |
| Two stories under one id | `Line 5: s: the same identity tells two stories` |
| Lines that do not add up | `The lines add up to 90, not to 100` |
| Goods with a weight | `Goods share by price or by units. Leave the weight out` |
| A name that the line has no room for | `asset:cash has no room for the party kestrel. Say it in at` |
| A place or a lot that nothing leaves or reaches | `Nothing here goes to borealis` |
| A lot that is somewhere else | `job-1 is at aurora, not at quarry` |
| A second due date for one debt | `bill-1 falls due at 900. Give this part a lot of its own, or change the date with amend` |
| Something else than a fee, a tax or freight as a charge of a purchase | `Only fees, taxes and freight join the cost of what you buy. Tell the rest as spend` |
| Some assets or costs with a weight and some without | `Lines without an amount need weights` |
| Goods without a place or a lot | `Goods need a place` |
| Something for a job, a ship or an order that nobody began, and [no event says what it is](#what-nobody-saw-begin) | `job-1 has not begun` |
| A ship that is used before the day on which it was bought | `ship-1 has not begun` |
| A ship that is bought while it is there | `ship-1 exists already` |
| A ship or a job that somebody counted before it came or began | `A shelf holds 1 hauler as ship-1 already. Nothing can be counted before it begins` |
| A count of something that a job neither holds nor makes | `job-1 holds no slag, and nobody said that any is to come. Say it in makes` |
| A count of a part of what is in work | `job-1 has 4 ore in work. Count all 10, or what is still to come` |
| A job that is counted as gone, with something in it | `This count says that job-1 is gone and that something is in it` |
| A part of a job that is missing or found | `job-1 is missing or back as a whole: all 5 plate, or none` |
| A `gap` that finds a job in work | `job-1 is not missing. Count what is still to come, or tell with yield what it has made` |
| A ship that flies after it was sold | `ship-1 is closed` |
| A lot that ends with cost inside | `job-1 has collected cost. Say in into where it goes` |
| A sale to an own pilot | `pilot-1 belongs to the same books. Move goods instead of trading them` |
| Support from somebody of your own circle | `pilot-5 belongs to your own circle. What it gives is a contribution` |
| A distribution to somebody outside | `vega stands outside your own circle. What it gets is aid` |
| Support from somebody the policy does not list | `Nobody knows who gives this. What an unknown party gives is a contribution` |
| A claim on a friend, given up as a gift | `Giving up what pilot-5 owes is a cost. Use spend into credit` |
| Another purpose without a decision | `Name in evidence who gave this work another purpose` |
| A due time or a pledge for a debt that is not there | `loan-9 is no open claim or debt` |
| Goods bought back from somebody who never had them | `fill-2 went to kestrel, not to vega` |
| Goods brought back at another price than the sale | `vega had paid 6000 for the water that comes back, not 5000` |
| Goods bought back in the moment of their sale | `fill-2 is of the same moment, and what comes in counts first. Write this without of` |
| An explanation larger than the gap | `count-1 leaves 800 unexplained that way here` |
| An explanation younger than the gap | `A later event cannot explain count-1. Give it the time of count-1` |
| An explanation older than the gap | `This happened before count-1. Write it without of` |
| An explanation without a record | `Only a record explains count-1. Name a receipt in evidence` |
| A missing ship, used without a record | `ship-1 is missing since count-1. Only a record brings it back. Name a receipt in evidence` |
| A loss without a record | `Only a record shows a loss. Write a gap, or name a receipt in evidence` |
| An arrival without a record | `Only a record shows that goods have arrived. Name a receipt in evidence` |
| Something else that [only a record can show](#what-only-a-record-can-show) | `Only a record ends a duty. Name a receipt in evidence` |
| A right that cost nothing and never ends | `What cost nothing and has no end leaves nothing to keep. Say how long it lasts` |
| Something `observed` or `agreed` without a record | `Without a record this is only asserted` |
| An event booked into the past of `--prior` | `The prior journal covers 5 but tells another story at x` |
| A name that makes an account longer than 192 characters | `revenue:service:… is too long for the name of an account` |
| A holding above 2<sup>63</sup> − 1 | `asset:cash would pass the largest number the books can keep` |

| Field of the policy | What `book` does with it |
|---|---|
| `places`, `purposes` | If the list is not empty, every name must be in it. `kind` and `parent` of a place say [which station](#where-things-are) it belongs to |
| `parties` | Refuses a trade with `self` or a `member`, and a [gift](#gifts) under the wrong word |
| `pools` | One pool for each place, or one for all |
| `quotes` | [Shares](#how-a-cost-is-found) one amount over several things, and tests what a [gift to a friend](#gifts) would have brought |
| `limits` | `freshMs`: how long a price is good, at least a day. `idleMs`: how long something may be away, sold, given or lent and still [come or go back](#what-comes-back-and-what-goes-back), at least a week |

## Agreement with the schedules of section 1000

[`tests/faction_parity.py`](../tests/faction_parity.py) turns the five [faction examples](../examples/faction) into events and compares both sets of books at every moment.

| Compared | Result |
|---|---|
| Every account, position, income, cash and work line, 137 events | Equal |
| Published figures: assets 1,217.49, debts 175.00, operating cash 26.44 cr | Equal |

| Difference | There | Here |
|---|---|---|
| Hours available | One account for idle and one for productive time | One pool |
| Cancelled jobs | A register of their own | `out:lost` or `out:used` of the job |
| What an asset will be worth at the end of its life | Only in the events | The register `memo:life:end` |
| Goods set aside | They keep the cost of the day they were set aside | They keep their share of the [pool](#how-a-cost-is-found), so a delivery in between counts |
| An explained difference | Dated when it was explained | Dated when it arose |
