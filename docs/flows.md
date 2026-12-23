# Flows: where it came from, and where it went

**Everything that came in ends in exactly one place: used, sold, lost, still here or unexplained.** `gaiap flows` follows each credit, each good, each hour and each token to that place, and any amount back to its receipts. This is rule 607 of the [standard](../STANDARD.md).

```mermaid
flowchart LR
  A["There at the start<br/><b>2,000</b>"] --- P["Purse<br/><b>3,200</b>"]
  V["Vega pays<br/><b>1,200</b>"] --- P
  P --- K["Kept<br/><b>2,000</b>"]
  P --- H["One more hauler<br/><b>700</b>"]
  P -- "fuel 200" --- O["200 ore<br/>200"]
  P -- "fee 100" --- M["100 plates<br/>300"]
  P -- "fuel 200" --- S["100 plates sold<br/><b>500</b>"]
  O --- M --- S
  linkStyle 0,2 stroke:#5b9bd5,stroke-width:40px
  linkStyle 1 stroke:#4caf7a,stroke-width:24px
  linkStyle 3 stroke:#5b9bd5,stroke-width:14px
  linkStyle 4,6,7 stroke:#e39a3b,stroke-width:4px
  linkStyle 5 stroke:#e39a3b,stroke-width:2px
  linkStyle 8 stroke:#e39a3b,stroke-width:6px
```

This is week 1 of the [four weeks of plates](../examples/plates/README.md), in credits. The wider the line, the more credits. 2,000 + 1,200 = 3,200 were there or came in, and 2,000 + 700 + 500 = 3,200 have their place. The orange credits went into goods and stayed in them until Vega took the plates: what had cost 500 brought 1,200.

```sh
gaiap book examples/plates/events.ndjson examples/plates/week-1.policy.json > lantern.ndjson
gaiap flows lantern.ndjson examples/plates/week-1.policy.json
gaiap flows lantern.ndjson examples/plates/week-1.policy.json --trace sale-1-2-paid
```

