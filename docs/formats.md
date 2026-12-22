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
| `ways` | `[{"id":"mine-ore","gives":{"item":"ore","place":"foundry","units":"20"},"needs":[{"item":"fuel","place":"quarry","units":"4"}],"fees":"0","ship":"hauler","hoursMs":"14400000","most":null}]`: how you can get a good, one run each. A trip that carries is a way too: it needs the good in one place and gives it in another. `needs` and `fees` are always there, even `[]` and `"0"`. `most`: units per turn |
| `keep` | `[{"item":"water","place":"aurora","units":"10"}]`: the stock to be ready with. Without it, the opening stock |
| `reserve` | The free credits you want to keep |
| `turnMs` | The length of one turn of the wheel. Without it, the period |
| `target` | `{"title":"Second Foundry","price":"48000000"}`: what you save for |
| `haircut` | Taken off the mean price that outsiders paid, in parts of 10,000. `2000` if it is missing |
| `limits.unexplained` | The gap that the books may have, in parts of 10,000 of all credits received and paid. `100` if it is missing |

## gaiap-statement/1

What `gaiap close` prints. [Statement](statement.md) explains every line and shows how to read it. The [schema](../schema/statement-v1.schema.json) lists every field, and no other one is ever printed.

This is the sale above, closed with the policy above. The opening `e1` put 100 cr into the treasury and ten water for 100 cr on the shelf. Rows and fields are left out here, but every value is the one that the program prints.

```json
{"format":"gaiap-statement/1","entity":"lantern","source":"books","epoch":"s1","status":"provisional",
 "reasons":[{"reason":"an-open-item-could-change-a-decision","count":"2","names":["d1","d2"]}],
 "period":{"fromMs":"0","toMs":"604800000","knownByMs":"691200000"},"prior":null,
 "rules":{"issuedMs":null,"prior":null,"standard":"0.3","entries":"4","repeats":"0","refs":"20","rows":"all","pools":"place","materiality":"10000",
  "limits":{"freshMs":"86400000","idleMs":"604800000","lookBackMs":"604800000","reason":null}},
 "position":[
  {"line":"stock","element":"asset","unit":"cr","opening":"10000","closing":"6000","gross":"6000","contra":"0","prior":null,
   "basis":{"observed":"10000","agreed":"0","allocated":"-4000","estimated":"0","asserted":"0","unexplained":"0"},"evidenced":"6000","count":"2","entries":["e1","e42"],
   "detail":[{"account":"asset:stock","place":"aurora","item":"water","lot":null,"purpose":null,"actor":null,"party":null,"opening":"10000","debits":"0","credits":"4000","closing":"6000","entries":["e1","e42"]}],
   "within":[{"part":"supply","amount":"6000"},{"part":"sale","amount":"0"}]}],
 "performance":[
  {"line":"sales","element":"revenue","unit":"cr","group":"revenue","repeats":true,"repeatsBy":"chart","before":null,"amount":"6000","related":"0","unknown":"0","prior":null,
   "detail":[{"account":"revenue:goods","place":"aurora","item":"water","purpose":"guest-water","actor":"pilot-3","party":"vega","amount":"6000","entries":["e42"]}]}],
 "result":{"repeatable":"1800","once":"0","net":"1800","withoutFriends":"1800","friends":{"deals":"0","stays":"0","favors":"0"}},
 "cash":[{"activity":"operating","line":"sales","amount":"6000","in":"6000","out":"0","entries":["e42"]},{"activity":"operating","line":"fees","amount":"-200","in":"0","out":"200","entries":["e42"]}],
 "liquidity":{"opening":"10000","operating":"5800","investing":"0","financing":"0","unidentified":"0","brought-in":"0","closing":"15800","free":"15800","restricted":"0","lowest":{"amount":"10000","atMs":"0"}},
 "equity":[{"line":"opening","amount":"20000","entries":["e1"]},{"line":"result","amount":"1800","entries":["e42"]},{"line":"closing","amount":"21800","entries":["e1","e42"]}],
 "resources":[
  {"item":"water","place":"aurora","use":"supply","opening":"10","in":{"bought":"0","mined":"0","made":"0"},"out":{"sold":"4","used":"0","missing":"0"},"moved":"0","closing":"6",
   "states":{"free":"6","reserved":"0"},"counted":null,"difference":null,"cost":"6000","earned":"6000","released":"4000","unpriced":"0","entries":["e1","e42"]}],
 "replacement":null,
 "outcomes":[{"purpose":"guest-water","metric":"guests","goal":"4","achieved":"4","missing":"0","state":"reached","cost":"4200","entries":["e44"]}],
 "counts":[{"unit":"item:water","place":"aurora","lot":null,"kept":"free","books":"6","counted":null,"state":"missing","entries":[]}],
 "verdicts":[{"id":"earned","asks":"Did the period add to net assets?","unit":"cr","span":"period","value":"1800","friendly":"0","low":"-20000","high":"2000","bar":"0","answer":"yes","atLow":"no","atHigh":"yes","firm":false,"doubts":"2"}],
 "doubts":[
  {"id":"d2","kind":"uncounted","unit":"item:water","amount":"6","worth":"6000","place":"aurora","item":"water","material":true,"why":"turns",
   "shifts":[{"verdict":"earned","low":"-6000","high":"0","fewer":"0","more":"0","stuck":"0","wakes":null,"takes":[]},{"verdict":"solvent","low":"-6000","high":"0","fewer":"0","more":"0","stuck":"0","wakes":null,"takes":[{"thing":"t1","amount":"6000"}]}],"needs":"a first count"}],
 "things":[{"id":"t1","line":"stock","item":"water","place":"aurora","lot":null,"party":null,"amount":"6000"}],
 "notes":[{"about":"evidence","kind":"count","side":"missing","unit":"cr","amount":"21800","count":"2","oldestMs":null,"needs":"a first count","entries":[]}],
 "trial":[{"account":"asset:stock","unit":"cr","element":"asset","line":"stock","opening":"10000","debits":"0","credits":"4000","closing":"6000","count":"1","entries":["e42"]}],
 "checks":[{"id":"assets-equal-claims","holds":true,"left":"21800","right":"21800","parts":"2","failing":"0","fails":[]}]}
```

