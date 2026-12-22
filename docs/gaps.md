# Register of gaps

Every hole found in [the standard](../STANDARD.md) while writing draft 0.3, who it hurts, and where it was settled. The reasons and the options that lost are in the [rationale](rationale.md).

```mermaid
flowchart LR
  A["Read the standard as<br/>accountant, player,<br/>implementer, cheat"] --> H["A hole"]
  B["Read every public<br/>game guide and command"] --> H
  C["Read the formats,<br/>the code, the cases"] --> H
  H --> S["settled:<br/>a rule in the text"]
  H --> R["refused:<br/>no rule, with a reason"]
  H --> O["open:<br/>nobody can settle it now"]
  S --> N["needs code<br/>or a format"]
```

| Status | Means | Count |
|---|---|---:|
| settled | The text decides, and nothing else is missing | 573 |
| settled, needs code | The text decides. A program or a page does not do it yet, or does it differently | 62 |
| settled, needs a format | The text decides. A file has no field for an input or an output | 73 |
| refused | No rule, on purpose | 21 |
| open | Nobody can settle it with what is known | 9 |

In each table below, rows that still need something come first. The settled ones stand in the fold.

## Known from the start

| Id | Hole | Who is hurt | Rule | Section | Status |
|---|---|---|---|---|---|
| K05 | "Verified" can mean anything | Lender, buyer | Claims, four verdicts, named premises, coverage | [1102], [1104], [1106] | settled, needs code |
| K10 | Normal capacity has no formula | Reader of a margin | Fixed cost ÷ normal runs. The rest is idle. No normal: all is upkeep | [305] | settled, needs a format |
| K18 | The world is reset | Everybody | Close the epoch, count, bridge. Never add two epochs | [207] | settled, needs a format |
| K19 | Which pilots belong to the group? | Lender, members | Decides and keeps, both, with dates. List who is left out | [101] | settled, needs a format |
| K21 | One raid could end the group | Lender, members | Cost to replace each place, less cover, less cash | [507] | settled, needs a format |
| K23 | Replacements use up things themselves | Leader | Runs from net output and the chain's own use | [506] | settled, needs code |
| K26 | What may be hidden? | Reader, issuer | A list of what may and what may not, and a line for what is | [608] | settled, needs a format |

<details><summary><b>19 more rows, all settled</b></summary>

| Id | Hole | Who is hurt | Rule | Section | Status |
|---|---|---|---|---|---|
| K01 | Every issuer uses other accounts | Anyone who compares two reports | One chart. An account outside it is an error | [107], Annex B | settled |
| K02 | Records say how much, not where, what for or who | Leader | Six dimensions. Missing is shown as missing | [108] | settled |
| K03 | "Debit and credit" do not say what paid for what | Implementer, leader | The move: one amount, one cell to one other cell | [106] | settled |
| K04 | No statement says where things went and what came of it | Leader | Eleven ends, purposes with verdicts, leaks | [607] | settled |
| K06 | A count changes and nobody knows why | Reader | Book it as unexplained at the time of the count. Recipes may explain it | [203], [305] | settled |
| K07 | Evidence explains part of an open line | Implementer | Clear that part. The rest keeps its age. Oldest first | [203] | settled |
| K08 | What does mined ore cost? | Reader of a margin | The trip is a lot. Its cost is shared over what it brought | [304] | settled |
| K09 | What do by-products cost? | Reader of a margin | Same sharing rule as a trip | [305] | settled |
| K11 | Idle pilots are invisible | Leader | Hours sum to the period. Not recorded is not idle | [108] | settled |
| K12 | Goods between two places belong nowhere | Partner, reader | Own goods on the way, same cost, freight in is cost, freight out is expense | [308] | settled |
| K13 | Scope of cost pools is free | Reader | One pool per item and place, or per item. Once per epoch, printed | [303] | settled |
| K14 | Rounding is "stated", not defined | Implementer, partner | Running totals, nearest, halves up | [103.2] | settled |
| K15 | Events in one tick have no order | Implementer | In before out, one average, makers first | [205] | settled |
| K16 | Goods whose cost nobody knows | Buyer, leader | Unpriced units travel with the pool. Margins become "at most" | [303], [607] | settled |
| K17 | Wear of things with no known life | Reader | No checkable rule, no wear. Show repair bill and losses of the kind | [307] | settled |
| K20 | Tokens and dollars | Leader, operator | Own units, by purpose, never turned into credits | [103] | settled |
| K22 | "Could change a decision" is not computable | Implementer, reader | Verdicts at both ends of each gap, one by one and together | [805] | settled |
| K24 | Old evidence looks like new | Reader | An age limit. Stale evidence decides nothing | [206] | settled |
| K25 | Two groups cannot compare their books | Partners | Match by game id, four answers, dated disputes | [1108] | settled |

</details>

## Two careful readers book it differently

| Id | Hole | Who is hurt | Rule | Section | Status |
|---|---|---|---|---|---|
| R30 | Only an interval of time is known | Implementer | Latest moment, and a list of edge items | [202] | settled, needs a format |
| R54 | Events at one moment feed each other in a circle. By name alone, 10 ore would be found that nobody had | Implementer | Begin with one whose goods are there, then by entry id. Listed, with costs marked `estimated` | [205] | settled, needs code |
| R57 | Money that a pilot inside may keep: a cost or an own transfer? | Members | Pay. A cost when earned, a debt until they take it | [314] | settled, needs a format |
| R75 | Two programs find two plans for one station and give two verdicts | Lender, implementer | The plan stands in the report. A program follows and prices it. Without one: buy at the place itself | [503], [501] | settled, needs a format |
| R78 | How much does one service use up? | Implementer | An input of its own. Without it, the use that was observed | [501], [508] | settled, needs a format |
| R86 | One filter lasts ten cycles. Is the use per cycle 0 or 1? | Implementer | Neither. Two whole numbers, and only the answer is rounded | [508] | settled, needs a format |

<details><summary><b>93 more rows, all settled</b></summary>

| Id | Hole | Who is hurt | Rule | Section | Status |
|---|---|---|---|---|---|
| R01 | Bundle in which one promise has no price | Buyer of shares | Price, else cost, else wait | [301] | settled |
| R02 | When does a speed bonus or tip count? | Reader | When its amount is fixed | [301] | settled |
| R03 | Is the buyer's market fee a cost of the goods? | Reader of a margin | Yes. The seller's fee is an expense | [303] | settled |
| R04 | Does a buy order set aside the fee too? | Implementer | Yes, fee and tax | [302] | settled |
| R05 | Is escrow that comes back a gain? | Reader | No. It is your own money | [302] | settled |
| R06 | Profit on a barter | Reader | None. What you get costs what you gave | [303] | settled |
| R07 | Freight between own stations: cost or expense? | Reader | Cost of the goods. What comes back costs no more than when it left | [308] | settled |
| R08 | May a write-down be taken back? | Reader | Never. The gain shows at the sale | [306] | settled |
| R09 | Write-down when bids cover only some units | Lender | Only the covered units. The rest is printed as not tested | [306] | settled |
| R10 | Is an own wreck still an asset? | Reader | No. Anyone may loot it | [309] | settled |
| R11 | Insurance: count it at the loss or at the payment? | Reader | When paid, or when a policy in force makes it certain | [309] | settled |
| R12 | Dismantling returns a part of what was built | Reader | The part returns at the cost it went in with. The rest is a loss | [307] | settled |
| R13 | One price buys a station with everything in it | Buyer, seller | Share by independent price, else material cost, else unpriced | [307] | settled |
| R14 | Founding fee: asset or expense? | Reader | Part of the station. Lost when the station goes | [307] | settled |
| R15 | When is a captured ship an asset, and at what cost? | Reader | When delivered. It costs what the trip cost | [307] | settled |
| R16 | Is fuel used at departure or on arrival? | Implementer | At departure, because the game takes it then | [306] | settled |
| R17 | First crew and replacement crew | Reader | First crew is part of the ship. Replacements are upkeep | [307] | settled |
| R18 | A mine in space: stock or used? | Reader | Used when laid | [306] | settled |
| R19 | Rent debt that ends without payment | Lender | One-time gain, never a lower cost | [314] | settled |
| R20 | Fine assessed and fine collected differ | Reader | What is collected. The rest is a note, unless it stays a debt | [315] | settled |
| R21 | When is a bounty a debt? | Lender | From the deed | [315] | settled |
| R22 | Tax: when, how much, and what of old losses? | Lender | At each close from the game's estimate. Old losses are a note | [311] | settled |
| R23 | A gift from a friend | Buyer of shares | Capital, never income | [312] | settled |
| R24 | Dues, tribute and patrons | Reader | From the own circle: capital. From others: support | [312] | settled |
| R25 | A Reserve bonus hidden inside a payment | Reader | Support, split off. If the receipt does not show it, say so | [301], [312] | settled |
| R26 | A citizenship fee that may come back | Implementer | Restricted until granted or refused | [302] | settled |
| R27 | A member pays a bill of the group | Members | Debt if agreed before, else a contribution | [101] | settled |
| R28 | A pilot joins or leaves with ships and cash | Members | Contribution and distribution at carrying amount | [101] | settled |
| R29 | Which of several withdrawals gets the odd cent? | Implementer | Entry id decides | [103.2] | settled |
| R31 | An entry has no time | Implementer | Not in the totals, listed, does not stop the close | [202] | settled |
| R32 | Two records of one event disagree | Implementer | Book what both support. The rest is unexplained | [201] | settled |
| R33 | The order of explaining a change is free | Reader | Six steps in one order | [402] | settled |
| R34 | A cancelled job gives back a part | Reader | What comes back keeps its cost. The rest is waste | [305] | settled |
| R35 | Interest inside a period | Lender | By time passed ÷ term | [310] | settled |
| R36 | A fee to sign a treaty | Reader | Cost at once, because the partner may leave | [313] | settled |
| R37 | Late evidence: when must the old report be issued again? | Reader | When it changes a verdict or is material | [204], [805] | settled |
| R38 | Two ships carry one passenger | Implementer | The ship that arrives earns the fare | [301] | settled |
| R39 | Goods handed out by a mission | Implementer | Held for others | [304] | settled |
| R40 | A debt worked off | Reader | The debt cancelled is the price of the work | [301] | settled |
| R41 | A tamed herd: what does milk cost? | Implementer | Feed and care go to the products of the cycle | [305] | settled |
| R42 | Drones and beacons: goods or equipment? | Implementer | Equipment from launch until lost or picked up | [307] | settled |
| R43 | A trip earns credits and brings goods | Reader of a margin | Credits share the cost with their own amount | [304] | settled |
| R44 | A sale of ore that a mission also paid for | Reader | One event, one entry, all evidence linked | [201] | settled |
| R45 | Is a bond that can be redeemed for credits cash? | Lender | No. Only credits are cash | [601] | settled |
| R46 | Property tax for a week that crosses the close | Reader | By days | [311] | settled |
| R47 | The fee for a shipment: goods, freight or loss? | Implementer | It waits with the shipment and shares its fate | [308] | settled |
| R48 | A trip to fetch cargo from an own wreck | Reader | A cost of its own. The cargo returns at the cost at which it was lost | [309] | settled |
| R49 | A claim that was written off is paid after all | Lender | A recovery | [310] | settled |
| R50 | A gift to somebody nobody classified | Leader | Aid, a cost. Only owners and related parties get distributions | [312] | settled |
| R51 | Products made from inputs of unknown cost | Reader of a margin | They take the largest unpriced share of the inputs, rounded up | [305] | settled |
| R52 | Outsiders pay fees, tolls, repairs or fuel at an own station | Leader | A service or a sale. From own pilots it is a transfer | [301], [317] | settled |
| R53 | The life of an asset is estimated again | Reader | Start again from the carrying amount and the life that is left | [307] | settled |
| R55 | A ship is bought. Does the count of hulls end there? | Leader | No. It is counted as "in service" and carried at cost | [307], Annex B | settled |
| R56 | A profit changes. Is it the price or the cost? | Reader | Price first, unit cost after it | [402] | settled |
| R58 | A mine whose ore goes to another purpose: does it pay? | Leader | It `feeds`, if all its cost went on with the ore. Judge the purposes it fed | [607] | settled |
| R59 | Goods handed to somebody who may never pay | Buyer of shares | Sold, once the amount is fixed. At worst the money never comes, unless the party has paid as much in all | [301], [805] | settled |
| R60 | Which surplus decides, with or without support? | Lender | The one without | [504], [505] | settled |
| R61 | No independent price: may a rule use something else? | Implementer | Only where the rule names it, and printed | [403] | settled |
| R62 | How many entries of a short journal must a verifier see? | Verifier | Drawn without repeats: 19 of 20, 45 of 100, never more than 59 | [1107] | settled |
| R63 | Summing like events can hide their order | Implementer | Only if nothing else touched those cells in between | [201] | settled |
| R64 | A trip brings credits, and goods of which some have no price | Implementer | The goods without a price take no cost and are unpriced | [304] | settled |
| R65 | Is a sale to somebody unknown worse than one to a known friend? | Everybody who trades on an exchange | At its worst an unknown party is a friend, never less. At the independent price its deals count | [101], [607], [805] | settled |
| R66 | A group ends, or two become one | Members, lender | A last report. What people take over is a distribution, what nobody takes over is a loss, and what the leader was handed for the others stays a debt. Joining works as for one pilot | [101] | settled |
| R67 | A shop spent 50 cr to take in 20 cr. Its goods have no price, so one reader calls the loss open | Leader | Without a limit on one side, take the answer that holds beyond every number. A sure "no" stays "no" | [805] | settled |
| R68 | A lamp is made of wire at a known cost and a crystal without a price. At worst, does it cost the ask of the crystal, or of a lamp? | Reader of a margin | The ask of the input that had no price. The known part of the cost stays | [805], [305] | settled |
| R69 | A rule needs an input that nobody has, and does not say what then | Implementer | One table for every rule: shown, left open or refused, never zero | Front page, [606] | settled |
| R70 | A loan without written terms | Lender | No interest and no due date. Its age runs from the last outside evidence | [310], [318] | settled |
| R71 | Nobody can show who may end a right | Reader | A test that nobody can show is failed | [313] | settled |
| R72 | A facility may have been paused, and nobody wrote it down | Lender | A pause that no record shows did not happen. The rent is owed | [314] | settled |
| R73 | Nobody stated what a promise could cost at worst | Lender | Say so beside the sum | [316] | settled |
| R74 | What does one raid cost where a thing has neither a price nor a cost? | Leader | It is named beside the sum | [507] | settled |
| R76 | A plan fails. Is the group physically short? | Lender | Only if all known sources together cannot keep the floors in time. Else unknown | [503], [505] | settled |
| R77 | Which inputs must be fixed before the period? | Implementer | Service, its use, deadlines, floors and step. Stock, offers, capacity, payments and plan are known at the close | [501] | settled |
| R79 | What are "usual losses" in a plan? | Implementer | Losses in at least two of the last three periods: at least their average, also in a quiet one | [503], [602] | settled |
| R80 | The largest step of growth that can be paid needs a search | Implementer | One declared step is tested like the baseline | [505], [501] | settled |
| R81 | How long is a cycle, and how much does one use? | Implementer | The baseline says it, else it is the period. The higher of scheduled and observed use counts, and only the answer is rounded | [501], [508] | settled |
| R82 | Two trades without a name: a round trip? | Implementer | Not matched. Both stand among the unknown parties already | [317] | settled |
| R83 | Which text says who was a friend and what the goals were? | Verifier | The policy. The seal fixes it together with the report | [1107] | settled |
| R84 | A gap is seen on day 2. The receipt that explains it only says that it was written on day 5 | Implementer | The event happened at the latest when the gap was first seen | [203], [202] | settled |
| R85 | A store of ours is read for the first time on day 3. Is its content found, or was it there all along? | Implementer | A first count completes the opening. It is never income | [203], [101] | settled |
| R87 | What a reserve brought is no repeatable collection, and the plan still has to replace the reserve. The same goods count twice against the group | Issuer | The plan brings back what was sold or lost. So its price or its insurance counts as well, also on a one-time line | [504], [503] | settled |
| R88 | Rent that is still owed counts twice: as a cost of each cycle and as a debt that is due. Water bought on credit too | Issuer, implementer | A debt for a cost or a step of the period does not count again. When a bill is paid changes nothing | [504] | settled |
| R89 | "Whatever else the plan does not cover" takes in a new facility | Implementer | Running costs besides goods, by the other side of the move | [504] | settled |
| R90 | One trip brings water for the guests and fuel for the rescue ships. Which of the two pays for it? | Implementer, leader | Neither. What serves several stands with the whole group, and the group has a verdict of its own | [500], [504] | settled |
| R91 | Goods were moved from one own place to another. Must the plan bring them back? | Implementer | No. Floors hold at their places, the old amounts for the group as a whole | [503] | settled |
| R92 | How does a program add up "all known sources together"? | Implementer | For each floor, every source as if no other floor needed it. Only if that is too little is the shortage proven | [503] | settled |
| R93 | Until when do payments count? The horizon has no date | Implementer | Until the last deadline of the baseline | [504] | settled |
| R94 | The average of three losses is paid on top of the loss that the plan makes good already | Issuer | Only what the average is above the loss of this period | [503] | settled |
| R95 | A gift paid for a new ship. Does the counted cash have to last, or the cash as it would be without the gift? | Issuer, implementer | The counted cash, wherever it came from. Only the surplus leaves support out | [504] | settled |
| R96 | Bids reach for 4 of 10 pearls. Do the pearls have a price? | Implementer | The 4 do. The other 6 stand among the things without one | [403.1], [403] | settled |
| R97 | A trip carries own crates that nobody bids for, beside lamps with a price. What do the crates pay for the trip? | Implementer | Their old cost stands in for a price | [403.1], [308] | settled |
| R98 | Crates come back from a shelf on which dearer ones lay. Is the dearer price freight? | Implementer | No. Only what trips have added | [308] | settled |
| R99 | Is a pilot who sits at a station waiting or idle? | Leader | Waiting has a cause with a name. Without one it is idle | [108] | settled |

</details>

## The game does it, the standard did not

Every command of the public API description of 21 December 2026 was held against the event finder: 236 commands, of which 115 change something. M38 to M46 came out of that.

| Id | Hole | Who is hurt | Rule | Section | Status |
|---|---|---|---|---|---|
| M36 | The action log does not name the other side of a fill | Reader | The answer, the notice and the public list do. Save the name. Without one the party is `unknown` | [317], [201] | settled, needs code |
| M44 | The game counts every wallet at the start of each UTC day, and nobody used it | Everybody | That is a count, and it is free | [201], [609], [806] | settled, needs code |
| M47 | Whoever owns a station insures the freight posted there, and nobody told the treasury | Leader, lender | The cover is a guarantee: shown while the package is on its way, a cost when paid, a recovery when the carrier pays back | [310], [316] | settled, needs code |
| M50 | A tank or a store is full, and the plan pours more into it | Leader, implementer | Nothing holds more than the game lets it. The step that would is the one that fails | [503], [501] | settled, needs a format |

