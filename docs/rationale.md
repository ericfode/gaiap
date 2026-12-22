# Rationale

Why [draft 0.3](../STANDARD.md) says what it says, which options lost, what a program needs to follow a rule, and what the rule costs a pilot with one ship. The holes behind the rules are in the [register](gaps.md).

## How a rule was chosen

```mermaid
%%{init: {"flowchart": {"rankSpacing": 28, "nodeSpacing": 24}}}%%
flowchart TD
  H(["A hole"]) --> A{{"Would an answer change<br/>what somebody decides?"}}
  A -- no --> R["Refuse it, say why"]
  A -- yes --> B{{"Does a rule we have<br/>settle it already?"}}
  B -- yes --> E["Add a sentence there, or a<br/>row in the event finder"]
  B -- no --> C{{"Can a program compute it<br/>from what the game records?"}}
  C -- no --> D{{"Can the issuer write it<br/>down before the event?"}}
  D -- yes --> P["Make it an input<br/>of the policy"]
  D -- no --> O["Show the gap.<br/>Keep it open in the register"]
  C -- yes --> G{{"Can somebody follow it<br/>and still mislead?"}}
  P --> G
  G -- yes --> S["Tighten it, or print<br/>what would be hidden"] --> K["Rule"]
  G -- no --> K
```

## Eight ideas that settle most holes

| Idea | Rules | Holes it settles |
|---|---|---|
| Every amount moves from one place to another | [104], [106], [107], [203], [607] | K01, K03, K04, K06, C17, R55, L01, L02 |
| Cost follows the thing until the thing ends, and like things share it | [303], [304], [305], [307], [308], [309] | K08, K09, K12, R03, R06, R12, R47, M18, M19, M24, M54, M55, P68, T21, T30, T34 |
| What comes back costs no more than when it left, and what goes back was never given | [108], [302], [305], [307], [308], [309], [312], [317], [805] | R05, R12, R34, R48, C02, C27, T01, T02, T06, T08, T18, T43, T47, T49, T61, T75, T77, T88, T89, P80, P85 |
| Unknown is an answer | [101], [203], [206], [303], [607] | K16, K24, R31, R51, R69, R73, M36, P11, P54, P69, C18, C25, C38, C39, T03, T04, T19, L11, L46 |
| Say it before you see the result | [101], [303], [305], [306], [501], [806], [1001] | C07, C08, C09, C13, C24, C26, T20, P01, P03 |
| Only an outsider can set a price or keep an item alive | [317], [318], [403], [507], [607], [805] | C01, C03, C04, C05, C16, C29, C32, T16, T17, T22, T23, T24, T26, T27, T36, T37, T40, T41, T42, T44, T48, T51, T62, T64, T66, T67, T70, T72, T73, T78, T79, T92, L38, M53, P06, P74, P76, P81, P83 |
| A word, a cent or a far date passes no test | [203], [206], [207], [302], [306], [307], [318], [403], [504], [602], [607], [805], [902] | C54, C55, C56, C57, C58, C59, C60, C61, C68, C90, C93, T25, T28, T29, T32, T33, T38, T45, T46, T50, T53, T54, T55, T56, T57, T60, T63, T65, T85, T86, T93 |
| A verdict is what every possible history agrees on | [505], [607], [805], [1101], [1102], [1103], [1105] | K05, K22, R67, R68, P84, C11, C30, C35, P14, P16, P18, P19, P23, P28 to P34, P36, P66, P67, P78, P79, P82, P89, T31, T35, T52, T58, T59, T68, T69, T71, T74, T76, T80, T82, T83, T84, T94, L43 |

## What it costs the smallest operator

| A pilot with one ship does this | When | For rule |
|---|---|---|
| Saves the game's log and the list of fills | Every week, before they expire | [201] |
| Counts tank, hold and ships, and copies the wallet from the log | At 00:00 UTC, at the start and at the end | [201], [203], [206] |
| Writes the fuel of a trip beside what the trip brought | Every trip | [304] |
| Looks at the bids for what is for sale, and at what others paid for it | At the end | [306], [403] |
| Copies the game's lists of open orders and jobs, and adds loans and promises, each with its age | At the end | [203], [302], [316], [318] |
| Notes what is still owed for money that came in: a time, goods, a part of later sales | Only then | [302], [310] |
| Copies the page and fills it in | At the end | [609] |

Everything else in the tables below is work for a program, or for a group that shares its result.

## Reasons, rule by rule

<details open><summary><b>Section 100</b>: who, what, and in which unit</summary>

