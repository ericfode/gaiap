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

`at` fills in each end's missing dimensions, for the dimensions that the end's account takes. `clears` names the unidentified amount that a move resolves, as `<entry>:<move index>`.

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
 "quotes":[{"item":"water","place":"aurora","side":"ask","price":"1400","depth":"5","atMs":"604000000"}],
 "baseline":null,"public":null}
```

| Field | Choices |
|---|---|
| `level` | `initiative`, `project`, `order`, `standing` (section 1000) |
| `aim` | `earn` `make` `move` `build` `defend` `serve` `explore` `support` |
| `parties.kind` | `self` `member` `related` `independent` `autonomous` `authority` |
| `pools` | `place` (default) or `entity`: the scope of moving average cost |
| `uses.designation` | `supply` or `sale` |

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

The same edges answer *where did it go* and *what came of it*.

```json
{"format":"gaiap-flows/1","entity":"lantern","source":"books","epoch":"s1",
 "period":{"fromMs":"0","toMs":"604800000","knownByMs":"691200000"},
 "nodes":[
  {"id":"n3","role":"holding","account":"asset:stock","line":"stock","unit":"cr","place":"aurora","item":"water","lot":null,"party":null,"opening":"10000","closing":"6000"},
  {"id":"n9","role":"destination","account":"expense:goods","line":"cost-of-sales","unit":"cr","place":"aurora","item":"water","lot":null,"party":"vega","opening":"0","closing":"0"}],
 "edges":[
  {"id":"f12","from":"n3","to":"n9","unit":"cr","amount":"4000","native":{"unit":"item:water","amount":"4"},
   "kind":"sell","place":"aurora","purpose":"guest-water","lot":null,"actor":"pilot-3","party":"vega",
   "firstMs":"900","lastMs":"900","count":"1","entries":["e42"],"evidenced":"4000","basis":{"allocated":"4000"}}],
 "ends":[{"end":"sold","line":"cost-of-sales","amount":"4000","entries":["e42"]},{"end":"held","line":"stock","amount":"6000","entries":["e1"]}],
 "origins":[
  {"origin":{"nature":"opening","item":"water","place":"aurora","purpose":null},"amount":"10000",
   "ends":[{"end":"sold","purpose":"guest-water","amount":"4000"},{"end":"held","purpose":null,"amount":"6000"}]}],
 "purposes":[
  {"id":"guest-water","parent":"aurora-station","title":"Water for guests","kind":"earn",
   "in":[{"nature":"cost-of-sales","unit":"cr","amount":"4000","entries":["e42"]},{"nature":"working","unit":"ms","amount":"3600000","entries":["e43"]}],
   "back":[{"nature":"sales","unit":"cr","amount":"6000","entries":["e42"]},{"nature":"guests","unit":"metric:guests","amount":"4","goal":"4","entries":["e42"]}],
   "made":[],"waiting":[{"what":"receivables","lot":"claim-1","party":"vega","unit":"cr","amount":"0","sinceMs":null,"entries":[]}],
   "lost":[],"unexplained":[],
   "result":"1800","perUnit":[{"metric":"guests","cost":"1050"}],"perHour":"1800","verdict":"pays"}],
 "findings":[
  {"kind":"route-loss","purpose":"borealis-run","place":null,"amount":"2600","share":{"of":"fuel","amount":"9000"},"entries":["e60","e61"],"asks":"Why does this route burn more fuel than it brings home?"}],
 "checks":[{"id":"every-credit-ends-once","holds":true,"left":"20000","right":"20000"}]}
```

| `role` | Meaning | `end` | Where a credit finished |
|---|---|---|---|
| `source` | Revenue, funding, extraction or purchase outside the faction | `held` | Cash, stock, unfinished jobs, plant, claims |
| `holding` | Something the faction still controls | `sold` `used` | Released against a sale, or consumed for a service |
| `destination` | Where value leaves for good | `lost` `taxed` `paid-out` `unexplained` | Destroyed, owed to an authority, given to owners or lenders, not yet known |

`verdict` of a purpose is one of `pays`, `costs`, `serves` (it has a goal in native units and no revenue target), `unfinished`, `unknown`.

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
