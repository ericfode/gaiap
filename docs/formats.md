# GAIAP formats

Every arrow is a pure function of its input files. Same input, same bytes out.

```mermaid
flowchart LR
  R[ecdysis rows] -->|import| E[events<br/>gaiap-event/1]
  X[your own exporter] --> E
  X --> J
  E -->|book| J[journal<br/>gaiap-ledger/2]
  P[policy<br/>gaiap-policy/1] -.-> E & S & F
  J -->|close| S[statement<br/>gaiap-statement/1]
  J -->|flows| F[flows and outcomes<br/>gaiap-flows/1]
  J -->|seal| C[commitment<br/>gaiap-seal/1]
  S & C --> V{verify}
  G[public SpaceMolt files] --> V
  V --> W[verdicts<br/>gaiap-verdict/1]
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
 "quotes":[{"item":"water","place":"aurora","side":"ask","price":"1400","depth":"5","atMs":"604000000"}],"public":null}
```

| Field | Choices |
|---|---|
| `level` | `initiative`, `project`, `order`, `standing` (section 1000) |
| `aim` | `earn` `make` `move` `build` `defend` `serve` `explore` `support` |
| `parties.kind` | `self` `member` `related` `independent` `autonomous` `authority` |
| `pools` | `place`. Each place has an average cost of its own. The field may be left out |
| `uses.designation` | `supply` or `sale` |
| `quotes.side` | `bid`: somebody buys. `ask`: somebody sells. `sold`: what outsiders really paid, `price` is the mean and `depth` the units |

Everything below may be left out.

| Field | Meaning |
|---|---|
| `purposes.plan` | `[{"measure":"result","amount":"90000"}]`: what you expect of this job in the period. `result`, `received`, `spent`, `hours`, `units:<item>`, `metric:<name>` |
| `ways` | `[{"id":"mine-ore","gives":{"item":"ore","place":"foundry","units":"20"},"needs":[{"item":"fuel","place":"quarry","units":"4"}],"fees":"0","ship":"hauler","hoursMs":"14400000","most":null}]`: how you can get a good, one run each. A trip that carries is a way too: it needs the good in one place and gives it in another. `most`: units per turn |
| `keep` | `[{"item":"water","place":"aurora","units":"10"}]`: the stock to be ready with. Without it, the opening stock |
| `reserve` | The free credits you want to keep |
| `turnMs` | The length of one turn of the wheel. Without it, the period |
| `target` | `{"title":"Second Foundry","price":"48000000"}`: what you save for |
| `haircut` | Taken off the mean price that outsiders paid, in parts of 10,000. `2000` if it is missing |
| `limits.unexplained` | The gap that the books may have, in parts of 10,000 of all credits received and paid. `100` if it is missing |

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
| Too long for `--rows` | The heaviest rows stay in their order. The last row is `{"merged":"12"}` with the sums of the rest. Only `trial` is always whole |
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

The same edges answer *where did it go* and *what came of it*. [Flows](flows.md) explains the report with pictures. The [schema](../schema/flows-v1.schema.json) has every field of the three formats below. The example is what the program prints for the sale and the policy above, with three more entries: `e1` opened the books with 100 cr and with 10 water that had cost 100 cr, `e43` is an hour of work, and `e44` are four guests. It is shortened: a report has every row.

