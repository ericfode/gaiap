# GAIAP formats

Every arrow is a pure function of its input files. Same input, same bytes out.

```mermaid
flowchart LR
  R[ecdysis rows] -->|import| E[events<br/>gaiap-event/1]
  X[your own exporter] --> E
  X --> J
  E -->|book| J[journal<br/>gaiap-ledger/2]
  P[policy<br/>gaiap-policy/1] -.-> J
  J -->|report| M[the manager's page<br/>gaiap-report/2]
  J -->|close| S[statement<br/>gaiap-statement/1]
  J -->|flows| F[flows and outcomes<br/>gaiap-flows/1]
  J -->|value| W[prices, crafts, openings<br/>gaiap-value/1]
  J -->|wheel| T[turns and growth<br/>gaiap-wheel/1]
  J -->|seal| C[commitment<br/>gaiap-seal/1]
  J -->|verify| V[beside the public counters]
  G[public SpaceMolt files] --> V
```

## Shared rules

| Thing | Form |
|---|---|
| Amounts and clocks | Decimal strings, no leading zero, no plus sign. `cr` counts centi-credits. Clocks are milliseconds. |
| Names | 1 to 192 of `A-Z a-z 0-9 : _ . / -` |
| Missing | `null`. Never zero, never an absent key where the key is listed below. |
| Order | Arrays keep their order. Object keys have no order. Output is sorted, so two runs give equal bytes. |
| `entries` | Ids of the journal entries behind a number. Follow them to the evidence. |

| Dimension | Answers | Example |
|---|---|---|
| `place` | Where is it? | `aurora`, `treasury`, `hold:kestrel-2` |
| `item` | What is it? | `water` |
| `lot` | Which one? A job, ship, facility, shipment, loan or claim | `job:plates-7` |
| `purpose` | What for? An order or programme | `guest-water` |
| `actor` | Who did it? | `pilot-3` |
| `party` | Who was on the other side? | `vega` |

## gaiap-ledger/2, one JSON object per line

A move takes one amount from one account and puts it in one other. An entry is a list of moves. It cannot be out of balance, and every amount names where it came from and where it went.

```json
{"format":"gaiap-ledger/2","entity":"lantern","source":"books","epoch":"s1","id":"e42","kind":"sell",
 "effectiveMs":"900","observedMs":"901","admittedMs":"905","revision":1,"corrects":null,"evidence":["fill-42"],
 "at":{"place":"aurora","purpose":"guest-water","actor":"pilot-3","party":"vega"},
 "moves":[
  {"unit":"cr","amount":"6000","from":{"account":"revenue:goods","item":"water"},"to":{"account":"asset:cash","place":"treasury"},"basis":"observed","clears":null},
  {"unit":"cr","amount":"200","from":{"account":"asset:cash","place":"treasury"},"to":{"account":"expense:fee"},"basis":"observed","clears":null},
  {"unit":"cr","amount":"4000","from":{"account":"asset:stock","item":"water"},"to":{"account":"expense:goods","item":"water"},"basis":"allocated","clears":null},
  {"unit":"item:water","amount":"4","from":{"account":"held:free"},"to":{"account":"out:sold"},"basis":"observed","clears":null}]}
```

`at` fills in each end's missing dimensions, for the dimensions that the end's account takes. `clears` names the unexplained move that this one takes back, as `<entry>:<move index>`. It stands on moves out of or into `equity:unidentified`, `in:found` and `out:missing`, so credits and goods are explained in the same way.

| `basis` | The number was |
|---|---|
| `observed` | Read from a game record |
| `agreed` | Fixed by terms both sides accepted |
| `allocated` | Computed by a cost rule from other entries |
| `estimated` | Judged, with a stated method |
| `asserted` | Said by management without a record |
| `unexplained` | The gap between a count and the books |

## gaiap-saved/1, a folder

What `gaiap book --saved FOLDER` remembers between two runs. It is a copy for speed. The events and the journal stay the record, and only gaiap reads the folder.

```mermaid
flowchart LR
  N["new events"] --> B{{"gaiap book --saved"}}
  H["books.json<br/>what we have now"] --> B
  D["days-N.ndjson<br/>only from the oldest<br/>new event on"] --> B
  B --> J["new entries of the journal"]
  B --> W["new files, and books.json last"]
```