<details><summary><b>56 more rows, all settled</b></summary>

| Id | Hole | Who is hurt | Rule | Section | Status |
|---|---|---|---|---|---|
| M01 | The Galactic Reserve adds to prices, fares, freight and fuel | Leader | Support on its own line. A lower pump price is simply the price | [312], [303] | settled |
| M02 | A store is confiscated, the goods still exist | Lender | Same cost, goods with others, the holder named, with an age | [102], [318] | settled |
| M03 | Rent every 100 ticks | Lender | Finished cycles × rate, paid or not | [314] | settled |
| M04 | Paused, damaged or unfinished facilities pay no rent | Implementer | No charge by the game, no cost | [314] | settled |
| M05 | Shipping to yourself through the freight market | Reader | Own transfer. Outside fees stay | [308] | settled |
| M06 | Lost freight comes back after insurance paid | Partners | The payment becomes a debt | [308] | settled |
| M07 | A carrier owes cover + 10 %, at least 100 cr more, or a fixed sum without cover | Lender | Print the most it could cost | [316] | settled |
| M08 | An onboard refinery leaves no record | Implementer | A job from two counts and the recipe | [305] | settled |
| M09 | One carrier ship is lost with the ships of five owners | Partners | Each owner books its own loss. The carrier books its ship and what it owes | [102], [309] | settled |
| M10 | Circuit boards burned for every active member | Leader | Upkeep per cycle | [314] | settled |
| M11 | Company store sells to members at cost | Reader | Inside: transfer. Outside: related sale | [317] | settled |
| M12 | A ship from the garage goes to a pilot | Members | Inside: transfer. Outside: distribution | [312] | settled |
| M13 | Pilots and allies refuel for free | Leader | Transfer, or aid at cost. Received: unpriced | [312], [317] | settled |
| M14 | Detention for 24 hours | Leader | Waiting time, with its cause | [315] | settled |
| M15 | A new ship and 100 cr after a loss | Reader | Ship unpriced, credits a one-time grant | [312] | settled |
| M16 | Renting a facility out, paid ahead | Reader | Unearned until each run | [302] | settled |
| M17 | A shipyard keeps half of a cancelled order | Reader | Returned part is own money, the rest is waste | [302] | settled |
| M18 | A yard pays one price for a wreck and its cargo, the modules stay | Reader | The trip's cost is shared over what was sold and kept | [304] | settled |
| M19 | Recycling gives back about a third | Implementer | A job. What comes back takes the cost | [305] | settled |
| M20 | A fuel cell becomes fuel and a container | Implementer | A job without fees | [305] | settled |
| M21 | The server says "uncertain" | Implementer | Book nothing, list it. It is an open item, booked at the end where it hurts | [201], [805] | settled |
| M22 | A restart undoes events | Everybody | Reverse them. Time and tokens stay spent | [207] | settled |
| M23 | A version changes a recipe in the middle of a job | Implementer | Book what the server really takes and gives | [207], [305] | settled |
| M24 | A version swaps buildings for credits and goods | Reader | The new things take over the old cost | [207] | settled |
| M25 | Rent is forgiven for everybody | Reader | One-time gain | [314] | settled |
| M26 | Intel and advice are sold as text | Reader | A service, when delivered | [301] | settled |
| M27 | Materials given to station repairs or an empire | Leader | Aid at cost | [312] | settled |
| M28 | A robbery leaves no public record | Partner | A loss needs the private log. Without it: missing | [309] | settled |
| M29 | A captured ship leaves no wreck and pays no insurance | Implementer | All of it is lost | [309] | settled |
| M30 | The action log keeps 30 days | Everybody | Save receipts first. A lost receipt makes an entry asserted | [201] | settled |
| M31 | Public "total wealth" is not net assets | Reader | Another question. Never compared | [400] | settled |
| M32 | A berth or permit with an end date | Reader | Asset, used up by its end date | [313], [307] | settled |
| M33 | Fines between factions are voluntary | Partner | Nothing until paid | [315] | settled |
| M34 | Unpaid tax turns into a bounty | Lender | One debt that changes its line | [315] | settled |
| M35 | Reputation, skill and standing are earned | Leader | Results in their own unit | [313], [607] | settled |
| M37 | Distress calls are paid by private agreement | Partner | By what was agreed: service or gift | [301], [312] | settled |
| M38 | Tolls, tows and payments for safe passage | Reader of a margin | A fee of the trip they belong to. For whoever is paid it is a service | [304], [301] | settled |
| M39 | A licence to build one ship design has no end date | Lender | An asset by the four tests, without wear. The empire's share of each ship is part of the cost of that ship | [313] | settled |
| M40 | The arena gives a beaten ship back | Implementer | No loss. What was fired and burned is used | [306], Annex A | settled |
| M41 | A ship's generator feeds a station, and nobody pays | Leader | Upkeep at an own station, aid at any other | [314], [312] | settled |
| M42 | Another faction fines you, and nobody can collect it | Lender | Nothing until you pay. Then a penalty | [315] | settled |
| M43 | A mission pays less than it promised | Reader | The revenue is what was paid. The rest is no claim | [301] | settled |
| M45 | A mobile base sets fuel aside before it jumps, and an engine burns fuel to move a station | Implementer | Set aside until it moves, then used | [302], [306] | settled |
| M46 | An empire or a landlord takes a facility away | Lender | A loss, with the cause "seizure" | [315] | settled |
| M48 | A job that runs on board is lost with its ship | Implementer | What is in it is lost like the cargo | [309] | settled |
| M49 | A cancelled commission gives back parts, not only credits | Implementer | The parts are stock at what the yard paid for them | [302] | settled |
| M51 | An officer cuts one order into ten, each below the ceiling | Members | The ceilings of the parts use up the ceiling above them | [1003] | settled |
| M52 | After a restart the credits of a purchase are back, and the goods are still there | Implementer, leader | The other side stays. What came back is a one-time grant, what went is a loss, if log and count show it | [207], [203] | settled |
| M53 | Most bids only hope for a bargain. On 21 December 2026 the best bid for 447 of 702 goods was below half of the lowest ask. The game's own [market page](https://spacemolt.com/market) leaves out what it calls predatory lowball orders | Everybody | Such a bid is no price | [403], [306] | settled |
| M54 | A pilot sells part of the ore on the way home. Has the trip landed? If not, the sales count now, and the fuel stays an asset | Lender, implementer | It lands when the first goods leave the ship, when the round ends or when another order begins. The way home is the next trip | [304] | settled |
| M55 | A policy pays, its ship is captured, or a new policy takes its place. What becomes of the premium for the days that are left? | Lender, implementer | What comes back is own money. The rest is used up that day | [309] | settled |
| M56 | The rent at an empire station follows the cost of its power and life support, and the rate changes from day to day | Implementer | Each cycle counts at its own rate | [314] | settled |
| M57 | A berth, a cover or an option is paid ahead. When is it earned? | Implementer | As the time passes, just as the buyer uses it up. Without an end, when nobody can call on it any more | [302] | settled |
| M58 | A loan pays for a station that is being built. Is the interest a part of the station? | Reader, lender | No. It is a cost of its period | [310] | settled |
| M59 | Whoever stays four weeks gets a hauler. When does it cost something? | Implementer, members | It is earned day by day. If the pilot leaves before, what was earned is a contribution, because nobody paid for the work | [314], [312] | settled |
| M60 | A pilot borrows 100 fuel, burns 40 and gives back 100. Whose fuel was it, and what did it cost? | Implementer, lender | It is held for others. What is used was bought on credit at the independent price. What it costs to give back more than that is another cost | [310], [301], [317] | settled |

</details>

## A cheat with a clean report

| Id | Hole | Who is hurt | Rule | Section | Status |
|---|---|---|---|---|---|
| C03 | Own station's price list as "the market" | Lender | Own prices never count | [403] | settled, needs a format |
| C07 | A goal written after the result | Leader | Printed as such. It cannot support `serves` | [1001], [607] | settled, needs a format |
| C15 | Loss-making pilots left out of the group | Buyer of shares | Who is left out, why, and what passed between you | [101], [608] | settled, needs a format |
| C19 | The bad line is "confidential" | Reader | Totals, gaps and related dealings can never be withheld | [608] | settled, needs a format |
| C24 | The baseline is lowered until the verdict is good | Lender | Set before the period. Changes are printed and earn nothing | [501] | settled, needs a format |
| C26 | Normal capacity set low to push rent into goods | Reader | Dated, with a reason, never below the runs done, and never below the average of the last three periods | [305] | settled, needs a format |
| C32 | Three friends trade to make a market price | Lender | Three pairs, none related. What remains is open: see O01 | [403] | settled, needs a format |
| C42 | The report leaves out sales that the public files show | Buyer of shares | The least that was left out is printed | [1106] | settled, needs a format |
| C57 | The end of an order moves every week, so it is never late | Leader | The date set before the work counts. Without one, 30 days | [1001], [607] | settled, needs a format |
| C65 | A group leaves its debts behind and starts again under a new name | Lender | If most of its pilots came from one other group, the report names it, its last report and its debts | [101] | settled, needs a format |
| C68 | Three friends trade one unit each, then one of them bids for a thousand | Lender | Their orders count only for as many units as they traded | [403] | settled, needs a format |
| C76 | The plan flies ten ships at once, and the group has one pilot. Or a ship leaves from where it is not, or carries more than its hold | Lender | A step takes its pilot, ship, room and slot where it starts, and gives them back where it ends | [503], [401], [501] | settled, needs a format |
| C83 | A price that nobody can show makes a friend's price look fair, or saves a stock from its write-down | Lender | A price without a record does not count | [403] | settled, needs a format |
| C86 | Work that was to earn loses money, and afterwards its aim is called `serve` | Leader | What is set or changed afterwards is printed as such and cannot support `serves` | [1001], [607] | settled, needs a format |
| C89 | Holders are paid with the money of the next holders | Buyer of shares | All that was ever paid out stands beside all that was ever earned | [902], [606] | settled, needs a format |
| C91 | An officer gets shares for a cent. A week later outsiders pay 5 cr | Buyer of shares | Each issue with its number, its price and whether the buyer is related | [902], [317] | settled, needs a format |
| C95 | A report says that it follows this standard, and leaves out the rule that hurts | Lender | It names every rule it departs from, with the reason and the effect. If it does not, it does not follow the standard | [801], [600] | settled, needs a format |
| C97 | A report shows only the station that did well | Lender, buyer of shares | It says so in its first line, treats the rest as related, and prints the result and net assets of the whole | [101] | settled, needs a format |
| C98 | "Checked", says the report, and the checker is the issuer's second pilot | Lender | The checker is named with their kind. The word of a friend counts like the issuer's own | [904] | settled, needs a format |
| C99 | A good week books losses in advance, and a bad week takes them back | Buyer of shares | Nothing is booked for what may still happen. A write-off is as high as its rule says | [104], [805] | settled, needs code |
| T03 | A friend is called independent until the day after the deal | Lender | In the 7 days before and after a tie everybody is `unknown`, and at worst a friend | [101], [805] | settled, needs a format |
| T19 | The policy calls every friend `independent`, and no test for friends applies | Lender | Nobody is independent without a record that shows it | [101] | settled, needs a format |
| T20 | The good deals of a pilot are the group's. The bad ones are called private afterwards, or the other way round | Buyer of shares, members | Private is only what a record from before the deal says | [101], [1101] | settled, needs a format |
| T29 | A goal is written after the work and dated before it | Leader, lender | What says it was set before the last cutoff must stand in the policy under the last seal | [1107], [1001] | settled, needs a format |
| T36 | A report calls its plates "price not tested" and shows no loss, although others paid half of their cost that very day | Buyer of shares, lender | What others paid is public. A verifier prints the price that was left out, and the test with it | [1106], [403] | settled, needs a format |
| T37 | A friend does not sell the dear ship. The friend gives it, with a receipt for 500 cr. Others offer such ships for 90 cr | Lender | What a friend brings in is tested like what a friend sells | [805], [101] | settled, needs code |
| T38 | The policy cannot call a friend `independent` any more, so it calls the friend a station of the game | Lender | Every kind that counts as an outsider needs a record that shows it | [101] | settled, needs a format |
| T40 | A friend gets 500 cr for help with a job. The plates for own use then stand at 52 cr each, and others ask 8 | Lender | What the group made is tested against the independent price too | [805], [403] | settled, needs code |
| T41 | An officer pays a friend 500 cr for a ship that others offer for 90. The report says that the week earned 20 cr, and nothing about this answer is in doubt | Buyer of shares, members | At worst what a thing cost above the independent price was a cost of the period in which it came in | [805] | settled, needs code |
| T42 | A friend sells 10 crates for 500 cr. The group swaps them with Vega for a hauler, and the hauler comes from somebody without a tie | Lender | Only credits that an independent party took for the thing itself are beyond doubt | [805], [403] | settled, needs code |
| T45 | New books every week. The dear ship, the old claim and the losing order of last week have no past any more | Lender, leader | One epoch has one set of books. Where older ones are gone, the report says since when these run. A dear thing in an opening is tested | [207], [606], [805] | settled, needs a format |
| T49 | The same 10 crates go to Borealis three times. The order to bring 30 `serves` | Leader | What is undone within the idle limit is no result | [607] | settled, needs a format |
| T51 | A friend promises 900 cr if Aurora falls, and the exposure shrinks from 980 cr to 80 | Lender | Insurance counts only from somebody without a tie | [507] | settled, needs a format |
| T61 | Lantern lends an independent customer 500 cr, and the customer pays 500 cr for plates that cost 80 cr. No price is a friend's price, nothing comes back, and 420 cr of profit are certain | Lender, buyer of shares | At worst the customer paid with the group's own money, as far as it still holds some | [805] | settled, needs code |
| T66 | Recruiting gives newcomers credits, and they spend them in the shop. The shop `pays`, and the leader builds a second one | Leader | At worst the shop sold for the group's own money. The group as a whole stands the same either way | [805], [607] | settled, needs code |
| T68 | Somebody types a cheap purchase in two halves. Without one of them the shop still pays, and without both it loses 50 cr | Leader, implementer | All open items together go in rounds. What hurts is turned at once, until nothing gets worse. What each one changes alone is never added up | [805] | settled, needs code |
| T70 | A friend sells the shop ten water for 10 cr, and the water is gone. So little was lost that the shop `pays`, though others ask 100 cr for it | Leader, lender | What a friend sold too cheap counts at the independent ask, whether it was sold, used or lost | [607], [805] | settled, needs code |
| T71 | The shelf is empty. Somebody types that the shop bought ten water for 1 cr, and the shop sells them for 50 cr. It is sure to `pay`, though others ask 60 cr | Leader, lender | Without that purchase the water came in without a price, and at worst it cost what others ask | [805], [203] | settled, needs code |
| T72 | On the last day a friend sells the group a hauler for 10 cr, and Vega buys it for 480 cr. Others ask 500 cr for such ships. The report says that the assets cover every debt, and nothing about the friend | Lender | What a friend gave up on a price is tested like what a friend paid, once the thing is sold, used or lost | [805], [403] | settled, needs code |
| T73 | The shop earns 20 cr and lends a friend 80 cr. The statement is sure that the period added to net assets and that the shop `pays`. The flow report is not | Leader, lender | At worst such a loan was a gift, on the day when it was given and by the purpose that gave it | [805], [310] | settled, needs code |
| T74 | Somebody types that the group has paid 100 cr of its debt. The debt is gone from the books, and the money from the till | Lender | At worst the debt is still there, and the money is gone | [805], [310] | settled, needs code |
| T78 | Two pilots of one faction sell each other 1,000 plates just below the lowest ask. Neither has a tie to the group, so the group's own plates seem to be worth that | Lender | All pilots on one public roster are one party. What they pay each other is no price | [101], [403] | settled, needs a format |
| T79 | The shop sells ten plates to one pilot of Vega and buys ten back from another one for more. The list of parties that did both names neither | Lender, buyer of shares | An organization stands there on one line. Both deals stand (N21), and stock that came back too dear is tested | [101], [317], [306] | settled, needs a format |
| T87 | The plan flies a hauler that nobody has, and the station seems to keep itself | Lender | A pilot is there if they are inside, a ship or a facility if it was counted, and what is hired if a record shows the deal | [501], [503], [203] | settled, needs a format |
| T92 | Vega pays the shop 200 cr for plates that others would take for 50, and two days later sells Lantern a hauler for 240 cr that others offer for 100. Vega is independent, so both prices stand, and the shop surely `pays` | Lender, buyer of shares | At worst the smaller of the two excesses only went to and fro | [805], [317] | settled, needs code |
| T94 | The shop buys ten plates from a partner for 210 cr and sells them back for 200. An officer types that the purchase never was, and names its own receipt. Now the shop has +100 cr and surely `pays` | Lender, buyer of shares | At worst the purchase stands, and the two deals undo each other again | [204], [805], [317] | settled, needs code |
| T96 | Vega supports the shop with 60 cr. 50 cr of it go back by way of the mine, which buys water from Vega and returns it for nothing. An officer types a sale in between. Now the support stands, and the shop `pays` | Lender, buyer of shares | At worst that sale never was, and the 50 cr were a loan | [805], [312], [317] | settled, needs code |
| T97 | A raid takes ten plates of the shop, and nobody says so. An officer types that they were sold, and a friend brings the money. Or the officer types that the watch used them. Every count fits, and the shop surely `pays`. With nothing typed at all the answer would be open | Leader, lender | Every count stands in every case. Without the typed entry it misses ten plates, so an entry that nobody can show makes no answer surer than silence | [805], [203] | settled, needs code |
| T98 | An issuer types six entries, and only three of them together show the loss. The rounds try every two, so the shop surely `pays` | Lender, verifier | The report says how many open entries meet where there are more than five. Whoever finds a worse combination has shown that the answer is open | [805] | settled, needs code |
| T99 | A job is to give 100 plates. 20 of them are done, and the pilot who takes them says nothing. The list still shows the job, so the report carries the cost of all 100 | Lender, members | What the list no longer shows as still to come is missing with its share of the cost, until somebody finds it | [203], [403.1] | settled, needs code |

<details><summary><b>148 more rows, all settled</b></summary>

