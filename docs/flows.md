# Flows: where everything went, and what came of it

**Every credit, every unit of goods, every pilot hour and every token ends in exactly one place.** `gaiap flows` names that place, follows each purchase to it, and shows for each purpose what it used and what came back. It works by section [607](../STANDARD.md#607--destinations-and-outcomes) of the standard.

```mermaid
flowchart LR
  J["journal"] --> F{{"gaiap flows"}}
  P["policy"] --> F
  F --> E["<b>ends</b><br/>where everything is now"]
  F --> O["<b>origins</b><br/>what became of each purchase"]
  F --> U["<b>purposes</b><br/>used, came back, verdict"]
  F --> L["<b>findings</b><br/>where it leaks"]
  F --> C["<b>checks</b><br/>both sides of every sum"]
```

```sh
gaiap close journal.ndjson policy.json > statement.json
gaiap flows journal.ndjson policy.json --statement statement.json > week-2.json
gaiap flows journal.ndjson policy.json --trace fuel-day-2
gaiap flows --compare week-1.json week-2.json
```

| A leader asks | Look at |
|---|---|
| Where did every credit, unit, hour and token go? | `ends`, and `edges` for the way there. [One chain](#one-chain-from-the-ore-to-the-sale) |
| What became of the fuel we bought from Vega on day two? | `--trace fuel-day-2`. [One purchase](#follow-one-purchase) |
| What did each purpose use, and what came back? Does it pay? | `purposes`, with `verdict` and `because`. [Verdicts](#how-a-purpose-is-judged) |
| Would our goods have brought more as they were? | `forgone`. [Beside the verdict](#what-stands-beside-a-verdict) |
| What do we save if we stop it? | What it used, less `shared`. [Beside the verdict](#what-stands-beside-a-verdict) |
| Where does a credit earn most? | `result` beside `average`, what was tied up on average, in `purposes` and `cuts` |
| Does our watch help? | `watch`. [A watch](#a-watch) |
| Where does it leak? | `findings`. [Leaks](#where-it-leaks) |
| What changed since last week, and why? | `--compare`. [Two weeks](#compare-two-weeks) |
| Which station, pilot, item or party brings it in, and which uses it up? | `cuts` |
| Who may spend, how much is left, and what did the officer get? | `authority` of a purpose. [Authority](#who-may-spend) |
| Is this goal lower than what we did before? | `lowered` beside each goal |
| What stops when one pilot leaves? | `alone` beside each purpose in `pilots` |
| What do we not know? | `range` of a purpose, `attributed`, `undated` and `detail` |

Every row names its entries, so every answer leads back to a receipt. The names of all fields are in [formats](formats.md#gaiap-flows1) and in the [schema](../schema/flows-v1.schema.json).

The stories on this page are in [examples/flow](../examples/flow). The page counts in credits, the files in hundredths: 4,200 cr is `"420000"`.

## One chain, from the ore to the sale

Lantern mines ore, hauls it to the Foundry, makes 40 plates and carries them to Aurora. 25 are sold, 5 are taken by pirates, 10 are still there. The report is [plates.flows.json](../examples/flow/plates.flows.json).

```mermaid
flowchart LR
  F["100 fuel<br/>2,000 cr"] --> O["400 ore<br/>at the Quarry<br/>3,000 cr"]
  W["labor<br/>1,000 cr"] --> O
  O --> H["400 ore<br/>at the Foundry<br/>3,200 cr"]
  G["10 fuel<br/>200 cr"] --> H
  H --> M["40 plates<br/>4,000 cr"]
  K["refining fee<br/>800 cr"] --> M
  M --> S["25 <b>sold</b><br/>2,500 cr"]
  M --> L["5 <b>lost</b><br/>500 cr"]
  M --> R["10 <b>held</b><br/>1,000 cr"]
```

| | There or came in | Ended |
|---|---|---|
| Credits | 100,000 + 4,500 of sales = 104,500 | held 100,210 + 1,200, sold 2,500, lost 500, used 90 |
| Fuel | 120 bought | used 110, held 10 |
| Ore | 400 mined | made into plates 400 |
| Plates | 40 made | sold 25, lost 5, held 10 |
| Hours | 9.5 | worked 5.5, travelled 4 |
| Tokens | 82,000 | used 82,000 |

| Purpose | Used, cr | Came back | Own hours | Hours in what it sold and lost | Verdict |
|---|---|---|---:|---:|---|
| `mine-ore` | 3,000 went on with the ore | | 4 | | feeds |
| `haul-ore` | 200 went on with the ore | | 3 | | feeds |
| `make-plates` | 800 went on with the plates | | 1 | | feeds |
| `sell-plates` | 2,500 + 90 + 500 lost = 3,090 | 4,500 cr, 25 of 30 plates | 1.5 | 7.5 | pays: 4,500 − 3,090 = 1,410 |
| `plates`, all of it | 3,090 | 4,500 cr | 9.5 | 7.5 | pays: 1,410, or 188 cr an hour |

The cost of mining is no loss of the mine, and it is not counted again at the refinery. It ends where the plates end. `full` in the row of `sell-plates` says whose money that was: 2,400 cr of `mine-ore`, 600 of `make-plates` and 90 of its own. The other 2 of the 9.5 hours are in the 10 plates that are still there.

## Where things end

| `end` | What ended there | Cr | Goods | Hours | Other |
|---|---|:-:|:-:|:-:|:-:|
| `held` | Still with the faction: cash, stock, open jobs, ships, stations, claims | ● | ● | | |
| `sold` | Given to a customer | ● | ● | | |
| `used` | Used up to do something: fuel, upkeep, fees, wear, work, travel, waiting, tokens | ● | ● | ● | ● |
| `made-into` | Became another product | | ● | | |
| `given` | Given away | ● | ● | | |
| `taxed` | Went to an authority | ● | | | |
| `paid-out` | Went to owners and lenders | ● | | | |
| `settled` | Paid back what was owed | ● | | | |
| `wasted` | Used up for nothing: idle capacity, waste | ● | | | |
| `idle`, `offline` | No work, not online | | | ● | |
| `lost` | Destroyed, taken, or no longer worth its cost | ● | ● | | |
| `unexplained` | Nobody knows. It is never spread over the others | ● | ● | | |
| `imputed` | Assumed, not measured | | | | ● |
| `achieved`, `claimed` | A result that was shown, a result that was only told | | | | ● |

Goods that belong to others are never among the ends. They stand in `nodes` as `held:custody`. Three more words tell the end of a single origin or trace:

| `end` | What happened |
|---|---|
| `returned` | It went back to where it came from: a refund, goods taken back |
| `overdrawn` | It filled a hole: more had left before than the books knew of |
| `pooled` | It went into the common purse, where nobody can follow it |

## Follow one purchase

On day two Lantern buys 300 fuel from Vega for 4,200 cr. 100 fuel for 1,000 cr were there already. `gaiap flows fuel.ndjson fuel.policy.json --trace fuel-day-2` answers with [fuel.trace.json](../examples/flow/fuel.trace.json):

```mermaid
flowchart LR
  B["<b>fuel-day-2</b><br/>300 fuel<br/>4,200 cr"] --> P(("400 fuel<br/>5,200 cr"))
  K["day one<br/>100 fuel<br/>1,000 cr"] -.-> P
  P -- "1,050" --> R["50 ore"]
  P -- "630" --> J["<b>held</b> 630<br/>in a job that<br/>is still open"]
  P -- "2,100" --> X["<b>lost</b> 2,100<br/>with a ship"]
  P -- "420" --> H["<b>held</b> 420<br/>as fuel"]
  R --> S["<b>sold</b> 630<br/>with 30 ore"]
  R --> T["<b>held</b> 420<br/>as 20 ore"]
```

630 + 630 + 2,100 + 420 + 420 = 4,200. Nobody can say which unit of fuel burned where. So every use takes its share of the pool: 4,200 of each 5,200 cr came from Vega.

| Command | Question |
|---|---|
| `--trace ENTRY` | Where did what this entry put in or moved come from, and where did it go? |
| `--origin KEY` | Where did this row of `origins` go? |
| `--end lost` | Where did everything come from that was lost? Works for each `end` except `settled` and `pooled` |
| `--purpose far-run` | What did this purpose put in, and what ended in its name? |
| `--end lost --purpose far-run` | Both at once |

### Where an origin starts

```mermaid
flowchart LR
  X["sales, support,<br/>loans"] --> C(("cash, claims<br/>and debts:<br/>one purse"))
  C == "an origin starts" ==> S["goods, ships,<br/>rights"]
  C == "an origin starts" ==> J["jobs and trips"]
  S --> J
  J --> S
  C == "an origin starts" ==> E["ends"]
  S --> E
  J --> E
  S -. "refund" .-> C
```

**Free cash is one purse.** The report never says that a certain sale paid for a certain purchase. An origin starts when value leaves the purse, and it is over when the value ends or goes back into the purse.

| What | One origin for each |
|---|---|
| Credits | way it was spent, item, place, purpose and party. Costs that go straight into a job or an end also keep their word, such as fuel or fee |
| Goods | way they came (`bought` `mined` `made` `salvaged` `looted` `received` `opening`), item, place, purpose and party |
| Hours, tokens, results | kind |

A refund takes the money of its own purchase first. Loans and debts are never matched with what they paid for: that is why `--end settled` is refused.

### What travels with the goods

The cost of goods is in credits. Six other things travel beside it, always in the same share as the goods:

| Travels | Shown as | So that |
|---|---|---|
| Hours | `fullMs`, `perHour`, `timeMs` | a sale knows the mining behind it |
| Tokens | `full`, `operator` | the same for what the operator used |
| Goods without a price | `unpriced`, `restsOn` | a margin that rests on them is marked and never looks free |
| What a friend took off the price | `friend-price` | the margin is known at a stranger's price |
| What others bid for the goods as they were | `forgone` | using them is held against selling them |
| Its share of a bill for several purposes | `shared` | a leader sees what stays when the work stops |

**An hour goes where its work went.** Tokens go the same way.

```mermaid
flowchart LR
  H["an hour<br/>of work"] --> J{{"Does its entry<br/>name a job?"}}
  J -- yes --> A["into what<br/>the job gives"]
  J -- no --> P{{"Is the aim to make,<br/>move or build?"}}
  P -- yes --> B["into all that the purpose<br/>made, built or brought<br/>somewhere in the period"]
  P -- no --> C["stays with<br/>the purpose"]
  B -. "nothing came of it" .-> C
```

So the hours of the mine end with whoever sells the plates. Hours of selling, guarding and serving are in no goods. Name the job in the entry, and the hours of each lot are exact.

`ownMs` are the hours that a purpose worked. `fullMs` are those of them that stayed, and the hours in what it sold, used and lost, also those of others.

### Where a thing is

```mermaid
flowchart LR
  L["locker, store"] --> A["<b>Aurora</b><br/>one station,<br/>one market"]
  D["hold of a<br/>docked ship"] --> A
  D -- "leaves with its cargo" --> W["on its way:<br/>no market"]
  W -- "unloads" --> B["<b>Borealis</b><br/>the cargo was<br/>brought here"]
```

Prices, fees, trades against each other and "brought somewhere" look at the station ([108](../STANDARD.md#108--six-dimensions)). The policy says to which station a store belongs, and the entry says where a ship is docked. Loading a docked ship brings nothing anywhere. What comes back to the station where it was loaded was brought nowhere.

### Goods that go back

| What happened within `limits.idleMs`, at one station, with one party | The report counts |
|---|---|
| Goods we bought go back to their seller | No sale. They leave at the price they came for, with the hours, free units and favors that this purchase brought. What more was paid is a gain, what less was paid is a cost |
| Goods we sold come back | No sale any more. What more or less they cost is a cost or a gain |
| Both for a friend, or for a party that nobody knows | The same, but a gain is only "at most" |
| One of the two deals has no receipt | At worst it never was, and the other one stands alone |

A gain on goods that went to and fro counts as a sale of the purpose ([317](../STANDARD.md#317--dealings-inside-the-group-and-with-friends)). At two different stations both deals stand if the party is independent.

## How a purpose is judged

The tree is in [607](../STANDARD.md#607--destinations-and-outcomes). `because` names the branch.

| `verdict` | Means | `because` |
|---|---|---|
| `pays` | It sold, and at least as much came back as it used | `revenue-covers-cost` |
| `serves` | It reached a goal that was set before the work | `goal-reached` |
| `feeds` | It sold nothing and has no goal, and all its cost went on with its goods. Judge what it fed | `goods-went-on` |
| `unfinished` | An order or a project still runs, and what it holds can close the gap | `nothing-sold-yet` `value-still-held` `goal-not-reached` |
| `costs` | It used more than came back, or missed its goal | `cost-exceeds-revenue` `nothing-sold` `goal-missed` |
| `quiet` | Nothing happened in the period, or nothing was used. What was taken back did not happen, if a record shows the correction | `nothing-happened` `nothing-used` |
| `unknown` | The books do not say enough | `no-goal-set` `goal-set-late` `no-result-recorded` `result-not-proven` `no-purpose-named` `not-in-the-policy`, or the gap that could turn the answer |

A goal of zero is no goal. Beside a goal stands what the same purpose reached in the period before, for as many days ([1001](../STANDARD.md#1001--responsibility)). If the goal is below that, `lowered` says by how much. The verdict stays as it is. A parent is judged with everything below it. Its row shows its own amounts, and `whole` adds the children, each posting once.

| Its goods | Has it fed somebody? |
|---|---|
| Were used, sold, given away or built in, by another purpose or by none | Yes |
| Are in a job of another purpose that runs, or paid for work in it | Yes. For a service only if it put something in during the period |
| Were brought to another station by the purpose itself | Yes. Its work ends there |
| Lie on a shelf, are only set aside or on their way, or were sold and came back | No |

### From the start, or for the week

```mermaid
flowchart LR
  A["<b>week 1 of an order</b><br/>10 crates bought: 100 cr<br/>search for a buyer: 40 cr"] --> B["<b>week 2</b><br/>all crates sold: 130 cr"]
  B -- "the week alone" --> C["130 − 100 = <b>+30</b>"]
  B -- "since its first entry" --> D["130 − 100 − 40 = <b>−10</b>"]
  D --> E["<b>costs</b>"]
```

| Level | Judged by | Can be `unfinished` | `span` |
|---|---|---|---|
| `order`, `project` | All it used, brought back and reached since its first entry, or since its approval if that came first | For 30 days from then, or until it is closed. The policy has no field for its end, so `endsMs` shows that date | `start` |
| `initiative`, `standing` | The period alone, against the goal of that period | Never | `period` |

Every list shows the period. If an order began before it, `toDate` has the sums since then beside it. `older` marks work that is older than the books: its sums start where the books start.

### What could change the answer

Each gap widens the `range` of the result. If the verdict is not the same at both ends of the range, it is `unknown`.

```mermaid
flowchart LR
  A["<b>pal-trade</b><br/>sold 20 oxygen for 400 cr<br/>that cost 100"] --> B["result 300"]
  B --> C{{"The buyer is a friend.<br/>Strangers bid 3 cr"}}
  C --> D["20 × 3 − 100 = <b>−40</b>"]
  C --> E["400 − 100 = <b>300</b>"]
  D --> F["unknown,<br/>because friend-price"]
  E --> F
```

| Gap | Could lower the result by | Could raise it by |
|---|---|---|
| `unexplained-receipt` | | the amount |
| `unexplained-payment` | the amount | |
| `missing-goods` | their cost, for whoever they came from. If nobody bought them, for the purposes of the pilots who last had them | |
| `unpriced-input` | the units at the independent ask, or without a limit if there is none | |
| `friend-price`, `unknown-party` | what a sale brought above the independent bid, or above what was paid by the cutoff, whichever is more, less what is lost already. All of it if there is no bid. A bid below half of what others ask is none ([403](../STANDARD.md#403--independent-price)). A gain on goods that went to and fro. For an input from a friend: what was taken off the ask, or without a limit if there is none. Asks at the station of the purchase come first, and those of other stations fill what is left | |
| `friend-owes` | what a friend or an unknown party has not paid back by the cutoff, if it was lent or paid in advance in the time that is judged | |
| `no-evidence`, `same-receipt` | what the entry brought. For a sale to a friend or an unknown party what `friend-price` would take, if that is more | what it cost |
| `no-time` | what the entries cost, and what a friend or an unknown party is said to have paid | what they brought |
| `no-purpose` | costs that name none and may belong to it, [as shown below](#costs-that-name-no-purpose) | what such entries brought |
| `loss-elsewhere` | losses of its own goods and lots that stand under another purpose. Only for a purpose that is to `earn` | |
| `sits-still` | jobs and claims past their limit ([318](../STANDARD.md#318--nothing-sits-still)), as far as nothing came back by the cutoff | |
| `late-receipts` | what came too late for the last report, if that happened again and again ([805](../STANDARD.md#805--materiality)) | the same, if it was income |
| `statement` | what [the statement](#one-verdict-in-both-reports) finds beyond all of these | the same |

If an entry never was, later work took other goods out of the pool, at another cost. So the report works out the pools, the jobs and the deals that undo each other a second time without it. `costsOfOthers` in a finding says how much that moves for the purposes of others.

A thing can be lost only once ([805](../STANDARD.md#805--materiality)). Lantern sells plates that cost 80 cr to a friend, who promises 200 cr. Nobody else bids for plates:

| What became of the 200 cr | Result, cr | At worst, cr | `gaps` |
|---|---:|---:|---|
| Still open | 200 − 80 = 120 | 0 − 80 = −80 | `friend-price` −200 |
| Past the limit | 200 − 80 = 120 | 0 − 80 = −80 | `sits-still` −200, `friend-price` 0 |
| 150 given up, 50 open | 200 − 80 − 150 = −30 | 0 − 80 = −80 | `friend-price` −50 |
| All given up | 200 − 80 − 200 = −80 | 0 − 80 = −80 | `friend-price` 0 |
| Paid two days after the end, known by the cutoff. Vega bids 150 | 200 − 80 = 120 | 150 − 80 = 70 | `friend-price` −50 |

One receipt shows one event ([805](../STANDARD.md#805--materiality)). If a later entry has the same receipt and differs in nothing but id, time or purpose, it may be a repeat. North rents out a berth for 50 cr. North and South spend 20 cr each, and Station holds both:

| Second entry with the same receipt | North, cr | At worst | South, cr | At worst | Station, cr | At worst |
|---|---:|---:|---:|---:|---:|---:|
| For North, an hour later | 100 − 20 = 80 | 50 − 20 = 30 | 0 − 20 = −20 | 0 − 20 = −20 | 100 − 40 = 60 | 50 − 40 = 10 |
| For South, an hour later | 50 − 20 = 30 | 50 − 20 = 30 | 50 − 20 = 30 | 0 − 20 = −20 | 100 − 40 = 60 | 50 − 40 = 10 |
| For North, but another pilot, party or place | 100 − 20 = 80 | 100 − 20 = 80 | 0 − 20 = −20 | 0 − 20 = −20 | 100 − 40 = 60 | 100 − 40 = 60 |

An event marked `uncertain` moves nothing and widens no range. It is a question in `findings`. An entry without a time that was known before the period began belongs to an earlier report. It counts only for an order that is judged since its first entry.

### Costs that name no purpose

```mermaid
flowchart TD
  E["an entry names<br/>no purpose"] --> L{{"Is it a loss or waste?"}}
  L -- yes --> O["<b>It is booked</b> to whoever bought<br/>or made the goods, or began the lot"]
  L -- no --> P{{"Did its pilot also work for<br/>a purpose in that period?"}}
  P -- yes --> A["<b>At worst</b> it was for<br/>each purpose of that pilot"]
  P -- no --> G{{"Did it take goods that<br/>a purpose bought or made?"}}
  G -- yes --> S["<b>At worst</b> that purpose<br/>bears its share"]
  G -- no --> N["It stays with nobody"]
```

> **Example.** Guests pay the shop 60 cr for water that cost 40 cr. `pilot-1`, who runs the shop, burns fuel for 25 cr and names no purpose. The books say 60 − 40 = +20 cr. At worst it is 60 − 40 − 25 = −5 cr, so the verdict is `unknown`, because `no-purpose`.

### One verdict in both reports

The [statement](formats.md#gaiap-statement1) decides the verdict of each purpose. It tries open entries together, not one by one, and runs every deal again without them. With `--statement` this report takes the verdicts from there, with both ends. Without it each open entry is tried alone, what each could change is added up, and the verdicts here are provisional.

| The statement says | This report alone | With the statement |
|---|---|---|
| −10 to 20 cr, not sure | 20 cr, `pays` | −10 to 20 cr, `unknown`, because `statement` |
| 5 cr or more, without a limit, sure | 20 cr, `pays` | 5 cr or more, `pays` |
| 20 cr, sure | −30 to 20 cr, `unknown`, because `friend-price` | The same: the wider end counts. `narrower` names the purpose, because one of the two reports is wrong |
| Sure of `costs` | 20 cr, `pays` | The check `verdicts-agree-with-the-statement` fails |
| Another amount, entity, epoch or period | | It is refused |

`statement` at the top names the journal and the policy that the statement was made from. It counts how many purposes the statement `judged` and for how many its range was `wider`. Without `--statement` it is `null`.

## What stands beside a verdict

Four questions that the verdict does not answer. None of them changes it.

| Question | Field | Meaning |
|---|---|---|
| Would the goods have brought more as they were? | `forgone` | What others bid for goods that were used up, made into something or carried away, above what they stood at |
| What do we save if we stop it? | `shared` | Its part of bills that one entry divided between it and others. That part stays when the work stops |
| What does it tie up? | `average`, `capital`, `holds` | What stood with it on average, what it put in and is still there at the end, and what a running order still has in its hands |
| Does our watch help? | `watch` | What was lost where it stands, in this period and in the one before |

### Goods that others want

```mermaid
flowchart LR
  O["40 glass<br/>bought for 320 cr"] --> M["<b>lens-shop</b><br/>fee 80 cr"] --> S["lenses sold<br/>for 600 cr"]
  O -. "Vega bid 20 cr for each" .-> V["as it was:<br/>800 cr"]
```

| | Cr |
|---|---:|
| Result: the lens shop `pays` | 600 − 320 − 80 = 200 |
| `forgone` | 800 − 320 = 480 |
| Beside a sale of the glass | 200 − 480 = −280 |

So `better-as-it-was` asks what the lenses are good for. The books and the verdict stay as they are. The amount goes on with the goods: if the lenses still lie on the shelf, nobody is asked yet.

### A bill for several purposes

Aurora costs 100 cr of rent. One entry puts 25 cr on the shop and 75 cr on the station. Guests pay the shop 60 cr for water that cost 45 cr.

| | Shop, cr |
|---|---:|
| Result: it `costs` | 60 − 45 − 25 = −10 |
| `shared` | 25 |
| If the shop closes, the rent stays | 60 − 45 = 15 less |

For a parent only what is divided with purposes outside it counts. If the shop and the station have one parent, its `shared` is 0.

### A watch

What a watch prevented, nobody can show ([607](../STANDARD.md#607--destinations-and-outcomes)). So beside a purpose that is to `defend` stands what happened at its places instead:

| `watch` of `quarry-watch` | `before`, last week | `now`, this week |
|---|---:|---:|
| `ownMs`, hours on watch | 0 | 12 |
| `used`, cr | 0 | 20 |
| `lost` at the Quarry, cr | 64 | 9 |
| `placeless`: lost, and nobody wrote where, cr | 5 | 0 |
| `stake`: what one raid could cost, cr | 85 | 90 |
| `stake`, if others ask 2 cr this week for ore that cost 1 cr | 85 | 180 |

| | |
|---|---|
| Its `places` | Those that its hours, costs and results name in either of the two weeks, with all that lies in them. A watch over a system covers its stations, and a watch at a station covers its stores and docked ships. If it names none, it covers everything |
| `lost` | Whatever anybody lost there. Units without a price are in `unpriced` |
| `stake` | The one of these places where it would cost most to replace what stands there ([507](../STANDARD.md#507--exposure-to-one-raid)), at what others ask. What nobody offers counts at its carrying amount: `carried` says how much of the sum that is. Goods with neither are named in `unpriced`. Insurance is not taken off, because the books do not say what it covers |
| `before` | `null` if the books begin later |

### What it ties up

| Stands with | |
|---|---|
| Who bought, made or began it, until it ends or goes into the work of another | Goods, jobs, ships, rights, money set aside. Claims, less their allowance: the oldest claims first |
| Nobody | Free cash, and what a shelf lacks |

All purposes together, and the row for no purpose, tie up all but the cash. The check `purposes-tie-up-all-but-cash` says so.

## Where it leaks

A finding is a question to the leader, never an instruction ([802](../STANDARD.md#802--decision-rights)). It has an amount, a share of something named, and entries. A week with [everything in order](../examples/flow/clean.ndjson) gives none. The [same week with leaks](../examples/flow/leaks.flows.json) gives every kind in the table but two: `below-zero` needs books that are broken, and `late-receipts` needs earlier weeks.

| Leak of 607 | `kind` | Asks when |
|---|---|---|
| Loss or waste | `loss` `waste` | something ended as `lost` or `wasted`. `recovered` says what came back. If the entry names no purpose, `purposes` says who bears it |
| Unexplained | `unexplained` | money or goods were found, or are missing |
| | `below-zero` | more left than the books held |
| No purpose | `no-purpose` | costs or hours name none, or goods that were bought without one still lie unused. `unjudged` names the purposes whose verdict that leaves open |
| No result | `no-result` | a purpose used something, nobody recorded what came of it, and there are no goods and no open job to show for it |
| | `goal-missed` | its time is over, and the goal is not reached |
| | `unproven-result` | the goal is reached only with results that nobody showed |
| Uses more than it brings | `route-loss` | an `earn` purpose sold something and has the verdict `costs`, and fuel and freight are at least the gap |
| | `losing` | an `earn` purpose has the verdict `costs` for another reason. `shared` says how much of its cost stays if it stops |
| Looks good | `unpriced-input` | it pays only because an input has no price. `breakEven` is the price per unit up to which it still pays |
| | `friend-price` `unknown-party` | it pays only because a friend or an unknown party paid more than strangers bid, or a friend sold for less than strangers ask |
| | `friend-owes` | it pays only if a friend or an unknown party gives back what it was lent |
| | `loss-elsewhere` | it pays only because losses of its goods stand under another purpose |
| | `only-with-help` | it pays only with support, grants, or recoveries above its own losses. `help` lists them |
| | `better-as-it-was` | it pays, but its input would have brought more as it was. `goods` names it, each with the best bid |
| Dear to make or fetch | `dear-make` `dear-fetch` | goods or a new ship cost more when they reached a place than an independent ask there. `forgone` is the part of that cost which others would have paid for the input |
| Against each other | `crossed-trades` | pilots bought an item or a ship at a station for more than others of the group sold one there. A deal that names no pilot counts as one of its purpose |
| Idle pilots | `idle-time` | a pilot was idle for a quarter or more of the recorded hours online |
| Stock that never moves | `still-stock` | none of it left since the middle of the period, and for at least half of `limits.idleMs`. Of goods declared for use only what is above the use of three periods. What was sent on counts as used here, but never more than all of Lantern used up |
| Ships that never fly | `idle-asset` | a ship or a machine was in use at no time since the middle of the period, and for at least half of `limits.idleMs`. In use means: a trip, a job or an hour of work names it, or it went to another place. Asked only for an item of which the books name at least one |
| Waits too long | `unfinished-job` `late-shipment` `old-claim` `overdue-debt` `overdue-promise` | it is past its due date. Without a date: it is open longer than every one of its kind that ended. If fewer than three ended: longer than half of `limits.idleMs`. A promise to pay or to deliver is asked about only if it has a date. What was given up of an old claim is no longer asked about: `givenUp` says how much |
| Too little per hour | `low-per-hour` | an `earn` purpose brought less for an hour of work than `limits.perHour` asks, even if every gap turns out well |
| Past its authority | `over-budget` `over-allocated` | more was spent and promised than the ceiling, or more was handed down |
| | `without-authority` `while-paused` `after-close` | something was spent before the approval, during a pause or after the end |
| | `closed-with-duties` | a closed purpose still owes something |
| | `officer-paid` | cash went to the officer who answers for the purpose. `timeMs` and `perHour` show for how much work |
| The books do not say | `no-evidence` `same-receipt` | entries without a receipt turn a verdict, or two entries with one receipt differ in nothing but id, time or purpose |
| | `no-time` `uncertain` | entries have no time, or nobody could confirm that something happened |
| | `late-receipts` | receipts keep coming after the report, and as much again would turn a verdict |

| To keep the list short and honest | |
|---|---|
| It ends with the answer | Book the receipt, the count, the price, the purpose, the result or the revision that was missing, and the question is gone. Nothing has to be ticked off |
| One loss is told once | What a child purpose told is taken off the parent. Goods in an open job are told with the job |
| What still runs is marked | `stillRunning` is how much of the amount belongs to unfinished orders below. It may still come back |
| Small amounts stand together | At most 5 rows of a kind are shown, none below `materiality`. The others share one row marked `rest`, with their number, their sum and what they have in common |
| The largest share comes first | `weight` is the amount in millionths of all that was there or came in, in the same unit. Credits and hours come before goods |
| What was settled in time is no question | A claim that was paid, a job that ended, a debt or a promise that was met, or an amount that was explained after the end: if it has a receipt and was known by the cutoff, `settled` in the row says so, and the question is only about the rest |
| Nothing fires on a guess | No entry, no finding. A finding about a price needs a quote not older than `limits.freshMs` |

## Compare two weeks

`gaiap flows --compare week-1.json week-2.json` splits the change in the order of section [402](../STANDARD.md#402--explaining-a-change). The steps always sum to the change ([weeks.change.json](../examples/flow/weeks.change.json)):

| Step | Cr | Then | Why |
|---|---:|---:|---|
| Week 1 | | 6,010 | |
| `started` | +330 | 6,340 | plates +300 and ice +30 are new |
| `stopped` | −150 | 6,190 | no scrap any more |
| `quantity` | +2,621.28 | 8,811.28 | more water and oxygen |
| `mix` | −61.28 | 8,750 | more of it was oxygen, which brings less |
| `place` | +600 | 9,350 | more of the water was sold at Borealis, where it brings more |
| `price` | +600 | 9,950 | guests at Aurora paid 55 instead of 50 |
| `cost` | −240 | 9,710 | water at Aurora cost 22 instead of 20 |
| `other:other-costs:rent` | −50 | 9,660 | rent |

| `relation` | The two reports cover |
|---|---|
| `restates` | the same time, and the second knows more |
| `next` | one period and the one right after it |
| `later` | periods with a gap between them |

`restated` lists closing amounts of the first report that are no longer the opening of the second. Lists that one of the reports had cut give `null`, never 0, and `folded` names them. Print both reports with `--rows all --findings all` to compare every row.

## Who may spend

```mermaid
flowchart LR
  X["<b>expansion</b><br/>ceiling 10,000<br/>handed down 12,000:<br/><b>2,000 too much</b>"] --> A["<b>wing-a</b><br/>ceiling 5,000<br/>charged 100<br/>remaining 4,900"]
  X --> B["<b>wing-b</b><br/>ceiling 7,000<br/>charged 100<br/>remaining 6,900"]
  D["<b>dock</b><br/>ceiling 5,000<br/>charged 5,600:<br/><b>600 too much</b>"]
```

> `remaining` = `ceiling` − `charged` (spent or used up) − `committed` (promised to pay)

`authority` counts from the first entry, with everything below the purpose, each posting once. `direct` is the purpose alone, `inPeriod` this period alone, and `delegated` is the sum of the ceilings handed down.

`toOfficer` is the cash that went to the officer who answers for the purpose in the period, with the hours they worked for it. Nobody else agreed to it ([1003](../STANDARD.md#1003--appropriations-and-spending)). For 12 cr and 6 hours, `perHour` is 2 cr.

What went wrong stands in `exceptions` and is asked about in `findings`. Two words stand only in `exceptions`: `late-revision` (something was spent before the revision that covers it was known) and `closed-parent` (it is open, but the purpose above it is closed).

| Counts as charged | Does not |
|---|---|
| Money, or a debt, that becomes goods, a job, a ship, a right or a cost | Moving, making or selling what was already charged |
| A cover that is paid out for others ([310](../STANDARD.md#310--loans-deposits-and-guarantees)) | A loss, a write-down, missing goods, a claim written off |
| Cash that is missing in the name of the purpose | Money lent, paid back or moved |
| Less: refunds | |

## How big a report gets

| Option | Limit | Usual |
|---|---|---:|
| `--edges` | Rows of `edges`. Above it, edges that differ only by pilot are joined, then by lot, party, place, item and purpose. `detail.edges.keeps` says what is still apart | 4,000 |
| `--origins` | Rows of `origins` in credits, and a tenth of it for each other unit | 120 |
| `--ends` | Ends listed for one origin | 10 |
| `--rows` | Rows of each list in a purpose, a pilot or a cut | 20, down to 5 with many purposes |
| `--findings` | Findings | 50 |
| `--refs` | Entry ids in a row. `count` always has their number | 8 |
| `--apart` | Origins that are kept apart while following. The smallest beyond it are joined, by unit and purpose | 1,000 |
| `--all` | Everything except `--apart` | |

Each limit takes a number or `all`. **What is cut is never dropped.** It stands in a last row, `rest`, with its exact sum, or in `detail`. A made up journal with 1,000,000 entries, 408 purposes and 296 pilots gives a file of 4 MB.

## What it cannot say

| Question | Why not |
|---|---|
| Which sale paid for this ship? | Cash is one purse |
| What caused the result at Aurora? | A cut shows where a result stands, not what caused it. Water that paying guests drank is a cost of the item water, and their payment names no item. Judge work by purpose ([602](../STANDARD.md#602--performance)) |
| What will it cost to finish? | The policy has no estimate |
| Which ship flew a trip that names none? | The journal does not say. `attributed` counts these trips |
| Is this a ship or a building? | The journal does not say. A thing of a kind that no trip, job or hour ever named is not asked about. `attributed` shows what such things cost |
| Is there more stock than the floor? | The policy has no floors. Stock declared for use is held against what was used |
| Did a friend post this quote, and what shows it? | A quote in the policy names neither its sender nor a record. Each one counts as independent |
| Since when is this party independent, and what shows it? | The policy names one kind for each party, without a date or a record |
| Would the stock still bring what it cost? | A verdict looks at what was sold. `gaiap close` holds stock for sale against the bids ([306](../STANDARD.md#306--stock-for-use-and-stock-for-sale)) |
| Does this work bring enough for an hour? | Only if the policy sets `limits.perHour`. The report repeats the limits it used |
| What does this pilot hold? | Only if the policy lists the wallets, lockers and ships of the pilot as places below the pilot's name ([1009](../STANDARD.md#1009--members)). Until then `capital` is `null` in the cut by pilot |
| Do two open entries hurt only together? | It tries each alone. The statement tries them together: use `--statement` |
| Were the entries of the statement the same as these? | It compares entity, epoch, period and the result of every purpose, and it repeats the hash of the journal. It cannot work out that hash itself |

## The exact rules

For whoever writes a second program. [tests/flow_twin.py](../tests/flow_twin.py) is one: it states the same rules again in Python, and random journals must give the same edges, origins, purposes and open items in both. The [proofs of `tally`](proofs/tally.md) show for the same model that shares leave nothing over and that every origin is kept in full.

<details><summary><b>Order</b></summary>

| Rule | |
|---|---|
| Corrections | An entry and its corrections are one event. It stands under the last id that a person wrote |
| By time | By the time it took effect. At one time, entries that only write hours or tokens come first, then by id |
| At one time | Whoever brings goods or money into a pool, or raises a claim, comes before whoever takes from it, pays it, writes it off or doubts it. So no name decides what came first |
| In a circle | Those that find enough go first, by id. If none finds enough, only the first goes |
| Inside an entry | First what goes back out of all pools, then what comes from outside or from the purse, then what feeds a job, then the rest. A move waits until its pool holds enough |
| First entry of a purpose | The first that names it or something below it. An order or a project begins with its approval if that came first, and so does what stands above it |

</details>

<details><summary><b>Pools and origins</b></summary>

| Rule | |
|---|---|
| Pools | Stock: item and lot at a place, or for the whole faction with `"pools":"entity"`. Jobs, ships and rights: each lot. Goods: each shelf |
| Goods set aside | They stay in the pool of their place: like units cannot be told apart. So an origin's `ends` count them under `free`, and `nodes` says how many are set aside for which lot. Only if the books moved their cost to a lot of its own are they a pool of their own |
| Shares | Origins stand in the order in which they entered the pool. The running total of each is rounded to the nearest unit, halves up. Taking everything takes every part |
| More than there is | The missing part gets the origin `overdrawn`. What comes in later fills that hole first and ends as `overdrawn` |
| Refunds | What goes back to the purse or to a seller takes its own origin first, then a share of the others |
| Cuts and rest rows | The largest rows stay. The others are summed, one row for each kind of unit |
| Two that stand equal | The name decides, letter by letter |

</details>

<details><summary><b>What travels beside the cost</b></summary>

| Rule | |
|---|---|
| Jobs | It waits in the job. It is shared over what leaves by cost, or by units if no cost leaves. If nothing ever left, hours and tokens stay with whoever worked them, and goods without a price with whoever began the job |
| Hours and tokens without a job | Shared over what the purpose mined, made, salvaged, looted, finished building or brought to another station in the same period, by the cost it arrived with, or by units if nothing has a cost. Time before the report is cut into periods of the same length. Goods that come back to the station they left count for nothing. A purpose that the policy does not list counts as one that makes |
| Goods without a price | Goods that no credits reached in the entry that brought them, except from their own stock. A later bill for goods that were bought takes the mark off. Books that count `unpriced:` units are taken at their word |
| Ships and buildings | What came straight into service cost what its line took in with that entry, for the same lot. Its hours, and what it rests on, came with that money |
| Bids for goods as they were | Goods that are used, put into a job or carried away count at the bids of their station, less fee and tax at the rate of the last own sale there in an earlier moment, if that is more than they stand at. Each unit of a bid serves once, in the order of use. The amount goes on with the goods. Goods that go back to their seller lose it |
| A bill for several purposes | The moves out of one source that differ in nothing but the purpose. Jobs of several purposes and idle time count as one cost. Work out of one purse joins the only other kind of cost out of that purse, and stands apart if there are several. If every purpose also gives units of its own, or if the entry buys goods or ships, it is no common bill. What came with the opening is none either |
| A refund of such a bill | It takes the common part back first. Any other refund takes own cost back first |

</details>

<details><summary><b>Goods that go back, and things that are sold</b></summary>

| Rule | |
|---|---|
| Back to their seller | The oldest purchases from this party at this station go back first, each at its own price. If the pool holds less than that price, or if nothing stays in it, all that it holds leaves. What goes back leaves before the rest of the entry, with the hours, free units and favors that its purchase brought |
| Without a record | If nobody can show the purchase, or if its price was different in an earlier version, the goods were at worst sold at the average |
| What an entry brings and hands back | Counts on balance |
| A ship, a machine, a building or a right that is sold | A sale. Its price is all that the buyer paid: the part that gives back what it cost, and the gain. `back` shows the gain alone. The price is what is tried against an independent bid |
| A gain and an open claim of the same deal | For one purpose, or for what stands above both, only the larger of the two is lost. If two purposes have them, the claim is lost where it began, and the gain where it was made |

</details>

<details><summary><b>Losses and nameless costs</b></summary>

| Rule | |
|---|---|
| A loss without a purpose | Goods: whoever bought or made them, by their shares in the pool. A lot: whoever began it, which is the first entry that names it. What a lot lacks belongs to them too |
| What came back for it | Goes to the same purposes as the loss of the same lot, or else of the same item |
| Who did it | The pilot of the entry, or else the pilot whose place the goods left. Whoever counts, or writes something down, is not the one who lost it |
| A cost without a purpose | At worst it was for every purpose that this pilot worked for in that period. An order or a project counts only if it had begun by then. What no such pilot did is shared by the goods that it took |
| Income that is no sale | Support, grants, gains without a deal and debts that were let off never count as a sale, at either end of the range |

</details>

<details><summary><b>Prices</b></summary>

| Rule | |
|---|---|
| Station | A price counts for all stores of a station and for the ships docked there |
| Offers | Each unit that others ask or bid for serves once: sure deals first, then the others, then by time. What came back frees its offer |
| A friend's deal without a record, or a repeated one | The worse of two: it did not happen, or it did at a friend's price. Without a time no bid can be the nearest one, so such a sale brings nothing at worst |
| A friend's sale that was changed without a record | Every earlier version is tried at the bids that are left |
| Not paid by the cutoff | What is still open of the claim that the sale made. The oldest claim is paid first. A new name or a loan is no payment. A payment that nobody can show, or whose receipt was told before, was at worst never made |
| Lost only once | A claim that was given up, stands behind an allowance or is past its limit is taken out of what `friend-price`, `unknown-party`, `no-evidence` and `same-receipt` take from its sale. If its loss stands under another purpose, the purpose of the sale stays open, and a parent of both counts the loss once |
| No price, no claim | A price of zero is no price. What only secures a loan is no claim that waits |

</details>

<details><summary><b>Repeats and late receipts</b></summary>

| Rule | |
|---|---|
| One receipt, several entries | The first one stands, whatever purpose it names, and at worst the others did not happen. If they name the same time, the one that was known first counts as the first. Entries that are linked through several receipts are one event. A cost that was only worked out may differ, because it follows from the pool. An entry that books nothing else, such as a day of wear or of a premium, is a repeat only if time, purpose and amounts are the same too |
| Receipts that keep coming | Looks at the three periods of `lookBackMs` before the report. An entry came late if the report of its own time could not know it: it came after `prior.knownByMs`, or longer after the end than this report waits. If at least two of the three changed the result the same way, each by at least a tenth of the last one, this report may still change by as much as the last one. If it is shorter than those periods, by the same part of it. Nothing is expected of a purpose that did nothing in the period, and nothing counts from before the books were kept. Results in native units follow the same rule |

</details>

<details><summary><b>What is open</b></summary>

| Rule | |
|---|---|
| What an order holds | The largest of three, at cost: its open jobs with all that is set aside for them, its own money that is still in stock or in jobs, and the goods it brought to a shelf that nobody took. Goods of a pool count at its average |
| Settled after the end | What left the open account after the end, if the entry has a receipt, was not only asserted and was known by the cutoff. Each entry counts with its corrections, and the oldest part goes first. What Lantern holds or is owed is settled only by what came back for it, never by a loss, an allowance or a credit note. The age of the rest is that of its oldest part. Doubts about claims and jobs look at the rest alone. An amount that was explained after the end still widens the range, because the books count it later |
| Since when something waits | Since the entry that began it. The oldest is settled first. A new name, another party, a split, or a loan in place of a bill keeps the date. So does a loan to somebody who paid back an older one within `limits.idleMs` before or after, up to what came back. What ended in the moment it began is no measure for others |

</details>

<details><summary><b>Time, pilots and goals</b></summary>

| Rule | |
|---|---|
| On average | Each amount times the time it lay there, ÷ the length of the period. Each row is rounded for itself, to the nearest unit, halves up |
| Reached before | Results with a receipt that took effect in the time of the same length before the report, of the purpose and all below it. Unknown, `null`, if the books begin later |
| Looking back | "For use" is held against three periods before the end of the report, each as long as the report and at least 7 days: `lookBackMs` |
| Paid to an officer | Cash that left the faction to the officer in force at that time, as far as it was known when the entry was booked. A purpose without a revision has the officer of the next one above it. Nothing is set off against it. The hours are those that the officer worked in the period for the same purpose, or for one below it without a revision of its own |
| Alone | Nobody else is named in an entry of that purpose in the period |
| Ships and machines in use | From the entry that marks one as `memo:open:busy` to the one that takes the mark off. Hours count at the time of their entry, and so does the move to another station. What nobody used yet counts from the day it came |

</details>

<details><summary><b>Rows and their entries</b></summary>

| Rule | |
|---|---|
| Entries of an end | Those that put something in, and those that took something back out |
| Number of entries | Each counts once, even if several parts of the row name it. The largest are listed |

</details>

## Checks

A report whose sums do not meet says so: `holds` is `false`, with both sides.

| Check | Left | Right |
|---|---|---|
| `every-credit-ends-once` `every-unit-of-goods-ends-once` `every-pilot-hour-ends-once` `every-token-ends-once` | what was there and came in | what ended and is held |
| `every-result-is-claimed-once` | results measured | results of purposes |
| `every-origin-ends-in-full` | what an origin put in | its ends |
| `goods-carry-their-work` | hours and tokens worked | those that ended with goods, or still travel |
| `cut-by-place` `cut-by-pilot` `cut-by-item` `cut-by-party` | the result | the sum of the cut |
| `purposes-tie-up-all-but-cash` | the average of all but the cash | the averages of the purposes and of the row for no purpose |
| `verdicts-agree-with-the-statement` | purposes that the statement judges | those with the same verdict here, or with `unknown` |
| `what-went-in-ends-once` `what-ended-came-from-somewhere` `each-origin-gives-what-its-ends-say` | in a trace: what was asked about | what was found |

`toolchain/tc check --only flow` runs the hand-worked stories, random journals against the second program, planted leaks, and reports that somebody changed.