| File | Holds |
|---|---|
| `books.json` | Balances, open lots and gaps, `knownByMs`, and the names of the other files. It is replaced last |
| `days-N.ndjson` | The events of a stretch of time and what each one moved. A late event takes back the days since it happened and books them again |
| `ended-N.ndjson` | Lots that are over and hold nothing |
| `index-N` | A short digest of each event and the file of each ended lot, so that a known event is skipped |
| `lock` | Lets one run at a time into the folder |

| Case | What happens |
|---|---|
| The first run | Give all events. With `--prior JOURNAL` nothing that the journal already holds is printed |
| A run that was stopped | Run it again with the same events. The same entries come out, and a journal counts the same line once |
| A known event is given again | It is skipped. With another story under the same id it is refused |
| A late receipt | The entries are the same as if all events were read again |
| The policy lists other places, purposes or members of the group | It counts for the events that follow. To apply it to all events, delete the folder |
| The folder is damaged, or another version of gaiap wrote it | It is refused. Delete it and give all events with `--prior` |
| The journal lost its last lines | Cut it after its last whole line, delete the folder and give all events with `--prior` |

The folder takes about twice the space of the events. `--per-file N` puts about N events in a file of days, by default 4096.

## gaiap-policy/1

What the books cannot know from events: the period, who and what the names stand for, and the choices the standard leaves open.

```json
{"format":"gaiap-policy/1","entity":"lantern",
 "period":{"fromMs":"0","toMs":"604800000","knownByMs":"691200000"},"prior":null,
 "pools":"place","materiality":"10000",
 "purposes":[
  {"id":"aurora-station","parent":null,"title":"Run Aurora","level":"initiative","aim":"earn","goals":[],"revisions":[]},
  {"id":"guest-water","parent":"aurora-station","title":"Water for guests","level":"standing","aim":"serve",
   "goals":[{"metric":"guests","amount":"4"}],
   "revisions":[{"revision":1,"effectiveMs":"0","admittedMs":"0","status":"active","officer":"steward","authority":"vote-1","ceiling":"500000"}]}],
 "places":[{"id":"aurora","parent":"system-1","kind":"station"},{"id":"treasury","parent":null,"kind":"account"}],
 "parties":[{"id":"vega","kind":"independent"},{"id":"pilot-3","kind":"member"}],
 "uses":[{"item":"water","place":"aurora","designation":"supply"}],
 "quotes":[{"item":"water","place":"aurora","side":"ask","price":"1400","depth":"5","atMs":"604000000"}]}
```

| Field | Choices |
|---|---|
| `level` | `initiative`, `project`, `order`, `standing` (section 1000) |
| `aim` | `earn` `make` `move` `build` `defend` `serve` `explore` `support` |
| `parties.kind` | `self` `member` `related` `independent` `autonomous` `authority` |
| `pools` | `place`. Each place has an average cost of its own. The field may be left out |
| `uses.designation` | `supply` or `sale` |
| `quotes.side` | `bid`: somebody buys. `ask`: somebody sells. `sold`: what outsiders really paid, `price` is the mean and `depth` the units |

Everything below may be left out. So may `parent`, `ceiling`, `depth`, the `place` of a use and every list except `needs`.

| Field | Meaning |
|---|---|
| `prior` | The period to compare this one with |
| `materiality` | An amount too small to change a decision. Nothing up to it is worth a question or a step |
| `purposes.plan` | `[{"measure":"result","amount":"90000"}]`: what you expect of this job in the period. `result`, `received` and `spent` in centi-credits, `hours` of its ships in whole hours, `units:<item>`, `metric:<name>` |
| `ways` | `[{"id":"mine-ore","gives":{"item":"ore","place":"foundry","units":"20"},"needs":[{"item":"fuel","place":"quarry","units":"4"}],"fees":"0","ship":"hauler","hoursMs":"14400000","most":null}]`: how you can get a good, one run each. A trip that carries is a way too: it needs the good in one place and gives it in another. `needs` and `fees` are always there, even `[]` and `"0"`. `most`: units per turn |
| `keep` | `[{"item":"water","place":"aurora","units":"10"}]`: the stock to be ready with. Without it, the opening stock |
| `reserve` | The free credits you want to keep |
| `turnMs` | The length of one turn of the wheel. Without it, the period |
| `target` | `{"title":"Second Foundry","price":"48000000"}`: what you save for |
| `haircut` | Taken off the mean price that outsiders paid, in parts of 10,000. `2000` if it is missing |
| `limits.freshMs` | A price or a count older than this decides nothing. A day if it is missing |
| `limits.idleMs` | What nobody has touched for this long is stuck. Seven days if it is missing |
| `limits.unexplained` | The gap that the books may have, in parts of 10,000 of all credits received and paid. `100` if it is missing |
| `limits.reason` | Why these limits, in your words |