| Id | Hole | Who is hurt | Rule | Section | Status |
|---|---|---|---|---|---|
| C01 | Wash sales with a friend | Buyer of shares | Related and unknown parties on their own lines | [317], [101] | settled |
| C02 | A round trip through a go-between | Buyer of shares | A go-between is related. The round trip is no sale | [317] | settled |
| C04 | Losses parked in jobs that never finish | Lender | Seven days without outside evidence, then write down | [318] | settled |
| C05 | Goods parked in a friend's locker | Lender | Still in the books, "with others", with an age | [102], [318] | settled |
| C06 | Costs moved to another purpose afterwards | Leader | A dated entry with a reason, first purpose kept, amount printed | [1001] | settled |
| C08 | Changing the cost pool when it helps | Reader | Once per epoch | [303], [803] | settled |
| C09 | Ending the period on a good day | Lender | Fixed length, periods touch | [806] | settled |
| C10 | A sale on the last day, undone on the next | Buyer of shares | Taken out if undone before the cutoff, listed anyway | [806], [317] | settled |
| C11 | Many gaps, each below the limit | Lender | Sums per line, party and kind, and all gaps at once | [805] | settled |
| C12 | Losses every week called one-time, help called sales | Buyer of shares | "Repeats" is computed from three periods. Support has a line | [602], [312] | settled |
| C13 | Sale stock renamed as supply to avoid a write-down | Lender | Undeclared is for sale. A change is dated and named | [306] | settled |
| C14 | Stock written up by a quote | Buyer of shares | Cost is what was paid. Quotes stand apart | [303], [400] | settled |
| C16 | An unexplained gain becomes income after a while | Lender | Waiting never makes income | [318] | settled |
| C17 | Claims and debts set off | Lender | Always in full | [104] | settled |
| C18 | Last week's count shown as a full tank | Lender | Stale is unknown | [206], [508] | settled |
| C20 | An old report is quietly replaced | Lender | Seals name the one before | [1107] | settled |
| C21 | The issuer picks the entries the auditor sees | Lender | Drawn from the seal and a later public value | [1107] | settled |
| C22 | Two friends confirm each other | Lender | Agreement of related parties shows nothing | [1108] | settled |
| C23 | Weights chosen to move cost to a by-product | Buyer of shares | Independent prices first, what they leave by units. No free choice. What the issuer thinks a thing is worth is no price | [403.1] | settled |
| C25 | A purpose looks good because its input was free | Leader | Unpriced input counts at what others ask for it. If the purpose then no longer pays, or nobody asks a price, the answer is `unknown` | [607], [805] | settled |
| C27 | Goods shipped to and fro, or in a circle through three places, to build up cost | Lender | What comes back to a place within the idle limit costs no more than when it left. The rest is freight | [308] | settled |
| C28 | Shared costs put on a purpose nobody looks at | Leader | Published driver and weights, "no purpose" shown | [1004], [607] | settled |
| C29 | Sales to a friend who never pays | Lender | Past due: idle test. Unknown payer: named | [310], [318] | settled |
| C30 | Entries without a time left out of the totals | Lender | Listed with amounts, and tested for materiality | [202], [805] | settled |
| C31 | "Management says so" next to proven numbers | Reader | Basis on every line. Assertion clears nothing | [106], [203] | settled |
| C33 | Debts left out | Lender | Partners compare. An outsider cannot see it: see O03 | [1108], [1109] | settled |
| C34 | An old entry is changed in place | Lender | The last report must come out again from what was known then. The new seal must hold every old entry | [204], [801], [1107] | settled |
| C35 | A loss is called "unfinished" for ever | Leader | Only while what is held could close the gap. Standing work never | [607] | settled |
| C36 | A purpose without a goal says that it serves | Leader | `unknown`, with its results | [607] | settled |
| C37 | Many small leaks are left out | Leader | One row with their number and sum | [607] | settled |
| C38 | A declared friend pays far too much, and the purpose "pays" | Buyer of shares | "At most", so `unknown`. The report also says what is left without friends | [607], [602] | settled |
| C39 | A goal is reached by results that nobody can show | Leader | A gap. If the goal needs them, the verdict is `unknown` | [607], [805] | settled |
| C40 | A list is missing from the notes, and nobody notices | Reader | Sixteen lists, each with its rule. An empty one says "none" | [606] | settled |
| C41 | The other side shows the deal and hides the amount | Partners | "Not shown" is an answer of its own. It never counts as agreed | [1108] | settled |
| C43 | Forty hours of work and no sale are called "quiet" | Leader | Whatever used hours is not quiet. It is a leak | [607] | settled |
| C44 | The exchange is named as the buyer, so nobody looks unknown | Reader | An exchange is a place. Without a name the other side is unknown | [317] | settled |
| C45 | A friend sells the inputs cheaply, so the purpose pays | Buyer of shares | Cost stays what was paid. Worked out again at the independent price, the margin is "at most". The answer without friends takes that price too | [607], [602] | settled |
| C46 | One false sale of 5,000 cr hides among 1,000 honest entries | Lender | Draw credits as well as entries. Then it is found as often as it is large | [1107] | settled |
| C47 | Two readers get two different seals for the same week | Lender | One place for the seal that everybody can see | [1107] | settled |
| C48 | An entry is shown, and its correction is kept back | Verifier | An entry is shown with its corrections | [1107] | settled |
| C49 | Five new lies hide behind 900 old entries that were checked before | Lender | Draw from what became known since the last seal | [1107] | settled |
| C50 | One side picks the public value after it has seen what it would draw | Lender | Name the value before it exists | [1107] | settled |
| C51 | Supplies are bought an hour before the close. Nothing is missing, so replacing them seems free | Lender | Purchases of the period are steps of the plan that are already done, at the price paid | [503] | settled |
| C52 | A low floor lets the stock above it pay for the service | Lender | The plan brings every stock back to where it stood. If it cannot, the group draws on its capital | [503], [505] | settled |
| C53 | An advance for next month makes this week look self-maintaining | Lender | Only what was paid for finished work and for things that left counts | [504] | settled |
| C54 | A cent of insurance in two earlier weeks makes 100 cr of this week "repeat" | Buyer of shares | Only a period with at least a tenth of the amount counts | [602] | settled |
| C55 | A loan to a friend is due in ten years, so nobody ever looks at it | Lender | A date counts for at most 30 days without evidence | [318] | settled |
| C56 | A friend pays back a cent a week, and the claim stays fresh | Lender | A payment is evidence only if it was all that was due | [318] | settled |
| C58 | Everything is declared "for use", so no price is ever tested | Lender | The word covers three periods of use, or the floor. The rest is printed as not tested | [306], [607] | settled |
| C59 | A station that already sells stays "under construction" and swallows running costs | Buyer of shares | It is ready when it first works | [307] | settled |
| C60 | Repairs are called improvements | Buyer of shares | An improvement raises a number that the game shows | [307] | settled |
| C61 | The issuer says that the operation needs no other cash | Lender | At least what the period paid for it | [504], [501] | settled |
| C62 | A loss is seen on day 8 and booked on day 10, after the report | Lender | The next report prints which corrections had been seen before the cutoff | [806], [202] | settled |
| C63 | Two groups sell each other different goods at twice their price, and both show a profit | Buyer of shares | Whoever both buys and sells is listed with both sums. At worst the smaller of the two excesses only went to and fro, see T92 | [317], [606], [805] | settled |
| C64 | Stock is sold to a friend over the close, with an agreement to take it back later | Lender | It was not sold. The money is a loan | [317], [310] | settled |
| C66 | 40 gravel in the hold take most of the cost of a trip, and the crystals look cheap | Buyer of shares | Known prices come first. What has no price takes only what they leave | [403.1], [304] | settled |
| C67 | A badge without a price in a bundle changes how the rest is shared | Buyer of shares | The same rule | [403.1], [301] | settled |
| C69 | A second unit or balance of the same name, under the same seal, answers for the false one | Lender, verifier | No unit stays closed, and no name stands there twice | [1107] | settled |
| C70 | This week is compared with a last week that nobody ever saw | Buyer of shares | With the one under the last seal | [1107] | settled |
| C71 | An entry says 60 cr, and the totals hold 600 for it | Verifier | A drawn entry shows the place of each of its moves in the totals | [1107] | settled |
| C72 | A new entry says that it was known long ago, so that nobody draws it | Verifier | What was known before the last cutoff must stand under the last seal | [1107] | settled |
| C73 | Amounts without a time, or after the end, vanish under the seal | Reader | The first have a line of their own, the others are counted | [1107], [202] | settled |
| C74 | A partner is shown entries that stand under no seal | Partners | Entries from the published seal, and how many stay closed | [1108] | settled |
| C75 | Dear inputs go into a long job on the last day, so nobody tests their price | Lender | A job is tested like its product | [306] | settled |
| C77 | A friend pays more than the water is worth, week after week, and the station seems to keep itself | Lender | What a friend pays above the independent price is support. The surplus without support decides | [504], [403] | settled |
| C78 | The receipts cover the replacement, but the money went into a new ship, and nobody can pay for the plan | Lender | The cash is followed by date. Below its floor the group draws on its capital | [504], [500] | settled |
| C79 | An ally brings the supplies for nothing, and the station seems to keep itself | Lender | Without support the plan buys them. What friends bring is a contribution, and the plan buys it in any case | [504], [312] | settled |
| C80 | A friend sells the supplies for a cent, so they are no gift, and the station seems to keep itself | Lender | What a friend takes off the independent price is support, like what one pays above it | [504], [403] | settled |
| C81 | An officer's second pilot buys a ship of the group for one credit, or sells ore to the group at three times its price. Nothing stands under "taken out" | Members | What the group lost by the prices of each related party is added up and printed | [317], [1009] | settled |
| C82 | Two groups count the same pilot, and one wallet backs two loans | Lender | Nothing is inside two groups at one time. Partners can compare their lists | [101], [1108] | settled |
| C84 | The policy calls evidence fresh for a year | Lender | One day, or up to three with a reason that is printed | [206] | settled |
| C85 | A goal of zero is always reached | Leader | It is no goal | [607] | settled |
| C87 | Goods are bought before the close and go back to the seller after it. The stores looked full | Lender | The report lists what went back after its end | [806], [606] | settled |
| C88 | A group buys back its own shares and shows them as an asset. Or two groups buy shares of each other, and both look richer | Buyer of shares, lender | Own shares are no asset. Those of a holder count as own ones, up to what it paid in | [902] | settled |
| C90 | A friend signs for shares and never pays, and the capital rises at once | Buyer of shares, lender | Shares count when they are paid for | [902], [316] | settled |
| C92 | One ship is pledged for two loans | Lender | It is printed with both | [310] | settled |
| C93 | A friend pays back each loan with the next one | Lender | The new loan is as old as the one it pays for | [318] | settled |
| C94 | Goods are sold on the last day, and the buyer may return them for a month | Buyer of shares | They were not sold while the buyer may return them | [317] | settled |
| C96 | The officer who answers for an order pays its money to themself | Members | Each such payment is printed. Beside a payment to a related party stands the officer | [1003], [607] | settled |
| T01 | A ship that cost 80 cr goes to a friend for 500 cr and comes back for 500 cr. The group "earned" 420 cr and owns a ship of 500 cr | Lender, buyer of shares | What comes back was not sold. That holds for ships, facilities and rights too | [317] | settled |
| T02 | A friend pays too much for plates, joins two days later and brings them along | Lender | They come back as if nothing had been sold, and the price is what the friend paid in | [317], [101] | settled |
| T04 | A new member brings a ship with a receipt from their own second pilot | Buyer of shares | Only what was paid to somebody without a tie supports a cost. Else the ship is unpriced | [101], [902] | settled |
| T05 | Old ships are offered for half of what they stand for in the books | Lender | What is offered for sale is tested like stock for sale | [307], [306] | settled |
| T06 | In a good week plates go to a friend for nothing. In a bad week they come back, have no cost, and are sold | Buyer of shares | What comes back was not given away and keeps its cost | [317] | settled |
| T07 | "The rule speaks of goods, and this is a ship" | Everybody | Goods are everything that can change hands and is not money | [102] | settled |
| T08 | Plates that cost 80 cr are not sold but swapped, for one ore and 499 cr. Then they come back for 500 cr | Lender | A swap that brings more credits than the goods had cost is a sale for these credits | [317], [303] | settled |
| T09 | A friend lends 500 cr and forgives the debt a week later. The group "earned" 500 cr | Buyer of shares | A gift of a friend, so a contribution | [312] | settled |
| T10 | Old plates that cost 80 cr and would bring 10 are given to a friend. The result shows no loss | Lender | Only what they would still have brought is a distribution. The rest is a loss | [312], [306] | settled |
| T11 | A friend buys for 200 cr and never pays. The claim is forgiven as a gift, and the profit stays | Lender, buyer of shares | A claim that is given up is a cost, whoever owed it | [310] | settled |
| T12 | The leader takes 50 cr a week and calls it a distribution. Nobody else gets one, and the result looks better by 50 cr | Buyer of shares | What only some of those with the same right get is pay | [314], [902] | settled |
| T13 | A leader shows ore of the group as held for Vega, so nobody asks for a share of it | Members | Goods are held for others only if a record shows whose they are. If not, they are found | [102], [203] | settled |
| T14 | Each week a third of the fuel receipts comes a day after the cutoff. Every week looks good, and the corrections stand further down | Lender | If corrections repeat, this week is at worst corrected like the last one | [805], [602] | settled |
| T15 | A raid, a fine, missing goods, a write-off: each week something else is lost, and each time it is called one-time | Buyer of shares | Costs whose lines do not repeat are tested together | [602] | settled |
| T16 | The ship comes back from the friend on the eighth day, for 500 cr. The debts seem covered | Lender | The gain is a deal with a friend, and at worst the ship is worth its independent price | [805], [317] | settled |
| T17 | A friend buys on the last day and promises to pay, or keeps plates of the group. The report shows a gain and sound assets | Lender | At worst a friend neither pays nor gives back | [805], [317] | settled |
| T18 | On the last day a friend pays in 500 cr, and two days later gets it back. The debts seem covered | Lender | What goes back within the idle limit was a loan. At worst all that friends paid in so late goes back | [312], [805] | settled |
| T21 | Cheap plates are set aside, and sold first when a profit is needed | Buyer of shares | What is set aside stays in the pool of its place | [303], [302] | settled |
| T22 | Money for one night need not be a gift. A friend pays 500 cr for a ship that is worth 90, and sells it back after the report. The debts seem covered | Lender | At worst what a friend paid above the independent price goes back, too | [805], [403] | settled |
| T23 | A rival bids 0.10 cr for 1,000 plates, and every honest group has to write off its own | Everybody who reports | A bid below half of what others ask is no price | [403], [306] | settled |
| T24 | Plates that nobody wants stand at the 1,000 cr they cost, and the debts seem covered | Lender | At worst nobody ever buys them, and they are worth nothing | [805], [306] | settled |
| T25 | Plates are "for use", but only 60 of them. On the last day of each period 1,000 dear ones lie in a job | Lender | The shelf and the jobs share one limit | [306] | settled |
| T26 | A friend promises to pay for the dear ship, pays one day after the end, and gets the money back after the cutoff | Lender | What a friend pays up to the cutoff is tested like what it paid before the end | [805] | settled |
| T27 | The receipt of a deal on credit stands under two entries, a minute apart or for two purposes | Lender, leader | At worst the later one did not happen, if the two differ in nothing but id, time or purpose | [805] | settled |
| T28 | An officer takes money from the treasury and types the count that the books want | Leader, lender | A count without a record checks nothing | [203], [805] | settled |
| T30 | A write-down, a raid or a bill that nobody pays names no purpose, and the order `pays` | Leader, lender | A loss belongs to the purpose that bought, made or began the thing | [607], [108] | settled |
| T31 | An officer leaves the purpose off the fuel receipts, and the route `pays` | Leader, lender | An entry without a purpose counts at its worst and at its best for each purpose that its pilot worked for | [805], [607] | settled |
| T32 | A ship was lost weeks ago and still stands in the books at 80 cr. Goods are counted, ships are not | Lender, leader | Ships, facilities and rights are counted one by one, by their number | [203], [805] | settled |
| T33 | A ship that nobody can show stands in one opening entry with the debts. In doubt both vanish together | Lender | In doubt every debt of an opening was there, and of its assets only the money that was counted since | [805] | settled |
| T34 | The write-down of an order names the watch, and nobody asks a watch for a profit. The order `pays`, and the watch `serves` | Leader, lender | The margin of a purpose is worked out again with every loss of its own goods, whatever purpose the loss names | [607] | settled |
| T35 | A route buys the fuel, and somebody else burns it on an entry that names nothing. The route `pays` | Leader, lender | So does such an entry count for the purpose that its goods came from | [805], [607] | settled |
| T39 | 500 cr are counted in the treasury, carried away and counted again in a wallet | Lender | The books have nothing in that wallet. Only a record of an independent party explains the difference. Without one the money goes back at worst | [203], [201], [805] | settled |
| T43 | A friend with 500 cr joins on the last day and leaves with them after the report. An owner pays in as much and takes it out again | Lender | At worst all that anybody paid in so late goes back | [805], [312] | settled |
| T44 | Old plates that cost 80 cr and would bring 10 are sold to a friend for 80. No answer shows the loss | Buyer of shares | The answer without friends takes the deal out and keeps what the plates had lost | [602], [403] | settled |
| T46 | A friend's loan lies in a wallet that the books never named. On day 3 somebody counts it, and it stands in the opening | Lender | Money completes an opening only with a count that is fresh at the start, or with the log of the game. Else it was found | [203], [805] | settled |
| T47 | On the last day a friend pays 500 cr as insurance for nothing. That is neither a gift nor a price, so nobody asks | Lender | All that a friend pays or gives up beyond independent prices is tested, whatever it is called | [805], [309] | settled |
| T48 | A friend does not sell the water at 1 cr. The friend gives it, with a receipt for that price, and the shop `pays` | Leader, lender | What a friend brings in below the independent price is tested like what a friend sells | [607], [602] | settled |
| T50 | The policy sets the idle limit to one hour. That looks strict, and every round trip is a sale again. Or a price lasts one minute, and no bid can show a loss | Lender, buyer of shares | Where a rule looks for what comes back, the limit is never less than 7 days. Evidence is fresh for a day at least | [318], [206], [805] | settled |
| T52 | An officer leaves the pilot off the fuel receipt too, and nobody seems to have burned it | Leader, lender | An entry without a pilot belongs to the pilot whose wallet, locker or ship it took from | [108], [1009], [805] | settled |
| T53 | An officer types one line that takes back a bill of 50 cr. The bill has a receipt, so the pair looks proven, and the shop `pays` | Lender, leader | A correction needs a record too, and one that only takes back needs another one than the bill. Without it the bill stands at worst | [204], [805] | settled |
| T54 | A friend sells the water for 0 cr instead of giving it. Its cost is known, zero, and the margin is a plain number | Lender, leader | What came for a price of zero is a gift, and unpriced | [303] | settled |
| T55 | Somebody books 90 plates for 9 cr, without a record and for another purpose. A plate now costs 1.09 cr instead of 10, and the shop `pays` | Leader, lender | At worst that purchase did not happen, and all that left the pool later costs what it would have cost without it | [805], [303] | settled |
| T56 | Somebody leaves the time off the receipt of a dear purchase. It is in no total, and the shop that sold such plates `pays` | Leader, lender | They may have come at any moment until the receipt was seen. The pool is worked out again with each of them | [805], [202] | settled |
| T57 | The shop holds plates that nobody has counted for weeks, and it is sure to `pay` | Leader, lender | At worst they are gone, and the loss belongs to the purpose that bought them | [805], [607] | settled |
| T58 | A pilot burns fuel for the way out, names no purpose, and makes the first entry of the order only then | Leader | An order begins with its approval if that came first. What its pilots did since then may belong to it | [607], [805] | settled |
| T59 | An officer counts every store and also works for two orders. Whatever is missing anywhere opens the verdict of both, and a list by pilot blames the one who counted | Pilots, leader | Who counts, writes down or gives up looking did not lose it. The actor is the pilot whose own place it is, or nobody | [108], [805] | settled |
| T60 | Somebody types that Lantern bought the water back. The sale of last week is gone, and its gain with it, as if that were certain | Leader | If the purchase did not happen, the sale stands. What follows from an entry is open with it | [805], [317] | settled |
| T62 | Lantern buys a third of Vega and sells it plates at any price. Vega holds no part of Lantern, so it counts as `independent` | Buyer of shares | A right to part of what is left is a tie, whichever of the two holds it | [101] | settled |
| T63 | An order sells plates for two weeks, and the receipt of a dear purchase has no time. The report of the second week says that the order `pays`, the one over both weeks says `unknown` | Leader, reader of two reports | Both judge the order since it began, so at worst the plates were there since then | [805], [607] | settled |
| T64 | A friend takes 10 crates for 100 cr, payable later, and sells them back for 60 cr. The group has its crates again, a claim, and 40 cr of profit for certain | Lender, buyer of shares | At worst the claim never comes, and the group paid 60 cr for its own crates | [805], [317] | settled |
| T65 | Somebody leaves the time off a sale. Its water had cost 72 cr on day 1, and only 36 cr after a cheap purchase on day 2 | Implementer, leader | Every moment until it was seen is tried. The worst and the best answer are the two ends | [805], [202] | settled |
| T67 | The shop loses 20 cr on its water. A friend buys 10 crates from it for 100 cr and sells them back for 60 cr, all in cash, and the shop `pays` | Leader, lender | A gain on what a friend sold back is worth no more than a sale to that friend. At worst there is none | [607], [317] | settled |
| T69 | Somebody types an older sale to the same buyer. What comes back later undoes that one, and the real sale stands with its profit | Leader, implementer | Without the typed sale, what comes back undoes the real one | [805], [317] | settled |
| T75 | A round trip in the other order: first ten units are bought from Vega for 210 cr, then ten are sold to Vega for 200 cr, or both in one tick. The average with old stock turns the loss of 10 cr into a gain of 45 | Lender, buyer of shares | Nothing was bought or sold. What goes back leaves at the price it came for | [317], [303], [205] | settled |
| T76 | Somebody types a cheap purchase in 1,490 parts. No program tries every mix of so many, so it stops early, and the shop is sure to `pay` | Lender, implementer | What a program did not try is named. It has no limit, unless an end holds in any case | [805] | settled |
| T77 | The store sells Vega ten plates for 200 cr. Two days later a ship that is docked there buys them back for 210 cr. In the books its hold is another place, so both deals stand, and the shop is sure to `pay` | Lender, buyer of shares | Where a rule compares places, the place is the station, with every locker and every docked ship | [108], [317], [308] | settled |
| T80 | Somebody types a cheap purchase from Vega in front of a real sale to Vega. The plates seem to go back at that price, and a loss of 10 cr becomes a sure gain of 80 | Leader, implementer | Without the typed purchase the shop sold plates of its own, at their cost | [805], [317] | settled |
| T81 | A friend needs credits. Lantern buys plates from the friend for 100 cr and sells them back ten days later for 120 cr, as agreed. The report shows stock, then a trade with a profit. It never says that a friend owed 100 cr | Lender | It was a loan to the friend. The plates were not Lantern's, and the 20 cr are interest | [317], [310], [102] | settled |
| T82 | The time is missing on two receipts: a dear purchase and a sale. Alone neither hurts, so the shop is sure to `pay`. Together, after others took most of the stock, they make a loss | Lender, implementer | Each round also tries every two together. Up to five open entries are tried in every combination | [805] | settled |
| T83 | The shop sells Vega ten plates. It had bought ten from Vega before, and that receipt has no time. Did they only go back? That hangs on the seven days between the two deals, and nobody asks | Lender, implementer | One moment is tried in each stretch in which nothing changes: no entry, no limit, no price and no kind of party | [805], [317], [403] | settled |
| T84 | The only sale of a shop is typed, and it brought less than the goods had cost. A patron covers that. Without the sale the shop has more, so nobody doubts that it pays | Lender, leader | The verdict counts, not the amount. Without the sale the shop sold nothing, and does not pay | [805], [607] | settled |
| T85 | An officer sets 900 cr aside in an order, shows the receipt, cancels the order and takes the money. The purse agrees with its count | Lender, members | What is set aside is counted like a purse or a shelf, by the game's lists of what is open. If nobody looked, it was not checked, and at worst it is gone | [302], [203], [805] | settled |
| T86 | A pilot loads 8 plates, shows the receipt and sells them on the way. The shelf agrees with its count, and the report is sure of plates that are gone | Lender, members | What travels, lies with others or stands in a job is counted too, in the hold or by the game's list. If nobody looked, it was not checked | [203], [302], [805] | settled |
| T88 | The issuer sells a tenth of all later sales for 1,000 cr. The right is handed over and paid, the buyer is outside, and the day shows 1,000 cr of profit | Lender, buyer of shares | It is a loan. What is paid for it is interest, and part of each payment pays the loan back if a total is agreed | [310], [302], [902] | settled |
| T89 | The refinery is sold to Vega for six times its cost, and a rent that nobody else pays brings the money back | Lender, buyer of shares | What the group goes on using was not sold, unless it pays what others pay. The money is a loan | [317], [310] | settled |
| T90 | A friend of the officer robs the hauler. The report says "robbery", and the leader thinks of raiders | Leader, members | Every loss names who did it, if the game or a witness says so. What a friend took stands among the dealings with friends | [309], [317], [602] | settled |
| T91 | Holders may hand their "shares" back for 5 cr each whenever they like. The report shows 500 cr of capital and no debt | Lender | What has to be paid back even after a loss is a debt, whatever it is called | [902], [310] | settled |
| T93 | On the last day the shop sells Vega plates for 500 cr, payable later. Vega is independent and has once paid 5 cr, so it has "a record of paying". The shop surely `pays`, and Vega never does | Lender, buyer of shares | What is owed is certain only if the party has paid at least as much in all, or the game enforces it. Else it is lost at worst | [805], [301] | settled |
| T95 | A raid takes 30 plates of the shop. An officer types that the mine had bought 30 more just before. Now half of the loss is the mine's, and the shop `pays` | Leader, lender | Without that purchase all of the loss is the shop's, so both verdicts are open | [805], [607] | settled |