| Rule | Chosen | Rejected, and why | A program needs | One ship |
|---|---|---|---|---|
| [101] | Inside means: the group decides **and** keeps the result. Nobody classified is `unknown` | *Everybody on the roster*: it lists guests too.<br/>*Everybody one operator runs*: no outsider can see that.<br/>*Independent by default*: a forgotten friend would look like a customer.<br/>*Independent because the policy says so*, or run by the game: one word would switch off every test for friends.<br/>*The pilot says afterwards what was private*: only the bad deals would be.<br/>*Unknown is worse than a friend*: nobody who sells on an exchange would ever get an answer.<br/>*The tie of today for every old event*: who joins would turn the support of last month into capital.<br/>*Only the tie of the day*: a friend would join the day after the deal.<br/>*A friend's receipt supports a cost*: it can name any price.<br/>*Only who holds a part of the group has a tie*: the group could buy a third of its best customer.<br/>*Stop when the group ends*: what the leader was handed for the others would vanish.<br/>*A new name is a new group*: its debts would vanish with the old name.<br/>*A pilot in two groups*: one wallet would back two loans.<br/>*One friend makes the whole organization a friend*: a single second pilot among 600 would leave every deal with them open.<br/>*Each name is a party of its own, for a price too*: two pilots of one faction could name any.<br/>*A report on the best station alone*: the losses of the others would be nobody's | Dates per pilot and ship, a kind per party, the public roster | One line: "the group is me" |
| [102] | Whoever gains or loses with the thing owns it | *Whoever's locker holds it*: anybody can put goods anywhere.<br/>*Whoever may move it*: an officer's key is not ownership.<br/>*Goods are what lies on a shelf*: each rule on friends, loans and gifts would have to name ships again | Owner and holder per lot | Nothing, unless goods are lent |
| [103] | Units stand side by side | *Tokens and dollars at a rate*: any rate is invented and moves the result.<br/>*Leave them out*: a gain of 18 cr may have taken a day | Tokens per order, hours per pilot | Optional |
| [103.1](../STANDARD.md#1031--double-entry) | An entry is made of moves, so it cannot be out of balance | *Lists of debits and credits*: three against four do not say what paid for what.<br/>*Ore against plates*: a recipe need not keep the count | Nothing beyond the entry | Nothing |
| [103.2](../STANDARD.md#1032--rounding) | Running totals, to the nearest, halves up | *Each part by itself*: parts can miss the whole.<br/>*Always down, the rest to the last*: the last one pays for all.<br/>*Running totals, always down*: the first withdrawal is always too cheap.<br/>*Largest remainder*: ties need a second rule.<br/>*Fuel and fees each by itself*: together they would take 4 where the whole takes 3.<br/>*Test a rounded share*: 33 cr would pass as a third of 100 | The order of the weights | Nothing |
| [104] | Everything in full, nothing set off, nothing in advance | *Net with the same party*: a reader loses both sizes, and one side may never pay.<br/>*Put something aside for bad weeks*: a good week would pay for a bad one, and a reader would see neither | Nothing | One more line |
| [105] | Six questions in one order | *By the label of the receipt*: it says how it was paid, not why.<br/>*All that comes in is income*: loans and gifts would be earnings | Other side, terms | A thought per odd receipt |
| [106] | One amount, one cell to one other cell | *Postings, many to many*: nobody can follow a credit through them.<br/>*Money here, goods in another system*: goods get lost in between | One row per amount | "From, to, how much" |
| [107] | One chart with codes for money, goods, hours and results | *Own accounts and a mapping*: every mapping is a second standard.<br/>*A code per item or mission*: the dimensions do that | The chart | About ten codes |
| [108] | Six dimensions, and missing stays missing | *Free tags*: two words for one thing.<br/>*More of them, such as ship, route, skill*: lot and purpose already name them.<br/>*Spread what has no purpose*: hides how much nobody planned.<br/>*Hours as the pilot calls them*: nobody calls it idle to sit still.<br/>*An entry without a pilot is nobody's*: one more word left out would hide the fuel, although the ship that burned it is known.<br/>*The one who counted answers for it*: whoever looks would be blamed, and nobody would look.<br/>*A hold is a place like any other*: what the store sold could come back into a ship beside it, as a new purchase | The purpose, written into the order | Place and item |

</details>

<details><summary><b>Section 200</b>: evidence and time</summary>

| Rule | Chosen | Rejected, and why | A program needs | One ship |
|---|---|---|---|---|
| [201] | A record proves what it proves and no more. Like events may be summed inside 100 ticks | *Trust the request*: the server may refuse, or not know.<br/>*Sum by day*: hides a bad trade in an average.<br/>*Never sum*: a large fleet has too many like events to read.<br/>*Sum across other events*: a sale in the middle would find an empty shelf | Source, id and time per event, and the daily balance in the log | Save the log |
| [202] | After the start, up to and including the end. Undated entries are listed | *Start included, end not*: a count at the end would fall into the next period.<br/>*Undated entries stop the close*: one bad row would stop everybody.<br/>*The middle of an interval*: a moment nobody saw.<br/>*No cost for goods without a time*: the list would not say how much is missing.<br/>*Only two clocks*: nobody could tell late news from news held back | Three clocks per entry | The log has the time |
| [203] | Book the gap at once, keep it open, clear it only with evidence | *Set the books to the count, call it "other"*: nobody looks again.<br/>*Book the likely cause*: a guess becomes a fact in the next report.<br/>*Net found and missing*: two errors look like none.<br/>*Clear the newest first*: an old gap lives for ever.<br/>*Every explanation at the time of the count*: a fee of day 2 would look like one of day 4.<br/>*What a first look finds is found*: every store that nobody had read would be a gap.<br/>*A count is a count, whoever writes it*: who took the money would also write that it is there.<br/>*Ships need no count*: the dearest things would be the only ones at which nobody looks.<br/>*What is on its way needs none*: whoever sold it there has the same receipt.<br/>*A wallet that nobody knew was there all along*: a friend's loan would stand in the opening | Counts, and which line an entry clears | Two counts |
| [204] | A correction is a new entry. An issued report stays | *Change the old report*: then no report can be relied on.<br/>*Issue again for every cent*: no report would be final.<br/>*The difference, whatever was wrong*: one entry would speak of two places.<br/>*Take all of it back, whatever was wrong*: two large entries for one cent.<br/>*The record of the old entry covers the correction*: one typed line would make a bill disappear | When each entry was admitted, and what it corrects | One line |
| [205] | In before out, one average per moment | *Order of the log*: two logs have no common order.<br/>*Each withdrawal at the average so far*: the answer depends on the order.<br/>*Refuse a circle*: one odd tick would stop the report.<br/>*Cut a circle by name alone*: goods would be found that nobody had.<br/>*Write down first*: what is sold at that moment would look cheaper | Per moment: pools before the pools they feed | One action per tick, so nothing |
| [206] | Past its age limit, evidence is shown and decides nothing | *Print the age only*: every reader has to judge alone.<br/>*A limit per item in this text*: nobody has the data for it.<br/>*Any limit the policy likes*: with a year every old count is fresh, and with a minute no bid can show a loss.<br/>*Only what was seen before the end*: whoever looks five minutes later would have to count twice | The time of every count, price and roster | A count at the end |
| [207] | Close the epoch, count, show a bridge | *A reset as a loss*: nobody lost it to anybody.<br/>*Carry old net assets on*: no server backs them.<br/>*A swap as a sale*: there is no buyer and no price.<br/>*A payment that came back makes the goods free*: they were bought, and the next ones would look dear.<br/>*New books whenever it suits*: a friend's dear ship, an old claim and a losing order would lose their past | Epoch and version, a count after a reset or a restart | One count |

</details>

<details><summary><b>Section 300</b>: what every event does</summary>

| Rule | Chosen | Rejected, and why | A program needs | One ship |
|---|---|---|---|---|
| [301] | Revenue when finished, at the full price | *When ordered or paid*: an advance would be income.<br/>*After fees*: hides what the market takes.<br/>*Bonuses at their expected amount*: work without a decision.<br/>*On credit only once the money comes*: water that a guest drank would still stand in the store.<br/>*Any record of paying makes a claim certain*: a payment of 5 cr would stand for a bill of 500 | Completion, price, fee, party, what the party has paid before | What the receipt says |
| [302] | Only a fill buys or sells | *A posted order is a purchase*: it can still be cancelled.<br/>*Escrow as a cost*: what comes back would be income.<br/>*The receipt of the posting is enough*: a cancelled one has it too.<br/>*A right that was handed over is sold*: whoever sells a berth for a year would earn the year in a day | Order id, money set aside, fills, the lists of open orders, jobs and missions, the term of what was sold for a time | One line per open order |
| [303] | One average per item and place, unpriced units travel along | *First in, first out*: like units cannot be told apart, and layers are work.<br/>*What is set aside has a cost of its own*: who sets the cheap units aside can choose which cost leaves.<br/>*Unknown cost at market price*: a quote would create profit.<br/>*Unknown cost at zero*: luck would look like skill.<br/>*A price of zero is a cost of zero*: a gift with a receipt would look like skill too.<br/>*One fee by units*: 100 ore would pay the fee of a ship | Price, fee, tax, freight per purchase | One pool per item |
| [304] | The trip is one lot. Its cost is shared by [403.1] | *Ore at market price*: profit before a sale.<br/>*Fuel as a cost at once*: ore on the shelf would look free.<br/>*Pilot time as a cost*: nobody paid it, and any rate is invented.<br/>*A trip lasts until the ship is home*: whoever sells on the way would have the sales now and the fuel later | Trip id on fuel and landings, prices | Fuel beside what it brought |
| [305] | Normal runs carry the fixed cost, the rest is idle. Products are as well known as their least known input | *All rent into goods*: an empty facility makes a fat stock.<br/>*Normal is what the policy says*: with one run a day nothing would ever be idle.<br/>*No rent into goods*: making always looks cheaper than buying.<br/>*By-products at zero*: the main product pays for them.<br/>*The average unpriced share*: a plate is only known if ore and fuel both are | Recipe, units per run, normal runs | Nothing without jobs |
| [306] | Sale stock never above what bids would pay, and never written up again | *Everything at market*: quotes create profit.<br/>*Write supplies down too*: water in the tank is worth its use.<br/>*Take a write-down back*: a good week could be saved for later.<br/>*"For use" without a limit*: one word would end every question about 1,000 plates.<br/>*Test only the shelf*: whatever is dear would go into a job on the last day.<br/>*Let a job go because its product is for use*: the same with one more word.<br/>*The bid as it stands*: nobody ever receives it in full.<br/>*The average of all places*: cheap ore at the mine would hide dear ore on the shelf.<br/>*Whatever left a place was used there*: ore on its way to a buyer would pass as a supply.<br/>*Test the cost that is left after a write-off*: 12 cr this week, then 4.80 and 1.92, and nothing has happened.<br/>*No test until every fee and way is known*: a loss that is certain would stay hidden | "For sale" or "for use" per item, fresh bids with depth, the fee of the last sale at a place, what a job will give and still costs | A look at the bids |
| [307] | Wear only by a rule others can check | *A guessed life*: hulls do not wear, so the number would be an opinion.<br/>*A cost on the day of purchase*: the day the ship is lost would show nothing.<br/>*What is left over the life that is left*: 5 centi-cr over 4 uses would be 1 + 1 + 2 + 1 = 5 instead of 1 + 2 + 1 + 1 = 5, and would change with how often somebody books.<br/>*Ready when everything is finished*: something is always missing, and running costs would hide in the station.<br/>*A ship for sale at its cost*: an old fleet that nobody wants would look worth what it was | Cost per lot, an end date or a number of uses | One line per ship |
| [308] | Freight to your own place is cost, to a buyer it is expense. What comes back costs no more than when it left | *The carrier's stock*: the carrier never owns it.<br/>*All freight into goods*: flying in circles would raise stock.<br/>*All freight as expense*: ore at the refinery would look too cheap.<br/>*The cheaper of two ways as freight*: the goods keep the cost of the other way, and a circle through three places has no two ways | Shipment id, both places, fee, reward, what left each place within the idle limit | What you carry out and bring back costs what it did before |
| [309] | The loss in full, the help on another line | *Loss after insurance*: hides what was destroyed.<br/>*An own wreck as an asset*: anyone may take it.<br/>*Insurance when asked for*: it may not be paid.<br/>*Carry the premium to its last day*: nothing covers a ship that is gone.<br/>*The cause is enough*: "robbed" says nothing about a friend who did it | What each lost lot was carried at, the cause, who did it | One entry |
| [310] | Interest by time passed, bad claims by [318], cover for freight as a guarantee | *Interest when paid*: a loan across the close would look free.<br/>*Interest as part of what is being built*: whoever builds longer would own more.<br/>*A percentage for bad loans*: there is no history to take it from.<br/>*The premium day by day*: nobody knows on which day the trip ends.<br/>*A cover paid out as bad luck*: who gives cover every week pays now and then.<br/>*Each loan beside its own pledge*: nobody would see that one ship stands behind two.<br/>*A claim given up as a gift*: a sale that a friend never paid would stay a profit.<br/>*A tenth of all later sales is a good like any other*: a group could sell its future and show a profit every day.<br/>*Interest by time for such a loan*: nobody knows how long the sales take.<br/>*Borrowed goods as stock*: the shelf would look full of things that have to go back | Terms, due dates, payments, the freight receipts of the treasury | Only with loans or an own station |
| [311] | Tax in the period that earned it, from the game's estimate | *When paid*: a good week looks better until the bill comes | The estimate, the rate, past losses | One number per close |
| [312] | Own circle: capital. Others: support | *All gifts as income*: a friend could buy a good result.<br/>*All gifts as capital*: a station that lives on the Reserve would never say so.<br/>*A friend's mercy as a gain*: a loan and a kind word would make a profit.<br/>*A gift at what it once cost*: every bad stock would end with a friend, and no report would show a loss.<br/>*What is paid in is capital, whatever happens next*: a friend's money for one night would cover every debt | The kind of the giver | A label |
| [313] | Four tests, then an asset that wears to its end date. Without an end date it does not wear | *Treaty fees as assets*: the partner can leave tomorrow.<br/>*All rights as costs*: a berth fixed for 30 days does last 30 days, and a licence serves every ship that follows | End date, and who can end it | Rare |
| [314] | Finished cycles times rate, paid or not. What a pilot may keep is pay | *When paid*: arrears would be invisible.<br/>*By the hour*: the game charges per cycle, and an unfinished cycle is not charged.<br/>*One rate for the period*: at an empire station the rent follows the cost of power and life support, and changes from day to day.<br/>*Every credit sent to a pilot is pay*: most of it buys fuel for the group.<br/>*A distribution is what the leader calls one*: pay would vanish from the result.<br/>*A reward for staying on the day it is due*: four weeks of pay would hit one day | Rate, finished cycles, what each pilot may keep | Only with facilities |
| [315] | From the deed, as far as it can be collected | *What was assessed*: the game lets the rest go.<br/>*When paid*: a bounty would be hidden until the police come.<br/>*Fines between factions as debts*: nobody can collect them | Notice, amount collected | Rare |
| [316] | A list with the most each promise could cost. A debt only once it has gone wrong | *Promises as debts*: the other side has not done its part.<br/>*"Probable" losses as debts*: two readers, two answers.<br/>*Nothing at all*: 8 cr of pay can carry 4,100 cr of risk | Terms of open promises | A short list |
| [317] | Inside cancels. Friends and unknown parties get their own line | *Cancel friends too*: they are outside, the credits are gone.<br/>*Let the issuer swear it was a fair price*: nobody can check it.<br/>*Forbid it*: alliances live on it.<br/>*Book what a friend's price gave or took as a gift*: cost is what was paid, and the books would change with every quote.<br/>*Undo every deal with a party that buys and sells*: most honest partners do both.<br/>*Test the whole sale when half of it is back*: goods on the shelf would count as given away.<br/>*Only an agreement to take goods back undoes a sale*: a right to return them does the same.<br/>*Whoever pays rent has sold*: a high rent would pay for a high price.<br/>*Only goods come back*: one hauler could earn 420 cr every week.<br/>*Who joins has bought*: each new member could bring a profit.<br/>*A gift is gone*: a friend could carry the profit of a good week into a bad one.<br/>*Any purchase may name any sale*: a true loss could be undone with goods of somebody else.<br/>*Only what was sold first comes back*: who buys first and sells back would turn a loss of 10 cr into a gain of 45.<br/>*Match whatever the place*: a trader with one partner at two stations would have sold nothing in a good week.<br/>*Leave independent parties out*: two groups could sell each other the same goods all week, and both would show a profit | The name on the other side of each fill | "None" is an answer |
| [318] | One limit for everything open, then only what evidence supports | *A limit per kind in this text*: twenty numbers nobody can defend.<br/>*A short limit for everything*: with one hour every round trip would be a sale again.<br/>*The manager's view*: that is what the rule is for.<br/>*Everything to zero*: a right to a refund is worth something.<br/>*Any payment keeps a claim alive*: a cent a week would do.<br/>*Wait for the agreed date*: two friends can agree on any date.<br/>*Every loan is a new claim*: each one could pay for the last.<br/>*Write off by every rule that fits*: crates that cost 100 cr would lose 140 | The last outside evidence per open item | A look at the list |

</details>

<details><summary><b>Sections 400 and 500</b>: worth, replacement, growth</summary>

| Rule | Chosen | Rejected, and why | A program needs | One ship |
|---|---|---|---|---|
| [400] | One measure per question | *One fair value for all*: it would mix what was paid with what is hoped for | A label on each number | Nothing |
| [402] | Six steps in one order | *The issuer picks the order*: one change, two stories.<br/>*The average of all orders*: fair, and nobody can redo it by hand.<br/>*Quantity and price only*: hides sales that moved to a worse place | Units, amount and place in both periods | Only when comparing |
| [403] | A price needs somebody without a tie behind it, and depth | *The game's market value*: with few trades it is a cost, not a price.<br/>*The last trade*: two friends can set it.<br/>*A bid of zero*: what nobody wants would look free, and the rest dear.<br/>*The best bid for all units*: it covers only a few.<br/>*More than three pairs*: small markets would have no price at all.<br/>*Three pairs anywhere in the galaxy*: they say nothing about an offer at this station.<br/>*The whole depth after three small trades*: one unit each would back a bid for a thousand.<br/>*Every fresh bid is a price*: most of them hope for a bargain, and for 100 cr a rival could write off the plates of every group.<br/>*A bid without an ask beside it never counts*: who leaves the asks out would gain by it.<br/>*The price at the end tests every deal*: a fair purchase would look dear as soon as the market falls.<br/>*Only a bid that somebody has sold to*: a rival can sell to a friend.<br/>*A dear ask is no price either*: people pay it. On 21 December 2026 goods went for about the ask of their place, also where others asked a tenth of it elsewhere.<br/>*The lowest ask anywhere tells whether a bid is serious*: that was wrong for 87 of 474 goods and places, the asks of the place first for 58.<br/>*Only open orders count*: 195 of these 474 had a serious bid. With what others paid that day 427 have a price. Without it a friend who pays what strangers paid an hour before would turn the verdict to unknown.<br/>*A price on somebody's word*: any price would do.<br/>*The cheapest ask anywhere beside a friend's price*: a mine ten jumps away would make every favor look small.<br/>*A price seen after the event, to book it*: the books would depend on what came later.<br/>*No price at all unless somebody asks at the very place*: fuel from an allied station would turn every verdict to unknown, and leaders would call the ally independent | Who posted it, depth, time, place, what a way costs, the last 7 days of fills with their units | The market page |
| [403.1] | Known prices come first, the rest goes to what has none | *By units as soon as one price is missing*: gravel in the hold would take most of the cost.<br/>*Zero for what has no price*: it would look free and not unknown.<br/>*By price over all deliveries to come*: nobody knows those prices yet.<br/>*An own rule for bundles, trips, jobs and stations*: four programs for one question | A price or "none" per thing | Ore and gas from one trip |
| [404] | Two prices per item for sale | *Cost alone*: a sale with a profit can leave the shelf empty.<br/>*A share of what bids say*: it follows the market down.<br/>*Forbid sales below it*: a report describes, it does not decide | Pool cost, fee, price of a new unit | Two numbers |
| [500] | A path of questions to one of six words, for each operation and for the group | *A score*: nobody can act on 7 out of 10.<br/>*Only a verdict for each operation*: the trip they share would belong to nobody.<br/>*A share of that trip for each*: it needs a key, and every key can be argued about | All of [501] | "How many more trips?" |
| [501] | Eleven inputs, each with a moment when it is fixed and an answer when it is missing | *Missing means zero*: a floor nobody named would be met by everybody.<br/>*Last period as the baseline*: a worse service would pass.<br/>*Everything fixed before the period*: nobody knows next week's prices.<br/>*Ships and pilots as the issuer lists them*: a hauler on paper would feed every station | The baseline, dated before the period | Fuel for the next trip |
| [503] | A plan is a list of dated steps. A program follows and prices it, and never has to find it | *Replacement at old cost*: the market has moved.<br/>*The cheapest quote*: it may be shallow or far away.<br/>*The program looks for the best plan*: two programs find two, and nobody can show that there is no third.<br/>*A plan that fails proves a shortage*: another one may work.<br/>*A list of busy ships beside the stock*: it misses the pilot, the place and the hold. A ship is taken and given like a crate.<br/>*Every place back to its old stock*: goods that were moved on purpose would have to fly back.<br/>*Only what is missing at the close*: who buys an hour earlier would seem to pay nothing.<br/>*Leave the size of a tank to the player*: a plan would pour 30 into room for 10.<br/>*Test a plan only when it is made*: one that never comes true would pass every week | The steps, quotes with depth, stock at the start, purchases of the period, losses of three periods, where pilots and ships stand | One look at prices |
| [504] | Surplus without and with support. The first one decides | *Support as a collection*: a station that needs a patron does not keep itself.<br/>*No line for support*: nobody would see that it survives.<br/>*Other needs as the issuer states them*: rent that was paid last week would be forgotten.<br/>*Leave out what a reserve brought, as in 0.2*: the plan replaces it, so the same goods would count twice.<br/>*A friend's price at face value*: a patron could keep any station alive, and nobody would see it.<br/>*Only what was paid in cash*: a bill paid a day later would change the verdict.<br/>*A surplus is enough*: the money for the plan may already be in a new ship.<br/>*Cash as if no support had come*: a gift that paid for a shuttle would look like a drain.<br/>*What is in the till can be paid out*: the money for the plan and for the debts is in it | Support on its own code, running costs by the other side of the move, debts with their dates and what they are for | One subtraction |
| [505] | Funded only when a named larger service passes, achieved only when counted | *Growth when cash rises*: a loan would be growth.<br/>*The best plan as proof of a limit*: another plan may do better.<br/>*The largest step that can be paid*: a search, with as many answers as programs | One declared step | Optional |
| [506] | Runs from net output and the chain's own use, whole runs only | *Count the last step*: 34 of 40 units arrive.<br/>*Fractions of runs*: half a run does not exist | Recipes, fuel per route | Fuel there and back |
| [507] | What one bad day costs at each place | *How likely it is*: nobody has the data.<br/>*Insurance value*: it is not what a new one costs.<br/>*Whoever insures it*: a friend's cover is a friend's word.<br/>*Stations only*: goods are lost on the way too.<br/>*Enemies only*: a pilot with the keys needs no weapon | Stock and assets per place, cover, prices | The ship itself |
| [508] | Full cycles left, the smallest decides. What is spare or short. Periods that the cash pays for | *Days from an average*: a stock nobody counted would look fine.<br/>*Use in whole units per cycle*: a filter that lasts ten cycles would count as none, or as ten.<br/>*Bands of need with a price for each*: the prices were guesses.<br/>*Cash at the close ÷ gap*: the goods have to be paid before the guests pay | Count, use as units and cycles, agreed deliveries, floor | Trips left in the tank |

</details>

<details><summary><b>Sections 600 to 1100</b>: reports, checks, members</summary>

| Rule | Chosen | Rejected, and why | A program needs | One ship |
|---|---|---|---|---|
| [600] | A seventh statement for destinations and outcomes | *A note about it*: notes are not added up, so nobody sees what is missing | Purposes | One page is enough |
| [601] | Own lines for what is away, unfinished or unpriced. Only credits are cash | *Bonds and tokens as cash*: somebody has to buy them first | States of goods, basis per line | One line each |
| [602] | "Repeats" is computed from three periods. What is left without one-time lines and without friends | *The issuer's label*: losses are always "one-time".<br/>*Anything above zero counts*: a cent in two weeks would make a windfall repeat.<br/>*Each line by itself*: a loss every week would be one-time under a new name each week.<br/>*Split a line into a usual part and the rest*: a cost that grows every week would be half one-time.<br/>*Friends only in a note*: the word "profit" would still rest on them.<br/>*Take a friend's deal out with all that belongs to it*: old stock would go to a friend at cost, and no answer would show the loss.<br/>*Count all of the cost as lost where nobody else bids*: hardly anybody bids for rare goods, so each such sale would show a loss that nobody has seen.<br/>*A longer history*: a new group would wait too long.<br/>*A profit of its own for each station*: it needs invented prices. A cut of the same lines needs none.<br/>*A purpose for each wing*: its pilots work for many purposes.<br/>*The result of a place alone*: the largest place would always look best.<br/>*What is tied up by place alone*: a hauler that flies all week stands nowhere for long, and nobody asks what it earns for its price.<br/>*What lies there at the end*: a shelf that is sold empty on the last day would seem to have cost no money | Three earlier periods, or the chart's default | The default |
| [604] | Corrections and gaps on their own lines | *Inside the result*: a good week would hide a bad one before it | Which entries correct which | One line |
| [605] | Verdict, limit, cash, exposure, cycles left on one page | *Only the verdict*: nobody can act on a word without its limit | Results of 500 | "4 more trips" |
| [606] | One table of lists, each with its rule. "None" is an answer | *Free text*: nobody can see what is left out.<br/>*Only lists that hold something*: an empty one looks like a forgotten one | Ages, bases, parties | Five lines |
| [607] | Every amount ends once. Verdict per purpose. A list of leaks | *Follow a sale's cash into a purchase*: cash has no name.<br/>*Spread costs without a purpose by hours*: hides them.<br/>*One score per pilot*: a guard earns nothing and may be worth most.<br/>*Count what a watch prevented*: nobody can show it, and any number would do.<br/>*`pays` for a mine that sold nothing*: its ore went on to others, who should be judged.<br/>*`feeds` for goods on the shelf*: nobody has taken them.<br/>*`pays` on a friend's price*: nobody independent has offered it.<br/>*What a friend sells back for less is a gain like any other*: the friend would pay 100 cr, take 60 back, and the shop would have earned 40.<br/>*`unknown` for every sale to a friend*: at the independent price anybody would have paid it.<br/>*Doubt every cheap purchase too*: sellers on an exchange have no name, and a good buy is no favor.<br/>*Every delivery counts*: ten crates could reach a goal of thirty.<br/>*`quiet` whenever nothing was sold*: 40 hours of work would vanish.<br/>*A gain on a round trip is no sale here either*: a shop with 35 cr more in its purse would `cost`.<br/>*An order holds what the group holds*: other people's stock could save any order.<br/>*Each report judges its own week, for orders too*: the cost falls into the first week, the sale into the second, and the second says `pays`.<br/>*The latest end date*: an order that moves it is never late.<br/>*Leave leaks to the reader*: they sit in 600 pilots' entries.<br/>*Compare only what was made with the market*: a fetched crate can be dearer too.<br/>*Half of any period is long enough to call stock still*: a report of one day would ask about every crate.<br/>*Hours stay where they were worked*: the shop would look like the best work, and the mine behind it like none.<br/>*A loss that names no purpose stays without one*: an order that nobody ever paid would say `pays`.<br/>*A loss is a matter of the purpose that it names*: the watch would carry the losses of every order, and nobody asks a watch for a profit.<br/>*Verdicts without the common costs*: every purpose would pay, and nobody the rent.<br/>*Common costs without a word*: a shop would be closed that pays for a part of the rent.<br/>*Goods at their market price in the books*: a quote would create profit.<br/>*Goods at cost in the leaks, too*: cheap ore of one's own would make every refinery look good, also one that turns 800 cr into 520.<br/>*`costs` as soon as support is needed*: a public service may live on it for years. The question stands among the leaks | Purposes, goals dated before the work, results | Optional |
| [608] | Hide names, never amounts | *Hide whole lines*: the bad one would be the hidden one.<br/>*Hide nothing*: routes and stock levels invite raids | An alias table, a row for what is withheld | Nothing to hide |
| [609] | One complete page | *The same report for all*: a single pilot would not make it | Log, two counts, promises | The page |
| [801] | The status follows from checks | *The issuer declares it*: "closed" would mean "finished typing".<br/>*Each report judges a purpose in its own way*: two programs differed on 191 of 1,064.<br/>*Accept a sum that is off by a little*: one cent shows that a program is wrong.<br/>*Follow the standard in part and stay silent*: the part that is left out is the one that matters.<br/>*A program books what it finds*: nobody would have agreed to it, and one journal would give two reports | All sums, open items | Four words |
| [803] | Three kinds of switch | *Work out all history again*: old evidence is gone.<br/>*Switch when you like*: the switch would come in a good week | The date of adoption | Start with a count |
| [804] | Two separate programs must agree on 22 cases | *One reference program decides*: its faults would become rules | The cases | Nothing |
| [805] | Material means: a verdict depends on it | *A fixed share*: 1 % can turn a verdict, 10 % may not.<br/>*Add up every row that fits*: one sale would be lost twice.<br/>*Only the entry itself is open*: one typed purchase would make every later sale cheap.<br/>*Add up what each open entry changes*: of 1,000 ends in random weeks it finds 761, and 87 look better than they are. The rounds find all 1,000.<br/>*Try every combination*: 20 open entries have more than a million.<br/>*Stop a long search without a word*: a cheap purchase in 1,490 parts would be sure to pay again.<br/>*A loan to a friend lowers only the assets*: a shop that lends its takings to a friend would still `pay`.<br/>*Doubt every price above the market*: whoever finds a buyer that pays well would be punished. Only when both deals with one party are dear, one may pay for the other.<br/>*Rounds from the books as they stand only*: of two typed sales in front of a real one, each hides what the other does.<br/>*Turn each entry alone, never two together*: of 3,000 ends in weeks with six or seven open entries it misses 89, by up to 61.04 cr. With every two it misses 4.<br/>*What has no time was there from the start*: a sale of day 1 may have cost more than any later one, or less.<br/>*Try the start and the moment after each entry*: between two entries a limit of seven days can end, or a price can change.<br/>*Uncounted stock concerns the group alone*: a shop that does not count would stand better than one that does.<br/>*The largest gap only*: many small ones add up.<br/>*What to clear up, by amount*: the largest gap may change no verdict.<br/>*Judgment*: two readers, two answers.<br/>*Leave an unknown buyer out of every answer*: the credits are there, whoever paid them.<br/>*"Unknown" as soon as one cost is*: a loss that is certain would look like an open question.<br/>*The price of the finished product as its worst cost*: what is known would count twice.<br/>*The dearest ask anywhere as the worst cost*: one odd offer would open every answer.<br/>*What a friend was paid is what a ship is worth*, what a friend says it cost, or what a friend was paid to help make it: two friends could cover any debt.<br/>*Whoever took it in a swap has shown what it is worth*: one swap would wash every price.<br/>*What a ship cost too much concerns only the debts*: a week could earn 20 cr and hand 410 to a friend.<br/>*Only a friend takes money back*: the friend would join for one night.<br/>*The same for what is for sale*: the bids test it, or nobody does and it is worth nothing at worst.<br/>*An independent customer has paid*: with a loan from the group it would pay any price.<br/>*Aid is gone once it is given*: it would come back as the profit of the shop.<br/>*Whoever borrows from the group is a friend*: every honest loan would be worth nothing at worst.<br/>*A friend's promise is as good as a payment*: a sale on the last day would cost nobody anything.<br/>*Only a gift can go back*: the friend would pay 500 cr for a ship that is worth 90.<br/>*What nobody bids for is worth its cost*: plates that nobody wants would cover any debt.<br/>*What nobody bids for counts by its size*: no group that holds goods could ever close a report.<br/>*Take each write-off as it is*: a good week would hide a profit for a bad one.<br/>*A friend who pays after the end has paid*: the money could go back after the cutoff.<br/>*A receipt twice is a repeat only at the same moment*: one minute would be enough to earn twice.<br/>*Each half of an entry by itself*: the goods would be gone and the money would never have come.<br/>*An opening as a whole too*: its debts would vanish with the ship that nobody can show.<br/>*What an unknown party sold is worth nothing without a price*: most sellers have no name.<br/>*What names no purpose concerns no purpose*: whoever leaves it off the fuel receipts looks good.<br/>*It could belong to every purpose*: one forgotten rent would open 300 verdicts.<br/>*Corrections on their own line are enough*: who books a third of the fuel a day late looks good every week | Worst and best value of each open item | One comparison |
| [806] | Fixed periods, lowest cash, what happened after | *Average cash*: hides the day it ran out.<br/>*A free choice of the closing day*: it would be the best day.<br/>*Any hour will do*: at two moments of the day somebody else counts for you.<br/>*Three short periods are enough to look back on*: in a report for each day every weekly loss would be one-time.<br/>*Late is late*: a loss that was seen in time and kept back is another thing.<br/>*Only what happened before the end counts*: a claim would be in doubt that everybody saw paid | Balance after every moment | Two numbers |
| [902] | Shares count when they are paid for, and own shares are nobody's asset. Paid out stands beside earned | *A signature is an asset*: a friend could sign for any sum.<br/>*Whatever is called a share is capital*: a deposit with another name would hide a debt.<br/>*Own shares at what they cost*: a group could grow by buying itself.<br/>*Name two groups that hold each other in a note*: the net assets of both would still be too high.<br/>*Say only that a distribution was paid*: the money of the next holders would look like a return.<br/>*A price for work that was paid in shares*: nobody paid it | Each issue with number, price, buyer and payment | Nothing |
| [904] | Who checked, what and of which kind | *"Checked" without a name*: the word of a friend would look like that of an outsider | Name and kind of the checker | Nothing |
| [1001] | Aim, goal, officer and limit before the work | *Goals written later, or an aim that is changed*: they are always met.<br/>*A goal of zero*: it is met before the work.<br/>*A purpose guessed from the route*: two orders fly the same route.<br/>*A reason in words for another purpose*: nobody can check it.<br/>*A low goal fails*: nobody can say what is low. The last result beside it says it | The register of work, with dates | Optional |
| [1003] | A payment to the officer who answers for it is printed | *Forbid it*: a small group has one officer, and pilots must be paid.<br/>*Ask for a second signature*: the game has none | Officer and receiver of each payment | Nothing |
| [1004] | Hours stand beside credits. A price for them is a guess of whoever makes it | *Every report estimates what the hours could have brought elsewhere*, as in 0.2: any rate is invented, and two programs would print two numbers | Nothing | Nothing |
| [1007] | A difference is explained above the limit of the policy | *Every difference that matters*: two readers, two lists | The limit | Nothing |
| [1009] | Each member sees paid in, taken out, holds, is owed, and may object | *A ranking by profit*: a scout brings none.<br/>*Nothing*: the first to leave decides what is theirs.<br/>*Only the group's numbers*: a pilot who disagrees could only leave | Entries by pilot, goods by holder | Nothing |
| [1100] | Four verdicts, each true in every history that fits the files | *"Verified" as one word*: it could mean one number or all.<br/>*A probability*: nobody knows the odds of a hidden sale.<br/>*Trust in the issuer's data*: then there is nothing to check | The public files around both ends of the period | Two saved files |
| [1101] | A claim about a counter counts as the counter does. A bridge leads there from the line | *Compare the line itself*: one sale between two members, and an honest report looks false.<br/>*Report what the counter shows*: a group would earn by selling to itself.<br/>*Call it noise*: then every difference is noise | The price of each deal between members, and what was bought back | Nothing. A single pilot has no bridge |
| [1103] | Least and greatest, compared with the claim. Limits that cross are a conflict | *Take the source that fits the claim*: every claim would find one. The limits of all sources hold at once.<br/>*A zero is a number*: the nightly file shows 0 for the treasury of every faction, and each honest report would look false | The limits, and a look at the whole column | Nothing |
| [1104] | Every assumption has a name | *Assume silently*: a reader could not say which verdict falls with it | The list of premises | Nothing |
| [1105] | The file before and the file after each end, with some slack around the stated time | *The nearest file*: up to a day of trades would be missing or too much.<br/>*The stated time as exact*: a sale two minutes earlier would make an honest claim look false.<br/>*A page of the next minute refutes*: money moves in a minute.<br/>*A name is a person*: names change hands.<br/>*A battle happened when it ended*: the ship was lost before midnight.<br/>*A file has only the time that stands on it*: who is in it says more | Files on each side, and how wrong their time can be | Close when the file is built |
| [1106] | Split each amount at the limits the files give | *One verdict for the whole amount*: 55 cr with 41 proven would count as nothing checked.<br/>*Print only what is verified*: nobody sees what could never be checked.<br/>*Look only for sales that were left out*: whoever leaves out a price shows no loss | The limits of each claim | Nothing |
| [1107] | One seal for the whole journal, samples drawn later | *Publish the journal*: it shows every route.<br/>*The issuer picks the sample*: it would pick the good ones.<br/>*A fixed share of all entries*: too few of a short journal, too many of a long one.<br/>*Draw from all entries each time*: old ones hide the new.<br/>*Draw entries only*: one large lie hides among a thousand small sales.<br/>*A unit may stay closed*: it could be `cr` a second time.<br/>*Entries and totals hold equally many amounts*: that does not make them the same amounts.<br/>*Look only at the entries*: a goal could be written after the work and dated before it | A hash tree with sums | Optional |
| [1108] | Compare by the game's own ids, corrections included | *Compare totals*: two errors can cancel.<br/>*Show each other the books*: costs would leak.<br/>*Count a hidden field as agreed*: the one that differs would be the hidden one.<br/>*Any list will do*: it could be written for this one reader | Fill, shipment and loan ids | One message |

</details>

## Refused

A rule is work for everybody. These would be work without a better decision.

| Asked for | Hole | Why there is no rule | Do this |
|---|---|---|---|
| Deferred tax | N01 | Rates, weeks and loss rules change too fast for a second tax account | Name old losses in the notes ([311]) |
| Goodwill, brand, reputation as assets | N02 | No cost anyone can check, no owner, no price | Show standing as a result in its own unit |
| Goods and ships at market value | N03 | A quote would create profit | Print the quote beside the cost ([400]) |
| Tokens and dollars turned into credits | N04 | Any rate is invented | Print cost per result in each unit ([103]) |
| Scouting data and discoveries as assets | N05 | They can be copied and are old within a day | Results in their own unit. Revenue when sold ([301]) |
| Interest on interest-free loans | N06 | A cost nobody pays | Say that the loan is free ([310]) |
| Expected losses on open promises as debts | N07 | The plan already pays for them | List the worst case ([316]) |
| A price for unpaid pilot time | N08 | Nobody was paid | Print hours beside credits ([108]) |
| Skipping small entries | N09 | Small gaps add up, and a program does not tire | Fold small rows into one ([608]) |
| A probability for raids | N10 | Nobody has the data. The amount alone changes the decision | [507] |
| Following one sale's cash into one purchase | N11 | Cash has no name. Any link would be a story | Follow goods and purposes ([607]) |
| Profit on internal prices | N12 | It comes from nobody outside | Compare with an independent price ([403]) |
| An own rule per kind of mission, wreck or drone | N13 | General rules settle all of them | [Event finder](../STANDARD.md#annex-a--event-finder) |
| A doubt for every cheap purchase | N14 | An ask on an exchange is open to everybody. Most sellers there have no name, so nearly every margin would be open | A known friend's favor is tested ([607] (10)). Every deal is printed ([317] (5)) |
| A ban on goals that count effort | N15 | Seven days of watch are what a guard delivers. Nobody can say where effort ends and a result begins | Hours and credits stand beside every goal ([607]), and so does what was reached before ([1001] (9)). Beside a watch stands what was lost there ([607] (13)) |
| What the hours could have brought elsewhere, in every report | N16 | Nobody can check it | Set the least that an hour should bring. The list of leaks holds each purpose against it ([607]) |
| A doubt in every verdict for each cost without a purpose | N17 | One forgotten rent would open 300 verdicts that have nothing to do with it | What the pilots of a purpose spent, and what became of its goods, is tested ([805]). The rest stands in the list of leaks ([607] (11)) |
| A result for each ship and each route | N18 | A trip needs a ship, a pilot and goods. How much each of them earned would be invented | Name a purpose for each route or kind of ship that you want to judge ([1001]) |
| Where else the goods that we sold would have brought more | N19 | The way, its time and its risk are guesses, and a full hold moves the price there | Judge the trips that were made ([607]). [402] shows what the change of a place brought |
| The best product for a slot, the best cargo for a hold | N20 | One plan can be tested. Nobody can test all of them | Write both plans down and compare what they leave ([503], [505] (4)) |
| One party for all pilots of an outside organization when goods come back | N21 | A shop that buys from some of its pilots and sells to others would have sold nothing | One line with both sums ([317] (9)). What came back too dear is tested ([306]) |

## What would change our mind

Some choices are judgment. This evidence would move them.

| Choice | Rule | It should change if |
|---|---|---|
| 7 days for open items, up to 30 with a reason. 30 days for a far date | [318], [607] | Real books show that many jobs finish later, that most losses hide for less, or that long loans are usual and paid |
| One day for counts and prices | [206] | Prices in quiet markets stay the same for a week, or in busy ones for an hour |
| 1 % of opening net assets | [805] | Verdicts often turn on smaller sums |
| Three pairs of buyer and seller | [403] | One operator is found behind three traders |
| Half of the asks, below which a bid is no price | [403] | Goods are often sold near such bids. On 21 December 2026 that was so for 43 of 279 goods and places. A quarter, a third, two thirds and three quarters were wrong more often |
| Sharing by units when nothing has a price | [403.1] | The volume of every good is public, or a price can be found for most |
| A quarter of the hours for "idle" | [607] | Good fleets wait more than that on purpose |
| Three periods and a tenth for "repeats" | [602] | Groups with weekly and monthly cycles, or ones that grow tenfold, get the wrong label |
| The premise that a counter counts all of its kind | [1104] | Counters and known books differ. Then the limit is wrong, not the books |

[101]: ../STANDARD.md#101--boundary
[102]: ../STANDARD.md#102--rights
[103]: ../STANDARD.md#103--units
[104]: ../STANDARD.md#104--elements
[105]: ../STANDARD.md#105--source-of-funds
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
[604]: ../STANDARD.md#604--changes-in-net-assets
[605]: ../STANDARD.md#605--replacement-and-growth
[606]: ../STANDARD.md#606--notes-and-exceptions
[607]: ../STANDARD.md#607--destinations-and-outcomes
[608]: ../STANDARD.md#608--what-may-be-withheld
[609]: ../STANDARD.md#609--one-page-for-one-pilot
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
[1100]: ../STANDARD.md#1100--verification
[1101]: ../STANDARD.md#1101--claims
[1102]: ../STANDARD.md#1102--four-verdicts
[1103]: ../STANDARD.md#1103--from-files-to-a-verdict
[1104]: ../STANDARD.md#1104--premises-have-names
[1105]: ../STANDARD.md#1105--the-edges-of-a-period
[1106]: ../STANDARD.md#1106--coverage
[1107]: ../STANDARD.md#1107--seal-and-samples
[1108]: ../STANDARD.md#1108--two-parties-compare-their-books