Nobody counted the purse or the shelf, so the page is `provisional`: it earned 18 cr if both are there, and lost 200 cr if both are empty.

| Section | One row for each | To read it |
|---|---|---|
| `period` `prior` | | The two periods. `prior` is `null` if the policy names none |
| `rules` | | Everything that the numbers depend on: hashes of `journal` and `policy`, number of `entries`, lines that came twice (`repeats`), the version of the `standard`, `pools`, `materiality`, `limits`, the size of the page (`refs`, `rows`), `issuedMs`, and the hash and status of the prior report |
| `status` `reasons` | Reason | [Status](statement.md#status) |
| `position` | Asset, liability and part of net assets | [Position](statement.md#position) |
| `performance` `result` | Line of revenue and cost | [Performance](statement.md#performance) |
| `cash` `liquidity` `funds` | Activity and line, and restricted fund | [Cash](statement.md#cash) |
| `equity` `instruments` `outsiders` | Step from opening to closing, and kind of share | [Net assets](statement.md#net-assets) |
| `resources` `custody` | Item and place | [Goods](statement.md#goods) |
| `values` `rates` `jobs` | Item, place with bids, open job | [What would the goods bring?](statement.md#what-would-the-goods-bring) |
| `replacement` | | `null` with a note until the schedule of section [500](../STANDARD.md#500--statement-of-replacement-and-growth) is joined |
| `purposes` `places` `parties` `outcomes` `members` `hours` `effort` | Order or program, place, party, goal, pilot | [Purposes, places and parties](statement.md#purposes-places-and-parties) |
| `friends` `trust` `dear` `favors` | Deal, party or thing | [Friends and strangers](statement.md#friends-and-strangers) |
| `open` `ageing` | Contract, and kind of contract | [Open contracts](statement.md#open-contracts) |
| `counts` | Unit, place and lot | [Counts](statement.md#counts) |
| `public` | Metric and subject | [Public totals](statement.md#public-totals) |
| `verdicts` `doubts` `things` `late` | Question, open item, thing that can be lost once | [Status](statement.md#status) |
| `notes` `lists` | Fact that a sum would hide, and topic | [Notes and lists](statement.md#notes-and-lists) |
| `trial` | Account and unit, also hours, goods and registers | `opening` + `debits` − `credits` = `closing`. All `debits` equal all `credits` |
| `checks` | Identity | [Checks](statement.md#checks) |

| In every row | Meaning |
|---|---|
| `element` | `asset`, `liability`, `equity`, `revenue` or `expense`. In `trial` also `held`, `in`, `out`, `custody`, `time`, `operator`, `outcome` and `register` |
| `account` and the six dimensions | In `detail`: the cell. A row that stands for many has `"account":null` and their number in `merged` |
| `prior` | `then`: known when the prior report was made. `now`: known today |
| `basis` `evidenced` `count` `entries` | [What stands behind a number](statement.md#how-the-parts-hold-together) |

| `line` of goods, hours and registers in `trial` | Account |
|---|---|
| `free` `reserved` `in-transit` `in-job` `in-service` `with-others` | `held:free` `held:reserved` `held:transit` `held:job` `held:service` `held:away` |
| `opening` `bought` `mined` `made` `salvaged` `looted` `received` `unexplained-gain` | `in:opening` and so on. A gift is `in:given`, a surplus `in:found` |
| `sold` `used` `made-into` `lost` `given` `unexplained-loss` | `out:sold` and so on. What went into a product is `out:spent`, what is missing `out:missing` |
| `held-for-others` `owed-to-owners` | `held:custody` `custody:owner` |
| `available` `working` `travelling` `waiting` `idle` `offline` | `time:available` `time:work` `time:travel` `time:wait` `time:idle` `time:offline` |
| `budget` `spent` `imputed` | `operator:budget` `operator:spent` `operator:imputed`: credits of the model that flies |
| `measured` `achieved` `claimed` | `outcome:measured` `outcome:achieved` `outcome:claimed` |
| `holders` `outstanding` | `holder:register` `holder:outstanding` |
| `open-work` `committed` `promised` `claimed` `exposed` `due` `service-left` `counted` `not-counted` `commitments` | `memo:open` `memo:committed` `memo:promised` `memo:claimed` `memo:exposed` `memo:due` `memo:life` `memo:counted` `memo:unknown` `memo:contra` |

What the policy adds for this page:

| Field of `gaiap-policy/1` | Meaning |
|---|---|
| `limits` | `freshMs`: how old a count or a price may be, a day if it is missing. `idleMs`: how long an open contract may rest, 7 days if it is missing. `perHour` is for `flows`. A longer limit needs a `reason` |
| `parties` | The kind `unknown` says openly what a missing party says silently |
| `places` | A locker or ship that belongs to a pilot stands below the place with the name of the pilot. Without one nobody knows what the pilot holds |
| `quotes` | Offers of independent parties only. `ask` offers to sell, `bid` to buy. What others paid for the same thing at that time may stand as a `bid`. A quote that a friend's price was tested against stays in the policy as long as the goods are held |
| `public` | `{"subjects":[{"id":"faction:lantern","actor":null,"place":null}],"ships":["hauler"],"bridge":[{"subject":"faction:lantern","metric":"ore_mined","why":"own-account","amount":"5"}]}`: whose counters to state, which items are ships, and what only the issuer knows about the difference |

### gaiap-comparison/1

What `gaiap close --compare a.json b.json` prints. [Compare two statements](statement.md#compare-two-statements) explains the parts and their order.

| Field | Meaning |
|---|---|
| `entity` `epoch` `relation` `a` `b` | Which two pages |
| `order` | The parts in the order in which they are taken: `altered` `restated` `method` `started` `stopped` `quantity` `mix` `place` `price` `cost` `other` |
| `measures` | One row for each `measure`: `from` + all `amount` of its `parts` = `to` |
| `lines` | One row for each `section` and `line` |
| `sales` `margin` `stock` | One row for each `item` |
| `checks` | As above |

### gaiap-check/1

What `gaiap close --check page.json` prints: `statement` (the hash of the page), `entity`, `holds`, `says`, `status`, `reasons` and `checks`. [Checks](statement.md#checks) says what they mean.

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

```json
{"format":"gaiap-verdict/1","statement":"sha256:…","entity":"lantern",
 "public":[{"file":"players.ndjson","build":"2026-12-21-041345","sha256":"…"}],
 "claims":[
  {"id":"c1","path":"public/trades_completed","says":"1","verdict":"verified","low":"1","high":"1",
   "reads":[{"file":"players.ndjson","field":"stats.trades_completed","before":"40","after":"41"}],
   "assumes":["counter-counts-only-this","roster-complete"],"theorem":"verdict.exact","histories":[]},
  {"id":"c2","path":"position/cash/closing","says":"15200","verdict":"undetermined","low":"0","high":null,
   "reads":[],"assumes":[],"theorem":"verdict.undetermined",
   "histories":[{"name":"A","claim":"15200","facts":["no private payment"]},{"name":"B","claim":"0","facts":["a private payment of 152 cr"]}]}],
 "coverage":[{"line":"sales","amount":"6000","verified":"6000","bounded":"0","undetermined":"0","contradicted":"0","unavailable":"0"}]}
```

| `verdict` | True of every history that fits the public files |
|---|---|
| `verified` | The claim holds in all of them |
| `contradicted` | The claim holds in none of them |
| `bounded` | The claim holds in some, and the files force the amount into `low` to `high` |
| `undetermined` | The claim holds in some and not in others, and the files give no bound. `histories` shows one of each. |
| `unavailable` | The files that would decide it are missing, late or unreadable |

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