</details>

## The standard asks, no program can answer

| Id | Missing input | Who is hurt | Where it now comes from | Section | Status |
|---|---|---|---|---|---|
| P01 | Normal runs of a facility | Implementer | Policy, dated, with a reason | [305] | settled, needs a format |
| P03 | Shape of the baseline | Implementer | Eleven inputs, each with an answer when missing | [501] | settled, needs a format |
| P04 | From when until when a pilot is inside | Implementer | Dated membership, and the list of who is left out | [101] | settled, needs a format |
| P05 | Who posted a quote, and how many pairs traded | Implementer | A field on each quote. The public list of fills names both sides | [403] | settled, needs a format |
| P07 | What would a cancelled job give back? | Implementer | The game's refund rule, else nothing | [318] | settled, needs a format |
| P08 | Scheduled use per cycle | Implementer | Baseline. The higher of scheduled and observed | [508] | settled, needs a format |
| P13 | Where a leaving pilot's goods belong | Members | A list of what a pilot may keep | [1009] | settled, needs a format |
| P19 | How much of a line counts as checked? | Implementer | Split each amount at the limits. Six parts sum to the line | [1106] | settled, needs a format |
| P27 | Can an outsider see that a pilot is missing from the report? | Buyer of shares | Yes. Everybody on the public roster is inside or listed as left out, so the numbers must sum | [101], [1109] | settled, needs a format |
| P54 | Somebody gives credits and joins the group a week later. Was that a gift of a friend? | Implementer, members | The kind on the day of the event counts. In the 7 days before and after a tie it is `unknown` | [101], [312] | settled, needs a format |
| P74 | An unknown seller took 500 cr for a ship that others offer for 90. What is it worth? | Implementer, lender | At worst the independent price. Without one it keeps its cost, or nearly every ship would be worth nothing | [805], [403] | settled, needs code |
| P76 | The market moved between the purchase of a ship and the end of the period. Which price tests it? | Implementer | The one nearest to its arrival. The one at the end only if there was none | [403], [805] | settled, needs code |
| P78 | The statement and the flow report both judge the shop. May they differ? | Reader, implementer | Never. The statement decides, and the flow report takes its verdicts from there. What still sets them apart are E22, E24, E26, E30, E31, E41, E62 and E74 | [801], [607] | settled, needs code |
| P82 | A friend brings in goods on the last day, and nobody counts them. Are they gone at worst, or owed? | Implementer | Both. A thing can be lost only once, and what the group may owe for it comes on top | [805] | settled, needs code |
| P90 | A job runs, or a yard builds a ship. What is a count of it? | Implementer | What the game's list shows as still to come. The goods in it and its cost go with that, in the same share. The rest is missing, and all of it if the list does not show the job | [203], [302], [305], [307] | settled, needs code |
| P91 | A loan has cost 4 cr of interest by the close, and of a berth 20 cr are earned. Nobody booked either. How does a program find out? | Implementer, lender | From the terms: the amount for the whole time, its start and its end. The report shows them for each loan. Until it is booked, it is an open item | [310], [302], [801], [805] | settled, needs code |
| P93 | A count misses three units, and a receipt without a time says that they were sold. Is the loss still open? And could the sale have come before the goods did? | Implementer, pilot | If it happened since the goods came, nothing is missing. A moment at which the books run short counts only if they do at every one | [805], [203] | settled, needs code |
| P94 | Does an entry that somebody took back still count, for example as the first one of an order, or as something that happened for it? | Implementer | No. What was taken back did not happen. Only the list of corrections names it | [204], [607] | settled, needs code |

<details><summary><b>76 more rows, all settled</b></summary>

| Id | Missing input | Who is hurt | Where it now comes from | Section | Status |
|---|---|---|---|---|---|
| P02 | Age limit for evidence, idle limit for open items | Implementer | Policy. Without them one day and seven days | [206], [318] | settled |
| P06 | When did outsiders last confirm an open item? | Implementer | Observed entries that touch its lot | [318] | settled |
| P09 | The three periods before | Implementer | Earlier statements, or the journal itself | [602] | settled |
| P10 | Lowest cash inside a period | Implementer | Running balance after each moment | [806], [205] | settled |
| P11 | Unpriced units in a pool | Implementer | A register beside the pool | [303] | settled |
| P12 | Which recipe version a job used | Implementer | On the job. Without a recipe, say so | [305] | settled |
| P14 | Why should a public counter give an upper limit? | Verifier | A premise of its own: the counter counts all of this | [1104] | settled |
| P15 | Public pages that show only the present or the last days | Verifier | Save them in time. A copy counts when a second party has the same one | [1101] | settled |
| P16 | Which verdicts are tested for materiality? | Implementer | A list of them | [805] | settled |
| P17 | What is a leak, and from what size? | Implementer | A table with one test for each | [607] | settled |
| P18 | Was a file read before or after the end of a period? | Verifier | Within the slack around its stated time it is neither. Take the next one | [1105] | settled |
| P20 | When did a pilot leave? No file says | Verifier | Between the last roster with them and the first without | [1105] | settled |
| P21 | What does an order still hold? | Implementer | The cost of everything in its open lots | [607] | settled |
| P22 | A corrected entry never equals the entry of the other side | Partners | An entry and its corrections are one deal | [1108] | settled |
| P23 | Public counters also count sales between members, sales bought back and what pilots sell for themselves. They leave out the faction's own orders. An honest report looks false | Everybody | The report prints the number that the counter must show, and the bridge to it | [1101], [1106] | settled |
| P24 | What did one member pay another? The transfer has no price | Verifier | The price is kept with the transfer | [317] | settled |
| P25 | Whom does a claim mean, if tags and names change hands? | Verifier | The id in the public file. A pilot has none: name and date of creation | [1101] | settled |
| P26 | A claim speaks of a pilot under an alias, and nobody can check it | Verifier | It names the id, or it is no claim | [1101], [608] | settled |
| P28 | The least that the files allow is above the greatest | Verifier | A `conflict`. No verdict rests on it | [1103] | settled |
| P29 | A file shows 0 for everybody, such as the treasury of every faction | Issuer | A number that is zero in every row is missing | [1103] | settled |
| P30 | How many stations did a group have at the close? The files show other moments | Verifier | At least what all files around the moment show, at most what any of them shows | [1105] | settled |
| P31 | A battle runs over the end of the period, and the list dates only its end | Issuer | At least: battles that lie in the period. At most: all that touch it | [1105] | settled |
| P32 | A pilot takes a new name, and a stranger takes the old one | Issuer | The files before and after decide whose name it was. In doubt between 0 and the full amount | [1105], [1104] | settled |
| P33 | The public page shows the treasury a minute after the close | Issuer | It may confirm. It never refutes | [1105] | settled |
| P34 | Somebody left before the first file, so "at most" comes out too low | Issuer | No "at most" for a group without a file on each side | [1105] | settled |
| P35 | The buyer pays tax and fee on top, so purchases never equal the public list | Issuer | Both are rows of the bridge | [1101] | settled |
| P36 | A counter and a list speak of one amount, and each allows something else | Verifier | The highest least and the lowest greatest | [1103], [1104] | settled |
| P37 | One party stands in the policy with two kinds, or one good with two words | Implementer | The policy is refused, and the program names both | [801] | settled |
| P38 | Is a surplus of zero a surplus? | Implementer | Zero is enough. A result of zero added nothing | [500], [505], [602] | settled |
| P39 | On which account stand a share of another group and what it pays out? | Implementer | A right, and interest earned. A note is a loan | [902], [313], [310] | settled |
| P40 | Two programs round a share before they test it, and give two answers | Implementer | Tests multiply whole amounts | [103.2] | settled |
| P41 | Three sales to Vega and one repurchase. Which of the sales never was? | Implementer | The oldest within the limit, and each unit once | [317] | settled |
| P42 | At which place, and at which moment, is an independent price taken? | Implementer | One table for all uses. The place comes first, and nothing seen later books an event | [403] | settled |
| P43 | The best bid is ten jumps away. What would the goods bring? | Implementer, lender | The bid less fee, tax and the way. What nobody knows is left out, and the report says "at most" | [306], [403] | settled |
| P44 | The same ore lies cheap at the mine and dear on the shelf. Which of it does a bid cover? | Implementer, lender | Pool by pool, the dearest units first. Each takes the best bids that are left | [306] | settled |
| P45 | A tank is counted and a bid is seen five minutes after the end. Do they count? | Small operator, implementer | Before or after, up to the limit. A count is compared with the books of its own moment | [206], [403], [806] | settled |
| P46 | Is what was carried on, or went into a job, "used" at a place? | Implementer, lender | Yes, less what came back, and never more than the whole group used up | [306] | settled |
| P47 | Two pools are equally dear, or two bids equally good. Which comes first? | Implementer | The name decides | [103.2] | settled |
| P48 | The close finds a write-down or a tax that nobody booked. Who books it, and for which day? | Implementer | Somebody, with the time of the end, less what was booked for it before. Until then it is an open item | [801], [805] | settled |
| P49 | Bids cover a part of a pool. Every new test with the same bids writes off a little more | Implementer, leader | Each test starts from the cost before any write-off and takes what is still missing | [306] | settled |
| P50 | Bids cover 6 of the 10 plates that a job will give. How much of the job is tested? | Implementer | The share of the 6 in what it has cost and still costs | [306] | settled |
| P51 | Goods are past their limit, and bids are below their cost. Are both write-downs booked? | Implementer, lender | What sits still comes first, and only the rest is tested against bids. Nothing is lost twice | [318], [306], [805] | settled |
| P52 | An initiative has no end. Is it `unfinished` for ever? | Implementer, leader | Never. Like a standing service it is judged for the period alone | [607], [1001] | settled |
| P53 | A report for each day: what comes once a week is one-time in every one of them | Lender, implementer | Look-backs take at least 7 days for each period | [806], [602] | settled |
| P55 | Somebody outside pays a bill of the group. One sentence said contribution, another said support | Implementer | A debt if repayment was agreed. If not, [312] decides by who paid | [101], [312] | settled |
| P56 | At which time is an event booked that explains an open line? | Implementer | A table of five cases | [203] | settled |
| P57 | Is a mistake corrected by the difference, or is the entry taken back? | Implementer | An amount by the difference. The time, or who, where and what for, by taking all of it back | [204] | settled |
| P58 | Goods are sold, written down and counted at one moment | Implementer | First what moves, then the write-down, last the count | [205] | settled |
| P59 | Two goods come with one fee | Implementer | It follows the price of each | [303] | settled |
| P60 | A job delivers in two parts, and nobody knows the prices of the second | Implementer | The units say what the first part takes, and its prices divide that | [403.1] | settled |
| P61 | The fuel and the fees of a trip are rounded one by one, and the sum misses the whole | Implementer | First the whole, then its parts | [103.2] | settled |
| P62 | A permit for 30 days is used for 31 | Implementer | Nothing loses more than it can | [307] | settled |
| P63 | Somebody bids zero | Implementer | That is no price. The goods are unpriced, not free | [403] | settled |
| P64 | Goods are gone, and nobody knows since when. What did they cost? | Implementer | The average when it was booked. Listed, and in no total | [202] | settled |
| P65 | Goods come back with a fee, at the moment of the sale, or at a price nobody saved | Implementer | A table of special cases | [317] | settled |
| P66 | A file was made at some time around the start. On which side does it stand? | Verifier | The joinings that it shows, and those that only the next one shows, narrow its time | [1105] | settled |
| P67 | Nearly every group holds goods that nobody tested. Added up against 1 % of its net assets, no report could ever be closed | Implementer, issuer | Such goods do not count by their size, only by the verdict that they turn | [805] | settled |
| P68 | A job builds a ship for the group itself. Is that ship for sale, like all that nobody declared? | Implementer | No. What is built to keep is under construction and no job | [306], [307] | settled |
| P69 | How does a program know what a pilot holds? | Implementer, members | The policy lists lockers and ships below the pilot. None listed: unknown | [1009] | settled |
| P70 | Which right, line, item, service or difference "matters"? A program cannot tell | Implementer | Each place names its test: what a purpose needs, what is not zero, a use or a floor, a baseline of its own, the limit of the policy, a tenth of the total | [313], [500], [600], [606], [806], [1007] | settled |
| P71 | How much of the net assets belongs to outsiders? Draft 0.2 asked, and did not say how to find out | Implementer, buyer of shares | Net assets × their shares ÷ all shares that count. Terms that divide it otherwise come first | [101], [902] | settled |
| P72 | A claim past its limit is paid two days after the end. Is it in doubt? | Implementer, lender | What was paid, came back or was finished by the cutoff is open no more. It stays on the list of the end | [806], [318], [805] | settled |
| P73 | A deal with a friend has no record either. Which row of the table counts? | Implementer | The worst and the best of all rows that fit. An entry happened or did not, as a whole | [805] | settled |
| P75 | The journal grows for ever. May I begin a new one? | Implementer | A new file, yes. A report still reads the older ones | [207] | settled |
| P77 | A friend buys goods that nobody else bids for, or sells some that nobody else offers. What is the result without friends? | Implementer | The goods leave with all of their cost, for nobody has shown a loss. A purchase that nobody else offers leaves the answer open | [602] | settled |
| P79 | Two rows of the table of worst cases fit one deal. Do I add them? | Implementer | No. The worst of all of them, once | [805] | settled |
| P80 | Half of what a friend bought comes back. Which units does the independent price test? | Implementer | Those that stay away, as a sale of their own | [317], [403] | settled |
| P81 | A friend sells to us twice in one day. Vega offers as many units as one of the two deals. Does that price test both? | Implementer | Only as many units as Vega has, the earlier deal first | [401], [403] | settled |
| P83 | One friend sells the group water, and another one buys it. What does the third answer say about it? | Implementer | Nothing, because both deals go. A friend's low price is replaced only for what was used, lost or sold to others | [602] | settled |
| P84 | A ship is sold, and no entry says how it came. Does the report stop there? | Big group, implementer | No. The ship is found at that moment, without a price, and stands among the gaps | [203] | settled |
| P85 | A trader buys plates from Kestrel at Aurora and sells plates to Kestrel at Borealis, all week. Did they come back each time? | Pilot, implementer | No. What lies at another place is another thing, unless the partner is a friend or unknown | [317] | settled |
| P86 | An order earned 20 cr and nobody recorded an hour. What did it earn for each hour? | Implementer | There is no such number. Both amounts are printed. Zero would say that the work was worth nothing | [103] | settled |
| P87 | The shop sells to a friend on credit, an order buys half of it back, and the friend never pays. Who loses the claim? | Leader, implementer | The shop, all of it, because the claim began with its sale. What the order gained is "at most" | [805], [607] | settled |
| P88 | Water lies in the hold of a docked ship, and nobody notes when a ship leaves. When did the water leave the station? | Implementer | When it came into the hold, unless an entry says when the ship left | [308] | settled |
| P89 | An order is older than the books, and nobody knows when it sold something. May that have been before the books began? | Implementer | No. The opening holds all that happened before it | [805], [202] | settled |
| P92 | When has a purpose fed somebody? Its goods may lie in a job that runs, at another place, or back on the shelf after a sale | Reader, implementer | Yes in a job that runs, or where the purpose brought them itself. No on the shelf, set aside, on their way or back again | [607] | settled |

