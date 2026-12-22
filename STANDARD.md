# GAIAP · Generally Accepted Interstellar Accounting Practices

**Discussion draft 0.3 · SpaceMolt · 22 December 2026 UTC**

A pilot, trading house, faction, station, cooperative or public authority should be able to show **what it earned, what it controls, what it owes, where its resources went, what came of them, and how much work it can repeat without drawing down capital**. A second organization should be able to check the answer using its own books.

This is a proposed community standard. No adoption, audit, game endorsement or U.S. GAAP compliance is implied. The numbers below are invented. The linked game guides describe mechanics. The accounting choices are proposals.

```mermaid
flowchart LR
  E["Evidence<br/>receipts, counts, notices"] --> J["Journal<br/>a list of moves"]
  J --> S["Statement<br/>what we earned, own and owe"]
  J --> F["Destinations and outcomes<br/>where it went, what came of it"]
  J --> C["Seal<br/>fixes the journal"]
  S --> V{{"Check"}}
  C --> V
  P["Public SpaceMolt files"] --> V
  V --> R["verified · contradicted<br/>bounded · undetermined"]
```

## The standard in ten rules

| | Rule | In full |
|---:|---|---|
| 1 | Nothing appears or vanishes. Every amount is a move from one place to another. | [106], [203] |
| 2 | Goods cost what it took to get them. If nobody recorded it, the cost is unknown, never zero. | [303], [304], [305] |
| 3 | Revenue is payment from outside for something finished. | [105], [301] |
| 4 | Cost leaves together with the thing, to the purpose that used it. | [108], [303], [607] |
| 5 | Duties and losses count when they happen, in full. Help and recoveries have their own lines. | [309], [312], [314] |
| 6 | What the other side can end at will is not an asset. | [313] |
| 7 | Dealings inside the group cancel. Dealings with friends stand apart. A party nobody has classified is unknown. | [101], [317] |
| 8 | Nothing sits still without being looked at. | [318] |
| 9 | A gap is shown as a gap, never filled with a guess. | [203], [206], [805] |
| 10 | A label such as repeatable, serving or growing is earned by what happened, not chosen. | [505], [602], [607] |

## Two ways to use it

