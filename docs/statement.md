# The statement

**`gaiap close` prints the assets, liabilities, revenue and expenses of a faction for one period.** It is for members, lenders and partners. Whoever decides what the ships do next reads the page of `gaiap report`. Both come from the same journal, so their numbers agree.

Run the commands in the top folder of this project. They close week 2 of the [four weeks of plates](../examples/plates/README.md).

```sh
gaiap book examples/plates/events.ndjson examples/plates/week-2.policy.json > lantern.ndjson
gaiap close lantern.ndjson examples/plates/week-1.policy.json > week-1.json
gaiap close lantern.ndjson examples/close/plates/policy.json --prior week-1.json > week-2.json
gaiap close --check week-2.json
```

A statement is one long line of JSON. `jq .trust week-2.json` shows one part of it.

| Option | Does |
|---|---|
| `--prior FILE` | Works the last statement out again from today's journal, and names each line that somebody changed in the file |
| `--rows N` | Shows the N heaviest rows of each list. The others share one last row, `merged`. 25 if you say nothing, `all` for all |
| `--refs N` | Names the N largest entries behind each row, 5 if you say nothing |
| `--at MS` | Writes down when it was issued |
| `--check FILE` | Adds a printed statement up again. It needs no journal |

## How the parts hold together

```mermaid
flowchart LR
  J["journal"] --> T["<b>trial</b><br/>every account:<br/>start + in − out = end"]
  T --> R["<b>resources</b><br/>all goods and ships,<br/>units and cost"]
  T --> C["<b>cash</b><br/>where credits came<br/>from and went"]
  T --> Q["<b>performance</b><br/>revenue − expenses<br/>= <b>result</b>, the net income"]
  T --> G["<b>counts</b><br/>is it there?"]
  Q -- "split" --> U["<b>purposes, places, parties</b><br/>who brought it in"]
  Q --> E["<b>equity</b><br/>start + net income<br/>+ contributions<br/>− distributions<br/>± gaps = end"]
  G -- "gaps" --> E
  G -- "gaps" --> S["<b>trust</b><br/>gaps ÷ credits moved<br/>= <b>status</b>"]
  R -- "goods and ships" --> P["<b>position</b><br/>assets = liabilities<br/>+ equity"]
  C -- "credits" --> P
  E --> P
```