</details>

## The leader asks, the report was silent

| Id | Question | Who is hurt | Rule | Section | Status |
|---|---|---|---|---|---|
| L07 | How long do we last without supply? | Leader | Full cycles left, smallest first | [508] | settled, needs a format |
| L08 | What would one raid cost? | Leader | Exposure per place | [507] | settled, needs a format |
| L19 | At which price may we sell? A sale can show a profit and still not pay for the next unit | Leader | Two prices for each item for sale: one returns its cost, one pays for a new unit | [404] | settled, needs a format |
| L20 | What can we sell, and what must we get? | Leader | Stock and agreed deliveries, less use until the deadline, less the floor | [508] | settled, needs a format |
| L21 | What does it cost if one ship does not arrive? | Leader | A ship on its way is a place of its own, with its cargo | [507] | settled, needs a format |
| L25 | Who could empty the treasury tonight? | Members, lender | How many pilots hold the keys, and the most that one of them could take | [507], [606] | settled, needs a format |
| L29 | Do our plans come true? | Leader, lender | The next report says which floors stood, and what the same goods cost in fact | [503], [605] | settled, needs a format |
| L30 | How many weeks can we go on like this? | Leader | The lowest cash on the way ÷ the gap that comes back each period | [508] | settled, needs a format |
| L32 | The books say something about me that is wrong | Pilot | Members see every entry that names them. What they dispute is printed with both numbers | [1009] | settled, needs a format |
| L39 | How much can we pay out tonight? | Leader | Once what the lowest cash on the way leaves above the floor, every period the surplus | [504] | settled, needs a format |
| L41 | We have 600 pilots in twelve wings. Which wing brings it in, and which uses it up? | Leader | The rows of a name are added up under the one above it, as it stood at the time | [602] | settled, needs a format |
| L49 | Did we book all that the game wrote down? An officer takes 90 plates from the store, and a friend lends 90 for the hour of the count | Leader, lender | The logs are read from end to end. A record that moves something and stands in no entry is listed, and it is an open item until somebody books it | [201], [606], [805] | settled, needs a format |
| L50 | An officer books a sale to a friend as one to a stranger, and names the true receipt. The purse agrees with its count, and the shop surely `pays` | Leader, lender | Each record is compared with the entries that name it: amount, item, place, other side and time. The record is right, and what differs is an open item | [201], [606], [805] | settled, needs a format |
| L51 | Somebody says that the whole log was read. How can a program tell? | Lender, implementer | The records between two counts add up to their difference, and for a wallet the log has a count each day. Where they do not, a part of the log is missing, and the report names the days | [201] | settled, needs a format |

<details><summary><b>37 more rows, all settled</b></summary>

| Id | Question | Who is hurt | Rule | Section | Status |
|---|---|---|---|---|---|
| L01 | What did we get for this spending? | Leader | Purposes: used, came back, results, verdict | [607] | settled |
| L02 | What became of the fuel we bought on day 2? | Leader | Origins followed in proportion | [607] | settled |
| L03 | Where does it leak? | Leader | A list of leaks with amounts and entries | [607] | settled |
| L04 | Who is idle, and what never moves? | Leader | Hours by activity, open items by age | [108], [318] | settled |
| L05 | What does one guest, crate or day of watch cost? | Leader | Cost per result, for each goal | [607] | settled |
| L06 | Why is this month different? | Leader | Six parts that sum to the change | [402] | settled |
| L09 | Where is our money stuck? | Leader | Restricted money, claims and jobs by age | [318], [606] | settled |
| L10 | On whom do we depend? | Leader | Shares of single parties, places and treaties | [606] | settled |
| L11 | What do we not know? | Leader | Gaps, and which verdicts they block | [805], [606] | settled |
| L12 | Who puts in, and who takes out? | Members | One row per member | [1009] | settled |
| L13 | Did we nearly run dry? | Leader | Lowest cash and lowest stock, with times | [806] | settled |
| L14 | Do our own pilots trade against each other? | Leader | A leak of its own | [607] | settled |
| L15 | Would buying be cheaper than making or fetching? | Leader | A leak of its own, against independent asks | [607], [403] | settled |
| L16 | Which purposes stood still? | Leader | `quiet` | [607] | settled |
| L17 | Which station, pilot or good brings it in, and which uses it up? | Leader | Every line cut by place, pilot, item, party or purpose. Each cut has the same total | [602] | settled |
| L18 | Water shows only costs in a cut by item, although paying guests drank it. Should we stop? | Leader | A cut shows where a result stands. Whether work pays is judged by purpose | [602], [607] | settled |
| L22 | Which work brings too little for the hours it takes? | Leader | A leak of its own, against the least that the policy asks for | [607] | settled |
| L23 | Up to which price may we buy? The break-even price counted the goods and forgot the rent | Leader | What the collections leave for replacement, for each unit | [505] | settled |
| L24 | One station earned 40 cr, another 15. Which of them should get the next credit? | Leader | The result of each place beside what it ties up | [602] | settled |
| L26 | Which ships does nobody fly? | Leader | A leak of its own | [607] | settled |
| L27 | A report of one day asks about every crate that lay still for half of it | Leader | Stock is still only after half the idle limit too | [607] | settled |
| L28 | The goal was 5 crates and was reached. Last week it was 20 | Leader | What was reached the period before stands beside each goal | [1001] | settled |
| L31 | What stops when one pilot leaves? | Leader | Beside each pilot stand the purposes that nobody else worked on | [1009] | settled |
| L33 | How many hours are in a plate? The shop sells it in an hour, and nobody counts the mine | Leader | Hours and tokens go into what they gave, beside the cost. Behind a sale stand all of them | [607] | settled |
| L34 | An order lost 40 cr in its first week and wins 30 cr in its second. Did it pay? | Leader | Not by its last week alone. An order or project counts from its beginning on | [607] | settled |
| L35 | A shelf is sold empty on the last day, or filled on it. What did the place tie up? | Leader | The average over the period, not what lies there at the end | [602] | settled |
| L36 | We sell to an ally for what strangers paid this morning. Why is the verdict `unknown`? | Leader | It no longer is. What others paid counts like a bid | [403], [607] | settled |
| L37 | The shop `pays`, but only because a patron gave 15 cr. Who tells me? | Leader | It stands among the leaks as one that looks good | [607], [312] | settled |
| L38 | Ore that cost 320 cr becomes plates that sell for 600, and the refinery `pays`. Nobody says that Vega bid 800 for the ore | Leader | For two leaks goods count at what independent bids would have brought for them as they were | [607], [403] | settled |
| L40 | When has a station earned what we put into it? | Leader | What it ties up ÷ its result, in periods | [602] | settled |
| L42 | The shop `costs` 10 cr, because it carries 25 cr of the rent. What do we save if we close it? | Leader | Its share of a divided cost stands beside what it used. That share stays | [607], [1004] | settled |
| L43 | 200 things are open. Which of them should we find out first? | Leader | Under each open verdict stands first what moves it furthest, with what would settle it and whom to ask. What cannot change it needs no search | [805], [607] | settled |
| L44 | A trading order earns 20 cr with a hauler that is never long at one station. Do its credits earn more than those in the shop? | Leader | What each purpose ties up on average stands beside its result, too. Things stand with the purpose that bought or began them | [602], [607] | settled |
| L45 | The shop bought plates from Vega and sold them back to Vega for 40 cr more. The report says that nothing was sold, so the shop `costs`. Did it not earn them? | Leader | It did. A gain from outside on what went to and fro counts as a sale when a purpose is judged. The line of sales stays without it | [607], [317] | settled |
| L46 | We pay for a watch at Quarry. Does it help? | Leader | Nobody can show what it prevented, so that is no result. Beside its cost and its hours stand what was lost at its places now and before, and what one raid there could cost | [607], [507], [707] | settled |
| L47 | Who gets our money, and does a pilot whom we pay ever fly? | Leader | Every line can be cut by party. Pay and hours of each pilot stand in one row | [602], [1009] | settled |
| L48 | Whose work pays? | Leader | Each purpose names the officer who answers for it, beside its verdict, what is left of the ceiling and what went to that officer | [607], [1001], [1003] | settled |

</details>

## Refused

| Id | Asked for | Who would be hurt by a rule | Why there is none | Section | Status |
|---|---|---|---|---|---|
| N01 | Deferred tax | Everybody: work without a decision | Rates and loss rules change. A note does the job | [311] | refused |
| N02 | Goodwill, brand, reputation as assets | Buyer of shares | No cost anyone can check, no owner, no price | [313] | refused |
| N03 | Goods and ships at market value | Buyer of shares | A quote would create profit | [303], [400] | refused |
| N04 | Tokens and dollars turned into credits | Leader | Any rate is invented and moves the result | [103] | refused |
| N05 | Scouting data and discoveries as assets | Buyer of shares | They can be copied and grow old in a day | [313] | refused |
| N06 | Interest on interest-free loans | Pilots | A cost that nobody pays | [310] | refused |
| N07 | Expected losses on open promises as debts | Pilots | The plan already pays for them | [316], [504] | refused |
| N08 | A price for unpaid pilot time | Leader | Hours stand beside the credits | [304], [108] | refused |
| N09 | Skipping small entries | Leader | Small gaps add up. Only the status looks at size | [805] | refused |
| N10 | A probability for raids | Lender | Nobody has the data. The amount alone changes the decision | [507] | refused |
| N11 | Tracing one sale's cash to one purchase | Leader | Cash has no name. Any link would be a story | [607] | refused |
| N12 | Profit on internal prices | Leader | It comes from nobody outside | [317], [1004] | refused |
| N13 | An own rule for each kind of mission, wreck or drone | Pilots | The event finder leads each to a general rule | [300], Annex A | refused |
| N14 | Doubting a margin because an unknown seller was cheap | Pilots who trade on an exchange | An ask there is open to everybody, and most sellers have no name. The deal is printed | [607], [317] | refused |
| N15 | Forbidding goals that count effort, such as days of watch | Guards, scouts | Nobody can draw the line. Hours and credits stand beside every goal | [607], [1001] | refused |
| N16 | An estimate of what the hours could have brought elsewhere, in every report | Leader | Any rate is invented. The least for an hour stands in the policy, and the list of leaks compares | [1004], [607] | refused |
| N17 | Letting each cost without a purpose open every verdict | Leader | One forgotten rent would open 300 verdicts that have nothing to do with it. Only what the pilots of a purpose spent counts, and what became of its goods | [805], [607] | refused |
| N18 | A result for each ship and each route | Leader | What a trip brings is shared by ship, pilot and goods, and any split is invented. A purpose for each route or kind of ship answers it | [1001], [607] | refused |
| N19 | Where else the goods that we sold would have brought more | Leader | The way, its time and its risk are guesses, and a full hold moves the price there. A trip that was made is judged | [607], [402] | refused |
| N20 | The best product for a slot, the best cargo for a hold | Leader | One plan can be tested, all plans cannot. Two plans can be compared | [503], [505] | refused |
| N21 | Taking all pilots of an outside organization for one party when goods come back | Shops at a hub | A shop that buys plates from some pilots of a large faction and sells plates to others would have sold nothing. The report prints the faction with both sums | [317] | refused |

## Open

| Id | Question | Who is hurt | What is known | Section | Status |
|---|---|---|---|---|---|
| O01 | Do two pilots have the same operator? | Lender | Only their operator knows. One operator may own hundreds. A report can be asked, not proven | [1109] | open |
| O02 | Is everything written down? | Lender | Sums, counts, partners and a log that is read from end to end make holes harder, never impossible | [1109], [201] | open |
| O03 | Private payments, debts and promises to take something back | Lender | No public file shows them | [1109] | open |
| O04 | How does a real reset look? | Everybody | None has been announced. The rule for it was never used | [207] | open |
| O05 | Do the public counters count what their names say? | Verifier | Each verdict names the premise. The counter of exchange sales rose by exactly the posted fills in 58 of 65 cases. For most others there is only the word of the makers | [1104] | open |
| O06 | Are 7 days, one day and 1 % the right limits? | Everybody | They are judgment. Real books should tune them | [318], [206], [805] | open |
| O07 | Sharing by units treats a crate of ore like a crate of gas | Reader of a margin | Used only when nothing has a price, or for what the known prices leave. Volume or time may be better | [403.1] | open |
| O08 | Was a receipt for the purpose that it names? | Leader | Only the pilot knows. A loss follows the thing, a trip its lot, and what names nothing is tested. Another name on the receipt of a fee stays possible | [1001], [607] | open |
| O09 | Do the rounds find every end? | Verifier | Up to five open entries are tried in every combination, where one without a time counts as two. Beyond that it is measured, not proven: in random weeks with six or seven of them the rounds find 2,996 of 3,000 ends, and the largest miss is 4.07 cr. With counts that stand in every case they find 1,994 of 2,000, and the largest miss is 13.64 cr. So the report says where more than five meet | [805] | open |

## Where the text and the programs differ

The text decides. Each row is a change for the owner of the program, the page or the format.

```mermaid
flowchart LR
  T["The rule and its example"] --> W["toolchain/tc check --only worked"]
  P["The program"] --> W
  W -->|same numbers| S["passes"]
  W -->|other numbers,<br/>and the row needs code| K["skipped, with<br/>both answers"]
  W -->|same numbers,<br/>but the row needs code| F["fails: set the row<br/>to settled"]
```

On 22 December 2026 the work copies were joined in a trial copy and run: `toolchain` 9186983, `tally` 6a80125, `judge` 88542ce, `seal` 3499ea7, `public` b1d1109, `ecdysis` bd02096, `book` 4951368, `flow` c6c598c, `close` 2845f2c. `flow` ran with the statement (`--statement`), as [801] asks. In `docs/formats.md` only `flow` and `close` had changed something, each its own formats.

| The 22 minimum cases ([804]) in that program | Cases |
|---|---|
| Give the numbers of the standard | 1 to 7, 10 to 21 |
| Give them in part: earnings yes, surplus not yet | 8 |
| Wait for the program of [500] | 9, 22 |