| | Pilot profile | Faction profile |
|---|---|---|
| Meant for | One wallet, one to a few ships | Shared money, many pilots, stations |
| Evidence | The game's own log, saved before it expires, and a count at the start and the end | The same for every pilot, place and treasury |
| Dimensions ([108]) | `place`, `item`, `party` | All six |
| Cost pools ([303]) | One per item | One per item and place |
| Cost of a trip ([304]) | Fuel and what was bought for it | Also supplies, wear, paid labor and fees |
| Pilot time and tokens | If you like | By purpose |
| Report | [One page](#609--one-page-for-one-pilot) | [Everything in 600](#600--what-to-publish) |
| Never relaxed | [104], [203], [301], [303], [317], [801] | Every rule |

Use the faction profile as soon as people share the result, outside money is raised, or work is credited to an initiative.

## Where to look

| You want | Go to |
|---|---|
| To book something that just happened | [Annex A, the event finder](#annex-a--event-finder) |
| To know what an account means | [Annex B, the standard chart](#annex-b--the-standard-chart) |
| To know what changed since draft 0.2 | [Annex C, the transition](#annex-c--from-draft-02-to-draft-03) |
| To know why a rule is as it is, and what was rejected | [Rationale](docs/rationale.md) |
| To know which holes were found and how each was settled | [Register of gaps](docs/gaps.md) |
| To write or read a file | [Formats](docs/formats.md) |

### How to read a rule

| You see | It means |
|---|---|
| **A bold line** under a heading | The rule in one sentence |
| Numbered sentences and the tables between them | Binding. "[205] (3)" is rule 205, sentence 3 |
| Needs, Gives, If missing | What a program reads, what it writes, and what it does without the input |
| *New in 0.3* or *Changed in 0.3* | [Annex C](#annex-c--from-draft-02-to-draft-03) says how to switch |
| Unknown | Nobody can say. Never zero |
| Lantern, Aurora, Borealis, Foundry, Quarry, Kestrel, Vega, `pilot-1` | An invented faction, its stations, refinery and mine, an independent carrier, an outside buyer, a pilot |

### When an input is missing

**Never zero, never a guess.** Where a rule has no "If missing" of its own, this table decides.

| There is no | Then | Rule |
|---|---|---|
| Time | The entry is listed and stays out of the totals | [202] |
| Record | The entry is `asserted` and clears no open line | [201] |
| Name or kind of the other side | It is `unknown`, and at its worst a friend | [101], [805] |
| Purpose, pilot or place | It has a row of its own and is never spread. A verdict can stay open for it | [108], [805] |
| Cost of goods | The units are unpriced, and margins say "at most" | [303], [607] |
| Independent price | There is none. Only a rule may name something else | [403] |
| Count | The amount was not checked | [203] |
| Fresh evidence | Old evidence is shown and decides nothing | [206] |
| Agreed term: interest, due date, life | No interest, no due date, no wear | [310], [318], [307] |
| Hour, unit or tied-up credit to divide by | There is no ratio. The amounts stand beside each other | [103] |
| Limit in the policy | One day for evidence, 7 days for open items, 30 days for an order, zero for gaps | [206], [318], [1001], [805] |
| Goal or baseline | The results are printed, and the verdict is `unknown` | [607], [501] |
| Public file | `unavailable`, and no verdict | [1102] |
| Account, item or amount of an entry | The program refuses it and names the entry | [107], [108] |
| One answer: the policy says two things about one name | The program refuses it and names both | [801] |
| Anything else | The figure stays open and stands among the gaps | [606] |

### Words used

| Word | Meaning here |
|---|---|
| Group | Everyone inside the boundary of the report ([101]) |
| Period | The time after its start, up to and including its end ([202]) |
| Move | One amount going from one cell to another ([106]) |
| Pool | All units of one item that share one average cost ([303]) |
| Lot | One numbered thing: a job, ship, facility, shipment, loan or claim |
| Purpose | What something was done for: an initiative, a project, an order or a standing service ([1001]) |
| Carrying amount | What the books still hold of the cost of a thing |
| Unpriced | Counted, but nobody knows what it cost |
| Unexplained | A difference between a count and the books whose cause has no evidence |
| Independent price | What an unrelated party has really offered or paid ([403]) |
| Baseline | The service and the stock you promise to keep up ([501]) |

## The first decision

A station sells water service to guests. The numbers are invented.

```mermaid
flowchart LR
  A["Start<br/>100 cr of cash<br/>10 water at 10 cr"] -- "4 guests pay 52 cr<br/>and use 4 water" --> B["Close<br/>152 cr of cash<br/>6 water"]
  B -- "4 water arrive<br/>before the next run" --> C["The same again:<br/>10 water"]
  B -- "5 water arrive" --> D["One more guest<br/>each time"]
```

There are no other payments, taxes, debts or costs. A customer and a free slot for a fifth guest are assumed. In the game, [station tourism](https://spacemolt.com/docs/guides/passenger-lines) pays the station owner apart from passenger fares and uses up supplies.

| Closed period | Opening | Activity | Closing |
|---|---:|---:|---:|
| Unrestricted cash, cr | 100 | +52 | 152 |
| Water, units | 10 | −4 | 6 |
| Water at cost, cr | 100 | −40 | 60 |
| Net assets, cr | 200 | +12 | 212 |

Move 52 from service revenue to cash. Move 40 from the stock of water to supplies used. **Profit is 52 − 40 = 12 cr.** None of the following quotes changes the completed period.

| Available before the deadline | Cost to restore | Cash after restoration | Repeatable receipts less replacement | Can the receipts fund a fifth unit? |
|---|---:|---:|---:|---|
| Five at 14 cr | 56 | 96 | −4 | No. Even four use 4 cr of opening cash. |
| Five at 13 cr | 52 | 100 | 0 | No. The station can stand still. |
| Five at 12 cr | 48 | 104 | +4 | No. Retain 4 cr. |
| Five at 10 cr | 40 | 112 | +12 | Yes. Pay 10 more and retain 2 cr. |
| Three at 8 cr, no other source | Not possible | n/a | n/a | One unit short even with ample cash. |

| Why 12 cr of profit are not enough at 14 cr | cr |
|---|---:|
| Profit | 12 |
| Water used, at its old cost | +40 |
| New water, 4 at 14 cr | −56 |
| **Left of the receipts:** 12 + 40 − 56 | −4 |

The purchase changes no net assets: 96 of cash and 116 of stock are still 96 + 116 = 212. The station keeps its water and has a thinner cushion of cash. At 10 cr the fifth service is funded. Growth is reported only after it has happened.

## 100 · What constitutes an account

### 101 · Boundary

*Changed in 0.3.*

**A pilot, ship, station or organization is inside when the group decides what it does and keeps what it earns.**

1. Name the reporting entity, its purpose, the period, the opening position and who controls it. To decide means to have the power over the work and to be able to use it.
2. Record from when until when each pilot, ship and station is inside, and on what evidence. Nothing is inside two groups at one time.
3. One of the two tests alone is not enough. A roster, a treaty, an access permission or shared automation does not decide it either.
4. Give every party one kind from the table, with a date if it changes. An event is judged by the kind of its own day. A party that nobody has classified is `unknown`. So is one that is called `independent`, `autonomous` or `authority` without a record that shows it, and everybody in the 7 days before a tie begins and after it ends. In doubt it is a friend ([805]).
5. List who is left out although the group directs them, shares their results or has them on its public roster: name or alias, reason, and what passed between you in the period. So everybody on the roster is inside or on this list.
6. When a pilot joins, what they bring is a contribution at its supported cost: what a record shows was paid for it to somebody without a tie to them or to the group. Without such a record it is unpriced. What they had bought from the group comes back as in [317] (6). When they leave, what they may keep is a distribution at its carrying amount. Neither is a gain or a loss. What they take without a right to it is a loss ([309]).
7. When someone outside pays a bill of the group, the group owes them if repayment was agreed before. If not, it is a contribution or support ([312]).
8. Show how much of the net assets belongs to people outside the group: net assets × the shares they hold ÷ all shares that count ([902] (7)). Terms that divide it otherwise come first. Below zero nothing is theirs. Without shares, and without a right to a part, it is zero.
9. When the group ends, make a last report. What its people take over is a distribution. What nobody takes over is a loss ([309]). The game hands the rest of the treasury to the leader, so the shares of the others stay a debt to them.
10. When two groups become one, sentence 6 holds for everyone who joins.
11. If most of its pilots came from one other group in the same epoch, the report names that group, its last report and what it still owed.
12. A report about a part of a group says so in its first line. It treats the rest of the group as `related`, and prints the result and the net assets of the whole beside its own.
13. What a pilot inside does for themselves is outside only if a record from before the deal says so, such as an order or a wallet that is named as private. Everything else is the group's, whether it went well or badly. The private side of a pilot is a related party: its money in a wallet of the group is a deposit ([310]), and its goods in a store of the group are held for others ([102]). Print the number and the sum of the private deals.
14. Each pilot outside has a kind of their own. Where a rule asks for a price ([403]), a list of parties ([317] (9)) or what depends on one party ([801]), all pilots on the public roster of one outside organization are one party, by the roster of that day. Goods that come back ([317] (6)) are matched name by name, because a shop buys from some of them and sells to others.

```mermaid
%%{init: {"flowchart": {"rankSpacing": 28, "nodeSpacing": 24}}}%%
flowchart TD
  P(["A party, on the day<br/>of the deal"]) --> A{{"Does the group decide<br/>what it does, and keep<br/>what it earns?"}}
  A -- both --> M["member"]
  A -- not both --> G{{"Does the game run it,<br/>by the game's own lists?"}}
  G -- "it taxes, fines<br/>or licenses" --> L["authority"]
  G -- "it buys, sells<br/>or serves" --> S["autonomous"]
  G -- no --> T{{"Does it have a tie<br/>to the group?"}}
  T -- yes --> R["related"]
  T -- "one begins or ended<br/>within 7 days" --> U["unknown"]
  T -- no --> I{{"Does a record show<br/>that it has none?"}}
  I -- yes --> N["independent"]
  I -- no --> U
```

| Kind | Who | Dealings with them |
|---|---|---|
| `self` | The entity's own treasuries and accounts | Cancel ([317]) |
| `member` | Pilots, ships and units inside | Cancel ([317]) |
| `related` | Outside, but with a tie: shares an operator, an officer or the public roster with the group, has a right to part of what is left in it, or passes goods on to someone who does. The same if the group has a right to part of what is left in them | Count, on their own line. Never set a price ([403]) |
| `authority` | Empires and others who tax, fine or license, as the game's own lists show | Count |
| `autonomous` | Stations, buyers and sellers run by the game, as its own lists show | Count. Can set a price |
| `independent` | A player or organization with none of the ties above, as a record shows: its own faction on a public roster, or its trades with others | Count. Can set a price |
| `unknown` | Everybody else | Count, on their own line. Set a price only as three separate pairs ([403]) |

Whoever stands on the faction's public roster is `member` or `related`, never `independent`.

> **Example.** `pilot-3` leaves with a ship carried at 80 cr and 12 cr of cash. The distribution is 80 + 12 = 92 cr. The result does not change.

> **Example, a later friend.** `pilot-7` is independent, gives Lantern 5 cr on day 3 and joins on day 12. That is 12 − 3 = 9 days later, so the 5 cr stay support. Had the pilot joined on day 9, only 9 − 3 = 6 days later, nobody could tell. The kind on day 3 would be `unknown`, and the 5 cr a contribution ([312]).

<details><summary><b>6 more cases</b>: a roster, the end, a new name, private after the fact, shares of others, a part for the whole</summary>

> **Example, a roster.** At the end 12 names stand on Lantern's public roster. 9 are inside. 3 keep what they earn and stand on the list: 9 + 3 = 12.

> **Example, the end.** Lantern ends with 90 cr of cash and a workshop carried at 40 cr. The station takes the workshop back: a loss of 40 cr. Three members share the cash, 3 × 30 = 90 cr. Net assets were 90 + 40 = 130 cr, and 130 − 40 − 90 = 0 are left.

> **Example, a new name.** Vega ends and still owes 500 cr. A week later 10 of its pilots are inside a new group of 12. That is more than half, 2 × 10 > 12. The new group's report names Vega, its last report and the 500 cr.

> **Example, private after the fact.** `pilot-2` buys ore for 60 cr, sells it for 45 cr and then calls the deal private. No earlier record says so, so 45 − 60 = −15 cr are Lantern's. Had the ore brought 75 cr, the gain of 75 − 60 = 15 cr would be Lantern's too.

> **Example, shares of others.** Lantern has net assets of 130 cr and 100 shares. Vega holds 30 of them: 130 × 30 ÷ 100 = 39 cr. The group and its members have the other 130 − 39 = 91 cr.

> **Example, a part for the whole.** A report on Aurora alone shows a result of 40 cr. 30 cr of it were earned from Borealis, so 40 − 30 = 10 cr are left without friends. Lantern as a whole lost 100 cr. The report prints all three.

</details>

| Needs | Gives | If missing |
|---|---|---|
| Who is directed and whose results are kept, with dates; the kind of each party, with dates and with the record for `independent`, `autonomous` and `authority`; what is private, since when; the public roster; who holds its shares | Inside or outside for every entry. What belongs to outsiders | No date: outside until the first evidence of both tests. No kind, or no record for one of these three: `unknown`. A tie without a date: it was always there. A deal that no earlier record calls private: the group's. No roster of an outside organization: each name is a party of its own, and the report says so. Shares without a register of holders: what belongs to outsiders is unknown |

### 102 · Rights

*Changed in 0.3.*

**Book a thing by who gains from it, not by whose locker it is in.**

| Role | Question | Where the books show it |
|---|---|---|
| Owner | Who gains if it is worth more and loses if it is gone? | The asset |
| Holder | Whose hold, locker or vault is it in? | `place`, goods with others, goods held for others |
| Agent | Who may move or sell it? | The officer of its purpose ([1001]) |
| Risk bearer | Who pays if it is lost on the way? | Freight and losses ([308], [309]) |
| Debtor | Who must deliver or pay? | Debts and promises ([310], [316]) |

1. The five roles can be five different parties. A pilot may manage a treasury, hold another party's package and owe a delivery without owning any of it.
2. Goods of the group in someone else's hands stay in the books at the same cost, as goods with others, with the holder named. They count as usable only if they can be called back in time ([503]).
3. Goods of others in your hands are held for others. They are never your stock. If no record shows whose they are, they are found goods of yours ([203]).
4. Goods that leave the group were sold, lent, used as pay, given, distributed or lost. Say which. Putting them in a friend's name is none of these.
5. A sale of a station needs a list of the rights that pass. [Third-party property can stay with its owners](https://spacemolt.com/docs/guides/base-builder).
6. What the group owns but cannot reach, such as goods in a confiscated store, is shown the same way: same cost, goods with others, the holder named. Its age decides when it is written down ([318]).
7. In this text "goods" are everything that can change hands and is not money, also ships, facilities and rights. Where these follow a rule of their own, such as [303] (5) and [307], it says so.

> **Example.** Lantern leaves 20 plates that cost 30 cr in the locker of `pilot-5`, who is outside. Stock stays 30 cr: 0 free and 30 with others.

### 103 · Units

*Changed in 0.3.*

**Every unit has its own books. Nothing is converted.**

1. Keep exact whole amounts: credits in hundredths (centi-cr), goods in units by item, state and place, pilot time in milliseconds, operator cost in tokens and millionths of a dollar, results in their own unit.
2. Reconcile each unit by itself.
3. Never add two units together or turn one into the other. Show them side by side. A ratio may connect them, if there is something to divide by. It never makes credits.
4. Record operator cost when it is used, by pilot and purpose. Keep what was really paid apart from what a model estimates.

| `guest-water`, one week, 4 guests | Total | Per guest |
|---|---:|---:|
| Result | 18 cr | 4.50 cr |
| Pilot time | 2 h | 0.5 h |
| Tokens | 40,000 | 10,000 |
| Operator cost | 0.60 USD | 0.15 USD |

#### 103.1 · Double entry

*Changed in 0.3.*

**Each entry balances in every unit, because it is made of moves ([106]).**

1. Give every physical movement a source and a destination, including extraction, consumption, transformation and destruction.
2. Put the quantity and its cost in the same entry.
3. In a recipe, the inputs and the output each balance against the job, and the cost passes once. The counts of ore and plates need not be equal.

| Three ore become one plate | From | To | Amount |
|---|---|---|---:|
| Ore | In the job | Made into something | 3 ore |
| Plate | Made | Shelf at Foundry | 1 plate |
| Cost of ore and of fuel | Work in progress | Stock of plates | 30 + 6 = 36 cr |

#### 103.2 · Rounding

*New in 0.3.*

**Parts always sum to the whole.**

1. Divide in whole centi-cr and whole units. No fraction is ever stored.
2. To share an amount over weights, use running totals. The first parts together get `amount × (their weights) ÷ (all weights)`, rounded to the nearest whole, halves up. A part is its running total less the one before.
3. Take the weights in the order the entry lists them. Where no order is given, sort by name.
4. Taking units out of a pool is the same sum with two parts: what leaves, then what stays.
5. Withdrawals at the same moment follow each other in the order of their entry ids.
6. If all weights are zero, refuse the split and name the entry.
7. Unit prices, shares and other ratios are rounded for reading only. A test such as "at least a tenth" multiplies whole amounts.
8. Where a rule takes things one after the other and two of them stand equal, the name decides, letter by letter.
9. An amount made of parts, such as the kinds of cost in a job, is shared as a whole first. Then its parts follow, by running totals over what each of them still holds.

| Share 1,005 centi-cr over | 6 | 1 | 1 | 2 | Sum |
|---|---:|---:|---:|---:|---:|
| Running total, exact | 603 | 703.5 | 804 | 1,005 | |
| Running total, rounded | 603 | 704 | 804 | 1,005 | |
| Part | 603 | 101 | 100 | 201 | 1,005 |

> **Example.** Two units cost 5 centi-cr. The first to leave takes 3 and the second takes 2. 3 + 2 = 5.

> **Example, kinds of cost.** A job has cost 3 centi-cr of fuel and 3 of fees. Half of what it makes is done and takes 6 ÷ 2 = 3 centi-cr. "Fees" comes first by name, so these are 2 of fees and 1 of fuel. Rounded kind by kind it would take 2 + 2 = 4.

> **Example, a test.** Is 33 cr at least a third of 100 cr? 3 × 33 = 99 and not 100, so no. Rounded to 33 % the two would look the same.

### 104 · Elements

*Changed in 0.3.*

**Assets less debts are net assets. Every amount is shown in full.**

1. An asset is a controlled present right to benefit or service.
2. A debt (liability) is a present duty to transfer resources or perform.
3. Net assets are assets less debts.
4. Keep earnings apart from owner financing, distributions, one-time grants, windfalls and corrections.
5. Record a credit amount only when there is a defensible measure. Keep unpriced rights, duties and quantities with an exception, and with a range when there is one.
6. Never set one thing off against another. Claims and debts, losses and recoveries, goods found and goods missing, restricted and free money are each shown in full. A net figure may stand beside them, never in their place. Only [317] lets dealings cancel.
7. Book nothing for what may still happen: no gain before the sale, no cost before the loss. A write-off is as high as its rule says ([306], [318]), and no higher.

> **Example, a loss in advance.** Week 1 earns 20 cr and books 8 cr for raids that have not happened. It shows 20 − 8 = 12 cr. Week 2 earns nothing, takes the 8 cr back and shows 8 cr. In fact it was 20 cr and nothing.

### 105 · Source of funds

*Changed in 0.3.*

**Ask what a receipt was for before you call it income.**

```mermaid
%%{init: {"flowchart": {"rankSpacing": 28, "nodeSpacing": 24}}}%%
flowchart TD
  M(["Money or goods came in"]) --> K{{"1. Do we know who<br/>sent it and why?"}}
  K -- no --> U["Unexplained, 203"]
  K -- yes --> I{{"2. Did it leave another<br/>pocket of the group?"}}
  I -- yes --> X["Own transfer, 317"]
  I -- no --> B{{"3. Must it go back?"}}
  B -- yes --> D["Debt or deposit, 310"]
  B -- no --> W{{"4. Is it payment for<br/>a sale or a service?"}}
  W -- finished --> R["Revenue, 301"]
  W -- not finished --> A["Unearned, 302"]
  W -- no --> L{{"5. Is it for something<br/>lost or given up?"}}
  L -- yes --> C["Recovery or disposal<br/>307, 309"]
  L -- no --> O{{"6. From an owner, a related<br/>or an unknown party?"}}
  O -- yes --> E["Contribution, 312"]
  O -- no --> S["Support, 312"]
```

1. Take the questions in this order. The first answer that fits decides.
2. Say whether the payer is run by the game or is a player. Credits from the game may be newly created. Credits from a player only change hands.
3. Credits that one player pays another are income for the one who earns them. A report on the whole galaxy counts them once as turnover and never as new money. [SpaceMolt's economy report](https://spacemolt.com/economy) keeps the two apart.

| 100 cr reach the treasury | cr | What it is |
|---|---:|---|
| Guests pay for water served | 52 | Revenue |
| The Galactic Reserve adds a supply bonus | 5 | Support |
| Vega lends | 20 | Debt |
| Moved from the wallet of `pilot-1` | 15 | Own transfer |
| Nobody knows | 8 | Unexplained |
| Total | 100 | |

Earned: 52. Income with support: 52 + 5 = 57. New money for the group: 100 − 15 = 85.

### 106 · Moves and cells

*New in 0.3.*

**The atom of the books is a move: one positive amount, in one unit, from one cell to one other cell.**

```mermaid
flowchart LR
  rev(["Sales"]) -- "60 cr" --> cash["Cash"]
  cash -- "2 cr" --> fee(["Fees"])
  stock["Stock of water"] -- "40 cr" --> cos(["Cost of sales"])
  shelf["Shelf at Aurora"] -- "4 water" --> sold(["Sold to Vega"])
```

1. A cell is a unit, an account ([107]) and the dimensions that the account takes ([108]).
2. An entry is the list of moves made by one event. It cannot be out of balance, because each move takes and gives the same amount.
3. A move is never negative. Undo a move with a move the other way ([204]).
4. Goods and their cost move in the same entry.
5. Every move says how its number is known.

| Basis | The number was |
|---|---|
| `observed` | Read from a game record |
| `agreed` | Fixed by terms both sides accepted |
| `allocated` | Computed by a cost rule from other entries |
| `estimated` | Judged by a stated method |
| `asserted` | Said by management without a record |
| `unexplained` | The gap between a count and the books |

> **Example.** Four units that cost 10 cr each are sold at 15 cr each with a fee of 2 cr. Profit is 60 − 40 − 2 = 18 cr. Cash rises by 60 − 2 = 58 cr.

### 107 · The standard chart

*New in 0.3.*

**Everybody uses the same accounts, so that two reports can be compared line by line.**

1. Every account starts with one of the codes in [Annex B](#annex-b--the-standard-chart). An account outside the chart is an error, not a new line.
2. Add detail below a code, never beside it. `expense:supplies:water` is part of `expense:supplies`.
3. The code fixes the family, the statement line, the kind of cash flow and the dimensions.
4. The chart changes only by a rule change ([803]).
5. Goods accounts count the units whose cost nobody knows a second time, in a unit of their own: `unpriced:water` beside `item:water` ([303]).

| Family | Codes | Balance is | Unit |
|---|---|---|---|
| Assets | `asset:` | what came in less what went out | cr |
| Debts | `liability:` | what went out less what came in | cr |
| Net assets | `equity:` | what went out less what came in | cr |
| Revenue | `revenue:` | what went out less what came in | cr |
| Costs | `expense:` | what came in less what went out | cr |
| Goods, where they are | `held:` | what came in less what went out | the item |
| Goods, how they came | `in:` | what went out less what came in | the item |
| Goods, how they left | `out:` | what came in less what went out | the item |
| Goods of others | `custody:` | what went out less what came in | the item |
| Pilot time | `time:` | what came in less what went out | ms |
| Operator cost | `operator:` | what came in less what went out | tokens, micro-USD |
| Results | `outcome:` | what came in less what went out | the result's own unit |
| Registers | `holder:`, `memo:` | what came in less what went out | shares, credits, items, counts, times |

A source runs the other way: `time:available`, `operator:budget`, `outcome:measured`, `holder:outstanding`, `memo:contra`.

Two sums must always hold: **assets = debts + net assets**, and **closing net assets = opening + contributions − distributions + revenue − costs + found − missing**.

### 108 · Six dimensions

*New in 0.3.*

**Each amount says where, what, which one, what for, who, and with whom.**

| Dimension | Answers | Comes from | If missing |
|---|---|---|---|
| `place` | Where is it? | Receipt or count | Shown as no place |
| `item` | What is it? | Receipt or count | The entry is refused |
| `lot` | Which job, ship, facility, shipment, loan or claim? | Receipt | Shown as no lot |
| `purpose` | What was it for? | The order that sent the pilot | Shown as unassigned |
| `actor` | Who did it? | The log the event came from | The pilot whose own place it came from ([1009]). Otherwise shown as unassigned |
| `party` | Who was on the other side? | Receipt | `unknown` ([101]) |

1. Write the purpose down when the order is given. The game never records it, so it cannot be found later. A purpose added afterwards is `asserted`, with its own date ([1001]).
2. Show what is missing as missing. Never spread it over the known purposes. Only a loss takes its purpose from the thing that is lost ([607] (5)).
3. Every report says which share of its costs has a purpose and which share of its sales has a known party.
4. For each pilot, the hours by activity sum to the time they were inside. Hours nobody recorded are shown as not recorded. They are not idle time.
5. Who counts something, writes down its value or gives up looking for it is not the one who lost it. The actor of such an entry is the pilot whose own place it is, or nobody.
6. In the books a store, a locker and the hold of a ship are places of their own, each with its own pool ([303]). An entry about one of them names the station too. Where a rule asks what comes back to a place, or what others bid there ([308] (3), [317] (6), [403] (8)), the place is the station, with every locker and every docked ship. A ship on its way is at no station.

| One pilot, ten days | Means | Hours |
|---|---|---:|
| Working | Did something for the group | 150 |
| Travelling | On the way from one place to another | 40 |
| Waiting | Held up by something with a name: a job, a queue, a detention | 20 |
| Idle | Online, and nothing held them up | 10 |
| Offline | Not online | 0 |
| Not recorded | Nobody wrote it down | 20 |
| Total | | 240 |

> **Example.** Of 108 cr of cost, 81 cr have a purpose. 81 ÷ 108 = 75 %. The report prints the 27 cr that have none: 81 + 27 = 108.

> **Example, the one who counted.** `pilot-1` runs a shop that made 20 cr, and counts the store. 5 crates are missing. They cost 40 cr and were there when the books began. The loss stands under no pilot and no purpose. Put down to the one who counted, it would turn the shop into 20 − 40 = −20 cr, and soon nobody would count.

## 200 · What happened and when

### 201 · Evidence

*Changed in 0.3.*

**Each event is booked once, for what its record proves and no more.**

| Record | Proves | Does not prove |
|---|---|---|
| A request you sent | Intent | That anything happened |
| An accepted order or contract | Money or goods set aside, a promise made | A sale |
| A fill, a delivery, a finished service, a notice of loss | Rights changed | Who stands behind the other name |
| A payment | A claim ended, or an advance was made | What it was for |
| A count of a wallet, tank, store or fleet, or of what is set aside | The quantity at that moment | Price, owner or cause |
| A public counter | An increase between two snapshots | Which event caused it |

1. Give each economic event one stable identity within its source and epoch.
2. Link every receipt, order, job, counterparty and observation to it. Several observations of one event book it once.
3. A result that the server marks as uncertain books nothing. List it as open until a later record or a count settles it.
4. When two records of the same event disagree, book what both support. The rest is unexplained ([203]), and the conflict is listed.
5. Save the game's receipts before they expire. The action log keeps 30 days, the [public list of fills](https://game.spacemolt.com/api/market/fills) about 7. An entry whose receipt is gone and was never saved is `asserted`.
6. Like events may be one entry when they share every cell, the pilot, the purpose and the price, fall inside one facility cycle (100 ticks) of the same period, and nothing else touched those cells in between. The entry takes the time of the last one. Give their number and keep the receipts.
7. The action log also writes down the balance of every wallet at the start of each UTC day, [since version 0.551.0](https://spacemolt.com/changelog). That is a count ([203]), and it is free.
8. The game writes down [every movement of credits](https://spacemolt.com/docs/economy), and [all that goes into and out of a faction's store](https://spacemolt.com/docs/storage). Read these logs from end to end, for the group and for each pilot inside, and say whose log was read and since when. The records between two counts add up to their difference, and for a wallet the log has a count each day ((7)). Where they do not, a part of the log is missing, and the report names the days.
9. Put the records beside the entries that name them. Both sides have to agree: amount, item, place, other side and time. The record is right. List what differs, and each record that moved or counted something and stands in no entry and among no private deals ([101] (13)). It happened, so it is an open item until somebody books it ([805]). An entry that names a record which the log should hold, and does not, is `asserted`.

```mermaid
flowchart LR
  L["Record in<br/>the game's log"] --> A{{"Does an entry<br/>name it?"}}
  A -- no --> P{{"Among the<br/>private deals?"}}
  P -- yes --> N["Nothing to do"]
  P -- no --> O["Open item"]
  A -- yes --> B{{"Do both<br/>sides agree?"}}
  B -- yes --> T["The entry is<br/>supported"]
  B -- no --> O
  O -- "somebody books it,<br/>or corrects the entry" --> T
```

> **Example, borrowed for the count.** The store holds 100 plates. An officer takes 90 out and says nothing. An hour before the count a friend puts 90 in, and an hour after it takes them out again. The count finds 100 − 90 + 90 = 100 plates, just as the books say. The log of the store holds three records that stand in no entry, and the first one names the officer. At worst 100 − 90 = 10 plates are left.

> **Example, the right receipt and the wrong name.** A friend pays 152 cr for 10 crates that cost 80 cr. An officer books Kestrel as the buyer, names the true receipt, and shows 152 − 80 = +72 cr. The purse agrees with its count. But the public list of fills names the friend ([317] (3)). If nobody else bids for crates, the friend's price is worth nothing at worst ([805]): 0 − 80 = −80 cr.

> **Example, a log with a hole.** The log gives `pilot-1` 150 cr at the start of day 3 and 221 cr at the start of day 4. The records in between add up to 75 + 30 − 25 − 7 = +73 cr, and 150 + 73 = 223. So the log has a hole on day 3, and 223 − 221 = 2 cr went through it.

| Needs | Gives | If missing |
|---|---|---|
| A record with source, id and time for each event. The logs of the group and of each pilot inside | Entries that name their evidence. Records that stand in no entry or say something else | No record: `asserted`, and it clears nothing ([203]). A log that nobody read, or only a part of it: the report says whose |

### 202 · Time and cutoff

*Changed in 0.3.*

**A period begins after its start and ends with its end. A report also says how late evidence was still let in.**

```mermaid
flowchart LR
  O["Everything up to and<br/>including the start<br/>= opening"] --> P["After the start, up to<br/>and including the end<br/>= the period"] --> L["Later events<br/>= next period"]
  K["Evidence admitted up to the<br/>knowledge cutoff"] -.-> P
```

1. Every entry has three clocks: when it happened (effective), when we saw it (observed), when it entered the books (admitted).
2. An entry belongs to the period of its effective time. A report includes it if it was admitted by the knowledge cutoff.
3. When only an interval is known, use its latest possible moment, and keep the interval. If the interval crosses the edge of the period, list the entry as an edge item.
4. An entry without an effective or an admitted time is not in the totals. List it with its amount. It does not stop the close. Goods in it are listed at the average cost of the moment when it was booked, and it explains no open line ([203]).
5. For a trade between stations, use the terms and the game event that transfer control. The buyer may be told later than the seller.
6. State the clock, game version, membership, reporting rules, market inputs and coverage of the data.
7. Do not infer an exact tick from a later observation.

| A fill, in game time | Clock | In the report for days 1 to 7, known by day 8? |
|---|---|---|
| Filled on day 7 at 23:00 | Effective | Yes, this is its period |
| Noticed on day 8 at 02:00 | Observed | It does not decide. It shows since when you knew ([806] (5)) |
| Booked on day 8 at 03:00 | Admitted | Yes, before the cutoff |
| Had it been booked on day 9 | Admitted | No. It becomes a correction ([204]) |

### 203 · Unexplained differences

*Changed in 0.3.*

**When a count and the books differ, book the difference as unexplained and leave it open until evidence explains it.**

```mermaid
flowchart LR
  C["Count"] --> D{{"Same as<br/>the books?"}}
  D -- yes --> N["Nothing to book"]
  D -- no --> O["Open line:<br/>found or missing"]
  O --> E{{"Evidence<br/>arrives?"}}
  E -- for all of it --> X["Cleared"]
  E -- for a part --> P["Clear that part.<br/>The rest keeps its age"]
  P --> E
  E -- none in time --> T["Idle test<br/>318"]
```

1. Book the difference at the time of the count, in its own unit, with basis `unexplained`. Goods found are unpriced ([303]). Goods missing leave at the cost of their pool.
2. Open lines stay outside the result. Net assets show them on their own line.
3. Give no cause without evidence. A manager's word does not clear a line, and an entry without a record does not keep one from opening ([805] (14)).
4. Show found and missing apart, each with amount, number, oldest age, who is looking into it and what evidence is needed.
5. Evidence clears a line in full or in part, never beyond what is open. What remains keeps its age.
6. Match specific evidence first. Among like items that cannot be told apart, clear the oldest first. A later action cannot explain an earlier movement. The second table says which time an explanation gets.
7. The books never go below zero. If more leaves than the books hold, the shortage was there all along: book it as found, unpriced, at that moment, and go on. The same holds for a ship, a facility or a job that nobody saw begin.
8. Count all that you have, as the next table says. A count that nobody took is not a difference. Say that the amount was not checked. A count without a record ([201]) checks nothing either: book the difference that it reports, and the amount stays unchecked.
9. The first count of a place that was yours at the start completes the opening: what was counted, less what came in since, plus what went out. For a pilot who joined later it completes what they brought ([101] (6)). Neither is income. If the sum is below zero, nothing was there and the rest is missing. Money completes nothing unless the count is fresh ([206]) at the start or at the joining, or the log shows the balance of that day ([201] (7)). Money that somebody saw only later was found.

| What you have | Is counted by | Is missing |
|---|---|---|
| Money and goods, wherever they are: on a shelf, in a hold, fitted to a ship, set aside, on their way or with others ([302] (8)) | Amount | What the count lacks |
| Ships, facilities and rights, also those under construction | Number, one by one | Each one that the game's list does not show |
| A job, whether it runs or still waits | What it still has to give. The goods in it and what it has cost go with that, in the same share ([403.1] (8)) | What the list no longer shows as still to come, with its share. If the list does not show the job, all of it |

| What explains the line | Its time | The line |
|---|---|---|
| An event from before the count, and its time is known | Its own | The count is compared again. The line is smaller or gone |
| An event of which only the time of its record is known | That of the line, the latest possible moment ([202] (3)) | Cleared as far as the event goes |
| One event for two lines, such as goods missing here and found there | That of the later line | Both cleared |
| Nobody will ever know | The day on which it is given up ([318]) | A cost, if something was missing |
| Something that happened after the count | | Stays open |

> **Example.** On day 2 the treasury is 100 cr higher than the books. On day 5 a fill of 62 cr from day 2 turns up. 62 becomes a sale and 100 − 62 = 38 stays open, aged from day 2.

> **Example.** The treasury rises 100 cr and later falls 100 cr without explanation. The net is zero. The report shows 100 found and 100 missing, 100 + 100 = 200 cr of open lines.

<details><summary><b>8 more cases</b>: a late receipt, a typed count, a lost ship, gone on the way, a job that is gone, a first look, a purse that nobody knew, a ship that nobody saw come</summary>

> **Example, a late receipt.** On day 4 somebody counts 90 cr, and the books say 100. Then a receipt turns up for a fee of 10 cr on day 2. It is booked on day 2. The books now say 100 − 10 = 90 on day 4 as well, and nothing is open.

> **Example, a typed count.** An officer takes 40 of the 100 cr in the treasury and writes "counted: 100". No answer of the game stands behind it, so the 100 cr were not checked. The answer would have shown 100 − 40 = 60 cr.

> **Example, a lost ship.** The books hold three haulers of 80 cr, 3 × 80 = 240 cr. The game's list names two of them. 240 − 2 × 80 = 80 cr are missing, and stay open until the notice of the loss turns up. Had nobody looked, the report would say that 240 cr were not checked.

> **Example, gone on the way.** A ship leaves Aurora with 8 of 10 plates that cost 100 cr, and the pilot sells them on the way. Nobody books that. Somebody counts 2 plates on the shelf, just as the books say, and nobody looks into the hold. So 100 × 8 ÷ 10 = 80 cr were not checked, and at worst 100 − 80 = 20 cr are left ([805]).

> **Example, a job that is gone.** The shop puts ten ore that cost 40 cr into a job and pays a fee of 3 cr. Five plates are to come. On day 7 the game's list of jobs does not show it, and nobody has seen a plate. 40 + 3 = 43 cr are missing. At worst they are lost, and the loss is one of the shop, which began the job ([607] (5)). Had the list shown the job with five plates to come, nothing would be open, whether it runs or still waits. With two to come, 43 × 3 ÷ 5 = 25.80 cr would be missing until somebody finds the other three plates.

> **Example, a first look.** On day 3 somebody reads a store that was yours all along. It holds 40 water, and 10 of them came in on day 2. The opening was 40 − 10 = 30 water, unpriced. Had it held only 4, the opening was zero, and 10 − 4 = 6 are missing.

> **Example, a purse that nobody knew.** On day 3 an officer reads 500 cr in a wallet that the books never named, and says that they were there all along. The log of the game shows 40 cr for the first day. 40 cr complete the opening, and 500 − 40 = 460 cr are an open line.

> **Example, a ship that nobody saw come.** Lantern sells a hauler for 100 cr, and the receipt of its purchase has no time. The hauler was found at that moment, without a price: 100 − 0 = +100 cr "at most". The books go on, and the gaps name both the ship and the receipt.

</details>

### 204 · Corrections

*Changed in 0.3.*

**Nothing is erased. A correction is a new entry that points at the old one.**

| What changed | What to do | Where it shows |
|---|---|---|
| Evidence about a closed period came late, or an entry was wrong | New entries with the original effective time, the new admitted time and a link to the old entry | This period, on the line "corrections of earlier periods". The comparison shows the old period twice: as known then and as known now |
| The same, and it would have changed a verdict or be material ([805]) | Also issue the old report again, marked `restated`, naming the report it replaces | A restated report |
| An estimate got better | Use it from now on | This period, named |
| A rule or a choice changed | Follow the transition of that change ([803]) | As stated there |
| The same receipt arrived twice | Nothing. Count it as a repeat | The number of repeats |
| An event turned out to have had no effect | Reverse every effect it had | As the first row |

1. Keep each issued report as it was. Computed again from what was known then, it must come out the same.
2. The same evidence and the same policy always give the same books. What was booked before plus the corrections equals a fresh start with all evidence.
3. If only an amount was wrong, book the difference. If the time, or who, where or what for was wrong, take the whole entry back and book it again.
4. A correction needs a record too ([805]). A changed entry may name the old record again. An entry that is only taken back needs another one, because the old one shows that it happened.
5. What was taken back did not happen. No sum, verdict, number of deals or limit in days uses it. Only the list of corrections names it.

> **Example.** A closed week reported a profit of 12 cr. A fuel receipt of 3 cr for that week arrives. This week shows −3 cr as a correction. The old week now reads 12 as known then and 12 − 3 = 9 as known now.

> **Example, two mistakes.** A fee was booked with 3 cr and was in fact 2 cr. The difference comes back, 3 − 2 = 1 cr. Another fee of 3 cr was for a different purpose. Its 3 cr come back, and 3 cr are booked there.

> **Example, a bill typed away.** The shop earns 20 cr. Vega repairs it for 50 cr, payable later, so the result is 20 − 50 = −30 cr. Somebody takes the bill back and shows nothing for it. The books say +20 cr. At worst the bill stands, and the result is −30 cr. The receipt of the bill does not help: it shows that the bill is there.

> **Example, a purchase typed away.** The shop's ten plates cost 100 cr. It buys ten more from Vega for 210 cr, and two days later Vega buys ten for 200 cr. So nothing was bought or sold ([317] (6)), and 200 − 210 = −10 cr. Then somebody types that the purchase never was, and names its receipt. The books say 200 − 100 = +100 cr. At worst the purchase stands, and it is −10 cr. The ten plates that a count still finds say so too.

### 205 · Events in one tick

*New in 0.3.*

**Inside one moment, what comes in counts before what goes out.**

1. Entries with the same effective time have no order of their own.
2. For each pool, add everything that comes in at that moment first. Then take out what goes back to its seller ([317] (6)). Everything else that leaves at that moment takes the same average cost.
3. If one event makes what another uses at the same moment, work out the maker first.
4. If events at one moment feed each other in a circle, begin with one whose goods are there, the lowest entry id first. List them, and mark their costs `estimated` ([106]).
5. Where an order is still needed, use the entry id.
6. Measure the lowest cash and the lowest stock ([806]) after all entries of a moment, not between them.
7. A write-down ([306], [318]) comes after everything that moved at its moment. A count comes last.

| One pool, one tick | Units | Cost, cr |
|---|---:|---:|
| Before | 10 | 100 |
| Bought | +10 | +140 |
| Average | 20 | 240 ÷ 20 = 12 each |
| Sold | −4 | 4 × 12 = 48 |
| After | 16 | 240 − 48 = 192 |
| Written down | | −32 |
| Left | 16 | 192 − 32 = 160 |

With the write-down first, the sale would cost 4 × (240 − 32) ÷ 20 = 41.60 cr instead of 48.

> **Example, to and fro in one tick.** 10 ore lie at Aurora. In one tick one ship takes 10 ore from Aurora to Borealis, and another takes 10 from Borealis to Aurora. The first begins, because its ore is there, whatever its entry is called: 10 − 10 + 10 = 10 ore. If the other one began, 10 ore would be found that nobody ever had, and 10 + 10 = 20 would lie there.

### 206 · Freshness

*New in 0.3.*

**Old evidence is shown, but it decides nothing.**

1. Every count, price, roster and capacity in a report carries the time it was seen.
2. Its age is the time between that moment and the moment it is used for, whichever comes first. That is the end of the period for a count, and the decision time for a plan.
3. The limit of age is one day. The policy may set up to three days with a reason that is printed, and never less than one.
4. What is older than the limit is stale. Treat it like something missing: it cannot support a verdict ([505], [607]), a write-down ([306]) or an independent price ([403]).
5. Show stale evidence with its age.
6. A count soon after the end is as good as one soon before it. Compare it with the books of its own moment. For the amount at the end, take off what moved in between. A difference is booked when it was counted ([203]), and the report names it ([806] (3)).

> **Example.** The period ends on day 7 at 24:00. The tank was counted on day 7 at 12:00. Its age is 24 − 12 = 12 hours, so it counts. A price from day 5 at 24:00 is 48 hours old, so it is stale. With a limit of three days, 3 × 24 = 72 hours, and a reason it would count.

> **Example, counted after the end.** Somebody looks into the tank on day 8 at 00:05 and finds 8 water. 2 of them came in since the end, so 8 − 2 = 6 were there at the end. The books say 6 as well, and nobody has to count twice.

### 207 · Epochs, resets, rollbacks and new versions

*New in 0.3.*

**The books follow the game. What the server did not keep is not carried on, and what it wiped is not a loss.**

| The game | What to do |
|---|---|
| Resets the world | Close the old epoch with a last report. Open a new one with a count. Show a bridge between them |
| Rolls back | Reverse the entries of the events that were undone. Pilot time, tokens and dollars stay, because they were really spent |
| Undoes only one side of an event, as restarts did [before version 0.818.3](https://spacemolt.com/changelog) | The other side stays. Credits that came back are a one-time grant, goods that came back are unpriced ([304] (7)). What went is a loss ([309]). The log has to show the event, and a count after the restart the amount from before it. Otherwise the difference is an open line ([203]) |
| Changes a recipe, fee or price | New rules apply from their tick on. Jobs book what the server really takes and gives |
| Swaps one thing for another | The new thing takes over the carrying amount of the old. Credits received come off first. What exceeds the old amount is a one-time grant |
| Forgives a debt or gives something to everybody | One-time gain or grant ([312], [314]) |

1. Name the epoch and the game version in every report.
2. Never add amounts of two epochs. The bridge is the only place where they meet.
3. One epoch has one set of books. They may be split into files, but a report reads all of them: the older entries say where things came from, how old they are and what they cost. Where older books are gone, every report says since when these run.

| Bridge at a reset, cr | |
|---|---:|
| Closing net assets, old epoch | 212 |
| Wiped by the reset | −150 |
| Granted by the reset | +30 |
| Opening net assets, new epoch | 92 |

212 − 150 + 30 = 92.

> **Example, half a purchase.** Lantern has 100 cr and buys 10 ore for 40 cr. After a restart the wallet holds 100 cr again, and the ore is still there. The ore cost 40 cr. What came back, 100 − 60 = 40 cr, is a one-time grant.

> **Example.** A new version swaps an office carried at 900 cr for 600 cr of cash and 40 plates. The plates cost 900 − 600 = 300 cr, or 300 ÷ 40 = 7.50 cr each.

## 300 · Earnings, capital and custody

**Every event in the game fits one of these rules.** [Annex A](#annex-a--event-finder) lists the events with their moves.

```mermaid
flowchart LR
  I(["Bought, won,<br/>made, found"]) --> F["Free"]
  F <-- "order, job" --> A["Set aside"]
  F <-- "trip" --> W["On the way"]
  F <-- "locker, carrier" --> O["With others"]
  F <-- "fitted, launched" --> V["In service"]
  A -- "run starts" --> J["In a job"]
  J --> M(["Made into<br/>something else"])
  A --> S(["Sold"])
  F --> S
  F --> U(["Used"])
  F --> G(["Given away"])
  V --> S
  F --> L(["Lost"])
  V --> L
  W --> L
  O --> L
```

Goods keep their cost in every square state. They give it up only at a round end: sold, used, lost, given away or made into something else.

| Event | Rule |
|---|---|
| Sale, service, fare, mission, bundle, uncertain bonus | [301] |
| Listing, escrow, partial fill, cancellation, advance | [302] |
| Purchase, barter, average cost, goods of unknown cost | [303] |
| Mining, salvage, loot, hunting, gifts of goods | [304] |
| Crafting, refining, farming, by-products, idle capacity, waste | [305] |
| Stock for use and stock for sale, write-down | [306] |
| Ships, stations, facilities, wear, damage, capture, disposal | [307] |
| Goods on the way, freight, packages, carrier debt | [308] |
| Loss, wreck, robbery, insurance | [309] |
| Loans, deposits, guarantees, bad claims | [310] |
| Tax and prepayment | [311] |
| Contributions, gifts, grants, support | [312] |
| Treaties, permits, access, discoveries, reputation | [313] |
| Rent, upkeep, wages, tribute owed | [314] |
| Fines, bounties, seizures, detention | [315] |
| Orders, contracts and guarantees not yet due | [316] |
| Transfers, own orders, friends, round trips | [317] |
| Anything open for too long | [318] |

### 301 · Sales and services

*Changed in 0.3.*

**Revenue is payment from outside the group for something that is finished.**

1. Three tests, all needed. The other side is outside ([101]). The goods are handed over or the service is performed. The amount is fixed, and it is paid or owed. What is only promised for later fails the second ([302] (6)). Whether what is owed will come is no part of the test: [805] asks it.
2. Book the full price before fees. Fees are a cost on their own line. When the group only acts for someone else, its fee is the revenue, not the price.
3. The cost of what was given leaves in the same entry ([303]).
4. For several promises at one price, share the price by [403.1]. A promise that has neither a price nor a cost waits until all are kept.
5. A bonus, tip or speed reward counts when its amount is fixed, not before.
6. Payment in goods brings no profit. The goods received take over the cost of what was given ([303]).
7. When someone cancels a debt of the group in return for work or goods, the debt cancelled is the price.
8. A passenger fare is earned on arrival, by the ship that finishes the trip. A fare that expires earns nothing.
9. A bonus that the Galactic Reserve adds is support ([312]), also when the game pays it in one sum with the price. If the receipt does not show the split, say so.

| Bundle for 90 cr | Independent price | Share | Earned |
|---|---:|---:|---|
| Trip to Borealis | 80 | 90 × 80 ÷ 100 = 72 | On arrival |
| Meal at Aurora | 20 | 90 × 20 ÷ 100 = 18 | When served |

After the meal and before the trip: revenue 18, unearned 72, together 18 + 72 = 90.

| Needs | Gives | If missing |
|---|---|---|
| Fill, delivery or completion record; price; fee; party; the promises in a bundle and their prices | Revenue, fee, released cost | Paid but not finished: unearned ([302]). Finished but no record: not booked, listed. Handed over, but no amount is fixed: goods with others until it is ([102]) |

### 302 · Orders, escrow and advances

*Changed in 0.3.*

**An order sets money or goods aside. Only a fill buys or sells.**

1. Money or goods set aside for an order, a contract or a job stay yours. The money stands on a restricted line. The goods stay in their pool ([303]).
2. A buy order also sets aside the fee and the tax that the game takes at posting.
3. Book each fill at its own price. [Resting orders can settle while the operator is offline](https://spacemolt.com/docs/guides/arbitrage), so the time is the time of the fill.
4. What comes back from a better price or a cancellation is your own money. It is not income.
5. What the station or the builder keeps after a cancellation is a cost.
6. An advance you received is a debt (unearned) until the work is finished. An advance you paid is a claim. Money now for something later is never a sale on that day. The first table says what it is.
7. An order that outlives its assignment stays restricted, with a responsible officer, until it is cancelled, filled or handed over in writing.
8. A receipt shows that something was set aside, not that it still is. [Orders](https://spacemolt.com/docs/markets), [queued jobs](https://spacemolt.com/docs/crafting), [posted missions](https://spacemolt.com/docs/factions) and [freight that nobody has taken yet](https://spacemolt.com/docs/guides/packages) can be cancelled, and then it comes back. So count what they hold like a purse or a shelf, by the game's lists of what is open ([203] (8)).

| Money comes in now for | It is | It is earned |
|---|---|---|
| Goods or work still to come | A debt (unearned) | When they are handed over or finished |
| A time, such as a berth, a cover or an option | A debt (unearned) | As the time passes: amount × time passed ÷ term. What is kept when it ends early, that day |
| A promise without an end, or nobody stated one | A debt (unearned) | When nobody can call on it any more |
| A part of later sales or output | A loan ([310] (8)) | Never |
| A thing that comes back, or that you go on using | A loan ([317] (8)) | Never |
| A part of what is left after all costs | Capital ([902]) | Never |
| Nothing in return | Support, or a contribution ([312]) | Support at once, on its own line. A contribution never |

> **Example, a berth for 30 days.** Vega pays Lantern 60 cr for a berth at Aurora for 30 days. After 10 days 60 × 10 ÷ 30 = 20 cr are earned, and 60 − 20 = 40 cr are unearned. Vega's books show the same 20 cr as used up ([313]).

| Buy order: 4 water at 10 cr, fee 1 % | cr |
|---|---:|
| Set aside | 4 × 10 × 1.01 = 40.40 |
| Two filled at 9 cr | 2 × 9 × 1.01 = 18.18 |
| Comes back: set aside for two, less paid | 20.20 − 18.18 = 2.02 |
| Still set aside for two | 20.20 |

18.18 + 2.02 + 20.20 = 40.40.

> **Example, an order that is gone.** An officer sets 900 of 1,000 cr aside for a purchase and shows the receipt. An hour later the officer cancels the order and takes the credits. The purse holds 100 cr, just as the books say. Only the list of open orders shows that 900 cr are missing. If nobody looks at it, these 900 cr were not checked, and at worst 1,000 − 900 = 100 cr are left ([805]).

### 303 · Buying, and the cost of a pool

*Changed in 0.3.*

**Goods cost everything it took to bring them in. All like units in one place share one average.**

1. Cost is the price plus fees, taxes and freight inward, less discounts. Book what was really paid. A quoted value never changes it. Charges for several things together follow the price of each. If one of these prices is unknown, share by [403.1].
2. All units of one item in one place are one pool, also those that are set aside there for an order, a contract or a job. An entity may choose one pool per item for everything instead. Choose once per epoch, print the choice, and change it only by [803].
3. Units that leave take the average cost of the pool: cost × units leaving ÷ units held ([103.2](#1032--rounding)). Only what goes back to its seller leaves at the price it came for ([317] (6)).
4. A pool also carries the number of its unpriced units ([107] (5)). They move with the goods in the same entry. Units that leave take the same share of them. Unknown cost is never zero cost. What came for a price of zero is a gift, and unpriced as well.
5. Ships, facilities and other lots with a number keep their own cost. They are never pooled.
6. Goods moved between own places keep their cost and their unpriced share ([308]).
7. In a barter, what you get costs what you gave, plus credits paid, less credits received. There is no profit. If the credits received exceed the cost given, the excess is revenue.

| 10 units bought | cr |
|---|---:|
| Price | 100 |
| Market fee | 1 |
| Sales tax | 3 |
| Freight inward | 6 |
| Cost: 100 + 1 + 3 + 6 | 110 |

| Pool with unpriced goods | Units | Cost, cr | Unpriced units |
|---|---:|---:|---:|
| Held | 10 | 60 | 4 |
| 5 sold | −5 | −30 | −2 |
| Left | 5 | 30 | 2 |

The sale has a known cost of 30 cr, and 2 of its 5 units rest on no cost at all. Its profit is "at most", never a plain number.

> **Example, set aside.** 10 plates that cost 50 cr are set aside, and 10 more are bought for 150 cr. Then 10 of the 20 are sold for 80 cr. Whichever they are, they cost 10 × 200 ÷ 20 = 100 cr, and 80 − 100 = −20 cr. Who could choose would sell the old ones and show 80 − 50 = +30 cr.

> **Example, for nothing.** Vega lets Lantern have 10 water for 0 cr, and 10 more cost 80 cr. Then 10 of the 20 are sold for 100 cr. Their known cost is 10 × 80 ÷ 20 = 40 cr, and 10 × 10 ÷ 20 = 5 of them are unpriced. 100 − 40 = +60 cr is "at most". With water at 6 cr it is 60 − 5 × 6 = +30 cr ([805]).

> **Example, one fee for two goods.** Ore for 6 cr and gas for 3 cr come with one fee of 0.90 cr. The ore takes 0.90 × 6 ÷ 9 = 0.60 cr and the gas 0.90 − 0.60 = 0.30 cr.

> **Example, barter.** 10 ore that cost 40 cr and 10 cr of cash go for 8 plates. The plates cost 40 + 10 = 50 cr, or 50 ÷ 8 = 6.25 cr each.

| Needs | Gives | If missing |
|---|---|---|
| Price, fee, tax and freight per purchase; units in each pool; the pool choice | Cost and unpriced units of every pool and every release | Price missing: the units are unpriced. More leaves than is held: [203] (7) |

### 304 · Goods won by work

*Changed in 0.3.*

**Mined, salvaged, hunted and looted goods cost what the trip cost.**

1. Collect the cost of the trip in one lot: fuel, supplies, ammunition, wear ([307]), paid labor, the used part of insurance, fees, tolls and tows. Until it lands, the trip is work in progress.
2. Pilot time is a cost only if someone is paid or owed for it. Show the hours beside the cost.
3. When the trip lands, share its cost over what it brought by [403.1]. It lands when the first of its goods are stored, sold or used, when the pilot ends the round or when another order begins, whichever comes first. What is spent after that belongs to the next trip.
4. Credits earned on the same trip take part in the sharing with their own amount.
5. A trip that brings nothing is a cost of its purpose, by kind of cost.
6. If nobody recorded what the trip cost, its goods are unpriced.
7. Goods received as a gift or found are unpriced. What an owner or a joining pilot brings keeps its supported cost ([101]).
8. Goods that a mission or a customer hands you to carry or use are held for others ([102]).

| Trip | Cost, cr | Brought home | Shares |
|---|---:|---|---|
| Mining, no independent price | 50 | 24 ore, 16 gas | 50 × 24 ÷ 40 = 30 and 50 × 16 ÷ 40 = 20 |
| Mining, a price for one kind only | 50 | 10 crystals worth 100 cr, 40 gravel | 50 to the crystals. The gravel is unpriced |
| Mission that also finds ore | 46 | 200 cr reward, ore worth 30 cr | 46 × 200 ÷ 230 = 40 and 46 × 30 ÷ 230 = 6 |
| Search that finds nothing | 12 | nothing | 12 to fuel and supplies |

> **Example, sold on the way.** Fuel for 10 cr brings 5 ore. The pilot sells 2 of them at Borealis. So the trip has landed, and the two cost 10 × 2 ÷ 5 = 4 cr. The way home burns fuel for 4 cr more. That is the next trip. It brings home the other 3, which now cost 6 + 4 = 10 cr ([308] (2)).

| Needs | Gives | If missing |
|---|---|---|
| A trip id on fuel, supplies and landings; units landed; prices | Cost per kind of good | No trip id: the goods are unpriced and the fuel is a cost of the period |

### 305 · Jobs

*Changed in 0.3.*

**What goes into a job comes out as the cost of its products. What is wasted or idle is a cost of the period.**

```mermaid
flowchart LR
  Q["Queued goods and fees<br/>set aside"] -- run starts --> W["Work in progress"]
  R["Rent, crew, power<br/>of a normal run"] --> W
  W -- run ends --> G["Products, at the job's cost"]
  W -- more used than<br/>the recipe says --> X["Waste"]
  Q -- cancelled --> B["Back in stock,<br/>same cost"]
  I["Rent, crew, power<br/>of runs not done"] --> D["Idle capacity"]
```

1. Queued goods and fees are only set aside. Each run that starts moves its share into work in progress.
2. The products of a run take over its cost. With several products, share by [403.1]. They also take over the largest unpriced share among the inputs, rounded up to whole units.
3. Costs that run whether or not the facility works are charged per normal run: fixed cost ÷ normal runs. The rest is idle capacity, a cost of the period. If more runs were done than normal, divide by the runs done.
4. The number of normal runs stands in the policy, with a date and a reason. It is never below the average of the periods before, up to three of them ([806] (6)), rounded up. Without it, all fixed cost is upkeep of the period and none goes into goods.
5. Loss that the recipe already includes is part of the cost. Anything used beyond the recipe is waste.
6. What a cancellation gives back returns at its cost. What it does not give back is waste.
7. A forecast never makes stock. A job that is not finished at the close is work in progress, with its age ([318]).
8. A machine that converts goods without leaving a record: count before and after, and book the job by its recipe. What the recipe does not explain is unexplained ([203]).
9. A herd tamed for free is an asset without a cost. Its feed, water and care belong to the milk, eggs and meat of that cycle. If the herd starves or runs away, its carrying amount is a loss.

| Job | Working |
|---|---|
| Plates and scrap | Cost 48 cr. Independent value 60 and 4. Shares 48 × 60 ÷ 64 = 45 and 48 × 4 ÷ 64 = 3 |
| Idle capacity | Rent 60 cr a day for 12 normal runs, 8 done. Into goods 60 × 8 ÷ 12 = 40. Idle 60 − 40 = 20 |
| Normal runs | 12, 12 and 9 runs a day in the last three periods, and the policy says 8. At least (12 + 12 + 9) ÷ 3 = 11 are normal |
| Waste | The recipe says 30 ore for 10 plates. 33 were used at 2 cr. Waste (33 − 30) × 2 = 6 |
| Input without a cost | 10 of 30 ore are unpriced. Of the 10 plates 10 × 10 ÷ 30, so 4 are unpriced |

| Needs | Gives | If missing |
|---|---|---|
| Recipe and its version; units in and out per run; normal runs per facility | Cost of products, waste, idle capacity, work in progress | No recipe: all goods used go into the products and the report says so |

### 306 · Stock for use and stock for sale

*Changed in 0.3.*

**Stock for use keeps its cost until it is used. Stock for sale may never stand above what it would bring.**

1. Say for each item and place whether it is for use or for sale, with a date. What nobody declared is for sale, also what a job makes. "For use" covers what the last three periods ([806] (6)) used, or the floor of [501] if that is more. Print the rest as "price not tested".
2. At the close, compare stock for sale with what it would bring: independent bids ([403]) for as many units as they cover, less fees, tax and freight to get there. If nobody stated the rate of a fee or tax, take what the last own sale there paid. What is still unknown is left out, and the report says "at most".
3. Test each pool ([303]) by itself, the one with the dearest units first. Each takes the best bids that are left. If the covered units would bring less than their cost, write the difference off. What leaves the pool later leaves at the lower cost.
4. Units that no bid covers keep their cost. Print them as "price not tested".
5. A write-off is never taken back. A higher price shows when the goods are sold. Each new test starts from the cost before any write-off and takes only what was not written off yet, so the same bids take nothing twice.
6. Goods for use become a cost when they are used: of the period, or of the trip or job they serve ([304], [305]). Write them down only if they can no longer serve.
7. Fuel is used when the ship sets off, because the game takes all that the way needs at that moment. Ammunition is used when fired, a mine when laid.
8. Moving goods from "for use" to "for sale", or back, is dated and named in the notes. It never changes their cost.
9. A job whose product is for sale is tested like the product, after the goods on the shelf, job by job in the order of their names. Take what the bids that are left would bring for the units they cover, less fees, tax, freight and the share of these units in what the job still costs. If that is below their share in what the job has cost so far, write the difference off (`asset:wip → expense:impairment`). Print the share of the other units as "price not tested".
10. Used at a place is what was consumed there, went into a job or into service, or was carried on and not brought back. No place counts more than the whole group used up: ore that is carried away and sold was not used.
11. Products for use count toward the limit of (1) after the goods on the shelf. A job with such a product is not written down before it ends. Print as "price not tested" the share of its cost that its least covered product leaves open. What the group builds to keep, such as a ship, is no such job but under construction ([307] (1)).

```mermaid
%%{init: {"flowchart": {"rankSpacing": 28, "nodeSpacing": 24}}}%%
flowchart TD
  S(["One pool<br/>at the close"]) --> U{{"How much is for use,<br/>as three periods or<br/>the floor show?"}}
  U -- that part --> K["Keeps its cost"]
  U -- the rest --> B{{"How many of these units<br/>do independent bids cover?"}}
  B -- these --> C{{"Would they bring less<br/>than they cost?"}}
  B -- the others --> N["Keep their cost, printed<br/>as price not tested"]
  C -- yes --> W["The difference is written off<br/>and never taken back"]
  C -- no --> D["Keep their cost"]
```

| 10 plates for sale, cost 80 cr | Units | Cost, cr | Would bring, cr |
|---|---:|---:|---:|
| Covered by bids | 6 | 48 | 36 |
| No bid | 4 | 32 | not tested |

Write off 48 − 36 = 12. Carry 80 − 12 = 68, of which 32 are not tested. Tested again with the same bids: 48 − 36 − 12 = 0, so nothing more is written off.

> **Example, dear and cheap.** 10 ore at Aurora cost 100 cr, and 90 ore at Quarry cost 100 cr. Vega bids 6 cr for 10. The ore at Aurora is dearer and comes first: 100 − 10 × 6 = 40 cr are written off. By the average of both places 10 ore would cost 10 × 200 ÷ 100 = 20 cr, and the loss would not show.

> **Example, a bid elsewhere.** 10 plates that cost 80 cr lie at Quarry. Vega bids 9 cr at Aurora. The last sale there paid a fee of 5 %, and the way costs 9.50 cr. The plates would bring 90 − 4.50 − 9.50 = 76 cr, so 80 − 76 = 4 cr are written off. If nobody knows what the way costs, they bring "at most" 90 − 4.50 = 85.50 cr, and nothing is written off.

<details><summary><b>3 more cases</b>: for use, a job, for use in a job</summary>

> **Example, for use.** 1,000 plates that cost 3,000 cr are declared for use. The last three periods used 20, 30 and 10, and there is no floor. So 20 + 30 + 10 = 60 plates are for use. The other 940, 940 × 3 = 2,820 cr, are printed as "price not tested". Had 500 more been carried to Borealis and sold there, it would still be 60. Had Borealis used up 40 of them, it would be 60 + 40 = 100.

> **Example, a job.** A job for 10 plates has cost 70 cr and still needs 5 cr. The bids would bring 60 cr. That leaves 60 − 5 = 55 cr, and 70 − 55 = 15 cr are written off now, not when the plates are sold. If the bids took only 6 plates for 36 cr, those would leave 36 − 5 × 6 ÷ 10 = 33 cr of the 70 × 6 ÷ 10 = 42 cr they cost, and 42 − 33 = 9 cr are written off. The other 70 − 42 = 28 cr are printed as "price not tested".

> **Example, for use in a job.** Of the plates 60 are for use, and 40 lie on the shelf. A job for 100 more has cost 300 cr. 60 − 40 = 20 of them are for use. The other 80 stand for 300 × 80 ÷ 100 = 240 cr, printed as "price not tested".

</details>

### 307 · Ships, stations and facilities

*Changed in 0.3.*

**A ship or facility carries what it cost, until it wears by a rule that others can check, is lost, or is given up.**

1. Its cost is everything paid to get it ready: price, materials at their cost, fees that do not come back, delivery, first crew. Until it first works it is "under construction".
2. A change adds to the cost if it raises a number that the game shows above what it was when the thing was new. Repair, upkeep and replacement crew are costs of the period.
3. Charge wear only by a rule others can check: a known end date, a counted number of uses, or a published decay. Wear so far is (cost − value at the end) × used ÷ life, and never more than the thing can lose. Each period takes what is new. If the life changes, start again from the carrying amount and the life that is left.
4. Where the life is not known, charge no wear. Show the age, the bill to repair damage, and how many of the kind were lost in the period. Losses that keep happening belong in the plan ([503]). Hulls in SpaceMolt do not wear.
5. Damage is shown as a repair bill. Write the asset down only if it can no longer serve, or if repair costs more than a new one. What is offered for sale is tested like stock for sale ([306]).
6. When an asset is given up, its carrying amount leaves. Parts that come back return at the cost they went in with. The rest is a loss, or a gain if the price was higher.
7. For one price that buys many things, share it by [403.1]. What the materials of a thing cost may stand in for its price. Name whatever has neither.
8. A captured ship is an asset once it is delivered to a place the group controls. Until then it is a note. It costs what the trip cost ([304]).
9. A drone or a beacon in space is an asset of its own until it is lost or picked up. A mine is used when it is laid ([306] (7)): anybody may clear it and keep it.

| Case | Working |
|---|---|
| A tank for 40 cr raises storage from 100 to 150. A repair costs 12 cr | The station carries 40 more. The 12 are upkeep of the period |
| Permit for 30 days, cost 60 cr | 60 ÷ 30 = 2 a day. After 10 days 60 − 20 = 40 is left. After 31 days it has cost 60, not 62 |
| A hauler carried at 80 cr is offered for sale. An independent bid is 50 cr, the fee 1 cr | It would bring 50 − 1 = 49. Written off 80 − 49 = 31 |
| Station of 160 cr (core 60, founding fee 100) is dismantled, the core comes back | Core returns at 60. Loss 160 − 60 = 100 |
| Station sold for 840 cr, carried at 700, fees 40 | Gain 840 − 700 = 140 and fees 40, on two lines. Together 140 − 40 = 100 |
| The buyer shares 840 cr over facilities, stock and a ship worth 500, 100 and 100 | 840 × 5 ÷ 7 = 600, then 120 and 120 |

### 308 · Goods on the way, and freight

*Changed in 0.3.*

**A carrier holds the goods. The owner keeps them on the books until the terms pass them on.**

A sealed lot that cost 60 cr goes to an independent buyer for 90 cr, payable on delivery. The seller pays the carrier 8 cr. There are no other charges. [The game](https://spacemolt.com/docs/guides/packages) keeps the package, the reward, custody and the carrier's duty apart.

```mermaid
sequenceDiagram
  participant S as Lantern (seller)
  participant K as Kestrel (carrier)
  participant V as Vega (buyer)
  S->>K: hands over the lot, sets 8 cr aside
  Note over S: own goods on the way 60
  Note over K: 1 package held for others
  Note over V: a promise to buy
  K->>V: delivers
  Note over S: sales 90, cost 60, freight 8
  Note over K: service revenue 8
  Note over V: stock 90, owes 90
  V->>S: pays 90
  Note over S: the claim is settled, no second sale
```

| | Lantern | Vega | Kestrel |
|---|---:|---:|---:|
| Revenue | 90 | | 8 |
| Cost | 60 + 8 | | own costs |
| Profit | 90 − 60 − 8 = 22 | 0 | 8 less own costs |
| Stock after delivery | 0 | 90 | 0 |

If one group controls seller and buyer and hires the carrier from outside, the sale and the claim cancel. The stock costs 60 + 8 = 68 cr and there is no profit.

1. Goods moved between own places stay own goods, on the way, at the same cost.
2. Moving goods **to one of your own places** adds the cost of the move to the goods. Moving them **to a buyer** is freight, a cost of the period.
3. Goods that come back to a place ([108] (6)) within the idle limit ([318]) cost at most what as many units cost when they left it, the oldest departure first. What trips have added above that is freight. A dearer price is not, nor are the fees and the freight of a purchase, because they belong to its price ([303]). So no circle makes them dearer by more than rounding, however many places it has.
4. The service fee is never refunded. It waits with the shipment as work in progress, like the fuel of an own trip, until the shipment ends. Then sentences 2 and 3 decide. If the move fails, it is a cost of the period. A reward set aside is restricted money until delivery, cancellation or failure.
5. The carrier never owns the goods. It shows the package as held for others and what it would owe if the package were lost ([316]).
6. When a delivery fails, book apart: the loss of the goods, the debt of the carrier, and what is recovered. Handing the package to someone else does not free the carrier who accepted it.
7. If lost goods come back after insurance paid for them, the payment is a debt until it is returned.
8. Freight between two own places through the public market is an own transfer. Only the outside fees count, as in sentences 2 and 3.
9. The two sides can compare shipment id, quantity, amount, who pays the fee, time and open claims without showing cost or route ([1108]). What does not match is a dated dispute.

10 crates at 3 cr leave Aurora for Borealis, and the trip costs 8 cr. 4 of them come back, and that trip costs 5 cr.

| Cost of the 10 crates, cr | At Aurora | At Borealis | Freight |
|---|---:|---:|---:|
| Before | 30 | | |
| All at Borealis: 30 + 8 | | 38 | |
| 4 leave: 38 × 4 ÷ 10 = 15.20 | | 22.80 | |
| They arrive with 15.20 + 5 = 20.20. They had left with 4 × 3 = 12 | 12 | 22.80 | 8.20 |

12 + 22.80 + 8.20 = 43, and 30 + 8 + 5 = 43. Without sentence 3 the same 4 crates on the same shelf would cost 20.20 cr.

> **Example, a dearer shelf.** 10 crates that cost 30 cr come to Borealis for 10 cr. There lie 10 more, bought for 80 cr. So 20 crates cost 30 + 10 + 80 = 120 cr, and 10 cr of it are from a trip. 4 of them go back for 2 cr. They arrive with 4 × 6 + 2 = 26 cr. As many had left with 4 × 3 = 12 cr. That is 26 − 12 = 14 cr less, but only 10 × 4 ÷ 20 + 2 = 4 cr came from trips. So 4 cr are freight, and the crates cost 26 − 4 = 22 cr.

> **Example, the same ship twice.** 10 water that cost 100 cr go to Borealis in the hold of `pilot-1`. 10 more, bought for 100 cr, come there on a trip for 8 cr. Then `pilot-1` loads 10 of the 20. They cost 208 × 10 ÷ 20 = 104 cr, and none of it is freight. If the hold were a place, water would have come back to it, and 104 − 100 = 4 cr would be a cost of the period.

| Needs | Gives | If missing |
|---|---|---|
| Both places, the cost of each trip, what left each place within the idle limit, how much of the cost of a pool came from trips. That part leaves with the units like their cost | Cost on arrival, freight of the period, goods on the way | No record that the goods arrived: still on the way, with their age ([318]). No record of when a ship left: its goods left when they came into the hold. No record that they left before: sentence 2 alone |

### 309 · Losses and insurance

*Changed in 0.3.*

**A loss counts in full, when it happens, with its cause. Help comes on another line.**

1. Book the carrying amount of everything lost: ship, modules, cargo, crew cost, what is in the jobs on board. Name the cause: fight, robbery, accident, seizure, decay, theft by a member. Name who did it, if the game or a witness says so. What a related party took stands among the dealings with friends too ([317]).
2. A payout is a recovery. Never set it off against the loss. It counts when it is paid, or when a policy in force makes it certain. The game pays by itself, the lower of cover and value.
3. A premium is an advance that is used up day by day over the days of the policy. If the policy ends early, because it paid, the ship is gone or a new one takes its place, what the insurer gives back is your own money. The rest is used up that day.
4. What drifts in your own wreck is lost, because [anyone may loot it](https://spacemolt.com/docs/wrecks). What you get back is a recovery, at the cost at which it was lost. The trip that fetched it is a cost.
5. Loot from others is goods won by work ([304]).
6. A ship that was captured pays no insurance and leaves no wreck. The whole carrying amount is lost.
7. A loss that no public record shows, such as a robbery, needs the private log as evidence. Without it, the goods are missing ([203]).

| `pilot-2` loses a ship carried at 80 cr with 10 crates that cost 30 cr | cr |
|---|---:|
| Loss: 80 + 30 | 110 |
| Insurance pays | 60 |
| `pilot-1` picks up 4 of the 10 crates: 30 × 4 ÷ 10 | 12 |
| Recoveries: 60 + 12 | 72 |
| Net, shown beside and never instead: 110 − 72 | 38 |

> **Example, robbed by a friend.** Goods of 64 cr were robbed at Quarry this week. The cause is the same for all of them. The names say that 40 cr went to a friend of the officer, and 64 − 40 = 24 cr to raiders.

> **Example, a new policy.** 14 cr of a premium are left when a policy for 21 cr takes the place of the old one, and the insurer gives 13 cr back. So 21 − 13 = 8 cr are paid. The new advance is 21 cr, and 14 − 13 = 1 cr is used up. Had the ship been captured, all 14 cr would be used up that day.

### 310 · Loans, deposits and guarantees

*Changed in 0.3.*

**What must go back is never income. What was lent is never a cost, until it is clear that it will not return.**

1. The amount lent is a claim of the lender and a debt of the borrower.
2. Interest builds up with time, by the terms: the amount for the whole term × time passed ÷ term. Without agreed terms there is none. Interest is a cost of its period, never a part of what the loan pays for.
3. Money that others may take back on demand is a deposit. Show it apart from other debts and compare it with free cash at every close ([705]).
4. A claim that is past due is tested by [318]. What evidence does not show to return is written off as uncollectible, and so is a claim that the group gives up, whoever owed it. If it is paid after all, that is a recovery.
5. Show for each loan its interest, or that it has none, its collateral, its due date and what is overdue. A thing pledged for two debts is printed with both.
6. A guarantee is a debt once the borrower has stopped paying. Until then show the most it could cost ([316]).
7. Whoever owns a station with a mission service insures the freight posted there, [since version 0.611.0](https://spacemolt.com/changelog). That cover is a guarantee. Fee and premium are revenue when the game pays them. A cover paid out is a cost. What the carrier pays back is a recovery.
8. Money for a part of later sales or output is a loan. So is the price of a thing that the group sells and goes on using ([317] (8)). If a total is agreed, each payment pays back loan ÷ total of itself, at most all of it, and the rest is interest. Without a total all of it is interest. What is left of the loan when the deal ends is a one-time gain ([314] (4)).
9. Goods that the group borrows are held for others ([102]). What it uses up or sells of them it has bought on credit, at the independent price of that day ([403]), and without one they are unpriced. When it gives back others of the same kind, the debt that this ends is their price ([301] (7), [317] (6)).

> **Example.** Lantern lends Vega 100 cr for 10 days at 10 cr of interest. After 4 days Lantern has a claim of 100 and interest of 10 × 4 ÷ 10 = 4. Vega's books show the same 4 as a cost. If Vega builds a ship with the 100 cr, the ship costs 100 and not 100 + 4 = 104 cr.

> **Example, a tenth of the sales.** Vega pays 1,000 cr for a tenth of the plate sales until 1,500 cr have come back. Sales of 3,000 cr bring Vega 3,000 ÷ 10 = 300 cr. Of these 300 × 1,000 ÷ 1,500 = 200 pay the loan back, and 300 − 200 = 100 cr are interest. As a sale, the 1,000 cr would be profit on the day they came.

<details><summary><b>4 more cases</b>: sold and still in use, borrowed fuel, a bill that nobody pays, pledged twice</summary>

> **Example, sold and still in use.** A refinery that cost 80 cr goes to Vega for 500 cr. Lantern goes on using it for 100 cycles at 5 cr each, while others pay 1 cr. So it was not sold. Lantern still has the refinery and owes 500 cr, and each cycle pays back 5 × 500 ÷ 500 = 5 cr. As a sale it would show 500 − 80 = +420 cr now, and 100 × 5 = 500 cr of rent later.

> **Example, borrowed fuel.** Vega lends Lantern 100 fuel. Lantern burns 40 of them while others ask 2 cr: 40 × 2 = 80 cr of fuel, and a debt of 80 cr. Two days later it buys 40 for 2.50 cr each and gives all 100 back. That took 40 × 2.50 = 100 cr: 80 for what was burned, and 100 − 80 = 20 cr as another cost.

> **Example, a bill that nobody pays.** A friend buys plates that cost 80 cr for 200 cr and never pays. Lantern gives the claim up. The result is 200 − 80 − 200 = −80 cr. As a gift to the friend it would read 200 − 80 = +120 cr.

> **Example, pledged twice.** A ship carried at 80 cr secures one loan of 60 cr and another of 50 cr. Each looks covered. Together 60 + 50 − 80 = 30 cr are not.

</details>

| Vega posts a package at Aurora, covered for 200 cr | Books of Aurora's owner, cr |
|---|---:|
| Posted: the fee | 25 |
| On its way: the most it could cost, shown and not booked | 200 |
| Lost by Kestrel: the premium is earned | 6 |
| The cover is paid to Vega | −200 |
| Result: 25 + 6 − 200 | −169 |
| Later Kestrel pays its debt ([316] (5)): 200 + 100 | 300 |

### 311 · Tax

*Changed in 0.3.*

**Tax belongs to the period that earned it, not to the day it is paid.**

1. At the close, book the tax on what was earned so far. Use the game's own estimate. Without it, use the last rate on the taxable result.
2. When the assessment comes, the difference is a change of estimate ([204]).
3. Tax paid ahead is an asset until it is used or refunded.
4. A tax on property counts for the days of the tax week that lie in the period.
5. A loss that will lower future tax is not an asset. Name it in the notes.
6. Print the bridge from book result to taxable result. The game does not tax gifts, refunds, insurance or subsidies, and it has [its own deductions](https://spacemolt.com/docs/guides/taxes).
7. If the treasury pays a tax that a pilot owes personally, it is a cost for a pilot inside, and a claim or a distribution for a pilot outside.

| Case | Working |
|---|---|
| Taxable result 110 cr, loss from before 60 cr, rate 10 % | (110 − 60) × 10 ÷ 100 = 5 |
| Property tax of 14 cr for a week, 3 of its 7 days in the period | 14 × 3 ÷ 7 = 6 |

### 312 · Contributions, gifts and support

*Changed in 0.3.*

**Money without a return service is capital if it comes from your own circle, and support if it comes from others.**

1. From an owner, a related or an unknown party: a contribution, also when they forgive a debt. It never touches the result.
2. From anybody else: support. It has its own line in the result, never among sales. Whether it repeats is decided by [602].
3. Support comes from the Galactic Reserve, empires, patrons, tribute paid to the group and fines that others choose to pay.
4. If something must be done or the money goes back, it is a debt until it is done. What goes back to its giver within the idle limit ([318]) was a loan from the start.
5. What the group gives away is aid, a cost at its carrying amount, also when nobody knows the ties of the receiver. Given to an owner or a related party, it is a distribution of what it would still have brought ([306], [318]). The rest is a loss of the group. If nothing shows what it would have brought, all of it is a distribution, printed as "price not tested".
6. Fuel, repairs or berths that an ally gives for free have no price. Print the quantity. Book no credits.
7. A starter ship is unpriced. The wallet top-up of a new or rescued pilot is a one-time grant.
8. If the empire first takes a bounty out of a gift, that part pays the debt and only the rest is a gift.

> **Example.** Kestrel is paid 8.40 cr for a delivery. The receipt shows a Reserve bonus of 0.40 cr. Services are 8.40 − 0.40 = 8.00 cr and support is 0.40 cr.

> **Example, a debt that a friend forgives.** Lantern loses 40 cr in a week. A friend forgives a loan of 500 cr. That is a contribution, and the result stays −40 cr. As a gain it would read 500 − 40 = +460 cr.

> **Example, money for one night.** Lantern has 100 cr and owes 300 cr. On day 7 a friend pays in 500 cr, and on day 9 the friend gets it back. So it was a loan. At the close of day 7 the assets are 100 + 500 = 600 cr and the debts 300 + 500 = 800 cr, and 600 − 800 = −200 cr. As a contribution it would read 600 − 300 = +300 cr.

> **Example, a gift of old plates.** 10 plates that cost 80 cr would bring 10 cr. They go to a friend for nothing. The distribution is 10 cr, and 80 − 10 = 70 cr are a loss.

### 313 · Treaties, permits, access and discoveries

*Changed in 0.3.*

**A right is an asset only if it passes all four tests.**

```mermaid
flowchart LR
  A["It had a cost<br/>you can show"] --> B["It is yours,<br/>others can be kept out"] --> C["The other side cannot<br/>end it at will"] --> D["It lasts beyond<br/>the period"] --> E(["Asset, used up by<br/>its end date, 307"])
  A -. fails .-> X(["Cost at once.<br/>Name it in the notes"])
  B -. fails .-> X
  C -. fails .-> X
  D -. fails .-> X
```

1. [Treaties in SpaceMolt](https://spacemolt.com/docs/guides/treaties) can be ended by any party at any time. A signing fee is therefore a cost at once.
2. Name every right that a purpose, a place or a facility needs: what it gives, who can end it, and what stops working if it ends.
3. Scouting, maps, reputation and standing are results in their own unit ([607]), never assets.
4. A right without an end date keeps its cost until it can no longer serve ([307] (4), (5)). [A licence to build one ship design](https://spacemolt.com/docs/shipyard) is such a right. What the empire takes for each ship built with it is part of the cost of that ship.
5. A test that nobody can show is failed.

> **Example.** Lantern pays 50 cr to sign a treaty and 60 cr for a berth that is fixed for 30 days. After 10 days the treaty has cost 50. The berth has cost 60 × 10 ÷ 30 = 20 and 40 are left.

> **Example, a licence.** Lantern pays 500 cr for the right to build one kind of hull. It has no end date and stays 500 cr. The first ship takes materials of 300 cr, work of 40 cr and the empire's share of 30 cr. It costs 300 + 40 + 30 = 370 cr.

### 314 · Duties that run with time

*New in 0.3.*

**Rent, upkeep, wages and tribute count per finished cycle, paid or not.**

1. What is owed for the period = finished cycles × rate. When the rate changes, each cycle counts at its own: 40 cycles at 3 cr and 46 at 4 cr are 40 × 3 + 46 × 4 = 304 cr. A cycle belongs to the period in which it ends. It is a cost of the period, except the part that goes into goods ([305]).
2. What is not paid is a debt.
3. No cost for cycles in which the game charges nothing, such as a paused, damaged or unfinished facility. A pause that no record shows did not happen.
4. If the game, or somebody without a tie, forgives the debt, or if it ends without payment, that is a one-time gain. It does not lower the cost. If a friend or an unknown party was to be paid, it is a contribution ([312]).
5. Compare upkeep goods used with upkeep goods required. What was not delivered is service not given, never a saving.
6. What a pilot inside may keep for their work is pay: a cost when it is earned, and a debt until they take it or spend it on themselves. What is promised to those who stay is earned day by day. What all who have the same right get by one rule is a distribution ([902]). What only some of them get is pay. Money that stays the group's is an own transfer ([317]).

| Rent of 3 cr a cycle, one day | cr |
|---|---:|
| 86 finished cycles: 86 × 3 | 258 |
| Paid | 200 |
| Still owed: 258 − 200 | 58 |

> **Example, pay.** `pilot-2` sells goods of the group for 60 cr and may keep one tenth. Sales are 60 cr and pay is 60 ÷ 10 = 6 cr. Of the 60 cr in the wallet, 6 are owed to `pilot-2` and 60 − 6 = 54 belong to the group.

> **Example, for those who stay.** Whoever stays 28 days gets a hauler of 84 cr. After 7 days 84 × 7 ÷ 28 = 21 cr are earned and owed. If the pilot leaves then, nobody has paid for that work, and the 21 cr are a contribution ([312]).

### 315 · Fines, bounties and seizures

*New in 0.3.*

**A penalty counts from the deed, as far as it can really be collected.**

1. A bounty on your own pilot is a debt from the deed until it is paid or the police collect it.
2. At customs only what is collected is a cost, because the game does not turn the rest into a debt. Print the amount assessed beside it.
3. Goods or facilities that are seized are a loss at their carrying amount, with the cause "seizure".
4. [Fines between factions](https://spacemolt.com/docs/guides/laws) are voluntary. Until somebody pays, they are nothing. A fine paid to the group is support. A fine the group pays is a penalty.
5. Time in detention is pilot time, waiting, with its cause.
6. Unpaid tax that the empire turns into a bounty stays one debt. It moves from tax to penalties owed.

> **Example.** Customs assess 50 cr, collect the 30 cr in the wallet and seize goods that cost 12 cr. The cost is 30 + 12 = 42 cr. The note shows 50 − 30 = 20 cr that were never collected.

### 316 · Promises and exposures

*New in 0.3.*

**A promise is not a debt until the other side has done its part. It is never hidden.**

1. List open orders, contracts, guarantees and freight in custody: what is promised, to whom, until when.
2. For each, show the most it could cost if all goes wrong. Where nothing limits it, or nobody stated it, say so beside the sum.
3. When the bad thing has already happened, such as a package that is lost or a borrower who stopped paying, and the amount can be measured, it is a debt ([309], [310]).
4. A promise that will only turn out dear is no debt. What it takes is a mandatory payment in [504].
5. For a lost package a carrier owes the cover and 10 % more, at least 100 cr more. Without cover the debt is fixed.

| Kestrel carries | Most it could owe, cr |
|---|---:|
| A package covered for 3,000 cr: cover + 10 % | 3,300 |
| A package covered for 200 cr: cover + 100 | 300 |
| A package without cover: the game's fixed debt | 500 |
| Together: 3,300 + 300 + 500 | 4,100 |

### 317 · Dealings inside the group and with friends

*Changed in 0.3.*

**Inside the group nothing is earned. With friends, everything is shown apart.**

1. Transfers, sales, fees and rent between members cancel. Goods keep the cost the group paid. Only what outsiders took stays as a cost.
2. An own order filled by an own pilot is a transfer. Keep its price: public counters count it as a sale ([1101]).
3. Save the name of the other side with every fill. The answer to a trade and the notice of a fill give it. The public list of fills shows both names for about 7 days. The action log does not keep it. Without a name the party is `unknown` ([101]). An exchange is a place, never a party.
4. For each related party print sales, purchases, loans, balances, goods held and what it took ([309]). Beside each price print the independent price ([403]), or say there is none. Add up what the group gained by the difference, and what it lost. This is printed, not booked.
5. Do the same for all unknown parties together.
6. What is sold or given to a party and comes back from it within the idle limit ([318]) was neither sold nor given. In the other order it is the same: what was bought from a party and goes back to it was not bought. This holds for goods, and for ships, facilities and rights of one kind. The oldest deal is matched first, and each unit once. What comes back keeps its old cost. What goes back leaves at the price it came for, as priced units, at most with all that its pool holds. Only the difference between the two prices counts, for all matched units of one deal together: as other cost, or as a one-time gain. The table shows the special cases.
7. A party that only passes goods or money on to a related party is itself related.
8. What is sold with an agreement to take it back was not sold either, however late that is. Nor was what the buyer may still return, nor what the group goes on using, unless it pays what others pay ([403]). The money is a loan ([310]). In the other order it is the same: what is bought with an agreement to give it back is a loan that the group gives, and the goods are not its own ([102]).
9. Print every party that both bought from the group and sold to it in the period, with both sums, an organization with all its pilots on one line ([101] (14)). Two prices that are too high pay for each other, and both sides show a profit. [805] tests that.

```mermaid
%%{init: {"flowchart": {"rankSpacing": 28, "nodeSpacing": 24}}}%%
flowchart TD
  I(["Goods, a ship or a right<br/>come in from somebody,<br/>or go out to somebody"]) --> S{{"Did the same kind go<br/>the other way between<br/>the same two within<br/>the idle limit?"}}
  S -- no ---> B["A purchase<br/>or a sale"]
  S -- yes --> M["Match the oldest<br/>deal first"]
  M --> O["Matched units were<br/>neither bought nor sold.<br/>The shelf costs<br/>what it cost before"]
  M --> D["The difference in price is<br/>a cost or a one-time gain"]
  M --> R["The rest of the deal stands<br/>and is tested alone"]
```

| It comes back, or goes back | Then |
|---|---|
| With a fee | Price and fee are one amount ([103.2](#1032--rounding)). The fee is part of the difference |
| At the same moment | What comes in counts first ([205]). So it was bought and goes back, before anything else leaves |
| In part | What stays away is a sale of its own, at its share of the price. The independent price tests those units alone ([403]) |
| At another place ([108] (6)) | Both deals stand if the party is `independent`, `autonomous` or `authority` ([101]): what lies at another station is another thing, also a ship or a facility. From anybody else, or if nobody wrote the station down, they are matched |
| And a price or a name is missing | Listed, not matched. A party without a name already stands among the unknown ones |
| From another friend | Matched if the entry names the sale |
| For nothing, or because the buyer joins the group | Matched at the price of the sale. That price is what the buyer gave or paid in ([312], [101]) |
| After it was given away | Matched at a price of zero. The aid or the distribution is taken back |
| After a swap that brought more credits than it had cost ([303] (7)) | These credits are the price of the sale |

Ten units that cost 100 cr are sold to Vega for 200 cr and bought back for 210 cr.

| | Without the rule | With the rule |
|---|---:|---:|
| Sales | 200 | 0 |
| Profit | 200 − 100 = 100 | 200 − 210 = −10 |
| Stock | 210 | 100 |

> **Example, a ship on a round trip.** A hauler that cost 80 cr goes to a friend for 500 cr and comes back two days later for 500 cr. The two trades bring 500 − 500 = 0 cr, and the ship stands at 80 cr as before. Without the rule Lantern earned 500 − 80 = 420 cr and owned a ship of 500 cr.

> **Example, bought first.** Ten units that cost 100 cr are on the shelf. Vega sells Lantern ten more for 210 cr and buys ten for 200 cr, a day later or in the same tick. At the average they would cost 10 × 310 ÷ 20 = 155 cr, and two trades that change nothing would earn 200 − 155 = 45 cr. They leave at the price they came for: 200 − 210 = −10 cr. The shelf holds 100 + 210 − 210 = 100 cr as before.

<details><summary><b>8 more cases</b>: one partner at two stations, through a hold, half of it comes back, a buyer who joins, sold for ten days, two good deals, two pilots of one faction, a ship for one credit</summary>

> **Example, one partner at two stations.** Three times in a week the shop buys 10 plates from Kestrel at Aurora for 80 cr, brings them to Borealis and sells them to Kestrel for 120 cr. Each trip earns 120 − 80 = 40 cr, all three 3 × 40 = 120 cr, and the shop `pays`. Matched, the same week would show no sale, and 120 cr of one-time gains.

> **Example, through a hold.** The store at Aurora sells Vega 10 plates that cost 100 cr for 200 cr. Two days later a ship that is docked there buys them back for 210 cr. Store and ship are at one station, so the plates came back: 200 − 210 = −10 cr. If the hold were another place, both deals would stand, and the shop would show 200 − 100 = +100 cr.

> **Example, half of it comes back.** A friend pays 80 cr for 10 crates that cost 80 cr. Others bid 3 cr each for ten of them. Two days later 5 crates come back for 40 cr. The other 5 stay sold: 40 − 40 = 0 cr. Without friends they bring 5 × 3 = 15 cr, and 15 − 40 = −25 cr. What came back is no part of that.

> **Example, a buyer who joins.** 10 plates that cost 80 cr go to `pilot-7` for 100 cr. Two days later the pilot joins and brings them along. Nothing was sold. The plates cost 80 cr as before, and the 100 cr are what the pilot paid in. Without the rule Lantern earned 100 − 80 = 20 cr and owned plates of 100 cr.

> **Example, sold for ten days.** On the last day of the period 10 plates that cost 80 cr go to a friend for 100 cr. Ten days later they come back for 101 cr, as agreed. Stock stays 80 cr, and the group owes 100 cr. Nothing is earned, and 101 − 100 = 1 cr is interest. If Lantern had paid the 100 cr and the friend were to take the plates back for 101 cr, the friend would owe 100 cr, and Lantern would hold plates of a friend.

> **Example, two good deals.** Lantern sells Vega plates that cost 100 cr for 200 cr, and buys crates from Vega for 200 cr. Its cash is as before, and its profit is 200 − 100 = +100 cr. The report prints Vega with both sums, 200 and 200, and the independent prices beside them.

> **Example, two pilots of one faction.** The shop sells 10 plates that cost 100 cr to one pilot of Vega for 200 cr, and buys 10 from another one for 210 cr. Nobody can tell whether the two are one hand, and Vega is `independent`, so both deals stand. The report prints Vega on one line with both sums, 200 and 210. Others bid 90 cr for 10 plates, so 210 − 90 = 120 cr are written off ([306]), and 200 − 100 − 120 = −20 cr are left.

> **Example, a ship for one credit.** The second pilot of an officer buys a hauler that cost Lantern 80 cr. The price is 1 cr. Vega had offered 90 cr. The books show what was paid: 1 − 80 = −79 cr. The list of related parties shows what the price cost Lantern: 90 − 1 = 89 cr.

</details>

### 318 · Nothing sits still

*New in 0.3.*

**Whatever stays open too long without outside evidence is written down to what can still be shown.**

```mermaid
%%{init: {"flowchart": {"rankSpacing": 28, "nodeSpacing": 24}}}%%
flowchart TD
  A(["Open item"]) --> B{{"Outside evidence<br/>within the limit?"}}
  B -- yes --> K["Keep it"]
  B -- no --> C{{"What does current evidence<br/>show will come back?"}}
  C -- all of it --> K2["Keep it, say why"]
  C -- a part --> P["Keep that part.<br/>The rest is a cost"]
  C -- nothing --> Z["All of it is a cost"]
```

1. This rule covers jobs, assets under construction, goods on the way or with others, claims, advances, money set aside, assets out of reach and unexplained lines.
2. The age runs from the last outside evidence: a game record or a count, never a statement of the group itself. If a date is agreed, such as the due date of a loan, the age runs from that date.
3. The limit is 7 days. The policy may set less for a kind of open item, or up to 30 days with a reason that is printed. Where a rule looks for what comes back ([308], [312], [317]) or came in late ([805]), the limit is never less than 7 days.
4. Past the limit, keep only what a refund right, a count or a payment record shows will come back, or has come back by the knowledge cutoff ([806] (4)). The rest becomes a cost: impairment, uncollectible, waste, or shrinkage for goods and money that are missing. This rule comes before [306]: what it writes off is not tested against bids any more.
5. Unexplained goods or money that were found never become income by waiting.
6. A new name, a new purpose, a split or a move to another own place does not restart the age. Nor does a new loan to a party that paid back an old one within the limit before or after, up to what it paid back.
7. If something comes back after all, it is a recovery. If evidence shows later what it was, correct the entry ([204]).
8. A payment is evidence only if it was all that was due by then. A cent a week keeps no claim alive.
9. An agreed date more than 30 days after the last outside evidence counts as the 30th day.

> **Example.** A job took in 70 cr nine days ago and has not run since. Cancelling it would return goods that cost 25 cr. Carry 25. The cost is 70 − 25 = 45 cr, as waste.

> **Example, a far date.** On day 1 Lantern lends a friend 100 cr until day 300. No interest is due before that, and nothing is pledged. The age runs from day 1 + 30 = 31. After day 31 + 7 = 38 the limit is past, and the 100 cr become a cost.

> **Example, a loan that pays a loan.** A friend pays back 100 cr on day 30. On day 31 Lantern lends the same friend 100 cr. In fact 100 − 100 = 0 cr have come back, so the new claim is as old as the first loan.

| Needs | Gives | If missing |
|---|---|---|
| Last outside evidence and due date of each open item; refund rights | The list of open items: since when, last evidence, due date, and what each is written down to | No evidence at all: the age runs from the first entry. If the books began with the item, print "at least" beside the age |

## 400 · What a resource is worth

*Changed in 0.3.*

**A resource has several worths, one per question. Never add two of them for the same units.**

| Question | Measure | Where it belongs |
|---|---|---|
| What investment remains? | Carrying amount under 300 | Balance sheet, and the cost released on use or sale |
| What can it normally recover? | Independent price ([403]) less remaining costs | Write-down of sale stock ([306]) |
| What can we turn into cash by the deadline? | Reachable outside demand, net of the cost of selling there | Liquidity schedule, with unmatched units shown |
| What would it take to restore the service? | Feasible delivered purchases, own production or substitution at the required places and times | Replacement and growth ([503]) |
| Where is the next unit most useful? | What a stated objective gains with it and loses without it | Management analysis, with its assumptions |

For each amount give the source, age, quantity covered, place, restrictions and uncertainty.

The public "total wealth" of a faction values goods at market prices and ships at list prices. It answers another question than net assets and is never compared with them.

### 401 · Shared constraints

*As in 0.2.*

**One bid, ship, slot or unit serves one use at a time.**

1. Across all sites, the quantity assigned to one bid cannot exceed its depth. The same holds for each ask, pilot, ship, production slot and unit of stock.
2. Exclude trades with yourself. Deduct fees and route costs.
3. Show unmatched quantities, stale prices and model estimates apart from amounts that can be executed.
4. An empty order book says little about the usefulness of oxygen.

| Two sites, one bid for 10 units at 2 cr | Aurora | Borealis | Together |
|---|---:|---:|---:|
| Spare units | 10 | 10 | 20 |
| Assigned to the bid | 10 | 0 | 10 |
| Can bring | 20 cr | 0 cr | 20 cr |
| Unmatched | 0 | 10 | 10 |

### 402 · Explaining a change

*Changed in 0.3.*

**The parts of a change are taken in a fixed order and sum to the change.**

| Step | Part | What it compares |
|---:|---|---|
| 1 | Restated history | The old figure as reported, with the old figure as known now |
| 2 | Method | The old figure under the old rules, with the same under the new rules and choices |
| 3 | Started and stopped | Items present in only one of the two periods |
| 4 | Quantity | New total quantity less old total quantity, at the item's old average price |
| 5 | Place or restriction | New quantities at each place's old price, less new total quantity at the old average price |
| 6 | Price | New figure, less new quantities at old prices |

1. Work per item. Units of two items are never added.
2. A place without an old price uses the old average of its item. Free and restricted units of one place count as two places.
3. Round each step to whole centi-cr. The last step takes what is left, so the parts always sum to the change.
4. For a profit, take the price first and the unit cost after it. Lines without units, such as rent or losses, follow one by one.
5. A step may be split further if its parts are named and sum to it.
6. A comparison at constant prices is useful when it is labelled. It cannot reconstruct yesterday's quote.

| Water sold | Old units | Old price | New units | New price |
|---|---:|---:|---:|---:|
| Aurora | 10 | 5.00 | 18 | 5.50 |
| Borealis | 10 | 7.00 | 6 | 8.00 |

| Why sales rose from 118 to 147 | Working | cr |
|---|---|---:|
| Restated history | (10 × 5 + 10 × 7) − 118 | +2 |
| Method | no change | 0 |
| Started and stopped | none | 0 |
| Quantity | (24 − 20) × 6 | +24 |
| Place or restriction | (18 × 5 + 6 × 7) − 24 × 6 | −12 |
| Price | 147 − (18 × 5 + 6 × 7) | +15 |
| Change | 147 − 118 | +29 |

2 + 0 + 0 + 24 − 12 + 15 = 29.

### 403 · Independent price

*New in 0.3.*

**A price counts when somebody without a tie to the group stands behind it.**

```mermaid
%%{init: {"flowchart": {"rankSpacing": 28, "nodeSpacing": 24}}}%%
flowchart TD
  Q(["A price"]) --> A{{"Reachable, with known<br/>depth, and fresh? 206"}}
  A -- no --> N["No independent price"]
  A -- yes --> B{{"Who stands behind it?"}}
  B --> B1(["The group itself, a friend,<br/>a treaty, a forecast"]) --> N
  B --> B2(["Players nobody<br/>has classified"]) --> C{{"At least three different<br/>pairs of buyer and seller?"}}
  B --> B3(["A station of the game,<br/>or a party known<br/>to be independent"]) --> H{{"Is it a bid below half<br/>of what others ask?"}}
  C -- no --> N
  C -- "yes, up to what<br/>they traded" --> H
  H -- yes --> N
  H -- no --> Y["Counts, up to its depth"]
```

1. Use bids for what you would sell and asks for what you would buy. Go down the order book to the quantity you need.
2. Own orders, the price list of an own station, offers of `related` parties, prices set by a treaty and forecasts never count. A price of zero is no price.
3. Orders and trades of `unknown` parties count only when at least three different pairs of buyer and seller, none of them related, have traded that item at that station in the last 7 days, and only for as many units as those pairs traded. The [public list of fills](https://game.spacemolt.com/api/market/fills) names both sides and reaches back that far. Two pilots of one organization are one party ([101] (14)), and what they pay each other is no price.
4. The game's own [market value](https://spacemolt.com/docs/markets) asks for three pairs too, over the whole galaxy. Without them it shows what the item costs to make, which is not a price.
5. A price in a contract counts for the units of that contract.
6. Print the price, its place, the record that shows it, the time and the depth. A price without a record does not count.
7. If there is no independent price, the answer is unknown, never zero. Use something else only where a rule names it, and print that you did.
8. Each place has its own price. The first table says which places count. The best price comes first, each for as many units as its depth. An offer serves each of its units once ([401]), the earlier deal first.
9. The second table says which of several prices counts by its time.
10. What the way to another place costs comes off a bid there, and on top of an ask there. If nobody knows it, print the bid with "at most" and the ask with "at least".
11. Many bids only hope for a bargain. A bid below half of what independent sellers want for as many units is no price. Take the asks at its place first, and those of other places for the units that are left, as they were known when the bid was seen, up to a day old. If none was known, the bid counts.
12. What others paid counts like a bid, because most goods are sold near the asks. Each look at a place also takes in the trades of the day before it in which neither side has a tie to the group, each for its units, and never above the lowest independent ask there.

| Who needs it | For what | Which prices |
|---|---|---|
| [403.1] | Sharing one amount over several things | Bids at any place. For things that were bought, asks at any place. The way is left out, because everything would travel together |
| [306] | Write-down of sale stock | Bids at any place |
| [317], [504], [602], [607], [805] | What a friend's price should have been, and what a thing for use is worth at worst | For a sale, the bids at its place. For a purchase, the asks at its place first, and those of other places for the units that are left |
| [404] | What the next unit costs | Asks at the place |
| [503], [505] | Pricing the plan | Asks at the place of the step |
| [607] | Goods that were dear to make or fetch | Asks at the place |
| [607] | What goods would have brought as they were | Bids at the place that they leave |
| [805] | What unpriced goods cost at worst | Asks at any place, at the end of the period |

| Which price, by its time | Counts |
|---|---|
| To book an event ([403.1]) | The newest one seen up to its time. Nothing seen later changes it |
| To test a deal | The one nearest to the deal, before or after |
| To test what is still held for sale | The one nearest to the end of the period |
| To test a thing for use | The one nearest to its arrival, and the one at the end only if there was none |
| Two are equally near | The earlier |
| It is further away than [206] allows | None |

> **Example.** Lantern needs 5 water. The asks are 3 at 12 cr from a game station, 10 at 14 cr from Vega and 50 at 9 cr from a pilot on Lantern's roster. The price of five is 3 × 12 + 2 × 14 = 64 cr. The cheap offer is printed as a friend's price and does not count.

> **Example, two places.** A friend sells Lantern 10 water at Aurora for 10 cr. Vega asks 6 cr there, and somebody asks 2 cr at the far Quarry. The friend gave 10 × 6 − 10 = 50 cr. Beside the price of the Quarry it would look like 10 × 2 − 10 = 10 cr, but somebody would have to fetch that water. If Vega had only 4, the other 6 would take the far price: 4 × 6 + 6 × 2 − 10 = 26 cr, and the report says "at least".

<details><summary><b>5 more cases</b>: one offer for two deals, three small trades, a bargain hunter, what others paid, one faction among itself</summary>

> **Example, one offer for two deals.** A friend sells Lantern 10 plates for 50 cr, and some hours later 10 more for 60 cr. Vega asks 7 cr each for 10 plates. The first ten were 10 × 7 − 50 = 20 cr too cheap. For the second ten nobody else had any, so what the friend gave with them is unknown.

> **Example, three small trades.** Three pairs of unknown parties traded one plate each this week. One of these parties now bids for 1,000 plates. The bid counts for 3.

> **Example, a bargain hunter.** Lantern holds 10 plates that cost 80 cr. The best bid is 0.10 cr for 1,000 plates. Kestrel sells plates for 9 cr. Half of that is 4.50 cr, so the bid is no price, and the price of the plates stays untested ([306]). If the bid counted, 80 − 10 × 0.10 = 79 cr would be written off. For 1,000 × 0.10 = 100 cr a rival could do that to every group.

> **Example, what others paid.** The same day Vega buys 30 plates from Kestrel for 8.50 cr each. Lantern sells its 10 plates to a friend for 85 cr. The price that Vega paid gives 10 × 8.50 − 80 = +5 cr as well, so the purpose `pays`. With the bargain bid alone nobody could tell. Had the plates cost 100 cr and stayed on the shelf, 100 − 85 = 15 cr would be written off.

> **Example, one faction among itself.** Lantern holds 10 plates that cost 80 cr. Kestrel asks 9 cr and bids 5 cr for 10. Two pilots of Vega sell each other 10 plates for 8.50 cr each. That is no price. The plates would bring 10 × 5 = 50 cr, and 80 − 50 = 30 cr are written off. If it were one, they would bring 10 × 8.50 = 85 cr, and nothing would be written off.

</details>

#### 403.1 · Sharing by price

*New in 0.3.*

**Known prices come first. What they leave belongs to the things without one.**

1. Use this wherever one amount belongs to several things: a bundle ([301]), a trip ([304]), a job ([305]), a station with everything in it ([307]).
2. A thing with an independent price takes part with price × units, as far as the offers reach ([403]). Units beyond them stand among the things without a price. Credits take part with their own amount.
3. As soon as one thing has a price, own goods without one take part with the cost they already carry.
4. If everything takes part, or if the amount is not more than those that do are worth together, they share all of it in proportion. The others take nothing. Goods among them are unpriced.
5. If the amount is more, each thing that takes part gets what it is worth. The others share the rest: goods by units, anything else by cost.
6. If nothing has a price, all of it is shared as in the second half of sentence 5. What the issuer thinks a thing is worth is no price.
7. Divide as in [103.2]. Print what had no price.
8. If only a part has arrived, first take the share of its units in all that is still to come. Then divide that share by price.

| To share | cr | With a price | Without | Shares |
|---|---:|---|---|---|
| A trip, and nothing has a price | 50 | | 24 ore, 16 gas | 50 × 24 ÷ 40 = 30 and 50 × 16 ÷ 40 = 20 |
| A trip that also brings gravel | 50 | 10 crystals worth 100 | 40 gravel | Crystals 50. The gravel is unpriced |
| A trip with 10 pearls. The bids take 4 of them at 10 cr | 50 | 4 pearls worth 40 | 6 pearls, 44 gravel | Pearls 40 + 10 × 6 ÷ 50 = 41.20 and gravel 10 × 44 ÷ 50 = 8.80 |
| A trip with own goods on board | 12 | 10 lamps worth 80 | 20 crates that cost 40 | 12 × 80 ÷ 120 = 8 and 12 × 40 ÷ 120 = 4 |
| A job whose plates have no bid | 48 | Scrap worth 4 | 10 plates | Scrap 4 and plates 48 − 4 = 44 |
| A job that gives 10 of its 40 plates today | 48 | | 10 plates now, 30 later | Now 48 × 10 ÷ 40 = 12 and later 48 − 12 = 36 |
| A bundle with advice in it | 150 | Meal 20, trip 80 | Advice | 20, 80 and 150 − 20 − 80 = 50 |

If one kind without a price made everything share by units, 40 gravel would take 50 × 40 ÷ 50 = 40 cr of the trip. Sold for 100 cr, the crystals would seem to earn 100 − 10 = 90 cr instead of 100 − 50 = 50 cr.

### 404 · The lowest price to sell at

*New in 0.3.*

**One price returns what a thing cost. Another pays for the next one.**

1. For each item for sale print both prices for one unit. Each is the least price that leaves the amount after fees, tax and freight to the buyer.
2. The first leaves the average cost of the pool ([303]). Below it the sale is a loss.
3. The second leaves what a new unit costs where this one stands: in the plan of [503], else the lowest independent ask there ([403]). Below it the sale draws on capital, even with a profit.
4. These prices inform. They forbid nothing ([802]).

| Water: cost 9.60 cr, a new one 12 cr, fee 4 % | Price | Left after the fee | Profit | Against a new one |
|---|---:|---:|---:|---:|
| Returns its cost | 10 | 10 − 0.40 = 9.60 | 9.60 − 9.60 = 0 | 9.60 − 12 = −2.40 |
| Between the two | 11 | 11 − 0.44 = 10.56 | 10.56 − 9.60 = +0.96 | 10.56 − 12 = −1.44 |
| Pays for a new one | 12.50 | 12.50 − 0.50 = 12 | 12 − 9.60 = +2.40 | 12 − 12 = 0 |

| Needs | Gives | If missing |
|---|---|---|
| Cost and unpriced units of the pool, rates of fee and tax, the price of a new unit | Two prices for each item for sale | Unpriced units in the pool: the first price is "at least". No price of a new unit: the second is unknown. No rate of fee or tax: as in [306] (2) |

## 500 · Statement of Replacement and Growth

*Changed in 0.3.*

**Can the group do again what it just did, and can it do more?**

1. Make this schedule once for the whole group, and for every operation with a baseline of its own ([501]). Name the standing services ([1001]) that have none.
2. A project with a planned end reports the cost to finish and its remaining duties instead.
3. Keep observed results, committed resources and forecasts in separate columns.
4. Each receipt, cost and step of the plan names the operation it serves, by its purpose ([108]). What names none, or several, stands only with the group. So do debts and the cash on the way.

```mermaid
%%{init: {"flowchart": {"rankSpacing": 28, "nodeSpacing": 24}}}%%
flowchart TD
  S(["Baseline and plan, 501"]) --> A{{"Does the plan keep<br/>every floor? 503"}}
  A -- "no, or cannot tell" --> B{{"Could all known sources<br/>together keep them?"}}
  B -- no --> P["Physically short"]
  B -- "yes, or cannot tell" --> U["Unknown"]
  A -- yes --> F{{"Is everything back,<br/>is the surplus zero or more,<br/>and does the cash last? 504"}}
  F -- "cannot tell" --> U
  F -- no --> D["Draws on capital"]
  F -- yes --> M{{"Does it pass with<br/>one declared step<br/>of growth too? 505"}}
  M -- "no, or not known" --> K["Self-maintaining"]
  M -- yes --> G["Growth funded"]
  G -- "later counts show<br/>it was delivered" --> H["Growth achieved"]
```

### 501 · Declare the baseline before scoring it

*Changed in 0.3.*

**Write down what you promise to keep up, before you know the answer.**

| Input | Fixed | Station example | If missing |
|---|---|---|---|
| Service or output to keep up per cycle, and how long a cycle is | Before the period | 4 water services at Aurora, one cycle per period | No schedule. The verdict is unknown. If only the length is missing, a cycle is the period |
| What one service uses up | Before the period | 1 water | The use that was observed ([508]) |
| Places and deadlines | Before the period | Aurora, before the next run | Unknown |
| Floors for stock and cash | Before the period | 10 water, 100 cr | The opening amounts are the floors |
| One step of growth that can be measured | Before the period | A fifth service | Growth is not tested |
| Stock counted now, and the most a store or tank can hold where the game sets a limit | At the close | 6 water | Unknown |
| Sellers, prices, depth, time of quote | At the close | 5 at 14 cr | Unknown, unless known limits already prove a shortage |
| Pilots, ships with the room in their holds, slots: where each stands and from when | At the close | `pilot-1` and a hauler for 10 units at Aurora | Unknown |
| Other cash the operation needs in a period | At the close | 0 cr | The running costs of the period ([504] (9)) |
| Payments due before the horizon | At the close | 0 cr | Every debt that does not count already ([504] (9)) |
| The plan ([503]) | At the close | Buy 4 water at Aurora | Buy what is missing at the place itself |

1. Set the baseline, the first five inputs, before the period starts, with its date. The report prints that date.
2. Report shortages that were there before, and every change of target.
3. Lowering a safety stock is a change of policy. It earns no supply credit.
4. A pilot is there if they are inside ([101]), a ship or a facility with its slots if the books hold it and somebody counted it ([203] (8)). What is hired is there if a record shows the deal.

### 502 · Reconcile physical stock

*As in 0.2.*

**For each item, place and state of custody: opening plus in less out is closing, and a count agrees.**

1. Roll the opening quantity forward through receipts, production, transfers, use, sales and losses.
2. Compare with an independent count. Show the signed unexplained difference ([203]).
3. Transfers between own places net to zero over all places. Goods on the way stay visible.
4. Compare scheduled use with observed use. A shutdown can make costs fall while the service gets worse.

| Water at Aurora | Units |
|---|---:|
| Opening | 10 |
| Bought | 0 |
| Used for guests | −4 |
| Closing by the books | 6 |
| Counted | 6 |
| Unexplained | 0 |

### 503 · Price a feasible plan

*Changed in 0.3.*

**Price a plan that can really happen by the deadline and replaces everything that was used up.**

1. A plan is one list of steps for all services of the group: buy, make, move, repair. Each step says where and when it starts and ends, what it takes and what it gives.
2. A step also takes the pilot, the ship with room for the load, the slot and the part of an offer that it needs ([401]). It gives pilot, ship and slot back where it ends. What a step gives is there when the step ends. No store or tank ever holds more than the game lets it.
3. Follow the steps in the order of time, from what was counted at the close. The plan fails at the first step that takes what is not there. Name that step. A chain that needs its own output needs a first supply on hand. Goods with others count only if they can be called back in time.
4. By the deadline every floor holds at its place, and the group has as much of every item, and as many ships of each kind, as at the start of the period. So the plan replaces what was sold, used and lost, and what the replacements use up themselves ([506]). What only moved between own places is not missing.
5. Goods bought during the period are steps already done, at the average price that was paid. What was bought beyond the units that left and the units that were missing to the floor is new stock. It is no part of the plan.
6. The cost of the plan is the cash of all its steps, at independent prices ([403]), with taxes, fees and repairs. Too little cash does not make a plan fail. It shows in [504].
7. If losses came in at least two of the last three periods ([806] (6)), this one included, the plan also pays what their average is above the loss of this period.
8. Without a plan, buy what is missing at the place itself, the cheapest independent offers first: up to each floor, then up to the old amount.
9. The verdict speaks about the plan that is printed. Compare buying, making and fetching before you choose one. Anybody may hand in a better one.
10. A plan that fails says nothing about other plans. For each floor add up what lies there, what is offered there, what pilots with ships could bring and what slots could make by the deadline, as if no other floor needed any of it. Only if even that is too little is the service physically short. If the floors hold and the old amounts do not come back, the group draws on its capital.
11. The next report prints what came of this plan: which floors stood at the deadline, and what the same goods cost in fact.

| The station fetches 4 water from Borealis | Done at | Water at Aurora | Fuel at Aurora | Cash, cr |
|---|---|---:|---:|---:|
| Counted at the close | 0 h | 6 | 20 | 152 |
| Fly to Borealis, with 8 fuel in the tank for both ways | 2 h | 6 | 20 − 8 = 12 | 152 |
| Buy 4 water at 9 cr | 2 h | 6 | 12 | 152 − 36 = 116 |
| Fly back | 4 h | 10 | 12 | 116 |
| Buy 8 fuel at 2 cr | 4 h | 10 | 20 | 116 − 16 = 100 |
| Floors, before the next run | 5 h | 10 | 20 | 100 |

| Same station, same day | Buy at Aurora | Fetch from Borealis |
|---|---:|---:|
| Cost of the plan, cr | 4 × 14 = 56 | 4 × 9 + 8 × 2 = 52 |
| Surplus from 52 cr of receipts | 52 − 56 = −4 | 52 − 52 = 0 |
| Verdict | `draws-on-capital` | `self-maintaining` |

> **Example, one pilot.** Two haulers stand at Aurora, but only `pilot-1` can fly. In the plan both leave at 0 h and are back after 4 h. The second trip takes a pilot who is not there, so the plan fails. One after the other, the trips end after 4 h and after 4 + 4 = 8 h.

> **Example, bought before the close.** The station buys its 4 water at 14 cr an hour before the close. The count shows 10 water, and nothing is missing. The step is done, and it still costs 56 cr: 52 − 56 = −4 cr, as if it had waited an hour.

<details><summary><b>4 more cases</b>: usual losses, a full tank, a hauler on paper, a plan that did not come true</summary>

> **Example, usual losses.** Ships of 35 and 55 cr were lost in the last two periods and none in this one. The plan still pays (35 + 55 + 0) ÷ 3 = 30 cr for ships.

> **Example, a full tank.** The tank at Aurora holds 100 fuel, and 90 lie there. A tanker brings 30. That is 90 + 30 − 100 = 20 too much, so the plan fails at that step. After a trip that burns 20 it fits: 90 − 20 + 30 = 100.

> **Example, a hauler on paper.** The plan that fetches the water leaves 52 − 52 = 0 cr, and the station seems to keep itself. But the game's list of ships names no hauler, and nobody shows that one is hired. So the plan fails at its first step. To buy at Aurora takes no ship: 52 − 56 = −4 cr, and the station draws on its capital.

> **Example, a plan that did not come true.** The plan said 4 × 9 + 8 × 2 = 52 cr. In fact the water cost 11 cr each: 4 × 11 + 8 × 2 = 60. The next report prints 60 − 52 = 8 cr more than planned. With receipts of 52 cr that is 52 − 60 = −8 cr and not 0.

</details>

### 504 · Test funding

*Changed in 0.3.*

**What the receipts leave after everything used up has been replaced is all that growth can spend.**

> **Cash surplus after replacement** = repeatable collections from outside − other cash the operation needs each time − cash needed for replacement − mandatory payments and required additions to protected cash

1. Use one horizon, the last deadline of the baseline, and one cash boundary for all parts of a plan.
2. If restoration is physically impossible, name the blocking limit instead of printing a surplus.
3. The next table says what each part holds. The parts must not overlap. Count collections only if they can be used within the period.
4. A sale or a loss and its replacement always stand together, also when a reserve was sold ([503] (4)).
5. Print the surplus without support and with support, side by side. The one without support decides the verdict ([505]). What an unknown party paid above the independent price leaves the answer open ([805]).
6. Follow the cash by date: the free cash that was counted at the close, wherever it came from, less every step still to be paid and every debt that is due. Print the lowest amount. What stands above the cash floor then can be paid out once, and the surplus every period. Below the floor the plan needs new money, so the group draws on its capital even with a surplus.
7. Bridge from the result to this amount: timing of collection and payment, one-time flows, historical cost that replacement supersedes, replacement outlays, cash commitments outside the result. Coming from operating cash flow, adjust only for what is still different.
8. Never count a purchase twice, or wear together with its full cash replacement, or an input both in a recipe and in a delivered price. Keep money saved for rare replacements apart from payments out of it.
9. For other cash and for payments due the table gives the least, whatever the issuer states. So it changes nothing whether a bill is paid early, at once or late.

| Part | What counts | What does not |
|---|---|---|
| Repeatable collections | What customers paid for finished work, goods and ships. What insurers paid for losses that the plan makes good | Advances ([302]), contributions and loans. One-time lines ([602]) such as starter payouts, unless the plan replaces what was sold or lost |
| Support | Support ([312]). What a related party paid above the independent price ([403]), or all of it where there is none. What it took off that price on goods for the plan. Goods that others gave for nothing: without support the plan buys them at the place | Contributions ([312]), in money or in goods. The plan buys such goods with and without support |
| Other cash | At least the running costs of the period besides goods, paid or still owed: rent, pay, premiums, permits, tax, interest and fees, also those inside a job or a trip | What the plan has a step for. What a record shows to have ended |
| Replacement | The cost of the plan ([503]) | New stock |
| Payments due | At least the debts that fall due before the horizon or have no date | Debts for running costs of the period and for purchases that are steps of the plan |
| Protected cash | The cash floor less the free cash at the start, never below zero | Money saved for rare replacements |

| Station, four replacements at 14 cr | A week without support | The same week with a Reserve bonus of 5 cr |
|---|---:|---:|
| Repeatable collections | 52 | 52 |
| Other cash needs | 0 | 0 |
| Cash needed for replacement: 4 × 14 | 56 | 56 |
| **Surplus without support** | 52 − 0 − 56 = −4 | 52 − 0 − 56 = −4 |
| Surplus with support | −4 + 0 = −4 | −4 + 5 = +1 |
| Free cash at the close | 100 + 52 = 152 | 152 + 5 = 157 |
| **Lowest cash on the way,** replacement paid before the next guests pay | 152 − 56 = 96 | 157 − 56 = 101 |
| Against the cash floor of 100 | 96 − 100 = −4 | 101 − 100 = +1 |
| Can be paid out once | 0 | 1 |
| Verdict | `draws-on-capital` | `draws-on-capital`. The bonus helps the cash and is no collection |

| The same station in other weeks | Surplus without support, cr | Why |
|---|---|---|
| **Forgotten rent.** Water costs 12 cr. The issuer states no other cash, but the period cost 30 cr of rent | 52 − 30 − 48 = −26 | The books set the least. Paid or still owed, the rent counts once |
| **A reserve is sold.** The station started with 20 water and sold 10 of them for 140 cr. Water costs 14 cr | 52 + 140 − 14 × 14 = −4 | As if the 10 had never been sold. To leave out the 140 cr and still replace the water would give 52 − 14 × 14 = −144 |
| **A patron.** A friend pays the 52 cr. Other guests pay 10 cr for one service. Water costs 12 cr | 4 × 10 − 48 = −8 | 52 − 40 = 12 cr are support. With them it is −8 + 12 = +4 |
| **Free water.** An ally brings the 4 water for nothing, so nothing is missing at the close. Water costs 14 cr | 52 − 4 × 14 = −4 | Without the ally the plan has to buy them. With the gift 52 cr are left. If a friend sells them for 1 cr each, the −4 stay, and with the favor 52 − 4 × 1 = 48 cr are left |
| **The money is spent.** Water costs 12 cr, and the station bought a shuttle for 60 cr | 52 − 48 = +4 | The cash falls to 152 − 60 − 48 = 44 cr. The floor is 100, so 100 − 44 = 56 cr of new money are needed: `draws-on-capital` |
| **A gift is spent.** Water costs 12 cr. An empire gives 60 cr, and the station buys the shuttle with it | 52 − 48 = +4 | The cash falls to 152 + 60 − 60 − 48 = 104 cr and stays above the floor: `self-maintaining`. The gift paid for the shuttle and not for the water |

One trip brings water for the guests and fuel for the rescue ships. It costs 30 cr and serves both.

| One plan, two operations, cr | Guests | Rescue | Both | The group |
|---|---:|---:|---:|---:|
| Repeatable collections | 52 | 30 | 0 | 52 + 30 = 82 |
| Cash needed for replacement | 40 | 20 | 30 | 40 + 20 + 30 = 90 |
| Surplus | 52 − 40 = 12 | 30 − 20 = 10 | −30 | 82 − 90 = −8 |
| Verdict | `self-maintaining` | `self-maintaining` | none | `draws-on-capital` |

### 505 · Test expansion

*Changed in 0.3.*

**Growth is funded when a declared larger service passes every test. It is achieved when later counts show it.**

1. Add the declared step of [501] to the service and to its floors, and test a plan for it as in [503] and [504].
2. Test the added demand, inputs, start-up cost, later upkeep and the ability to restore the larger operation.
3. If only one more cycle is supported, report one funded step and leave lasting growth open.
4. A plan that works proves at least that much. Only a bound on all other plans proves a maximum.
5. For a uniform price, the break-even price is what the collections leave for replacement ÷ units to replace. For an order book, compare the real cost of all units with that amount.
6. Report every limit that binds, even if one alone decides.
7. A plan with missing market data is unknown, unless the known limits already prove a shortage.

In the station example, four units break even at 52 ÷ 4 = **13 cr**. With 8 cr of rent it would be (52 − 8) ÷ 4 = 11 cr. Funding a fifth unit from the same receipts needs 52 ÷ 5 = **10.40 cr** or less, plus delivery of all five.

| Result | Code | Required evidence |
|---|---|---|
| Unknown | `unknown` | A missing or stale cost, right, count, deadline or capacity could change the verdict, or the plan fails and another could work. Show it, with bounds |
| Physically short | `physically-short` | All known sources together cannot keep a floor in time, whatever the cash. Name item, place, shortage and deadline |
| Draws on capital | `draws-on-capital` | The floors hold, but only with opening cash or stock, support or new financing. Print the gap |
| Self-maintaining | `self-maintaining` | Repeatable operations restore the baseline on time and keep the cash. A surplus of zero is enough. Print it |
| Growth funded | `growth-funded` | A named larger service passes both tests for the horizon. Print the tightest limit and what is left |
| Growth achieved | `growth-achieved` | Later independent counts show the larger service delivered, with floors and capacity kept |

#### Two cases that defeat a cash-only test

| | A mine that makes its own fuel | A public rescue service |
|---|---|---|
| Situation | The refinery needs two batches before it stops. Feedstock is there. The only pilot can bring one in time | It gets 100 cr of support again and again, earns nothing and spends 90 cr to be ready again |
| Cash alone says | Fine: a second batch is in the forecast | Fine: 100 − 90 = 10 cr are left |
| This standard says | `physically-short` by one batch. A forecast is no supply | `draws-on-capital`: 0 − 90 = −90 cr without support |
| What helps | A second hauler, or a separate seller with a delivery plan | It meets its mandate if assets, crew and timing pass. Whether the 10 cr may pay for growth depends on the terms of the support |

### 506 · What the replacements use up

*New in 0.3.*

**Plan for the whole chain, not for its last step.**

1. The net output of a run is what it makes less what it uses of the same good.
2. The number of runs is the smallest whole number whose net output covers the need, plus everything the chain itself uses, such as fuel for the delivery.
3. If a longer chain uses more, repeat the sum until nothing changes.
4. If one run gives no net output, or the sum never settles, the plan fails ([503]).
5. The first run needs its own inputs on hand. Name any that are missing.

| Fuel for Aurora: 40 units needed | Wrong: count the output only | Right: count the chain |
|---|---:|---:|
| The tanker burns on the trip | forgotten | 6 |
| One run makes 25 and uses 5 of them | 25 | 25 − 5 = 20 |
| Runs | 40 ÷ 25, so 2 | (40 + 6) ÷ 20, so 3 |
| Made, less own use | 2 × 20 = 40 | 3 × 20 = 60 |
| Delivered after the trip | 40 − 6 = 34 | 60 − 6 = 54 |
| Against the need | 34 − 40 = −6 | 54 − 40 = 14 |

### 507 · Exposure to one raid

*New in 0.3.*

**For each place: what would it cost to replace everything there, and could the group pay?**

1. Add the cost to replace the stock, facilities and ships at one place. A ship on its way is a place of its own, with its cargo. Without an independent price, use the carrying amount and say so. Name what has neither.
2. Take off insurance that is in force, unless a related or unknown party promised it. Then take off free cash held elsewhere.
3. Print the place with the largest rest, and the share of all assets that stands there.
4. This is not a forecast. It says what one bad day costs, not how likely it is.
5. Say how many pilots may take money or goods out of what the group shares, and the most that one of them could take. Without a list of these rights it is every pilot inside.

| Aurora | cr |
|---|---:|
| Stock, facilities, docked ships: 120 + 800 + 160 | 1,080 |
| Insured | −100 |
| Uninsured: 1,080 − 100 | 980 |
| Free cash elsewhere | −152 |
| Could not be replaced: 980 − 152 | 828 |

> **Example, on the way.** A hauler of 160 cr flies with goods of 900 cr. That is 160 + 900 = 1,060 cr in one place, nearly as much as all of Aurora.

> **Example, an open till.** Three pilots may withdraw from the treasury and from the store at Aurora. Each of them could leave with 152 cr and with goods of 120 cr: 152 + 120 = 272 cr.

### 508 · How long it lasts

*New in 0.3.*

**With no new supply, which stock runs out first, and when?**

1. Full cycles left = usable stock ÷ use per cycle, rounded down.
2. Use the higher of scheduled and observed use, each as units ÷ cycles. A period has as many cycles as its length ÷ the length of a cycle. Never round the use, only the answer.
3. The smallest number decides. Name its item and place.
4. A stock without a fresh count ([206]) or without a known use is unknown. It is never "enough".
5. Spare = usable stock + deliveries that are agreed before the deadline of [501] − use until then, rounded up − floor. Below zero, that much is short. What is spare can be sold. What is short must be bought, made or fetched.
6. Cash runs out too. The gap that comes back each period is the cost of the plan and the other cash, less the repeatable collections ([504]). Periods paid for = 1 + lowest cash on the way ÷ that gap, rounded down. If the lowest cash is below zero, it is none. Where no gap comes back, cash does not run out this way. Print it without and with support.

| Aurora | Usable | Use per cycle | Full cycles left |
|---|---:|---:|---:|
| Water | 6 | 4 | 1 |
| Fuel | 90 | 20 | 4 |
| Oxygen | not counted | 5 | unknown |

Water runs out first, as far as anybody knows. Oxygen must be counted.

> **Example, a slow use.** One filter lasts 10 cycles. 6 filters last 6 × 10 ÷ 1 = 60 cycles. With the use rounded up to one a cycle they would seem to last 6 ÷ 1 = 6.

> **Example, the money.** With water at 14 cr the station lacks 56 − 52 = 4 cr each period, and its cash falls to 96 cr before the guests pay. It can pay for 1 + 96 ÷ 4 = 25 periods. To divide the 152 cr of the close by 4 would say 38, but the water has to be paid before the guests come.

| Aurora, until the next run | Usable | Agreed | Use until then | Floor | Spare |
|---|---:|---:|---:|---:|---|
| Water | 6 | 0 | 0 | 10 | 6 − 10 = −4: 4 are short |
| Fuel | 90 | 0 | 20 | 40 | 90 − 20 − 40 = 30 |
| Oxygen | not counted | 0 | 5 | 10 | unknown |

The 4 water are what the plan of [503] buys.

## 600 · What to publish

*Changed in 0.3.*

**Six statements say what happened. The seventh says where everything went and what came of it.**

```mermaid
flowchart LR
  J["Journal"] --> B["602 Performance"]
  J --> C["603 Cash flows"]
  J --> F["607 Destinations<br/>and outcomes"]
  J --> E["605 Replacement<br/>and growth"]
  J --> N["606 Notes"]
  B -- result --> D["604 Net assets"]
  D -- closing --> A["601 Position"]
  C -- closing cash --> A
  F -- what is still held --> A
```

1. State once: entity, scope, epoch and game version ([207]), period, both cutoffs ([202]), rule version, profile and departures ([801]), policy, reporting unit, status ([801]) and comparatives.
2. Print every line that is not zero in this period or in the one before, and mark schedules that do not apply.
3. Use the same identifiers in every report.
4. A report may be one page with detail behind it.

### 601 · Financial position

*Changed in 0.3.*

**What the group owns and owes at one moment.**

1. Show free and restricted money, claims less allowances, supplies, sale stock, work in progress, ships and facilities, rights, debts, and what belongs to outsiders, each in full ([104]). Only credits are cash. A thing that can be exchanged for credits, such as a trade authenticator, is stock.
2. Show on lines of their own: goods with others or out of reach ([102]), assets under construction, unexplained amounts.
3. For stock, print the number of unpriced units beside the cost.

### 602 · Performance

*Changed in 0.3.*

**What the group earned and used, split into what repeats and what does not.**

1. Show revenue from outside, support ([301], [312]), cost of sales, operating costs by kind, write-downs, losses with their cause ([309]), recoveries, finance costs, tax and the net result.
2. Show dealings with related and unknown parties on rows of their own below each line ([317]).
3. A line repeats if at least two of the three periods before ([806] (6)) had an amount on it, each at least a tenth of this period's. Otherwise it is one-time.
4. Without three earlier periods, use the default of the chart ([Annex B](#annex-b--the-standard-chart)) and say so.
5. The same test holds for good news and bad news. Losses every week are a repeating cost. Support every week is repeating support, and still not a sale. Costs whose lines do not repeat are also added up, for this period and for the three before, and tested together. If they repeat together, none of them is one-time.
6. Say how much of the revenue the game itself paid, and how much came from players ([105]).
7. Print three answers: did the period add to net assets, would it without the one-time lines, would it without the deals with related parties? The first table says what the third one leaves out.
8. Every line can be cut by place, pilot, item, party or purpose ([108]). Each cut has the same total and a row for what names none. Where the policy puts a name under another one, such as a pilot under a wing or a station under a system, the rows are added up there too, as it stood at the time of each entry. A mine or a pilot who only passes goods on at cost shows no result: the result stands where the goods were sold or used up.
9. A cut shows where a result stands, not what caused it. Water that paying guests drank is a cost of the item water, and their payment names no item. Whether work pays is judged by purpose ([607]).
10. Beside each place and each purpose print what it ties up on average: all that the group had there, or that stood with the purpose ([607] (5)), at its carrying amount, each amount for as long as it did, ÷ the length of the period. The result ÷ that amount shows where a credit earns most.

| Without the deals with related parties | Counts |
|---|---|
| A sale to such a party | Nothing, and its cost leaves with it. What that cost is above the independent bid ([403]) stays as a loss |
| Units of it that nobody else bids for | Nothing. They leave with all of their cost |
| What such a party sold to the group or brought in below the independent price | That price, once the thing is used, lost or sold to others. If nobody else offers it, the third answer is open |

| Line | Three periods before | This period | A tenth | Label |
|---|---|---:|---:|---|
| Ships lost | 40, 0, 35 | 55 | 5.50 | Repeats: 2 of 3 |
| Insurance received | 0, 0, 30 | 25 | 2.50 | One-time: 1 of 3 |
| Support | 0.01, 0.01, 0 | 100 | 10 | One-time: 0 of 3 |
| A raid, a fine, missing goods, and now a write-off | 50, 50, 50 | 50 | 5 | Repeat together: 3 of 3 |

> **Example.** The result is 12 cr. Without a one-time grant of 5 cr it is 12 − 5 = 7 cr. Without the sale to a friend, 20 cr for goods that cost 6 cr, it is 12 − 20 + 6 = −2 cr. The three answers are yes, yes, no. They are the same if there was no such sale, but a friend asked 3 cr for fuel that Vega sells for 17 cr: 12 + 3 − 17 = −2 cr.

> **Example, old stock for a friend.** 10 plates cost 80 cr, and bids would bring 10 cr for them. A friend pays 80 cr. The sale brings 80 − 80 = 0 cr. The third answer takes it out, but the 80 − 10 = 70 cr that the plates had lost stay a loss. If others bid 1 cr each for only 4 of them, 4 × 8 − 4 × 1 = 28 cr stay. If nobody else bids, nothing stays.

> **Example, from friend to friend.** A friend sells Lantern 10 water for 10 cr, and another friend pays 80 cr for them: 80 − 10 = +70 cr. Without both deals there was no water, and the third answer is 0. If Vega buys them for 50 cr, the third answer counts the 60 cr that others ask: 50 − 60 = −10 cr.

| The week of [607], cut by place | Came back, cr | Used, cr | Result, cr |
|---|---:|---:|---:|
| Aurora | 60 | 42 + 11 = 53 | 60 − 53 = 7 |
| Borealis | 0 | 35 | −35 |
| Quarry | 0 | 20 | −20 |
| No place recorded | 5 | 0 | 5 |
| Together | 65 | 108 | 65 − 108 = −43 |

Aurora and Borealis lie in one system, and its row shows 7 − 35 = −28 cr.

| Another week | Result, cr | Ties up on average, cr | For 100 cr |
|---|---:|---:|---:|
| Aurora | 40 | 2,000 | 40 × 100 ÷ 2,000 = 2 |
| Borealis | 15 | 300 | 15 × 100 ÷ 300 = 5 |

Aurora earns more. A credit at Borealis earns more: there the 300 cr are earned once in 300 ÷ 15 = 20 such weeks, at Aurora the 2,000 cr in 2,000 ÷ 40 = 50.

> **Example, an empty shelf.** Crates for 1,000 cr lie at Borealis for 9 of 10 days. On the last day they are sold, 18 cr above their cost. At the end nothing is tied up there. On average it was 1,000 × 9 ÷ 10 = 900 cr, and 100 cr brought 18 × 100 ÷ 900 = 2 cr.

> **Example, a hauler without a home.** `trade-loop` bought a hauler for 160 cr and has 40 cr of goods on board all week. It flies between four stations and earns 20 cr. `guest-water` ties up 90 cr of water and earns 18 cr. For 100 cr that is 20 × 100 ÷ (160 + 40) = 10 cr and 18 × 100 ÷ 90 = 20 cr. By place the hauler would stand now here, now there, and nobody would see it.

### 603 · Cash flows

*As in 0.2.*

**Where cash came from and where it went, by what stood on the other side of each move.**

1. Group the flows into operating, investing, financing and unexplained. The code of the other cell decides ([Annex B](#annex-b--the-standard-chart)).
2. Reconcile restricted money apart from free money.
3. Moves between own pockets are not flows of the group.

### 604 · Changes in net assets

*Changed in 0.3.*

**Opening to closing, with nothing in between left out.**

| Station of the first section, with a late fuel receipt of 3 cr and 2 cr missing | cr |
|---|---:|
| Opening | 200 |
| Contributions | 0 |
| Distributions | 0 |
| Result of this period | 12 |
| Corrections of earlier periods ([204]) | −3 |
| Unexplained, found less missing ([203]) | −2 |
| Closing: 200 + 12 − 3 − 2 | 207 |

### 605 · Replacement and growth

*Changed in 0.3.*

**Section 500 for the group, and for each operation with a baseline of its own.**

| Print | Rule |
|---|---|
| The verdict for each operation and for the group, and every limit that binds | [500], [505] |
| The baseline and the date it was set | [501] |
| Dated quantities against a count | [502] |
| The plan step by step, and the step that fails if one does. What came of the last plan | [503] |
| Offers and stock that found no match | [401] |
| What the first run still lacks | [506] |
| Surplus without and with support, lowest cash on the way | [504] |
| What one raid would cost, place by place, and what one pilot could take | [507] |
| Full cycles left, and what is spare or short, item by item. For how many periods the cash lasts | [508] |
| The two lowest prices of what is for sale | [404] |

### 606 · Notes and exceptions

*Changed in 0.3.*

**What a reader must know to trust the numbers, as lists.**

| About | What to list | Rule |
|---|---|---|
| Boundary | Who is inside, who is left out, what each member put in, took out, holds and is owed | [101], [1009] |
| Choices | Policy, limits, cost pools, changes of a rule or a choice | [303], [318], [803] |
| Purposes | Baseline and goals with the date they were set, what was moved to another purpose, share of costs with a purpose, share of sales with a known party | [108], [501], [1001], [1002] |
| Gaps | Unexplained lines, what nobody counted, unpriced goods, stock and things for use whose price was not tested | [203], [303], [306], [805] |
| Evidence | Whose log was read and since when, records that stand in no entry or say something else, uncertain results, conflicts, entries without time, edge items, circles in one tick, stale counts and prices | [201], [202], [205], [206] |
| Judgment | Estimates and assertions by line, each independent price that was used, every place where a rule says "say so" | [106], [403], [803] |
| Friends | Related and unknown parties, what their prices gave the group and cost it, round trips, parties that both bought and sold, goods with others | [102], [317] |
| Open items | Jobs, orders, shipments, claims, loans with their collateral, escrow, by age and due date | [302], [308], [310], [318] |
| Exposure | Promises, guarantees, packages in custody and the most they could cost. Deposits beside free cash. Each party, place, right or treaty behind at least a tenth of sales, claims, debts or assets. How many pilots could empty the treasury | [310], [313], [316], [507] |
| Equipment | Ships and facilities without wear: age, repair bill, losses of their kind. Upkeep that was needed and not delivered | [307], [314] |
| Tax and penalties | Bridge from book result to taxable result. Fines that nobody collected | [311], [315] |
| Free help | What friends and allies gave, in its own unit | [312] |
| Calendar | Since when the books run. Corrections since the last report and which of them had been seen before it, events after the close, late entries, lowest cash and stock in the period | [204], [207], [806] |
| Capital | Holders, terms, issues with their price, all that was ever earned and paid out, what falls due, disputes | [901], [902], [903], [904] |
| Joint work | Authority, commitments, charges, what was delivered and what is missing | [1003], [1005], [1007] |
| Withheld | How much, and behind how many aliases | [608] |

A list with nothing in it says "none", so that a reader can tell empty from forgotten.

### 607 · Destinations and outcomes

*New in 0.3.*

**Everything that was there or came in is either still held or has ended somewhere. For each purpose: what it used, and what came of it.**

1. For credits, for each item, for pilot time and for operator cost: opening + everything that came in = everything that ended + what is held. A new debt counts as coming in.
2. Every amount ends exactly once, in one of the ends below. Unexplained is an end of its own. It is never spread over the others. Hours end in their activity ([108]), operator cost in its purpose.

```mermaid
flowchart LR
  O["At the start 300"] --> T(("365"))
  R["Sales 60"] --> T
  S["Support 5"] --> T
  T --> H["Still held 257"]
  T --> A["Sold 40"]
  T --> B["Used 57"]
  T --> C["Lost 11"]
```

300 + 60 + 5 = 365. Ended: 40 + 57 + 11 = 108. Held: 365 − 108 = 257.

| End | What it holds | Credits | Goods |
|---|---|---|---|
| `held` | What the group still controls | Every asset | Every state of `held:` |
| `sold` | Given to a customer | Cost of sales | Sold |
| `used` | Used up to do something | Fuel, supplies, upkeep, labor, fees, freight, insurance, depreciation, other costs | Used |
| `made-into` | Turned into a product or a facility | None. The cost goes on with the product | Made into something else |
| `wasted` | Used up for nothing | Idle capacity, waste | None. Counted as lost |
| `given` | Given away | Aid given | Given |
| `lost` | Destroyed, taken or no longer worth it | Casualties, impairment, uncollectible | Lost |
| `taxed` | Went to an authority | Tax, penalties | None |
| `paid-out` | Went to owners and lenders | Distributions, finance cost | None. Counted as given |
| `settled` | Gave back what was owed | Debts paid or worked off | Goods of others, given back |
| `unexplained` | Nobody knows | Unexplained amounts, shrinkage | Missing |

3. Follow a mixed pool in proportion. When goods or costs of several origins lie in one pool, every withdrawal takes its share of each origin, in the order in which they came in ([103.2](#1032--rounding)). What goes back where it came from takes its own origin first. Hours and tokens travel beside the cost, as this table says.

| Hours and tokens that name | Go into |
|---|---|
| A job or a trip | What it gave, in the same shares as its cost |
| Only a purpose that is to `make`, `move` or `build` | All that it made, built or brought to another place in the period, by cost, or by units where nothing has a cost |
| Any other purpose | Nothing. They stay with it |

4. Free cash is one pool. Never say that a certain sale paid for a certain purchase.
5. Every amount belongs to one purpose, or to none. This table says to which.

| What happened | It belongs to |
|---|---|
| A purpose used something | That purpose ([108]) |
| Goods of one purpose went into the work of another | The other one, and their cost goes with them |
| Something ended as `lost` or `wasted`, and the entry names no purpose | The purpose that it came from: goods to those that bought or made them, by origin (3), a lot to the one that began or bought it |
| Something ended as `lost` or `wasted`, and the entry names another purpose | That one. Sentence 10 tests the one that it came from |
| Something is still held | The same purpose as if it were lost. Free cash belongs to none (4) |
| Something came back for a loss ([309]) | The same purpose as the loss |
| Several purposes share a cost | Each has its part, by a published rule ([1004]) |
| Anything else that names no purpose | None. It stands under "no purpose" |

Interest counts as a sale here. So does what somebody outside paid for a ship, a facility or a right, and a gain on something that went to and fro ([317] (6)). Support, grants, what came back for a loss and debts that somebody gave up do not.

If a purpose sold nothing, has no goal of its own and all its cost went on with its goods, its verdict is `feeds`: judge the purposes it fed. If it has fed nobody, the tree goes on.

| Its goods | Has it fed somebody? |
|---|---|
| Were used, sold, given away, built in or put into a job that runs, for another purpose or for none | Yes |
| Were brought to another place by the purpose itself | Yes. Its work ends there |
| Lie on a shelf, are only set aside ([302]) or on their way, or came back ([317] (6)) | No |

6. For each purpose print what it used, what came back in credits, results against goals in their own unit, its own hours ([304]) and those behind what it sold, used and lost, tokens ([103]), what is still open, what was lost, what it ties up ([602] (10)), and the verdict. Beside what it used stands its share of costs that one entry divides between it and others, such as rent ([305] (3), [1004] (3)). When the work stops, that share stays, unless the common cost falls with it. Every report that names the verdict of a purpose gives this one.

```mermaid
%%{init: {"flowchart": {"rankSpacing": 28, "nodeSpacing": 24}}}%%
flowchart TD
  P(["One purpose with<br/>all that is below it"]) --> A{{"Could a gap change<br/>the answer below? 805"}}
  A -- yes --> U["unknown"]
  A -- no --> Q{{"Did anything happen<br/>for it in the period?"}}
  Q -- no --> I["quiet"]
  Q -- yes --> Z{{"No sale, no goal, and all its<br/>cost went on with its goods?"}}
  Z -- yes ---> F["feeds"]
  Z -- no --> C{{"Is its aim<br/>to earn?"}}
  C -- yes --> D{{"Did it sell, and did at least<br/>as much come back as it used?"}}
  C -- no --> G{{"Goals set before the work:<br/>reached in their own unit?"}}
  D -- yes --> Y["pays"]
  D -- no --> B{{"Still running, and can what<br/>it holds close the gap?"}}
  G -- no --> B
  G -- yes --> S["serves"]
  G -- "no goal" --> W["unknown"]
  B -- yes --> N["unfinished"]
  B -- no --> E{{"Did it use anything,<br/>credits or hours?"}}
  E -- yes --> K["costs"]
  E -- no --> J["quiet"]
```

| Purpose | Aim | Used, cr | Came back | Hours | Verdict |
|---|---|---:|---|---:|---|
| `guest-water` | earn | 40 + 2 = 42 | 60 cr, 4 of 4 guests | 2 | pays: 60 − 42 = +18 |
| `borealis-run` | move | 35 | 20 of 20 crates, 35 ÷ 20 = 1.75 cr each | 5 | serves |
| `quarry-watch` | defend | 20 | 3 of 7 days of watch | 12 | costs |
| No purpose recorded | n/a | 11 | 5 cr of support | 0 | unknown |
| Together | | 42 + 35 + 20 + 11 = 108 | 60 + 5 = 65 cr | 19 | |

The 20 crates belong to an ally, so the cost of their trip does not go on with goods of the group ([308] (2)). The 11 cr are ore that decayed. It was there when the books began, so it came from no purpose.

7. An order or project that misses its aim while it still runs ([1001] (8)) is `unfinished` only if what it holds could close the gap. It holds the cost of everything in its open lots: jobs, trips, shipments, assets under construction and goods set aside for it. For `earn` the test is the margin made so far. With nothing sold yet it is enough that it holds something or has used no credits. For any other aim it is `unfinished` as long as it runs.
8. An order or a project begins with its first entry, or with its approval ([1001]) if that came first. It is judged by all it used, brought back and reached since then, with its hours and its gaps. Print these sums beside those of the period. An initiative or a standing service is judged for the period alone, against the goal of that period, and is never `unfinished`. A purpose that missed its aim and used neither credits nor hours is `quiet`, if no gap could change that. One that used only hours is not.
9. An aim other than `earn` needs a goal above zero, set before the work. Without one, print the results and answer `unknown`. A result that nobody can show is a gap ([805]). What is undone within the idle limit ([318]) is no result: crates that go back, plates that are taken apart again, guests who get their money back.
10. A margin is "at most" when it rests on something in the next table. Work it out again as the table says. If the purpose then no longer pays, the verdict is `unknown`.

| The margin rests on | Work it out again with | No such price |
|---|---|---|
| Unpriced goods | The independent ask of what came in without a price ([805]) | The cost has no limit |
| A sale to a related or unknown party above the independent price ([403]) | The independent bid | The sale brings nothing |
| Goods that a related party sold or brought in below the independent price, whether sold, used or lost | The independent ask when they came | The cost has no limit |
| A gain on goods that went to and fro with a related or unknown party ([317] (6)) | The price of the first of the two deals | There is no gain |
| Losses of its own goods and lots that stand under another purpose (5) | These losses too | The cost has no limit |

Fourteen ways in which a purpose looks better or worse than it is:

| Case | It looks like | It is | Verdict |
|---|---|---|---|
| The rest may cover it | −15 cr so far | The rest brings 20 cr | `unfinished` |
| An order over two weeks | +30 cr in the second week | −10 cr since it began | `costs` |
| A friend's price | +20 cr | −5 cr at Vega's price | `unknown` |
| A friend's favor | +40 cr | −10 cr at Vega's price | `unknown` |
| A friend's round trip | +20 cr | −20 cr without the friend | `unknown` |
| One partner for both deals | It sold nothing | +35 cr from Vega | `pays` |
| To and fro | 3 × 10 crates brought | 10 crates have arrived | 20 are missing |
| Bought too dear | +10 cr | −50 cr with what was written off | `costs` |
| A forgotten purpose | +20 cr | −5 cr with the fuel | `unknown` |
| The way out | +20 cr | −5 cr with the fuel | `unknown` |
| A patron | +5 cr | −10 cr without the patron | `pays`, and a leak |
| Ore that others want | +200 cr | −280 cr beside a sale of the ore | `pays`, and a leak |
| A share of the rent | −10 cr | +15 cr for a group that pays the rent anyway | `costs`, and closing it saves nothing |
| Hours in goods | 40 cr an hour | 10 cr an hour | Better work? |

<details><summary><b>The sums of these cases</b></summary>

> **Example, the rest may cover it.** An order still runs. It sold goods that cost 20 cr for 30 cr, burned 25 cr of fuel and holds goods that cost 40 cr. So far 30 − 20 − 25 = −15 cr. At the same margin the rest brings 40 × (30 − 20) ÷ 20 = 20 cr. That covers the 15, so it is `unfinished`. With 20 cr of goods left it would bring 20 × (30 − 20) ÷ 20 = 10 cr, and the verdict is `costs`.

> **Example, an order over two weeks.** In the first week an order buys 10 crates for 100 cr and pays 40 cr for a search that finds no buyer. In the second it sells the crates for 130 cr. The second week alone shows 130 − 100 = +30 cr. All of it is 130 − 100 − 40 = −10 cr, and the verdict is `costs`. Another order has to bring 300 plates. It brings 200 in the first week and 100 in the second: 200 + 100 = 300, so it `serves`.

> **Example, a friend's price.** Water that cost 40 cr goes to a friend for 60 cr. Vega bids 35 cr for it. 60 − 40 = +20 cr is "at most", because at Vega's price it is 35 − 40 = −5 cr. The verdict is `unknown`. If Vega had bid 45 cr, 45 − 40 = +5 cr would still pay.

> **Example, a friend's favor.** A friend sells Lantern 10 water for 10 cr, and guests pay 50 cr for it. Vega asks 6 cr for each. 50 − 10 = +40 cr is "at most", because at Vega's price it is 50 − 10 × 6 = −10 cr. The verdict is `unknown`. With an ask of 4 cr, 50 − 10 × 4 = +10 cr would still pay. It is the same if the friend gives the water, with a receipt for 10 cr.

> **Example, a friend's round trip.** Vega pays the shop 10 cr for water that cost 30 cr: 10 − 30 = −20 cr. Then a friend buys 10 crates for 100 cr, and sells them back two days later for 60 cr. Nothing was sold, and the 100 − 60 = 40 cr are a gain ([317] (6)). −20 + 40 = +20 cr is "at most", because the friend set both prices. With the same price both times nothing is gained, and the shop stands at −20 cr. The verdict is `unknown`.

> **Example, one partner for both deals.** The shop buys 10 plates from Vega for 80 cr. Two days later Vega pays 120 cr for them at the same station. By [317] (6) nothing was bought or sold, and 120 − 80 = 40 cr are a gain. With 5 cr of upkeep the shop has 40 − 5 = +35 cr. The gain came from outside and counts as a sale, so the shop `pays`. If Vega were a friend, at worst nothing was gained: 0 − 5 = −5 cr, and the verdict would be `unknown`.

> **Example, to and fro.** An order has to bring 30 crates to Borealis. It takes the same 10 crates there three times and back twice. 3 × 10 − 2 × 10 = 10 crates have arrived, and 30 − 10 = 20 are missing.

> **Example, bought too dear.** An order buys 10 crates for 100 cr. At the close bids would bring 40 cr, so 100 − 40 = 60 cr are written off, and that entry names no purpose. A week later the order sells the crates for 50 cr. That looks like 50 − 40 = +10 cr. The 60 cr came from the order too. With them it is 50 − 40 − 60 = −50 cr, and the verdict is `costs`. If the entry names the watch, the 60 cr stand there. The +10 cr of the order are "at most", and its verdict is `unknown`.

> **Example, a forgotten purpose.** Guests pay the shop 60 cr for water that cost 40 cr. `pilot-1`, who runs the shop, burns fuel for 25 cr and names no purpose. At best the shop made 60 − 40 = +20 cr. At worst the fuel was for the shop, and it is 60 − 40 − 25 = −5 cr. The verdict is `unknown` ([805]). Fuel of a pilot who did nothing for the shop leaves it at `pays`, unless the shop had bought that fuel. If the entry leaves the pilot out too, the ship that the fuel came from says who it was ([108]).

> **Example, the way out.** An order is approved on day 1. On day 2 `pilot-1` burns fuel for 25 cr on the way out and names no purpose. On day 3 `pilot-1` buys 10 crates for 40 cr for the order, and sells them for 60 cr. The books show 60 − 40 = +20 cr. The order began with its approval, so the fuel may have been for it: 60 − 40 − 25 = −5 cr. The verdict is `unknown`.

> **Example, a patron.** Guests pay a shop 30 cr for water that cost 40 cr, and a patron adds 15 cr. 30 + 15 − 40 = +5 cr, so the shop `pays`. Without the patron it is 30 − 40 = −10 cr, so it stands among the leaks as one that looks good. An insurance payment for something that the shop never lost would look the same. If no guest pays anything, the patron alone does not make it pay: the shop is `quiet`, or `costs` once it has used something.

> **Example, ore that others want.** The refinery makes 4 plates from 40 ore that cost 320 cr, for a fee of 80 cr. The plates sell for 600 cr: 600 − 320 − 80 = +200 cr, so it `pays`. That day Vega bid 20 cr for each ore. Sold as it was, it would have brought 40 × 20 = 800 cr. Beside that the plates made 600 − 800 − 80 = −280 cr, so the refinery stands among the leaks as one that looks good. If Kestrel sells such plates for 180 cr each, they were dear to make as well: 800 + 80 − 4 × 180 = 160 cr. With a bid of 12 cr nothing leaks: 600 − 40 × 12 − 80 = +40 cr.

> **Example, a share of the rent.** Guests pay the shop 60 cr for water that cost 45 cr. The station costs 100 cr of rent, and the shop carries 25 of them: 60 − 45 − 25 = −10 cr, so it `costs`. Beside that stand the 25 cr. If the shop closes, the rent stays, and the group lacks 60 − 45 = 15 cr.

> **Example, hours in goods.** The mine works 4 hours, and the refinery 2 hours to turn all the ore into 10 plates. The shop needs 1 hour to sell 5 of them, 40 cr above their cost. Behind the sale stand (4 + 2) × 5 ÷ 10 + 1 = 4 hours, so an hour brings 40 ÷ 4 = 10 cr. With the hour of the shop alone it would look like 40 cr.

</details>

11. List the leaks below with amount and entries. For a purpose take the sums of sentence 8. A leak is a question to the leader, never an instruction ([802]). Leaks below the limit of [805] may stand in one row, with their number and sum. A program may split a row into finer kinds. It leaves none out.

| Leak | Found when | Question |
|---|---|---|
| Loss or waste | Something ended as `lost` or `wasted` | What happened? Can any of it come back? |
| Unexplained | A line of [203] is open | Which receipt or count explains it? |
| No purpose | Costs or hours name none ([108]) | What was it for? |
| No result | A purpose with the verdict `costs` missed its goal, or nobody can show what came of what it used | What came of it? Who can show it? |
| Uses more than it brings | An `earn` purpose has the verdict `costs` | Is it the route, the price, the input or its share of a common cost? |
| Looks good | A purpose would pay, and no longer does once its margin is worked out again (sentences 10 and 12), or once support, grants ([312]) and recoveries above its own losses ([309]) are taken off | What would the margin be at an independent price, or without help? Would the goods have brought more as they were? |
| Dear to make or fetch | Goods that were made at a place, or brought there, cost more than the lowest independent ask at that place ([403]) | What does it give that buying does not? |
| Against each other | Members bought an item at a place for more than other members sold it there ([317]) | Do they know of each other? |
| Idle pilots | A quarter or more of the recorded hours online are idle ([108]) | What are they waiting for? |
| Stock that never moves | None of it left since the middle of the period, nor for half the limit of [318], and it is more than "for use" covers ([306] (1)) | Who is it for? |
| Ships that never fly | No trip, job or hour of work names the ship or machine since the middle of the period, nor for half the limit of [318], and it stayed where it was. If nothing names any of its kind, say only that | Who needs it? What would it bring? |
| Waits too long | A job, claim, shipment or debt is past its due date. A claim that is only noted counts too, such as one against an insurer ([309]). Without a date: it is open longer than every one of its kind that ended in the period. If fewer than three ended: longer than half its limit ([318]) | What does it still need? |
| Too little per hour | An `earn` purpose brought less than the policy asks for each of its hours, those behind its goods included (sentence 6) | Is there better work for these pilots? |
| Past its authority | Spending above the ceiling, after the end or before the approval, or a payment to the officer who answers for it ([1003]) | Who agreed? |

12. Goods can be worth more than they cost. For "Looks good" and "Dear to make or fetch", each unit that is used, goes into a job or is carried to another place counts at the independent bid that it would have got where it was ([403]), less fee and tax ([306] (2)), if that is more than it stands at. That goes on with what becomes of it. The books and the verdict stay as they are.
13. What a purpose is said to have prevented is no result, because nobody can show it ([707]). Beside a purpose that is to `defend` print instead what was lost at its places ([309]) in the period and in as many days before, its hours in both, and what one raid there could cost ([507]). Its places are those that its hours and entries name. If they name none, take the whole group.

| `quarry-watch` | The week before | This week |
|---|---:|---:|
| Hours on watch | 0 | 12 |
| Used, cr | 0 | 20 |
| Lost to raiders at Quarry, cr | 64 | 9 |
| What one raid there could cost, cr | 85 | 90 |

64 − 9 = 55 cr less were lost, for 20 cr and 12 hours. Perhaps nobody came. The verdict stays `costs`, because the goal was 7 days of watch.

| A leader asks | Look at |
|---|---|
| Where did every credit, unit, hour and token go? | The ends, sentence 2 |
| What came of it? | The purposes, sentence 6 |
| Which station, pilot or good brings it in, and which uses it up? | [602] (8) |
| Who pays us, who gets our money, and what did the pilots do whom we pay? | [602] (8) by party, [1009] |
| Where does a credit earn most? After how long has it earned itself? | [602] (10) |
| Would our goods have brought more as they were? | The leaks, sentence 12 |
| Whose work pays? | The purposes, each with the officer who answers for it ([1001]) |
| What do we save if we stop it? | What it used, less its share of divided costs, sentence 6 |
| Does our watch help? | What was lost there before and with it, sentence 13 |
| What became of the fuel we bought on day 2? | Its origin, sentence 3 |
| Where does it leak? | The leaks, sentence 11 |
| Why is this month different? | [402] |
| Who is idle, and what never moves? | [108] (4), [318] |
| Can we do it again? Can we do more? | [605] |
| How much can we pay out? | [504] (6) |
| What would hurt most? How long do we last? | [507], [508] |
| Did the last plan come true? | [503] (11) |
| What can we sell, what must we get, and at which price? | [508] (5), [404] |
| Do the books say what the game wrote down, and all of it? | [201] (9) |
| What do we not know? | [203], [303], [805] |
| Which of it should we find out first? | [805] (12) |
| Who puts in and who takes out? | [1009] |
| What can an outsider check? | [1106] |

| Needs | Gives | If missing |
|---|---|---|
| Moves with purposes, goals set before the work, results, prices ([403]) | Ends, purposes, leaks | No purpose: "no purpose". No goal where one is needed: `unknown`, with the results. The books begin after the work: the sums run from there, and the report says so. Not priced: "at most". No independent bid: goods count at what they stand at |

### 608 · What may be withheld

*New in 0.3.*

**Hide names and places if you must. Never hide how much, and never hide that you hide.**

| May be replaced or folded together | Must always be printed |
|---|---|
| Names of pilots, sites, routes, parties, lots | Entity, period, both cutoffs, status |
| Detail rows, folded into one row "withheld" with its amount and number | Total of every line |
| Unit costs and suppliers | Who is left out of the boundary, by kind and amount |
| Exact stock at one place, if the total is shown | Unexplained, unpriced, estimated and asserted amounts |
| | Dealings with related and unknown parties, in total |
| | Lowest cash, verdicts and what could change them |

1. One alias stands for one thing in every report of an epoch. The report says how many things stand behind aliases.
2. Shown rows plus the withheld row give the total of the line.
3. The seal ([1107]) covers what is withheld, so it can be opened later to one reader.

> **Example.** Sales are 60 cr. The report shows 45 cr by party and one row "withheld, 2 parties, 15 cr". 45 + 15 = 60.

### 609 · One page for one pilot

*New in 0.3.*

**This is a complete report. It needs the game's log, two counts and a list of promises.**

| `pilot-1`, one day | cr | Where it comes from |
|---|---:|---|
| **Opening:** cash 150, 40 fuel at 2 cr | 150 + 80 = 230 | Count at the start. At 00:00 UTC the log has the wallet ([201] (7)) |
| Sold 15 of 20 ore | 75 | Market receipt |
| Mission reward for delivering the other 5 ore | 30 | Mission receipt |
| Cost of 20 ore: 10 fuel burned on the trip | −20 | Fuel log, 10 × 2 |
| Insurance: 1 of 7 days of a 7 cr policy | −1 | Policy, 7 ÷ 7 |
| **Result:** 75 + 30 − 20 − 1 | 84 | |
| Cash counted 221, expected 150 + 75 + 30 − 25 − 7 = 223 | −2 | Count at the end, unexplained |
| **Closing:** 230 + 84 − 2 | 312 | |
| Made up of cash 221, 40 fuel at 60 + 25 = 85, insurance left 7 − 1 = 6 | 221 + 85 + 6 = 312 | |

| And six lines below it | |
|---|---|
| Ship | The one that every new pilot gets for nothing. It is still there, and it stands at 0 cr |
| Open orders, jobs and promises, goods on the way | None |
| Friends and unknown parties | None. The ore went to a station of the game |
| Runs out first | Fuel: 40 ÷ 10 = 4 more trips |
| Not known | Where 2 cr went. The log was read only from 06:00 UTC on, so it happened before that ([201] (8)) |
| Status | `closed`. The open 2 cr are below the limit of 230 × 1 ÷ 100 = 2.30 cr ([805]) |

The other cash moves of the day were 10 fuel bought for 25 cr and the policy of 7 cr.

## 700 · Special activities

*As in 0.2, now numbered.*

**Apply a row when the activity occurs.** These are proposed treatments, including for private arrangements where available. They do not claim that every business has its own screen in the game.

| Rule | Participant | Additional disclosure or test |
|---|---|---|
| <a id="r701"></a>701 | Merchant or market maker | Gross fills against fees, tied-up cash, owned orders, depth by venue and what could be sold after haulage |
| <a id="r702"></a>702 | Producer or station | Real yield, losses, runs without input, service uptime, maintenance backlog, replacement throughput and duties to tenants |
| <a id="r703"></a>703 | Carrier or passenger line | Freight in custody, payment conditions, penalties, refunds, service supplied and waiting capacity. Fares apart from station receipts |
| <a id="r704"></a>704 | Joint venture or alliance | Either the directly held shares of rights and duties, or the interest in a separate venture. Never both. Contributions and distributions. Dependence on treaties that can be ended |
| <a id="r705"></a>705 | Lender or deposit taker | Assets pledged, age of loans, chance of collection, concentration, and whether withdrawals due can be met under stress. Loans outstanding cannot pay a withdrawal today |
| <a id="r706"></a>706 | Insurer or mutual aid pool | Premiums not yet earned, claims incurred and unpaid, supported estimates of losses not yet reported, common exposure to one raid ([507]). All claims at once against cash within reach. The owner of a station is one too ([310] (7)) |
| <a id="r707"></a>707 | Defense or public authority | Support and its restrictions, readiness, lead time of replacements, assets lost, service coverage. A loss that was prevented is an estimate, never revenue |
| <a id="r708"></a>708 | Agent operator | Orders reconciled to entity totals, idle assigned time, actual and modeled costs apart ([103]), observed gains from automation apart from modeled savings |

## 800 · Comparability and acceptance

### 801 · Closing

*Changed in 0.3.*

**The status of a report follows from checks, not from opinion.**

```mermaid
%%{init: {"flowchart": {"rankSpacing": 28, "nodeSpacing": 24}}}%%
flowchart TD
  R(["Report"]) --> A{{"Do all sums<br/>below hold?"}}
  A -- no --> X["Do not issue it.<br/>Name the sum that fails"]
  A -- yes --> B{{"Is the knowledge<br/>cutoff past?"}}
  B -- no --> P["provisional"]
  B -- yes --> C{{"Is any open item<br/>material? 805"}}
  C -- yes --> P
  C -- no --> D{{"Does it change a<br/>report already issued?"}}
  D -- no --> K["closed"]
  D -- yes --> T["restated"]
```

| Sum that must hold | Station of the first section |
|---|---|
| Assets = debts + net assets | 152 + 60 = 0 + 212 |
| Opening + changes = closing net assets | 200 + 12 = 212 |
| Opening cash + flows = closing cash | 100 + 52 = 152 |
| For each item: opening + in − out = closing | 10 + 0 − 4 = 6 |
| For each line: detail rows = the line | 52 = 52 |
| Own transfers net to zero over all places | 0 = 0 |
| What was there + came in = ended + held ([607]) | 200 + 52 = 40 + 212 |
| Result, worst, best and verdict of a purpose = the same in every other report that names it ([607]) | 12 = 12 |
| The last report as issued = the same period computed again from what was known then ([204]) | No report before it |
| Hours by activity + not recorded = the time inside ([108]) | per pilot |

1. An open item is material if it could change a reasonable decision. [805] says how to compute it.
2. Print the limits next to the figure they affect. Other supported figures stay usable.
3. A material gap blocks any unqualified claim about the figure it touches.
4. Four things are different claims: the sums hold, the evidence is complete, the issuer says it follows this standard, somebody independent checked it. Never let one stand for another.
5. A policy that says two things about one name, such as a party with two kinds, is refused. Name both.
6. A report follows this standard if it follows every rule of its version and of its [profile](#two-ways-to-use-it). Where it departs from one, it names the section, the reason and, if anyone can tell, what the rule would have given. A departure that nobody names means that the report does not follow the standard.
7. What the close itself finds, such as a write-down ([306], [318]), interest ([310]), tax ([311]), a duty that runs with time ([314]) or a time that was sold ([302] (6)), is booked with the time of the end, less what was booked for it before. Until somebody books it, it stands among the open items ([805]).
8. The statement decides the verdict of each purpose. The flow report ([607]) takes it from there, with both ends. If it finds a wider end itself, it shows that one and names the purpose, because one of the two reports is wrong. A flow report without the statement says so, and its verdicts are provisional.

> **Example, a rule left out.** A report shows 60 cr of sales and no row for friends. It has to say: "Departs from [317]. Nobody saved the names. Sales without a name: 20 cr." Then a reader knows that 60 − 20 = 40 cr had a known buyer.

> **Example, found at the close.** The books show a profit of 20 cr. The close finds plates that would bring 12 cr less than they cost. Until that write-down is booked, the profit is 20 cr at best and 20 − 12 = 8 cr at worst. Booked with the time of the end, it is 8 cr.

> **Example, time that passed.** The books show a profit of 20 cr. Four days of a loan have cost 4 cr of interest ([310]), and ten days of a berth have earned 20 cr ([302]). Nobody booked either. Until then the profit is 20 − 4 = 16 cr at worst and 20 + 20 = 40 cr at best. Booked with the time of the end, it is 20 − 4 + 20 = 36 cr.

### 802 · Decision rights

*As in 0.2.*

**A report describes. It does not decide.**

1. A financial report cannot authorize spending or action.
2. A budget, target, internal price or model score cannot create an asset, a settlement or an outside sale.

### 803 · Rule changes

*Changed in 0.3.*

**A rule changes in public, with a date and a worked case that shows why.**

1. For each change publish: topic, scope, when to book, how to measure, how to show, what to disclose, the game version, the transition and a worked counterexample.
2. A change counts from the first period that starts after the group adopts it. Reports already issued stay as they are.
3. The transition of each change is one of three kinds.

| Kind | What to do |
|---|---|
| Forward | Use the new rule for events from the switch on. Old amounts stay |
| Opening | Adjust the opening balances once. Show the effect on a line "change of rules" in net assets. Show the comparison under both rules if the records allow it |
| Shown only | Print something new. No amount changes |

4. A choice that this standard leaves open, such as the scope of cost pools, changes the same way.
5. Specific rules come before general ones. Where a rule is missing, use the closest one and say so, with its effect.
6. Examples, software and local procedures cannot override the published rules.

### 804 · Adoption proposal

*Changed in 0.3.*

**The rules are ready when two separate programs give the same answers.**

1. Invite independent operators from trade, production, freight and public services to review a public draft against cases without real names.
2. Require two independently built sets of books to agree on the required findings, including what is unknown and which assumptions differ.
3. Publish disagreements, adopted text, reasons, numbered cases and transition guidance. Keep the strategy of each organization private.
4. Passing the cases shows compatibility with that version. General acceptance needs real use.

#### Minimum cases for independent implementations

| | Given | Required result |
|---:|---|---|
| 1 | Buy ten service units for 100 cr. Own storage values them at 140 cr | Cash −100, stock +100, earnings 0. The 140 is shown apart |
| 2 | Sell four of ten at 15 cr each, cost 10 each, 2 cr of selling fee | Cash 60 − 2 = +58 if settled, revenue 60, cost of sales 40, fees 2, profit 60 − 40 − 2 = 18, stock left 60 |
| 3 | Two sites each hold ten spare units. One reachable outside bid for ten at 2 cr | At most 10 × 2 = 20 cr across both. Ten units unmatched |
| 4 | The treasury rises 100 cr, then falls 100 cr, without explanation | Net zero. Two open lines, 100 + 100 = 200 cr gross. No sale or repair is guessed |
| 5 | A package is carried by another party | The owner tracks one lot, the carrier tracks custody and exposure. It is owned once |
| 6 | A late receipt changes an earlier entry, then arrives again | The issued view is kept, one correction is added, no cash moves twice |
| 7 | An open job outlives an assignment | It stays restricted, with an accountable officer, until cancelled, finished or handed over in writing |
| 8 | Receipts 52 cr, four units used at 10 cr, replacement at 14 cr each | Earnings 52 − 40 = +12 cr, surplus 52 − 56 = −4 cr. A new quote alone cannot change earned income |
| 9 | Two forecasts rely on the same hauler, bid or batch | Capacity counts once in the joint plan, or the shortage is named |
| 10 | A tank with a floor has no fresh count ([206], [501]) | Availability is unknown. Never zero use, never full readiness |
| 11 | 5 of 10 units are sold. The pool cost 60 cr and 4 of its units are unpriced | Known cost 60 × 5 ÷ 10 = 30 cr, 2 unpriced units sold, profit "at most" ([303]) |
| 12 | 100 cr appear on day 2. On day 5 a sale of 62 cr from day 2 is proven | 62 cr of sales on day 2, 100 − 62 = 38 cr still open since day 2 ([203]) |
| 13 | In one tick 10 units are bought for 140 cr and 4 are sold from a pool that held 10 for 100 cr | Cost of sales 4 × 240 ÷ 20 = 48 cr ([205]) |
| 14 | A trip that cost 50 cr lands 24 ore and 16 gas, without prices | Ore 30 cr, gas 20 cr ([304]) |
| 15 | A facility costs 60 cr a day for 12 normal runs and does 8 | 40 cr into goods, 20 cr idle ([305]) |
| 16 | A buy order for 4 at 10 cr with 1 % fee fills 2 at 9 cr | 18.18 cr paid, 2.02 cr back, 20.20 cr still set aside ([302]) |
| 17 | A ship at 80 cr and cargo at 30 cr are lost. Insurance pays 60 cr | Loss 80 + 30 = 110 cr and recovery 60 cr, on two lines ([309]) |
| 18 | 10 units that cost 100 cr are sold to a party for 200 cr and bought back for 210 cr within the week, in either order | Sales 0, other cost 210 − 200 = 10 cr, stock 100 cr ([317]) |
| 19 | A job took in 70 cr and has not moved for nine days. Cancelling returns goods of 25 cr | Carry 25 cr, cost 70 − 25 = 45 cr ([318]) |
| 20 | A party that nobody classified buys for 90 cr | Sales 90 cr, party `unknown`, on its own line ([101]) |
| 21 | Purpose is missing on 11 of 108 cr of cost | 97 cr by purpose, 11 cr under "no purpose", 97 + 11 = 108 ([108]) |
| 22 | Collections 52 cr, of which 5 cr are unexplained. Replacement costs 48 cr | The verdict could be −1 or +4, so the 5 cr are material and the report stays provisional ([805]) |

### 805 · Materiality

*New in 0.3.*

**An open item is material if a verdict depends on what it turns out to be.**

1. Everything is booked and shown, whatever its size. Materiality only decides the status of the report ([801]) and which verdicts are blocked.
2. For each open item find the worst and the best value it could have for the group (first table). If several rows fit, take the worst and the best of all of them, never their sum. What was paid, came back or was finished by the knowledge cutoff is open no more ([806] (4)).
3. Recompute every verdict of the report (second table) with the worst value, then with the best. If one verdict differs, the item is material. The verdict counts, not the amount: a purpose that may have sold nothing does not surely pay ([607] (6)). Where a side has no limit, take the answer that holds beyond every number: a cost without a limit turns each "yes" and leaves each "no".
4. Do the same with all open items together, once all at their worst and once all at their best, in the rounds of (11). A thing can be lost only once: together its open items take at most its carrying amount. What the group may owe for it comes on top.
5. Also add up the open items of each statement line, each party and each kind. A sum above the limit in the policy is material, and so is a sum without a limit. A policy without a limit has a limit of zero. What nobody tested does not count here: its cost is certain, and only its worth is open.
6. A sensible limit is 1 % of opening net assets. A higher one is printed with its reason.
7. Unexplained cash and dealings with related or unknown parties are printed at any size.
8. What follows from an open entry is open with it. Work it out again as the third table says: without the entry if at its worst it did not happen, and in each case of (10) if its time is missing. The difference concerns the purpose that used the units or made the deal, whatever purpose the entry names.
9. What an open item loses at its worst belongs to the purpose that the thing came from, like any other loss ([607] (5)). Whoever does not look must not stand better than whoever looks.
10. An entry without a time belongs to another period, or it happened at some moment between the start of what is judged and the moment when it was seen. The worst and the best answer of all these cases are its two ends. The answer changes only where something else does, so the fourth table names the few moments to try.
11. Several open items can do together what none does alone, so (4) goes in rounds, as the second chart and the fifth table show. So up to five open entries are tried in every combination, where one without a time counts as two. Where more of them meet, the report says how many: the rounds can miss a case there, and whoever finds a worse one has shown that the answer is open.
12. Under each open verdict list the items that could change it, alone or with others, each with what would settle it and whom to ask. Take each one at its best and the rest at their worst: the one that lifts the answer most stands first. What can no longer change the verdict needs no search.
13. A program that cannot try all of this names the entries that it left out, and takes an end for them that holds in any case. If it knows none, that side has no limit ((3)). Where two reports differ for that reason, both show the wider end ([801]).
14. Each of these cases is a full set of books, and every count stands in it. What a count misses or finds there, and what nobody counted there, is open too ([203]). So the two ends are the widest of several reports: one with the entry for each moment that it may have had, and one without it. An entry that nobody can show never makes an answer surer than silence.

```mermaid
%%{init: {"flowchart": {"rankSpacing": 28, "nodeSpacing": 24}}}%%
flowchart TD
  I(["One open item,<br/>or all together"]) --> T["The worst and the best<br/>it can turn out to be"]
  T --> F["What follows from it:<br/>costs, counts, undone deals"]
  F --> P["Whose loss<br/>it would be"]
  P --> V["Every verdict again,<br/>at both ends"]
  V --> S{{"The same answer<br/>at both ends?"}}
  S -- yes --> A["The answer stands.<br/>The item is printed"]
  S -- no --> U["The answer is unknown.<br/>The item is material"]
```

```mermaid
flowchart LR
  A(["Every open entry in,<br/>then again with none"]) --> T["Try every item alone<br/>and every two together"]
  T --> U["Turn all that hurt alone,<br/>or the two that<br/>hurt most"]
  U --> W{{"Worse than the<br/>round before?"}}
  W -- yes --> T
  W -- no --> E(["The worst answer<br/>on the way"])
```

| Open item | At its worst | At its best |
|---|---|---|
| Unexplained receipt, or more counted than booked | It must go back | It was a sale |
| Unexplained payment, missing goods, or less counted than booked | It was a cost of this period | It comes back |
| Unpriced units that were used, sold or lost, or are missing | They cost the independent ask of what came in without a price. For a product that is the input, and the known part of its cost stays. Without an ask their cost has no limit | They cost nothing |
| No count, a stale one or one without a record, wherever the thing is ([203] (8)) | Nothing is there | The last count that has a record, and all that came in since, are there |
| Stock, a ship for sale or a job whose price nobody tested ([306]) | Nobody buys it, so it is worth nothing. The result stays | It is worth its cost |
| Unknown party | It is a friend. The third answer of [602] leaves the deal out, and [504] (5) and [607] (10) test what it paid. A low price that it asked opens no answer, a high one is tested below | It is independent |
| Thing still held for use above the independent price ([403]). Credits that an independent party took for it are not in doubt | It is worth that price. Without one, the part of its cost that a related party took, at whatever step, is worth nothing, and so is what anybody brought in. The rest keeps its cost, printed as "price not tested". What the group gave above that was a cost of the period in which the thing came in | It is worth its cost |
| What a related or unknown party owes the group or holds for it, as far as nothing came by the cutoff | It never comes. If it arose in what is judged, it is a loss there: a sale brought nothing, even if the goods are back, and a loan or an advance was a gift | All of it comes |
| What an `independent` party owes for sales and has not paid by the cutoff, if the game does not enforce it and it is more than all that the party has paid for sales by then | It never comes, and these sales brought nothing | All of it comes |
| A customer that the game does not run holds money of the group at the close, or gets some by the cutoff: a loan, an advance, or what the group paid for a right or a share | What it paid since it got that money, and within the idle limit ([318]) before that, came out of it, up to its sum and the earliest sale first. These sales brought that much less, and that money does not come back | It paid with money of its own |
| Aid in credits to a customer that the game does not run, less than the idle limit ([318]) before or after it paid for something | It paid with that money, up to its sum and the earliest sale first. These sales brought that much less, and so much of the aid cost nothing | It paid with money of its own |
| Dear both ways: an `independent` party paid the group more than others bid ([403]), or gave it something for nothing, and less than the idle limit ([318]) before or after, the group paid it more than others ask | The smaller of the two excesses only went to and fro, the earliest sale first. The sale or the gift brought that much less, and what was bought cost that much less. A thing without an independent price is printed as "price not tested" | Both were agreed apart |
| What came within the idle limit ([318]) before the end, or after it up to the cutoff to pay a claim: all that anybody paid in ([312]), also who joined, and all that a related or unknown party paid or gave up beyond independent prices ([403]). A friend's low price counts once the goods are sold, used or lost | It was a loan, and the group owes it back. The result stays: its third answer leaves the deal out | It stays |
| Entry, correction ([204]) or result without a record, or that somebody only asserts | It did not happen, and the counts stand ((14)). Of an opening, every debt was there, and of the assets only the money that was counted since | It happened |
| Entry that names no purpose and gets none from [607] (5), in the time for which a purpose is judged ([607] (8)): by a pilot ([108]) who then also worked for it, or of goods that came from it | It was for that purpose, with all that is open about it, if that makes the answer worse | It was for that purpose, if that makes the answer better |
| Two entries with the same receipt that differ in nothing but id, time or purpose | The later one did not happen | Both happened |
| Write-off above what its rule said at that moment, or a cost for what has not happened ([104] (7)) | It stays | It is taken back |
| What nobody booked: what the close finds by itself ([801] (7)), such as a write-down, or interest, rent or a berth that has built up with time. A record of the game that stands in no entry, or a result that the server calls uncertain ([201]) | It is booked in full, if that makes the answer worse | It is booked in full, if that makes the answer better |
| Entry that says something else than its record ([201] (9)) | The worse of the two is true | The better of the two is true |
| Entry without time | The worst of all cases in (10) | The best of them |
| Receipts that still come, if corrections of earlier periods repeat ([602] (3)) | This period is corrected by as much as the last one. For gains the other way round | None come |

| Verdicts of a report | Rule |
|---|---|
| Did the period add to net assets? Would it without the one-time lines? Would it without the deals with related parties? | [602] |
| Are the assets worth at least the debts? Does free cash cover every debt? | [601] |
| Which verdict does each purpose have? | [607] (6) |
| Can the service be restored? Is any of each supply left? | [505], [508] |

| What follows from an open entry | Without the entry |
|---|---|
| The cost of all that leaves its pools from that moment on ([303]) | At the average without it. If the pool then holds too little, the rest came in without a price ([203] (7)) |
| What a count misses or finds ((14)) | Each count is compared again |
| Whose goods a loss took ([607] (5)) | It is shared again over what was there |
| The deals, gifts and support that it undoes or that undo it ([317] (6), [312] (4)) | They stand, or are matched with the next deal that fits, if there is one |
| The claims and debts that it pays | They are open again |
| What it took back, if it is a correction ([204]) | It is in the books again, with all that follows from it |

| Moments to try for an entry without a time | |
|---|---|
| None | It is left out, because it belongs to another period |
| The first one | The start of what is judged. For an order that is its beginning, not that of the period ([607] (8)), but never before the books began ([202]) |
| One between each two changes | A change is an entry in its pools or with its party, the beginning or the end of a limit in days ([318]), another price ([403]) or another kind of party ([101]) |
| The last one | When it was seen |
| Not when the books would run short ([203] (7)) | Goods cannot leave before they came. Such a moment counts only if the books would run short at every one |
| Of two with the same answer | The earlier |

| The rounds | |
|---|---|
| Begin twice | From the books with every open entry in them, one without a time at its first moment, and from the books with none |
| In each round | Try every item alone and every two together |
| At its end | Turn all that hurt the answer alone, or the two that hurt it most, whichever is worse, and look at every item again |
| What counts | Every answer on the way, also those with a single item turned |
| What nobody adds up | What each item changes, except for items whose consequences never meet ((8)) |
| The best end | It is found the same way |

| Station: replacement costs 4 × 12 = 48 cr, collections 52 cr, 5 of them unexplained | cr | Verdict |
|---|---:|---|
| At its worst: 52 − 5 − 48 | −1 | Draws on capital |
| At its best: 52 − 48 | +4 | Self-maintaining |

The verdict changes, so 5 cr are material here.

| The shop shows +20 cr. What to find out first | It takes at worst, cr | Left at worst, cr |
|---|---:|---|
| Three things are open | 60 + 25 + 5 = 90 | 20 − 90 = −70 |
| 1. Somebody counts the 10 plates on its shelf | 60 | −70 + 60 = −10 |
| 2. The receipt of a guest who paid 25 cr turns up | 25 | −10 + 25 = +15. The shop `pays` |
| 3. What were 5 cr of fuel for? | 5 | Nobody needs to know |

What each kind of open item does to an answer. The sums stand in the folds below.

| Case | Shown, cr | The other end, cr | Answer | What is judged |
|---|---:|---:|---|---|
| A purchase that nobody can show | +39.10 | −50 | `unknown` | The shop |
| The only purchase | +49 | −10 | `unknown` | The shop |
| A purchase in two halves | +39.10 | −50 | `unknown` | The shop |
| A search that stops early | +39.10 | below any number | `unknown` | The shop |
| Whose plates were lost | +50 | −100 | `unknown` | The shop |
| A purchase without a time | +40 | −5 | `unknown` | The shop |
| A sale without a time | +10 | −2 | `unknown` | The shop |
| Two without a time | +10 | −10 | `unknown` | The shop |
| Seven days between two deals | +100 | −10 | `unknown` | The shop |
| A receipt that explains a count | +100 | +82 | `pays`, at both ends | The shop |
| A sale that nobody can show | +56 | −20 | `unknown` | The shop |
| The only sale | +1 | +5, and nothing sold | `unknown` | The shop |
| A return that nobody can show | −5 | +30 | `unknown` | The shop |
| A typed sale in front of a real one | +120 | −50 | `unknown` | The shop |
| A typed purchase in front of a real sale | +80 | −10 | `unknown` | The shop |
| Support that went back | +25 | −25 | `unknown` | The shop |
| An opening that nobody can show | +300 | −200 | open | Assets less debts |
| Stock that nobody counted | +20 | −60 | `unknown` | The shop |
| One receipt twice | +100 | +50 | yes, at both ends | The result |
| Two rows at once | +72 | −80 | `unknown` | The shop |
| Back on the eighth day | 500 | 90 | 410 less at worst | A ship |
| A ship from a stranger | 500 | 90 | 410 less at worst | A ship |
| A friend's help | 520 | 80 | 440 less at worst | 10 plates |
| A swap in between | 500 | 90 | 410 less at worst | A ship |
| Owes more than it ever paid | +420 | −80 | `unknown` | The shop |
| A sale on own money | +420 | −80 | open | The result |
| A customer on aid | +420 | −80 | `unknown` | The shop |
| Dear both ways | +120 | −20 | `unknown` | The shop |
| A friend owes for what is back | +40 | −60 | open | The result |
| One claim and two purposes | +10 | −90 | `unknown` | The shop |
| A loan to a friend | +20 | −60 | `unknown` | The shop |
| Sold on the last day | +420 | −80 | open | The result |
| A dear ship for one night | +300 | −110 | open | Assets less debts |
| A cheap ship for one day | +270 | −220 | open | Assets less debts |
| A pilot for one night | +300 | −200 | open | Assets less debts |
| Nobody bids | +50 | −50 | open | Assets less debts |
| An input without a price | +40 | +10 | yes, at both ends | The shop |
| A sure loss | −30 | below any number | no, at both ends | The shop |
| Always a little late | +20 | −8 | open | The result |
| Many small gaps | 0.80 each | 2.40 together | material | Three gaps, with a limit of 2 cr |
| Lost only once | 100 | nothing | 100 less, and not 140 | 10 crates |

<details><summary><b>Nobody can show it, date it or count it, or it stands twice</b>: 19 cases</summary>

> **Example, a purchase that nobody can show.** The shop holds 10 plates that cost 100 cr. Somebody books 90 more for 9 cr, without a record. Now ten plates cost 10 × 109 ÷ 100 = 10.90 cr, and the shop sells ten for 50 cr: 50 − 10.90 = +39.10 cr. At worst that purchase did not happen, and they cost 100 cr: 50 − 100 = −50 cr. The verdict of the shop is `unknown`.

> **Example, the only purchase.** The shelf is empty. Somebody types that the shop bought 10 water for 1 cr, and the shop sells them for 50 cr: 50 − 1 = +49 cr. Without that purchase nobody knows what the water cost. Others ask 6 cr each, so at worst it is 50 − 10 × 6 = −10 cr. The verdict is `unknown`.

> **Example, a purchase in two halves.** The 90 plates were typed as two purchases of 45 for 4.50 cr each. Without one of them ten plates cost 10 × 104.50 ÷ 55 = 19 cr, and 50 − 19 = +31 cr. That is less than 39.10, so the first round leaves both out, and 50 − 100 = −50 cr. Whoever adds up what each half changes gets 39.10 − 2 × 8.10 = +22.90 cr, and calls it certain.

> **Example, a search that stops early.** The 90 plates were typed one by one, for 0.10 cr each, and the shop shows +39.10 cr again. A program that turns only 60 of them keeps 40 plates for 100 + 30 × 0.10 = 103 cr. Ten cost 10 × 103 ÷ 40 = 25.75 cr, and 50 − 25.75 = +24.25 cr would look certain. The true end is −50 cr. So it names the 30 entries that it left out. It knows no end for them, and the verdict is `unknown`.

> **Example, whose plates were lost.** The shop buys 30 plates for 300 cr and earns 200 cr with water. A raid takes 30 plates. Somebody types that the mine had bought 30 more for 300 cr just before, so 60 were there. Then half of the loss is the mine's, 300 ÷ 2 = 150 cr, and the shop shows 200 − 150 = +50 cr. Without that purchase all of them were the shop's: 200 − 300 = −100 cr. The verdict is `unknown`.

> **Example, a purchase without a time.** The shop holds 10 plates that cost 10 cr, and sells ten for 50 cr: 50 − 10 = +40 cr. An undated receipt says that 10 more came for 100 cr. It is in no total ([202] (4)). If they were there before the sale, ten plates cost 10 × 110 ÷ 20 = 55 cr, and 50 − 55 = −5 cr. The verdict is `unknown` again. An order that sells five of them last week and five this week gets the same two answers, in the report of this week and in one over both weeks.

> **Example, a sale without a time.** The shop made 10 cr with crates and holds 10 water that cost 80 cr. On day 2 it buys 20 more for 40 cr. A receipt says that 9 water brought 60 cr, but not when. On day 1 they cost 9 × 80 ÷ 10 = 72 cr, and 10 + 60 − 72 = −2 cr. Since day 2 they cost 9 × 120 ÷ 30 = 36 cr, and 10 + 60 − 36 = +34 cr. The receipt is in no total. So the shop shows +10 cr, and its verdict is `unknown`.

> **Example, two without a time.** The shop made 10 cr with crates. On its shelf lie 90 water that cost 90 cr, and on day 2 the mine takes 80 of them. Two receipts have no time: the shop bought 10 water for 110 cr, and it sold 10 for 40 cr. If both are later than that, 20 water stand at 10 + 110 = 120 cr. The 10 that it sold cost 10 × 120 ÷ 20 = 60 cr, and 10 + 40 − 60 = −10 cr. Every other case gives +10 cr or more. So whoever moves one entry at a time calls the shop sure to pay. The verdict is `unknown`.

> **Example, seven days between two deals.** A report covers two weeks. The shop holds 10 plates that cost 100 cr, and on day 12 it sells ten to Vega for 200 cr: 200 − 100 = +100 cr. A receipt seen on day 11 says that it had bought ten from Vega for 210 cr, but not when. If that was before day 12 − 7 = 5, ten plates cost 10 × 310 ÷ 20 = 155 cr, and 200 − 155 = +45 cr. If it was later, the plates went back to Vega ([317] (6)), and 200 − 210 = −10 cr. Whoever tries only the start calls the shop sure to pay. The verdict is `unknown`.

> **Example, a receipt that explains a count.** The shop earned 100 cr with crates. On day 1 it buys 5 water for 30 cr, and on day 7 somebody counts 2. The 3 that are missing cost 30 × 3 ÷ 5 = 18 cr. A receipt says that 3 water brought 6 cr, but not when. If that was since day 1, nothing is missing: 100 + 6 − 18 = +88 cr. Before day 1 there was no water that could leave. If the receipt belongs to another period, at worst the 3 are lost: 100 − 18 = +82 cr. The shop `pays` for certain.

> **Example, a sale that nobody can show.** The shop earned 60 cr with water and holds 10 plates that cost 80 cr. A raid takes them, and nobody says so. Somebody types that Vega bought them for 76 cr, and a friend puts that money into the treasury, so every count fits. The books show 60 + 76 − 80 = +56 cr. At worst nobody bought the plates. Then the count misses ten of them and finds 76 cr that have to go back: 60 − 80 = −20 cr. The verdict is `unknown`, as it is if nobody types anything. It is the same if somebody types that the watch used them up.

> **Example, the only sale.** Somebody types that the shop sold 10 plates that cost 80 cr, for 76 cr. A patron gave 5 cr: 5 + 76 − 80 = +1 cr. A count finds the ten plates on the shelf, so at worst nobody bought them. Then the shop has 5 cr, which is more, but it sold nothing. A purpose that sold nothing does not pay ([607] (6)), so the verdict is `unknown`.

> **Example, a return that nobody can show.** The shop sells Vega 5 water that cost 20 cr for 50 cr: 50 − 20 = +30 cr. Somebody books that the shop bought 5 water from Vega for 55 cr, without a record. That undoes the sale, and 50 − 55 = −5 cr is left. If the purchase did not happen, the sale stands, and so do the 30 cr. The verdict is `unknown`.

> **Example, a typed sale in front of a real one.** 40 crates were there when the books began, and they cost 8 cr each. Somebody types that the shop sold Kestrel 10 of them for 250 cr on day 1. On day 3 the shop really sells Kestrel 10 that cost 80 cr, for 200 cr. On day 5 it buys 10 back for 250 cr. That undoes the oldest sale, the typed one ([317] (6)), and the real one stands: 200 − 80 = +120 cr. Without the typed sale the real one is undone, and 200 − 250 = −50 cr. The count then misses ten crates, but no purpose had brought them in. The verdict is `unknown`.

> **Example, a typed purchase in front of a real sale.** The shop sells Vega 10 plates that cost 100 cr, for 90 cr. Somebody types that it had bought 10 from Vega the day before, for 10 cr. Then these go back to Vega ([317] (6)), and 90 − 10 = +80 cr. Without the typed purchase the shop sold plates of its own: 90 − 100 = −10 cr. The verdict is `unknown`.

> **Example, support that went back.** Vega supports the shop with 60 cr. The shop earns 5 cr and uses 40 cr. The mine buys 10 water from Vega for 50 cr and gives them back for nothing. So 50 cr of the support went back and were a loan ([312] (4)): 5 + 60 − 50 − 40 = −25 cr. Somebody types that the mine had sold 10 water to Vega for 50 cr before that. Then the gift is the mine's own water, all of the support stands, and the shop shows 5 + 60 − 40 = +25 cr. The verdict is `unknown`.

> **Example, an opening that nobody can show.** The first entry of the books names 100 cr, a hauler of 500 cr and a loan of 300 cr. No record stands behind it, and later somebody counts the 100 cr. The books show 100 + 500 − 300 = 300 cr. At worst there was no hauler, and the loan is real: 100 − 300 = −200 cr.

> **Example, stock that nobody counted.** The shop buys 20 plates for 160 cr and sells 10 of them for 100 cr: 100 − 80 = +20 cr. Nobody counts the other 10, which cost 80 cr. At worst they are gone, and the shop had bought them: 20 − 80 = −60 cr. The verdict is `unknown` until somebody counts.

> **Example, one receipt twice.** Vega has paid Lantern 200 cr before. Now it rents a berth for 50 cr, payable later. A second entry books the same deal a minute later, with the same receipt. The books show 50 + 50 = 100 cr. At worst it was one deal, 100 − 50 = 50 cr.

</details>

<details><summary><b>A friend, a stranger or own money made the price</b>: 12 cases</summary>

> **Example, two rows at once.** A friend pays the shop 152 cr for 10 crates that cost 80 cr. Nobody else bids for crates, and the sale has no record. The shop shows 152 − 80 = 72 cr. If the friend's price is worth nothing, it made 0 − 80 = −80 cr. If there was no sale, it made 0 cr. At worst it is −80 cr. To add both would count the same 152 cr twice: 72 − 152 − 72 = −152 cr.

> **Example, back on the eighth day.** A friend buys a hauler that cost 80 cr for 500 cr, and sells it back for 500 cr after the limit of [317] (6). The gain of 500 − 80 = 420 cr is a deal with a friend. Vega asks 90 cr for such a ship. At worst the assets are 500 − 90 = 410 cr lower.

> **Example, a ship from a stranger.** An unknown seller takes 500 cr for a hauler, and Vega offers one for 90 cr. At worst it is worth those 90 cr, and the assets and the result of the period are 500 − 90 = 410 cr lower. Without Vega's offer the hauler keeps its cost, at worst too. A hauler that a friend brings in at 500 cr is worth 90 cr at worst as well, and nothing without the offer. The result stays, because the group gave nothing for it.

> **Example, a friend's help.** Lantern makes 10 plates for its own use from ore for 20 cr, and pays a friend 500 cr for help with it. The plates stand at 20 + 500 = 520 cr, and Vega asks 8 cr each. At worst they are worth 10 × 8 = 80 cr, and the assets and the result are 520 − 80 = 440 cr lower.

> **Example, a swap in between.** A friend sells Lantern 10 crates for 500 cr. Lantern swaps them with Vega for a hauler, so the hauler stands at 500 cr. Others offer such ships for 90 cr. Vega took no credits for it. At worst it is worth 90 cr, and the assets are 500 − 90 = 410 cr lower. So are they if the hauler stands at 500 cr in the opening of the books.

> **Example, owes more than it ever paid.** On the last day the shop sells Vega plates that cost 80 cr for 500 cr, payable in a week. Before that Vega had bought water for 5 cr. The books show 500 − 80 = +420 cr. A payment of 5 cr says nothing about 500 cr. At worst nothing comes, and 420 − 500 = −80 cr. Had Vega paid 500 cr for other goods, at once or in parts, the answer would stand. What it paid on an old bill of the opening counts too.

> **Example, a sale on own money.** On day 1 Lantern lends Vega 500 cr, and on day 3 Vega pays 500 cr for plates that cost 80 cr. The cash is as before, and the books show 500 − 80 = +420 cr. Vega is independent, so no other row fits. At worst it paid with Lantern's own money. The sale brought nothing, the loan does not come back, and 420 − 500 = −80 cr. With a loan of 100 cr it would be 420 − 100 = +320 cr, and the answer would stand.

> **Example, a customer on aid.** The recruiting officer gives a newcomer 500 cr. Two days later the newcomer pays the shop 500 cr for plates that cost 80 cr. The shop shows 500 − 80 = +420 cr. At worst it was the group's own money that came back: 420 − 500 = −80 cr for the shop, and no cost for recruiting. The group gave plates away for 80 cr either way.

> **Example, dear both ways.** The shop sells Vega plates that cost 80 cr for 200 cr. Others bid 50 cr for them. Two days later Lantern buys a hauler from Vega for 240 cr, while others ask 100 cr. The books show 200 − 80 = +120 cr. Vega paid 200 − 50 = 150 cr too much, and Lantern 240 − 100 = 140 cr. At worst the smaller sum only went to and fro: 120 − 140 = −20 cr, and the hauler has cost 240 − 140 = 100 cr.

> **Example, a friend owes for what is back.** A friend takes 10 crates that cost 80 cr for 100 cr, payable later. Two days later the group buys them back for 60 cr. The sale is undone ([317] (6)), and the difference is a gain: 100 − 60 = +40 cr. At worst the friend never pays. Then the group gave 60 cr for its own crates, and 40 − 100 = −60 cr.

> **Example, one claim and two purposes.** The shop sells a friend 10 crates that cost 80 cr for 100 cr, payable later. Two days later an order buys 5 of them back for 30 cr. The books show 50 − 40 = +10 cr for the shop and 50 − 30 = +20 cr for the order. At worst the friend never pays. The claim began with the shop, so the shop loses all of it, as it would if somebody gave it up ([607] (5)): 10 − 100 = −90 cr. The order gained by the two prices of a friend, so at worst it gained nothing ([607] (10)).

> **Example, a loan to a friend.** The shop earns 20 cr and lends a friend 80 cr. At worst the friend never pays, so the loan was a gift: 20 − 80 = −60 cr. The verdict of the shop is `unknown`. A report that begins after the loan tests it by [318], like any claim.

</details>

<details><summary><b>It came at the last moment</b>: 4 cases</summary>

> **Example, sold on the last day.** On day 7 a friend buys a hauler that cost 80 cr for 500 cr and promises to pay. The books show a gain of 500 − 80 = 420 cr and a claim of 500 cr. At worst nobody pays: the gain becomes 420 − 500 = −80 cr, and the assets are 500 cr lower.

> **Example, a dear ship for one night.** Lantern has 100 cr and owes 300 cr. On day 7 a friend pays 500 cr in cash for a hauler that Vega would have bought for 90 cr. The assets are 100 + 500 = 600 cr, and 600 − 300 = +300 cr. At worst 500 − 90 = 410 cr go back, and 300 − 410 = −110 cr. A promise on day 7 that is paid on day 8, before the cutoff, changes nothing in that.

> **Example, a cheap ship for one day.** Lantern has 100 cr and owes 300 cr. On day 7 a friend sells it a hauler for 10 cr, and Vega buys that hauler for 480 cr. Others ask 500 cr for such ships. The assets are 100 − 10 + 480 = 570 cr, and 570 − 300 = +270 cr. At worst the friend still wants the rest of the price, 500 − 10 = 490 cr, and 270 − 490 = −220 cr.

> **Example, a pilot for one night.** Lantern has 100 cr and owes 300 cr. On day 7 `pilot-7` joins with 500 cr, and the assets are 100 + 500 = 600 cr. At worst the pilot leaves after the report and takes the money along. Then 100 − 300 = −200 cr. The same goes for 500 cr that a friend pays as insurance.

</details>

<details><summary><b>No price, many at once, and never twice</b>: 6 cases</summary>

> **Example, nobody bids.** Lantern has 100 cr and 10 plates that cost 100 cr, and owes 150 cr. The assets are worth 100 + 100 − 150 = +50 cr more than the debts. Nobody bids for plates. At worst that stays so, 100 − 150 = −50 cr, and the answer is open.

> **Example, an input without a price.** 10 lamps took wire for 20 cr and 10 crystals that nobody priced. They are sold for 60 cr, and 60 − 20 = +40 cr is shown. Crystals are offered at 3 cr, lamps at 9 cr. At worst the lamps cost 20 + 10 × 3 = 50 cr, and 60 − 50 = +10 cr still pays. To put the price of a lamp on top would count the wire twice: 60 − 20 − 10 × 9 = −50 cr.

> **Example, a sure loss.** A shop sells crates for 20 cr. Nobody knows what they cost, and no ask is known. With 50 cr of upkeep the best it can have made is 20 − 50 = −30 cr, so "no" is certain. With 5 cr of upkeep it is 20 − 5 = +15 cr at best, and the answer is open.

> **Example, always a little late.** This week shows 20 cr. After its cutoff the last week was corrected by −28 cr, and the two weeks before it by −30 cr and −25 cr. So corrections repeat. At worst this week will be corrected like the last one, 20 − 28 = −8 cr, and the answer is open.

> **Example, many small gaps.** Opening net assets are 200 cr and the limit is 1 %, 200 × 1 ÷ 100 = 2 cr. Three gaps of 0.80 cr on one line are 3 × 0.80 = 2.40 cr. Each is small. Together they are material.

> **Example, lost only once.** 10 crates that cost 100 cr have been on the way for nine days, and bids would bring 60 cr for them. [318] doubts all 100 cr, so nothing is left to compare with the bids. At worst the crates cost 100 cr, not 100 + 100 − 60 = 140 cr.

</details>

### 806 · An honest calendar

*New in 0.3.*

**The period is chosen before it starts, and the days around its end are shown.**

1. Fix in the policy how long a period is, and how long after its end evidence is still let in. Periods touch each other and leave no gap. A change of length is a change of a choice ([803]).
2. Print the lowest free cash inside the period, and the lowest stock of each item that is for use ([306]) or has a floor ([501]), with their times.
3. List by kind, with number and amount, what happened between the end of the period and the knowledge cutoff: deals that were undone, loans repaid, goods that came back or went back, ships lost, counts that found something else than the books, and all the rest.
4. A deal that is undone after the end is taken out of the period if it was undone before the knowledge cutoff ([317] (6)). What was open at the end and was paid, came back or was finished by then, as a record shows, stays on the list of the end, and only the rest is in doubt ([318], [805]).
5. Print how many entries, and how many credits, were admitted after the end of the period. Print which corrections ([204]) had been observed before the cutoff of the report they correct. Somebody knew, and the report did not say so.
6. Where a rule looks back over periods ([306], [503], [602]), each of them is at least 7 days long. An average is then taken for as many days as the report has.
7. Choose an end at which somebody else counts for you.

| The period ends | What you get for nothing |
|---|---|
| At 00:00 UTC | The balance of every wallet, in the game's own log ([201] (7)) |
| While the nightly public file is built, if nothing that counts happens then | One exact public amount instead of two limits ([1105] (7)) |

Goods, tanks, ships and the treasury need a count of your own either way.

| Free cash of a week | cr |
|---|---:|
| Opening | 100 |
| Lowest, on day 5 | 4 |
| Closing | 152 |

A reader who sees only 100 and 152 misses that the station nearly ran dry.

> **Example, a report for each day.** Lantern lost ships of 40, 0 and 35 cr in the last three weeks, and one of 55 cr today. Nothing was lost in the last three days, so day by day every loss would be called one-time. Week by week 40 and 35 cr are above 55 ÷ 10 = 5.50 cr, and the loss repeats.

> **Example, paid after the end.** Vega has owed 200 cr since day 1. The period ends on day 14, and evidence is let in until day 16. At the end the claim is 14 − 1 = 13 days old, past the limit of 7. On day 15 Vega pays 150 cr. The report shows 200 cr owed and doubts 200 − 150 = 50 cr.

> **Example, undone on the next day.** On day 7 Lantern sells Vega 10 plates that cost 80 cr for 100 cr. On day 8, before the cutoff, it takes them back for 101 cr. The report for days 1 to 7 shows no sale. The plates stand there at 80 cr, and 100 cr are owed to Vega. The other 101 − 100 = 1 cr is a cost of day 8.

> **Example, seen and not said.** The report for days 1 to 7 let evidence in until day 9. A loss of 40 cr was seen on day 8 and booked on day 10. The next report prints it as a correction that had been seen 9 − 8 = 1 day before the cutoff.

## 900 · Organizations raising capital

*As in 0.2, now as numbered sentences. Changed in 0.3 where marked.*

**Whoever takes money for a share or a loan shows who holds it, what it allows, and what falls due.**

```mermaid
flowchart LR
  C["Customers"] -- "pay for finished work:<br/>revenue" --> G["Issuer"]
  H["Holders<br/>and lenders"] -- "pay in:<br/>capital or a loan" --> G
  G -- "interest, distributions,<br/>repayment" --> R["Holders<br/>and lenders"]
  H -- "sell to each other:<br/>nothing for the issuer" --> R
```

### 901 · Identity and rights

**Say exactly who has which claim, and what the claim allows.**

1. For every outstanding class of share or series of debt, name the issuer, epoch, instrument, version of its terms, currency, authority to issue, seniority and limits.
2. State how holders acquire, transfer, enforce and give up their rights.
3. Publish voting, dilution, distribution, redemption, collateral, maturity and default terms where they apply.
4. Keep the one who benefits apart from the one who holds ([102]).
5. A faction role, a rank or access to a treasury gives no financial claim by itself.

### 902 · Recognition

*Changed in 0.3.*

**Holders and lenders bring financing. Only customers bring revenue.**

1. Money from issuing shares is contributed capital. Borrowing creates a debt, and so does money for a part of later sales ([310] (8)). What has to be paid back even after a loss is a debt, whatever it is called. All of it is financing, never revenue.
2. A trade between holders changes their rights and costs. The issuer receives nothing unless evidence shows it.
3. Interest counts as it builds up ([310]). Distributions count when they are declared under the terms, for the holders on the record date.
4. Extinguish only the amount that was settled.
5. An investor books a share of another group as a right ([313]), and a note or a part of its later sales as a loan ([310]), at supported cost. Test both ([318]). What they pay out is interest earned. Say what is known about collection, enforcement and market value.
6. A last trade by itself does not show what the holding would bring ([403]).
7. Shares count when they are paid for. A promise to pay for them is only a note ([316]). Goods count at their supported cost ([101] (6)). For shares given for work print the hours.
8. Own shares that a group buys back are a distribution. They are retired ([903] (1)) and never an asset. The same holds for shares of a party that holds shares of the group, up to what that party paid in.
9. Print for each issue the number, the price, and whether the buyer is related ([317]).
10. Print beside all that was ever paid out to holders all that the group ever earned. What was paid out above that was money that holders had paid in.

| Lantern | Without the rule, cr | With the rule, cr |
|---|---:|---:|
| It and Vega buy shares of each other for 500 cr. New net assets | 500 | 500 − 500 = 0 |
| Vega signs for 100 shares at 5 cr and has paid for 20. Capital | 100 × 5 = 500 | 20 × 5 = 100 |
| Holders may hand 100 shares back for 5 cr each whenever they like. Net assets from them | 100 × 5 = 500 | 500 − 500 = 0 |
| It has earned 12 cr since it began and paid out 40 cr. Out of what holders paid in | not shown | 40 − 12 = 28 |

| Needs | Gives | If missing |
|---|---|---|
| Each issue with number, price, buyer and payment; all results and distributions since the books began | Capital, issues, what was ever earned and paid out | No price: print the number and say so. Older books are gone: say since when the sums run |

### 903 · Reconciliation and funding

**Shares and debts roll forward like stock, and what falls due is set aside.**

1. For each instrument: opening units + issues − retirements = closing holdings. Every transfer conserves units.
2. Reconcile principal, interest and declared distributions to what is settled, unpaid and overdue.
3. Show transfers, related parties, disputes about priority and concentration.
4. Compare the ledger and the register of holders with the statements of 600.
5. Reserve the claims that fall due within the horizon of 500.
6. Financing is never a repeatable collection from customers ([504]).

### 904 · Assurance and publication

*Changed in 0.3.*

**Say for each figure who stands behind it.**

1. Keep four things apart: what an outsider can reproduce from game data, what follows from supplied inputs, what counterparties have confirmed, and what only the issuer says ([1106]).
2. For each claim ([1101]) name the fields and cutoffs that support it.
3. Report contradicting evidence and missing evidence apart from each other.
4. Keep a private trail for review under stable aliases ([608]). A public report need not show holders or operations.
5. Neither a report nor a passing check transfers a right or guarantees payment.
6. Name whoever checked or confirmed something: what exactly, when, and their kind ([101]). The word of a related or unknown party counts like the issuer's own.

[GAIAP Ledger](docs/ledger.md) is the recommended exchange format. [Capital 1](docs/capital.md) specifies one executable profile for whole shares and simple notes. Their version numbers change apart from this text.

> **Example.** In the [worked issuer](examples/market/report.json) a schedule that forgets 20 cr of overdue principal and 1.50 cr of interest shows a surplus of 12 cr. With them it is 12 − 20 − 1.50 = −9.50 cr. The debt changes the decision without changing the sale.

## 1000 · Faction books and initiatives

*Changed in 0.3 where marked.*

**Any officer can follow an initiative down to its evidence, and any cost back up to the work that caused it.** This applies to every organization that budgets, delegates or reports joint work, also without shares or borrowing.

```mermaid
%%{init: {"flowchart": {"rankSpacing": 28, "nodeSpacing": 24}}}%%
flowchart TD
  I["Initiative<br/>Run Aurora"] --> P["Project<br/>Build a second tank"]
  I --> S["Standing service<br/>guest-water"]
  P --> O1["Order<br/>Fetch 300 plates"]
  P --> O2["Order<br/>Fit the tank"]
  O1 -. "every move of the order<br/>names it as its purpose" .-> J["Journal"]
  O2 -.-> J
  S -.-> J
```

### 1001 · Responsibility

*Changed in 0.3.*

**Every piece of work has an aim, a goal, an officer and a limit, set before it starts.**

1. Keep a dated register of initiatives, projects, orders and standing services. Initiatives and standing services have no end date and are judged per period ([607] (8)).
2. For each name the aim (`earn`, `make`, `move`, `build`, `defend`, `serve`, `explore` or `support`), the goals in their own unit, the end date, the accountable officer, the authority, the effective revision, the status, the ceiling for spending and the target.
3. Set aim and goals before the work starts. The report prints when they were set. What was set or changed afterwards is printed as such and cannot support the verdict "serves" ([607]).
4. Each piece of work has one parent for the period. No circles. Other ties are cross-references.
5. A joint undertaking is shared over those who benefit by a published rule with evidence.
6. Giving finished work another purpose is a dated entry whose evidence names the decision. It keeps the first purpose readable, and the report prints the amount that was moved.
7. A later reorganization keeps the original assignments and comparatives.
8. An order or project runs until the end date that was set before the work, or for 30 days after its first entry if none was set. The report prints that date. A later one is printed and does not count.
9. Beside each goal print what the same purpose reached in the period before, for as many days. A goal below that is printed as lowered. The verdict stays as it is.

> **Example.** An order was set for 5 days and is moved to day 9. It ran until day 5. If its goal is not reached on day 7, it is late by 7 − 5 = 2 days, and the verdict is no longer `unfinished` ([607] (7)).

> **Example, an easy goal.** `borealis-run` moved 20 crates last week. This week its goal is 5. It moves 6 and `serves`. Beside the goal the report prints the 20, and that the goal was lowered by 20 − 5 = 15.

### 1002 · Journal and control accounts

**One event, one entry, with every label it needs.**

1. Book each event once ([201]).
2. Keep with it the source, party, site, work, revision of the work, assignment, evidence, unit, basis and the clocks of [202]. Show unknown attribution as unknown.
3. Keep a control account with matching detail for: treasury, wallets, restricted money, goods in each state, jobs, ships and facilities, claims, advances, escrow, debts, equity, performance, losses and unexplained lines.
4. For each account show opening, amounts in, amounts out and closing in its own unit.
5. Never add the total of a register to the same asset that is already in the ledger.

### 1003 · Appropriations and spending

*Changed in 0.3.*

**Permission to spend, spending and paying are three things.**

```mermaid
flowchart LR
  A["Authority<br/>100"] --> C["Committed<br/>30"]
  C -- "delivered and billed" --> D["Charged<br/>45"]
  D -- paid --> P["Paid<br/>40"]
  A --> R["Remaining<br/>25"]
```

1. Keep apart: authority to spend, money set aside, open commitments, charges incurred, costs booked and payments. Publish what counts as a charge.
2. Show first and current authority, ceilings passed down, open commitments, charges to date, what remains, overruns, and estimates to finish with their evidence.
3. Authority given to a child uses up the parent's.
4. An accepted purchase commitment reserves authority. The bill turns that reserve into a charge. The payment only settles the debt.
5. Orders not filled and amounts held back stay visible.
6. A real debt stays a debt even if nobody had the authority to make it.
7. Print each payment to the officer who answers for it, because nobody else agreed. Beside each payment to a related party name that officer.

> **Example.** Authority 100 cr, committed 30 cr, charged 45 cr. Remaining: 100 − 30 − 45 = 25 cr. Paid 40 cr of what was charged, so 45 − 40 = 5 cr are owed.

> **Example, the officer is paid.** `pilot-2` answers for an order and pays `pilot-2` 12 cr for 6 hours of it. The report prints the 12 cr, 12 ÷ 6 = 2 cr for each hour, and that payer and payee are one.

### 1004 · Rollup and allocation

*Changed in 0.3.*

**Each cost belongs to one piece of work, and every total counts it once.**

1. Each posting belongs to one piece of work directly, or to none ("no purpose").
2. Show direct results and results with everything below. Direct results plus "no purpose" equal the faction.
3. For each shared charge publish the pool, the driver, who takes part, the weights, the rounding ([103.2](#1032--rounding)) and any part that is not shared. Shares and that part sum to the bill.
4. Internal prices and changes of custody make no faction revenue ([317]).
5. Report central support. Keep buying of assets apart from use, wear and write-down.
6. Report operator cost, hours and tokens each in its own unit ([103]). Whoever estimates what the hours could have brought elsewhere prints it beside them, and never in a result.

### 1005 · Open contracts and custody

**A contract stays on the list until it is fulfilled, settled or released with evidence.**

1. Follow each duty to a supplier or customer from acceptance through fulfillment, billing, amounts held back, settlement, refund or a release with evidence.
2. Age both directions apart ([318]).
3. Reconcile refundable advances, unearned amounts, work not yet billed, receipts not yet assigned, and money or goods held by an agent.
4. Match each market fill to its order, unit, remaining limit, venue and fees ([302]).
5. Release unused escrow only with evidence.
6. Being allowed to move property does not make it yours ([102]).

### 1006 · Production and equipment

**Goods, jobs and ships each have a record that agrees with the ledger.**

1. Keep quantity and cost by place.
2. Keep restricted job inputs apart from consumed work in progress ([305]).
3. Record how by-products share the cost, what was lost and what came back.
4. For each numbered asset reconcile cost, improvements, service, wear, write-down, value at the end, retirement, loss and confirmed recoveries ([307]).
5. Keep the work that buys an asset apart from the work that uses it.
6. When an assignment ends, account for everything that was not returned.

### 1007 · Completion and close

*Changed in 0.3.*

**Work can end before its duties do. The report shows both.**

1. For each piece of work show the accepted output and what is still missing, in the same unit.
2. Report unfinished duties also after release, pause, cancellation or a change of officer.
3. Reconcile revenue, charges, cash, use of resources and remaining authority apart from each other.
4. Reconcile opening to the last closing, registers to control accounts, and cash, goods and ships to independent counts.
5. Explain late evidence ([806] (5)) and every difference above the limit of the policy ([805] (5)). Keep the issued reports and the officer responsible for each open point.
6. Compare commitments and cash with the plan of 500. Money left in a budget does not show that the work can be repeated.

### 1008 · Rolling up without counting twice

**A cost counts once, however many levels show it.**

```mermaid
flowchart LR
  A["Order: haul<br/>30.67"] --> P["Project<br/>232.06"]
  B["Order: build<br/>201.39"] --> P
  P --> I["Initiative<br/>232.06"]
```

The orders spent 30.67 + 201.39 = 232.06 cr, and so did every level above them. Adding all three levels would report 3 × 232.06 = 696.18 cr.

The [worked close](docs/faction.md) shows the whole case. The [private attribution format](docs/ecdysis-work.md) carries work labels apart from the journal.

### 1009 · Members

*New in 0.3.*

**Every member can see what they put in, what they took out, and what the group still owes them.**

1. For each pilot inside print: paid in, taken out, paid for work, owed, hours by activity ([108]), goods of the group they hold, the results of the purposes they worked on, which of these nobody else worked on, what the group lost by their prices ([317]), and what they did for themselves ([101] (13)).
2. Goods of the group in a pilot's locker or ship are the group's ([102]). The policy lists these places below the pilot. If it lists none, what the pilot holds is unknown and not zero.
3. Say which goods a pilot may keep when they leave ([101]).
4. In a public report members appear under aliases ([608]).
5. A member may see every entry that names them. What they dispute is printed with both numbers until evidence settles it.

| | Paid in | Taken out | Net | Paid for work | Hours | Holds, at cost |
|---|---:|---:|---:|---:|---:|---|
| `pilot-1` | 40 | 10 | 40 − 10 = 30 | 12 | 40 | Ship, 80 cr |
| `pilot-2` | 0 | 25 | 0 − 25 = −25 | 0 | 6 | Nothing |

## 1100 · Verification

*New in 0.3.*

**A reader without access to the books can check part of a report. The check says which part, and never more.**

```mermaid
sequenceDiagram
  participant I as Issuer
  participant V as Verifier
  participant P as Public files
  I->>V: statement and seal
  V->>V: do the sums of 801 hold?
  V->>P: fetch the files around both ends of the period
  P-->>V: files, hashes, build times
  loop for each claim
    V->>V: least and greatest amount the files allow
    V->>V: verdict, with the premises it rests on
  end
  opt with the issuer's help
    V->>I: asks for entries drawn at random
    I-->>V: the entries and proof that they are under the seal
  end
  V-->>I: verdicts, coverage, and what nobody can see
```

### 1101 · Claims

**A claim is one number of a report that the public files could confirm or refute.**

1. Each claim names its number in the statement, its period, its sense (equal to, at least, or at most), and whom it is about: by the id in the public file, or a pilot by name and date of creation. Names and tags change hands. A claim about an alias ([608]) cannot be checked.
2. The verifier recomputes the sums of [801] first. A report that fails its own sums is not checked further.
3. A verifier uses public files that anybody can fetch again. It prints their name, build time and hash.
4. Some pages show only the present, such as the treasury on a faction's page, or only the last days, such as the list of fills. Save them in time. A copy counts when a second party saved the same one.
5. A public counter counts by its own rules. Where they differ from those of a line, print the number that the counter must show, and the bridge from the line to it. The claim is about that number.
6. Print no such number if something for the bridge was never recorded. The line itself is then compared, and the verdict rests on the two premises about what the counter counts ([1104]).

| From the line to a counter: what pilots sold on exchanges by their own orders | cr |
|---|---:|
| Sales in the report | 90 |
| Of these by orders of the faction, or not on an exchange. The counter leaves them out | −30 |
| On an exchange from one member to another. The report cancels them ([317]) | 12 |
| On an exchange and matched with a purchase. The report takes them out ([317] (6)) | 20 |
| On an exchange by the same pilots for themselves. The report leaves them out ([101] (13)) | 8 |
| The counters must rise by 90 − 30 + 12 + 20 + 8 | 100 |

Compared with 90, this honest report would look false.

> **Example, a purchase.** Plates cost Lantern 105 cr: 100 for the seller, 3 of tax and 2 of fee. The list of fills shows 100. The bridge takes off what the seller never got: 105 − 3 − 2 = 100.

### 1102 · Four verdicts

**A verdict says what is true in every history that fits the files.**

| Verdict | Holds when |
|---|---|
| `verified` | The claim is true in every history that fits the files |
| `contradicted` | The claim is true in none of them |
| `bounded` | It is true in some, false in others, and the files give at least one limit. Print it |
| `undetermined` | It is true in some, false in others, and the files give no limit. Print one example of each |

Where there is no verdict, one of two words says why.

| Word | Says |
|---|---|
| `unavailable` | The file that would decide is missing, late or unreadable |
| `conflict` | Two public sources cannot both be true. Print both. No verdict rests on either of them |

### 1103 · From files to a verdict

**Find what the files allow, then compare.**

1. Find the least and the greatest amount that the files and the named premises allow. Either may be missing. Zero is no limit for an amount that can never be negative. Of several sources for one amount, take the highest least and the lowest greatest.
2. Compare them with the claim as in the table.
3. If neither column fits, the verdict is `bounded` when a limit exists and `undetermined` when none does.
4. For a sum, add the limits of its parts. One part without an upper limit leaves the sum without one.
5. If the least is above the greatest, two sources disagree or a premise is false. That is a `conflict`, and there is no verdict.
6. A number that is zero in every row of a file is missing, not zero. What needs it is `unavailable`.

| The claim says the amount is | `verified` when | `contradicted` when | The files allow 42 to 55 |
|---|---|---|---|
| equal to c | least = c = greatest | c < least, or c > greatest | 50 is bounded, 60 is contradicted |
| at least c | c ≤ least | c > greatest | 40 is verified, 50 is bounded |
| at most c | c ≥ greatest | c < least | 60 is verified, 40 is contradicted |

> **Example, two sources.** The counters allow 30 to 50 cr. A complete list of fills allows at most 35 cr. Together they allow 30 to 35 cr. A claim of 40 cr is contradicted, although the counters alone allow it.

> **Example, a column of zeros.** The nightly file shows a treasury of 0 for every faction. That does not contradict a report that shows 152 cr.

### 1104 · Premises have names

**Every verdict prints the assumptions it needs. A reader who doubts one can see what falls with it.**

| Name | It assumes | Needed for |
|---|---|---|
| `files-authentic` | The files show what happened, unchanged. Their hash matches the manifest, or a second party saved the same copy | Everything |
| `counter-counts-only-this` | Everything that raises the counter belongs to the claim | At least |
| `counter-counts-all-of-this` | Everything that belongs to the claim raises the counter | At most |
| `counter-only-grows` | The counter is never lowered or reset between two files | Both |
| `list-names-only-ours` | Everything on a list, such as fills, belongs to the claim | At least |
| `list-complete` | Everything that belongs to the claim is on the list | At most |
| `list-dated-right` | The time in a row of a list is the time of the deed | Both |
| `sources-tell-the-same` | All sources for one amount speak of that amount | Several sources |
| `roster-complete` | Every stay of every member shows on a roster that was read | At most |
| `joined-dates-true` | A date of joining starts a stay without a break | Both |
| `one-moment` | The roster and all counters of one file show the same moment | Both |
| `names-match` | The public name and the party in the report are the same, and nobody else held the name only between two files | Both |
| `short-lag` | The time stated for a file is right within a stated slack ([1105]) | Both |
| `private-part-within` | What only the issuer states, such as a row of a bridge ([1101]), lies within the limits it states | Both |
| `quiet-at-edges` | Nothing that belongs to the claim happened around the ends of the period | One exact amount |

A verifier may add premises of its own. Each gets a name, one sentence and the limits it carries.

### 1105 · The edges of a period

**Snapshots never fall exactly on the ends of a period. Use the two on each side.**

```mermaid
flowchart LR
  A["last file before<br/>the start: 40"] --> S(["start"]) --> B["first file after<br/>the start: 46"] --> C["last file before<br/>the end: 88"] --> E(["end"]) --> D["first file after<br/>the end: 95"]
```

1. At least: last inside less first inside, 88 − 46 = 42.
2. At most: first after the end less last before the start, 95 − 40 = 55.
3. A file stands before a moment if nothing later can be in it. It stands after a moment if everything up to it must be in it. Within the slack around its stated time it is neither: take the next one.
4. If a file is missing, use the table below.
5. If the counter went down, the premise `counter-only-grows` is false and there is no verdict from it.
6. For a pilot who joined in the period, the date of joining is its start. No file dates a departure. For at least, stop at the last file that still lists the pilot. For at most, stop at the first one that does not.
7. An issuer who ends periods while a file is built, and lets nothing that counts happen in those minutes, gets one exact amount instead of two limits. It rests on `quiet-at-edges`. It may confirm a claim. It never refutes one. If something does happen then, the limits are wider than for an end between two files.
8. What is no counter follows the second table. The files around a moment are all of them from the last one before it to the first one after it.
9. A file also says something about its own time. It is not older than the newest joining that it shows. It is older than any joining that only the next file shows. That narrows its time for every pilot in it, and rests on `one-moment` and `joined-dates-true`.

| Missing | Then |
|---|---|
| The last file before the start | Count one pilot from zero, because no counter starts lower. For a group there is no "at most": whoever left before the first file stands in none |
| The first file after the start, or the last one before the end | There is no "at least" |
| The first file after the end | There is no "at most" |

| The files show | At least | At most | Example |
|---|---|---|---|
| A list at one moment, such as stations | What all files around the moment show | What any of them shows | 3 stations before the end, the same 3 and a new one after it: 3 to 3 + 1 = 4 |
| A row that covers a stretch of time, such as a battle | All of it lies in the period | A part of it lies in the period | A ship is lost at 23:58, and the battle ends at 00:03: 0 to 1 on each of the two days |
| A name in a row, such as a sale or a lost ship | The files around the moment show the name on a member, and on nobody else | One of them shows it on a pilot who is a member in one of them | `pilot-5` takes a new name, and a stranger takes the old one. A ship is lost under it in between: 0 to 1 |
| An amount that rises and falls, such as a treasury | No limit | No limit | 90 cr on a page of 00:01 do not refute 110 cr at 00:00. The same number would confirm it, as in sentence 7 |

> **Example.** A file is stated at 04:14. It holds everything until 04:00 and nothing after 04:29. For a period that starts at 04:20 it stands on neither side. Take the files of the night before and the night after.

> **Example, a file dates itself.** A file was made between 08:00 and 12:00, and the period starts at 10:00. The next file shows that `pilot-2` joined at 09:00. This one does not show it, so it was made before 09:00 and stands before the start. The counter of `pilot-1` is 100 in it and 150 at the end: at most 150 − 100 = 50. If the file stood on neither side, it would be at most 150 − 0 = 150.

> **Example, where to cut.** A counter stands at 0, 10, 20, 30 and 40 in five nightly files. Two days that start and end between files get 30 − 20 = 10 to 40 − 10 = 30. Two days that start and end while a file is built get 20 − 20 = 0 to 40 − 0 = 40, or exactly 30 − 10 = 20 if those minutes are quiet.

### 1106 · Coverage

**Say how much of each line was checked, in credits.**

| Part of a line | It is the amount | Sales, 60 cr |
|---|---|---:|
| Verified | Up to the least that the files allow | 41 |
| Bounded | From there up to the greatest | 14 |
| Contradicted | Above the greatest | 0 |
| Undetermined | Above the least where there is no greatest, or where no file says anything | 5 |
| Conflict | Whose sources cannot both be true | 0 |
| Unavailable | Whose file is missing | 0 |
| Total | | 60 |

> **Example.** Of the 60 cr, 55 cr were sold on the exchange and 5 cr elsewhere. The files allow 41 to 70 cr on the exchange and say nothing about the rest. Verified 41, bounded 55 − 41 = 14, undetermined 5.

1. The parts sum to the line: 41 + 14 + 5 = 60.
2. A verdict speaks of a whole number, coverage splits it. The claim of 55 cr is `bounded`, and 41 cr of it are verified.
3. If the files show more than the line and its bridge ([1101]), print how much at least was left out. With 42 to 55 and a line of 40 that is 42 − 40 = 2 cr.
4. Print the coverage of every line, also where it is zero.
5. Say for each figure who stands behind it: anyone with the public files, the issuer's sealed entries, a counterparty, or only the issuer.
6. Move both limits by the bridge of [1101] before you split. With 12 cr sold between members the files would allow 41 − 12 = 29 to 70 − 12 = 58 cr.
7. Look for prices that were left out, too. The list of fills shows what others paid ([403] (12)). Where the report says "price not tested", or a paid price would change a test ([306], [805]), print that price and what the test gives with it.

> **Example, nobody looked.** Lantern calls 10 plates that cost 80 cr "price not tested", so its result shows no loss. The list shows that Vega paid 3.60 cr each for 30 plates at the same station an hour before the close. 80 − 10 × 3.60 = 44 cr should have been written off.

### 1107 · Seal and samples

**The issuer fixes the whole journal with one short number, and can later open single entries without showing the rest.**

1. With each report publish the seal of the journal behind it, in one place that everybody can see. It also fixes the report and its policy: who is inside, the kind of each party, uses, goals and limits. Its totals must equal those of the statement, in every unit and on every line.
2. No unit stays closed in it, and no name stands in it twice: an entry, a unit, a line, a balance. Entries without a time have a line of their own ([202] (4)). Of entries after the end it shows how many there are.
3. Each seal names the one before it and comes with proof that every entry of the old journal is still in the new one. Nothing is erased ([204]), so no old report can be swapped quietly. If the periods touch, the report compares itself with the one under that seal.
4. A disclosed entry comes with its corrections and with proof that they are under the seal. One that a verifier drew also comes with the place of each of its moves in the totals. Whether it is true shows its record ([201] (9)), or the books of the other side ([1108]).
5. The seal and one public value decide the sample. Name that value before it exists, such as the hash of the next nightly file. Then neither side can choose what is drawn.
6. The size of a sample follows from two numbers that the verifier states: the share of false entries it wants to catch and the confidence.
7. Nothing is drawn twice. Enough is drawn when the chance that all of it is good is at most 1 − confidence, computed in whole numbers.
8. A draw of entries finds many small lies. For one large lie draw credits of the line: every credit has the same chance, so a large entry is found sooner than a small one. How many there are to draw from stands in the seal, not only in the answer.
9. Draw from the entries that became known since the last seal. Old ones water the sample down. An entry that says it was known before the cutoff of that seal must already stand under it. So must a goal, a baseline, a use or a kind of party that says it was set before then, in the policy under it.
10. A seal proves that nothing was changed later. It does not prove that the entries are true or that none is missing. To look for a missing one, draw records from the game's log and ask for the entry of each ([201] (9)). That the totals hold an entry as it says is proven only for entries that were opened.

| To catch 5 % false entries with 95 % confidence | False | Drawn | Chance that all are good |
|---|---:|---:|---|
| 20 entries | 1 | 19 | (20 − 19) ÷ 20 = 5 % |
| 100 entries | 5 | 45 | Below 5 % |
| 1,000 entries | 50 | 57 | Below 5 % |
| Any number | 5 % | 59, or all | Below 5 %, because 19⁵⁹ × 20 ≤ 20⁵⁹ |

The chance is a product with one factor for each entry drawn. With 5 false among 100 it begins 95 ÷ 100, 94 ÷ 99, 93 ÷ 98.

| 1,000 sales, 100,000 cr in all. One of them, 5,000 cr, is false | Drawn | Chance to find it |
|---|---:|---|
| Entries | 57 | 57 ÷ 1,000 = 5.7 % |
| Credits | 59 | Above 95 %, because 5,000 ÷ 100,000 = 5 % of them are false |

| 100 new entries, 5 of them false, behind 900 old ones | Drawn | Chance to find one |
|---|---:|---|
| From all 1,000 | 57 | About 25 % |
| From the 100 new ones | 45 | Above 95 % |

| What a cheat tries | What stops it |
|---|---|
| A sale of 500 cr is false. A second, closed unit is also called `cr` and holds 40 true sales of 1 cr to answer a draw | Sentence 2 |
| Vega owes 500 cr on `loan-1`. A second balance of the same name holds −500, because Vega has paid: 500 − 500 = 0 | Sentence 2 |
| Week 1 was published with a profit of 12 cr. Week 2 made 15 cr and compares itself with a week 1 of 5 cr: 15 − 5 = 10 cr more, and not 15 − 12 = 3 | Sentence 3 |
| An entry says 60 cr, and the totals hold 600 for it | Sentence 4 |
| A new entry says it was known on day 25, so that nobody draws it. The seal of day 50 does not hold it | Sentence 9 |
| A goal of 5 crates is written on day 7, after the work, and says day 0. The policy under the last seal does not hold it | Sentence 9 |

### 1108 · Two parties compare their books

**Each side shows its entries for the deal, and nothing about its costs.**

1. Compare the id of the fill, shipment or loan, the item, quantity, amount, direction, fee payer, time and open claim.
2. Match by the id from the game. Without one, match by item, quantity, place and time within one tick. An entry and its corrections ([204]) are one deal.
3. There are four answers: agrees, differs in a named field, missing on one side, not shown. A field that one side keeps back never counts as agreed.
4. A claim of one side equals the debt of the other. What differs is a dated dispute and an open item ([805]).
5. Agreement shows that two parties say the same. If they are related, it shows nothing more than one of them saying it.
6. Show entries from the seal you have published ([1107]), and say how many you keep closed. Without a seal, a side shows only what it says today.

| | Lantern | Vega | |
|---|---|---|---|
| Fill | `fill-42` | `fill-42` | agrees |
| 10 plates | sold | bought | agrees |
| Amount | 90 cr | 88 cr | differs by 90 − 88 = 2 cr |
| Entries under the seal | 7 of 12 shown | 5 of 6 shown | 12 − 7 = 5 and 6 − 5 = 1 stay closed |

### 1109 · What no public file shows

**Some questions have no public answer. Say so before anybody asks.**

| The public files do not show | So they cannot verify | What helps instead |
|---|---|---|
| Wallets, and any treasury at a past moment | Closing cash | The faction's page, saved at the close. A sealed count, opened to one reader |
| Private payments, debts and promises | That all debts are listed | Lenders and partners compare ([1108]) |
| What goods cost | Profit | A sample of sealed purchases ([1107]) |
| Who runs which pilot | That the boundary is complete | The roster. Everybody on it is inside or listed as left out ([101] (5)) |
| For whom a pilot placed an order | Whether a sale in the list of fills was the faction's or the pilot's | The bridge of [1101] |
| What a trip was for | Purposes | Purposes sealed before the work is done ([1001]) |
| What was never written down | That nothing is missing | The sums of [801], counts, counterparties, the game's log shown to one reader ([201] (8)) |

### 1110 · What a verifier may say

**Name what was checked and against what. Claim nothing more.**

| May say | May not say |
|---|---|
| "41 of 60 cr of sales are verified from files built on these dates, given these premises" | "The statement is correct" |
| "The claim of 60 is contradicted: the files allow 42 to 55" | "The faction cheated" |
| "No public file decides the closing cash" | "The cash is probably right" |

## Annex A · Event finder

*New in 0.3.*

**Find what happened, read the moves from left to right.** `a → b` takes the amount out of `a` and puts it into `b`. Goods and credits of one row are one entry. Codes are explained in [Annex B](#annex-b--the-standard-chart).

### Buying and selling

| What happened | Credits | Goods and other units | Rule |
|---|---|---|---|
| Buy from the market | `asset:cash → asset:stock` for price, fee and tax | `in:bought → held:free` | [303] |
| Sell on the market | `revenue:goods → asset:cash` full price, `asset:cash → expense:fee`, `asset:stock → expense:goods` | `held:free → out:sold` | [301] |
| The Galactic Reserve adds to the price | `revenue:support → asset:cash` | | [312] |
| Post a buy order | `asset:cash → asset:restricted` for price, fee and tax | | [302] |
| Buy order fills | `asset:restricted → asset:stock` | `in:bought → held:free` | [302] |
| Better price, or order cancelled | `asset:restricted → asset:cash` | | [302] |
| Post a sell order | | `held:free → held:reserved` | [302] |
| Sell order fills | As a sale | `held:reserved → out:sold` | [302] |
| One call sells some and lists the rest | A sale and an order | | [301], [302] |
| Own order filled by an own pilot | Only `asset:cash → expense:fee` | Between own places | [317] |
| Sell now, be paid later | `revenue:goods → asset:receivable`, later `asset:receivable → asset:cash` | `held:free → out:sold` | [301] |
| Receive an advance, then finish the work | `liability:unearned → asset:cash`, later `revenue:service → liability:unearned` | | [302] |
| Barter | `asset:stock → asset:stock`, from the goods given to the goods received | `held:free → out:sold`, `in:bought → held:free` | [303] |
| Sell intel, maps, advice or safe passage | `revenue:service → asset:cash` | | [301] |
| Sell to a member at cost in the company store | Inside: own transfer. Outside: a sale to a related party | | [317] |
| Sell and buy back from the same party | Only the difference | | [317] |
| Sale stock would bring less than it cost | `asset:writedown → expense:impairment` | | [306] |

### Getting goods

| What happened | Credits | Goods and other units | Rule |
|---|---|---|---|
| A trip starts and burns fuel | `asset:stock → asset:wip`, lot = the trip | `held:free → out:used` | [304], [306] |
| Pay a toll, a tow or safe passage on the way | `asset:cash → asset:wip`, lot = the trip. Without a trip `asset:cash → expense:fee` | | [304] |
| Mined or hunted goods land | `asset:wip → asset:stock` | `in:mined → held:free` | [304] |
| Loot or salvage lands | `asset:wip → asset:stock` | `in:looted → held:free`, `in:salvaged → held:free` | [304] |
| Sell a wreck to a yard, keep its modules | `revenue:goods → asset:cash`, `asset:wip → expense:goods`, `asset:wip → asset:stock` | `in:salvaged → held:free` | [304] |
| A trip brings nothing | `asset:wip → expense:fuel` and the other kinds | | [304] |
| Receive goods as a gift | None. The goods are unpriced | `in:given → held:free` | [304], [312] |

### Making

| What happened | Credits | Goods and other units | Rule |
|---|---|---|---|
| Queue a job | Fees `asset:cash → asset:restricted` | `held:free → held:reserved` | [305] |
| A run starts | `asset:stock → asset:wip`, `asset:restricted → asset:wip`, its share of rent, crew and power `liability:payable → asset:wip` | `held:reserved → held:job` | [305] |
| A run ends | `asset:wip → asset:stock` | `held:job → out:spent`, `in:made → held:free` | [305] |
| Cancel a job | Returned `asset:restricted → asset:cash`. Not returned `asset:wip → expense:waste` | `held:reserved → held:free` | [305] |
| Facility stands idle | `liability:payable → expense:idle` | | [305] |
| Recycle goods | A job. What comes back takes over the cost | `held:job → out:spent`, `in:made → held:free` | [305] |
| A machine converts goods without a record | A job, booked from two counts | As a job | [305] |
| A farm or herd cycle | A job. Feed and care go into milk, eggs and meat | As a job | [305] |
| Unpack a fuel cell | A job without fees: fuel and an empty container | As a job | [305] |

### Moving and carrying

| What happened | Credits | Goods and other units | Rule |
|---|---|---|---|
| Move goods between own places | `asset:stock → asset:stock`. The cost of the trip `asset:wip → asset:stock`. If they come back, what trips have added above their old cost goes to `expense:freight` | `held:free → held:transit`, `held:transit → held:free` | [308] |
| Hand a package to an outside carrier | Reward `asset:cash → asset:restricted`, service fee `asset:cash → asset:wip`, lot = the shipment | `held:free → held:away` | [308] |
| It arrives at an own place | `asset:restricted → asset:stock`, `asset:wip → asset:stock` | `held:away → held:free` | [308] |
| It arrives at the buyer | `revenue:goods → asset:receivable`, `asset:stock → expense:goods`, `asset:restricted → expense:freight`, `asset:wip → expense:freight` | `held:away → out:sold` | [308] |
| It fails or comes back | Reward returned `asset:restricted → asset:cash`, service fee `asset:wip → expense:freight` | `held:away → held:free` | [308] |
| Prepare to move a mobile base or a station, then move it | When it moves `asset:stock → expense:fuel` | `held:free → held:reserved`, when it moves `held:reserved → out:used` | [302], [306] |
| Carry a package for others and deliver it | `revenue:service → asset:cash` | `custody:owner → held:custody`, `held:custody → custody:owner` | [308] |
| Lose a package of others | `liability:payable → expense:penalty` | `held:custody → custody:owner` | [308], [316] |
| Deliver late | `asset:cash → expense:penalty` | | [308] |
| A hired carrier loses your goods | `asset:stock → expense:loss`. A sure claim is `revenue:recovery → asset:receivable` | `held:away → out:lost` | [308], [309] |
| Others post freight at an own station | The fee when it is posted, the premium when the contract ends `revenue:service → asset:cash` | | [310] |
| A package insured at an own station is lost | `asset:cash → expense:credit`. What the carrier pays back `revenue:recovery → asset:cash` | | [310] |
| Passengers arrive | `revenue:service → asset:cash`, meals `asset:stock → expense:supplies` | `held:free → out:used` | [301] |
| A guest pays the station | `revenue:service → asset:cash`, supplies `asset:stock → expense:supplies` | `held:free → out:used` | [301] |
| Outsiders pay market fees, tolls, repairs or rent at an own station | `revenue:service → asset:cash`. From own pilots: own transfer | | [301], [317] |
| Outsiders buy fuel from the own tank | As a sale | `held:free → out:sold` | [301] |

### Ships, stations and facilities

| What happened | Credits | Goods and other units | Rule |
|---|---|---|---|
| Buy a ship or facility | `asset:cash → asset:plant`, one lot each | `in:bought → held:service` | [307] |
| Commission a ship | `asset:cash → asset:restricted`, as it is built `asset:restricted → asset:plant` | When ready `in:made → held:service` | [302], [307] |
| Cancel a commission | Returned `asset:restricted → asset:cash`. Parts the yard had bought for you `asset:restricted → asset:stock`. Not returned `asset:plant → expense:waste` | Parts `in:bought → held:free` | [302] |
| Found a station, outpost or gate | Fee `asset:cash → asset:plant`, core `asset:stock → asset:plant` | `held:free → out:spent`, `in:made → held:service` | [307] |
| Build or improve | `asset:stock → asset:plant`, `asset:cash → asset:plant` | `held:free → out:spent` | [307] |
| Fit a module | `asset:stock → asset:plant`. Taken off, it goes back | `held:free → held:service`. Taken off, it goes back | [307] |
| Repair, hire replacement crew, treat the injured | `asset:cash → expense:upkeep`, `asset:stock → expense:upkeep` | `held:free → out:used` | [307] |
| Station upkeep of a cycle | `asset:stock → expense:upkeep` | `held:free → out:used` | [314] |
| Rent of a finished cycle | `liability:payable → expense:upkeep`, paid `asset:cash → liability:payable` | | [314] |
| Rent a facility out | Prepaid `liability:unearned → asset:cash`, per run `revenue:service → liability:unearned` | | [302] |
| Buy a berth or a permit with an end date | `asset:cash → asset:right` | `memo:contra → memo:life` | [313], [307] |
| Buy a licence for a ship design | `asset:cash → asset:right`. No end date, no wear | | [313] |
| Wear, by a rule others can check | `asset:wear → expense:wear` | `memo:life → memo:contra` | [307] |
| Dismantle, or scrap a ship | Parts `asset:plant → asset:stock`, the rest `asset:plant → expense:impairment` | `held:service → out:spent`, `in:salvaged → held:free` | [307] |
| Sell a ship, facility or station | `asset:plant → asset:cash` up to the carrying amount, `revenue:gain → asset:cash` above it, fees `asset:cash → expense:fee`. What a lower price leaves uncovered goes to `expense:impairment` | `held:service → out:sold` | [307] |
| Buy a station with everything in it | One price shared over what came with it | | [307] |
| Deliver a captured ship | `asset:wip → asset:plant` | `in:looted → held:service` | [307] |
| Launch a drone or set a beacon | `asset:stock → asset:plant`. Recalled, it goes back | `held:free → held:service`. Recalled, it goes back | [307] |
| Lay a mine, fire ammunition | `asset:stock → expense:supplies` | `held:free → out:used` | [306] |
| Fight in the arena | `asset:stock → expense:supplies` for what was fired and burned. The ship comes back whole | `held:free → out:used` | [306] |
| A ship's generator feeds a station | Own station `asset:stock → expense:upkeep`, any other `asset:stock → expense:aid` | Own `held:free → out:used`, any other `held:free → out:given` | [314], [312] |
| A store is confiscated or cannot be reached | Same cost, goods with others, the holder named | `held:free → held:away` | [102], [318] |

### Loss and rescue

| What happened | Credits | Goods and other units | Rule |
|---|---|---|---|
| Lose a ship with its cargo and the jobs on board | `asset:plant → expense:loss`, `asset:stock → expense:loss`, `asset:wip → expense:loss` | `held:service → out:lost`, `held:free → out:lost`, `held:job → out:lost` | [309] |
| Robbed, boarded, jettisoned, decayed, starved | As a loss, with its cause | `held:free → out:lost` | [309] |
| An empire or a station takes a facility | `asset:plant → expense:loss` | `held:service → out:lost` | [315], [309] |
| Buy insurance | `asset:cash → asset:advance`, day by day `asset:advance → expense:premium` | | [309] |
| Insurance pays | `revenue:recovery → asset:cash`. Asked for and not certain: only a note, `memo:contra → memo:claimed` | | [309] |
| Get cargo back from an own wreck | `revenue:recovery → asset:stock`. The trip `asset:wip → expense:fuel` | `in:salvaged → held:free` | [309] |
| Wallet topped up after a loss, starter ship | `revenue:grant → asset:cash`. The ship is unpriced | `in:given → held:service` | [312] |

### Missions

| What happened | Credits | Goods and other units | Rule |
|---|---|---|---|
| Receive goods to carry or use | | `custody:owner → held:custody` | [304] |
| Complete a mission | `revenue:service → asset:cash` for what was paid, also when more was promised. Goods received share the cost | `in:given → held:free` | [301], [304] |
| Lose what was handed out | `liability:payable → expense:penalty`, or `asset:cash → expense:penalty` | `held:custody → custody:owner` | [315] |
| Work off a debt | `revenue:service → liability:payable` | | [301] |
| Post a mission of the faction | `asset:cash → asset:restricted` | `held:free → held:reserved` | [302] |
| Someone completes it | Outside `asset:restricted → expense:labor`, `asset:stock → expense:labor`. Inside: own transfer | `held:reserved → out:given` | [302], [317] |
| Rescue or be rescued by private agreement | By what was agreed: a service, or a gift | | [301], [312] |

### Authorities, treaties and war

| What happened | Credits | Goods and other units | Rule |
|---|---|---|---|
| Tax builds up, is paid | `liability:tax → expense:tax`, `asset:cash → liability:tax` | | [311] |
| Pay tax ahead, use it, get it back | `asset:cash → asset:advance`, `asset:advance → liability:tax`, `asset:advance → asset:cash` | | [311] |
| Customs fine and seizure | `asset:cash → expense:penalty`, `asset:stock → expense:loss` | `held:free → out:lost` | [315] |
| Bounty on an own pilot | `liability:payable → expense:penalty`, paid `asset:cash → liability:payable` | | [315] |
| Collect a bounty on someone else | `revenue:service → asset:cash` | | [301] |
| Fine another player, or be fined by another faction | Nothing. When paid `revenue:support → asset:cash`, or `asset:cash → expense:penalty` | | [315] |
| Apply for citizenship | `asset:cash → asset:restricted`. Granted `asset:restricted → expense:fee`. Refused, it goes back | | [302] |
| Sign a treaty, pay tribute | `asset:cash → expense:other` | | [313], [314] |
| Receive tribute | `revenue:support → asset:cash` | | [312] |
| A pilot declares war and pays the fee | Inside `asset:cash → expense:other`. Outside `equity:contributed → expense:other` | | [101] |
| Give to an empire, a pirate crew or station repairs | `asset:cash → expense:aid`, `asset:stock → expense:aid` | `held:free → out:given` | [312] |

### Money and people

| What happened | Credits | Goods and other units | Rule |
|---|---|---|---|
| Owners or friends pay in | `equity:contributed → asset:cash`, goods at their supported cost `equity:contributed → asset:stock` | `in:given → held:free` | [312], [304] |
| Declare and pay a distribution | `liability:declared → equity:distributed`, `asset:cash → liability:declared` | | [902] |
| Borrow, owe interest, repay | `liability:borrowed → asset:cash`, `liability:interest → expense:interest`, `asset:cash → liability:borrowed` | | [310] |
| Lend, earn interest, give up on it | `asset:cash → asset:lent`, `revenue:interest → asset:receivable`, `asset:allowance → expense:credit` | | [310] |
| Hold a deposit | `liability:deposit → asset:cash` | | [310] |
| Issue shares or notes | `equity:contributed → asset:cash`, `liability:borrowed → asset:cash` | `holder:outstanding → holder:register` | [902], [903] |
| A borrower you guaranteed stops paying | `liability:provision → expense:credit`, paid `asset:cash → liability:provision` | | [310], [316] |
| The group ends | Shared out `asset:cash → equity:distributed`. Left behind `asset:plant → expense:loss` | Left behind `held:service → out:lost` | [101] |
| Pay a pilot | What they may keep `liability:payable → expense:labor`, taken or spent `asset:cash → liability:payable`. The rest is an own transfer | | [314] |
| Give a ship or facility to a pilot | Inside: own transfer. To a related pilot `asset:plant → equity:distributed`, to any other `asset:plant → expense:aid` | Outside: `held:service → out:given` | [101], [312] |
| Pilots inside refuel from the faction tank | Own transfer | Between own places | [317] |
| Allies refuel for free | `asset:stock → expense:aid` | `held:free → out:given` | [312] |
| Refuel for free at an ally | None. The fuel is unpriced | `in:given → held:free` | [312] |
| A pilot works, travels, waits, is idle or offline | | `time:available → time:work`, `time:travel`, `time:wait`, `time:idle`, `time:offline` | [108] |
| Tokens and dollars are used | | `operator:budget → operator:spent`. What a model estimates `operator:budget → operator:imputed` | [103] |
| A goal is reached | | `outcome:measured → outcome:achieved`. Without a record `outcome:measured → outcome:claimed` | [607] |
| A due date is agreed | | `memo:contra → memo:due` | [318] |
| Work begins: a job, trip, shipment or order | | `memo:contra → memo:open`, also for what a job will give and for the ship it takes. When it ends, back again | [318] |
| Promise to pay or to deliver | `memo:contra → memo:committed`, `memo:contra → memo:promised`, at the worst `memo:contra → memo:exposed` | | [316] |

### Gaps and changes of the game

| What happened | Credits | Goods and other units | Rule |
|---|---|---|---|
| The books begin with a count | `equity:opening → asset:cash`, and the same for every asset at its supported cost | `in:opening → held:free` | [604], Annex C |
| A count is higher than the books | `equity:unidentified → asset:cash` | `in:found → held:free` | [203] |
| A count is lower | `asset:cash → equity:unidentified`, `asset:stock → equity:unidentified`, and the same from the account of a ship, a facility or a right | `held:free → out:missing`, a ship from `held:service` | [203] |
| The cause is found | The way back, naming the line it clears, and the real entry | | [203] |
| Nobody finds the cause of a loss in time | `equity:unidentified → expense:shrinkage` | | [318] |
| A count is taken | Only the difference, as above | `memo:contra → memo:counted` | [203], [206] |
| Nobody could count | Nothing | `memo:contra → memo:unknown` | [203] |
| A debt is forgiven | `revenue:gain → liability:payable`. By a friend or an unknown party: a contribution | | [314], [312] |
| The server says the result is uncertain | Nothing until it is settled | | [201] |
| Reset, rollback, new version | See the table there | | [207] |

## Annex B · The standard chart

*New in 0.3.*

**97 codes. Everything a faction has or does fits into one of them.** Dimensions: `p` place, `i` item, `l` lot, `q` purpose, `a` actor, `w` party. Codes marked "new" are added by this draft.

Goods accounts keep two units: `item:water` for every unit, and `unpriced:water` for those of them whose cost nobody knows ([303]).

<details><summary><b>Assets</b>: 12 codes</summary>

| Code | Means | Line in the report | Cash flow | Takes | Rule |
|---|---|---|---|---|---|
| `asset:cash` | Money the group can use freely | cash | none | `p` | [601] |
| `asset:restricted` | Money set aside for orders, contracts and jobs | restricted | none | `plw` | [302] |
| `asset:receivable` | What others owe for finished work, and interest due | receivables | operating | `lw` | [301] |
| `asset:allowance` | The part of claims not expected back | receivables, taken off | operating | `lw` | [310] |
| `asset:advance` | Paid ahead: insurance, tax, suppliers | advances | operating | `lw` | [302] |
| `asset:lent` | Loans given | loans | investing | `lw` | [310] |
| `asset:stock` | Goods at cost | stock | operating | `pil` | [303] |
| `asset:writedown` | Written off sale stock | stock, taken off | operating | `pil` | [306] |
| `asset:wip` | Cost inside jobs and trips | work-in-progress | operating | `pl` | [305] |
| `asset:plant` | Ships, modules, stations, facilities, drones | plant | investing | `pil` | [307] |
| `asset:wear` | Wear so far | plant, taken off | investing | `pil` | [307] |
| `asset:right` | Permits and other rights that pass the tests | rights | investing | `lw` | [313] |

</details>

<details><summary><b>Debts</b>: 8 codes</summary>

| Code | Means | Line in the report | Cash flow | Takes | Rule |
|---|---|---|---|---|---|
| `liability:payable` | Bills, rent, penalties, freight debts | payables | operating | `lw` | [314] |
| `liability:deposit` | Money others may take back | deposits | financing | `lw` | [310] |
| `liability:unearned` | Paid to us for work not finished | unearned | operating | `lw` | [302] |
| `liability:tax` | Tax owed | tax-due | operating | `lw` | [311] |
| `liability:borrowed` | Loans taken | borrowings | financing | `lw` | [310] |
| `liability:interest` | Interest owed | interest-due | financing | `lw` | [310] |
| `liability:declared` | Distributions declared and not yet paid | distributions-due | financing | `lw` | [902] |
| `liability:provision` | Losses that have happened and are not yet paid, such as a guarantee that was called | provisions | operating | `lw` | [310] |

</details>

<details><summary><b>Net assets</b>: 4 codes</summary>

| Code | Means | Line in the report | Cash flow | Takes | Rule |
|---|---|---|---|---|---|
| `equity:opening` | What was there when the books began | opening | none | `w` | [604] |
| `equity:contributed` | Paid in by owners, friends and unknown parties without return | contributed | financing | `w` | [312] |
| `equity:distributed` | Taken out by them | distributed | financing | `w` | [312] |
| `equity:unidentified` | Differences nobody has explained yet | unidentified | unexplained | `pil` | [203] |

</details>

<details><summary><b>Revenue</b>: 7 codes</summary>

| Code | Means | Line in the report | Cash flow | Repeats by default | Takes | Rule |
|---|---|---|---|---|---|---|
| `revenue:goods` | Goods sold to outsiders | sales | operating | yes | `pilqaw` | [301] |
| `revenue:service` | Finished services, fares, freight, missions, bounties, rent | services | operating | yes | `pilqaw` | [301] |
| `revenue:interest` | Interest earned | finance-income | operating | yes | `lqw` | [310] |
| `revenue:support` (new) | Reserve bonuses, tribute, patrons, fines others chose to pay | support | operating | no | `pilqaw` | [312] |
| `revenue:grant` | One-time gifts of the game | grants | operating | no | `pilqaw` | [312] |
| `revenue:recovery` | Insurance, salvage of own wrecks, damages | recoveries | operating | no | `pilqaw` | [309] |
| `revenue:gain` | Assets sold above their carrying amount, debts forgiven | disposal-gains | investing | no | `pilqaw` | [307] |

</details>

<details><summary><b>Costs</b>: 20 codes</summary>

| Code | Means | Line in the report | Cash flow | Repeats by default | Takes | Rule |
|---|---|---|---|---|---|---|
| `expense:goods` | Cost of what was sold | cost-of-sales | operating | yes | `pilqaw` | [303] |
| `expense:fuel` | Fuel burned | fuel | operating | yes | `pilqaw` | [306] |
| `expense:supplies` | Supplies, ammunition and mines used | supplies | operating | yes | `pilqaw` | [306] |
| `expense:upkeep` | Rent, upkeep, repair, replacement crew | upkeep | operating | yes | `pilqaw` | [314] |
| `expense:labor` | Pay for pilots and helpers | labor | operating | yes | `pilqaw` | [314] |
| `expense:fee` | Market, service and registration fees | fees | operating | yes | `pilqaw` | [301] |
| `expense:freight` | Carrying goods to buyers | freight | operating | yes | `pilqaw` | [308] |
| `expense:premium` | Insurance used up | insurance | operating | yes | `pilqaw` | [309] |
| `expense:wear` | Wear of the period | depreciation | operating | yes | `pilqaw` | [307] |
| `expense:idle` | Fixed cost of runs not done | idle-capacity | operating | yes | `pilqaw` | [305] |
| `expense:waste` | Used beyond the recipe, or lost in cancelled jobs | waste | operating | yes | `pilqaw` | [305] |
| `expense:loss` | Destroyed, robbed or seized | casualties | operating | no | `pilqaw` | [309] |
| `expense:shrinkage` | Missing, and never explained | shrinkage | operating | no | `pilqaw` | [318] |
| `expense:impairment` | Written off, or given up below the carrying amount | impairment | operating | no | `pilqaw` | [306] |
| `expense:credit` | Claims that will not be paid | uncollectible | operating | yes | `pilqaw` | [310] |
| `expense:interest` | Interest on loans taken | finance-cost | operating | yes | `lqw` | [310] |
| `expense:tax` | Tax | tax | operating | yes | `pilqaw` | [311] |
| `expense:penalty` | Fines, bounties, late fees, freight defaults | penalties | operating | no | `pilqaw` | [315] |
| `expense:aid` | Given away to outsiders | aid-given | operating | yes | `pilqaw` | [312] |
| `expense:other` | Treaty fees, war, tribute, round trips | other-costs | operating | yes | `pilqaw` | [313] |

</details>

<details><summary><b>Goods: where they are</b>: 8 codes</summary>

| Code | Means | Line in the report | Takes | Rule |
|---|---|---|---|---|
| `held:free` | On the shelf, usable | free | `pl` | [102] |
| `held:reserved` | Set aside for an order or a job | reserved | `pl` | [302] |
| `held:transit` | On the way between own places | in-transit | `pl` | [308] |
| `held:job` | Inside a running job | in-job | `pl` | [305] |
| `held:service` (new) | In use as equipment: ships, modules, facilities, drones | in-service | `pl` | [307] |
| `held:away` | With someone else, or out of reach | with-others | `plw` | [102] |
| `held:custody` | Goods of others in our hands | held-for-others | `plw` | [102] |
| `custody:owner` | The same goods, owed to their owners | owed-to-owners | `plw` | [102] |

</details>

<details><summary><b>Goods: how they came</b>: 8 codes</summary>

| Code | Means | Line in the report | Takes | Rule |
|---|---|---|---|---|
| `in:opening` | Counted when the books began | opening | `p` | [502] |
| `in:bought` | Bought | bought | `plqaw` | [303] |
| `in:mined` | Mined or hunted | mined | `plqa` | [304] |
| `in:made` | Came out of a job | made | `plqa` | [305] |
| `in:salvaged` | From wrecks or dismantling | salvaged | `plqa` | [304] |
| `in:looted` | Taken from others | looted | `plqaw` | [304] |
| `in:given` | Received without payment | received | `plqaw` | [304] |
| `in:found` | Counted, but not in the books | unexplained-gain | `pl` | [203] |

</details>

<details><summary><b>Goods: how they left</b>: 6 codes</summary>

| Code | Means | Line in the report | Takes | Rule |
|---|---|---|---|---|
| `out:sold` | Sold | sold | `plqaw` | [301] |
| `out:used` | Used up | used | `plqa` | [306] |
| `out:spent` | Made into something else | made-into | `plqa` | [305] |
| `out:lost` | Lost | lost | `plqaw` | [309] |
| `out:given` | Given away | given | `plqaw` | [312] |
| `out:missing` | In the books, but not there | unexplained-loss | `pl` | [203] |

</details>

<details><summary><b>Pilot time, operator cost and results</b>: 12 codes</summary>

| Code | Means | Line in the report | Takes | Rule |
|---|---|---|---|---|
| `time:available` | Hours of the pilots inside (source) | available | `a` | [108] |
| `time:work` | Working | working | `plqa` | [108] |
| `time:travel` | Travelling | travelling | `plqa` | [108] |
| `time:wait` | Waiting or detained | waiting | `plqa` | [108] |
| `time:idle` | Idle | idle | `pqa` | [108] |
| `time:offline` | Offline | offline | `qa` | [108] |
| `operator:budget` | Tokens and dollars available (source) | budget | `q` | [103] |
| `operator:spent` | Really used | spent | `lqa` | [103] |
| `operator:imputed` | Estimated by a model | imputed | `lqa` | [103] |
| `outcome:measured` | Results (source) | measured | `w` | [607] |
| `outcome:achieved` | Shown by a game record | achieved | `plqaw` | [607] |
| `outcome:claimed` | Said without a record | claimed | `plqaw` | [607] |

</details>

<details><summary><b>Registers</b>: 12 codes</summary>

| Code | Means | Line in the report | Takes | Rule |
|---|---|---|---|---|
| `holder:register` | Shares and notes by holder | holders | `lw` | [903] |
| `holder:outstanding` | All shares and notes issued | outstanding | `l` | [903] |
| `memo:open` (new) | Work that has begun and not ended: jobs, trips, shipments, orders. Below it `product`, what a job will give and by which recipe, and `busy`, the ship or machine it takes | open-work | `plqw` | [318] |
| `memo:committed` | What the group has promised to pay | committed | `lqw` | [316] |
| `memo:promised` (new) | What the group has promised to deliver | promised | `lqw` | [316] |
| `memo:claimed` (new) | Asked for and not yet certain, such as an insurance claim. Below it `pledge`, a thing that secures what others owe | claimed | `lqw` | [309] |
| `memo:exposed` (new) | The most a promise could cost. Below it `pledge`, a thing that secures what the group owes | exposed | `lqw` | [316] |
| `memo:due` (new) | When it falls due | due | `lw` | [318] |
| `memo:life` (new) | Uses or days left in an asset that wears | service-left | `l` | [307] |
| `memo:counted` (new) | What the last count showed | counted | `pil` | [203] |
| `memo:unknown` (new) | What nobody counted | not-counted | `pil` | [203] |
| `memo:contra` | Other side of the memo accounts | commitments | `l` | [316] |

</details>

## Annex C · From draft 0.2 to draft 0.3

*New in 0.3.*

**Every new or changed rule, how to switch, and what goes wrong without it.** The three kinds of switch are defined in [803].

```mermaid
flowchart LR
  A["1. At the start of a period,<br/>count cash, goods and ships"] --> B["2. Map accounts, parties,<br/>uses and purposes.<br/>In doubt: unknown"]
  B --> C["3. Mark goods without<br/>a cost as unpriced.<br/>List open items<br/>with their age"] --> D["4. Publish the policy<br/>with its limits"]
```

A group without earlier books starts the same way. Its first report has no comparison and says so.

### Section 100

| Rule | Draft 0.2 | Draft 0.3 | Switch | Without it |
|---|---|---|---|---|
| [101] | Name who controls. A roster does not decide | Two tests with dates, seven kinds of party with dates, `unknown` by default and for 7 days around each tie. Everybody on the public roster is inside or listed. How pilots join, with goods of the group too, and how they leave, how a group ends, and which group came before. When an outside organization is one party. A report about a part shows the whole. Whoever counts as an outsider needs a record, and so does a private deal | Forward. Classify old parties once | A friend buys for 90 cr and it reads like any other sale. Now it stands on the line of related parties |
| [102] | Keep roles apart | Book by who gains. Goods with others or out of reach have their own line. Ships, facilities and rights are goods too | Shown only | 30 cr of plates in a friend's locker look sold or lost. They are still 30 cr of stock |
| [103] | Tokens and time in schedules of their own | The same, with one table per purpose and actual apart from modeled | Shown only | A result of 18 cr for 4 guests hides 2 h of pilot time |
| [103.1](#1031--double-entry) | Debits equal credits | Each amount moves from one cell to one other cell | Forward | Four debits against three credits do not say what paid for what. Moves do |
| [103.2](#1032--rounding) | Use a stated rule | One rule for all, first for the whole and then for its parts. No test uses a rounded number | Forward | Rounding each part of 1,005 over 6, 1, 1, 2 by itself gives 603 + 101 + 101 + 201 = 1,006 |
| [104] | Separate the elements | The same. Nothing is set off, and nothing is booked in advance | Opening. Take back what was booked in advance | A claim of 90 and a debt of 90 shown as 90 − 90 = 0 hides that one side may not pay |
| [105] | Say who funded a receipt | Questions in a fixed order. Gifts from friends are capital | Forward | 100 cr came in and only 52 cr were earned |
| [106] | none | The move | Forward | An amount without a "from" and a "to" cannot say where it went |
| [107] | none | One chart | Opening. Map old accounts, no amounts change | Two reports with "supplies" and "consumables" cannot be compared |
| [108] | Record party and site | Six dimensions, missing shown as missing. Who counts did not do it. What a docked ship holds is at that station | Forward | 27 of 108 cr without a purpose stay visible instead of being spread |

### Section 200

| Rule | Draft 0.2 | Draft 0.3 | Switch | Without it |
|---|---|---|---|---|
| [201] | One identity per event | Also uncertain results, conflicts, expiring logs and lists, summed events. Logs are read from end to end and compared with the entries. What nobody booked, or booked differently, is listed | Forward | A log entry from 31 days ago is gone, and with it the proof of a sale |
| [202] | Effective, observed, admitted time | The exact edges of a period. Entries without time are listed with their cost and do not stop the close | Forward | One undated entry of 3 cr blocks a whole report |
| [203] | Open lines, gross | Booked at the count, cleared in part, oldest first, never below zero. A time for each kind of explanation. A first count completes the opening, for money only if it is fresh. Everything is counted wherever it is: ships, what a job still has to give, and what is set aside, on its way or with others. A count without a record checks nothing | Forward | 100 cr appear, 62 are explained. 38 stay open with their first date |
| [204] | Reverse and correct | A table of six cases, when to issue again, when the whole entry goes back, and a record for each correction. What was taken back did not happen | Forward | A late receipt of 3 cr reads like a new cost of this week |
| [205] | none | What comes in counts first, a write-down later, a count last | Forward | Sold before or after the purchase in the same tick: 4 × 10 = 40 or 4 × 12 = 48 cr. Both look right |
| [206] | State the age | One day before or after, or up to three with a reason. Stale evidence decides nothing | Forward | A price from last week makes a stock look sound |
| [207] | none | Reset, rollback of an event or of one side of it, new version, swap. One set of books for each epoch | Forward | An office of 900 cr becomes 600 cr and 40 plates, and somebody books a profit of 600 |

### Section 300

| Rule | Draft 0.2 | Draft 0.3 | Switch | Without it |
|---|---|---|---|---|
| [301] | Allocate a bundle on a documented basis | One way to share a price ([403.1]). Bonus when fixed. Reserve money apart. What is owed counts, and [805] asks whether it comes | Forward | A meal today and a trip next week for 90 cr: all 90 count today instead of 18 |
| [302] | Escrow is restricted | Fee and tax in escrow, what comes back is no income, what is set aside is counted like a purse, and money now for something later is no sale | Forward | 2.02 cr of returned escrow look like a gain |
| [303] | Moving average, missing costs disclosed | Pool per place, with what is set aside there, fixed for an epoch. Unpriced units travel with the pool, and what came for nothing is unpriced. One fee for several goods follows their prices | Opening. Split old pools by count, at the old average | 5 units are sold, 2 of them without a cost, and the profit looks certain |
| [304] | Cost of fuel and labor to output | A trip lot until the first goods leave the ship, shared by [403.1], credits take part | Forward | Ore that "cost nothing" makes a trip of 50 cr look like profit |
| [305] | Overhead at normal production | The formula, the least that may be called normal, and what to do without it | Forward | With 8 of 12 runs done, 20 of 60 cr of idle rent hide in the goods |
| [306] | Lower of cost and net proceeds | Pool by pool, only as deep as the bids, less fee, tax and the way there, never written up and never written off twice for the same bids. Undeclared stock is for sale, and "for use" covers three periods of use by the group. A job is tested like its product, and jobs count toward the limit of what is for use | Opening. Test once at the switch | 6 of 10 plates have a bid. 12 cr of loss and 32 cr that nobody tested stay hidden |
| [307] | Wear by a supported life | Only by a rule others can check. No life, no wear. Ready when it first works. What is offered for sale is tested | Forward. Stop wear without a rule, keep what was charged | A hull written off over an invented 30 days shows a cost nobody has |
| [308] | Custody apart from ownership | Freight to an own place is cost, to a buyer it is expense. What comes back costs no more than when it left | Forward | 4 crates that went out and came back cost 20.20 cr instead of 12 |
| [309] | A payout cannot cancel a loss | Own wreck is lost, recovery at the old cost, cause on every loss, and who did it. The premium ends with the policy | Forward | 110 cr lost and 60 cr paid read as a loss of 110 − 60 = 50 cr |
| [310] | Principal and interest | Interest by time passed, bad claims by the idle test, claims that are given up as a cost, cover for freight as a guarantee, things pledged twice, money for a part of later sales as a loan, borrowed goods as held for others | Forward | After 4 of 10 days nobody has booked the 4 of 10 cr that are earned |
| [311] | Accrue what is assessed or estimable | The game's estimate at each close, days for property tax | Opening. Book tax earned but not assessed | A good week looks 5 cr better until the tax bill comes |
| [312] | By terms | Friends give capital, also by forgiving a debt, others give support. What goes back soon was a loan. A gift to a friend hides no loss | Forward. Reclassify gifts in the comparison if known | 50 cr from a friend make a loss look like a profit |
| [313] | Capitalize identifiable rights | Four tests. What the other side can end is a cost | Opening. Write off rights that fail | A treaty of 50 cr is an asset until the partner leaves the next day |
| [314] | none | Per finished cycle, paid or not. What a pilot may keep is pay, and so is what only some get. What is promised to those who stay is earned day by day | Opening. Book arrears | 200 of 258 cr are paid, and net assets are 58 cr too high |
| [315] | none | From the deed, as far as it can be collected | Forward | 50 cr are assessed, 30 collected, and two readers book two costs |
| [316] | Disclose exposures | A list with the most each could cost | Shown only | Three packages for 8 cr of pay carry 4,100 cr of risk |
| [317] | Eliminate internal dealings | Also own orders, friends, unknown parties, round trips of goods, ships and gifts and agreed buy-backs in either order, buyers who join, goods that may be returned, things that are sold and still in use, parties that both buy and sell. What a friend's price gave the group or cost it | Forward. Take out open round trips once | Sold for 200 and bought back for 210 cr shows a profit of 100 |
| [318] | none | 7 days without outside evidence, then write down. A cent is no evidence, a far date counts for 30 days, and a new loan is as old as the one it pays for | Opening. Test all open items | A job of 70 cr that never runs stays an asset for ever |

### Sections 400 and 500

| Rule | Draft 0.2 | Draft 0.3 | Switch | Without it |
|---|---|---|---|---|
| [400](#400--what-a-resource-is-worth) | Five questions | The same, and "total wealth" kept apart | Shown only | Goods at market prices make a poor faction look rich |
| [402] | Declare an order | One fixed order of six steps | Shown only | The same +29 cr is mostly price in one report and mostly quantity in the next |
| [403] | Reachable demand | Who may set a price, how many pairs it takes, that one faction is one party, for how many units, which place and moment count, what the way does to a price, that a bid below half of the asks is none, and that what others paid counts too | Forward | A friend's high bid keeps a stock from being written down |
| [403.1] | none | One way to share an amount over things with and without a price, also when they come in parts | Forward | 40 gravel take 40 of the 50 cr of a trip, and 10 crystals look cheap |
| [404] | none | Two lowest prices for what is for sale: one returns its cost, one pays for the next unit | Shown only | A sale at 11 cr shows 0.96 cr of profit and cannot pay for the next unit at 12 cr |
| [500](#500--statement-of-replacement-and-growth) | Verdicts in a table | The path to each verdict. A row for each operation and one for the group | Shown only | Two readers give "unknown" and "draws on capital" to the same plan |
| [501] | Declare it | A list of eleven inputs: when each is fixed, and what happens without it. Ships and facilities are there if somebody counted them | Forward | A floor that nobody named reads as zero |
| [503] | Include what replacements use | The plan is a list of dated steps that a program follows. Without one: buy at the place. Floors hold at their places, the old amounts for the group as a whole. What was bought before the close is part of it, and so are losses that repeat. A full tank takes nothing. The next report says what came of it | Shown only | One station is −4 with one plan and 0 with another, and no report says which it used |
| [504] | Show support in a separate column. Leave out what a reserve brought | Surplus with and without support, and the lowest cash. A sale and its replacement both count. What a friend pays too much or asks too little is support, and so is what others give for nothing. The cash is followed by date. The books set the least for other cash and payments due | Shown only | −4 without and +1 with support are different answers |
| [505] | The largest step that can be paid. Six results | One declared step. The same six results, with codes | Shown only | Two programs look for the largest step and find two |
| [506] | none | Runs from net output and the chain's own use | Shown only | Two runs deliver 34 of 40 units |
| [507] | none | One bad day at each place, also for a ship on its way, and by a pilot with the keys | Shown only | 828 cr could not be replaced, and no report says so |
| [508] | none | Cycles left, what is spare or short, and for how many periods the cash lasts | Shown only | 212 cr of net assets hide that water lasts one cycle |

### Sections 600 to 1100

| Rule | Draft 0.2 | Draft 0.3 | Switch | Without it |
|---|---|---|---|---|
| [600](#600--what-to-publish) | Six statements | Seven, with numbers | Shown only | "What came of it" has no place |
| [601] | Position | Own lines for what is away, out of reach, unfinished or unpriced | Shown only | 30 cr with a friend count as ready |
| [602] | Extraordinary apart | "Repeats" is computed: at least a tenth in two of three earlier periods, line by line and for all other costs together. The result without one-time lines, and without friends but with what old goods had lost. Any line cut by place, pilot, item or party. What each place and each purpose ties up | Forward. Use the chart default until there is history | Ships lost every week are called one-time |
| [604] | Net assets | Lines for corrections and unexplained amounts | Shown only | 207 is not 212, and no line says why |
| [605] | Section 500 | Also exposure, cycles and cash left, what is spare or short, what came of the last plan, and the lowest prices | Shown only | See [507] |
| [606] | A list of topics | Sixteen lists, each with its rule. An empty one says "none" | Shown only | Nobody can tell an empty list from a forgotten one |
| [607] | none | Ends, purposes, verdicts, leaks, and what counts as a sale. An order counts from its approval or first entry, with every loss of what it bought. What is undone is no result. Every report gives the same verdict | Shown only | 11 of 108 cr have no purpose, and nobody notices |
| [608] | Routes and sites may be redacted | What may be hidden and what may not | Shown only | A report without its unexplained line looks clean |
| [609] | One log and two counts | A worked page | Shown only | A single pilot sees seven statements and gives up |
| [801] | Material gaps limit claims | Status computed from sums and [805]. What the close finds is booked with the time of the end. A report names each rule it departs from. The statement decides the verdict of each purpose, and the flow report takes it from there | Forward | "Closed" means what the issuer wants |
| [803] | List what to publish | Three kinds of switch | Forward | Two groups switch on the same day in two ways |
| [804] | Ten cases | Twenty-two | Forward | Two programs agree on ten cases and differ on unpriced goods |
| [805] | Could it change a decision? | Compute the verdict at both ends of each open item, and of all together in rounds, also of receipts that always come late, of entries without a purpose, of stock that nobody bids for, of things for use that stand above the independent price, of what friends owe or hold, of sales that the group paid for itself, of customers who owe more than they ever paid, of dear deals both ways, and of what came in at the last moment. What moves a verdict furthest stands first. What was not tried is named, and has no limit. Every count stands in every case, so an entry that nobody can show makes no answer surer | Forward | 5 unexplained cr of 52 turn −1 into +4, and the report calls them small |
| [806] | none | Fixed length and cutoff, look-backs of at least 7 days for each period, lowest cash, events after the end, what was settled by the cutoff and what was seen and not said | Forward | 100 at the start, 152 at the end, 4 in between |
| [902] | Shares are capital, notes are debts | Shares count when paid for. What must be paid back even after a loss is a debt. Own shares are no asset, also when two groups hold each other's. What was ever paid out stands beside what was ever earned | Opening. Take own and unpaid shares out of the assets | Two groups buy shares of each other for 500 cr, and each shows 500 cr more |
| [904] | Four kinds of support, kept apart | Also who checked, and of which kind they are | Shown only | "Checked", says the report, and the checker is the issuer's second pilot |
| [1001] | Register of work | Standing services. Aim, goals and end date before the work, what was reached before beside the goal, relabeling with a date | Forward | A goal written after the result is always met |
| [1003] | Permission, spending and payment apart | Also payments to the officer who answers for them | Shown only | `pilot-2` approves 12 cr for `pilot-2`, and nobody asks |
| [1004] | Report estimated opportunity cost | Only whoever estimates it prints it, beside the hours | Shown only | 6 hours at an invented 4 cr turn +12 cr into 12 − 6 × 4 = −12 cr |
| [1007] | Explain material differences | Those above the limit of the policy | Shown only | Whoever lost the 30 cr calls them small |
| [1009] | none | What each member put in, took out, holds and disputes | Shown only | A pilot leaves and nobody knows what is theirs |
| [1100](#1100--verification) | Keep kinds of assurance apart | Claims with a bridge to public counters, verdicts, premises, coverage, seal, matching | Shown only | "Checked" can mean one number or all |
| Annex A | none | Event finder | Forward | Two readers book the same prize ship in two ways |
| Annex B | none | Chart | Opening, see [107] | See [107] |

### Still in force from draft 0.2

- For a first comparison of capital claims ([901] to [904]), reconcile opening holdings, principal, arrears and missing records with the earlier close. Never fill in a missing owner or debt with zero. Organizations without such claims need not change anything.
- For faction books ([1001] to [1008]), establish the opening work, positions and open contracts in the declared game version. Keep the gap where an earlier source lacks an assignment or a cost.

[101]: #101--boundary
[102]: #102--rights
[103]: #103--units
[103.2]: #1032--rounding
[104]: #104--elements
[105]: #105--source-of-funds
[106]: #106--moves-and-cells
[107]: #107--the-standard-chart
[108]: #108--six-dimensions
[201]: #201--evidence
[202]: #202--time-and-cutoff
[203]: #203--unexplained-differences
[204]: #204--corrections
[205]: #205--events-in-one-tick
[206]: #206--freshness
[207]: #207--epochs-resets-rollbacks-and-new-versions
[301]: #301--sales-and-services
[302]: #302--orders-escrow-and-advances
[303]: #303--buying-and-the-cost-of-a-pool
[304]: #304--goods-won-by-work
[305]: #305--jobs
[306]: #306--stock-for-use-and-stock-for-sale
[307]: #307--ships-stations-and-facilities
[308]: #308--goods-on-the-way-and-freight
[309]: #309--losses-and-insurance
[310]: #310--loans-deposits-and-guarantees
[311]: #311--tax
[312]: #312--contributions-gifts-and-support
[313]: #313--treaties-permits-access-and-discoveries
[314]: #314--duties-that-run-with-time
[315]: #315--fines-bounties-and-seizures
[316]: #316--promises-and-exposures
[317]: #317--dealings-inside-the-group-and-with-friends
[318]: #318--nothing-sits-still
[401]: #401--shared-constraints
[402]: #402--explaining-a-change
[403]: #403--independent-price
[403.1]: #4031--sharing-by-price
[404]: #404--the-lowest-price-to-sell-at
[500]: #500--statement-of-replacement-and-growth
[501]: #501--declare-the-baseline-before-scoring-it
[502]: #502--reconcile-physical-stock
[503]: #503--price-a-feasible-plan
[504]: #504--test-funding
[505]: #505--test-expansion
[506]: #506--what-the-replacements-use-up
[507]: #507--exposure-to-one-raid
[508]: #508--how-long-it-lasts
[601]: #601--financial-position
[602]: #602--performance
[604]: #604--changes-in-net-assets
[605]: #605--replacement-and-growth
[606]: #606--notes-and-exceptions
[607]: #607--destinations-and-outcomes
[608]: #608--what-may-be-withheld
[609]: #609--one-page-for-one-pilot
[705]: #r705
[707]: #r707
[801]: #801--closing
[802]: #802--decision-rights
[803]: #803--rule-changes
[804]: #804--adoption-proposal
[805]: #805--materiality
[806]: #806--an-honest-calendar
[901]: #901--identity-and-rights
[902]: #902--recognition
[903]: #903--reconciliation-and-funding
[904]: #904--assurance-and-publication
[1001]: #1001--responsibility
[1002]: #1002--journal-and-control-accounts
[1003]: #1003--appropriations-and-spending
[1004]: #1004--rollup-and-allocation
[1005]: #1005--open-contracts-and-custody
[1007]: #1007--completion-and-close
[1008]: #1008--rolling-up-without-counting-twice
[1009]: #1009--members
[1101]: #1101--claims
[1102]: #1102--four-verdicts
[1104]: #1104--premises-have-names
[1105]: #1105--the-edges-of-a-period
[1106]: #1106--coverage
[1107]: #1107--seal-and-samples
[1108]: #1108--two-parties-compare-their-books
