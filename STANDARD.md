# GAIAP · Generally Accepted Interstellar Accounting Practices

**Draft 0.3 for SpaceMolt, 22 December 2026 UTC.** A proposal that nobody has endorsed. Every number is invented.

You run a faction. Ships fly, credits move, goods pile up, and you decide what each ship does next. Write every movement down once, and one page a week tells you what pays, what leaks and what to do.

```mermaid
flowchart LR
  E["What happened<br/>trips, sales, jobs, losses"] --> J["Journal<br/>every move, once"]
  J --> P["<b>Your page</b><br/>ten answers"]
  P --> D["What you do next"]
  D --> E
  J --> S["Statement<br/>for members and lenders"]
```

This is the page of the faction Lantern after its first week with books:

| Section | You ask | Lantern, week 1 |
|---|---|---|
| `trust` | Can I rely on it? | Yes. Nothing is unexplained |
| `result` | What did we earn? Are we richer? | Net income 700. We are richer by one hauler |
| `went` | Where did it come from, where did it go? | 1,200 from Vega. 700 into the hauler, 400 into fuel, 100 into the smelter |
| `jobs` | Which jobs earn? | Selling plates makes 10.00 per ship hour, bringing ore 5.00 |
| `crafts` | Do we craft at a loss? | No. A plate is worth 1.40 more than its ore and its fee |
| `stock` | What lies where? | Nothing. Every plate is sold |
| `stuck` | What is idle? | The new hauler, for 8 hours |
| `levers` | What should I do next? | Let it carry plates to Vega: +500 a week |
| `wheel` | Does it grow by itself? | Nobody can tell after one week. After two: yes |
| `ask` | What should I find out first? | Did we reach the goal of 100 plates? Nobody wrote it down |

## Ten rules

| | Rule | More |
|---:|---|---|
| 1 | Every amount moves from one place to another. Nothing appears, nothing vanishes | 103 |
| 2 | Every job has a name, and somebody who answers for it | 1001 |
| 3 | A thing costs what you gave for it. What you find costs the trip | 303, 304 |
| 4 | Profit comes with the sale. Digging, crafting and rising prices earn nothing | 301 |
| 5 | Ships keep their cost. What runs out is their hours | 307, 405 |
| 6 | A loss counts in full, on the day. Help gets a line of its own | 309 |
| 7 | What nobody can explain is shown, never netted | 203, 805 |
| 8 | Unknown is unknown, never zero | 108, 403 |
| 9 | Prices and plans stand beside the books, never in them | 306, 1004 |
| 10 | One credit, one good, one ship, one buyer: one use at a time | 401 |

A rule has a **bold number**. Numbers that are missing are gone.