```json
{"format":"gaiap-flows/1","entity":"lantern","source":"books","epoch":"s1",
 "period":{"fromMs":"0","toMs":"604800000","knownByMs":"691200000"},"pools":"place","materiality":"10000",
 "limits":{"freshMs":"86400000","idleMs":"604800000","lookBackMs":"604800000","perHour":null,"reason":null},"statement":null,"entries":"3","corrections":"0","undated":{"count":"0","entries":[]},
 "nodes":[
  {"id":"n2","role":"holding","account":"asset:stock","line":"stock","unit":"cr","place":"aurora","item":"water","lot":null,"party":null,"in":"0","out":"4000","opening":"10000","closing":"6000"},
  {"id":"n4","role":"destination","account":"expense:goods","line":"cost-of-sales","unit":"cr","place":"aurora","item":"water","lot":null,"party":"vega","in":"4000","out":"0","opening":"0","closing":"0"}],
 "edges":[
  {"id":"f2","from":"n2","to":"n4","unit":"cr","amount":"4000","native":{"unit":"item:water","amount":"4"},
   "kind":"sell","place":"aurora","purpose":"guest-water","lot":null,"actor":"pilot-3","party":"vega",
   "firstMs":"900","lastMs":"900","count":"1","entries":["e42"],"evidenced":"4000","basis":{"allocated":"4000"}}],
 "sources":[
  {"unit":"cr","nature":"earned","line":"sales","amount":"6000","count":"1","entries":["e42"]},
  {"unit":"cr","nature":"opening","line":"stock","amount":"10000","count":"1","entries":["e1"]}],
 "ends":[
  {"unit":"cr","end":"held","line":"stock","amount":"6000","count":"1","entries":["e1"]},
  {"unit":"cr","end":"sold","line":"cost-of-sales","amount":"4000","count":"1","entries":["e42"]}],
 "origins":[
  {"id":"cr,opening,stock,water,aurora,,","unit":"cr",
   "origin":{"nature":"opening","line":"stock","word":null,"item":"water","place":"aurora","purpose":null,"party":null},
   "opening":"10000","added":"0","amount":"10000","count":"1","entries":["e1"],
   "ends":[
    {"end":"held","line":"stock","word":null,"item":"water","place":"aurora","lot":null,"purpose":null,"amount":"6000","count":"1","entries":["e1"]},
    {"end":"sold","line":"cost-of-sales","word":null,"item":"water","place":null,"lot":null,"purpose":"guest-water","amount":"4000","count":"1","entries":["e42"]}]}],
 "purposes":[
  {"id":"guest-water","parent":"aurora-station","title":"Water for guests","kind":"serve","level":"standing","known":true,"setMs":"0","begunMs":"900","older":false,"endsMs":null,
   "in":[
    {"nature":"cost-of-sales","word":null,"unit":"cr","item":"water","amount":"4000","native":{"unit":"item:water","amount":"4"},"places":[{"place":"aurora","amount":"4000","native":"4"}],"count":"1","entries":["e42"]},
    {"nature":"fees","word":null,"unit":"cr","item":null,"amount":"200","native":null,"places":[{"place":"aurora","amount":"200","native":null}],"count":"1","entries":["e42"]},
    {"nature":"sold","word":null,"unit":"item:water","item":"water","amount":"4","native":null,"places":null,"count":"1","entries":["e42"]},
    {"nature":"working","word":null,"unit":"ms","item":null,"amount":"3600000","native":null,"places":null,"count":"1","entries":["e43"]}],
   "back":[
    {"nature":"sales","word":null,"unit":"cr","item":"water","amount":"6000","native":{"unit":"item:water","amount":"4"},"places":[{"place":"aurora","amount":"6000","native":"4"}],"byOrigin":"0","goal":null,"count":"1","entries":["e42"]},
    {"nature":"guests","word":null,"unit":"metric:guests","item":null,"amount":"4","native":null,"places":null,"goal":"4","total":"4","wholeAmount":"4","wholeTotal":"4","wholeBefore":null,"lowered":null,"claimed":"0","count":"1","entries":["e44"]}],
   "lost":[],"unexplained":[],"into":[],"made":[],"moved":[],"waiting":[],"unpriced":[],
   "spent":{"unit":"cr","amount":"200","ends":[
    {"end":"used","line":"fees","word":null,"item":null,"place":null,"lot":null,"purpose":"guest-water","amount":"200","count":"1","entries":["e42"]}]},
   "full":[
    {"purpose":null,"unit":"cr","amount":"4000","count":"1","entries":["e42"]},
    {"purpose":"guest-water","unit":"cr","amount":"200","count":"1","entries":["e42"]},
    {"purpose":"guest-water","unit":"ms","amount":"3600000","count":"1","entries":["e43"]}],
   "forgone":[],"shared":{"unit":"cr","amount":"0","count":"0","entries":[]},"capital":"0","average":"0","holds":"0","ownMs":"3600000","fullMs":"3600000","result":"1800","perHour":"1800","perUnit":[{"metric":"guests","cost":"1050","result":"450"}],
   "whole":null,"range":{"low":"1800","high":"1800","gaps":[]},"span":"period","toDate":null,"verdict":"serves","because":"goal-reached","watch":null,
   "authority":{"revision":"1","status":"active","officer":"steward","authority":"vote-1","fromMs":"0","first":{"revision":"1","officer":"steward","authority":"vote-1","ceiling":"500000","fromMs":"0"},
    "ceiling":"500000","delegated":"0","charged":"200","committed":"0","remaining":"499800","direct":{"charged":"200","committed":"0"},"inPeriod":{"charged":"200","committed":"0"},"toOfficer":[],"exceptions":[]}}],
 "pilots":[
  {"pilot":"pilot-3","recordedMs":"3600000","idleMs":"0","notRecordedMs":"601200000","time":{"working":"3600000"},"purposes":[{"purpose":"guest-water","amount":"3600000","alone":true}],"back":"6000","cost":"4200","operator":[],"results":[{"unit":"metric:guests","amount":"4"}],"count":"3","entries":["e42","e43","e44"]}],
 "cuts":[
  {"by":"item","rows":[
    {"id":"water","back":"6000","used":"4000","lost":"0","unexplained":"0","result":"2000","capital":"6000","average":"6000","workMs":"0","count":"1","entries":["e42"]},
    {"id":null,"back":"0","used":"200","lost":"0","unexplained":"0","result":"-200","capital":"15800","average":"15800","workMs":"3600000","count":"2","entries":["e42","e43"]}]}],
 "findings":[],
 "attributed":[
  {"what":"costs","by":"purpose","unit":"cr","amount":"4200","known":"4200"}],
 "checks":[
  {"id":"every-credit-ends-once","holds":true,"left":"26000","right":"26000"}],
 "detail":{"refs":"8","rows":"20","ends":"10","apart":"1000",
  "edges":{"keeps":"place item lot purpose actor party","shown":"6","all":"6","rest":[]},
  "nodes":{"shown":"11","all":"11","rest":[]},
  "origins":"5","findings":"0"}}
```

