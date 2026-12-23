# The wheel: does what is left over make the next turn larger?

```mermaid
flowchart LR
  A["Ships, stations, stock"] -- "work" --> B["Received from outsiders"]
  B -- "pay the running costs and<br/>be ready to do the same again" --> S["<b>Left over</b>"]
  S -- "put in" --> C["More ships, stations, stock"] --> A
  S -- "kept" --> K["Credits"]
  O["Outside money"] -.-> C
  X["Savings used up"] -.-> C
```

One turn is one closed stretch of time, `turnMs` of the policy. `gaiap wheel JOURNAL.ndjson POLICY.json` cuts the journal into turns and prints [`gaiap-wheel/1`](formats.md#gaiap-wheel1).

| You want to know | Look at |
|---|---|
| What a turn looks like | [Four weeks of plates](#four-weeks-of-plates) |
| Whether the faction grows by its own work | [The seven verdicts](#the-seven-verdicts) |
| What to change first | [What holds it back](#what-holds-it-back) |
| How a rule works | [Cases to check by hand](#cases-to-check-by-hand) |

## Four weeks of plates

Lantern mines ore, makes plates and sells them to Vega. [The example](../examples/plates/make.py) starts with two haulers.

| cr | Week 1 | Week 2 | Week 3 | Week 4 |
|---|---:|---:|---:|---:|
| Received for plates | 1,200 | 2,400 | 2,400 | 2,400 |
| Fuel | −400 | −600 | −800 | −800 |
| Fees of the smelter | −100 | −200 | −200 | −200 |
| Ore bought | 0 | −400 | 0 | 0 |
| **Left over** | **700** | **1,200** | **1,400** | **1,400** |
| Put into a hauler | 700 | 700 | 0 | 0 |
| Kept | 0 | 500 | 1,400 | 1,400 |
| More than the week before | | +500 | +200 | 0 |
| of it more ship hours | | +350 | +400 | 0 |
| of it better or worse use | | +150 | −200 | 0 |
| Payback of the last hauler, weeks | | 1.4 | 3.5 | |
| What holds it back | ships | goods (ore) | buyers | buyers |
| Verdict | unknown | turns | turns | stands |

| Every sum of week 2 | |
|---|---|
| Left over = received − paid ± stock − lost | 2,400 − 1,200 + 0 − 0 = 1,200 |
| Left over + what does not repeat + outside money = put in + paid out + kept | 1,200 + 0 + 0 = 700 + 0 + 500 |
| More hours, at the old pace | 700 ÷ 80 h × 40 h more = 350 |
| Other prices | The same prices in both weeks = 0 |
| Better or worse use = the rest | 500 − 350 − 0 = 150 |
| Payback of the hauler from week 1 | 700 ÷ 500 = 1.4 weeks |

## What is left over

| | What counts | At |
|---|---|---|
| Received | Goods and services that outsiders took, also those they will pay later | Their price |
| − Paid | Fuel, fees, tolls, taxes, repairs, goods bought, also those we will pay later | What it cost |
| ± Stock | Every unit more or less than at the start, also units on the way and in open jobs. What was lost or went to the owners stands below | The least it takes to get it again |
| − Lost | Ships, modules, stations and goods that are gone | What it takes to get them again, else what they had cost |

| A unit of stock counts at | So |
|---|---|
| The cheapest of: a fresh offer, what we paid in this turn, a way of the policy, and what our own trips and jobs took for it on average so far. What ways, trips and jobs use counts at the prices of this turn | Digging, making and carrying earn nothing until somebody buys |
| Nothing, if it was looted and nobody else gives it | Loot counts when it is sold |
| What it brought when it was sold or used up, if nobody can give it again. What still lies there counts at the open bids, else at its cost | Selling old stock adds nothing |

What does not repeat stands apart: old stock that nobody can give again, grants, gifts, insurance, fines, stolen credits, everything found or missing at a count, and the price of a sold ship, as far as it paid for no other in the same turn.

## Where it goes, and who paid

Left over + what does not repeat + outside money = put in + paid out + kept. This is exact in every turn.

| | Rule |
|---|---|
| Put in | What is there on top of before: ships, modules, stations, stock. What only takes the place of something of the same kind that was lost, used up or given to the owners is no part of it, and neither is what the price of a sold ship paid for in the same turn |
| `own` part | The smaller of put in and left over |
| `saved` part | Then what earlier turns left over and kept |
| `pushed` part | The rest. A loan, the owners, a prize or credits from before the first turn paid it. `unpaid` falls with every later surplus |
| Paid out | To the owners. Goods count at what it takes to get them again |
| Kept | The change of credits and claims, less new debts and less what an empty shelf still needs |

## Against the turn before

| Part of the difference | Is |
|---|---|
| More ship hours | Hours more × what the turn before left for each hour, before its losses and never below zero |
| Other prices | Left over − the same goods at the prices of the turn before |
| Better or worse use | The rest |

**Growth** = difference − other prices − `spared`. Spared is a loss that did not come again, what only makes up for the hours of a lost ship, and a promised service that was not given. **Payback** = all that was put into what came into use in the turn before ÷ growth. It is observed, so it shows only if at least half of that was seen at work: by its hours, by a trip or a job that names it, or by guests who paid where it stands. If the purpose has a plan, the payback of the plan stands beside it as `forecast`.

The prices of the turn before are, unit by unit and the best first: what it paid or got itself for the same goods at the same place, else the best quote that was fresh at its end, else the nearest one. More units than that count at the last of these prices or at the price of today, whichever is worse. So a lower bid that we reach only because we sell more is no change of prices. If a missing price could change the verdict, the verdict is `unknown` and `missing` names the price.

## The seven verdicts

```mermaid
flowchart LR
  K{"Books sound,<br/>prices known,<br/>a turn before?"} -- no --> U["<b>unknown</b>"]
  K -- yes --> L{"Anything<br/>left over?"}
  L -- no --> R["<b>runs down</b>"]
  L -- yes --> D{"Against the<br/>turn before"}
  D -- less --> S["<b>slows</b>"]
  D -- "within<br/>materiality" --> T["<b>stands</b>"]
  D -- more --> G{"Growth, and what<br/>was added works?"}
  G -- no --> F["<b>lifted</b>"]
  G -- yes --> P{"All that was put in<br/>paid from what<br/>was left over?"}
  P -- no --> H["<b>pushed</b>"]
  P -- yes --> W["<b>turns</b>"]
```

`reason` is one word. An addition works unless more than half of its price stood idle for the whole turn.

| Verdict | `reason` |
|---|---|
| `unknown` | `first` turn, `gaps` above the limit, a `price` is missing |
| `runs down` | The largest of `costs`, `losses`, `stock` |
| `slows` | The largest of `losses`, `prices`, `hours`, `use` |
| `stands` | An addition is `idle`, the surplus is old `stock`, worse `prices` or `use` ate it, else what holds it back, or `same` without fresh quotes |
| `lifted` | `prices`, `losses` that did not come again or were made good, a `service` not given, an addition stands `idle` |
| `pushed` | The larger of `outside` money and money that came `once`, like a prize. Without both `savings` |
| `turns` | More `hours` or better `use` |

## Cases to check by hand

One trip of a hauler takes 40 hours. It buys 100 plates for 600 and 40 fuel for 200 and sells for 1,200. So a trip leaves 400, or 10.00 for each hour. A hauler costs 700. The first verdict is always `unknown`, so the verdicts here start with the second week.

| Case | What happens | Left over | Verdict | The sum |
|---|---|---:|---|---|
| `old-stock` | One trip a week. Beside it 100, 200, then 300 lamps are made for a fee of 1.00 each from crystals that nobody can give again, and sold at 12.00 | 400, 400, 400 | `stands`, `stands` | Received grows from 2,400 to 4,800. The 11.00 a lamp brings above its fee belong to the crystals and stand apart |
| `loan` | One hauler flies. A loan of 2,100 buys three more. Later a fifth comes from what is left over | 400, 1,600, 1,600, 2,000 | `pushed`, `stands`, `turns` | Week 1: put in 2,100 = 400 own + 1,700 pushed. Unpaid after week 2: 1,700 − 1,600 = 100, after week 3: 0. Payback 2,100 ÷ 1,200 = 1.75 |
| `saved-up` | Two haulers fly. Savings help to buy two more | 800, 800, 800, 1,600 | `stands`, `stands`, `turns` | Week 3: put in 1,400 = 800 own + 600 saved |
| `dear` | Every price doubles | 400, 800 | `lifted` | +400, all of it other prices |
| `lower-bid` | Vega takes only 200 plates a week for 12.00. The plates of a third hauler go for 9.00 | 800, 900 | `turns` | +100 = 40 hours more × 10.00 − 300 for the lower bid. Payback 700 ÷ 100 = 7, not 700 ÷ 400 |
| `carried` | 400 ore, worth 2.00 each, fly to Aurora for 400 of fuel. There ore is offered at 9.00, but nobody buys ours. Then plates fly and are sold | 0, 500 | `pushed` | The ore counts 2.00 + 1.00 = 3.00, not 9.00: +400 stock − 400 fuel = 0 |
| `idle` | Two haulers fly, a third is bought and never flies | 800, 800 | `stands` | +0 for 700. The 700 are a leak |
| `replaced` | Three haulers fly, and the yard takes a rent of 100. A raid destroys one hauler and 50 plates worth 300. Two fly on, then the hauler is replaced and three fly again | 1,100, 100, 700, 1,100 | `slows`, `lifted`, `lifted` | Lost 700 + 300, put in 700 − 700 = 0. Spared are first the 1,000, then the 1,100 − 700 = 400 that were missing without the hauler |
| `trade-up` | Two haulers fly. One is sold for 500, and a freighter for 1,400 that carries twice as much takes its place | 800, 800, 1,400 | `stands`, `turns` | Put in 1,400 − 500 = 900, as if it were one deal. Payback 900 ÷ 600 = 1.5 |
| `dock` | One hauler flies. A dock for 500 is bought at Foundry, and a depot for 100 at Aurora. Then guests pay 300 a week at Foundry | 400, 400, 700 | `stands`, `turns` | Payback 600 ÷ 300 = 2. It shows because guests paid where the dock stands, and the dock is more than half of the 600 |
| `closed` | The station serves 100 guests with supplies for 500. Then it closes | 300, 800 | `lifted` | +500, all of it spared: the guests were promised |
| `two-haulers` | Two haulers carry the 100 plates that one carried | 400, 200 | `slows` | 40 hours more × 10.00 = +400, worse use −600 |
| `own-fuel` | 40 fuel bring 200 ore, which make 120 fuel. The week burns 160 | 1,540 | `unknown` | Made ÷ used = 120 ÷ 160 = 0.75. One unit of fuel brings back 120 ÷ 40 = 3 |
| `water` | Guests pay 52 for 4 water. Water gets dearer, from 10.00 to 14.00 | 12, −4 | `runs down` | 52 − 40 = 12, then 52 − 56 = −4 |
| `unsure` | One trip a week. At the end 100 are missing | 400, 400 | `unknown` | 100 ÷ (1,200 + 800 + 100) = 4.8%, more than 1% |
| `unpriced` | The second week also trades spice, which had no price before | 400, 700 | `unknown` | `missing` names the bid and the ask for spice |

```sh
python3 examples/wheel/make.py FOLDER
gaiap book FOLDER/loan.ndjson FOLDER/loan.policy.json > journal.ndjson
gaiap wheel journal.ndjson FOLDER/loan.policy.json
```

## What holds it back

The best open bid is the one with the most `(bid − gets) × units`, if that is more than materiality. What lies there already, beyond what `keep` wants, is not missing: it serves the highest bid first. Credits in open orders are not free.

```mermaid
flowchart LR
  B{"An open bid<br/>above gets?"} -- yes --> C{"Credits above the<br/>reserve for one run?"}
  C -- no --> R["<b>credits</b>"]
  C -- yes --> W{"Room in every way<br/>that it needs?"}
  W -- no --> P["<b>places</b>"]
  W -- yes --> S{"Does it<br/>need a ship?"}
  S -- yes --> H["<b>ships</b>"]
  S -- no --> G["<b>goods</b>"]
  B -- no --> M{"Do we buy what our<br/>own work gives for less?"}
  M -- yes --> G
  M -- no --> Y["<b>buyers</b>"]
```

| Beside the verdict | Shows |
|---|---|
| Leaks | Losses, fees, tolls, tax, gaps, and additions that stood idle, for each turn |
| Loops | For each good that we make and use ourselves: made ÷ used, what was bought beside it and at which price, and how many units one unit of it brings back. The weakest first |
| Target | Free credits above the reserve and above what `keep` still needs. What is missing for the price, with what reserve and shelves lack. How many turns that takes at the present speed. A projection |
| Lots | Each ship, module and station that was added: its price, its hours, and what all turns since then left more than the turn in which it came into use |

## Borders and rounding

| | Rule |
|---|---|
| Turns | Counted back from the end of the period, at most 60. An entry at the border belongs to the turn that ends there. What is left at the start of the journal and fills no whole turn is not shown. Without `turnMs` a turn is as long as the period |
| What was there at the start | Is no flow. Credits from before the first turn are no savings of a turn |
| A weak turn | Counts as it is. After a dear repair, a gift or a week without flights the next usual turn reads `turns`: it left more than the turn before. So look at the turn before that too |
| A gap that is explained later | No longer counts in the turn in which it was found |
| Average cost, prices, what a trip or a job took | To the nearest hundredth. A trip or a job is shared by units among all that it brought, in thousandths of a unit. The parts add up to the whole |
| What a lost ship had brought | What was missing without its hours, at most what these hours took in. It comes back with the hours or one turn later, but not with the hours of additions |
| Hours at the old pace, payback | Hours toward zero. The rest stays in use, so the three parts always add up. A payback goes up to a full part of 10,000 |

## What is proven

The program refuses to print a turn that does not add up. The [laws](../crates/wheel/src/laws.rt) are proven for every input against [specs](../crates/wheel/specs/Laws.antt) that read like the rules above.

| Proven | Spec |
|---|---|
| Left over + what does not repeat + outside money = put in + paid out + kept, or it is refused | `Balanced` |
| Own + saved + pushed = put in. Own is the smaller of put in and left over. Nothing is pushed before both are used up | `share` |
| Hours + use + prices = the difference, and hours follow the old pace | `split`, `paced` |
| Exactly one of the seven verdicts fits, and `turns` only if every condition of its row holds | `Says`, `one-verdict` |
| The payback is the first part of 10,000 at which the growth has paid the price | `payback` |

How the journal becomes these lines is tested, not proven: [weeks worked out by hand](../tests/wheel_cases.py), [random weeks worked out a second time](../tests/wheel_random.py), and [mistakes planted in the program](../tests/wheel_mutants.py) that the tests refuse.