## gaiap-statement/1

What `gaiap close` prints. The [guide](statement.md) reads one from top to bottom, explains every line and says how to run it. The [schema](../schema/statement-v1.schema.json) lists every field, and no other one is ever printed. The test holds every page to it.

This is a part of week 2 of the [four weeks of plates](../examples/plates/README.md). Rows and fields are left out, but every value is the one that the program prints.

```json
{"format":"gaiap-statement/1","entity":"lantern","source":"books","epoch":"s1","status":"sound",
 "period":{"fromMs":"1794182400000","toMs":"1794787200000","knownByMs":"1794787200000"},
 "rules":{"standard":"0.3","entries":"92","repeats":"0","refs":"5","rows":"25",
  "limits":{"freshMs":"86400000","idleMs":"604800000","unexplained":"100","reason":null}},
 "trust":{"status":"sound","share":"0","limit":"100","gaps":"0","received":"240000","paid":"190000"},
 "position":[
  {"line":"plant","element":"asset","opening":"410000","in":"70000","out":"0","closing":"480000","related":"0","prior":{"then":"410000","now":"410000"},"count":"3","entries":["start","hauler-3","hauler-4"],
   "detail":[{"account":"asset:plant","place":"foundry","item":"hauler","lot":"ship:hauler-4","opening":"0","in":"70000","out":"0","closing":"70000","count":"1","entries":["hauler-4"]}]}],
 "performance":[{"line":"sales","element":"revenue","group":"revenue","repeats":true,"amount":"240000","related":"0","prior":{"then":"120000","now":"120000"},"count":"2","entries":["sale-2-2-paid","sale-2-3-paid"]}],
 "result":{"status":"sound","net":"120000","repeatable":"120000","once":"0"},
 "resources":[{"item":"hauler","place":"foundry","opening":"3","in":{"bought":"1"},"out":{},"moved":"0","closing":"4","states":{"in-service":"4"},"cost":{"opening":"210000","added":"70000","released":"0","closing":"280000"}}],
 "questions":[{"kind":"no-result","worth":null,"amount":"200","item":"plates-sold","purpose":"sell-plates","sinceMs":null,"ask":"This goal has no record. What was reached?"}],
 "trial":[{"account":"asset:cash","unit":"cr","element":"asset","line":"cash","opening":"200000","debits":"240000","credits":"190000","closing":"250000"}],
 "checks":[{"id":"trial-balances","holds":true,"fails":[]}]}
```

The parts always stand in the same order, and none is ever missing:

| Part | One row for each |
|---|---|
| `format` `entity` `source` `epoch` `status` `period` `prior` `rules` `trust` | |
| `position` `performance` `result` `cash` `liquidity` `equity` | Line of the books, or step from the opening to the closing |
| `resources` `custody` | Good and place |
| `jobs` `hours` `outcomes` | Open job, ship, goal |
| `purposes` `places` `parties` `members` | Name in the policy, and each other name with an amount |
| `instruments` `outsiders` `funds` | Share or bond, credits set aside |
| `open` `ageing` `counts` | Contract, kind of contract, purse or shelf |
| `questions` `public` `notes` `trial` `checks` | Question, public counter, topic, account and unit, sum that must hold |

| In a list | |
|---|---|
| Too long for `--rows` | The heaviest rows stay in their order. The last row is `{"merged":"12"}` with the sums of the rest. Lines of the books, `trial`, `notes` and `checks` are never cut, only their `detail` |
| `prior` | `{"then":"0","now":"2500"}`, or `null` if the policy names no prior period |
| A name such as `place` or `party` | Is left out where it does not apply |

### gaiap-check/1

What `gaiap close --check week-2.json` prints:

```json
{"format":"gaiap-check/1","entity":"lantern","holds":true,"says":"sound","status":"sound",
 "checks":[{"id":"assets-equal-claims","holds":true,"parts":"2","fails":[]}],"journal":["prior-statement-comes-out-again"]}
```

| Field | |
|---|---|
| `statement` | SHA-256 of the file |
| `holds` | Every sum holds, and the file says the status that follows from its numbers |
| `says` `status` | What the file says, and what follows from its numbers |
| `checks` | Each sum again, with every place where it fails |
| `journal` | Checks in the file that nobody can repeat without the journal |