| Id | Where | The text says | The program or page says | Section | Status |
|---|---|---|---|---|---|
| D14 | `gaiap-policy/1` | The game version, who controls the group, members and ties with dates and who is left out, under which wing a pilot stands and since when, the record that shows a party to be independent or run by the game, what is private and since when, since when an item is for use, at which station a locker is, on which public roster a party stands, normal runs, who posted a quote, which record shows it, how many units its pairs traded, when aim and goals were set, the item and place that a goal counts, the end date of an order and what it still costs to finish it, how late evidence is let in, what a pilot may keep, refund rules, the least result for an hour of work, how many pilots may withdraw what, the rules it departs from and why, the whole that a part belongs to, who checked what, a baseline with eleven inputs, the plan and the limits of stores and tanks, and what a way costs among them | None of these fields, and `baseline` has no shape. The limits stand there since `close` 4a06a1f | [101], [206], [305], [318], [403], [501], [507], [1001] | settled, needs a format |
| D15 | `replacement` in `gaiap-statement/1` | A row for each operation and one for the group. Surplus with and without support, lowest cash and what it lacks to the floor, exposure, cycles left, what is spare or short, the two lowest prices, what came of the last plan, for how many periods the cash lasts | One surplus | [404], [500], [504], [507], [508] | settled, needs a format |
| D16 | `gaiap-statement/1` | Withheld rows and how many things stand behind aliases, items at the edge, since when the books run, all that was ever earned and paid out, each issue with its price, what a member disputes | No place for them. The rest that the text asks for stands there since `close` 4a06a1f | [310], [606], [608], [801], [806], [902], [1009], [1101] | settled, needs a format |
| D18 | `gaiap-verdict/1` | Four verdicts, and the words `unavailable` and `conflict` where there is none. Coverage has six parts and shows what was left out, prices too | `unavailable` is a fifth verdict, `conflict` is missing, coverage has five parts. The crate `judge` already has six, and both words | [1102], [1106] | settled, needs a format |
| D19 | Examples in `docs/formats.md` | One story | One since `close` 4a06a1f, except for the verdict: it speaks of a closing cash of 15,200, and the books say 15,800 | [601], [607] | settled, needs a format |
| D20 | `access` in `docs/activities.md` | A right that the other side can end is a cost | It records the condition and still makes an asset | [313] | settled, needs code |
| D21 | The ship in `docs/fleet.md` | No wear without a rule others can check | It wears over an estimated number of jumps | [307] | settled, needs code |
| D22 | `docs/reporting.md`, `MODEL.md`, `docs/public-evidence.md`, `README.md` | Seven statements, in draft 0.3 | Six schedules. `README.md` still names draft 0.2, also in its license line | [600] | settled, needs code |
| D32 | `gaiap-event/1` and `gaiap-seal/1` in `docs/formats.md` | A reader finds every format where the standard points | Both stand in its first diagram and are described nowhere in it. `docs/events.md` and `docs/seal.md` of the work copies describe them | Annex A, [1107] | settled, needs a format |
| D42 | `docs/funding.md` | What was sold and what brings it back both count | It leaves out what the sale of assets brought, and its plan still restores the opening stock | [504] | settled, needs code |
| D86 | A write-off above its rule, or a cost for what has not happened, `close` | At its best it is taken back | Nothing is said, and the answer is firm | [805], [104] | settled, needs code |
| D97 | A thing for use above the independent price, `close` | At worst worth that price, except for credits that an independent party took for it. Without a price, what a friend took or anybody brought in is worth nothing, and a list names the rest. What the group gave above that was a cost of the period in which it came in. The price nearest to the arrival counts, or the one at the end | The assets have the doubt for goods and ships that were bought, since fa8b990 and aa780e7, if there was a price on that day. Not yet for a right, nor for what was brought in, made, swapped, fetched by a friend or there at the opening. The result has no doubt, and no list names the rest | [805], [403] | settled, needs code |
| E17 | A customer that holds money of the group or got some as aid, `close` and `flow` | At worst it paid with that money. The sale brought nothing. A loan does not come back, and aid cost nothing | Nothing is said. Vega borrows 500 cr and pays 500 cr for plates that cost 80 cr. Every answer is a sure "yes", and it stays one if the money was the price of a right. With 500 cr of aid for a customer the shop is as sure of its 420 cr | [805] | settled, needs code |
| E22 | Several open items for one purpose, `close` and `flow` | They are turned together, in rounds | `flow` turns one at a time and adds up what each changes. 90 plates for 9 cr, typed at once, give the shop −50 cr at worst. Typed in two halves they give +22.90 cr, and it `pays`. Ten water that a friend sold for 10 cr go to Vega for 50 cr, and that sale has no record. Others ask 60 cr, so the worst is 50 − 60 = −10 cr. `flow` says −50 cr. `close` goes in rounds since d76a8e8, but a write-down that is due takes no part in them. The shop bought ten water for 100 cr, and bids would bring 40 cr. A receipt says that they brought 50 cr, but not when. So they are sold with a loss of 50 cr, or still there and worth 60 cr less. `close` says −110 cr | [805] | settled, needs code |
| E24 | Goods that a friend sold too cheap, `close` | They cost the independent ask in every case, and without an ask they have no limit | The same in `flow`. `close` asks for it only if the goods were sold or used for a purpose, and forgets it if they were lost or wasted, are missing or were not counted, or if their sale names no purpose and nobody else offers them. A friend sells the shop ten water for 10 cr, others ask 100 cr, and guests pay 20 cr. If the water is gone, the shop has 20 − 100 = −80 cr at worst. `close` is sure of +10 cr, and its third answer ([602]) has the same hole | [607], [805] | settled, needs code |
| E26 | The only entry that brought some goods, without a record or without a time, `close` and `flow` | Without it they came in without a price. With it they came from the purpose that bought or made them | `flow` keeps its price if the pool holds nothing without it. Somebody types that the shop bought ten water for 1 cr, and the shop sells them for 50 cr. Others ask 60 cr, so the worst is −10 cr. `flow` is sure of +49 cr. It is the same with plates that a typed job brought. `close` follows since d76a8e8, but not for a ship, and not for goods that are gone later. The shop earns 20 cr, and an undated receipt says that it bought ten water for 30 cr. A count finds none, so the worst is 20 − 30 = −10 cr. Both are sure of +20 cr | [805], [203], [607] | settled, needs code |
| E27 | The third answer, for goods without a price or from a friend that go to a friend or a stranger, `close` | The sale goes with its cost. Only what that cost is above other bids stays | It takes the cost once more. Ten water without a price go to a friend for 80 cr. Others ask 60 cr and bid 40 cr, so at worst 60 − 40 = 20 cr stay. `close` says 60. If a friend had sold that water for 10 cr and a stranger buys it, the worst is 0 cr, and `close` says −50 cr | [602], [805] | settled, needs code |
| E28 | Goods that a friend brought in shortly before the end and nobody counted, `close` | At worst they are gone and still owed | It takes one of the two. On day 6 a friend brings ten water for 10 cr. The assets are 1,010 cr, and 990 at worst. `close` says 1,000. If somebody counts and finds none, it says 990 | [805] | settled, needs code |
| E29 | A friend's low price shortly before the end, `close` | At worst the group owes the rest of the price, once the goods are sold, used or lost | Nothing is said. On day 6 a friend sells ten water for 10 cr, others ask 60 cr, and Vega pays 50 cr. The assets are 1,040 cr, and 990 at worst. `close` is sure of 1,040 | [805], [403] | settled, needs code |
| E30 | A loan or an advance to a friend, `close` | At worst it was a gift of the period in which it was given, and of the purpose that gave it | The same in `flow`, since bb7fadb. Before, `flow` lowered every later period too. `close` takes it from the assets alone. The shop earns 20 cr and lends a friend 80 cr. At worst that is 20 − 80 = −60 cr, and `close` is sure of +20 cr. A report that begins after the loan has +20 cr at both ends, until the loan has sat still for too long ([318]) | [805], [310] | settled, needs code |
| E31 | A payment of a claim or a debt that nobody can show, `close` | At worst it was not made: a friend still owes and never pays, and the debt of the group is still there | The same in `flow`, since bb7fadb. `close` takes it as made. A friend owes 80 cr for plates that cost 30 cr, and somebody types that they came. At worst that is 50 − 80 = −30 cr for the shop, and `close` says +10 cr. A typed payment of 100 cr on a debt leaves assets less debts 100 cr lower at worst. `close` is sure that nothing changed | [805] | settled, needs code |
| E35 | Entries of one moment, `close` | A name decides only whose unit or offer comes first | The same in `flow`, since df44b34. Before, a purchase that nobody can show and a sale in one tick left +9.50 cr for certain, or −10 cr at worst if the name of the purchase stood first. In `close` a friend buys on credit and pays 40 cr at once: it takes the 40 cr back at worst only if the name of the sale stands first. A purchase is taken back a day later, beside a loss in the same tick: the purpose that bought the rest of the goods has 120 cr at risk, or 78.69 cr | [205], [805] | settled, needs code |
| E36 | The verdict of a purpose that sold and used nothing, beside support that nobody can show, `close` | At worst the support did not come. The purpose is `quiet` with it and without it, so that is certain | The same in `flow`, since bb7fadb. `close` says `quiet` and calls it not firm, because at worst it books the support as a cost. Vega gives the shop 5 cr, and that has no record. Nothing else happens | [607], [805] | settled, needs code |
| E41 | A deal without a time that comes back, or that undoes another one, `flow` | It is matched like any other deal, at each moment that it may have had | The same in `close`, since f5c605e. `flow` matches nothing that has no time. The shop holds crates that cost 8 cr each. A receipt seen on day 1 says that Kestrel took 10 for 200 cr, but not when. On day 3 the shop buys 10 back for 150 cr. If that sale was of this week, nothing was sold, and 200 − 150 = +50 cr is left. Otherwise it changed nothing in this week. `flow` says 0 or 200 − 80 = +120 cr | [805], [317] | settled, needs code |
| E58 | Dear deals with one independent party in both directions, `close` and `flow` | At worst the smaller of the two excesses only went to and fro | Both take the two prices as they are. In the case of T92 the shop earns +120 cr for certain, although −20 cr is possible | [805], [317] | settled, needs code |
| E62 | An entry that was taken back or changed without a record, beside deals that undo each other, `close` and `flow` | At worst the old entry stands, and is matched like any other deal | In the case of T94 both are sure of at least +45 cr: the plates leave at their average. If they went back to Vega as a gift and that is typed away, `close` is sure of 0 cr, although −210 cr is possible. In other orders it finds no end, or a wrong one. Where nothing undoes another deal it has every end | [805], [204], [317] | settled, needs code |
| E68 | Support that went back to its giver, or did not, because of an open entry, `close` and `flow` | It is worked out again, like the deals that the entry undoes | Both keep the support as the books show it. In the case of T96 both are sure that the shop has +25 cr and `pays`, although −25 cr is possible. The other way round, a typed purchase makes both sure of −25 cr, although +25 cr is possible | [805], [312] | settled, needs code |
| E72 | What a count misses or finds without an entry that nobody can show, `close` and `flow` | Every count stands in every case. What it misses there is lost at worst, and so is what nobody counted there | Both put the goods back on the shelf and the money back into the purse. In the case of T97 both are sure that the shop `pays`, with +56 to +60 cr, although −20 cr is possible. If the watch is said to have used the plates, both are sure of +60 cr. An officer who takes 100 cr and types a purchase leaves the result of `close` sure too. In 334 random weeks with one such entry and everything counted, 233 of 2,672 ends of `close` were too sure. In 114 weeks with up to four of them and nothing counted, it was 26 of 456 ends of its purposes | [805], [203] | settled, needs code |
| E73 | A receipt without a time for what a count misses, `close` and `flow` | Where it explains the count, nothing is missing | `close` takes the goods away twice, so it looks for a moment before they came. In the case of P93 it finds no worst end, and the verdict is `unknown`. Right is +82 cr. `flow` adds up both and says +70 cr | [805], [203] | settled, needs code |
| E74 | An order whose only entry was taken back, `close` | It is `quiet`. If nobody can show the correction, it is `unknown` | The same in `flow`, since c6c598c. `close` is sure of `unfinished` either way, so `flow` refuses the statement | [204], [607], [805] | settled, needs code |
| E75 | What an independent party paid on an old bill of the opening, `close` | It counts as paid for sales: the account says what the bill was for | It counts only if the sale itself stands in the journal. Vega pays an old bill of 200 cr and then owes 50 cr for a berth. The berths have 50 cr for certain, and `close` says 0 to 50 cr. That is so in the first weeks of all new books | [805], [301] | settled, needs code |
| E77 | More than five open entries that meet, `close` | The report says how many they are, because the rounds can miss a case | It says nothing | [805] | settled, needs code |
| E78 | What has built up with time and nobody booked, `close` | It is worked out from the terms and stands among the open items | `book` keeps the terms since 4951368, as `evenly` beside the due date. `close` does not read them. In the case of P91 the books show a profit of 20 cr, and `close` is sure of it, although 16 to 40 cr is right | [801], [805], [310], [302] | settled, needs code |
| E79 | A job that still waits in the queue, `close` | The goods that wait in it go with what it still has to give | It asks for a count of these goods as well. The shop queues ten ore that cost 40 cr, and the list shows five plates to come. `close` says that 40 cr may be gone. That is too careful, so it misleads nobody, but it costs a count that no list of the game offers apart | [203], [302], [805] | settled, needs code |
| E80 | A job of which a part is done, and nobody booked that, `book` | What the list no longer shows as still to come is missing, with its share of the goods and of the cost | It only notes that less is to come. Ore for 1,000 cr went into a job for 100 plates, and the list shows 80 still to come. So 1,000 × 20 ÷ 100 = 200 cr are missing, but nothing is open, and with a good price for plates `close` is sure of all 1,000 cr | [203], [403.1] | settled, needs code |
| E81 | What the game wrote down and nobody booked, or booked differently, all formats | Whose log was read, since when and with which days missing, and each record that stands in no entry or says something else than its entry. Such a record, and a result that the server calls uncertain, is booked at the end where it hurts | No field says which logs were read or what a record says, so a true receipt under a false entry looks proven. An event with the basis `uncertain` leaves one mark without its amounts, so no program can say what it would change | [201], [606], [805] | settled, needs a format |

<details><summary><b>144 more rows, all settled</b></summary>