Where two arrows meet, two ways of adding up must give the same number. [Checks](#what-must-hold) lists each such sum. One that does not hold makes the whole statement `unsure`.

## Week 2 of Lantern, from top to bottom

Three haulers and a smelter. One hauler brings ore, two carry plates to Vega. Some ore is bought. At the end of the week a fourth hauler is bought. This page counts in credits (cr), the file in hundredths: 2,500 cr is `"250000"`.

### Can I rely on it? · `status` `trust`

| Unexplained: found, missing | Received + paid | Share | Limit | Status |
|---:|---:|---:|---:|---|
| 0, 0 | 2,400 + 1,900 | 0.00% | 1.00% | `sound` |

Everything that nobody can explain is added up, found and missing, and never set against each other. Above the limit the status is `unsure`. The period closes all the same.

### What is there? · `position`

| cr | Start | In | Out | End |
|---|---:|---:|---:|---:|
| `cash` | 2,000 | 2,400 | 1,900 | 2,500 |
| `stock` | 0 | 2,400 | 2,400 | 0 |
| `work-in-progress` | 0 | 1,400 | 1,400 | 0 |
| `plant` | 4,100 | 700 | 0 | 4,800 |
| **Assets** | **6,100** | | | **7,300** |
| `opening` | 5,400 | 0 | 0 | 5,400 |
| `result` | 700 | 2,400 | 1,200 | 1,900 |
| **Liabilities 0 + equity** | **6,100** | | | **7,300** |

Everything stands at what it cost. Equity is what would be left if every debt were paid: 5,400 from the time when the books began, and 1,900 earned since.

### What did it earn? · `performance` `result`

| cr | Week 1 | Week 2 |
|---|---:|---:|
| `sales` | 1,200 | 2,400 |
| `cost-of-sales` | −500 | −1,200 |
| **`net`** | **700** | **1,200** |
| of it `once` | 0 | 0 |

The 200 plates took 600 of fuel, 400 of ore and 200 of fees. That cost stays with the goods until they are sold.

### Where did the credits go? · `cash` `liquidity`

| cr | In | Out | |
|---|---:|---:|---:|
| `sales` | 2,400 | 0 | |
| `stock`: fuel | 0 | 600 | |
| `stock`: ore | 0 | 400 | |
| `work-in-progress`: fees of the smelter | 0 | 200 | |
| **`operating`** | | | **1,200** |
| `plant`: the fourth hauler | 0 | 700 | |
| **`investing`** | | | **−700** |
| **More in the purse: 2,500 − 2,000** | | | **500** |

`lowest` says that only 800 were free on the third day. A plan that needs more would have failed.

### Why is it richer? · `equity`

| cr | |
|---|---:|
| `opening` | 6,100 |
| `result` | 1,200 |
| `closing` | 7,300 |

Credits that members pay in or take out, gaps and corrections of earlier weeks have lines of their own. Here they are zero.

### What became of the goods? · `resources`

| | Place | Start | In | Out | Moved | End | Cost, cr |
|---|---|---:|---|---|---:|---:|---:|
| fuel | foundry | 0 | 120 `bought` | 120 `used` | 0 | 0 | 0 |
| ore | in space | 0 | 200 `mined` | | −200 | 0 | 0 |
| ore | foundry | 0 | 200 `bought` | 400 `made-into` | 200 | 0 | 0 |
| plate | foundry | 0 | 200 `made` | | −200 | 0 | 0 |
| plate | aurora | 0 | | 200 `sold` | 200 | 0 | 0 |
| hauler | foundry | 3 | 1 `bought` | | 0 | 4 | 2,800 |
| smelter | foundry | 1 | | | 0 | 1 | 2,000 |

### Who brought it in? · `purposes` `places` `parties`

| cr | Revenue | Cost | Net |
|---|---:|---:|---:|
| plates | 2,400 | 1,200 | 1,200 |
| bring-ore, for plates | 0 | 0 | 0 |
| smelt, for plates | 0 | 0 | 0 |
| sell-plates, for plates | 2,400 | 1,200 | 1,200 |

In the books only the job that sells earns something. `gaiap report` shows what the other two are worth.

### Where did the hours go? · `hours`

| Ship | Pilot | Working | Owned | Not recorded |
|---|---|---:|---:|---:|
| hauler-1 | pilot-1 | 40 h | 168 h | 128 h |
| hauler-2 | pilot-2 | 40 h | 168 h | 128 h |
| hauler-3 | pilot-3 | 40 h | 168 h | 128 h |
| hauler-4 | | 0 h | 8 h | 8 h |

### What should somebody find out? · `questions`

| Question | About | How much | Asks |
|---|---|---:|---|
| `no-result` | sell-plates | 200 plates-sold | This goal has no record. What was reached? |

One list, the largest worth first. Each row says what is missing, where, since when and whom to ask. The case [gaps](../examples/close/gaps) has more of them.

## Every line

Amounts and times are text. `null` means that nobody knows, and never zero. A name that does not apply is left out.

| Part | Line | Says |
|---|---|---|
| all lists | `account` `place` `item` `lot` `purpose` `actor` `party` | Where it stands in the books. A `lot` is one ship, job, contract or batch |
| | `count` `entries` | How many entries are behind the row, and the largest of them |
| | `detail` | The same row in its parts. `moved`: between two of these parts |
| | `prior` `then` `now` | The same number one period ago: as it was known then, and as it is known today |
| | `merged` | How many lighter rows this last row adds up |
| | `element` | `asset` `liability` `equity` `revenue` `expense`. In `trial` also `held` `in` `out` `custody` `time` `operator` `outcome` `register` |
| | `unit` | `cr` or `units`. In `trial` and `open` by name, such as `item:plate` |
| `format` | `entity` `source` `epoch` | Whose books, who keeps them, and since which reset of the game |
| `status` | | `sound` or `unsure`. The same word stands in `trust` and `result` |
| `period` `prior` | `fromMs` `toMs` `knownByMs` | From, to, and what was known by then. `prior` is the period to compare with |
| `rules` | `standard` `policy` `journal` | Version of the standard, and the SHA-256 of both files |
| | `issuedMs` `prior` | From `--at`. From `--prior`: SHA-256 (`statement`) and `status` of that file |
| | `entries` `repeats` `refs` `rows` | Entries in the journal, lines that stood there twice and count once, and the size of the lists, a number or `all` |
| | `limits` | From the policy: a count is fresh for `freshMs`, silence is long after `idleMs`, `unexplained` is the largest share of gaps, `reason` says why |
| `trust` | `credits` `goods` `gaps` | Unexplained, `found` and `missing`, goods at their cost. `gaps` adds up all four |
| | `unknown` | Gaps of goods without a known cost. They are in no sum |
| | `received` `paid` | All credits that came in and went out, the unexplained ones too |
| | `share` `limit` | `gaps` ÷ (`received` + `paid`), and what the policy allows. 100 is 1% |
| | `counted` | Credits, goods and equipment: worth in the `books`, worth of what was `counted` in time, and when, `firstMs` to `lastMs` |
| | `failing` | Checks that do not hold |
| `position` | `opening` `in` `out` `closing` | At the start, more, less, at the end. All at cost |
| | `related` | The part that concerns members and related parties |
| assets | `cash` `restricted` | Credits you can use, credits set aside for one thing |
| | `receivables` `advances` `loans` | What others owe: for goods and work, for what you paid ahead, for what you lent |
| | `stock` `work-in-progress` | Goods, and what open jobs and trips have cost so far |
| | `plant` `rights` | Ships, modules and stations. Permits and berths |
| liabilities | `payables` `unearned` `tax-due` | Bills, work you were paid for and still owe, tax |
| | `borrowings` `interest-due` `deposits` | Loans, their interest, credits you keep for others |
| | `distributions-due` `provisions` | Promised to owners. Sure to come, amount open |
| equity | `opening` `result` | What was there when the books began, and all net income since |
| | `contributed` `distributed` | Contributions of owners and members, and distributions to them |
| | `unidentified` | Found less missing. `gross` shows both |
| `performance` | `amount` `group` | In the period, and where `result` puts it: `revenue` `support` `cost-of-sales` `operating-cost` `impairment` `loss` `recovery` `windfall` `finance` `tax` |
| | `repeats` | `false`: it does not happen again by itself |
| revenue | `sales` `services` `finance-income` | Goods, work and interest, to others |
| | `support` `grants` `recoveries` `disposal-gains` | Once: gifts, starter credits and rewards paid once, insurance and damages, ships sold above their cost |
| expense | `cost-of-sales` | What the sold goods had cost |
| | `fuel` `supplies` `upkeep` `labor` `fees` `freight` `insurance` | What running it cost, if it is not in goods |
| | `waste` `aid-given` `uncollectible` `finance-cost` `tax` `penalties` `other-costs` | Used up for nothing, given away, claims nobody pays, interest, tax, fines, the rest |
| | `casualties` `shrinkage` `impairment` | Once: destroyed or stolen, given up as missing, written down |
| `result` | `net` `repeatable` `once` | The net income, and its two parts |
| | `groups` | The same by `group`. Costs are negative |
| `cash` | `activity` `line` `element` | What it was for, and the line of the books on the other side |
| | `operating` `investing` `financing` | Running it. Ships, stations and loans given. Owners and lenders |
| | `unidentified` `brought-in` | Unexplained. In the purse when the books began |
| `liquidity` | `free` `restricted` `lowest` | What you can use at the end, what is set aside, and how empty it was once, `atMs` |
| `equity` | `corrections` | Entries about earlier periods that the last statement did not know. `null` if there is none to compare with |
| | `brought-in` | Equity when the books began, if that was in this period |
| `resources` | `in` `out` | Units by the way they came or went: `bought` `mined` `made` `salvaged` `looted` `received` `sold` `used` `made-into` `lost` `given`, and `unexplained-gain` `unexplained-loss` |
| | `states` | `free` `reserved` `in-transit` `in-service` `with-others` |
| | `cost` | `opening` + `added` − `released` + `moved` = `closing` |
| | `unpriced` | Units whose cost nobody knows |
| | `counted` `countedMs` | The last count and its time |
| `custody` | `received` `returned` | Goods of others that you keep. They are not in `resources` |
| `jobs` | `kind` `with` `makes` `inside` | Open work, its ship or plant, what it will make, what goods are in it |
| | `state` | `running`. `unfinished`: silent for longer than `idleMs`. `unresolved`: the answer to a command was lost |
| | `cost` `goods` `credits` `toPay` | Spent on it, goods in it at cost, credits set aside, still to pay |
| `hours` | `working` `travelling` `waiting` `idle` `offline` | By `ship`, in ms. `pilots` flew it. Hours without a ship stand by pilot |
| | `recorded` `owned` `notRecorded` | The sum, how long the ship was yours, and the hours nobody wrote down |
| `outcomes` | `metric` `goal` `achieved` `missing` | What a purpose should reach and did. `cost`: what it spent on it |
| | `span` | `period`, or `to-date` for a project or an order |
| | `state` | `reached` `short` `no-goal`. `unknown`: no record |
| `purposes` | `title` `level` `aim` `parent` | From the policy. A row holds everything below it |
| | `status` `officer` `ceiling` `left` | From its last revision. `left` = `ceiling` − cost to date − `committed` |
| | `lines` `revenue` `cost` `net` `direct` | Its part of the result, line by line. `direct`: without what is below it |
| | `toDate` `committed` | Since the books began, and what it promised to pay |
| `places` | `holds` `directHolds` | Assets that are there |
| `parties` | `owedToUs` `owedByUs` | Open between you and them |
| `members` | `member` `paidIn` `takenOut` `paidForWork` | In the period |
| | `owed` `holds` | You owe them, or they owe you if it is negative. Credits and goods in their own purse and places |
| | `worked` `spent` | Hours of work and travel in ms, and tokens or dollars used |
| `instruments` | `issued` `retired` `transferred` `outstanding` `holders` | Shares and bonds. `detail` says who holds them |
| `outsiders` | `netAssets` `shares` `held` `amount` | The part of equity that belongs to holders who are not members |
| `funds` | `received` `paid` `moved` | Credits set aside. `moved`: from or to your own purse |
| `open` | `kind` `unit` `amount` `late` | One contract. `owed-to-us` `owed-by-us` `claimed` `promised-to-pay` `promised-to-deliver` `at-risk` `pledged-to-us` `pledged-by-us` |
| | `sinceMs` `dueMs` `lastMs` | Oldest part that is still open, day it is due, last entry. Without a day it is late after `idleMs` |
| `ageing` | `contracts` `ages` | The same by age: `day` `three-days` `week` `month` `older` |
| `counts` | `what` `books` `cost` `counted` `countedMs` `difference` | A purse of `credits`, a shelf of `goods` or a piece of `equipment`: in the books, counted, and what the last count changed |
| | `state` | `agrees` `differs`. `old`: longer ago than `freshMs`. `never` |
| `questions` | `kind` `worth` `amount` | `found` `missing` `uncounted` `unpriced` `late` `overdue` `unfinished` `unresolved` `unseen` `no-purpose` `no-time` `no-result` |
| | `sinceMs` `seenMs` `names` `whom` `ask` | Between which two moments, which entries or goods, whom to ask, and what |
| `public` | `counter` `amount` `leftOut` | What the public counters of the game should show for you, and `why` they leave something out |
| `notes` | `about` `text` `names` | What the numbers do not say. `group` `cost` `estimates` `gaps` `once` `promises` `security` `related` `buyers` `later` `corrections` |
| `trial` | `debits` `credits` | Every account and unit, whole. `debits` came in, `credits` went out |
| `checks` | `id` `holds` `parts` `fails` | [What must hold](#what-must-hold), how many sums were compared, and where one fails: `part` `left` `right` |

## What must hold

| `checks` | Compares |
|---|---|
| `trial-balances` | Start + in − out = end, for each account. All `debits` = all `credits`, for each unit |
| `lines-equal-trial` `details-equal-lines` | Each line = its accounts = its parts |
| `assets-equal-claims` | Assets = liabilities + equity |
| `result-equals-performance` `cuts-sum-to-result` | The net income = all lines = all purposes = all places = all parties |
| `flows-explain-cash` | Credits at the start + all flows = credits at the end |
| `result-explains-net-assets` | Equity at the start + the lines of `equity` = equity at the end |
| `goods-roll-forward` `goods-cost-equals-lines` | Start + in − out = end, for the units and cost of each good. All of that cost = `stock` + `plant` |
| `gaps-equal-their-lines` `share-follows-from-gaps` | Found − missing = `unidentified`. The share is what the gaps make it |
| `funds-roll-forward` `holders-equal-shares` `hours-add-up` `ages-add-up` | The same for credits set aside, shares, hours and contracts |
| `nothing-below-zero` | No purse, shelf or holder has less than nothing |
| `opening-equals-prior-closing` | This period opens where the last one closed |
| `prior-statement-comes-out-again` | The file of `--prior` says what the journal says |

## Good to know

| | |
|---|---|
| A gap that somebody explains | Its credits stand where they belong, also in the period of the gap. The rest of it stays open |
| Goods found or missing | Count at the cost that was booked. If none was, at the mean cost of the same goods, rounded up. `share` is rounded up too |
| What belongs to outsiders | Equity split by shares. The parts always add up to the whole |
| `gaiap close --check` | Prints `holds`, the `status` that follows from the numbers and what the file `says`. `journal` names the checks that need the journal |
| The statement of an earlier day | Name that day as `knownByMs` in the policy. What came later is left out, and the note `later` names it |

More cases, one question each, are in [examples/close](../examples/close/README.md). The rules behind the page are 601 to 609 of the [standard](../STANDARD.md). All fields are in the [schema](../schema/statement-v1.schema.json).