## gaiap-flows/1

What `gaiap flows JOURNAL.ndjson POLICY.json` prints: where credits, goods, hours and tokens came from and where they went. [Flows](flows.md) reads one page and explains [every field](flows.md#every-field). The [schema](../schema/flows-v1.schema.json) lists every field, and no other one is ever printed.

This is a part of week 1 of the [four weeks of plates](../examples/plates/README.md). Rows are left out, but every value is the one that the program prints.

```json
{"format":"gaiap-flows/1","entity":"lantern","source":"books","epoch":"s1",
 "period":{"fromMs":"1793577600000","toMs":"1794182400000","knownByMs":"1794182400000"},"entries":"16","undated":[],
 "gaps":{"creditsFound":"0","creditsMissing":"0","goodsFound":"0","goodsMissing":"0","olderExplained":"0"},
 "went":{"rows":[
  {"unit":"cr","from":"credits","to":"stock","what":"fuel","job":"bring-ore","amount":"20000","count":"1","entries":["ore-1-1-fuel"]},
  {"unit":"cr","from":"sales","to":"credits","what":"plate","job":"sell-plates","amount":"120000","count":"1","entries":["sale-1-2-paid"]},
  {"unit":"item:ore","from":"mined","to":"stock","what":null,"job":"bring-ore","amount":"200","count":"1","entries":["ore-1-1-land"]}],"rest":null},
 "jobs":[
  {"id":"sell-plates","parent":"plates","title":"Sell plates at Aurora","level":"standing","aim":"earn","verdict":"earns","because":"It received no less than it used up",
   "received":[{"name":"sales","what":"plate","amount":"120000","count":"1","entries":["sale-1-2-paid"]}],
   "costs":[{"name":"cost-of-sales","what":"plate","amount":"50000","count":"1","entries":["sale-1-2-paid"]}],"lost":[],
   "result":"70000","found":"0","missing":"0","stock":"0","work":"0","equipment":"0","got":[{"how":"bought","item":"fuel","units":"40","unpriced":"0"}],
   "sold":[{"item":"plate","units":"100","unpriced":"0","cost":"50000","received":"120000"}],
   "reached":[{"metric":"plates-sold","achieved":null,"goal":"100"}],"pilots":"1"}],
 "handed":{"rows":[{"from":"smelt","to":"sell-plates","item":"plate","place":"foundry","units":"100","unpriced":"0","cost":"30000","count":"1","entries":["sale-1-2-start"]}],"rest":null},
 "lots":{"rows":[
  {"id":"sale-1-2","kind":"run","job":"sell-plates","ship":"ship:hauler-2","begunMs":"1793833200000","endedMs":"1793977200000","route":["foundry","aurora"],
   "received":[],"costs":[],"lost":[],"result":"70000","holds":"0",
   "took":[{"how":"stock","from":"smelt","item":"plate","place":"foundry","units":"100","unpriced":"0","cost":"30000","count":"1","entries":["sale-1-2-start"]}],
   "gave":[{"item":"plate","place":"aurora","units":"100","unpriced":"0","cost":"50000","received":"120000","sold":{"units":"100","unpriced":"0","cost":"50000"}}]}],"rest":null},
 "hours":{"rows":[{"job":"sell-plates","ship":"ship:hauler-2","kind":"hauler","state":"work","ms":"144000000"}],"rest":null},
 "stock":{"rows":[],"rest":null},
 "assets":{"rows":[{"id":"ship:hauler-2","kind":"hauler","place":"foundry","units":"1","cost":"70000","job":null,"trip":null,"sinceMs":"1793977200000","last":"sale-1-2-land","workedMs":"144000000"}],"rest":null},
 "origins":{"rows":[
  {"key":"cr,paid,fees,foundry,smelt,yard","opening":"0","added":"10000",
   "ends":{"rows":[{"end":"sold","name":"cost-of-sales","what":"plate","item":"plate","job":"sell-plates","place":null,"lot":null,"amount":"10000","count":"1","entries":["sale-1-2-paid"]}],"rest":null},
   "count":"1","entries":["plates-1-fee"]}],"rest":null},
 "findings":{"rows":[],"rest":null},
 "checks":[{"id":"results-of-all-jobs","holds":true,"left":"70000","right":"70000"}]}
```

| Rule | |
|---|---|
| Parts | Always all of them, in this order. `jobs` and `checks` are always whole |
| The other lists | `rows` sorted by name, `findings` by amount, the steps of a trail by time. If there are more than `--rows`, the largest stay, and `rest` has the `count` of the others and their sum: `cr`, `ms`, or `amount` in the unit of the origin |
| `key` of an origin | Unit, how it came, what, place, job, party. What does not apply is empty |
| `unit` | `cr`, `ms`, `tokens`, `micro_usd` or `item:` and the good |

### gaiap-trace/1

What `--trace`, `--origin` or `--end` print: the way of one amount. The same week, `--trace ore-1-1-fuel`:

```json
{"format":"gaiap-trace/1","asked":{"trace":"ore-1-1-fuel"},
 "entry":{"id":"ore-1-1-fuel","kind":"buy","atMs":"1793581200000","evidence":["receipt-ore-1-1-fuel"]},
 "starts":{"rows":[{"key":"cr,bought,fuel,foundry,bring-ore,kestrel","amount":"20000","entry":"ore-1-1-fuel","atMs":"1793581200000","evidence":["receipt-ore-1-1-fuel"]}],"rest":null},
 "ahead":{"rows":[
  {"entry":"sale-1-2-paid","atMs":"1793980800000","unit":"cr","amount":"20000","of":"50000","job":"sell-plates",
   "from":{"name":"stock","what":"plate","place":"aurora","lot":null},"to":{"name":"cost-of-sales","what":"plate","place":null,"lot":null}}],"rest":null},
 "ends":{"rows":[{"end":"sold","name":"cost-of-sales","what":"plate","item":"plate","job":"sell-plates","place":null,"lot":null,"amount":"20000","unit":"cr","of":"50000","received":"120000","count":"1","entries":["sale-1-2-paid"]}],"rest":null}}
```

`back` has the same rows as `ahead`, for the steps before. `entry` is `null` for a question about an origin or an end.

## gaiap-report/2

`gaiap report JOURNAL.ndjson POLICY.json [--brief] [--rows N|all]`. The page for the one who decides what every ship does. [The report](report.md) explains every field and rule and reads one week aloud. This is the same week, shortened. The [whole page](../examples/manager/plates/week-1.json) and [its text](../examples/manager/plates/week-1.txt) lie beside it.

```json
{"format":"gaiap-report/2","entity":"lantern","source":"books","epoch":"s1","period":{"fromMs":"1793577600000","toMs":"1794182400000","knownByMs":"1794182400000"},"turnMs":"604800000",
 "trust":{"status":"sound","share":"0","limit":"100","gaps":"0","moved":"240000"},
 "result":{"status":"sound","revenue":"120000","expenses":"50000","netIncome":"70000","repeats":"70000","once":"0","before":null,"cash":{"start":"200000","received":"120000","paid":"120000","unexplained":"0","end":"200000","setAside":"0","reserve":"200000","free":"0"},"assets":"610000","liabilities":"0","equity":{"start":"540000","netIncome":"70000","contributions":"0","unexplained":"0","end":"610000"}},
 "went":{"credits":{"in":{"rows":[{"source":"sales","item":"plate","job":"sell-plates","amount":"120000","count":"1"}],"rest":null}}},
 "jobs":{"status":"sound","usual":{"rows":[{"kind":"hauler","ships":"2","hoursMs":"288000000","ofMs":"1238400000","result":"60000","perHour":"750"}],"rest":null},
  "rows":[{"id":"sell-plates","received":"120000","once":"0","spent":"20000","lost":"0","gave":{"rows":[],"rest":null},"kept":"0","books":"70000","result":"40000","perHour":"1000","usual":"750","above":"10000","verdict":"earns","reason":"above-usual",
    "took":{"rows":[{"from":"smelt","item":"plate","place":"foundry","units":"100","held":"0","cost":"30000","price":"60000","source":"outside"}],"rest":null}}],"rest":null},
 "crafts":{"adds":"14000","saves":"30000"},
 "levers":{"rows":[{"kind":"open","name":"open plate aurora at 12.00","units":"100","adds":"50000","per":"turn","once":"0","needs":{"credits":"70000","ships":[{"kind":"hauler","ships":"1","idle":"1","from":[],"buy":"0"}]},"ends":"bid"}],
  "plan":{"rows":[{"lever":"open plate aurora at 12.00","units":"100","of":"100","adds":"50000","per":"turn"}],"rest":null,"adds":"50000","once":"0","netIncome":"120000"}},
 "ask":{"rows":[{"kind":"no-result","says":"Nobody recorded plates sold for Sell plates at Aurora. The goal is 100.","worth":null}]}}
```

| Rule | |
|---|---|
| Sections | `trust` `result` `went` `jobs` `crafts` `stock` `stuck` `levers` `wheel` `ask` `checks`, always all of them |
| Lists | `rows` in falling order, the steps of a trip in the order of time, and `rest` with the `count` and the sums of what is not shown. 25 rows without `--rows`. If a list is cut, the largest amounts above and below zero stay |
| Estimates | Every price names its `source`, or `from`, or stands in `evidence`. A price that nobody knows is `null`, and a row of `ask` says so |
| `status` | `sound` or `unsure`, the same on every section with results |
| `checks` | Eleven sums, each with a `left` and a `right`. If one does not hold, the program names it and prints no page |

## gaiap-wheel/1

`gaiap wheel JOURNAL.ndjson POLICY.json`. The rules behind each field, with worked cases: [wheel](wheel.md). `turns` go from the oldest to the newest, at most 60. A list has its whole `amount`, the 25 largest `rows`, and `rest` with the `count` and the `amount` of the others.

| A turn | Holds |
|---|---|
| `verdict` `reason` | `turns` `pushed` `lifted` `stands` `slows` `runs down` `unknown`, and why in one word |
| `missing` | Prices of the turn before that nobody knows, at most 25: `item`, `place`, the `side`, `bid` or `ask`, and the `amount` that counts at the price of today |
| `received` `paid` `stock` `lost` | Lists of `line`, `item`, `place`, `units`, `amount`. Ships and goods that are gone stand only in `lost`, goods for the owners only in `paidOut` |
| `left` | `received` − `paid` + `stock` − `lost` |
| `once` `outside` | What does not repeat, and money from owners and lenders less what went back to lenders. Same shape. `traded-in` is what of `equipment-sold` paid for other equipment in the same turn |
| `putIn` | A list with `amount` = `own` + `saved` + `pushed`. `unpaid`: what was put in or fell short so far and no surplus has paid for yet. `ready`: all that was ever put into what came into use in this turn. Each of the `rows` has `lot`, `item`, `atMs`, `price`, the part that lay on a `shelf` before, the part that only `replaces` something lost or sold, the rest as `amount`, and whether it `works` in the next turn, `null` if nobody can see that |
| `paidOut` | To the owners, goods at what it takes to get them again |
| `kept` | `amount` = `credits` + `claims` + `debts` + `goods` + `toPutBack`, each as a change. Credits in orders are still ours. Debts that grow and stock that has to be put back count below zero |
| `hoursMs` | Ship hours at work |
| `more` | Against the turn before: `amount` = `hours` + `use` + `prices`. `spared` is no growth: a loss that did not come again, what only makes up for the hours of a lost ship, and a promised service that was not given. `growth` = `amount` − `prices` − `spared`. `null` in the first turn |
| `payback` `forecast` | Turns until what came into use in the turn before has paid for itself, in parts of 10,000 (`14000` is 1.4 turns): `ready` of the turn before ÷ `growth`, and the same with what the plan of its purpose expected. `null` if less than half of it was seen at work, or without growth |
| `holdsBack` | `by` is `ships` `buyers` `goods` `credits` or `places`, with `item`, `place`, `units` (of a bid only what does not lie there already), the price of `each` and its `side` (an open `bid`, `ask` if we paid it, `sold` if we got it), what one more `gets`, the `way` that gives it (of the policy, or the last trip or job of our own), the kind of `ship` it needs and how many of them stood `idle`. `null` without fresh quotes |
| `leaks` `idle` | `losses` `fees` `tolls` `tax` `gaps` `idle`, each with its amount. Then the list of the additions that stand idle: `lot`, `item`, `price` |
| `trust` | `books` are `sound` or `unsure`, `gaps`, `share` and `limit` in parts of 10,000 |

`left` + `once` + `outside` = `putIn` + `paidOut` + `kept` in every turn. Without it nothing is printed.

| Beside the turns | Holds |
|---|---|
| `loops` | At most 25 goods that we make and use ourselves in the last turn, the weakest first: `made`, `used`, `ratio` = made ÷ used in parts of 10,000, the ratio `before`, units `bought` at the price of `each`, and `back`: units that one unit of it brings back, in parts of 10,000 |
| `target` | `title`, `price`, `saved`: credits that no order holds, above the reserve and after the `refill` of `policy.keep`, below zero while they do not cover both, `missing` = `price` − `saved`, `turnsLeft` at the speed of the last turn in parts of 10,000. A `projection` |
| `lots` | The list of each ship, module or station added, by price: `lot`, `item`, since when it is in use (`atMs`, `null` while it is built), `price`, `replaces`, its hours at work (`hoursMs`), and what all turns since then left `more` than the turn in which it came into use. `more` is `null` in the last turn, and for a ship that only replaces a lost one |

## gaiap-verdict/1

`gaiap verify JOURNAL POLICY BEFORE/ AFTER/`. What the words mean stands in [Public counters](public-data.md).

```json
{"format":"gaiap-verdict/1","entity":"lantern","verdict":"differs",
 "before":{"builtAt":"2026-12-02T04:13:00Z","sha256":"…"},"after":{"builtAt":"2026-12-10T04:13:00Z","sha256":"…"},"pilots":"5",
 "rows":[{"counter":"exchange_credits_earned","unit":"cr","ours":"148000","theirs":"144000","difference":"4000","share":"271",
          "verdict":"differs","reason":"one-pilot",
          "look":[{"pilot":"pilot-4","ours":"124000","theirs":"120000","entries":["plates-sold-2","plates-sold-3","plates-sold-1"]}]}],
 "apart":[{"pilot":"pilot-6","why":"joined"}],"strangers":[],"notKept":["damage_dealt"]}
```

| Key | Meaning |
|---|---|
| `verdict` | Of the whole page: `differs` if one row does, else `cannot say` if one row does, else `agrees` |
| `before` `after` | The two public files: the date in the manifest and the SHA-256 of `players.ndjson.gz` |
| `pilots` | How many are compared |
| `ours` `theirs` | The rise from file to file, by the books and by the files. Credits are centi-credits on both sides. `theirs`, `difference` and `share` are `null` if a file does not say it |
| `difference` `share` | `ours` less `theirs`, and its part of the larger number in parts of 10,000, rounded up |
| `reason` | `null` if there is no difference |
| `look` | Up to three pilots with the largest differences, and up to three entries of each. `pilot` is `null` for deals that name nobody |
| `apart` `strangers` | Pilots of the books who are not compared, and members on the public roster whom the books do not know |
| `notKept` | Counters that the books say nothing about |

## gaiap-seal/1 and gaiap-disclosure/1

`gaiap seal`. What they are for stands in [Seals](seal.md), and [every byte](seal.md#the-exact-bytes) too. The [schema](../schema/seal-v1.schema.json) names every field.

| Format | Holds |
|---|---|
| `gaiap-seal/1` | The published file: whose books, which period, how many entries, the hash of the journal and of the totals, and the total of every open line |
| `gaiap-disclosure/1` | Opened parts. `journal`: entries at their place, whole or field by field. `books`: units, lines, balances and ends of moves. `shut`: the hashes of all that stays closed |
| `gaiap-seal-check/1` | What `--check` read in one file. For several files it is a `gaiap-seal-checks/1` |
| `gaiap-draw/1` | The random numbers of `--draw` |
| `gaiap-match/1` | The deals of two books side by side, from `--match` |

## gaiap-value/1

What `gaiap value JOURNAL.ndjson POLICY.json hauler=750` prints. [Value](value.md) explains each number. This is a part of week 1 of the [four weeks of plates](../examples/plates/README.md).

```json
{"format":"gaiap-value/1","entity":"lantern","toMs":"1794182400000","usual":{"hauler":"750"},
 "prices":[{"item":"plate","place":"aurora","units":"1",
  "gets":{"amount":"500","short":"0","steps":[{"source":"carry-plates","units":"1","each":"500","amount":"500"}],
   "chain":[{"source":"ask","item":"fuel","place":"foundry","units":"1","amount":"400","ship":null,"hoursMs":"0"},
    {"source":"mine-ore","item":"ore","place":"foundry","units":"2","amount":"0","ship":"hauler","hoursMs":"1440000"},
    {"source":"make-plate","item":"plate","place":"foundry","units":"1","amount":"100","ship":null,"hoursMs":"0"},
    {"source":"carry-plates","item":"plate","place":"aurora","units":"1","amount":"0","ship":"hauler","hoursMs":"1440000"}]},
  "brings":{"amount":"1200","short":"0","steps":[{"source":"bid","units":"1","each":"1200","amount":"1200"}],"chain":[]}}],
 "crafts":[{"recipe":"plate-from-ore","item":"plate","place":"foundry","job":"smelt","count":"1","units":"100",
  "parts":[{"item":"ore","place":"foundry","units":"200","brings":"32000","best":"32000"}],
  "fees":"10000","cost":"30000","brings":"56000","adds":"14000","raises":"13333","saves":"30000","loses":false,
  "best":{"adds":"58000","amount":"100000","short":"0","sales":[{"source":"bid","place":"aurora","units":"100","amount":"120000"}],
   "chain":[{"source":"ask","item":"fuel","place":"foundry","units":"40","amount":"20000","ship":null,"hoursMs":"0"},
    {"source":"carry-plates","item":"plate","place":"aurora","units":"100","amount":"0","ship":"hauler","hoursMs":"144000000"}]}}],
 "openings":[{"item":"plate","place":"aurora","price":"1200","left":"100","units":"100","first":"70000","hoursMs":{"hauler":"144000000"},
  "gain":"50000","each":"500","perHour":"1250","above":"20000","ends":"bid"}]}
```

| Field | Meaning |
|---|---|
| `usual` | What a ship hour usually earns, by kind of ship, as you gave it |
| `prices` | One unit of each good and place that a quote or a way names, by `item` and `place`. `gets`, `full` and `brings`, and `outside` and `best` when you ask for units |
| `amount` | For all units but the `short` ones. `null` if nobody can give any |
| `steps` | Where the units come from: `ask`, a way, or in `brings` `bid`, `sold` and `gets`. They add up to the units and to the amount |
| `chain` | All that is bought and done for it. `units` are rounded up, `amount` holds credits only. In `full` the rest of the amount is the worth of the hours |
| `crafts` | `count`: jobs. `raises`: what comes out ÷ what goes in, in parts of 10,000. `adds`, `raises` and `saves` are `null` if a price is missing |
| `best` | `sales`: where the units go and what they bring there. `amount`: that, less the `chain` of the way. `adds`: the same sum as `adds` beside it, with the product and the parts at their best |
| `openings` | `first`: credits before the bid pays. `hoursMs`: by kind of ship. `ends`: `bid`, `credits`, `most of WAY`, `ITEM at PLACE` or `price` |

## gaiap-ecdysis/1, one JSON object per line

What [rows.sql](../examples/ecdysis/rows.sql) takes out of [ecdysis](ecdysis.md) in one snapshot, and what `gaiap import` reads. Each line is `{"table":"postings","row":{…}}`. No row is changed or left out within the hours of the file.

| `table` | Holds |
|---|---|
| `export` | The first line: `format`, `from_ms` and `until_ms` in full hours, `snapshot_ms`, and `treasury_seen_ms`, the last reading of the treasury |
| `postings`, `events` | What moved and what was seen in these hours. The full state of a pilot and long market answers stay out |
| `balances` | Each account, unit and basis: `before_scaled` the hours of the file and `within_scaled` them |
| `sights`, `storage_observation_latest`, `market_books` | The last reading of each pilot, store and market |
| `orders`, `order_revisions` | What was ordered, by whom, when, and the flows an order expects |
| `rollup_revision_pilot_hourly`, `order_cycles`, `combat_conflicts` | Hours, rounds and fights |
| `rollup_base_hourly` | Rent and guests of our stations |
| `game_epochs`, `pilot_checkpoints` | Versions of the game and names of pilots |
| `end` | The last line. It counts the postings and events, so a file that was cut short is refused |

## gaiap-ecdysis-questions/1

What `gaiap import` could not place. The journal cannot show these, and nothing here is booked twice.

```json
{"format":"gaiap-ecdysis-questions/1",
 "questions":[{"what":"a sale, and nobody saw which goods left","place":"aurora","item":null,"units":null,"amount":"2800","times":"1","worth":"2800","sinceMs":"1800000060000","whom":"pilot-1","first":"postgres:14"}],
 "notCountedYet":[{"place":"aurora","item":"water","units":"6","amount":null}]}
```

| Field | Meaning |
|---|---|
| `amount` or `units` of `item` | How much, over all `times` it happened at this place |
| `worth` | The credits, or what the goods would bring. `null` if nobody knows. The largest comes first |
| `whom`, `first`, `sinceMs` | Who may know the answer, the first record and its time |
| `notCountedYet` | What a sure record names and no reading has shown yet. It is booked |