| You want to | Read | Rules |
|---|---|---|
| Use the page | [The manager's page](#the-managers-page) | 400, 500 |
| Fly, and decide on the next trip | [Your next trip](#your-next-trip) | 404 |
| Book what happened | [Keeping the books](#keeping-the-books), [finder](#annex-a--finder) | 100 to 300, 700, 800 |
| Show it to others | [The formal statement](#the-formal-statement) | 600 |
| Lead people and money | [Running a faction by it](#running-a-faction-by-it) | 1000 |
| Raise money, or check somebody else | [Annex C](#annex-c--raising-capital), [Annex D](#annex-d--for-outsiders) | 900, 1100 |
| Know why a rule is as it is | [Why](docs/why.md) | |
| Print the page for your faction | [How to start](README.md) | |

## The manager's page

`gaiap report` prints it, with `--brief` as a page of text. Lantern is the example in all that follows:

```mermaid
flowchart LR
  F["Fuel<br/>5.00 each"] --> M["Hauler mines<br/>20 ore a trip"] -- ore --> S["Smelter at Foundry<br/>2 ore + 1.00 = 1 plate"]
  K["Market at Foundry"] -- "ore at 2.00" --> S
  K -- "plates at 6.00" --> C
  S -- plates --> C["Hauler carries<br/>10 plates a trip"] -- "12.00 each,<br/>200 a week" --> V["Vega at Aurora"]
  F --> C
```

A trip takes 4 hours and 4 fuel. A hauler costs 700 and makes 10 trips a week, all its pilot has time for. Lantern starts with two haulers, a smelter of 2,000 and 2,000 cr, which it wants to keep as a reserve.

### Can I rely on it? · `trust`

**805 · Add up everything that nobody can explain, credits and goods, found and missing, and never set one against the other.** Goods count at the cost of their shelf. The share is these gaps ÷ all credits that came in or went out, the unexplained ones too. Up to 1% the books are `sound`. Above it they are `unsure`: the period closes all the same, and every result carries the mark. Gaps show only where somebody counts, so the page also says what was counted, and when.

Lantern has none. Beside its 1,200 received + 1,200 paid = 2,400 cr, gaps would count like this:

| Missing, found | Gaps | Share | Books |
|---|---:|---:|---|
| 12 cr, 8 cr | 20 | 20 ÷ 2,420 = 0.83% | `sound` |
| 20 cr, 12 cr | 32 | 32 ÷ 2,432 = 1.32% | `unsure` |

**Do:** If the books are `unsure`, answer `ask` before you act on a small difference.

### What did we earn? Are we richer? · `result`

| Word | Is |
|---|---|
| **Assets** | What you own, at cost |
| **Liabilities** | What you owe |
| **Equity** | Assets − liabilities |
| **Revenue** | What you earned |
| **Expenses** | What it cost, with losses |
| **Net income** | Revenue − expenses (602) |

The purse did not change, but Lantern is richer:

| Week 1 | cr |
|---|---:|
| Revenue: 100 plates at 12.00 | 1,200 |
| Expenses: fuel 400, smelter 100 | −500 |
| **Net income** | **700** |
| Paid for one more hauler | −700 |
| **More in the purse** | **0** |

**Do:** Ask what of it repeats. A gift, a sold ship or an insurance payment makes you richer once. Buy ships and pay members only from what stands above your reserve: 2,000 − 2,000 = 0.

### Where did it come from, where did it go? · `went`

**607 · Everything that came in ends in exactly one place: used, sold, lost, still here or unexplained.** Any number leads back to its receipts and forward to what came of it.

```mermaid
flowchart LR
  V["Vega"] -- "1,200<br/>Sell plates" --> P["Purse"]
  P -- "200<br/>Sell plates" --> F["Fuel"]
  P -- "200<br/>Bring ore" --> F
  P -- "100<br/>Make plates" --> K["Smelter fee"]
  P -- "700" --> H["One more hauler"]
```

**Do:** Start with the largest number. A third of all receipts went into fuel, so cheaper fuel beats any haggling over the smelter's fee.

### Which jobs earn? · `jobs`

A job is whatever you send ships or credits to.

**405 · A job earns what it received, less what it cost and lost. Goods it hands to another job are priced beside the books, at what the taker would have paid outside.** Without such a price they count at what they bring, else at cost, and the page says which. What the taker still has counts at cost. One job gains what the other pays, so the sum stays the faction's result.

| Week 1 | In the books | Handed over | Together | Ship hours | Per hour | Above usual |
|---|---:|---:|---:|---:|---:|---:|
| Bring ore | 0 | +200 | 200 | 40 | 5.00 | −100 |
| Make plates | 0 | +100 | 100 | | | |
| Sell plates | 700 | −300 | 400 | 40 | 10.00 | +100 |
| **Lantern** | **700** | **0** | **700** | **80** | | **0** |

In the books only the last job earns, because only it meets a buyer. With ore at 2.00 and plates at 6.00 you see who did the work.

**Usual** is what a kind of ship made per hour at work in the period, all jobs together: (200 + 400) ÷ 80 = 7.50. A reward that comes only once stays out. Above usual is the result less usual × hours.

Bringing ore makes 200 and still costs you 100, because 40 usual hours make 300.

| The page says | When | Do |
|---|---|---|
| `earns` | More came of it than went into it | Above usual: more of it, as long as somebody buys. Below usual: send its ships elsewhere |
| `serves` | It is there for a goal, such as a guard | Look at the goal, and at what each unit of it cost (1006) |
| `costs` | More went into it than came of it | Look at its trips, one by one. Change it or stop it |
| `unfinished` | It runs, and nothing has come of it yet | Wait until its date |

### Do we craft at a loss? · `crafts`

**406 · Crafting adds what the product brings, less what its parts would have brought, less the fees.**

| 100 plates | Week 1 | If ore brought 2.40 |
|---|---:|---:|
| The plates bring, at 5.60 | 560 | 560 |
| Their 200 ore would have brought | −320 | −480 |
| Fee of the smelter | −100 | −100 |
| **Crafting adds** | **+140** | **−20** |

`saves` answers make or buy: 100 plates cost 600 to buy and 300 to make.

**Do:** Below zero, sell the parts. Above zero, make as many as buyers take. For your own use, look at `saves`. Profit comes with the sale, not at making (301).

### What lies where, and what is it worth? · `stock`

**403 · Goods stand in the books at their cost. Beside it stand estimates, each with its source and never in profit.**

| Word | Answers | Is |
|---|---|---|
| `gets` | What does it take to have these units here again? | The cheapest chain of open offers and own ways, in credits. Units that nobody can give are `short` |
| `brings` | What would outsiders pay here, to be careful? | Open bids, the highest first, each as far as it reaches. Then what outsiders really paid, less 20%, for as many units as they took. The rest at `gets`, but no higher than the step before |
| `usual` | What is an hour of this ship worth? | What ships of its kind made per hour at work, all jobs together (405) |
| `full` | What does it take, if ship hours count too? | Like `gets`, plus the usual for each ship hour, or 0 if that kind of ship loses credits |

| Week 1, each | Ore at Foundry | Plate at Foundry | Plate at Aurora |
|---|---:|---:|---:|
| `gets` | 1.00, mined | 3.00, made | 5.00, made and carried |
| `brings` | 80% of 2.00 = 1.60 | 80% of 7.00 = 5.60 | 12.00, Vega's bid |
| `full` | 2.00, bought | 5.00 | 10.00 |

Mined ore takes 1.00 in fuel, and with its ship hours 2.50. So buy it at 2.00 while your ships have better work. A price that nobody knows stays empty, and what depends on it is `unknown`.

**Do:** The page says for how many days each shelf lasts, and since when nothing moved. Order what runs out before the next trip. Sell what nobody uses and somebody buys.

### What is idle? · `stuck`

**318 · What stands still is listed, with its age and its worth, until it moves or you give it up.**

| On the list | From | Costs you |
|---|---|---|
| Ships without a job | At once | Their usual: a hauler that waits 8 hours, 60 cr |
| Commands without an answer | At once | What is set aside for them |
| Credits in orders that do not fill | After a day | Those credits, for as long |
| Jobs that do not end | After twice their usual time, or a week | What is in them |
| Goods that nobody uses and somebody buys | After a week | What they would bring |
| Claims | On their date | The claim |

**Do:** Take the largest first.

### What should I do next? · `levers`

**407 · A lever says what it adds, what it needs once and what ends it.**

| Lever | You | It adds |
|---|---|---|
| `open` | Serve a buyer whom nobody serves yet | (bid − `gets`) × units, each turn, or once if that fills the bid for good |
| `move` | Send ships from the job furthest below usual to an opening | The opening less what the old job loses, each turn |
| `stop` | End a job or a recipe that costs more than it brings | Only what really vanishes with it, each turn |
| `make`, `buy` | Make what you buy, or buy what you make | The difference of the two prices × units, each turn |
| `sell` | Sell stock that nobody uses | What it brings, once |
| `collect` | Ask for a claim that is late | The claim, once |
| `free` | Cancel an order that does not fill | Its credits, once |

After week 1 Vega still wants 100 plates a week:

| Lever | Adds a week | Needs once | Ends |
|---|---:|---|---|
| `open`: the new hauler carries plates from bought ore | (12.00 − 7.00) × 100 = +500 | Ore 400 + fee 100 + fuel 200 = 700, until the plates are sold | When Vega has 200 a week |
| `move`: the hauler that mines carries them instead | 500 − 200 = +300 | The same 700, and 200 for ore that nobody mines now | The same |

Here `gets` is 7.00, not 5.00: the hauler that mines is full, so their ore is bought.

**404 · A bid above `full` is a better use of a ship than the average one. A ship without work takes any bid above `gets`.** Vega pays 12.00 for plates that take 10.00 with ship hours.

**401 · Nothing serves two uses at a time: no credit, good, ship or bid.** Both levers need the same 100 plates of Vega's bid, so a plan takes one. If several places want one bid, the order of the plan decides, else they share it by quantity.

**Do:** Start at the top, as far as ships and credits go. The reserve may lend what the next sale brings back.

### Does it grow by itself? · `wheel`

A faction grows when what one turn leaves over buys what makes the next turn larger.

```mermaid
flowchart LR
  A["Ships, stations, stock"] -- work --> B["Received<br/>from outsiders"]
  B -- "pay the running costs,<br/>be ready to do<br/>the same again" --> S["<b>Left over</b>"]
  S --> C["<b>Put in</b><br/>more ships,<br/>stations, stock"] --> A
  S --> K["<b>Kept</b><br/>more credits"]
  O["Outside money"] -.-> C
  X["Savings"] -.-> C
```

**501 · Compare turns of the same length.** A turn is one closed stretch of time, here a week.

**502 · Left over is what you may take out and still do the same again.** It is received for finished work − paid for running it ± stock above or below the start − what it takes to replace ships and stations that were lost. What does not repeat stands apart.

**503 · Stock counts at `gets`: what it takes to have those units again.** Units that nobody can give before the next turn count at what they brought, so selling old stock adds nothing.

That is why a profit is not enough. A small station receives 52 cr and uses 4 water that had cost 10.00 each. Its books show a profit of 52 − 40 = 12:

| Water now takes | Left over | The station |
|---:|---:|---|
| 10.00 | 52 − 40 = 12 | can spare 12 |
| 14.00 | 52 − 56 = −4 | `runs down`, with a profit |

**504 · Left over + outside money + what does not repeat = put in + paid out + kept.** This is exact in every turn. Put in is what you have more: ships, stations, stock. What only replaces a loss is no part of it. Kept is the change of your credits, with what others owe you, less what you owe and what your shelves lack.

Your own part of what was put in is the smaller of put in and left over. What earlier turns kept may pay the rest. If a loan, a gift or savings from before the first turn paid it, you were pushed.

**505 · More than the turn before = more ship hours at the old pace + better or worse use of them + other prices.** This is exact too.

| cr | Week 1 | Week 2 | Week 3 | Week 4 |
|---|---:|---:|---:|---:|
| Haulers that mine, that carry | 1, 1 | 1, 2 | 2, 2 | 2, 2 |
| Received | 1,200 | 2,400 | 2,400 | 2,400 |
| Fuel, smelter, bought ore | −500 | −1,200 | −1,000 | −1,000 |
| **Left over** | **700** | **1,200** | **1,400** | **1,400** |
| Put into a hauler | 700 | 700 | 0 | 0 |
| Kept | 0 | 500 | 1,400 | 1,400 |
| More than the turn before | | +500 | +200 | 0 |
| of it more ship hours, at the old pace | | +350 | +400 | 0 |
| of it better or worse use | | +150 | −200 | 0 |
| What holds it back | `ships` | `goods` | `buyers` | `buyers` |
| **Verdict** | `unknown` | `turns` | `turns` | `stands` |

The first new hauler paid for itself in 700 ÷ 500 = 1.4 turns, the second in 700 ÷ 200 = 3.5. This **payback** is observed at the old prices, never promised. The page lists each addition: since when, its hours, and what the turns had more since then.

| Verdict | When, the first that fits | Do |
|---|---|---|
| `unknown` | The books are `unsure`, a price is missing, or there is no turn before | Answer `ask` |
| `runs down` | Nothing is left over. The next turn needs savings or old stock | End what costs more than it brings |
| `slows` | Less is left over than the turn before | Look at worse use, at leaks and at prices |
| `stands` | No difference that matters to you | Remove what holds it back |
| `lifted` | More is left over, but only through other prices, a loss that did not come again or a service you stopped. Or what you added stands idle | Keep the credits, buy no ships on it |
| `pushed` | More at the old prices too, but others or old savings paid for what was put in, and it has not earned that back yet (504) | Let it earn its price before you add more |
| `turns` | More at the old prices, and what was put in came from what was left over | Put what is left over where `levers` points |

**506 · What holds the wheel back is what is missing first for one more: ships, goods, buyers, credits or places.**

| Missing | At Lantern | So |
|---|---|---|
| Ships | Week 1: Vega wants 100 plates more, and nobody carries them | Move a ship, or buy one |
| Goods | Week 2: half of the ore is bought | Get them yourself, or cheaper |
| Buyers | Week 3: Vega has all it wants | Find another buyer or another product. No ship adds anything |
| Credits | | Free them, or keep more of what is left over |
| Places | | Rent or build a berth, a shelf, a machine |

Lantern saves for a second smelter, which costs 4,000 today. It has 3,900 − 2,000 = 1,900 after week 3. Without a new buyer the smelter would add nothing.

**507 · Leaks are listed for each turn: losses, fees, tolls, taxes, gaps and additions that stand idle.**

**508 · For each good you make and use yourself, show made ÷ used.** Below 1 you still buy the rest. Ore: 200 ÷ 200 = 1 in week 1, 200 ÷ 400 = 0.5 in week 2, 400 ÷ 400 = 1 in week 3. Lantern makes no fuel, so 800 a week leave the wheel.

### What should I find out first? · `ask`

One list holds every open question, the most expensive first (203): what is missing, how much, where, since when, whom to ask.

| Question | Worth | Where, since | Ask |
|---|---:|---|---|
| Did the order for ore arrive? No answer came | 40.00 | Foundry, day 5 | The game's own log |
| Who took 10 cr? | 10.00 | Treasury, day 3 | Everybody who paid from it since the last count |
| Where are 2 plates? | 6.00 | Smelter shelf, day 6 | `pilot-5`, who made them |

**Do:** Answer the first one.

## Keeping the books

A program does this part: `gaiap import` reads the database of a fleet, `gaiap book` works out every cost. Read on when a number surprises you, or when you write such a program. The [event guide](docs/events.md) shows how to say each thing, and [small cases](examples/book/README.md) show what the books make of it.

### 100 · The record

Vega takes 100 plates. The books say so in one entry with three moves:

| What | From | To |
|---|---|---|
| 1,200.00 cr | `revenue:goods`, Vega | `asset:cash`, treasury |
| 100 plates | `held:free`, Aurora | `out:sold`, Vega |
| 500.00 cr, what they had cost | `asset:stock`, Aurora | `expense:goods`, Sell plates |

| | Rule | At Lantern |
|---|---|---|
| **101** | **One set of books covers all that works for the faction with its credits or its ships.** Allies, customers and the private purse of a member are outside | `pilot-1` flies for Lantern: inside. Vega: outside |
| **102** | **Say of each thing who owns it, who holds it and who owes what to whom,** one line for each link. Cargo that a mission lends you is never your stock | A mission lends a crate of Vega, and `pilot-1` flies it. Vega owns it, Lantern owes it to Vega, `pilot-1` owes it to Lantern |
| **103** | **Every amount moves from one account to another.** Credits, goods, hours and tokens each balance alone and are never added up | The three moves above |
| **103.2** | **To share an amount, round the running total to the nearest hundredth, halves up, in the order of the entry.** The parts always add up | 10.00 for three trips: 3.33, 3.34, 3.33 |
| **104** | **Show assets, liabilities, revenue and expenses in full, never one less the other.** Nothing is booked for what may happen one day | 700 borrowed and 700 in the purse are two lines |
| **105** | **Every receipt says what it was for** | The table below |
| **106** | **Every amount says how you know it:** `observed` in a record of the game, `agreed` by both sides, `allocated` as a share, `estimated`, `asserted` by somebody, or `unexplained` | A count that somebody typed is `asserted` |
| **107** | **Use the accounts of [Annex B](#annex-b--chart-of-accounts).** Detail follows a colon | `expense:fee:smelter` |
| **108** | **Name place, item, lot, purpose, actor and party of each move, and leave open what nobody knows.** A place that nobody knows is a place of its own | The lot is the one trip, job, order, claim or ship. For hours it is the ship |

| Credits from | Are | They repeat |
|---|---|---|
| Buyers of goods | Sales | Yes |
| Missions, freight, fares, repairs, rent | Services | Yes |
| Interest on what you lent | Income of its own line | Yes |
| Gifts and public support | Support | No |
| Starter credits, a reward that a pilot gets only once | Grants | No |
| Insurance, damages | Recoveries | No |
| A ship sold for more than it cost | Gains | No |
| Members and owners who pay in | Contributions, not revenue | |
| Lenders | Borrowed, not earned | |
| Your own purse | A move, nothing else | |
| Nobody knows whom | Unexplained | |

### 200 · Evidence and time

```mermaid
flowchart LR
  R["You ask"] -- accepted --> S["Set aside"]
  S -- filled --> F["Bought or sold"] -- paid --> P["Done"]
  S -- cancelled --> B["Free again"]
  R -- "no answer" --> U["<b>unresolved</b><br/>stays set aside"]
  U -- "a record or a count" --> F & B
```

| | Rule | For example |
|---|---|---|
| **201** | **Every entry names its receipt, and one event is booked once.** Asking proves nothing. A command without an answer keeps its amount set aside as `unresolved`, until a record or a count settles it | 40 cr for 20 ore, and the connection breaks: no ore, no loss, 40 set aside |
| **202** | **An event counts in the period in which it happened.** A report says until when it let records in. What enters the books later waits for the next one. If only an interval is known, its end counts | A sale of day 7 that is booked on day 9 is a sale of day 7 |
| **203** | **What nobody can explain gets its own line, found and missing apart, until a record explains it.** The entry that explains it has the time of the movement and is only written later. Age runs from the movement, else from the count that found it. A record that fits better opens a match again. What stays missing becomes shrinkage on the day you give up | On day 5 a count finds 62 cr too much. On day 6 a sale of day 2 turns up: it is a sale of day 2, and the line closes |
| **204** | **Never change an entry. Add a correction that names it.** A report that was issued stays as it was | A fee was 2.00 and not 3.00: 1.00 goes back |
| **205** | **Within one tick goods come in before they go out, credits have no order, and counts come last** | You have 700, pay 700 and receive 1,200 in one tick. The purse went from 700 to 1,200, never to 0 |
| **206** | **A bid, an ask or a count older than a day says its age and decides nothing** | A bid from last week is no opening |
| **207** | **A reset of the game starts new books. What the game takes back, a correction takes back** | After a rollback the plates are here again and the 1,200 are not |

Save the logs of the game before they expire. They are your receipts.

### 300 · What things cost

The cost travels with the goods until somebody outside takes them. Week 1:

```mermaid
flowchart LR
  F1["Fuel 200"] --> O["200 ore<br/>1.00 each"] --> P["100 plates at Foundry<br/>3.00 each"]
  K["Smelter fee 100"] --> P
  P --> A["100 plates at Aurora<br/>5.00 each"]
  F2["Fuel 200"] --> A
  A -- "cost 500" --> V["Sold for 1,200<br/><b>profit 700</b>"]
```

| You have it because you | It costs |
|---|---|
| Bought it | The price, and every fee and trip without which you would not have it |
| Mined, gathered or salvaged it | Fuel, tolls and fees of the trip ÷ units |
| Made it | The parts at their cost and the fees of the job ÷ units |
| Looted it, found it or got it as a gift | What the trip cost. Often nothing |
| Always had it, and nobody knows | One opening value, marked as an estimate: what it brings, else what it takes to get it |

Pilot time costs nothing. Hours are counted, not paid.

| | Rule | At Lantern |
|---|---|---|
| **301** | **A sale counts when the buyer has the goods or the service is done,** not when you list it or get paid | 100 plates at Aurora: sales 1,200, their cost 500 |
| **302** | **An order only sets credits or goods aside. What is filled is bought or sold.** Credits paid ahead are a debt until you deliver | An order for 100 ore sets 200 aside. 60 come: 120 of ore. You cancel: 80 are free again |
| **303** | **Like goods on one shelf share one average cost** | 200 ore mined at 1.00 and 200 bought at 2.00: any 100 of them cost 150 |
| **304** | **All the goods of one trip share its cost** by what they bring, else by units. A trip that lands nothing is a cost of its job | 20 cr of fuel for 20 ore: 1.00 each |
| **305** | **What goes into a job comes out as the cost of its product.** Waste that the recipe always makes belongs to it, more than that is a loss. A by-product takes its share by what it brings | 200 ore and a fee of 100: 100 plates at 3.00 |
| **306** | **Stock keeps its cost, whatever the market says.** Fuel is stock until it burns, then it belongs to the trip. If goods are worth less for good, write them down: a dated decision, never taken back. A price that recovers shows at the sale | Ore asks rise to 2.40: nothing is earned. The ore still costs 1.00 |
| **307** | **A ship, module or station keeps its cost until it is sold, lost or written down. Nothing wears.** Repairs are costs of the period. A module moves from stock to the ship at its cost, and back | A hauler of 700 stands at 700 after a year |
| **308** | **Goods on the way are yours until the deal says otherwise,** and the trip joins their cost. Lost on the way: the owner books the loss, the carrier a debt for what was agreed | 100 plates of 300 cr and 200 of fuel: 5.00 each at Aurora |
| **309** | **A loss counts in full on the day, with its cause. Help gets its own line** when it is paid. Lost goods that come back cost the trip that brings them | A hauler of 700 with 10 plates is shot down: a loss of 730. Insurance pays 500: recoveries 500 |
| **310** | **What must go back is not earned, what you lent is not spent,** until it is clear that it will not return. Only interest is income or cost. Deposits are debts | You borrow 700 and pay back 735: a cost of 35 |
| **311** | **Tax belongs to the period that caused it,** on a line of its own. Tax on what you buy is part of its price | 12 for week 1, paid in week 2, is a cost of week 1 |
| **312** | **What owners and members put in is a contribution, never revenue. What others give is support, and does not repeat.** What you give away leaves at its cost | 100 from `pilot-1`: a contribution. 100 from Kestrel: support |
| **313** | **What you pay ahead for a berth, a permit or a cover becomes a cost at its end, or evenly by time if the contract says so.** What others can take away any day is a cost at once | A berth for 30 days at 60 cr, by the day: a cost of 2 a day |
| **314** | **Rent, upkeep and pay count when their cycle ends,** paid or not | A rent of 70 for a week, paid on day 9: a cost of day 7 |
| **315** | **A fine counts as far as it is really taken, and it can come again.** Seized goods are lost | The police want 50 and take 20: a cost of 20 |
| **316** | **A promise is no debt until the other side has done its part, and it is never hidden.** List it with the worst it can cost | A package of Kestrel is on board, and losing it costs 300: no debt, and 300 on the list |
| **317** | **What moves between your own purses, shelves and ships earns nothing.** Sales to allies are real sales, and a note says how much they bring | `pilot-2` hands 10 plates to `pilot-1`: no sale |

### 700 · Special activities

Keep the same books, and show one thing more:

| | You are | Also show |
|---|---|---|
| **701** | A merchant | Credits in open orders, and how deep the bids are after freight |
| **702** | A producer or station | Service delivered against its target. Upkeep behind: missing units of each part, and ticks late |
| **703** | A carrier | Goods of others on board, fines agreed, room not used |
| **704** | Part of a venture | Your share of its goods and debts, or your stake. Never both |
| **705** | A lender | Loans by age, what stands behind them, and whether you could pay all deposits today |
| **706** | An insurer | Premiums for days to come, claims not yet paid, and what one raid could cost at once |
| **707** | A guard or an army | Ships ready against the target, losses, time to replace. A loss you prevented is an estimate, never income |
| **708** | A fleet of agents | Hours without a job, tokens and what they brought |

### 800 · Closing

```mermaid
flowchart LR
  C["Count purses,<br/>stores, ships"] --> D["Book what differs<br/>as unexplained"] --> S["Check the sums"] --> T{"Gaps<br/>up to 1%?"}
  T -- yes --> A["sound"] --> N["The next period<br/>opens from the count"]
  T -- no --> B["unsure"] --> N
```

| | Rule | |
|---|---|---|
| **801** | **A gap never stops a close. A sum that does not hold always does** | Assets = liabilities + equity. Opening + in − out = closing, for credits and for each good. Parts = their total |
| **802** | **A report describes. The officer of the job decides** (1001) | No budget, target or price makes a sale, and no report permits one |
| **803** | **A rule changes in public, from the next period on, with a worked case.** Old reports stay. Show what the change does to the opening | Where no rule fits, use the closest one and say so |
| **804** | **The rules are ready when two programs that were built apart give the same answers** | [Cases to agree on](#annex-e--cases-every-program-must-get-right) |
| **806** | **Fix the length of a period before it starts. Periods touch and never overlap** | Take 00:00 UTC. The game's own log then writes down each pilot's wallet once a day. Book it as a [`count`](docs/events.md#count) at the time that the log gives it, not at 00:00. Count the treasury yourself |

## The formal statement

`gaiap close` prints it for members, lenders and partners. It comes from the same journal as your page, so the two agree.

```mermaid
flowchart LR
  subgraph S["At the start"]
    A["Equity 5,400"]
    D["Purse 2,000"]
  end
  subgraph W["Week 1"]
    B["Net income +700"]
    E["Cash<br/>+1,200 − 500 − 700"]
  end
  subgraph Z["At the end"]
    C["Equity 6,100"]
    F["Purse 2,000"]
  end
  A --> B --> C
  D --> E --> F
```

| | Statement | Rule |
|---|---|---|
| **601** | Position | **Assets, liabilities and equity at one moment, each in full.** Goods of others and gaps have lines of their own |
| **602** | Performance | **Revenue, expenses and net income of the period.** Losses have a line of their own. What does not repeat stands apart |
| **603** | Cash | **Where credits came from and went: running it, ships and stations, owners and lenders, unexplained in and out** |
| **604** | Equity | **Opening ± corrections + net income + contributions − distributions + found − missing = closing** |
| **605** | The wheel | **Whether you can do it again, and more** (500) |
| **606** | Notes | **What the numbers do not say:** who is inside, what is estimated or unexplained, what does not repeat, promises and what is pledged for them, what came from allies or from one big buyer, corrections, and what came in too late |

| Position, cr | Start | End |
|---|---:|---:|
| Credits | 2,000 | 2,000 |
| Haulers | 1,400 | 2,100 |
| Smelter | 2,000 | 2,000 |
| **Assets** | **5,400** | **6,100** |
| Liabilities | 0 | 0 |
| Unexplained: found, missing | 0, 0 | 0, 0 |
| **Equity** | **5,400** | **6,100** |

| Performance, cr | Week 1 |
|---|---:|
| Revenue | 1,200 |
| Cost of sales | −500 |
| Losses | 0 |
| **Net income** | **700** |
| Of it, what does not repeat | 0 |

| Cash, cr | Week 1 |
|---|---:|
| Received from buyers | 1,200 |
| Paid for fuel and fees | −500 |
| **From running it** | **700** |
| Ships and stations | −700 |
| Owners and lenders | 0 |
| Unexplained: in, out | 0, 0 |
| **Change of the purse** | **0** |

| Goods, units | Start | In | Out | End |
|---|---:|---:|---:|---:|
| Fuel | 0 | 80 bought | 80 used | 0 |
| Ore | 0 | 200 mined | 200 made into plates | 0 |
| Plates | 0 | 100 made | 100 sold | 0 |

A lender looks at free credits, at what is left over and at debts by date. A partner looks at promises, stock and losses.

**608 · What you publish may hide names, places and routes, never a total, and it says what it hides.**

**609 · One pilot with one ship needs one small table.** `pilot-2` alone, buying plates at the market of Foundry:

| One hauler, one week | cr |
|---|---:|
| 100 plates sold to Vega | 1,200 |
| Bought for 6.00 each | −600 |
| Fuel | −200 |
| **Earned** | **400** |
| Per ship hour, 40 hours | 10.00 |

## Running a faction by it

```mermaid
flowchart TD
  P["<b>Plates from our own ore</b><br/>700 cr"] --> O["Bring ore<br/>0 cr, 40 ship hours"]
  P --> M["Make plates<br/>0 cr"]
  P --> S["Sell plates<br/>700 cr, 40 ship hours"]
```

| | Rule | At Lantern |
|---|---|---|
| **1001** | **Every job has an aim, a goal, a limit and one officer, written down before it starts.** The aim is to earn, make, move, build, defend, serve, explore or support. The order to the pilot names the job, so that every move can name it | Sell plates: earn, 100 a week. Its officer is `pilot-5` |
| **1002** | **All jobs, and what has no job, add up to the faction** | 0 + 0 + 700 = 700 |
| **1003** | **Allowed, set aside, spent and paid are four things** | 1,000 allowed for ore, 200 set aside, 400 spent: 1,000 − 200 − 400 = 400 left |
| **1004** | **A plan stands beside the books, never in them.** Any job may have one: for its result, receipts, costs, hours, units or goal | The table below |
| **1005** | **A promise stays on the list until a record ends it,** and so do goods of others | `pilot-1` leaves with a crate of Vega on board: the crate stays on the list |
| **1006** | **Show the service beside its cost.** A station that closes costs less and serves nobody | Fuel sold against its target. If the target changes, show the old and the new one until the next close |
| **1007** | **A job is over when its goods, credits and promises are handed on** | |
| **1008** | **A cost counts once, however many levels show it.** What several jobs share stays on one line, `shared`, unless a bill says who used how much | The 400 of fuel under Plates are the 400 of its jobs |
| **1009** | **Every member can see what they paid in, took out, were paid, are owed, hold and flew** | |

**402 · A difference splits into quantity first, then place, then price.** The plan for week 2 was 200 plates at 12.00. If only 180 had been sold, at 11.50:

| Sell plates | Plan | Actual | Difference | From quantity | From price |
|---|---:|---:|---:|---:|---:|
| Received, cr | 2,400 | 2,070 | −330 | −20 × 12.00 = −240 | 180 × −0.50 = −90 |

### Decide once

| You set | Lantern | It means |
|---|---|---|
| The turn | A week | How often you close |
| The reserve | 2,000 | What the purse holds when a turn starts: all that it pays before its first sale, and a loss you can bear |
| What each shelf must hold | Nothing | It is filled before anything is saved for the target |
| What matters | 10 | Smaller differences are noise |
| The limit for gaps | 1% | Above it the books are `unsure` |
| The haircut | 20% | How careful `brings` is |
| The target | A second smelter, 4,000 | What you save for |

| Credits you give a pilot are | When |
|---|---|
| A move, nothing else | They buy fuel or goods for the faction with them |
| Pay, a cost of the job | They may keep them for work |
| A distribution, no expense | They are a share of what was left over |

### A rhythm

| When | Do | Read |
|---|---|---|
| The first day | Count purses, stores and ships. Give old stock an opening value. Name the jobs. Write down prices, and what each kind of trip takes and brings | 300, 1001 |
| Each trip | Book fuel, goods, hours and the job | [Finder](#annex-a--finder) |
| Each day | Count the purses, save the logs of the game | `trust`, `stuck`, `ask` |
| Each week | Close. Read the page from the top. Pull one or two levers, not ten | `jobs`, `levers`, `wheel` |
| Before you buy a ship | Look at what holds you back. If it is not ships, buy none | 506 |
| Before you build a machine | Look at what crafting adds, at who buys the product, and at the payback of the last addition | 406, 505 |
| Before a fight | Write down what you win, what you may lose and what that takes to replace | 309, 707 |
| Something is lost | Book it the same day, with its cause | 309, 507 |
| Somebody leaves | Count what they hold, and give their jobs a new officer | 1007, 1009 |

With 300 ships, read jobs and not ships. The page lists at most 25 rows and puts the rest in one.

### Your next trip

For a pilot who has to decide now:

1. List what you could carry, mine or serve from here.
2. For each: what the load is worth there − what it would cost you here − fuel, tolls and fees. Where ships are lost, take off the chance of it × ship and load. Divide by the hours, with the way back. A load for your own jobs is worth what they would pay outside (405).
3. Take the best. Any gain beats waiting (404). If the best is below usual, tell the officer of your job.
4. Check that the bid is still open, reaches for your load, and that nobody else flies for it.
5. Name the job. Keep the receipts for fuel, goods and the sale, and your hours.

| Lantern, one trip of 4 hours | 10 plates to Vega | 20 ore to Foundry |
|---|---:|---:|
| Worth there | 10 × 12.00 = 120 | 20 × 2.00 = 40 |
| Would cost you here | −60 | 0 |
| Fuel | −20 | −20 |
| **The trip makes** | **40** | **20** |
| Per hour | 10.00 | 5.00 |

Usual is 7.50, says the page. So carry plates while Vega buys, then mine.

Without a program one line for each trip is enough to answer most of the ten questions:

| Job | Ship | From, to | Hours | Load | Received | Paid | Receipt |
|---|---|---|---:|---|---:|---:|---|
| Sell plates | `hauler-2` | Foundry, Aurora | 4 | 10 plates | 120 | 20 for fuel | The game's log |

## Annex A · Finder

Find what happened. The word in the middle is the kind of event for `gaiap book`, explained in the [event guide](docs/events.md).

| Buying and selling | Event | In the books | Rule |
|---|---|---|---|
| You buy goods | `buy` | They cost the price, the fee and the tax | 303 |
| You post a buy order | `begin` `bid` | Credits are set aside. Nothing is bought | 302 |
| It fills, all or in part | `buy` | That part is yours | 302 |
| You list goods for sale | `begin` `ask` | Goods are set aside at their cost | 302 |
| You sell, or a listing fills | `sell` | Sales at the full price. The fee is a cost | 301 |
| An order ends or is cancelled | `close` | What is left is free again. A fee that stays with them is a cost | 302 |
| You are paid later | `sell`, then `collect` | A claim until then | 301 |
| You are paid before you deliver | `collect`, then `sell` or `earn` | A debt until then | 302 |
| You swap goods | `buy` with `give` | The new goods cost what the old ones did | 303 |
| No answer comes | `begin` `unresolved` | The amount is set aside | 201 |

| Getting and making | Event | In the books | Rule |
|---|---|---|---|
| A trip starts and burns fuel | `begin` `run`, `use` | Its cost gathers in the trip | 304 |
| It lands ore, loot or salvage | `yield` | The goods take that cost. Several kinds: by `weight`, what each brings | 304 |
| It lands nothing | `close` | A cost of its job | 304 |
| Goods are found, or are a gift | `gain` | They cost nothing, or the trip | 304 |
| You craft, refine or recycle | `begin` `job`, `use`, `spend`, `yield` | The product takes parts and fees | 305 |
| A job is cancelled | `close` | What does not come back is waste | 305 |
| A machine works and leaves no record | A job by its recipe | Marked `estimated`, between two counts | 305 |

| Moving and carrying | Event | In the books | Rule |
|---|---|---|---|
| Goods go to an own place | `move`, or a trip | Same goods, dearer by the trip | 308 |
| A carrier takes your goods | `begin` `parcel` | Still yours, in other hands | 308 |
| They arrive, or are lost | `yield`, or `lose` | Stock again, or a loss | 308 |
| You carry goods of others | `begin` `custody`, `close`, `earn` | Never your stock. The fare is a service | 102 |
| You lose goods of others | `lose`, `spend` | You owe what was agreed | 308 |
| Outsiders dock, repair, refuel, rent or travel | `earn`, or `sell` for goods | Services | 301 |

| Ships and stations | Event | In the books | Rule |
|---|---|---|---|
| You buy a ship or a facility | `buy` | It keeps its cost | 307 |
| You build one | `begin` `build`, `use`, `spend`, `yield` | All that went in is its cost | 307 |
| You fit a module or take it out | `move` | From stock to the ship, and back | 307 |
| You repair, supply or crew it | `spend`, `use` | Upkeep of the period | 307 |
| You sell it | `sell` | Price less cost: a gain or a loss, once | 307 |
| You scrap it | `yield` | The parts take its cost, up to what they bring. The rest is a loss | 307 |

| Loss and help | Event | In the books | Rule |
|---|---|---|---|
| A ship is lost with its cargo. Goods are stolen, spoiled or thrown out | `lose` | All of the cost, with the cause | 309 |
| You insure something, or pay a berth ahead | `begin` `prepaid`, `right` | It becomes a cost at its end, or day by day | 313 |
| Insurance pays | `collect` | Recoveries, on their own line | 309 |
| Lost goods are back | `gain` | They cost nothing, or the trip. The loss stays | 309 |
| Something is worth less for good | `impair` | Written down, dated, once | 306 |

| Missions | Event | In the books | Rule |
|---|---|---|---|
| A mission lends you cargo | `begin` `custody` | The giver's until you hand it in. No gain | 102 |
| You finish it | `earn`, `gain` for goods | Services. The goods share the cost of the trip | 301 |
| You post one | `begin` `contract` | The reward is set aside | 302 |
| Somebody finishes yours | `spend` | Pay | 314 |

| Credits and people | Event | In the books | Rule |
|---|---|---|---|
| A member or owner pays in or takes out | `collect`, `pay` | Contributions and distributions. No revenue, no expense | 312 |
| A gift, starter credits | `collect` | Support, grants | 312 |
| You help others | `spend`, `use` | Aid | 312 |
| You borrow, owe interest, pay back | `collect`, `spend`, `pay` | A debt. Only interest costs | 310 |
| You lend, and get it back | `pay`, `collect` | A claim | 310 |
| A claim will not be paid | `impair` | A cost, when that is clear | 310 |
| Pay that a pilot may keep, tax, a fine, rent, upkeep of a station | `spend` | One line for each | 311 to 315 |
| A pilot works, travels, waits or idles | `work` | Hours, by ship | 108 |
| A goal is reached | `achieve` | A result beside the credits | 1001 |

| Not known, or wrong | Event | In the books | Rule |
|---|---|---|---|
| You count | `count` | Date and result. What differs is found or missing | 203 |
| Something is gone or there, and nobody knows why | `gap` | The same, without a count | 203 |
| You learn what it was | The real event, with its true time | The line closes by itself | 203 |
| You will never know | `gap` | Given up: shrinkage, a cost | 203 |
| An entry was wrong | The event again, or `void` | A correction | 204 |

## Annex B · Chart of accounts

An account may add detail after a colon, such as `expense:fee:smelter`. `equity:opening` starts the books and is used once.

| Assets | What you own | Liabilities | What you owe |
|---|---|---|---|
| `asset:cash` | Credits you can use | `liability:payable` | Bills |
| `asset:restricted` | Credits set aside | `liability:deposit` | Deposits of others |
| `asset:receivable` | What others owe you | `liability:unearned` | Paid ahead, not yet delivered |
| `asset:advance` | What you paid ahead | `liability:tax` | Tax |
| `asset:lent` | Loans you gave | `liability:borrowed` | Loans |
| `asset:stock` | Goods at cost | `liability:interest` | Interest |
| `asset:wip` | Cost inside jobs and trips | `liability:declared` | Shares of profit, declared |
| `asset:plant` | Ships, modules, stations | `liability:provision` | Sure to come, amount open |
| `asset:right` | Permits and berths | `equity:opening` | Equity when the books began |
| | | `equity:contributed` | Contributions of owners and members |
| | | `equity:distributed` | Distributions to them |
| | | `equity:unidentified` | Unexplained, found and missing |

| Revenue | What you earn | Expenses | What you spend or lose |
|---|---|---|---|
| `revenue:goods` | Sales | `expense:goods` | Cost of what was sold |
| `revenue:service` | Services, missions | `expense:fuel` | Fuel |
| `revenue:interest` | Interest | `expense:supplies` | Ammunition, food, parts |
| `revenue:support` | Gifts, public support | `expense:upkeep` | Repairs, rent, upkeep |
| `revenue:grant` | Starter credits, rewards paid once | `expense:labor` | Pay |
| `revenue:recovery` | Insurance, damages | `expense:fee` | Fees, tolls |
| `revenue:gain` | Ships sold above cost | `expense:freight` | Carriers |
| | | `expense:premium` | Insurance |
| `expense:interest` | Interest you pay | `expense:waste` | Waste beyond the recipe |
| `expense:tax` | Tax | `expense:loss` | Destroyed, stolen |
| `expense:penalty` | Fines | `expense:shrinkage` | Missing, given up |
| `expense:aid` | Help to others | `expense:impairment` | Written down |
| `expense:other` | The rest | `expense:credit` | Claims nobody pays |

| Goods are | | They came or went | |
|---|---|---|---|
| `held:free` | On a shelf | `in:opening` | There at the start |
| `held:reserved` | Set aside, or in a job | `in:bought` | Bought |
| `held:transit` | On the way | `in:mined` | Mined |
| `held:service` | At work: ships, modules | `in:made` | Made |
| `held:away` | Yours, with others | `in:salvaged` | Salvaged |
| `held:custody` | Of others, with you | `in:looted` | Looted |
| `custody:owner` | The other side of it | `in:given` | Given to you |
| | | `in:found` | Found, unexplained |
| `out:sold` | Sold | `out:lost` | Lost |
| `out:used` | Used up | `out:given` | Given away |
| `out:spent` | Made into something | `out:missing` | Missing, unexplained |

| Hours, people, results | | Notes, never part of a total | |
|---|---|---|---|
| `time:available` | All hours of a pilot | `memo:open` | Open jobs, trips, orders |
| `time:work` | At work | `memo:committed` | What you will have to pay |
| `time:travel` | Under way | `memo:promised` | What others promised you |
| `time:wait` | Waiting | `memo:claimed` | Claims not yet sure |
| `time:idle` | Without a job | `memo:exposed` | The worst a promise can cost |
| `time:offline` | Offline | `memo:due` | Dates |
| `operator:budget` | Tokens, dollars allowed | `memo:counted` | What was counted |
| `operator:spent` | Used | `memo:unknown` | What nobody could count |
| `outcome:measured` | The scale of a result | `memo:contra` | The other side of a note |
| `outcome:achieved` | Reached, with a record | `holder:register` | Who holds shares |
| | | `holder:outstanding` | How many there are |

## Annex C · Raising capital

For a faction that sells shares or borrows from outsiders. Everybody else can skip it.

```mermaid
flowchart LR
  H["Holder"] -- "credits" --> C["Paid in, or borrowed.<br/>Never earned"] --> W["Work"] --> L["Left over"]
  L -- "declared, then paid" --> H
```

| | Rule | |
|---|---|---|
| **901** | **For every share and every loan publish who issued it, how many there are, what a holder may claim, when, and who comes first.** A rank in the faction is no share | Say also how votes, new shares and repayment work |
| **902** | **Credits raised are paid in or borrowed, never earned. A payout counts for those who hold on the record date,** and is a debt from the day it is declared | Holders who trade with each other bring the faction nothing |
| **903** | **Units at the start + issued − taken back = units at the end, by holder.** Loans, interest and payouts the same: owed, paid, open, late | New credits never count as left over (504) |
| **904** | **Say for each number who can check it. It is only as good as its weakest part** | From the game's public data, agreed by both sides, or only said by you |

## Annex D · For outsiders

You see a report of a faction that is not yours. The game publishes some counters of its own. `gaiap verify` puts the numbers of the faction beside them.

| | Rule | |
|---|---|---|
| **1101** | **Say which number you check, for whom and for which time** | "Lantern sold 100 plates in week 1" |
| **1102** | **There are three answers: `agrees`, `differs`, `cannot say`** | What no public file shows is `cannot say`, never `agrees` |
| **1105** | **Public files are made once a day, at about 04:10 UTC, so the edges of a period are a range** | A sale at that time may stand in either file |
| **1107** | **A seal fixes a journal on a day, so that nobody can change it later unseen.** It does not show that the journal is true | [How it works](docs/seal.md) |

| Public data can show | It cannot show |
|---|---|
| Counters of each player: credits earned by some kinds of trade, items made, ships lost | What anything cost |
| Fills on the market, bids and asks of the day | Debts, promises, orders between friends |
| Who is in which faction, treasuries that are public | Who owns the goods in a hold |
| That two numbers differ | Why |

For the faction itself this is a second way to calculate the same thing. If a counter differs, look for a missing entry first.

## Annex E · Cases every program must get right

| | Given | Must come out |
|---:|---|---|
| 1 | The price of ore rises to 2.40. Yours had cost 1.00 | Nothing earned |
| 2 | 100 cr appear, later 100 cr vanish | Gaps of 200, not 0 |
| 3 | A mission lends you 10 crates | No stock, no gain. At delivery only the reward |
| 4 | You order 20 ore for 40 cr, and no answer comes | 40 set aside, `unresolved`. No ore, no loss |
| 5 | Two haulers could each serve the last 100 plates of Vega's bid | 100 plates, once |
| 6 | Receipts rise for three turns, while old stock that nobody can replace is sold | The wheel `stands` |
| 7 | The same receipt arrives twice | One entry |
| 8 | A receipt for week 1 arrives in week 2 | The report of week 1 stays. Week 2 shows it on a line for corrections |
| 9 | A hauler of 700 is lost, insurance pays 500 | Loss 700, recoveries 500, two lines |
| 10 | Nobody could count a tank | Unknown, not zero |
| 11 | 4 water that cost 10.00 each are used for 52 cr, and water now takes 14.00 | Profit 12, left over −4 |
| 12 | A pilot leaves in the middle of a job | The job stays on the list, with an officer |
| 13 | 200 ore at 1.00 and 200 at 2.00 on one shelf, 100 used | They cost 150 |

## Annex F · What changed since draft 0.2

| Rules | Draft 0.2 | Now |
|---|---|---|
| All | For somebody who checks a faction | For somebody who runs one |
| 103 | "A stated rounding rule" | One rule for everybody |
| 105 | Sources to keep apart | A line for each, also for missions, tax and starter credits |
| 201 | A request or a fill | Also `unresolved`, when no answer came |
| 202, 203 | Two clocks, no age | What was admitted in time counts. The explaining entry has the time of the movement |
| 300 | Useful lives and wear, the lower of cost and market | Ships and stock keep their cost. A write-down is a decision |
| 300 | Free goods with an exception | They cost the trip, else nothing |
| 400 | Five measures of worth | `gets`, `brings`, `usual`, `full`, each in credits |
| 600 | Owned, owed, net assets, result | Assets, liabilities, equity, revenue, expenses, net income |
| New | | Jobs with hand-overs 405, crafting 406, levers 407, idle things 318, where everything went 607, special topics 301 to 317 one by one |
| 500 | Replacement and growth: a plan and six results | The wheel: exact turns and seven verdicts |
| 700 | Disclosures | One more thing to show, each with a unit |
| 801 | Provisional until every gap is closed | A period always closes. Up to 1% of gaps is `sound` |
| 802 | A report cannot authorize | The officer of 1001 does |
| 901 to 904 | "Financing" had two meanings | Credits raised are paid in or borrowed. The record date counts |
| 1000 | Faction books in a guide | Rules 1001 to 1009 |
| 1100 | Proofs for outsiders all over the text | One annex |

To change over: count everything on the first day of a period, take ships at what they had cost before any wear, and show the difference once, as a change of rules (803).