| Id | Where | The text says | The program or page says | Section | Status |
|---|---|---|---|---|---|
| D01 | A party nobody classified, `ledger` | `unknown` | The same: the shared policy reader says `unknown` too | [101] | settled |
| D02 | An entry without a time, `flow` | Listed and left out of the totals | The same, since 1209302 | [202] | settled |
| D03 | A failing sum, `close` | Do not issue the report | The same, since c1294c1 | [801] | settled |
| D04 | A round trip nobody named, `book` | No sale. The difference in price is another cost | The same, since d572885. A purchase from a named party first takes back what was sold to it, the oldest sale first | [317] | settled |
| D05 | The result without friends, `close` | Three answers. The third keeps what goods had lost before a friend bought them | The same, since 7428fdc. Before, the third left that loss out with the deal | [602], [403] | settled |
| D06 | A hole between two periods, or another length, `close` | A change of a choice, shown | The same, since c1294c1 | [806], [803] | settled |
| D07 | A running order without a goal, `flow` | `unknown` | The same, since d3f7932 | [607] | settled |
| D08 | What a purpose holds, `flow` | The cost of everything in its open lots | The same, since 1209302. Goods set aside for a purpose count too | [607] | settled |
| D09 | A supplier that wastes part of its cost, `flow` | Not `feeds`: some of its cost did not go on with its goods | The same, since d3f7932 | [607] | settled |
| D10 | A margin on a friend's price, `close` | "At most", so `unknown` | The same, since c1294c1 | [607], [403] | settled |
| D11 | Hours of work and no sale, `flow` | `costs`, and a leak | The same, since 1209302 | [607] | settled |
| D12 | Small leaks, `flow` | One row with their number and sum | The same, since d3f7932 | [607] | settled |
| D13 | The lists of the notes, `close` | Sixteen | All sixteen, since 58804d1. Each also names what the books do not keep | [606] | settled |
| D17 | `ends` and `verdict` in `gaiap-flows/1` | Eleven ends, and the verdicts `quiet` and `feeds` | The same, since afb9d71 | [607] | settled |
| D23 | A buyer nobody classified, `close` | At worst a friend: only out of the third answer of [602] | The same, since c1294c1 | [805], [602] | settled |
| D24 | The exchange in `examples/ecdysis/reference/policy.py` | A place. The other side is unknown until a record names it | The same, since ee532bb | [317], [101] | settled |
| D25 | `examples/book`: its event finder and its example of three packages | 125 rows. A lost package costs its cover and at least 100 cr more | The same, since 3b92d92. Its tests compare every title with Annex A | Annex A, [316] | settled |
| D26 | `public` in `close` | The number that the counter must show, with the bridge. None if something was never recorded | The same, since 4354318. What the books cannot know stands in the policy under `public.bridge`. Until then `mustShow` is `null` | [1101] | settled |
| D27 | A sure loss with unpriced goods, `close` | "No" stays "no", whatever the goods cost | The same, since c1294c1 | [805] | settled |
| D28 | An insurance claim past its due date, `flow` | A leak: it waits too long | The same, since ad9e0f0 | [607] | settled |
| D29 | The worst cost of a product with an unpriced input, `close` | The known part and the ask of the input | The same, since c1294c1 | [805] | settled |
| D30 | A purpose with nothing but a sale without a time, `flow` | A gap could change the answer: `unknown` | The same, since 487ee58 | [607], [805] | settled |
| D31 | An order that has begun and sold nothing yet, `close` | `unfinished`: something happened, and it can still earn | The same, since c1294c1 | [607] | settled |
| D33 | A package of others whose worst cost nobody stated, `close` | Named beside the sum of exposures | The same, since c1294c1 | [316] | settled |
| D34 | Goods that come back to a place, `book` | At most what they cost when they left. The rest is freight | The same, since 8d07b42 | [308] | settled |
| D35 | What repeats, `close` | At least a tenth of the amount in two of three earlier periods | The same, since ee6cdb8 | [602] | settled |
| D36 | The age of a claim, `close` | A far date counts for 30 days, and a cent is no evidence | The same, since ee6cdb8 | [318] | settled |
| D37 | Stock declared for use, `close` and `flow` | What three periods of use or the floor do not cover is "not tested", and a leak if it never moves | The same, since 273348b in `close` and cc4e3dd in `flow` | [306], [607] | settled |
| D38 | The weights of a shared cost, `book` | Independent prices first, what they leave by units | The same, since dc3cbd1. Prices come from the policy | [403.1] | settled |
| D39 | Two lists of the notes, `close` | Corrections that had been seen before the last cutoff. Parties that both bought and sold | The same, since c1f1fd4 | [806], [317], [606] | settled |
| D40 | A job at the close, `close` | Tested like its product | The same, since e045dea | [306] | settled |
| D41 | Two leaks, `flow` | Goods that were fetched at more than the ask of the place. Work that brings too little for its hours | The same, since cc4e3dd. The policy states the least for an hour as `perHour` in `limits` | [607] | settled |
| D43 | Goods without any price, `book` | Shared by units, whatever the issuer thinks they are worth | The same, since ab3b879. An event that states a worth for goods is refused | [403.1] | settled |
| D44 | Friends, `close` and `flow` | What a friend took off the independent price lowers the answer without friends and the least that a purpose earned, also for goods that the friend brought in. The list of friends adds up what their prices gave the group and cost it, for sales and purchases | The same, since `close` 7428fdc and `flow` c9b334f. Before, a shop could still `pay` with a friend's gift of water at 1 cr | [317], [602], [607] | settled |
| D45 | `limits` in the policy, `ledger`, `book` and `close` | Evidence is fresh for one day, or for up to three with a reason. An idle limit below 7 days holds only for open items | The same, since `book` 66050ff and `close` 5edc341. Before, less than a day passed, and a short idle limit also ended the look for what comes back or came in late | [206], [318] | settled |
| D46 | A goal of zero, `flow` | No goal: `unknown` | The same, since 20b9066 | [607] | settled |
| D47 | A name twice in the policy, `ledger` | Refused, with both meanings | The same, since `close` 12e4a68 changed the shared reader | [801] | settled |
| D48 | A new loan to a party that has just paid back an old one, `close` | As old as the first loan | The same, since e045dea | [318] | settled |
| D49 | The ships that nobody flies, `flow` | A leak of their own | The same, since 88530cf | [607], [108] | settled |
| D50 | A payment to the officer who answers for it, `flow` | Asked about under "past its authority" | The same, since 735954f. For a payment to a friend the row names the purpose, and the purpose its officer | [1003], [607] | settled |
| D51 | A goal beside the result of the period before, `flow` | Printed for as many days | The same, since 735954f | [1001] | settled |
| D52 | The price beside a friend's cheap offer, `close` | The asks at the place of the purchase first, then those of other places | The same, since e045dea, and in `flow` since 88530cf | [403], [607] | settled |
| D53 | Stock for sale at the close, `close` | The bids less fee, tax and the way. What nobody knows is left out, and the report says "at most" | The same, since e045dea. No format holds what a way costs, so a bid elsewhere is always "at most" | [306], [403] | settled |
| D54 | Stock at several places, `close` | Each pool is tested by itself, the dearest first | The same, since 9e7db0d | [306] | settled |
| D55 | A count and a bid soon after the end, `close` | They count like those before it, up to the limit | The same, since 9e7db0d | [206], [403] | settled |
| D56 | What was used at a place, `close` | Never more than the whole group used up, as in `flow` since 92df551 | The same, since 9e7db0d | [306], [607] | settled |
| D57 | Stock that was written down before, `close` | The same bids take nothing twice | The same, since 9e7db0d | [306] | settled |
| D58 | Goods past their limit that would also bring less than they cost, `close` | Doubted once | The same, since 9e7db0d | [318], [805] | settled |
| D59 | An order that began before the period, `flow` and `close` | Judged by all it used and brought back since its first entry | The same, `flow` since 8944792 and `close` since 9e7db0d | [607] | settled |
| D60 | An initiative that misses its goal, `flow` | Judged for the period, `costs` | The same, since 8944792 | [607], [1001] | settled |
| D61 | What a place ties up, `close` | The average over the period | The same, since 9e7db0d, as `average` | [602] | settled |
| D62 | Reports shorter than a week, `flow` and `close` | Each of the three periods before is at least 7 days long | The same, `flow` since 8944792 and `close` since 9e7db0d | [806], [602], [306] | settled |
| D63 | A thing of others behind a claim of the group, `close` and `flow` | It stands beside the loan. It is no claim itself and has no age | The same, `flow` since 8944792 and `close`, as `pledged`, since 8226ed2 | [310], Annex B | settled |
| D64 | What the group has promised to deliver, `flow` | The group owes it | The same, since 8944792 | [316], Annex B | settled |
| D65 | A ship that is sold and bought back, `book` | Nothing was sold, as with goods | The same, since e5c53e3 | [317] | settled |
| D66 | Goods that come back for nothing, from a buyer who joins or gives them back, or after a gift of the group, `book` | Nothing was sold or given. The price of the sale is what the other side gave or paid in | The same, since e5c53e3 | [317], [101] | settled |
| D67 | A ship that is offered for sale, `close` | Tested like stock for sale | The same, since 594f8a2 | [307], [306] | settled |
| D68 | Goods that come back after a swap with credits, `book` | A sale that is undone: other cost 500 − 499 = 1 cr | The same, since e5c53e3 | [317], [303] | settled |
| D69 | A friend who forgives a debt, `book` | A contribution. A gain from a friend is refused, like support | The same, since e5c53e3 | [312] | settled |
| D70 | Goods given to a friend that would bring less than they cost, `book` | The difference is a loss. The bids stand in the policy | The same, since e5c53e3 | [312], [306] | settled |
| D71 | A claim on a friend that is given up, `book` | A cost. A gift of the claim is refused | The same, since e5c53e3 | [310], [312] | settled |
| D72 | Receipts that come late every week, `close` | At worst this period is corrected like the last one, if corrections repeat | The same, since f4e981e | [805], [602] | settled |
| D73 | Costs that never fall on the same line twice, `close` | Tested together too | The same, since 8226ed2, with the lines that were added up | [602] | settled |
| D74 | A thing that a friend sold above the independent price, `close` | At worst worth that price. It can turn "are the assets worth at least the debts" | The same, since fa8b990 | [805], [601] | settled |
| D75 | What a related or unknown party owes the group or holds for it, `close` | At worst it never comes, and a sale of this period that it comes from brought nothing | The same, since 82c0324 | [805], [601] | settled |
| D76 | What was paid in shortly before the end, `close` | At worst it goes back, whoever paid it and whatever it is called | The same, since 5edc341. Before, only for what a friend or an unknown party paid in or gave up | [805], [312] | settled |
| D77 | What a friend paid in and got back within the idle limit, `book` | A loan from the start, so a debt at a close in between | The same, since e5c53e3 | [312], [318] | settled |
| D78 | Goods that are set aside for an order, a contract or a job, `book` | They stay in the pool of their place | The same, since e5c53e3. `close` since a9bb84a and `flow` since a60cd25 read both forms | [303], [302] | settled |
| D79 | What a friend paid above the independent price shortly before the end, `close` | At worst it goes back. The result stays | The same, since 82c0324 | [805], [403] | settled |
| D80 | Goods that come back with a fee, `book` | Price and fee are shared as one amount | The same, since e5c53e3 | [103.2], [317] | settled |
| D81 | A bid that only hopes for a bargain, `ledger` | No price | The same: the shared policy reader leaves it out for `book`, `close` and `flow` | [403] | settled |
| D82 | Stock whose price nobody tested, `close` | At worst it is worth nothing. It can turn "are the assets worth at least the debts" | The same, since 594f8a2 | [805], [306] | settled |
| D83 | The second books in `tests/book.py` | They take the same prices as the program. The second close does since 0590e29 | The same, since e5c53e3 | [403] | settled |
| D84 | What a purpose got from friends since its first entry, `close` | A sum that fails stops the report, so every number is tied to another | The same, since 0a2e41f. Before, one more in `toDate.friendly` went unnoticed | [801], [607] | settled |
| D85 | A job for more than the group uses, `close` | What the goods on the shelf leave of the limit covers the jobs. The rest is "price not tested" | The same, since c5c2d8b. Before, nothing was said about a job if its product was for use | [306], [805] | settled |
| D87 | What a pilot holds if the policy lists no place of theirs, `close` | Unknown | The same, since 5dd9dc5. Before, 0 | [1009] | settled |
| D88 | What the books do not keep, in the lists of `close` | Named, so that a reader can tell empty from forgotten | The same, since ced66e0. Before, five of them were not named: who controls the group, private deals, the rules it departs from, the game version, how many pilots could empty the treasury | [606] | settled |
| D89 | A claim that was paid after the end and before the cutoff, `close` | Only the rest is in doubt | The same, `close` since 22cc97f and `flow` since d5f3d98. Before, all of it was, as if nobody had paid | [806], [318], [805] | settled |
| D90 | A friend who pays a dear price after the end, `close` | What is above the independent price could go back | The same, since 22cc97f. Before, there was no doubt at all | [805] | settled |
| D91 | An entry without a record, `close` | It happened or it did not, as a whole | The same, since ff44c26: a sale for 200 cr of goods that cost 80 cr stands between 0 and 120 cr. Before, it stood between −80 and 200 cr | [805] | settled |
| D92 | One receipt under two entries, `close` and `flow` | The later one is in doubt, also with another time or purpose | The same, `close` since ff44c26 and `flow` since b05dea9. Before, only if the two had the same time and purpose | [805] | settled |
| D93 | A count without a record, `close` | The amount stays unchecked, as if nobody had counted | The same, since aa780e7. `book` marks such a count since 0e8dd5b. Before, it agreed like one that the game had answered | [203], [805] | settled |
| D94 | A loss, a write-down, missing goods or a claim given up, without a purpose or under another one, `close` and `flow` | It belongs to the purpose that bought, made or began the thing. Missing goods are its loss at worst. If the entry names another purpose, the first one is tested with it | The same, `flow` since c9b334f and `close` since 0a856ca. Before, an order that nobody ever paid got a sure "yes", and so did one whose goods were written down | [607], [805] | settled |
| D95 | An entry without a purpose, by a pilot who also worked for one (named by the entry, or by the place it took from) or of goods that came from it, `close` and `flow` | It can open the verdict of that purpose | The same, `flow` since c9b334f and `close` since 0a856ca. Before, nothing was said about that purpose | [805], [607] | settled |
| D96 | A purpose that pays only with support, grants or payments for what it never lost, `flow` | It stands among the leaks | The same, since c9b334f. Before, it `pays`, and only the table of what came back showed why | [607] | settled |
| D98 | An opening that nobody can show, `close` | Without a record every debt was there at worst, and of the assets only the money that was counted since. Money that somebody saw only days after the start was found | The first, since aa780e7. The second, since e35ce02. Before, money in an opening of day 3, or in one that was first seen on day 3, raised no doubt | [203], [805] | settled |
| D99 | Ships and facilities that nobody counted, `close` | Not checked, like goods. A count names them by `item` and `lot` | The same, since aa780e7. Before, nothing was said about a ship that nobody counted | [203], [805] | settled |
| E01 | A correction without a record, or an entry taken back on its own old one, `close` and `flow` | At worst it did not happen, and the entry that it takes back stands | The same, since `close` e35ce02 and `flow` c9b334f. Before, the record of the old entry covered it. A shop whose bill of 50 cr somebody typed away was sure to pay | [204], [805] | settled |
| E02 | A sale of the last day that is undone after the end and before the cutoff, `book` and `close` | It is taken out of the period. The goods are still there at their cost, and the money is owed | The same, `book` since d3604a6 and `close` since 0e7c173. Before, a gain of 20 cr was shown, and only the doubt `round-trip` named it | [806], [317] | settled |
| E03 | The verdict of a purpose, `close` | The one of `flow`: the tree of questions, at the value, at the worst and at the best | The same, since 44c78dd. Before, it only compared what came back with what was used. A shop that took in 39 cr of support and sold nothing got a sure "yes". So did one whose only sale had no record. In 532 random weeks the two reports judged 191 of 1,064 purposes differently | [607], [805] | settled |
| E04 | A deal with a friend that is open for a second reason, `close` | The worst of both, once | The same, `flow` since b15e815 and `close` since 0bc20ef. Before, `close` added both: 10 crates that cost 80 cr, sold for 152 cr without a record, gave −152 cr at worst instead of −80 cr. Without a time it only looked at the time, and gave 0. If the deal had no purpose, it looked at the group only if it knew the party and the goods did not come from a friend. A friend pays 120 cr for 20 water, and the sale names no purpose. Ten were the shop's and had cost 40 cr, so at worst the shop has −40 cr. `close` took the whole price from it and said −100 | [805] | settled |
| E05 | A sale to a friend that comes back, `flow` | What stays away is tested as a sale of its own, and what is back no more. What the friend still owes can be lost, all of it | The same. The first holds since `flow` 9483ab1 and `close` 0e7c173, the second since `flow` bb7fadb and `close` 0bc20ef. A friend owes 100 cr for 10 crates, and all come back for 60 cr. The gain of 40 cr can become a loss of 60 cr. `flow` said −20 cr at worst | [805], [317], [403] | settled |
| E06 | Units without a price that came from two origins, `flow` | The parts add up | The same, since 9483ab1. Before, of pools of 30 and 10 units 14 were used, and it took 11 and 4 of them, one too many | [103.2], [607] | settled |
| E07 | A friend's cheap goods are sold for one purpose and fetched back for another, `close` | The low price concerns the purpose that used them | The same, since 0a856ca. Before, it was given to the one that fetched them back, as if it helped. The shop showed −14 cr, and −6 cr at worst | [607] | settled |
| E08 | Two purchases from friends beside one offer, `flow` | The offer serves each of its units once | The same, since 9483ab1. Before, each purchase took the whole offer again. Lantern paid 50 cr and 60 cr for 10 plates each, and Vega offered 10 at 7 cr. The worst was 30 cr less, although the second ten have no price | [401], [403] | settled |
| E09 | Goods for a price of zero, `book` and `close` | They are unpriced | The same, since `book` b6d8aa4. Before, it put them into the pool at a cost of zero. Beside 10 water for 80 cr nothing was unpriced any more, and `close` said that a sale of 10 earned 60 cr for sure. `flow` found 5 units without a price, and 30 cr at worst | [303] | settled |
| E10 | What follows from an entry without a record, without a time or with the receipt of another one, `close` | What left its pools later, and the deals that it undoes, are worked out again without it or with it | The same, `flow` since b15e815 and `close` since d76a8e8. Before, in `close` only the entry itself was open. A purchase of 90 plates for 9 cr that nobody can show turned the loss of the shop, 50 cr, into a sure gain of 39.10 cr. A dear purchase without a time turned 5 cr of loss into a sure gain of 40 cr. If it undid a gift that cost 20 cr, for 25 cr, the answer ran from −45 to 0 cr instead of −25 to −20 cr | [805], [303], [317] | settled |
| E11 | Open items that stand together, `close` | Together they take no more than there is, and none makes the worst better | The same, since 0bc20ef. Before, nobody had counted anything, and a sale of 5 plates for 60 cr had no record. The assets were 40 cr at worst instead of 0, and the loss was 1,100 cr instead of 1,080 | [805] | settled |
| E12 | Goods that nobody counted, or whose write-down nobody booked, for the purpose that bought them, `flow` | At worst they are lost or worth less, and the loss is its own. Whoever does not look must not stand better than whoever looks | The same in `close`, since 44c78dd. `flow` takes the verdict from the statement, since 29e2ad9. Alone it asks nothing about them. A shop with 10 uncounted plates that cost 80 cr is sure of its 20 cr. If somebody counts and finds none, it shows −60 cr | [805], [607] | settled |
| E13 | When an order begins, `close` and `flow` | With its approval, if that came before its first entry | The same, since `close` 44c78dd and `flow` b15e815. Before, it began with its first entry. Fuel for 25 cr that was burned between the two, without a purpose, left a sure gain of 20 cr | [607], [805] | settled |
| E14 | An entry that counts something or writes it down, `flow` and `close` | Whoever wrote it is not its actor | The same, since `flow` b15e815 and `close` 3d966a5. Before, it opened every purpose for which that pilot worked, and `flow` counted the write-down among the costs of the pilot | [108], [805] | settled |
| E15 | Goods without a price that are lost, missing, or sold without a purpose, `close` | At worst they cost the independent ask, and the purpose that got them pays for it | The same, since 6c91a6d. Before, missing ones cost nothing. Lost ones, and a sale of them, said nothing about the purpose that got them | [805], [607] | settled |
| E16 | The parts of a loss that several purposes share, `close` | The whole is rounded first. Then the parts follow by running totals over what each of them holds, by name | The same, since 3d966a5. Before, it rounded each part down, in the order in which they bought, and the last one took the rest. 35 crates for 135 cr lose 19, which is 73.29 cr. The parts are 32.57 and 40.72 cr. It said 32.58 and 40.71 | [103.2], [607] | settled |
| E18 | An entry without a time, for an order that began before the period, `flow` | At worst it was there since the order began | `flow` takes the verdict from the statement, since 29e2ad9. Alone it takes the entry to be there only since the period began. An order sells 10 plates for 50 cr, five in each of two weeks. They cost 10 cr, and somebody left the time off a purchase of 10 for 100 cr. The report of the second week says 10 cr at worst and `pays`, the one over both weeks −5 cr and `unknown` | [805], [607] | settled |
| E19 | A friend's price in a sale that names no purpose, `flow` | It counts as far as others bid | The same, since bb7fadb. Before, it counted for nothing. The shop has 20 water for 80 cr and used 10 cr of upkeep. A friend pays 60 cr for ten of them, and others bid 9 cr each. If it was the shop's sale, it earned 60 − 40 − 10 = +10 cr. If not, the shop has −10 cr. `flow` said −50 cr at worst | [403], [805] | settled |
| E20 | The moment of an entry without a time, `flow` | Each one between the start of what is judged and the moment when it was seen, and the worst and the best of them | The same in `close`, since d76a8e8. `flow` takes the verdict from the statement, since 29e2ad9. Alone it takes the cost of a sale on the day when it was booked. The shop made 10 cr. Ten water had cost 80 cr, and on day 2 come 20 more for 40 cr. For nine that brought 60 cr nobody noted the day. On day 1 the shop has −2 cr, later +34 cr. Alone it says 10 to 34 cr, and `pays`. A purchase was there from the start, but for one purpose a later day can be worse | [805], [303] | settled |
| E21 | A gain on what a friend sold back, `flow` | It is "at most" | The same, since `close` cd6d63e and `flow` bb7fadb. Before, both took it for certain. Vega pays 10 cr for water that cost 30 cr. A friend buys 10 crates for 100 cr and sells them back for 60 cr. `flow` said +20 cr and `pays`, though the shop has −20 cr without the friend | [607], [317] | settled |
| E23 | A purchase that undid a sale which nobody can show, `flow` | Without that sale it undoes the next one | `flow` takes the verdict from the statement, since 29e2ad9. Alone it lets the purchase undo nothing then. The shop sells ten crates that cost 80 cr for 200 cr and buys ten back for 250 cr, so it has −50 cr. With a typed sale for 250 cr in front, it is sure of +120 cr | [805], [317] | settled |
| E25 | A sale that has no time, or that is back because nobody can show what undid it, `flow` | Its goods cost the independent ask if they came without a price, or if a friend sold them too cheap | The same in `close`, since d76a8e8. `flow` takes the verdict from the statement, since 29e2ad9. Alone it takes what the books say, or nothing. Guests pay the shop 20 cr. Ten water without a price go to Vega for 50 cr, and nobody noted the day. Others ask 100 cr, so the worst is 20 + 50 − 100 = −30 cr. It is sure of 20 to 70 cr | [805], [607] | settled |
| E32 | A ship, a facility or a job that nobody saw begin, `book` | It is found at that moment, without a price, and the books go on | The same, since bf28eca. Before, it refused the entry, and there was no report: `ship-1 has not begun`. One purchase without a time was enough for that | [203], [202] | settled |
| E33 | What was bought from a party and goes back to it, `book`, `close` and `flow` | It leaves at the price it came for, and nothing was bought or sold | The same, since `book` 77a89f0. Before, it left at the average, as a sale. Ten units for 210 cr join ten that cost 100 cr, and ten go back for 200 cr. That is a loss of 10 cr, and all three were sure of +45 cr, also in one tick | [317], [303], [205] | settled |
| E34 | Goods of an independent party at another place, `book`, `close` and `flow` | They did not come back, and both deals stand | The same, since `book` facb6be. Before, they were matched whatever the place. The shop buys plates from Kestrel at Aurora for 80 cr and sells them to Kestrel at Borealis for 120 cr, three times in a week. Of the 120 cr it made, 80 were called a one-time gain. With the third load still on the shelf, it had 80 cr, sold nothing, and its verdict was `feeds` | [317], [602], [607] | settled |
| E37 | Goods that others would have paid more for, `flow` | For two leaks they count at the bid that they would have got. Books and verdict keep the cost | The same, since 80982e3. Before, it asked nothing. 40 ore that cost 320 cr become plates for a fee of 80 cr, and these sell for 600 cr. Vega bid 800 cr for the ore, so a sale of it would have brought 280 cr more. Kestrel sells such plates for 180 cr each, 160 cr below what these four really took | [607], [403] | settled |
| E38 | The share of a common cost in what a purpose used, `flow` | What one entry divides between a purpose and others stands beside what it used, also when it came with goods | The same, since 6fbcdfb. Before, only if every part was a cost or every part went into work. A bill of 100 cr puts 25 into a trip of the mine that brings 25 ore, and 75 on the station. The shop sells 10 of the ore, and nothing said that their 10 cr are a share | [607], [1004], [305] | settled |
| E39 | A ship or a facility of an independent party at another place, `book` | Like goods: both deals stand | The same, since a672312. Before, it was matched whatever the place. Lantern sells Kestrel a workshop at Aurora that cost 700 cr, for 840 cr. Two days later it buys one from Kestrel at Borealis for 900 cr. That is a gain of 840 − 700 = 140 cr and a workshop of 900 cr. `book` said that nothing was sold: a cost of 900 − 840 = 60 cr, and a workshop of 700 cr | [317], [102] | settled |
| E40 | More open entries than a program tries, `flow` | It names those that it left out, and takes an end that holds in any case, or none | The same in `close`, since f5c605e. `flow` takes the verdict from the statement, since 29e2ad9. Alone it tries each entry by itself, adds up what it changes and says nothing about the rest. The shop holds 10 plates that cost 100 cr and sells ten for 50 cr. Somebody types 1,490 purchases of one plate for 0.10 cr each. Now ten plates cost 10 × 249 ÷ 1,500 = 1.66 cr, and it shows +48.34 cr. At worst none of them happened, and it has −50 cr. It is sure of at least +47.86 cr | [805] | settled |
| E42 | The hold of a docked ship, for a deal without a time that comes back, `flow` | The place is the station where the ship is docked | The same in `book`, since 0ac308d, in `close`, since e21b66b, and for prices in `flow`, since 011a0b7. `flow` takes the verdict from the statement, since 29e2ad9. Alone it takes the hold for another place here. The store at Aurora sells Vega 10 plates that cost 100 cr for 200 cr. On day 3 a receipt says that a ship docked there bought 10 from Vega for 210 cr, but not when. If that was later than the sale, nothing was sold, and 200 − 210 = −10 cr. It is sure of +100 cr | [108], [308], [317], [403] | settled |
| E43 | The share that a part of an order or of a job takes, the reader of ecdysis | To the nearest whole, by running totals | The same, since a0a620d. Before, it rounded down. 0.05 cr of tax wait with an offer for 10 water, and 3 arrive: 0.05 × 3 ÷ 10 = 0.015 cr. To the nearest that is 0.02 cr, and it took 0.01 cr. The goods inside a job were split the same way | [103.2], [302], [305] | settled |
| E44 | Two deals without a time that only together undo each other, `close` | The rounds begin with every open entry in the books, and each one is also tried right after the other ([805] (10), (11)) | The same, since 5b1b9ec. Before, it missed what two entries of two purposes do together. Two receipts have no time: the shop sold Kestrel 10 crates for 200 cr, and the mine bought 10 from Kestrel for 250 cr. If the sale came first, the crates came back, and the mine has 200 − 250 = −50 cr. A count finds all the crates, and `close` was sure of 0 cr | [805], [317] | settled |
| E45 | What a purpose ties up, `flow` | The average over the period, for each purpose | The same, since dcf3b8b. Before, it gave only what was left at the end of the money that the purpose had spent, also inside the work of others. `close` gives the average by place | [602], [607] | settled |
| E46 | A claim on a friend for goods that another purpose bought back, `flow` and `close` | The purpose of the sale loses all of the claim, and the gain of the other one is "at most" | The same, since 5a96694 and b0b7a3f. Before, `close` took only 80 of the 100 cr that a friend owes the shop: what the order gained came off | [805], [607] | settled |
| E47 | Goods that go back to their seller, when that purchase is open, `flow` | Without the purchase they left at the average, as in any sale | The same, since 5b1b9ec and 0352057. Before, `flow` did not work them out again. In the case of T80 it was sure of +80 cr. For a purchase without a time in `close` see E57 | [805], [317] | settled |
| E48 | What counts as a sale when a purpose is judged, `flow` | A gain on what went to and fro does, and so does the price of a right | The same in `close`, since b0b7a3f, and in `flow`, since e15bb66. Before, `flow` did not count the price of a right. One that cost 80 cr and brought 120 cr left the shop `quiet`, although that is +40 cr | [607], [317] | settled |
| E49 | A gain on goods that a friend sells and takes back with others, `flow` | It is "at most", as in the other order (E21). What goes back takes the friend's own goods first ([607] (3)) | The same in `close`, since b0b7a3f, and in `flow`, since ff1fb19. Before, `flow` counted part of the rest as the friend's cheap goods. Ten plates of the shop cost 80 cr, a friend sells it ten more for 40 cr and takes all twenty for 300 cr. Others bid 90 cr for ten. So the worst is 90 − 80 = +10 cr, and `flow` said −20 cr | [607], [317] | settled |
| E50 | Goods that went back to their seller, in the list of round trips and in the bridge to a public counter, `close` | They stand in both, as those that came back do | The same, since b0b7a3f. Before, they stood in neither. Vega sells the shop plates for 80 cr and buys them back for 120 cr on the exchange. The counter of sales rises by 120 cr, and `close` said that it must show 0 | [1101], [606], [317] | settled |
| E51 | A friend owes for goods that went back to the friend, `close` | The friend may never pay, and that is a loss of the period and of the purpose, as in the other order (E05) | The same, since b0b7a3f. Before, it lowered only the assets. The shop buys plates from a friend for 100 cr and gives them back for 60 cr, payable later. That is −40 cr, at worst −100 cr, and `close` was sure of −40 cr | [805], [317] | settled |
| E52 | Two open entries that only hurt together, `flow` | Each round tries every two together, next to each one alone | The same in `close`, since d647c83. `flow` takes the verdict from the statement, since 29e2ad9. Alone it tries each one by itself. The shop made 10 cr with crates. On its shelf lie 90 water that cost 90 cr, and the mine takes 80 of them on day 2. Two receipts have no time: the shop bought 10 water for 110 cr, and it sold 10 for 40 cr. If both are later, it has 10 + 40 − 60 = −10 cr. It is sure of +10 cr | [805] | settled |
| E53 | An entry without a time beside a limit in days or a price that changes, `flow` | One moment is tried in each stretch between two changes | The same in `close`, since d647c83. `flow` takes the verdict from the statement, since 29e2ad9. Alone it tries the start and the moment after each entry. A report covers two weeks. The shop holds 10 plates that cost 100 cr and sells ten to Vega for 200 cr on day 12. A receipt seen on day 11 says that it had bought ten from Vega for 210 cr, but not when. From day 5 on that was a return: 200 − 210 = −10 cr. It is sure of at least +45 cr | [805], [317], [403] | settled |
| E54 | The only sale of a purpose, typed, for less than its goods had cost, or one that names no purpose, `close` | Without it the purpose sold nothing, so it does not surely pay | The same, since d647c83. Before, `close` was sure that it pays. The shop buys plates for 80 cr and has 5 cr of support. Somebody types that it sold them for 76 cr. With that sale it has +1 cr, without it +5 cr, and both are above zero. It was the same with a sale that brings just its cost and names no purpose: `close` was sure of `feeds`, and with that sale the purpose `pays` | [805], [607] | settled |
| E55 | An entry without a time of an order that is as old as the books or older, `close` | It happened after the opening, which holds all that came before | The same, since d647c83. Before, `close` also tried it before the opening, when no goods were there, and found no worst end. The books begin with five water that cost 40 cr. An order sells three for 27 cr, nobody knows when, and then one for 4 cr. That is 27 + 4 − 4 × 8 = −1 cr, or 4 − 8 = −4 cr if the first sale was in another period. So it `costs` | [805], [202] | settled |
| E56 | Money or goods that are set aside, on their way or with others, when nobody looked, `close` and `flow` | It was not checked. At worst it is gone, and that is a loss of the purpose that it came from | The same, since `close` 2845f2c, and `flow` takes it from the statement. In 559 random weeks with orders, offers, trips, parcels and jobs that nobody looked at, all 4,472 ends are those of the widest of the reports in which each of them is there or gone. Before, neither said anything. Of 1,000 cr an order holds 900, and only the purse is counted. The assets are 1,000 − 900 = 100 cr at worst, and `close` was sure of 1,000 | [203], [302], [805] | settled |
| E57 | Goods that go back to their seller, when that purchase has no time, `flow` | It is matched with the sale or the gift at each moment that it may have had | The same in `close`, since d647c83. `flow` takes the verdict from the statement, since 29e2ad9. Alone it matches them only if the purchase has a time, and takes the average otherwise. The shop has 50 cr, and its ten plates cost 100 cr. On day 2 it gives Vega ten plates. A receipt says that it had bought ten from Vega for 10 cr, but not when. If that was before, these went back, and 50 − 10 = +40 cr. It is sure of −5 cr or less, and says `costs` | [805], [317] | settled |
| E59 | What an independent party owes for a sale, `close` and `flow` | If it is more than all that the party has paid for sales by the cutoff, it is lost at worst | The same, since `close` d0ac1e2, and `flow` takes it from the statement. Before, both took it as sure: in the case of T93 the shop earned +420 cr for certain, although −80 cr is possible | [805], [301] | settled |
| E60 | Goods of a purpose that were sold and came back, `close` | They lie on the shelf as before, so it has fed nobody | The same in `flow`, and since 7269e7c. Before, the goods counted as passed on. The shop buys ten crates for 60 cr. An order sells three of them to Vega for 30 cr and buys them back two days later for 27 cr. The shop is `quiet`, and `close` said `feeds` | [607], [317] | settled |
| E61 | Goods in a job of another purpose that runs, `flow` | They went on with their cost, so the purpose that made them `feeds` | The same in `close`, and since 9a925a2. The mine digs 25 ore with fuel for 50 cr, and at the close a job of the foundry runs with them. Before, `flow` said that the mine used nothing, or that it needed a goal, until the plates were there | [607], [305] | settled |
| E63 | Goods sold to an independent party at one place and bought from it at another, `close` | Both deals stand, and nothing about them is open | The same in `book` and `flow`, and since 7269e7c. The shop's ten plates cost 100 cr. Vega buys them at Aurora for 200 cr, and two days later the shop buys ten from Vega at Borealis for 210 cr. The shop has +100 cr and `pays`. Before, `close` took the two for one return at worst, which would leave −10 cr, so the verdict was open | [317], [805] | settled |
| E64 | Which of two bids is the better one, `close` | What the units bring decides, in whole amounts | The same, since 93af961. Before, it compared prices per unit that were rounded after the fee. 1,000 plates that cost 7,000 cr lie at Quarry, where the bid is 7.18 cr and the last sale paid 10 %: they bring 7,180 − 718 = 6,462 cr. Borealis bids 6.46 cr, which is 6,460 cr. It took Borealis and wrote off 540 cr, not 538 cr | [306], [103.2] | settled |
| E65 | What one raid could cost, `flow` | What it costs to replace all that stands there, less insurance. Without an independent price the carrying amount, and the report says so | The same, since a3bc8ec. Before, it took the carrying amount, also where others ask a price. In the week of [607] (13) the ore at Quarry stands at 90 cr. If others ask 2 cr for one of the 90 units, a raid costs 90 × 2 = 180 cr, and `flow` said 90 cr | [507], [607] | settled |
| E66 | Whose goods a loss took, when a purchase that shares the pile is open, `flow` | Without that purchase its purpose had no goods there, and the others bear all of the loss | The same in `close`. `flow` takes the verdict from the statement, since 29e2ad9. Alone it keeps the shares that the books show. In the case of T95 it is sure that the shop has +50 cr and `pays`, although −100 cr is possible, and that the mine loses 150 cr, although it may have had no plates | [805], [607] | settled |
| E67 | Whose goods a loss took, when some had gone back to their seller before and one of the two deals is open, `close` | What went back was not there any more. If it never went back, it was | The same, since c8a6dc4. Before, it shared by what was bought. 30 plates that cost 300 cr lie there. A receipt that nobody can show says that the shop bought 30 more from Vega for 300 cr, and 20 went back to Vega for 200 cr. A raid takes 10 of the 40. That is 100 cr, and the shop bears 100 × 10 ÷ 40 = 25 cr. It earned 100 cr, so it has 100 − 25 = +75 cr, or +100 cr without the purchase. It said +125 cr at best, which is 75 + 100 × 30 ÷ 60. If the deal that sent them back was the open one, the share of the shop did not grow again | [805], [607], [317] | settled |
| E69 | One receipt under two purposes, `flow` | The later entry is in doubt, the first one stands | The same, since 83139f7. Before, it doubted both. Vega owes 50 cr for a berth, and the same receipt stands under the guests too. The berths have 50 cr for certain, and `flow` said 0 to 50 cr | [805] | settled |
| E70 | A flow report whose own end is wider than that of the statement, `flow` | It shows the wider end and names the purpose, because one of the two reports is wrong | The same, since 2d727c6: `statement.narrower` lists the purpose with both ranges. Before, it did not say that the statement has another end. In 2,400 random weeks no verdict was surer than that of the statement, 9 of 4,798 were less sure, and 210 ends were wider | [801], [805] | settled |
| E71 | Goods that go back to their seller, and a loss after that, `flow` | They take their own origin first, also when they go back for nothing | The same, since 83139f7. Before, it took them from every origin in proportion. 30 plates that cost 300 cr lie there, and the shop buys 30 from Vega for 300 cr. It gives 20 back to Vega for nothing, which is aid of 200 cr. A raid takes 10 of the 40, which is 100 cr. The shop earned 400 cr, so it has 400 − 200 − 100 × 10 ÷ 40 = +175 cr. `flow` said +150 cr, although no entry is open, and refused the statement | [607], [317] | settled |
| E76 | A running job that a count does not find any more, `close` | It is missing with all that it has cost, and at worst that is a loss of the purpose that began it | The same, since 2845f2c. Before, it took the inputs as goods without a price and added what they cost at the ask. Ore for 40 cr and a fee of 3 cr went into a job that is gone. Without an ask the worst had no limit. With one of 5 cr for each of the ten ore it was −50 cr for the shop, and −43 cr is right | [203], [607], [805] | settled |

