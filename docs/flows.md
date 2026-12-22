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
gaiap flows journal.ndjson policy.json > week-2.json
gaiap flows journal.ndjson policy.json --trace fuel-day-2
gaiap flows --compare week-1.json week-2.json
```

| A leader asks | Look at |
|---|---|
| Where did every credit, unit, hour and token go? | `ends`, and `edges` for the way there. [One chain](#one-chain-from-the-ore-to-the-sale) |
| What became of the fuel we bought from Vega on day two? | `--trace fuel-day-2`. [One purchase](#follow-one-purchase) |
| What did each purpose use, and what came back? Does it pay? | `purposes`, with `verdict` and `because`. [Verdicts](#how-a-purpose-is-judged) |
| Where does it leak? | `findings`. [Leaks](#where-it-leaks) |
| What changed since last week, and why? | `--compare`. [Two weeks](#compare-two-weeks) |
| Which station, pilot, item or party brings it in, and which uses it up? | `cuts` |
| Where does a credit earn most? | `result` beside `average`, what was tied up there on average, in `cuts` |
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

The cost of goods is in credits. Four other things travel beside it, always in the same share as the goods:

| Travels | Shown as | So that |
|---|---|---|
| Hours | `fullMs`, `perHour`, `timeMs` | a sale knows the mining behind it |
| Tokens | `full`, `operator` | the same for what the operator used |
| Goods without a price | `unpriced`, `restsOn` | a margin that rests on them is marked and never looks free |
| What a friend took off the price | `friend-price` | the margin is known at a stranger's price |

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

## How a purpose is judged

The tree is in [607](../STANDARD.md#607--destinations-and-outcomes). `because` names the branch.

| `verdict` | Means | `because` |
|---|---|---|
| `pays` | It sold, and at least as much came back as it used | `revenue-covers-cost` |
| `serves` | It reached a goal that was set before the work | `goal-reached` |
| `feeds` | It sold nothing and has no goal, and all its cost went on with its goods. Judge what it fed | `goods-went-on` |
| `unfinished` | An order or a project still runs, and what it holds can close the gap | `nothing-sold-yet` `value-still-held` `goal-not-reached` |
| `costs` | It used more than came back, or missed its goal | `cost-exceeds-revenue` `nothing-sold` `goal-missed` |
| `quiet` | Nothing happened in the period, or nothing was used | `nothing-happened` `nothing-used` |
| `unknown` | The books do not say enough | `no-goal-set` `goal-set-late` `no-result-recorded` `result-not-proven` `no-purpose-named` `not-in-the-policy`, or the gap that could turn the answer |

A goal of zero is no goal. Beside a goal stands what the same purpose reached in the period before, for as many days ([1001](../STANDARD.md#1001--responsibility)). If the goal is below that, `lowered` says by how much. The verdict stays as it is. A parent is judged with everything below it. Its row shows its own amounts, and `whole` adds the children, each posting once.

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
| `order`, `project` | All it used, brought back and reached since its first entry | For 30 days from that entry, or until it is closed. The policy has no field for its end, so `endsMs` shows that date | `start` |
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
| `unexplained-payment`, `missing-goods` | the amount | |
| `unpriced-input` | the units at the independent ask, or without a limit if there is none | |
| `friend-price`, `unknown-party` | what a sale brought above the independent bid, or above what was paid by the cutoff, whichever is more, less what is lost already. All of it if there is no bid. A bid below half of what others ask is none ([403](../STANDARD.md#403--independent-price)). For an input from a friend: what was taken off the ask, or without a limit if there is none. Asks at the place of the purchase come first, and those of other places fill what is left | |
| `no-evidence`, `same-receipt` | what the entry brought. For a sale to a friend or an unknown party what `friend-price` would take, if that is more | what it cost |
| `no-time` | what the entries cost, and what a friend or an unknown party is said to have paid | what they brought |
| `sits-still` | jobs and claims past their limit ([318](../STANDARD.md#318--nothing-sits-still)), as far as nothing came back by the cutoff | |
| `late-receipts` | what came too late for the last report, if that happened again and again ([805](../STANDARD.md#805--materiality)) | the same, if it was income |

A thing can be lost only once ([805](../STANDARD.md#805--materiality)). Lantern sells plates that cost 80 cr to a friend, who promises 200 cr. Nobody else bids for plates:

| What became of the 200 cr | Result, cr | At worst, cr | `gaps` |
|---|---:|---:|---|
| Still open | 200 − 80 = 120 | 0 − 80 = −80 | `friend-price` −200 |
| Past the limit | 200 − 80 = 120 | 0 − 80 = −80 | `sits-still` −200, `friend-price` 0 |
| 150 given up, 50 open | 200 − 80 − 150 = −30 | 0 − 80 = −80 | `friend-price` −50 |
| All given up | 200 − 80 − 200 = −80 | 0 − 80 = −80 | `friend-price` 0 |
| Paid two days after the end, known by the cutoff. Vega bids 150 | 200 − 80 = 120 | 150 − 80 = 70 | `friend-price` −50 |

One receipt shows one event ([805](../STANDARD.md#805--materiality)). If a second entry has the same receipt and differs in nothing but id, time or purpose, it may be a repeat. North rents out a berth for 50 cr. North and South spend 20 cr each, and Station holds both:

| Second entry with the same receipt | North, cr | At worst, cr | Station, cr | At worst, cr |
|---|---:|---:|---:|---:|
| For North, an hour later | 100 − 20 = 80 | 50 − 20 = 30 | 100 − 40 = 60 | 50 − 40 = 10 |
| For South, an hour later. The berth may be North's or South's | 50 − 20 = 30 | 0 − 20 = −20 | 100 − 40 = 60 | 50 − 40 = 10 |
| For North, but another pilot, party or place | 100 − 20 = 80 | 100 − 20 = 80 | 100 − 40 = 60 | 100 − 40 = 60 |

An event marked `uncertain` moves nothing and widens no range. It is a question in `findings`. An entry without a time that was known before the period began belongs to an earlier report. It counts only for an order that is judged since its first entry.

## Where it leaks

A finding is a question to the leader, never an instruction ([802](../STANDARD.md#802--decision-rights)). It has an amount, a share of something named, and entries. A week with [everything in order](../examples/flow/clean.ndjson) gives none. The [same week with leaks](../examples/flow/leaks.flows.json) gives every kind in the table but two: `below-zero` needs books that are broken, and `late-receipts` needs earlier weeks.

| Leak of 607 | `kind` | Asks when |
|---|---|---|
| Loss or waste | `loss` `waste` | something ended as `lost` or `wasted`. `recovered` says what came back |
| Unexplained | `unexplained` | money or goods were found, or are missing |
| | `below-zero` | more left than the books held |
| No purpose | `no-purpose` | costs or hours name none |
| No result | `no-result` | a purpose used something, nobody recorded what came of it, and there are no goods and no open job to show for it |
| | `goal-missed` | its time is over, and the goal is not reached |
| | `unproven-result` | the goal is reached only with results that nobody showed |
| Uses more than it brings | `route-loss` | an `earn` purpose sold something and has the verdict `costs`, and fuel and freight are at least the gap |
| | `losing` | an `earn` purpose has the verdict `costs` for another reason |
| Looks good | `unpriced-input` | it pays only because an input has no price. `breakEven` is the price per unit up to which it still pays |
| | `friend-price` `unknown-party` | it pays only because a friend or an unknown party paid more than strangers bid, or a friend sold for less than strangers ask |
| Dear to make or fetch | `dear-make` `dear-fetch` | goods or a new ship cost more when they reached a place than an independent ask there |
| Against each other | `crossed-trades` | pilots bought an item or a ship at a place for more than others of the group sold one there. A deal that names no pilot counts as one of its purpose |
| Idle pilots | `idle-time` | a pilot was idle for a quarter or more of the recorded hours online |
| Stock that never moves | `still-stock` | none of it left since the middle of the period, and for at least half of `limits.idleMs`. Of goods declared for use only what is above the use of three periods. What was sent on counts as used here, but never more than all of Lantern used up |
| Ships that never fly | `idle-asset` | a ship or a machine was in use at no time since the middle of the period, and for at least half of `limits.idleMs`. In use means: a trip, a job or an hour of work names it, or it went to another place. Asked only for an item of which the books name at least one |
| Waits too long | `unfinished-job` `late-shipment` `old-claim` `overdue-debt` `overdue-promise` | it is past its due date. Without a date: it is open longer than every one of its kind that ended. If fewer than three ended: longer than half of `limits.idleMs`. A promise to pay or to deliver is asked about only if it has a date |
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
| `--findings` | Findings | 40 |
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

## The exact rules

For whoever writes a second program. [tests/flow_twin.py](../tests/flow_twin.py) is one: it states the same rules again in Python, and random journals must give the same edges, origins, purposes and open items in both. The [proofs of `tally`](proofs/tally.md) show for the same model that shares leave nothing over and that every origin is kept in full.

| Rule | |
|---|---|
| Corrections | An entry and its corrections are one event. It stands under the last id that a person wrote |
| Order | By the time it took effect. At one time, entries that only write hours or tokens come first, then by id |
| Waiting | At one time an entry waits while another one still brings something into a pool that it draws from. In a closed circle those that find enough go first, by id. If none finds enough, only the first goes |
| Inside an entry | First what comes from outside or from the purse, then what feeds a job, then the rest. A move waits until its pool holds enough |
| Pools | Stock: item and lot at a place, or for the whole faction with `"pools":"entity"`. Jobs, ships and rights: each lot. Goods: each shelf |
| Goods set aside | They stay in the pool of their place: like units cannot be told apart. So an origin's `ends` count them under `free`, and `nodes` says how many are set aside for which lot. Only if the books moved their cost to a lot of its own are they a pool of their own |
| What an order holds | The largest of three, at cost: its open jobs with all that is set aside for them, its own money that is still in stock or in jobs, and the goods it brought to a shelf that nobody took. Goods of a pool count at its average |
| Shares | Origins stand in the order in which they entered the pool. The running total of each is rounded to the nearest unit, halves up. Taking everything takes every part |
| More than there is | The missing part gets the origin `overdrawn`. What comes in later fills that hole first and ends as `overdrawn` |
| Refunds | What goes back to the purse or to a seller takes its own origin first, then a share of the others |
| Jobs | What travels beside the cost waits in the job. It is shared over what leaves by cost, or by units if no cost leaves |
| Hours and tokens without a job | Shared over what the purpose mined, made, salvaged, looted, finished building or brought to another place in the same period, by the cost it arrived with, or by units if nothing has a cost. Time before the report is cut into periods of the same length. Goods that come back to the place they left count for nothing. A purpose that the policy does not list counts as one that makes |
| Goods without a price | Goods that no credits reached in the entry that brought them, except from their own stock. A later bill for goods that were bought takes the mark off. Books that count `unpriced:` units are taken at their word |
| Ships and buildings | What came straight into service cost what its line took in with that entry, for the same lot. Its hours, and what it rests on, came with that money |
| A ship, a machine or a building that is sold | A sale. Its price is all that the buyer paid: the part that gives back what it cost, and the gain. `back` shows the gain alone. The price is what is tried against an independent bid |
| Reached before | Results with a receipt that took effect in the time of the same length before the report, of the purpose and all below it. Unknown, `null`, if the books begin later |
| Looking back | "For use" is held against three periods before the end of the report, each as long as the report and at least 7 days: `lookBackMs` |
| Receipts that keep coming | Looks at the three periods of `lookBackMs` before the report. An entry came late if the report of its own time could not know it: it came after `prior.knownByMs`, or longer after the end than this report waits. If at least two of the three changed the result the same way, each by at least a tenth of the last one, this report may still change by as much as the last one. If it is shorter than those periods, by the same part of it. Nothing is expected of a purpose that did nothing in the period, and nothing counts from before the books were kept. Results in native units follow the same rule |
| First entry of a purpose | The first that names it or something below it |
| On average | Each amount times the time it lay there, ÷ the length of the period. Each row is rounded for itself, to the nearest unit, halves up |
| Not paid by the cutoff | What is still open of the claim that the sale made. The oldest claim is paid first. A new name or a loan is no payment |
| Settled after the end | What left the open account after the end, if the entry has a receipt, was not only asserted and was known by the cutoff. Each entry counts with its corrections, and the oldest part goes first. What Lantern holds or is owed is settled only by what came back for it, never by a loss, an allowance or a credit note. The age of the rest is that of its oldest part. Doubts about claims and jobs look at the rest alone. An amount that was explained after the end still widens the range, because the books count it later |
| Lost only once | A claim that was given up, stands behind an allowance or is past its limit is taken out of what `friend-price`, `unknown-party`, `no-evidence` and `same-receipt` take from its sale. If its loss stands under another purpose, the purpose of the sale stays open, and a parent of both counts the loss once |
| One receipt, several entries | The first one stays, and at worst the others did not happen. If they stand under different purposes, each purpose counts without its own at worst, and what holds them all keeps one. Entries that are linked through several receipts are one event. A cost that was only worked out may differ, because it follows from the pool. An entry that books nothing else, such as a day of wear or of a premium, is a repeat only if time, purpose and amounts are the same too |
| A friend's deal without a record, or a repeated one | The worse of two: it did not happen, or it did at a friend's price. Deals that are certain take the bids first. Without a time no bid can be the nearest one, so such a sale brings nothing at worst |
| No price, no claim | A price of zero is no price. What only secures a loan is no claim that waits |
| Paid to an officer | Cash that left the faction to the officer in force at that time, as far as it was known when the entry was booked. A purpose without a revision has the officer of the next one above it. Nothing is set off against it. The hours are those that the officer worked in the period for the same purpose, or for one below it without a revision of its own |
| Alone | Nobody else is named in an entry of that purpose in the period |
| Ships and machines in use | From the entry that marks one as `memo:open:busy` to the one that takes the mark off. Hours count at the time of their entry, and so does the move to another place. What nobody used yet counts from the day it came |
| Since when something waits | Since the entry that began it. The oldest is settled first. A new name, another party, a split, or a loan in place of a bill keeps the date. So does a loan to somebody who paid back an older one within `limits.idleMs` before or after, up to what came back. What ended in the moment it began is no measure for others |
| Entries of an end | Those that put something in, and those that took something back out |
| Number of entries | Each counts once, even if several parts of the row name it. The largest are listed |
| Cuts and rest rows | The largest rows stay. The others are summed, one row for each kind of unit |
| Two that stand equal | The name decides, letter by letter |

## Checks

A report whose sums do not meet says so: `holds` is `false`, with both sides.

| Check | Left | Right |
|---|---|---|
| `every-credit-ends-once` `every-unit-of-goods-ends-once` `every-pilot-hour-ends-once` `every-token-ends-once` | what was there and came in | what ended and is held |
| `every-result-is-claimed-once` | results measured | results of purposes |
| `every-origin-ends-in-full` | what an origin put in | its ends |
| `goods-carry-their-work` | hours and tokens worked | those that ended with goods, or still travel |
| `cut-by-place` `cut-by-pilot` `cut-by-item` `cut-by-party` | the result | the sum of the cut |
| `what-went-in-ends-once` `what-ended-came-from-somewhere` `each-origin-gives-what-its-ends-say` | in a trace: what was asked about | what was found |

`toolchain/tc check --only flow` runs the hand-worked stories, random journals against the second program, planted leaks, and reports that somebody changed.
