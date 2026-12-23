globalThis.G ??= {}
G.rules = {
 "101": {
  "title": "One set of books covers all that works for the faction with its credits or its ships",
  "at": "100--the-record",
  "html": "<p>Allies, customers and the private purse of a member are outside</p><p><b>At Lantern:</b> <code>pilot-1</code> flies for Lantern: inside. Vega: outside</p>"
 },
 "102": {
  "title": "Say of each thing who owns it, who holds it and who owes what to whom",
  "at": "100--the-record",
  "html": "<p>One line for each link. Cargo that a mission lends you is never your stock</p><p><b>At Lantern:</b> A mission lends a crate of Vega, and <code>pilot-1</code> flies it. Vega owns it, Lantern owes it to Vega, <code>pilot-1</code> owes it to Lantern</p>"
 },
 "103": {
  "title": "Every amount moves from one account to another",
  "at": "100--the-record",
  "html": "<p>Credits, goods, hours and tokens each balance alone and are never added up</p>"
 },
 "105": {
  "title": "Every receipt says what it was for",
  "at": "100--the-record",
  "html": "<div class=\"grid\"><table><thead><tr><th scope=\"col\">Credits from</th><th scope=\"col\">Are</th><th scope=\"col\">They repeat</th></tr></thead><tbody><tr><th scope=\"row\">Buyers of goods</th><td>Sales</td><td>Yes</td></tr><tr><th scope=\"row\">Missions, freight, fares, repairs, rent</th><td>Services</td><td>Yes</td></tr><tr><th scope=\"row\">Interest on what you lent</th><td>Income of its own line</td><td>Yes</td></tr><tr><th scope=\"row\">Gifts and public support</th><td>Support</td><td>No</td></tr><tr><th scope=\"row\">Starter credits, a reward that a pilot gets only once</th><td>Grants</td><td>No</td></tr><tr><th scope=\"row\">Insurance, damages</th><td>Recoveries</td><td>No</td></tr><tr><th scope=\"row\">A ship sold for more than it cost</th><td>Gains</td><td>No</td></tr><tr><th scope=\"row\">Members and owners who pay in</th><td>Contributions, not revenue</td><td></td></tr><tr><th scope=\"row\">Lenders</th><td>Borrowed, not earned</td><td></td></tr><tr><th scope=\"row\">Your own purse</th><td>A move, nothing else</td><td></td></tr><tr><th scope=\"row\">Nobody knows whom</th><td>Unexplained</td><td></td></tr></tbody></table></div>"
 },
 "201": {
  "title": "Every entry names its receipt, and one event is booked once",
  "at": "200--evidence-and-time",
  "html": "<p>Asking proves nothing. A command without an answer keeps its amount set aside as <code>unresolved</code>, until a record or a count settles it</p><p><b>For example:</b> 40 cr for 20 ore, and the connection breaks: no ore, no loss, 40 set aside</p>"
 },
 "202": {
  "title": "An event counts in the period in which it happened",
  "at": "200--evidence-and-time",
  "html": "<p>A report says until when it let records in. What enters the books later waits for the next one. If only an interval is known, its end counts</p><p><b>For example:</b> A sale of day 7 that is booked on day 9 is a sale of day 7</p>"
 },
 "203": {
  "title": "What nobody can explain gets its own line, found and missing apart, until a record explains it",
  "at": "200--evidence-and-time",
  "html": "<p>The entry that explains it has the time of the movement and is only written later. Age runs from the movement, else from the count that found it. A record that fits better opens a match again. What stays missing becomes shrinkage on the day you give up</p><p><b>For example:</b> On day 5 a count finds 62 cr too much. On day 6 a sale of day 2 turns up: it is a sale of day 2, and the line closes</p>"
 },
 "204": {
  "title": "Never change an entry. Add a correction that names it",
  "at": "200--evidence-and-time",
  "html": "<p>A report that was issued stays as it was</p><p><b>For example:</b> A fee was 2.00 and not 3.00: 1.00 goes back</p>"
 },
 "302": {
  "title": "An order only sets credits or goods aside. What is filled is bought or sold",
  "at": "300--what-things-cost",
  "html": "<p>Credits paid ahead are a debt until you deliver</p><p><b>At Lantern:</b> An order for 100 ore sets 200 aside. 60 come: 120 of ore. You cancel: 80 are free again</p>"
 },
 "303": {
  "title": "Like goods on one shelf share one average cost",
  "at": "300--what-things-cost",
  "html": "<p><b>At Lantern:</b> 200 ore mined at 1.00 and 200 bought at 2.00: any 100 of them cost 150</p>"
 },
 "304": {
  "title": "All the goods of one trip share its cost",
  "at": "300--what-things-cost",
  "html": "<p>By what they bring, else by units. A trip that lands nothing is a cost of its job</p><p><b>At Lantern:</b> 20 cr of fuel for 20 ore: 1.00 each</p>"
 },
 "305": {
  "title": "What goes into a job comes out as the cost of its product",
  "at": "300--what-things-cost",
  "html": "<p>Waste that the recipe always makes belongs to it, more than that is a loss. A by-product takes its share by what it brings</p><p><b>At Lantern:</b> 200 ore and a fee of 100: 100 plates at 3.00</p>"
 },
 "306": {
  "title": "Stock keeps its cost, whatever the market says",
  "at": "300--what-things-cost",
  "html": "<p>Fuel is stock until it burns, then it belongs to the trip. If goods are worth less for good, write them down: a dated decision, never taken back. A price that recovers shows at the sale</p><p><b>At Lantern:</b> Ore asks rise to 2.40: nothing is earned. The ore still costs 1.00</p>"
 },
 "307": {
  "title": "A ship, module or station keeps its cost until it is sold, lost or written down. Nothing wears",
  "at": "300--what-things-cost",
  "html": "<p>Repairs are costs of the period. A module moves from stock to the ship at its cost, and back</p><p><b>At Lantern:</b> A hauler of 700 stands at 700 after a year</p>"
 },
 "308": {
  "title": "Goods on the way are yours until the deal says otherwise",
  "at": "300--what-things-cost",
  "html": "<p>And the trip joins their cost. Lost on the way: the owner books the loss, the carrier a debt for what was agreed</p><p><b>At Lantern:</b> 100 plates of 300 cr and 200 of fuel: 5.00 each at Aurora</p>"
 },
 "309": {
  "title": "A loss counts in full on the day, with its cause. Help gets its own line",
  "at": "300--what-things-cost",
  "html": "<p>When it is paid. Lost goods that come back cost the trip that brings them</p><p><b>At Lantern:</b> A hauler of 700 with 10 plates is shot down: a loss of 730. Insurance pays 500: recoveries 500</p>"
 },
 "310": {
  "title": "What must go back is not earned, what you lent is not spent",
  "at": "300--what-things-cost",
  "html": "<p>Until it is clear that it will not return. Only interest is income or cost. Deposits are debts</p><p><b>At Lantern:</b> You borrow 700 and pay back 735: a cost of 35</p>"
 },
 "311": {
  "title": "Tax belongs to the period that caused it",
  "at": "300--what-things-cost",
  "html": "<p>On a line of its own. Tax on what you buy is part of its price</p><p><b>At Lantern:</b> 12 for week 1, paid in week 2, is a cost of week 1</p>"
 },
 "312": {
  "title": "What owners and members put in is a contribution, never revenue. What others give is support, and does not repeat",
  "at": "300--what-things-cost",
  "html": "<p>What you give away leaves at its cost</p><p><b>At Lantern:</b> 100 from <code>pilot-1</code>: a contribution. 100 from Kestrel: support</p>"
 },
 "317": {
  "title": "What moves between your own purses, shelves and ships earns nothing",
  "at": "300--what-things-cost",
  "html": "<p>Sales to allies are real sales, and a note says how much they bring</p><p><b>At Lantern:</b> <code>pilot-2</code> hands 10 plates to <code>pilot-1</code>: no sale</p>"
 },
 "318": {
  "title": "What stands still is listed, with its age and its worth, until it moves or you give it up",
  "at": "what-is-idle--stuck",
  "html": "<div class=\"grid\"><table><thead><tr><th scope=\"col\">On the list</th><th scope=\"col\">From</th><th scope=\"col\">Costs you</th></tr></thead><tbody><tr><th scope=\"row\">Ships without a job</th><td>At once</td><td>Their usual: a hauler that waits 8 hours, 60 cr</td></tr><tr><th scope=\"row\">Commands without an answer</th><td>At once</td><td>What is set aside for them</td></tr><tr><th scope=\"row\">Credits in orders that do not fill</th><td>After a day</td><td>Those credits, for as long</td></tr><tr><th scope=\"row\">Jobs that do not end</th><td>After twice their usual time, or a week</td><td>What is in them</td></tr><tr><th scope=\"row\">Goods that nobody uses and somebody buys</th><td>After a week</td><td>What they would bring</td></tr><tr><th scope=\"row\">Claims</th><td>On their date</td><td>The claim</td></tr></tbody></table></div><p><b>Do:</b> Take the largest first.</p>"
 },
 "401": {
  "title": "Nothing serves two uses at a time: no credit, good, ship or bid",
  "at": "what-should-i-do-next--levers",
  "html": "<p>Both levers need the same 100 plates of Vega's bid, so a plan takes one. If several places want one bid, the order of the plan decides, else they share it by quantity.</p><p><b>Do:</b> Start at the top, as far as ships and credits go. The reserve may lend what the next sale brings back.</p>"
 },
 "402": {
  "title": "A difference splits into quantity first, then place, then price",
  "at": "running-a-faction-by-it",
  "html": "<p>The plan for week 2 was 200 plates at 12.00. If only 180 had been sold, at 11.50:</p><div class=\"grid\"><table><thead><tr><th scope=\"col\">Sell plates</th><th scope=\"col\">Plan</th><th scope=\"col\">Actual</th><th scope=\"col\">Difference</th><th scope=\"col\">From quantity</th><th scope=\"col\">From price</th></tr></thead><tbody><tr><th scope=\"row\">Received, cr</th><td>2,400</td><td>2,070</td><td>−330</td><td>−20 × 12.00 = −240</td><td>180 × −0.50 = −90</td></tr></tbody></table></div>"
 },
 "403": {
  "title": "Goods stand in the books at their cost. Beside it stand estimates, each with its source and never in profit",
  "at": "what-lies-where-and-what-is-it-worth--stock",
  "html": "<div class=\"grid\"><table><thead><tr><th scope=\"col\">Word</th><th scope=\"col\">Answers</th><th scope=\"col\">Is</th></tr></thead><tbody><tr><th scope=\"row\"><code>gets</code></th><td>What does it take to have these units here again?</td><td>The cheapest chain of open offers and own ways, in credits. Units that nobody can give are <code>short</code></td></tr><tr><th scope=\"row\"><code>brings</code></th><td>What would outsiders pay here, to be careful?</td><td>Open bids, the highest first, each as far as it reaches. Then what outsiders really paid, less 20%, for as many units as they took. The rest at <code>gets</code>, but no higher than the step before</td></tr><tr><th scope=\"row\"><code>usual</code></th><td>What is an hour of this ship worth?</td><td>What ships of its kind made per hour at work, all jobs together (405)</td></tr><tr><th scope=\"row\"><code>full</code></th><td>What does it take, if ship hours count too?</td><td>Like <code>gets</code>, plus the usual for each ship hour, or 0 if that kind of ship loses credits</td></tr></tbody></table></div><div class=\"grid\"><table><thead><tr><th scope=\"col\">Week 1, each</th><th scope=\"col\">Ore at Foundry</th><th scope=\"col\">Plate at Foundry</th><th scope=\"col\">Plate at Aurora</th></tr></thead><tbody><tr><th scope=\"row\"><code>gets</code></th><td>1.00, mined</td><td>3.00, made</td><td>5.00, made and carried</td></tr><tr><th scope=\"row\"><code>brings</code></th><td>80% of 2.00 = 1.60</td><td>80% of 7.00 = 5.60</td><td>12.00, Vega's bid</td></tr><tr><th scope=\"row\"><code>full</code></th><td>2.00, bought</td><td>5.00</td><td>10.00</td></tr></tbody></table></div><p>Mined ore takes 1.00 in fuel, and with its ship hours 2.50. So buy it at 2.00 while your ships have better work. A price that nobody knows stays empty, and what depends on it is <code>unknown</code>.</p><p><b>Do:</b> The page says for how many days each shelf lasts, and since when nothing moved. Order what runs out before the next trip. Sell what nobody uses and somebody buys.</p>"
 },
 "404": {
  "title": "A bid above full is a better use of a ship than the average one. A ship without work takes any bid above gets",
  "at": "what-should-i-do-next--levers",
  "html": "<p>Vega pays 12.00 for plates that take 10.00 with ship hours.</p>"
 },
 "405": {
  "title": "A job earns what it received, less what it cost and lost. Goods it hands to another job are priced beside the books, at what the taker would have paid outside",
  "at": "which-jobs-earn--jobs",
  "html": "<p>Without such a price they count at what they bring, else at cost, and the page says which. What the taker still has counts at cost. One job gains what the other pays, so the sum stays the faction's result.</p><div class=\"grid\"><table><thead><tr><th scope=\"col\">Week 1</th><th scope=\"col\">In the books</th><th scope=\"col\">Handed over</th><th scope=\"col\">Together</th><th scope=\"col\">Ship hours</th><th scope=\"col\">Per hour</th><th scope=\"col\">Above usual</th></tr></thead><tbody><tr><th scope=\"row\">Bring ore</th><td>0</td><td>+200</td><td>200</td><td>40</td><td>5.00</td><td>−100</td></tr><tr><th scope=\"row\">Make plates</th><td>0</td><td>+100</td><td>100</td><td></td><td></td><td></td></tr><tr><th scope=\"row\">Sell plates</th><td>700</td><td>−300</td><td>400</td><td>40</td><td>10.00</td><td>+100</td></tr><tr><th scope=\"row\"><b>Lantern</b></th><td><b>700</b></td><td><b>0</b></td><td><b>700</b></td><td><b>80</b></td><td></td><td><b>0</b></td></tr></tbody></table></div><p>In the books only the last job earns, because only it meets a buyer. With ore at 2.00 and plates at 6.00 you see who did the work.</p><p><b>Usual</b> is what a kind of ship made per hour at work in the period, all jobs together: (200 + 400) ÷ 80 = 7.50. A reward that comes only once stays out. Above usual is the result less usual × hours.</p><p>Bringing ore makes 200 and still costs you 100, because 40 usual hours make 300.</p><div class=\"grid\"><table><thead><tr><th scope=\"col\">The page says</th><th scope=\"col\">When</th><th scope=\"col\">Do</th></tr></thead><tbody><tr><th scope=\"row\"><code>earns</code></th><td>More came of it than went into it</td><td>Above usual: more of it, as long as somebody buys. Below usual: send its ships elsewhere</td></tr><tr><th scope=\"row\"><code>serves</code></th><td>It is there for a goal, such as a guard</td><td>Look at the goal, and at what each unit of it cost (1006)</td></tr><tr><th scope=\"row\"><code>costs</code></th><td>More went into it than came of it</td><td>Look at its trips, one by one. Change it or stop it</td></tr><tr><th scope=\"row\"><code>unfinished</code></th><td>It runs, and nothing has come of it yet</td><td>Wait until its date</td></tr></tbody></table></div>"
 },
 "406": {
  "title": "Crafting adds what the product brings, less what its parts would have brought, less the fees",
  "at": "do-we-craft-at-a-loss--crafts",
  "html": "<div class=\"grid\"><table><thead><tr><th scope=\"col\">100 plates</th><th scope=\"col\">Week 1</th><th scope=\"col\">If ore brought 2.40</th></tr></thead><tbody><tr><th scope=\"row\">The plates bring, at 5.60</th><td>560</td><td>560</td></tr><tr><th scope=\"row\">Their 200 ore would have brought</th><td>−320</td><td>−480</td></tr><tr><th scope=\"row\">Fee of the smelter</th><td>−100</td><td>−100</td></tr><tr><th scope=\"row\"><b>Crafting adds</b></th><td><b>+140</b></td><td><b>−20</b></td></tr></tbody></table></div><p><code>saves</code> answers make or buy: 100 plates cost 600 to buy and 300 to make.</p><p><b>Do:</b> Below zero, sell the parts. Above zero, make as many as buyers take. For your own use, look at <code>saves</code>. Profit comes with the sale, not at making (301).</p>"
 },
 "407": {
  "title": "A lever says what it adds, what it needs once and what ends it",
  "at": "what-should-i-do-next--levers",
  "html": "<div class=\"grid\"><table><thead><tr><th scope=\"col\">Lever</th><th scope=\"col\">You</th><th scope=\"col\">It adds</th></tr></thead><tbody><tr><th scope=\"row\"><code>open</code></th><td>Serve a buyer whom nobody serves yet</td><td>(bid − <code>gets</code>) × units, each turn, or once if that fills the bid for good</td></tr><tr><th scope=\"row\"><code>move</code></th><td>Send ships from the job furthest below usual to an opening</td><td>The opening less what the old job loses, each turn</td></tr><tr><th scope=\"row\"><code>stop</code></th><td>End a job or a recipe that costs more than it brings</td><td>Only what really vanishes with it, each turn</td></tr><tr><th scope=\"row\"><code>make</code>, <code>buy</code></th><td>Make what you buy, or buy what you make</td><td>The difference of the two prices × units, each turn</td></tr><tr><th scope=\"row\"><code>sell</code></th><td>Sell stock that nobody uses</td><td>What it brings, once</td></tr><tr><th scope=\"row\"><code>collect</code></th><td>Ask for a claim that is late</td><td>The claim, once</td></tr><tr><th scope=\"row\"><code>free</code></th><td>Cancel an order that does not fill</td><td>Its credits, once</td></tr></tbody></table></div><p>After week 1 Vega still wants 100 plates a week:</p><div class=\"grid\"><table><thead><tr><th scope=\"col\">Lever</th><th scope=\"col\">Adds a week</th><th scope=\"col\">Needs once</th><th scope=\"col\">Ends</th></tr></thead><tbody><tr><th scope=\"row\"><code>open</code>: the new hauler carries plates from bought ore</th><td>(12.00 − 7.00) × 100 = +500</td><td>Ore 400 + fee 100 + fuel 200 = 700, until the plates are sold</td><td>When Vega has 200 a week</td></tr><tr><th scope=\"row\"><code>move</code>: the hauler that mines carries them instead</th><td>500 − 200 = +300</td><td>The same 700, and 200 for ore that nobody mines now</td><td>The same</td></tr></tbody></table></div><p>Here <code>gets</code> is 7.00, not 5.00: the hauler that mines is full, so their ore is bought.</p>"
 },
 "502": {
  "title": "Left over is what you may take out and still do the same again",
  "at": "does-it-grow-by-itself--wheel",
  "html": "<p>It is received for finished work − paid for running it ± stock above or below the start − what it takes to replace ships and stations that were lost. What does not repeat stands apart.</p>"
 },
 "503": {
  "title": "Stock counts at gets: what it takes to have those units again",
  "at": "does-it-grow-by-itself--wheel",
  "html": "<p>Units that nobody can give before the next turn count at what they brought, so selling old stock adds nothing.</p><p>That is why a profit is not enough. A small station receives 52 cr and uses 4 water that had cost 10.00 each. Its books show a profit of 52 − 40 = 12:</p><div class=\"grid\"><table><thead><tr><th scope=\"col\">Water now takes</th><th scope=\"col\">Left over</th><th scope=\"col\">The station</th></tr></thead><tbody><tr><th scope=\"row\">10.00</th><td>52 − 40 = 12</td><td>can spare 12</td></tr><tr><th scope=\"row\">14.00</th><td>52 − 56 = −4</td><td><code>runs down</code>, with a profit</td></tr></tbody></table></div>"
 },
 "504": {
  "title": "Left over + outside money + what does not repeat = put in + paid out + kept",
  "at": "does-it-grow-by-itself--wheel",
  "html": "<p>This is exact in every turn. Put in is what you have more: ships, stations, stock. What only replaces a loss is no part of it. Kept is the change of your credits, with what others owe you, less what you owe and what your shelves lack.</p><p>Your own part of what was put in is the smaller of put in and left over. What earlier turns kept may pay the rest. If a loan, a gift or savings from before the first turn paid it, you were pushed.</p>"
 },
 "505": {
  "title": "More than the turn before = more ship hours at the old pace + better or worse use of them + other prices",
  "at": "does-it-grow-by-itself--wheel",
  "html": "<p>This is exact too.</p><div class=\"grid\"><table><thead><tr><th scope=\"col\">cr</th><th scope=\"col\">Week 1</th><th scope=\"col\">Week 2</th><th scope=\"col\">Week 3</th><th scope=\"col\">Week 4</th></tr></thead><tbody><tr><th scope=\"row\">Haulers that mine, that carry</th><td>1, 1</td><td>1, 2</td><td>2, 2</td><td>2, 2</td></tr><tr><th scope=\"row\">Received</th><td>1,200</td><td>2,400</td><td>2,400</td><td>2,400</td></tr><tr><th scope=\"row\">Fuel, smelter, bought ore</th><td>−500</td><td>−1,200</td><td>−1,000</td><td>−1,000</td></tr><tr><th scope=\"row\"><b>Left over</b></th><td><b>700</b></td><td><b>1,200</b></td><td><b>1,400</b></td><td><b>1,400</b></td></tr><tr><th scope=\"row\">Put into a hauler</th><td>700</td><td>700</td><td>0</td><td>0</td></tr><tr><th scope=\"row\">Kept</th><td>0</td><td>500</td><td>1,400</td><td>1,400</td></tr><tr><th scope=\"row\">More than the turn before</th><td></td><td>+500</td><td>+200</td><td>0</td></tr><tr><th scope=\"row\">of it more ship hours, at the old pace</th><td></td><td>+350</td><td>+400</td><td>0</td></tr><tr><th scope=\"row\">of it better or worse use</th><td></td><td>+150</td><td>−200</td><td>0</td></tr><tr><th scope=\"row\">What holds it back</th><td><code>ships</code></td><td><code>goods</code></td><td><code>buyers</code></td><td><code>buyers</code></td></tr><tr><th scope=\"row\"><b>Verdict</b></th><td><code>unknown</code></td><td><code>turns</code></td><td><code>turns</code></td><td><code>stands</code></td></tr></tbody></table></div><p>The first new hauler paid for itself in 700 ÷ 500 = 1.4 turns, the second in 700 ÷ 200 = 3.5. This <b>payback</b> is observed at the old prices, never promised. The page lists each addition: since when, its hours, and what the turns had more since then.</p><div class=\"grid\"><table><thead><tr><th scope=\"col\">Verdict</th><th scope=\"col\">When, the first that fits</th><th scope=\"col\">Do</th></tr></thead><tbody><tr><th scope=\"row\"><code>unknown</code></th><td>The books are <code>unsure</code>, a price is missing, or there is no turn before</td><td>Answer <code>ask</code></td></tr><tr><th scope=\"row\"><code>runs down</code></th><td>Nothing is left over. The next turn needs savings or old stock</td><td>End what costs more than it brings</td></tr><tr><th scope=\"row\"><code>slows</code></th><td>Less is left over than the turn before</td><td>Look at worse use, at leaks and at prices</td></tr><tr><th scope=\"row\"><code>stands</code></th><td>No difference that matters to you</td><td>Remove what holds it back</td></tr><tr><th scope=\"row\"><code>lifted</code></th><td>More is left over, but only through other prices, a loss that did not come again or a service you stopped. Or what you added stands idle</td><td>Keep the credits, buy no ships on it</td></tr><tr><th scope=\"row\"><code>pushed</code></th><td>More at the old prices too, but others or old savings paid for what was put in, and it has not earned that back yet (504)</td><td>Let it earn its price before you add more</td></tr><tr><th scope=\"row\"><code>turns</code></th><td>More at the old prices, and what was put in came from what was left over</td><td>Put what is left over where <code>levers</code> points</td></tr></tbody></table></div>"
 },
 "506": {
  "title": "What holds the wheel back is what is missing first for one more: ships, goods, buyers, credits or places",
  "at": "does-it-grow-by-itself--wheel",
  "html": "<div class=\"grid\"><table><thead><tr><th scope=\"col\">Missing</th><th scope=\"col\">At Lantern</th><th scope=\"col\">So</th></tr></thead><tbody><tr><th scope=\"row\">Ships</th><td>Week 1: Vega wants 100 plates more, and nobody carries them</td><td>Move a ship, or buy one</td></tr><tr><th scope=\"row\">Goods</th><td>Week 2: half of the ore is bought</td><td>Get them yourself, or cheaper</td></tr><tr><th scope=\"row\">Buyers</th><td>Week 3: Vega has all it wants</td><td>Find another buyer or another product. No ship adds anything</td></tr><tr><th scope=\"row\">Credits</th><td></td><td>Free them, or keep more of what is left over</td></tr><tr><th scope=\"row\">Places</th><td></td><td>Rent or build a berth, a shelf, a machine</td></tr></tbody></table></div><p>Lantern saves for a second smelter, which costs 4,000 today. It has 3,900 − 2,000 = 1,900 after week 3. Without a new buyer the smelter would add nothing.</p>"
 },
 "601": {
  "title": "Position",
  "at": "the-formal-statement",
  "html": "<p><b>Assets, liabilities and equity at one moment, each in full.</b> Goods of others and gaps have lines of their own</p><div class=\"grid\"><table><thead><tr><th scope=\"col\">Position, cr</th><th scope=\"col\">Start</th><th scope=\"col\">End</th></tr></thead><tbody><tr><th scope=\"row\">Credits</th><td>2,000</td><td>2,000</td></tr><tr><th scope=\"row\">Haulers</th><td>1,400</td><td>2,100</td></tr><tr><th scope=\"row\">Smelter</th><td>2,000</td><td>2,000</td></tr><tr><th scope=\"row\"><b>Assets</b></th><td><b>5,400</b></td><td><b>6,100</b></td></tr><tr><th scope=\"row\">Liabilities</th><td>0</td><td>0</td></tr><tr><th scope=\"row\">Unexplained: found, missing</th><td>0, 0</td><td>0, 0</td></tr><tr><th scope=\"row\"><b>Equity</b></th><td><b>5,400</b></td><td><b>6,100</b></td></tr></tbody></table></div><div class=\"grid\"><table><thead><tr><th scope=\"col\">Performance, cr</th><th scope=\"col\">Week 1</th></tr></thead><tbody><tr><th scope=\"row\">Revenue</th><td>1,200</td></tr><tr><th scope=\"row\">Cost of sales</th><td>−500</td></tr><tr><th scope=\"row\">Losses</th><td>0</td></tr><tr><th scope=\"row\"><b>Net income</b></th><td><b>700</b></td></tr><tr><th scope=\"row\">Of it, what does not repeat</th><td>0</td></tr></tbody></table></div><div class=\"grid\"><table><thead><tr><th scope=\"col\">Cash, cr</th><th scope=\"col\">Week 1</th></tr></thead><tbody><tr><th scope=\"row\">Received from buyers</th><td>1,200</td></tr><tr><th scope=\"row\">Paid for fuel and fees</th><td>−500</td></tr><tr><th scope=\"row\"><b>From running it</b></th><td><b>700</b></td></tr><tr><th scope=\"row\">Ships and stations</th><td>−700</td></tr><tr><th scope=\"row\">Owners and lenders</th><td>0</td></tr><tr><th scope=\"row\">Unexplained: in, out</th><td>0, 0</td></tr><tr><th scope=\"row\"><b>Change of the purse</b></th><td><b>0</b></td></tr></tbody></table></div><div class=\"grid\"><table><thead><tr><th scope=\"col\">Goods, units</th><th scope=\"col\">Start</th><th scope=\"col\">In</th><th scope=\"col\">Out</th><th scope=\"col\">End</th></tr></thead><tbody><tr><th scope=\"row\">Fuel</th><td>0</td><td>80 bought</td><td>80 used</td><td>0</td></tr><tr><th scope=\"row\">Ore</th><td>0</td><td>200 mined</td><td>200 made into plates</td><td>0</td></tr><tr><th scope=\"row\">Plates</th><td>0</td><td>100 made</td><td>100 sold</td><td>0</td></tr></tbody></table></div><p>A lender looks at free credits, at what is left over and at debts by date. A partner looks at promises, stock and losses.</p>"
 },
 "602": {
  "title": "Performance",
  "at": "the-formal-statement",
  "html": "<p><b>Revenue, expenses and net income of the period.</b> Losses have a line of their own. What does not repeat stands apart</p>"
 },
 "603": {
  "title": "Cash",
  "at": "the-formal-statement",
  "html": "<p><b>Where credits came from and went: running it, ships and stations, owners and lenders, unexplained in and out</b></p>"
 },
 "604": {
  "title": "Equity",
  "at": "the-formal-statement",
  "html": "<p><b>Opening ± corrections + net income + contributions − distributions + found − missing = closing</b></p>"
 },
 "605": {
  "title": "The wheel",
  "at": "the-formal-statement",
  "html": "<p><b>Whether you can do it again, and more</b> (500)</p>"
 },
 "606": {
  "title": "Notes",
  "at": "the-formal-statement",
  "html": "<p><b>What the numbers do not say:</b> who is inside, what is estimated or unexplained, what does not repeat, promises and what is pledged for them, what came from allies or from one big buyer, corrections, and what came in too late</p>"
 },
 "701": {
  "title": "A merchant",
  "at": "700--special-activities",
  "html": "<p>Credits in open orders, and how deep the bids are after freight</p>"
 },
 "702": {
  "title": "A producer or station",
  "at": "700--special-activities",
  "html": "<p>Service delivered against its target. Upkeep behind: missing units of each part, and ticks late</p>"
 },
 "703": {
  "title": "A carrier",
  "at": "700--special-activities",
  "html": "<p>Goods of others on board, fines agreed, room not used</p>"
 },
 "704": {
  "title": "Part of a venture",
  "at": "700--special-activities",
  "html": "<p>Your share of its goods and debts, or your stake. Never both</p>"
 },
 "705": {
  "title": "A lender",
  "at": "700--special-activities",
  "html": "<p>Loans by age, what stands behind them, and whether you could pay all deposits today</p>"
 },
 "706": {
  "title": "An insurer",
  "at": "700--special-activities",
  "html": "<p>Premiums for days to come, claims not yet paid, and what one raid could cost at once</p>"
 },
 "707": {
  "title": "A guard or an army",
  "at": "700--special-activities",
  "html": "<p>Ships ready against the target, losses, time to replace. A loss you prevented is an estimate, never income</p>"
 },
 "708": {
  "title": "A fleet of agents",
  "at": "700--special-activities",
  "html": "<p>Hours without a job, tokens and what they brought</p>"
 },
 "801": {
  "title": "A gap never stops a close. A sum that does not hold always does",
  "at": "800--closing",
  "html": "<p>Assets = liabilities + equity. Opening + in − out = closing, for credits and for each good. Parts = their total</p>"
 },
 "802": {
  "title": "A report describes. The officer of the job decides",
  "at": "800--closing",
  "html": "<p>(1001)</p><p>No budget, target or price makes a sale, and no report permits one</p>"
 },
 "803": {
  "title": "A rule changes in public, from the next period on, with a worked case",
  "at": "800--closing",
  "html": "<p>Old reports stay. Show what the change does to the opening</p><p>Where no rule fits, use the closest one and say so</p>"
 },
 "805": {
  "title": "Add up everything that nobody can explain, credits and goods, found and missing, and never set one against the other",
  "at": "can-i-rely-on-it--trust",
  "html": "<p>Goods count at the cost of their shelf. The share is these gaps ÷ all credits that came in or went out, the unexplained ones too. Up to 1% the books are <code>sound</code>. Above it they are <code>unsure</code>: the period closes all the same, and every result carries the mark. Gaps show only where somebody counts, so the page also says what was counted, and when.</p><p>Lantern has none. Beside its 1,200 received + 1,200 paid = 2,400 cr, gaps would count like this:</p><div class=\"grid\"><table><thead><tr><th scope=\"col\">Missing, found</th><th scope=\"col\">Gaps</th><th scope=\"col\">Share</th><th scope=\"col\">Books</th></tr></thead><tbody><tr><th scope=\"row\">12 cr, 8 cr</th><td>20</td><td>20 ÷ 2,420 = 0.83%</td><td><code>sound</code></td></tr><tr><th scope=\"row\">20 cr, 12 cr</th><td>32</td><td>32 ÷ 2,432 = 1.32%</td><td><code>unsure</code></td></tr></tbody></table></div><p><b>Do:</b> If the books are <code>unsure</code>, answer <code>ask</code> before you act on a small difference.</p>"
 },
 "901": {
  "title": "For every share and every loan publish who issued it, how many there are, what a holder may claim, when, and who comes first",
  "at": "annex-c--raising-capital",
  "html": "<p>A rank in the faction is no share</p><p>Say also how votes, new shares and repayment work</p>"
 },
 "902": {
  "title": "Credits raised are paid in or borrowed, never earned. A payout counts for those who hold on the record date",
  "at": "annex-c--raising-capital",
  "html": "<p>And is a debt from the day it is declared</p><p>Holders who trade with each other bring the faction nothing</p>"
 },
 "903": {
  "title": "Units at the start + issued − taken back = units at the end, by holder",
  "at": "annex-c--raising-capital",
  "html": "<p>Loans, interest and payouts the same: owed, paid, open, late</p><p>New credits never count as left over (504)</p>"
 },
 "904": {
  "title": "Say for each number who can check it. It is only as good as its weakest part",
  "at": "annex-c--raising-capital",
  "html": "<p>From the game's public data, agreed by both sides, or only said by you</p>"
 },
 "1001": {
  "title": "Every job has an aim, a goal, a limit and one officer, written down before it starts",
  "at": "running-a-faction-by-it",
  "html": "<p>The aim is to earn, make, move, build, defend, serve, explore or support. The order to the pilot names the job, so that every move can name it</p><p><b>At Lantern:</b> Sell plates: earn, 100 a week. Its officer is <code>pilot-5</code></p>"
 },
 "1004": {
  "title": "A plan stands beside the books, never in them",
  "at": "running-a-faction-by-it",
  "html": "<p>Any job may have one: for its result, receipts, costs, hours, units or goal</p>"
 },
 "1006": {
  "title": "Show the service beside its cost",
  "at": "running-a-faction-by-it",
  "html": "<p>A station that closes costs less and serves nobody</p><p><b>At Lantern:</b> Fuel sold against its target. If the target changes, show the old and the new one until the next close</p>"
 },
 "1102": {
  "title": "There are three answers: agrees, differs, cannot say",
  "at": "annex-d--for-outsiders",
  "html": "<p>What no public file shows is <code>cannot say</code>, never <code>agrees</code></p>"
 },
 "103.2": {
  "title": "To share an amount, round the running total to the nearest hundredth, halves up, in the order of the entry",
  "at": "100--the-record",
  "html": "<p>The parts always add up</p><p><b>At Lantern:</b> 10.00 for three trips: 3.33, 3.34, 3.33</p>"
 },
 "decide-once": {
  "title": "Decide once",
  "at": "decide-once",
  "html": "<div class=\"grid\"><table><thead><tr><th scope=\"col\">You set</th><th scope=\"col\">Lantern</th><th scope=\"col\">It means</th></tr></thead><tbody><tr><th scope=\"row\">The turn</th><td>A week</td><td>How often you close</td></tr><tr><th scope=\"row\">The reserve</th><td>2,000</td><td>What the purse holds when a turn starts: all that it pays before its first sale, and a loss you can bear</td></tr><tr><th scope=\"row\">What each shelf must hold</th><td>Nothing</td><td>It is filled before anything is saved for the target</td></tr><tr><th scope=\"row\">What matters</th><td>10</td><td>Smaller differences are noise</td></tr><tr><th scope=\"row\">The limit for gaps</th><td>1%</td><td>Above it the books are <code>unsure</code></td></tr><tr><th scope=\"row\">The haircut</th><td>20%</td><td>How careful <code>brings</code> is</td></tr><tr><th scope=\"row\">The target</th><td>A second smelter, 4,000</td><td>What you save for</td></tr></tbody></table></div><div class=\"grid\"><table><thead><tr><th scope=\"col\">Credits you give a pilot are</th><th scope=\"col\">When</th></tr></thead><tbody><tr><th scope=\"row\">A move, nothing else</th><td>They buy fuel or goods for the faction with them</td></tr><tr><th scope=\"row\">Pay, a cost of the job</th><td>They may keep them for work</td></tr><tr><th scope=\"row\">A distribution, no expense</th><td>They are a share of what was left over</td></tr></tbody></table></div>"
 }
}