| You want to know | Look at |
|---|---|
| Where did credits, goods and tokens come from, and where did they go? | `went` |
| What came of this fuel? What did this plate cost? | `--trace`, [one credit](#follow-one-credit) and [one plate](#follow-one-plate) |
| Which job earns, which one costs, and why? | `jobs`, [verdicts](#the-verdict-on-a-job) |
| Who works for whom? | `handed` |
| How did this one trip go? | `lots` |
| What did each ship do? What lies where, and since when? | `hours`, `assets`, `stock` |
| What should I ask somebody? | `findings`, [questions](#questions-worth-asking) |
| Can I rely on it? | `gaps`, [sums](#sums-that-must-hold) |

| Option | Does |
|---|---|
| `--trace ENTRY` | Shows what was behind one entry, and what came of it |
| `--origin KEY` | Shows what came of one origin. `origins` lists the keys |
| `--end END`, `--purpose JOB` | Shows who brought what ended in one way, such as `lost`. In one job, if you name it |
| `--rows N`, `--rows all` | Lists of N rows, 25 if you say nothing. `rest` sums up what a list leaves out |

This page counts in credits, the file in hundredths: 200 cr is `"20000"`. Read `gaiap report` first. It takes its flows from here.

## Follow one credit

`--trace ore-1-1-fuel` asks what came of the first 200 cr of fuel. The list `ahead` says it step by step.

| Entry | What happens | The credits go from | To | 200 of |
|---|---|---|---|---:|
| `ore-1-1-fuel` | Kestrel sells 40 fuel | `bought` | `stock` of fuel | 200 |
| `ore-1-1-burn` | A hauler burns it on its way | `stock` of fuel | `fuel` of the trip | 200 |
| `ore-1-1-land` | It lands 200 ore at Foundry | `fuel` of the trip | `stock` of ore | 200 |
| `plates-1-start` | The smelter gets the ore | `stock` of ore | `stock` of this craft | 200 |
| `plates-1-done` | The ore becomes 100 plates | `stock` of this craft | `stock` of plates | 200 |
| `sale-1-2-start` | Another hauler loads them. With the fee of the smelter they had cost 300 | `stock` at Foundry | `stock` on board | 300 |
| `sale-1-2-land` | It lands them at Aurora | `stock` on board | `stock` at Aurora | 300 |
| `sale-1-2-paid` | Vega buys them. With the fuel of the hauler they had cost 500 | `stock` at Aurora | `cost-of-sales` | 500 |

`ends` has the answer: the credits were `sold`, as 200 of the 500 that these plates had cost. Vega paid 1,200, or 2.40 for each credit in them.

## Follow one plate

`--trace sale-1-2-paid` asks what was in the 100 plates that Vega bought. The list `starts` names each receipt.

| | Entry | 100 plates | One plate |
|---|---|---:|---:|
| Fuel to bring the ore | `ore-1-1-fuel` | 200 | 2.00 |
| Fee of the smelter | `plates-1-fee` | 100 | 1.00 |
| Fuel to carry the plates | `sale-1-2-fuel` | 200 | 2.00 |
| **What they had cost** | | **500** | **5.00** |
| What Vega paid | `sale-1-2-paid` | 1,200 | 12.00 |

## How it follows an amount

| Rule | A small case |
|---|---|
| Everything keeps its origin: unit, how it came, what it was, where, for which job, from whom | `cr,bought,fuel,foundry,bring-ore,kestrel` |
| A cost moves into the goods it brought, and with them into what is made of them (304, 305) | 200 ore for 200 and a fee of 100 are 100 plates for 300 |
| A trip sells its own cargo first, a job uses its own goods first. The rest comes from all others, in proportion. What a count misses comes from all, in proportion | Job A brought 10 ore for 100, job B 30 ore for 500. Job C uses 20: 5 of A for 50 and 15 of B for 250 |
| Goods keep their cost when they go to another job. In the books neither of the two earns on it (405) | Bring ore hands on 200 ore for 200. Its own result is 0 |
| What several jobs share stands at the job above them (1008) | The new hauler of 700 stands at `plates` |
| Found and missing never cancel (203) | 50 missing and 30 found: two gaps, 50 and 30 |
| A record that explains a gap closes that gap, and nothing else | A receipt for 20 of the 50: 30 are still missing |
| More leaves than there was: the rest is `overdrawn`, and the next delivery fills that hole first | 10 ore are used from an empty shelf, then 15 come: 5 are left |
| Units whose cost nobody knows are `unpriced`, never free (108) | 9 ore from the time before the books: `units` 9, `unpriced` 9 |
| An entry counts at its own time, wherever it stands in the file. What is later than the period, or was known too late, changes nothing (202) | A sale of day 2 is written down on day 6: it is a sale of day 2 |
| A correction counts on the day of what it corrects (202, 204) | A fee of 100 was 60: the week of the fee shows 60 |
| Entries with the same time are one tick. In it goods come in before they go out, a product comes after its parts, and a count comes last (205) | 4 ore are used and 10 are bought in one tick. The 4 are of the 10, whatever the file has first |
| If entries of one tick wait for each other, the first one whose goods are there begins | 10 ore lie at Aurora. In one tick one ship takes 10 to Borealis, and another brings 10 back. None are `overdrawn` |
| The parts of an amount always add up to it (103.2) | 10.00 for three trips: 3.33, 3.34, 3.33 |

## The verdict on a job

The first line that fits. A job answers for all the jobs below it. Its goals count for every aim but `earn`. `costs` in this table are costs and losses together.

| `verdict` | `because` | When |
|---|---|---|
| `unknown` | Nobody said what this was for | The row for everything without a job |
| `unknown` | It sold goods, and nobody knows what they had cost | Without that cost it would earn |
| `serves` | It reached every goal | Each goal has a record |
| `earns` | It received no less than it used up | |
| `unfinished` | Its work or its goods are still open | An order or project that is not closed |
| `unfinished` | It has not reached its goal yet | The same |
| `costs` | It did not reach its goal | A record says so |
| `feeds` | Other jobs use what it brings | It handed on goods for at least what it used up |
| `unknown` | Nobody recorded how far it came | It has a goal |
| `costs` | It used up more than it received | |
| `unfinished` | What it has is not used or sold yet | |
| `costs` | It used up credits and nothing came back | |
| `serves` | What it built is there | Its aim is to `build` or `support` |
| `unknown` | It only holds equipment | |
| `unknown` | It has hours or goods, and no goal says what they were for | |
| `unknown` | Nothing happened | |

## Questions worth asking

`findings` lists what a good manager would ask about: the `kind`, the `amount`, since when, where, and the largest entries behind it. Credits come first, the largest on top.

| `kind` | It is there when | `amount` | `asks` |
|---|---|---|---|
| `unexplained` | A count found something, or missed it. One row for each place and good | Credits, goods at cost, else units | Which receipt or count explains this? |
| `loss` | Something was destroyed, stolen or wasted. `what` says how, such as `casualties: pirates` | Its cost | What happened, and can any of it still be recovered? |
| `losing-route` | All trips of a job on one way together received something, but less than they cost. Accidents are left out | The difference | Is it the price, the load or the way that makes this route lose? |
| `better-bid` | The bids at the same station would have given more for a sale | The difference | Why was it not sold to this bid? |
| `cheaper-source` | Goods that were brought or made had cost more than the asks at the same station | The difference | What does it give to bring or make it here, when it is sold here for less? |
| `still-stock` | Goods rest, above what `keep` in the policy wants | Their cost, else units | Who is this for, and by when? |
| `still-credits` | Credits that are set aside rest | The credits | Would these credits do more elsewhere? |
| `idle-ship` | A ship rests: no trip, no work | Its cost | Which job needs it, or what would it bring if you sold it? |
| `idle-time` | A quarter or more of the hours of a job were `idle`. Without a job: of all hours | The hours | What were these pilots waiting for? |
| `old-claim` | A claim is past its date. Without a date: it is older than `idleMs` | What is owed | Why has this not come in yet, and who asks for it? |
| `unresolved` | An order had no answer (201) | What is set aside for it | Did this happen? Which record or count would show it? |
| `unfinished-job` | A trip, craft or building runs for `idleMs`, or for more than twice the longest of at least three others | What it holds | What does it still need before it can finish? |
| `no-purpose` | Credits, hours or tokens were spent for no job. A loan or a payout is not spent | The amount | What was this for? |
| `over-budget` | A job and those below it used and set aside more than its ceiling | What is above it | Who agreed to go past the ceiling? |
| `unpriced-input` | Goods without a known cost were sold, used or made into something | The units | What had these cost? |

`limits` in the policy says what rests: `idleMs`, 7 days if it is missing. In a shorter period, ships, goods and credits rest when nobody touched them in all of it.

For a deal, the look at the market counts that is nearest in time, at most `freshMs` away, a day if it is missing. The best offers count first, each for the units it had. 10 plates brought 95. The bids were 5 at 10 and 20 at 9, so they would have given 50 + 45 = 95 too: no question.

## Every field

The [schema](../schema/flows-v1.schema.json) knows no other one. `null` means that nobody knows, or that it does not apply. Never zero.

| In every row | |
|---|---|
| `job` `item` `place` `party` `lot` | What it is about. A `lot` is one trip, craft, building, bill or ship |
| `count` `entries` | How many entries are behind it, and up to 8 of the largest. None are behind what was there before or is still here |
| `units` `unpriced` `cost` | Units, how many of them have no known cost, and the cost of the others |

| Part | One row for each | Fields |
|---|---|---|
| `format` `entity` `source` `epoch` `period` | | Whose books, who keeps them, and since which reset of the game. `fromMs`, `toMs`, and what was known by then, `knownByMs` |
| `entries` `undated` | | Entries in the period. Entries without a time, by name: no number has them |
| `gaps` | | `creditsFound` `creditsMissing` `goodsFound` `goodsMissing`: what the period opened and nobody explained, goods at cost. Units without a cost are only in `findings` |
| | | `olderExplained`: what the period explained of gaps from before it, missing less found |
| `went` | Arrow | An `amount` of one `unit`, `from` one side `to` the other. One side is our own: `credits`, `stock` (all goods and ships) or `budget` (tokens). `what` says more, such as the good |
| `jobs` | Purpose. `null`: what has none | From the policy: `id` `parent` `title` `level` `aim` |
| | | `verdict` `because`. `result` = `received` − `costs` − `lost`, each with its lines: `name`, `what`, `amount` |
| | | `found` `missing`: its gaps, in no result. `stock` `work` `equipment`: the cost of what is still there |
| | | `got`: units that came in, and `how`. `sold`: units that went to buyers, their cost and what was `received` |
| | | `reached`: for each `metric` the `goal` and what was `achieved` (`null`: no record). `pilots`: how many worked for it |
| `handed` | Good that went `from` one job `to` another | `units` `unpriced` `cost`, and where |
| `lots` | Trip, craft or building in the period | `id`, `kind` (`run` `job` `build` `parcel`), `ship`, `begunMs`, `endedMs`, `route` |
| | | `took`: goods with their cost, `how` they came, and `from` which job. `costs` `lost` `received`: what had no goods, with its place |
| | | `gave`: goods it brought or made, where they landed, and what became of them: `sold` (for `received`), `passed` on to others, `lost`, `missing`, still `held` |
| | | `result`: all that was received for it so far, less the cost of what is sold, used or lost. `holds`: the cost of what is still there |
| `hours` | Job, ship and `state` | `ms` of `work` `travel` `wait` `idle` `offline`. `kind` of the ship |
| `stock` | Shelf | `job` that brought most of it, untouched since `sinceMs`, `last` entry. No `units`: only a cost is left |
| | | `used`: units that left the place in the period and did not come back, `by` which job most. One row tells it for all lots of a place |
| `assets` | Ship, module, station or right | `id` `units` `cost`, with the modules in it. `kind`: the first good under this `id` that is still there. `trip` it is on, `workedMs`, `sinceMs`, `last` |
| `origins` | Origin | `key`. `opening` (there before) + `added` (new) = all its `ends` |
| `findings` | Question | `kind` `what` `amount` `unit` `sinceMs` `asks`. `lots`: how many ships, trips or bills, and the `names` of the largest |
| `checks` | Sum | `id` `holds` `left` `right` |

| A trail has | One row for each | Fields |
|---|---|---|
| `asked` | | The question: `trace`, `origin`, `end`, `purpose` |
| `entry` | | With `--trace`, the entry itself: `id` `kind` `atMs` `evidence` and its `moves`, each with the `account` on both sides and its `purpose` |
| `starts` | Receipt | `key` of the origin, `amount`, `entry`, `atMs`, `evidence` |
| `back` `ahead` | Step before, step after | `amount` `of` all that moved the same way in this entry, `from` and `to`: `name` `what` `place` `lot` |
| `ends` | End | `amount`, and `name`, the line of the books. If it was sold: `of` all of this good in the same sales, and what was `received` for all of it |

| `end` | It is | `end` | It is |
|---|---|---|---|
| `held` | Still here | `paid-out` | Interest, or paid to the owners |
| `sold` | With a buyer | `returned` | Given back to where it came from |
| `used` | Burned, or spent on fees and upkeep | `wasted` | Used up for nothing |
| `made-into` | In a product | `lost` | Destroyed, stolen or given up |
| `given` | Aid for others | `unexplained` | Missing |
| `taxed` | Taxes and fines | `overdrawn` | Gone before it was there |

## Sums that must hold

The program works out each side on its own way. If one sum does not hold, it names it and prints nothing else.

| `checks` | Both sides | Week 1 |
|---|---|---:|
| `credits-in-and-out` | Start + in − out = credits in the journal | 2,000 cr |
| `goods-in-and-out` | The same for each good. Still here: three haulers and a smelter | 4 units |
| `results-of-all-jobs` | All results = revenue − expense in the journal | 700 cr |
| `gaps-of-all-jobs` | Found − missing of all jobs + `olderExplained` = the unexplained line in the journal | 0 cr |
| `costs-still-held` | Stock, work and equipment of all jobs = the same in the journal, and in `stock` and `assets` | 4,100 cr |
| `every-origin-has-its-ends` | There before + new = all ends | 4,600 cr |
| `what-each-job-was-handed` | There before + new + handed in − handed on = used up + still here | 4,600 cr |
| `what-each-trip-took-and-gave` | Cost of what it took = cost of what it gave | 1,000 cr |
| `hours-of-all-ships` | Hours of all jobs = hours in the journal | 80 hours |

`tests/flow.py` holds this page to the program. A second program in Python works out 480 random books and every example again, and [each planted mistake](../tests/flow_mutants.py) must be caught.
