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

```json
{"format":"gaiap-statement/1","entity":"lantern","source":"books","epoch":"s1","status":"provisional",
 "period":{"fromMs":"0","toMs":"604800000","knownByMs":"691200000"},"prior":null,
 "rules":{"standard":"0.3","policy":"sha256:…","journal":"sha256:…","entries":"182"},
 "position":[
  {"line":"stock","element":"asset","opening":"10000","closing":"6000","entries":["e1","e42"],
   "basis":{"observed":"10000","agreed":"0","allocated":"-4000","estimated":"0","asserted":"0","unexplained":"0"},
   "detail":[{"place":"aurora","item":"water","lot":null,"purpose":null,"actor":null,"party":null,"opening":"10000","closing":"6000","entries":["e1","e42"]}]}],
 "performance":[
  {"line":"sales","element":"revenue","amount":"6000","prior":null,"repeats":true,"entries":["e42"],"basis":{"observed":"6000"},
   "detail":[{"place":"aurora","item":"water","lot":null,"purpose":"guest-water","actor":"pilot-3","party":"vega","amount":"6000","entries":["e42"]}]}],
 "result":{"repeatable":"1800","once":"0","net":"1800"},
 "cash":[{"activity":"operating","line":"sales","amount":"6000","entries":["e42"]},{"activity":"operating","line":"fees","amount":"-200","entries":["e42"]}],
 "equity":[{"line":"opening","amount":"20000","entries":["e1"]},{"line":"result","amount":"1800","entries":["e42"]},{"line":"closing","amount":"21800","entries":[]}],
 "resources":[
  {"item":"water","place":"aurora","opening":"10","in":{"bought":"0","mined":"0","made":"0","found":"0"},"out":{"sold":"4","used":"0","spent":"0","lost":"0","missing":"0"},
   "moved":"0","closing":"6","counted":"6","difference":"0","cost":"6000","unpriced":"0","entries":["e1","e42"]}],
 "replacement":[
  {"purpose":"guest-water","place":"aurora","verdict":"draws-on-capital","restoreCost":"5600","collections":"5200","surplus":"-400","binding":{"item":"water","place":"aurora","need":"4","have":"0","byMs":"700000000"},"entries":["e42"]}],
 "outcomes":[{"purpose":"guest-water","metric":"guests","achieved":"4","goal":"4","cost":"4200","entries":["e42"]}],
 "public":[{"metric":"trades_completed","subject":"faction:lantern","fromMs":"0","toMs":"604800000","amount":"1","entries":["e42"]}],
 "notes":[{"kind":"unidentified","line":"unidentified","amount":"800","count":"1","oldestMs":"400","entries":["e17"],"needs":"receipt or counterparty"}],
 "checks":[{"id":"assets-equal-claims","holds":true,"left":"21800","right":"21800"}]}
```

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
