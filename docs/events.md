# Events

Say what happened. `gaiap book` works out what everything cost and writes the journal.

```mermaid
flowchart LR
  E["what happened<br/>gaiap-event/1"] --> B{{"gaiap book"}}
  P["policy"] --> B
  B --> J["journal with every cost<br/>gaiap-ledger/2"]
  J --> R["report"] & C["close"] & F["flows"] & S["seal"]
```

```sh
gaiap book EVENTS.ndjson POLICY.json > journal.ndjson
gaiap book --prior journal.ndjson EVENTS.ndjson POLICY.json >> journal.ndjson
gaiap book --saved books NEW-EVENTS.ndjson POLICY.json >> journal.ndjson
```

The second line reads all events again, old and new, and prints only the entries that are new. The third [saves the books](formats.md#gaiap-saved1-a-folder) in the folder `books` and reads only events that are new, so an evening takes as long as its own events. Both print the same. The `admittedMs` of a new event must be later than that of every old one.

| You want to | Look at |
|---|---|
| Write an exporter for a fleet | [From the game to events](#from-the-game-to-events) |
| Read ten days of a whole faction | [Lantern](../examples/lantern/README.md) |
| See a rule at work, with its numbers | [Cases](../examples/book/README.md) |
| Check a file before you book it | [Schema](../schema/event-v1.schema.json) |
| Say who, where and what for | [Policy](formats.md#gaiap-policy1) |

## The machine in one picture

Boxes hold value. Arrows are kinds of events.

```mermaid
flowchart LR
  X(("outside"))
  M["credits"]
  D["claims and debts"]
  G["goods on a shelf"]
  L["open work<br/>job, trip, shipment"]
  A["ships, stations,<br/>machines"]
  K["costs"]
  X -- "sell, earn" --> M
  X -- "gain" --> G
  M -- "buy" --> G & A
  M -- "spend" --> L & K
  M -- "pay" --> D -- "collect" --> M
  G -- "begin, use" --> L
  L -- "yield" --> G & A
  L -- "close" --> K
  G -- "move: fit a module" --> A
  G -- "sell, use, lose" --> K
  A -- "sell, lose" --> K
```

A ship, a module and a station keep their cost until they are sold, lost or written down. Nothing wears out.

## One event

One JSON object per line.

```text
{"format":"gaiap-event/1","entity":"lantern","source":"books","epoch":"s1","id":"fill-2","kind":"sell",
 "effectiveMs":"900","observedMs":"901","admittedMs":"905","revision":1,"corrects":null,"evidence":["receipt-42"],
 "at":{"place":"aurora","purpose":"sell-plates","actor":"pilot-1","party":"vega"},
 "data":{"goods":[{"item":"plate","units":"6","amount":"7200"}],"by":[{"as":"cash","place":"treasury"}]}}
```

| Field | Says |
|---|---|
| `id` | One name for one thing that happened. The same line twice counts once |
| `effectiveMs` | When it happened. If nobody knows, when you learned of it |
| `observedMs`, `admittedMs` | When it was seen, and when it entered the books |
| `revision`, `corrects` | `1` and `null` at first. See [Late and wrong](#late-and-wrong) |
| `evidence` | Receipts, as names. Without one the amounts are `asserted` |
| `at` | Where, which lot, for which job, by whom, with whom. It holds for every line that says nothing else |
| `data` | The lines of this kind. Each kind also takes a `note`, and `"basis":"estimated"` for a guess |

Amounts are whole centi-credits and units are whole numbers, both as text. `"9600"` is 96.00 cr.

## The 23 kinds

What moves: from → to. Money above, goods below.

| Kind | Says | Lines, needed ones in bold | Moves |
|---|---|---|---|
| [`open`](#open) | This is what we had when the books began | balances goods plant into | `equity:opening` → what is there<br/>`in:opening` → `held:free` |
| [`buy`](#buy) | We bought | goods plant give charges by back to total | `asset:cash` → `asset:stock`, `asset:plant`<br/>`in:bought` → `held:free` |
| [`gain`](#gain) | We got goods without paying | **how** goods plant to | no money<br/>`in:looted`, `in:given` → `held:free` |
| [`move`](#move) | Our things changed their place | goods plant cash from to | `asset:stock` → `asset:stock`<br/>`held:free` → `held:free` |
| [`begin`](#begin) | Something starts that will take time | **as** goods cash from makes recipe with committed promised claimed exposed dueMs | `asset:stock` → `asset:stock` of the lot<br/>`held:free` → `held:reserved` |
| [`use`](#use) | Goods were used up | **goods** from into | `asset:stock` → `asset:wip` of the lot, or a cost<br/>`held:free` → `out:used` |
| [`spend`](#spend) | A cost was paid, or is owed now | **by** into back | `asset:cash`, `liability:payable` → `asset:wip` of the lot, or a cost |
| [`yield`](#yield) | Work brought something | goods plant how used into left final to | `asset:wip` → `asset:stock`, `asset:plant`<br/>`in:made`, `in:mined` → `held:free` |
| [`close`](#close) | It is over | to cash into | `asset:wip` → a cost<br/>`held:reserved` → `held:free` |
| [`amend`](#amend) | Its terms changed | makes committed promised claimed exposed dueMs | `memo:` only |
| [`sell`](#sell) | We sold | **by** goods plant services charges from total | `revenue:goods` → `asset:cash`<br/>`asset:stock` → `expense:goods`<br/>`held:free` → `out:sold` |
| [`earn`](#earn) | We did something for others | **services by** charges total | `revenue:service` → `asset:cash`, `asset:receivable` |
| [`collect`](#collect) | Credits came in that are no sale | **from to** | `asset:receivable`, `liability:borrowed` → `asset:cash` |
| [`pay`](#pay) | Credits went out that are no cost | **from to** | `asset:cash` → `liability:payable`, `asset:lent` |
| [`apply`](#apply) | One claim or debt became another | **from to** | one claim or debt → another |
| [`lose`](#lose) | It was destroyed or stolen | **cause** goods plant cash from | `asset:stock`, `asset:plant` → `expense:loss`<br/>`held:free`, `held:service` → `out:lost` |
| [`impair`](#impair) | It is worth less than it cost | goods plant claims cause | `asset:stock` → `expense:impairment` |
| [`work`](#work) | Hours of ships, tokens of pilots | time spent | `time:available` → `time:work` |
| [`achieve`](#achieve) | A goal came closer | **results** | `outcome:measured` → `outcome:achieved` |
| [`count`](#count) | We looked, and this is there | goods cash | the difference ↔ `equity:unidentified`<br/>`in:found`, `out:missing` |
| [`gap`](#gap) | Something is there or gone, and nobody knows why | **how** goods plant cash | the same as `count` |
| [`void`](#void) | That event was wrong | | all of it back |
| [`post`](#post) | None of these | **moves** | what you say |

`memo:` accounts are notes: what is open, promised, due or counted. They are no value.

### Lines

| Line | Says | Example |
|---|---|---|
| goods | Which item, how many, for how much | `{"item":"water","units":"4","amount":"6000"}` |
| plant | One ship, station or machine by its own name | `{"lot":"hauler-1","item":"hauler","amount":"70000"}` |
| `by` `back` `from` `to` `balances` `claims` | A [money word](#words), and whose or which | `{"as":"payable","lot":"rent-1","party":"yard","amount":"1200"}` |
| `into` `charges` | A [cost word](#words), the lot that takes the cost, or both | `{"as":"fuel"}` `{"to":"trip-1"}` `{"to":"trip-1","as":"fuel"}` |
| `services` | Any word for what you did | `{"as":"repair","amount":"3000"}` |
| `cash` | A till, or the credits of a lot | `{"place":"treasury","amount":"900"}` `{"lot":"bid-1"}` |
| `from` `to` of goods | A place or a lot | `{"place":"aurora"}` `{"lot":"hauler-1"}` |

| You write | It means |
|---|---|
| no `amount` | The rest. If several lines leave it out, they share it, by `units` or by the `weight` of each |
| `"amount":null` | Nobody knows. The goods are unpriced until they are gone. Only in `open` and `gain` |
| `"units":null` or `"amount":null` in a `count` | It could not be read. That is not zero |
| `"weight":"3"` | Three parts of what is shared |
| `"total":"9600"` | What several lines come to together |
| a name on a line, such as `"purpose":"search"` | It holds for this line instead of the one in `at` |

### Words

| Money word | Account | | Money word | Account |
|---|---|---|---|---|
| `cash` | `asset:cash` | | `borrowed` | `liability:borrowed` |
| `escrow` | `asset:restricted`, the credits of a lot | | `interest` | `liability:interest` |
| `receivable` | `asset:receivable` | | `declared` | `liability:declared` |
| `advance` | `asset:advance` | | `provision` | `liability:provision` |
| `lent` | `asset:lent` | | `contributed` | `equity:contributed` |
| `right` | `asset:right` | | `distributed` | `equity:distributed` |
| `payable` | `liability:payable` | | `support` | `revenue:support` |
| `deposit` | `liability:deposit` | | `grant` | `revenue:grant` |
| `unearned` | `liability:unearned` | | `recovery` | `revenue:recovery` |
| `tax` | `liability:tax` | | `gain` | `revenue:gain` |

| Cost word | For | | Cost word | For |
|---|---|---|---|---|
| `goods` | Goods sold | | `loss` | Destroyed, stolen |
| `fuel` | Fuel burned | | `shrinkage` | Missing, given up |
| `supplies` | Ammunition, water, food | | `credit` | A claim that nobody will pay |
| `upkeep` | Rent, repair | | `interest` | Interest |
| `labor` | Pay | | `tax` | Tax |
| `fee` | Fees, tolls | | `penalty` | Fines |
| `freight` | Carried by others | | `aid` | Given away |
| `premium` | Insurance | | `other` | Anything else |
| `waste` | Spoiled | | `distributed` | Shared out to members. No cost |
| `disposal` | A ship that goes for less than it cost | | | |

Add a detail after a colon: `fee:toll`, `loss:raid`. Two more words go into `into`: `stock` adds a cost to goods on a shelf, and `kind` lets the cost of a lot keep its own names.

| `begin` `as` | For | Its cost waits in | Its goods are |
|---|---|---|---|
| `job` | Making something | `asset:wip` | `held:reserved` |
| `build` | A ship or station under construction | `asset:plant:building` | `held:reserved` |
| `run` | A trip of our own | `asset:wip` | `held:transit` |
| `parcel` | A shipment that others carry | `asset:wip` | `held:away` |
| `bid` `ask` `reserve` | An order on a market, or something set aside | | `held:reserved` |
| `contract` `claim` | A promise, or a claim that is not sure yet | | |
| `plant` | One item from the shelf that goes to work | `asset:plant` | `held:service` |
| `right` `prepaid` | [What ends on a date](#what-ends-on-a-date) | `asset:right`, `asset:advance` | |
| `custody` | [Goods of others](#goods-of-others) | | `held:custody` |
| `unresolved` | [A command without an answer](#no-answer-came) | | `held:reserved` |

## From the game to events

| In the game | Tell |
|---|---|
| A pilot buys or sells on a market | `buy` or `sell`, with the fee in `charges` |
| An order is placed, fills, is cancelled | `begin` `as` `bid` or `ask`, then `buy` or `sell` out of the lot, then `close`. See [Orders](#orders) |
| A ship leaves to mine, search or carry | `begin` `as` `run`, `with` the ship |
| It burns fuel, pays a toll | `use` or `spend`, `into` the lot of the trip |
| It comes home | `yield`, `final`. With nothing: `close`, `into` `kind` |
| Somebody else carries it | `begin` `as` `parcel`, `spend` the freight into it, `yield` `how` `landed` |
| A recipe runs | `begin` `as` `job` with the parts, `spend` the fee into it, `yield` with `used` and `final` |
| Fuel, ammunition, food are used for a job | `use`, `into` the cost word, with the `purpose` |
| A ship or station is bought, built, sold, lost | `buy` `plant`, `begin` `as` `build`, `sell` `plant`, `lose` `plant` |
| A module is fitted or taken out | [`move`](#ships-and-modules) into the lot of the ship, or out of it |
| A wreck gives scrap, a gift arrives | `gain`, or `yield` `how` `looted` if a trip went for it |
| A mission lends cargo | [`begin` `as` `custody`](#goods-of-others) |
| A mission, a berth or a repair is paid | `earn` |
| Rent, tax, a fine | `spend` |
| Members bring or take credits, loans | [Members and lenders](#members-and-lenders) |
| A ship works, travels, waits | [`work`](#work): one line for each ship and activity |
| No answer to a command | [`begin` `as` `unresolved`](#no-answer-came) |
| The game shows a wallet, a hold, a storage | [`count`](#count), as often as you can. It finds what the exporter missed |
| The game's log writes down a wallet once a day | [`count`](#count) with the time of that record as `effectiveMs`, never the start of the day. What was sold in between would be missing or found |

Give each event the `id` and the times of the game record behind it. Then a second export of this record writes the same line, and nothing changes. Another line under the same name is refused.

## One example each

The examples leave out the header. They happen one after the other in one small faction, and [`tests/book.py`](../tests/book.py) runs them.

### `open`

```json
{"kind":"open","data":{
  "balances":[{"as":"cash","place":"treasury","amount":"300000"}],
  "goods":[{"item":"fuel","units":"100","place":"foundry","amount":"50000"}],
  "plant":[{"lot":"hauler-1","item":"hauler","place":"foundry","amount":"70000"},
           {"lot":"hauler-2","item":"hauler","place":"foundry","amount":"70000"}]}}
```
> `equity:opening` → `asset:cash` 3,000.00<br/>`equity:opening` → `asset:stock` 500.00<br/>`equity:opening` → `asset:plant` 1,400.00<br/>`in:opening` → `held:free` 100 fuel<br/>`in:opening` → `held:service` 2 hauler

Nobody knows what old goods cost? Give them one opening value in an `open` of their own: what they would bring, else what it takes to get them. Add `"basis":"estimated"`, and the reason in `note`. Without any amount they stay unpriced.

### `buy`

`by` is all that you paid. `charges` is the part of it that was no price: `fee`, `tax` or `freight`. It joins the cost of the goods.

```json
{"kind":"buy","at":{"place":"foundry","purpose":"smelt","party":"kestrel"},"data":{
  "goods":[{"item":"ore","units":"20"}],"charges":[{"as":"fee","amount":"200"}],
  "by":[{"as":"cash","place":"treasury","amount":"4200"}]}}
```
> `asset:cash` → `asset:stock` 42.00<br/>`in:bought` → `held:free` 20 ore

`give` lists goods or a ship that you hand over instead of credits. Their cost moves to what you get. A swap is no profit.

### `begin`

```json
{"kind":"begin","at":{"lot":"smelt-1","place":"foundry","purpose":"smelt"},"data":{
  "as":"job","goods":[{"item":"ore","units":"20"}],"makes":[{"item":"plate","units":"10"}],"recipe":"plate-from-ore"}}
```
> `asset:stock` → `asset:stock` 42.00<br/>`held:free` → `held:reserved` 20 ore

What a lot holds is a pool of its own. Its goods keep the cost with which they came in.

### `spend`

```json
{"kind":"spend","at":{"place":"foundry","purpose":"smelt","party":"yard"},"data":{
  "by":[{"as":"cash","place":"treasury","amount":"1000"}],"into":[{"to":"smelt-1","as":"fee"}]}}
```
> `asset:cash` → `asset:wip:fee` 10.00

`back` is a refund in the same step, into the same till or another.

### `yield`

`used` is what the job took out of its lot. `final` ends the lot. If more is to come, say how much: `"left":"30"`. Then this part takes only its share of the cost, by units.

```json
{"kind":"yield","at":{"lot":"smelt-1","place":"foundry","purpose":"smelt"},"data":{
  "used":[{"item":"ore","units":"20"}],"goods":[{"item":"plate","units":"10"}],"final":true}}
```
> `asset:stock` → `asset:wip` 42.00<br/>`asset:wip` → `asset:stock` 42.00<br/>`asset:wip:fee` → `asset:stock` 10.00<br/>`held:reserved` → `out:spent` 20 ore<br/>`in:made` → `held:free` 10 plate

So a plate costs 5.20.

### `move`

```json
{"kind":"move","at":{"purpose":"sell-plates"},"data":{
  "goods":[{"item":"plate","units":"10"}],"from":{"place":"foundry"},"to":{"place":"aurora"}}}
```
> `asset:stock` → `asset:stock` 52.00<br/>`held:free` → `held:free` 10 plate

### `sell`

```json
{"kind":"sell","at":{"place":"aurora","purpose":"sell-plates","party":"vega"},"data":{
  "goods":[{"item":"plate","units":"6","amount":"7200"}],"charges":[{"as":"fee","amount":"100"}],
  "by":[{"as":"cash","place":"treasury"}]}}
```
> `revenue:goods` → `asset:cash` 72.00<br/>`asset:cash` → `expense:fee` 1.00<br/>`asset:stock` → `expense:goods` 31.20<br/>`held:free` → `out:sold` 6 plate

A ship is sold with `plant`. What it brings above its cost is a `revenue:gain`, below it an `expense:impairment:disposal`.

### `earn`

```json
{"kind":"earn","at":{"place":"aurora","purpose":"guest-water","party":"vega"},"data":{
  "services":[{"as":"berth","amount":"1500"}],"by":[{"as":"receivable","lot":"berth-1","dueMs":"900000"}]}}
```
> `revenue:service:berth` → `asset:receivable` 15.00

### `collect`

```json
{"kind":"collect","at":{"party":"vega"},"data":{
  "from":[{"as":"receivable","lot":"berth-1"}],"to":[{"as":"cash","place":"treasury","amount":"1500"}]}}
```
> `asset:receivable` → `asset:cash` 15.00

### `gain`

`how` is `mined`, `salvaged`, `looted`, `given` or `contributed`. What nobody paid for costs nothing. If a trip went for it, use `yield`: then it costs what the trip cost.

```json
{"kind":"gain","at":{"place":"aurora","purpose":"search"},"data":{"how":"looted","goods":[{"item":"scrap","units":"5"}]}}
```
> `in:looted` → `held:free` 5 scrap

Only what a member brings into the faction, `contributed`, takes an `amount`.

### `use`

```json
{"kind":"begin","at":{"lot":"trip-1","place":"foundry","purpose":"search"},"data":{"as":"run","with":"hauler-1"}}
{"kind":"use","at":{"lot":"trip-1","place":"foundry","purpose":"search"},"data":{
  "goods":[{"item":"fuel","units":"4"}],"into":[{"to":"trip-1","as":"fuel"}]}}
```
> `asset:stock` → `asset:wip:fuel` 20.00<br/>`held:free` → `out:used` 4 fuel

### `close`

The trip found nothing. `kind` keeps the names of the cost: fuel stays fuel.

```json
{"kind":"close","at":{"lot":"trip-1","purpose":"search"},"data":{"into":[{"as":"kind"}]}}
```
> `asset:wip:fuel` → `expense:fuel` 20.00

`to` says where goods go that are still in the lot, `cash` where its credits go.

### `pay`

```json
{"kind":"spend","at":{"place":"foundry","purpose":"sell-plates","party":"yard"},"data":{
  "by":[{"as":"payable","lot":"repair-1","amount":"3000"}],"into":[{"as":"upkeep"}]}}
{"kind":"pay","at":{"party":"yard"},"data":{
  "from":[{"as":"cash","place":"treasury","amount":"2000"}],"to":[{"as":"payable","lot":"repair-1"}]}}
```
> `liability:payable` → `expense:upkeep` 30.00<br/>`asset:cash` → `liability:payable` 20.00

### `apply`

The yard does not want the rest.

```json
{"kind":"apply","at":{"party":"yard"},"data":{
  "from":[{"as":"support","amount":"1000"}],"to":[{"as":"payable","lot":"repair-1"}]}}
```
> `revenue:support` → `liability:payable` 10.00

### `amend`

```json
{"kind":"begin","at":{"lot":"contract-1","purpose":"guest-water","party":"kestrel"},"data":{"as":"contract","committed":"100000"}}
{"kind":"amend","at":{"lot":"contract-1","purpose":"guest-water"},"data":{"committed":"60000"}}
```
> `memo:contra` → `memo:committed` 1,000.00<br/>`memo:committed` → `memo:contra` 400.00

It also changes `dueMs` of a claim or a debt, and what a job `makes`.

### `lose`

```json
{"kind":"lose","at":{"place":"aurora","purpose":"sell-plates"},"data":{"cause":"raid","plant":[{"lot":"hauler-2"}]}}
```
> `asset:plant` → `expense:loss:raid` 700.00<br/>`held:service` → `out:lost` 1 hauler

### `impair`

Four plates cost 20.80 and will bring 16.00. `amount` is what they lose.

```json
{"kind":"impair","at":{"place":"aurora","purpose":"sell-plates"},"data":{"goods":[{"item":"plate","units":"4","amount":"480"}]}}
```
> `asset:stock` → `expense:impairment` 4.80

### `work`

`as` is `work`, `travel`, `wait`, `idle` or `offline`. The `lot` is the ship. Without it, nobody can say what an hour of this ship brings. `spent` takes `tokens` or `micro_usd` of the model that flies.

```json
{"kind":"work","at":{"purpose":"search","actor":"pilot-1"},"data":{"time":[{"as":"travel","lot":"hauler-1","amount":"14400000"}]}}
```
> `time:available` → `time:travel` 4 h

### `achieve`

```json
{"kind":"achieve","at":{"purpose":"guest-water"},"data":{"results":[{"metric":"guests","amount":"3"}]}}
```
> `outcome:measured` → `outcome:achieved` 3 guests

### `count`

The books hold 4 plates for 16.00 and 3,014.00 cr. Somebody looks.

```json
{"kind":"count","data":{"goods":[{"item":"plate","units":"3","place":"aurora"}],"cash":[{"place":"treasury","amount":"301400"}]}}
```
> `asset:stock` → `equity:unidentified:missing` 4.00<br/>`held:free` → `out:missing` 1 plate

Too much is `equity:unidentified:found`. The two never cancel each other. Goods that turn up cost the average of the same goods, if there is one. A `count` of a ship says whether it is there: `{"item":"hauler","lot":"hauler-1","units":"1"}`.

### `gap`

`how` is `found`, `missing` or `given-up`. A cause that turns up later closes the gap [by itself](#late-and-wrong). If nobody will ever know, give it up. It takes all that is still missing there.

```json
{"kind":"gap","at":{"place":"aurora","purpose":"sell-plates"},"data":{"how":"given-up","goods":[{"item":"plate","units":null}]}}
```
> `equity:unidentified:missing` → `expense:shrinkage` 4.00<br/>`out:missing` → `out:lost` 1 plate

### `void`

Somebody told the same purchase twice. A `void` has the time of what it takes back.

```json
{"id":"ore-again","kind":"buy","at":{"place":"foundry","party":"kestrel"},"data":{
  "goods":[{"item":"ore","units":"20"}],"by":[{"as":"cash","place":"treasury","amount":"4200"}]}}
{"id":"ore-again-void","kind":"void","revision":2,"corrects":"ore-again","data":{}}
```
> `asset:cash` → `asset:stock` 42.00<br/>`in:bought` → `held:free` 20 ore<br/>`asset:stock` → `asset:cash` 42.00<br/>`held:free` → `in:bought` 20 ore

### `post`

Notes, shares and rare entries, line by line. It moves no goods: the other kinds do that, with their cost.

```json
{"kind":"post","data":{"moves":[{"unit":"share:lantern","amount":"100",
  "from":{"account":"holder:outstanding","lot":"lantern"},"to":{"account":"holder:register","lot":"lantern","party":"pilot-1"}}]}}
```
> `holder:outstanding` → `holder:register` 100 share:lantern

## Ships and modules

| What happens | Tell | Its cost |
|---|---|---|
| Bought | `buy` with `plant` | The price |
| Built | `begin` `as` `build`, `use` and `spend` into it, `yield` with `plant` and `final` | All that went into it |
| Taken from the shelf | `begin` `as` `plant` with one item | What it cost on the shelf |
| Flies elsewhere | `move` with `plant` | Stays |
| A module is fitted | `move` goods `to` the lot of the ship | Moves to the ship |
| It is taken out | `move` goods `from` the lot of the ship | Moves back to the shelf |
| Repaired | `spend` into `upkeep` | A cost, not a part of the ship |
| Sold, lost, scrapped | `sell`, `lose`, or `yield` with `final` | Goes with it, modules too |

**The first item of a lot is the ship. Every item that comes later is fitted to it.**

```json
{"kind":"buy","at":{"place":"foundry"},"data":{"goods":[{"item":"scanner","units":"1"}],"by":[{"as":"cash","place":"treasury","amount":"5000"}]}}
{"kind":"move","at":{"place":"foundry"},"data":{"goods":[{"item":"scanner","units":"1"}],"from":{"place":"foundry"},"to":{"lot":"hauler-1"}}}
```
> `asset:cash` → `asset:stock` 50.00<br/>`in:bought` → `held:free` 1 scanner<br/>`asset:stock` → `asset:plant` 50.00<br/>`held:free` → `held:service` 1 scanner

## Trips with cargo

What a trip costs lands with its goods, by units. The three plates cost 12.00, the trip 3 fuel.

```json
{"kind":"begin","at":{"lot":"trip-2","place":"aurora","purpose":"sell-plates"},"data":{"as":"run","with":"hauler-1","goods":[{"item":"plate","units":"3"}]}}
{"kind":"use","at":{"place":"foundry","purpose":"sell-plates"},"data":{"goods":[{"item":"fuel","units":"3"}],"into":[{"to":"trip-2","as":"fuel"}]}}
{"kind":"yield","at":{"lot":"trip-2","purpose":"sell-plates"},"data":{"how":"landed","goods":[{"item":"plate","units":"3"}],"to":{"place":"borealis"},"final":true}}
```
> `asset:stock` → `asset:stock` 12.00<br/>`held:free` → `held:transit` 3 plate<br/>`asset:stock` → `asset:wip:fuel` 15.00<br/>`held:free` → `out:used` 3 fuel<br/>`asset:stock` → `asset:stock` 12.00<br/>`held:transit` → `held:free` 3 plate<br/>`asset:wip:fuel` → `asset:stock` 15.00

## Orders

Vega gets half of a sell order, the rest comes back. A buy order works the same way: `begin` `as` `bid` with `cash`, `buy` `by` `{"as":"escrow","lot":"bid-1"}`, and `close` with `cash` for what is left.

```json
{"kind":"begin","at":{"lot":"ask-1","place":"foundry","purpose":"plates"},"data":{"as":"ask","goods":[{"item":"fuel","units":"20"}]}}
{"kind":"sell","at":{"place":"foundry","purpose":"plates","party":"vega"},"data":{"goods":[{"item":"fuel","units":"10","amount":"6000"}],"from":{"lot":"ask-1"},"by":[{"as":"cash","place":"treasury"}]}}
{"kind":"close","at":{"lot":"ask-1"},"data":{"to":{"place":"foundry"}}}
```
> `asset:stock` → `asset:stock` 100.00<br/>`held:free` → `held:reserved` 20 fuel<br/>`revenue:goods` → `asset:cash` 60.00<br/>`asset:stock` → `expense:goods` 50.00<br/>`held:reserved` → `out:sold` 10 fuel<br/>`asset:stock` → `asset:stock` 50.00<br/>`held:reserved` → `held:free` 10 fuel

## What ends on a date

A licence, a berth or an insurance has a price and a last day. Nothing else in the books gets old.

| You want | Tell |
|---|---|
| The cost at its end | `close` `into` the cost word, on the last day, or when the ship is lost or sold |
| The cost evenly by time | `spend` `by` the lot, without an amount, as often as you like |

A licence costs 30.00 for ten days. Four days are over.

```json
{"kind":"begin","effectiveMs":"864000000","at":{"lot":"licence-1","purpose":"sell-plates","party":"empire"},"data":{"as":"right","cash":[{"place":"treasury","amount":"3000"}],"dueMs":"1728000000"}}
{"kind":"spend","effectiveMs":"1209600000","at":{"purpose":"sell-plates","party":"empire"},"data":{"by":[{"as":"right","lot":"licence-1"}],"into":[{"as":"fee"}]}}
```
> `asset:cash` → `asset:right` 30.00<br/>`asset:right` → `expense:fee` 12.00

## Goods of others

What a mission lends or a guest leaves belongs to them. It is no gain when it comes and no cost when it goes.

```json
{"kind":"begin","at":{"lot":"mission-1","place":"aurora","purpose":"search","party":"empire"},"data":{"as":"custody","goods":[{"item":"medicine","units":"30"}]}}
{"kind":"close","at":{"lot":"mission-1"},"data":{}}
{"kind":"earn","at":{"purpose":"search","party":"empire"},"data":{"services":[{"as":"mission","amount":"8000"}],"by":[{"as":"cash","place":"treasury"}]}}
```
> `custody:owner` → `held:custody` 30 medicine<br/>`held:custody` → `custody:owner` 30 medicine<br/>`revenue:service:mission` → `asset:cash` 80.00

A part of them is handed in with `move`, `from` the lot. If they are lost, `lose` them out of the lot, and `spend` what you owe for them.

## No answer came

A pilot sends a command that costs 20.00, and the answer is lost. Did it happen? Set the amount aside until somebody knows.

```json
{"kind":"begin","at":{"lot":"order-1","place":"aurora","purpose":"search"},"data":{"as":"unresolved","cash":[{"place":"treasury","amount":"2000"}]}}
{"kind":"count","data":{"cash":[{"place":"treasury","amount":"307400"}]}}
```
> `asset:cash` → `asset:restricted` 20.00<br/>`asset:restricted` → `asset:cash` 20.00

| What settles it | What happens |
|---|---|
| A `count` of that till or shelf shows it | It comes back, the oldest command first. Here |
| A `count` does not show it | It is missing, like every other gap |
| A record says that it happened | `void` the `begin`, and tell what happened, with its true time |
| A record says that it did not | `close` the lot. All of it comes back |

Goods work the same way, with `goods` instead of `cash`. Until then it is no sale and no loss, and `memo:open:unresolved` shows since when it waits.

## Members and lenders

| What happens | Tell |
|---|---|
| A member brings credits | `collect` `from` `contributed` |
| A member brings goods or a ship | `gain` `how` `contributed`, with an `amount` |
| Credits or goods are shared out | `spend` or `use` `into` `distributed` |
| They will be paid later | `apply` `from` `declared` `to` `distributed`, then `pay` `to` `declared` |
| A member leaves with a ship | `close` its lot `into` `distributed` |
| We borrow | `collect` `from` `borrowed`, with a lot |
| Interest falls due | `spend` `by` `interest` `into` `interest`, then `pay` `to` `interest` |
| We pay back | `pay` `to` `borrowed` |
| Outsiders help without asking for anything back | `collect` `from` `support` |

## How a cost is found

| What | It costs |
|---|---|
| Goods that leave a shelf or a lot | The average there: cost × units ÷ all units. Each place and each lot is a pool of its own |
| What a job makes | The parts it used, and what was spent into it |
| What a trip brings | Fuel, tolls and fees of the trip. What it carried keeps its own cost too |
| Several goods for one amount | Their share, by units. If one of them is worth far more, say in `weight` what each would bring. Things that cannot be compared, such as a ship and its fuel, need a `weight` or an `amount` |
| Part of what is still to come | Its units ÷ (its units + `left`) |
| Something nobody paid for | Zero |
| Something nobody knows the cost of | Unpriced. What is made from it is unpriced too, by the largest share in any part |

Every rounding goes the same way, and nothing gets lost: 10.05 over the weights 6, 1, 1 and 2 is 6.03 + 1.01 + 1.00 + 2.01.

## Late and wrong

Entries are never changed. The books work the past out again and write a correction for every entry that comes out different.

```mermaid
flowchart LR
  A["Day 3: 60 water<br/>for 600.00"] --> B["Day 4: 30 of them used<br/>300.00"] --> C["Day 5: a count finds<br/>36.00 too little"]
  D["Day 6: the freight bill<br/>of day 3, 36.00"] -. "tells day 3 again" .-> A2["Day 3: 60 water<br/>for 636.00"] --> B2["Day 4, corrected:<br/>318.00"] --> C2["Day 5, corrected:<br/>nothing is missing"]
```

| What happened | Tell |
|---|---|
| A receipt turns up late | Its event, with its true `effectiveMs` and today's `admittedMs` |
| An amount was wrong | The event again under a new `id`, `revision` 2, `corrects` the first one, same `effectiveMs` |
| The time or the kind was wrong, or it never happened | `void`, and the right event under a new `id` |
| Something was found or missing, and now you know why | The event that explains it, with its true time. The gap closes by itself |

A correction has the `id` of the entry with `/r2`, `/r3` behind it. A report can show a day as it was known then, or as it is known now.

## One moment

Events of the same time have no order. The books find one, and the same events always give the same journal.

| First | Then |
|---|---|
| By kind, in this order | `open`; `buy` `gain` `collect`; `begin` `amend`; `move` `use` `spend` `work` `achieve` `post`; `yield`; `sell` `earn` `pay` `apply` `lose`; `close`; `impair`; `gap`; `count`; what is given up |
| What lacks its goods or its lot | Waits until another event of the moment brings them |
| What still lacks its goods | Is booked. The goods it lacks are found, without a cause |
| A till that is below zero when the moment is over | The credits it lacks are found, without a cause |

## What is refused

The program stops at the first event that it cannot book and says which one and why. It never guesses.

| It says | Because |
|---|---|
| `Place moon is not in the policy` | A typing error would open a second shelf. The same for a purpose |
| `trip-9 has not begun` | Something goes into or out of a lot that nobody began. The same after its end |
| `hauler-9 is no ship or machine of these books. The lot of a time line is the ship` | Hours need a ship that the books know |
| `Say where the ore is. job-1 holds some too` | The event is about `job-1`, and nobody says whether this ore lies in it or on the shelf |
| `trip-1 has collected cost. Say in into where it goes` | A lot cannot end while it holds a cost, goods or credits |
| `goods 1 ore: Unexpected field amount` | The books work out what goods cost that you use, move or make |
| `Say in weight how to share 4000` | Different things for one amount |
| `One side comes to 4000, the other to 4200` | What was paid and what was bought do not match |
| `pilot-2 belongs to lantern. Tell it as a move` | A sale to a member of the faction |
| `Say when it happened. If nobody knows, say when you learned of it` | `effectiveMs` is `null` |