| List | One row for each | To read it |
|---|---|---|
| `nodes` | account, with its place, item, lot and party | `in` and `out` are all that passed in the period. For a holding, `opening` + `in` − `out` = `closing`. A debt, goods of others and unidentified money stand as what is still owed. Every other node opens and closes at 0 |
| `edges` | pair of nodes, kind of event, place, purpose, lot, actor and party | `native` is what the credits stand for. `evidenced` is the part with a receipt, `basis` splits the amount by its basis |
| `sources` `ends` | unit, nature or end, and line | For each unit both lists have the same sum |
| `origins` | way in, item, place, purpose and party | `id` is what `--origin` takes. `opening` was there, `added` came in. `amount` is both and equals the sum of `ends`. Goods that are set aside in a pool stand there as `free` |
| `purposes` | purpose in the policy or in the journal. `unassigned` is what names none | See below |
| `pilots` | `actor` | `time` for each activity: `working` `travelling` `waiting` `idle` `offline`. `purposes` are those it worked for. `alone` means that nobody else is named in the entries of that purpose. `back` and `cost` are of the entries that name the pilot |
| `cuts` | `by` place, pilot, item and party | Each cut has the same `result` as the whole. `capital` is what the group has there at the end, at cost, and `average` what it had there on average over the period. A pilot has what lies in the places that the policy lists under the name of the pilot or below it. If it lists none, both are `null` and the amount stands with what names none. `id` is `null` for what names none |
| `findings` | leak, the largest share first | See below |
| `attributed` | `costs`, `hours`, `sales`, `trips` and `assets` | How much of it is `known`: costs and hours that name a purpose, sales to a party of a known kind, trips that name a `ship`, and the cost of ships, machines and buildings of a kind whose `use` the books name |
| `checks` | sum that must meet | [Checks](flows.md#checks) |

| Also | Meaning |
|---|---|
| `entries` `corrections` | Entries that took effect in the period, and how many of them correct an older one |
| `undated` | Entries without a time. They are in no amount, but they can make a verdict `unknown` |
| `statement` | The statement whose verdicts were taken with `--statement`: the hashes of its `journal` and `policy`, how many purposes it `judged`, and for how many its range was `wider` than the one found here. `narrower` lists each `purpose` for which this report finds a wider end itself, with the `low` and `high` of the statement: one of the two reports is wrong. `null` without that option: the verdicts are provisional. [One verdict in both reports](flows.md#one-verdict-in-both-reports) |
| `pools` `materiality` `limits` | What the policy says and this report used. `pools` is one average cost for each `place`, or for the whole `entity`. `perHour` is `null` if the policy asks for nothing. Where the report looks back, each period before it is `lookBackMs` long: as long as this one, and at least 7 days |
| `detail` | The limits of this print, and what it joined: `edges.keeps` names what still sets two edges apart, `rest` has the exact sums of what is not shown |
| `count` | All entries behind a row. `entries` lists the largest of them, 8 unless `--refs` says more |

| `role` | Meaning | `end` | Where it finished |
|---|---|---|---|
| `source` | Revenue, funding, debt, extraction or purchase outside the faction | `held` | Cash, stock, unfinished jobs, plant, claims |
| `holding` | Something the faction still controls | `sold` `used` `made-into` | Released against a sale, consumed, or turned into a product |
| `destination` | Where value leaves for good | `given` `taxed` `paid-out` `settled` | Given away, owed to an authority, gone to owners or lenders, paid back |
| | | `wasted` `idle` `offline` | Used up for nothing, hours without work |
| | | `lost` `unexplained` | Destroyed, not yet known |
| | | `achieved` `claimed` `imputed` | Results shown, results only told, use only assumed |
| | | `returned` `overdrawn` `pooled` | Only for one origin or in a trace: went back, filled a hole, went into the common purse |

| `nature` of a source or origin | |
|---|---|
| Credits | `opening` `contributed` `lent` `owed` `earned` `granted` `recovered` `gained` `bought` `paid` |
| Goods | `opening` `bought` `mined` `made` `salvaged` `looted` `received` `custody` |
| Hours, use by the operator, results | `available` `budget` `measured` |
| Any | `unexplained` `overdrawn` `rest` |

### A purpose

| Field | Meaning |
|---|---|
| `in` `lost` `unexplained` | What ended in its name: used, lost, not known. `nature` is the line of the statement for credits, the end for goods and the activity for hours, and `word` is the detail after it, such as `rent` in `other-costs`. `byOrigin` is the part whose entry names no purpose: it stands here [because the goods or the lot were its own](flows.md#costs-that-name-no-purpose). `way` says if an unexplained amount came `in` or went `out`, and `settled` how much of it was explained after the end |
| `back` | What came back: credits, and results in their own unit against `goal`, which is `null` if none above zero was set. `total` counts from the first entry, `whole…` adds the children, `claimed` is only told. `wholeBefore` was reached in the period before, for as many days, and is `null` if the books begin later. `lowered` is how far the goal is below that. `byOrigin` is as in `lost` |
| `into` | Credits it put into jobs, trips and buildings |
| `made` `moved` | Goods it brought onto a shelf, and ships and buildings it put into service, with what they cost. Goods it carried to another place. `restsOn` names units without a price inside |
| `waiting` | What is open. `side` is `ours`, `owed-to-us`, `owed-by-us`, `promised` (what the group is to pay or deliver), `expected` (claimed and not booked, such as from an insurer), `at-risk` or `unknown`. An amount below zero: more came back, or was released, than the books ever sent or promised. `settled`: how much of the amount was paid, came back or was released after the end and was known by the cutoff. Findings ask about the rest. `atLeast`: it was there when the books were opened, so it has waited since `sinceMs` or longer |
| `spent` | Where everything ended that it put in |
| `full` | Whose money, hours and tokens are in what ended in its name |
| `unpriced` | The same for goods without a price and for what friends took off |
| `forgone` | [What others bid for the goods in it as they were](flows.md#goods-that-others-want), above what they stood at. `purpose` is who used, made or carried them |
| `shared` | [Its part of bills for several purposes](flows.md#a-bill-for-several-purposes) |
| `capital` `average` `holds` | What it put in and is still there at the end, [what stood with it on average](flows.md#what-it-ties-up) over the period, and what a running order or project holds that can still close its gap |
| `ownMs` `fullMs` `perHour` | Hours it worked. Hours behind what it sold, used and lost, [also those of others](flows.md#what-travels-with-the-goods). Its result for one of these |
| `result` `perUnit` | Credits back less used, lost and unexplained, and the same for one unit of each result |
| `whole` | The same sums with all that is below it, `forgone`, `shared` and `average` too. `null` without children. In its `goals`, `total` is what counts against the goal: all since the first entry or only the period, as `span` says. `before` is what `wholeBefore` is in `back` |
| `range` | The least and the greatest result that the `gaps` allow, each with its own `low` and `high`. `null` is no limit |
| `span` | What the verdict looks at. `start`: all since the first entry, for an order or a project. `period`: the period alone, for an initiative or a standing service |
| `toDate` | The sums of `whole` since the first entry, with their own `range`. `null` if `span` is `period`, or if nothing came before the period |
| `verdict` `because` | `pays`, `costs`, `serves` (it reached a goal in native units), `feeds` (its cost went on to others), `unfinished`, `quiet` or `unknown`, and [why](flows.md#how-a-purpose-is-judged) |
| `watch` | Only for a purpose that is to `defend`: [what happened where it stands](flows.md#a-watch). `places`, and how many there are. `before` and `now`, each with `ownMs`, `used`, `lost`, `unpriced`, `placeless` and `stake` |
| `setMs` `begunMs` `endsMs` | When its goal was set, its first entry, and the end of an order or a project |
| `older` | The work is older than the books: its sums start where the books start |
| `authority` | The revision in force, with its `status` `active` `paused` or `closed`, the first one, what was used of the ceiling, `toOfficer`, the cash that went to the officer who answers for it, and `exceptions` |

### A finding

```json
{"kind":"route-loss","purpose":"far-run",
 "place":null,"item":null,"lot":null,"party":null,"unit":"cr","amount":"60000",
 "share":{"of":"fuel","amount":"90000"},"weight":"5129","cases":"1","sinceMs":"39600000","atLeast":false,"timeMs":"0","stillRunning":"0","span":"period","count":"2","entries":["far-fuel","spice-sold"],
 "asks":"Why does this route burn more fuel than it brings home?"}
```

| `kind` | Has also |
|---|---|
| `loss` `waste` | `cause`. In credits also `native`, and for a loss `recovered`. `purposes` with the part of each, if more than one bears it |
| `unexplained` | `way`, and in credits `native` |
| `below-zero` `crossed-trades` | `native` |
| `idle-time` | `pilots` |
| `still-stock` | `native`, and for goods declared for use `forUse` |
| `idle-asset` | `lots`: at most ten ships or machines, each with its cost and `sinceMs`, the time of its last use |
| `unfinished-job` `late-shipment` `old-claim` `overdue-debt` `overdue-promise` | `what`: its line, such as `loans` or `payables`. `seenMs` `dueMs` `longestMs` `pastLimit`, and for a claim `givenUp`: what was written off or stands behind an allowance, and is not in the amount |
| `route-loss` `losing` `goal-missed` `no-result` | `span`, and `timeMs` if it is in credits. `stillRunning`, but not for `no-result`: how much of the amount belongs to unfinished orders below it. `goals` for a missed goal. `shared` for the first two: the part of its cost that stays if it stops |
| `unproven-result` | `span` `goals` |
| `unpriced-input` | `span`. `unpriced`: the units, each with a `quote` if there is one. `breakEven` if it is one item |
| `friend-price` | `span` `result` `withoutIt` `noAsk`. `unpaid`: how much of the amount the friends had not paid by the cutoff, without what is given up or past its limit |
| `friend-owes` | `span` `result` `withoutIt` `parties` |
| `only-with-help` | `span` `result` `withoutIt`, and `help` by `nature`: `support`, `grants`, or `recoveries` above its own losses |
| `better-as-it-was` | `span` `result` `withIt`. `goods`: each `item` with its amount and the best bid as `quote` |
| `loss-elsewhere` | `span` `result` `withIt` `purposes`: where the losses stand |
| `unknown-party` | `parties` `unpaid` `unjudged` |
| `no-evidence` `same-receipt` `no-time` `late-receipts` `no-purpose` | `unjudged`: the purposes whose verdict this leaves open, unless it counts hours. `costsOfOthers` for the first three: how much the costs of other purposes move if these entries never were |
| `uncertain` | `purposes` |
| `dear-make` `dear-fetch` | `native` `quote` `forgone` |
| `low-per-hour` | `span` `timeMs` `perHour` `least` |
| `officer-paid` | `timeMs` `perHour` |
| any, joined | `rest`, and none of the others. `cases` says how many. `purpose`, `place` and so on are what all of them share |

These keys are left out where they do not apply. The same holds for `merged`, the number of rows that a last row `rest` stands for. Every other key is always there. A `quote` is the best fresh `ask`, or in `better-as-it-was` the best `bid`: its `side`, `place`, `price`, `depth` in units and `atMs`. `result`, `withoutIt` and `withIt` are what the purpose earned, without the amount and with it. `null` is no limit. `atLeast` is as in `waiting`.

| `share.of` | The amount is a part of |
|---|---|
| `everything-put-in` | all of its unit that was there or came in, and what the books missed |
| `all-stock` `all-in-service` | the cost of all stock, or of all ships and machines |
| `cost-of-the-purpose` `cost-of-these-purposes` `fuel` | what the purpose used and lost, what all purposes used and lost that bear it, or the fuel and freight in it |
| `cost-with-these-losses` `cost-with-what-others-bid` | the cost of the purpose with the amount added |
| `all-that-came-back` | all credits that came back to the purpose |
| `charged-to-the-purpose` `budgets-and-own-charges` | all that was ever charged to the purpose or promised for it, or the ceilings it handed down and its own charges |
| `all-that-was-used` `all-costs` `all-cash-paid` | what all purposes used in credits. With what was bought without a purpose and still lies unused. Or all cash that was paid |
| `time-worked` `time-online` | the hours of all pilots |
| `sales` `sales-and-favors` `sales-and-costs` | what was sold. With what friends gave below the price, or with all costs |
| `all-open-jobs` `all-goods-away` `all-open-claims` `all-noted-claims` `all-we-owe` `all-we-promised` `all-we-owe-and-promised` | everything of this kind that is open |
| `cost-of-making` `cost-of-fetching` `paid-for-these-goods` | what these goods cost |
| `asked-for-these-hours` | the hours times `limits.perHour` |
| `all-that-was-told` `all-entries` | shown and unshown results, or all entries of the period |

The share is never smaller than the amount. If so much came back that less than the amount is left, the amount stands there again.

### gaiap-trace/1

`gaiap flows … --trace ENTRY`, or `--origin`, `--end` and `--purpose`. `asked` repeats the question as `entry`, `origin`, `end` and `purpose`.

| Key | Meaning |
|---|---|
| `forward` | `nodes`, `edges` and `ends` of what was put in. `null` if the question only looks back |
| `backward` | `nodes`, `edges` and `origins` of what arrived. `null` if the question only looks ahead |
| `edges` | As above, but `amount` is the part that was asked about, and `of` is the whole edge |

### gaiap-change/1

`gaiap flows --compare FLOWS.json LATER.json`. A row has `before`, `after` and `change`. An amount is `null` if one of the reports did not list it. Both reports must be made with a statement, or both without one.

| Key | Meaning |
|---|---|
| `relation` | `restates` (same time), `next` (the period right after) or `later` |
| `a` `b` | `period`, its length `spanMs` and the number of `entries` of both reports |
| `result` | The change, and `parts` that sum to it. Each `part` is one of `restated` `started` `stopped` `regrouped` `quantity` `mix` `place` `price` `cost` or `other:LINE` |
| `sources` `ends` `cuts` | The rows of both reports side by side |
| `restated` | Closing amounts that are not the opening of the next report |
| `purposes` | `status` is `started`, `stopped` or `continued`. `lines` have the `effect` of each line on the result, and its `parts`. `made` has `costPerUnit` and `timePerUnit`. `folded` names lists that one of the reports had cut |
| `findings` | `status`: `new` `gone` `still`, or `not-listed-before` and `not-listed-after` if a report had cut its list. `rest` marks the row for all small ones of a kind |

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
  "parts":[{"item":"ore","place":"foundry","units":"200","brings":"32000"}],
  "fees":"10000","cost":"30000","brings":"56000","adds":"14000","raises":"13333","saves":"30000","loses":false}],
 "openings":[{"item":"plate","place":"aurora","price":"1200","left":"100","units":"100","first":"70000","hoursMs":{"hauler":"144000000"},
  "gain":"50000","each":"500","perHour":"1250","above":"20000","ends":"bid"}]}
```

| Field | Meaning |
|---|---|
| `usual` | What a ship hour usually earns, by kind of ship, as you gave it |
| `prices` | One unit of each good and place that a quote or a way names, by `item` and `place`. `gets`, `full` and `brings`, and `outside` when you ask for units |
| `amount` | For all units but the `short` ones. `null` if nobody can give any |
| `steps` | Where the units come from: `ask`, a way, or in `brings` `bid`, `sold` and `gets`. They add up to the units and to the amount |
| `chain` | All that is bought and done for it. `units` are rounded up, `amount` holds credits only. In `full` the rest of the amount is the worth of the hours |
| `crafts` | `count`: jobs. `raises`: what comes out ÷ what goes in, in parts of 10,000. `adds`, `raises` and `saves` are `null` if a price is missing |
| `openings` | `first`: credits before the bid pays. `hoursMs`: by kind of ship. `ends`: `bid`, `credits`, `most of WAY`, `ITEM at PLACE` or `price` |