</details>

[101]: ../STANDARD.md#101--boundary
[102]: ../STANDARD.md#102--rights
[103]: ../STANDARD.md#103--units
[103.2]: ../STANDARD.md#1032--rounding
[104]: ../STANDARD.md#104--elements
[106]: ../STANDARD.md#106--moves-and-cells
[107]: ../STANDARD.md#107--the-standard-chart
[108]: ../STANDARD.md#108--six-dimensions
[201]: ../STANDARD.md#201--evidence
[202]: ../STANDARD.md#202--time-and-cutoff
[203]: ../STANDARD.md#203--unexplained-differences
[204]: ../STANDARD.md#204--corrections
[205]: ../STANDARD.md#205--events-in-one-tick
[206]: ../STANDARD.md#206--freshness
[207]: ../STANDARD.md#207--epochs-resets-rollbacks-and-new-versions
[300]: ../STANDARD.md#300--earnings-capital-and-custody
[301]: ../STANDARD.md#301--sales-and-services
[302]: ../STANDARD.md#302--orders-escrow-and-advances
[303]: ../STANDARD.md#303--buying-and-the-cost-of-a-pool
[304]: ../STANDARD.md#304--goods-won-by-work
[305]: ../STANDARD.md#305--jobs
[306]: ../STANDARD.md#306--stock-for-use-and-stock-for-sale
[307]: ../STANDARD.md#307--ships-stations-and-facilities
[308]: ../STANDARD.md#308--goods-on-the-way-and-freight
[309]: ../STANDARD.md#309--losses-and-insurance
[310]: ../STANDARD.md#310--loans-deposits-and-guarantees
[311]: ../STANDARD.md#311--tax
[312]: ../STANDARD.md#312--contributions-gifts-and-support
[313]: ../STANDARD.md#313--treaties-permits-access-and-discoveries
[314]: ../STANDARD.md#314--duties-that-run-with-time
[315]: ../STANDARD.md#315--fines-bounties-and-seizures
[316]: ../STANDARD.md#316--promises-and-exposures
[317]: ../STANDARD.md#317--dealings-inside-the-group-and-with-friends
[318]: ../STANDARD.md#318--nothing-sits-still
[400]: ../STANDARD.md#400--what-a-resource-is-worth
[401]: ../STANDARD.md#401--shared-constraints
[402]: ../STANDARD.md#402--explaining-a-change
[403]: ../STANDARD.md#403--independent-price
[403.1]: ../STANDARD.md#4031--sharing-by-price
[404]: ../STANDARD.md#404--the-lowest-price-to-sell-at
[500]: ../STANDARD.md#500--statement-of-replacement-and-growth
[501]: ../STANDARD.md#501--declare-the-baseline-before-scoring-it
[503]: ../STANDARD.md#503--price-a-feasible-plan
[504]: ../STANDARD.md#504--test-funding
[505]: ../STANDARD.md#505--test-expansion
[506]: ../STANDARD.md#506--what-the-replacements-use-up
[507]: ../STANDARD.md#507--exposure-to-one-raid
[508]: ../STANDARD.md#508--how-long-it-lasts
[600]: ../STANDARD.md#600--what-to-publish
[601]: ../STANDARD.md#601--financial-position
[602]: ../STANDARD.md#602--performance
[605]: ../STANDARD.md#605--replacement-and-growth
[606]: ../STANDARD.md#606--notes-and-exceptions
[607]: ../STANDARD.md#607--destinations-and-outcomes
[608]: ../STANDARD.md#608--what-may-be-withheld
[609]: ../STANDARD.md#609--one-page-for-one-pilot
[707]: ../STANDARD.md#r707
[801]: ../STANDARD.md#801--closing
[803]: ../STANDARD.md#803--rule-changes
[804]: ../STANDARD.md#804--adoption-proposal
[805]: ../STANDARD.md#805--materiality
[806]: ../STANDARD.md#806--an-honest-calendar
[902]: ../STANDARD.md#902--recognition
[904]: ../STANDARD.md#904--assurance-and-publication
[1001]: ../STANDARD.md#1001--responsibility
[1003]: ../STANDARD.md#1003--appropriations-and-spending
[1004]: ../STANDARD.md#1004--rollup-and-allocation
[1007]: ../STANDARD.md#1007--completion-and-close
[1009]: ../STANDARD.md#1009--members
[1101]: ../STANDARD.md#1101--claims
[1102]: ../STANDARD.md#1102--four-verdicts
[1103]: ../STANDARD.md#1103--from-files-to-a-verdict
[1104]: ../STANDARD.md#1104--premises-have-names
[1105]: ../STANDARD.md#1105--the-edges-of-a-period
[1106]: ../STANDARD.md#1106--coverage
[1107]: ../STANDARD.md#1107--seal-and-samples
[1108]: ../STANDARD.md#1108--two-parties-compare-their-books
[1109]: ../STANDARD.md#1109--what-no-public-file-shows
