# From ecdysis to a statement

ecdysis runs a fleet and keeps its books in PostgreSQL. This page shows how its rows become a GAIAP statement, and what changes on the way.

```mermaid
flowchart TD
  DB[("ecdysis<br/>PostgreSQL")] -- "rows.sql<br/>one snapshot" --> R["rows.ndjson<br/>gaiap-ecdysis/1"]
  R --> I{{"importer<br/>with accounts.json"}}
  I --> E["events.ndjson<br/>gaiap-event/1"]
  I --> P["policy.json<br/>gaiap-policy/1"]
  I --> L["left-out.json<br/>what stays out"]
  E & P --> B{{"gaiap book"}}
  B --> J["journal.ndjson<br/>gaiap-ledger/2"]
  J --> C{{"gaiap close"}} --> S["statement<br/>gaiap-statement/1"]
  J --> F{{"gaiap flows"}} --> W["flows and outcomes<br/>gaiap-flows/1"]
```

| You want to | Go to |
|---|---|
| Try it, or export your own books | [Run it](#run-it) |
| Go on with the next export | [The next file](#the-next-file) |
| See why the two results differ | [One story, two books](#one-story-two-books) |
| Look up an account | [The mapping in short](#the-mapping-in-short) |
| Find the answer of an ecdysis report | [Where each report went](#where-each-report-went) |
| Write an importer | [Ten things to get right](#ten-things-to-get-right) |
| Know what each line of the export names | [The export](#the-export) |
| Publish single entries as `gaiap-ledger/1` | [One entry per posting group](#one-entry-per-posting-group) |

## Run it

The invented faction Lantern comes with four hours of rows, made by ecdysis's own code.

```sh
python3 examples/ecdysis/reference examples/ecdysis/lantern/rows.ndjson out lantern
gaiap book out/events.ndjson out/policy.json > out/journal.ndjson
gaiap close out/journal.ndjson out/policy.json > out/statement.json
gaiap flows out/journal.ndjson out/policy.json > out/flows.json
```

Your own rows come out of a reporting copy, or out of ecdysis with a login that can only read. The query changes nothing.

```sh
psql "$ECDYSIS_URL" -X -qAt -v ON_ERROR_STOP=1 -v FETCH_COUNT=10000 \
  -c "SET gaiap.epoch = ''" \
  -c "SET gaiap.books_ms = '1800000000000'" \
  -c "SET gaiap.from_ms = '1800000000000'" \
  -c "SET gaiap.until_ms = '1800014400000'" \
  -f examples/ecdysis/rows.sql > rows.ndjson
```

| Rule | Reason |
|---|---|
| `gaiap.books_ms` is the moment your books begin. The window goes from `gaiap.from_ms` up to, but not including, `gaiap.until_ms` | What was there before the books is the opening |
| Take full hours | Older sums are kept by the hour |
| Leave `gaiap.epoch` empty, which means all | An epoch is a version of the game. Balances run on across it |
| Keep the file to yourself | It names pilots, places, partners and plans. [Which columns](#the-export) |
| Refuse a file without its last line | The last line counts all others, so a cut file is noticed |

### The next file

Give the importer all files, old and new, in any order. It tells the old events again, word for word, and adds the new ones. `book` then writes only new entries.

```mermaid
flowchart LR
  A["first file<br/>56 events"] --> I{{"importer"}}
  B["second file"] --> I
  I --> E["134 events<br/>the first 56 unchanged"]
  E --> K{{"gaiap book<br/>--prior"}}
  O["old journal"] --> K
  K --> N["new entries only"]
```

```sh
python3 examples/ecdysis/reference examples/ecdysis/lantern/first-hour.ndjson out lantern
gaiap book out/events.ndjson out/policy.json > out/journal.ndjson
gaiap close out/journal.ndjson out/policy.json > out/first.json

python3 examples/ecdysis/reference examples/ecdysis/lantern/first-hour.ndjson examples/ecdysis/lantern/rows.ndjson out lantern
gaiap book --prior out/journal.ndjson out/events.ndjson out/policy.json > out/more.ndjson
cat out/more.ndjson >> out/journal.ndjson
gaiap close out/journal.ndjson out/policy.json --prior out/first.json > out/second.json
```

| Lantern | First hour, cr | The rest, cr | Together, cr |
|---|---:|---:|---:|
| Sold and earned | 145.00 | 172.00 | 317.00 |
| Cost of what was sold | −39.34 | −19.50 | −58.84 |
| Running costs | −15.35 | −39.98 | −55.33 |
| Insurance | | 200.00 | 200.00 |
| Result | 90.31 | 312.52 | 402.83 |

| Rule | Reason |
|---|---|
| Export every few days and keep every file | Rows leave the database after seven days. They go to an archive, which the importer does not read |
| Give every file the same `gaiap.books_ms` | Files of two books are refused |
| Let a window begin at least six days back, or where the books begin | A late receipt and a change by hand carry old dates |
| Windows may overlap. Holes between them are refused | Rows are joined by their keys. A posting that changed is refused |

What a file knows only as a sum, because the row is too old, is told as one change on the eve of the window. No receipt shows it. So what was lost stands as missing, and what came out of an order or a gift as found. If the window does not reach six days back, the importer asks for an earlier start instead.

### A receipt that comes late

A command was sent, the wallet fell, and the receipt came minutes later. What it explains gets the time at which it was seen.

```mermaid
flowchart LR
  A["1:20<br/>10.00 gone,<br/>nobody knows why"] ~~~ S["1:29<br/>command sent"] ~~~ B["1:30<br/>12.00 gone"] ~~~ R["1:35 receipt:<br/>a module for 12.00"]
  R == "GAIAP" ==> B
  R -. "ecdysis: the oldest<br/>open amount first" .-> A
```

| Case | In the books |
|---|---|
| The money went at 1:30, the module came at 1:35 | At 1:30 an advance of 12.00. At 1:35 the module for it |
| The module came first | At first a debt, then the payment |
| Two amounts fit | The one with the same amount, then the oldest |
| 10.00 was missing before the command was sent | It stays open. This command did not take it |
| The receipt names 15.00, and only 12.00 went | 12.00 explained. 3.00 paid and 3.00 found, unexplained |
| The receipt names 4 steel, and only 3 came | 4 bought, and 1 is missing |
| ecdysis cannot sort the receipt either | The amount stays open |

ecdysis leaves some late answers aside: about a sale, about an offer, about an offer that was called off, and about money that a pilot in space gave away, paid into the treasury or took from it. The importer reads them as if they had come in time.

```mermaid
flowchart LR
  S["3:00<br/>sell 5 ore"] ~~~ L["3:01<br/>15.00 came, 5 ore went,<br/>nobody knows why"] ~~~ A["3:02 answer:<br/>5 ore sold for 15.00"]
  A == "GAIAP" ==> L
  A -. "ecdysis" .-> X["not used"]
```

| Case | In the books |
|---|---|
| One reading between the command and the next look after the answer shows the money, and one shows the goods | The trade, at the earliest of these moments |
| Nobody has looked into the locker, the store or the treasury yet | The trade or the move too. `booked_before_seen` lists it until somebody looks |
| A reading shows more than the answer says | What the answer says. The rest stays open |
| The same, but the command is older than the books | Nothing from the answer. The trade may be in the opening |
| A reading shows less, or nothing | Nothing from the answer. What moved stays open, and `notes` counts it |

### A place that is counted for the first time

Nobody had looked, so the first count says what was there when the books began.

| The first count of a store | In the books |
|---|---|
| 40 water. 10 of them came in since the start | 30 water at the start, without a price |
| 40 water. 10 went out since the start | 50 water at the start |
| 4 water, although 10 came in | Nothing at the start, and 6 missing |
| 7 water in the locker of a pilot who joined later | The pilot brought them |
| 300.00 cr in a treasury, and the first look comes at most a day after the start | They were there at the start |
| The same, and the first look comes later | They were found. The amount stays open |

`booked_before_seen` lists two differences to ecdysis:

- What only the first count shows. ecdysis posts nothing when a store holds more than it thought.
- What ecdysis holds below nothing when the books begin. Such a place opens empty.

## One story, two books

Buying is not a cost. Pilot 2 had 40 fuel in the tank, bought 10 for 20.00 cr and burned 6.

```mermaid
flowchart LR
  subgraph GAIAP
    direction LR
    B1["paid<br/>20.00"] --> B2["50 units in the tank<br/>20.00"]
    B2 -- "6 burned" --> B3["cost today<br/>2.40"]
    B2 -- "44 left" --> B4["still ours<br/>17.60"]
  end
  subgraph ecdysis
    direction LR
    A1["paid<br/>20.00"] --> A2["cost today<br/>20.00"]
  end
```

The same happens to all goods. So the two results of the Lantern story differ, and every step is known.

| From one result to the other | cr |
|---|---:|
| Net income in ecdysis | 1,040.73 |
| Stock is not marked up to what others bid for it | −1,225.68 |
| Goods bought are stock until they are sold or used | 305.00 |
| A ship bought is an asset | 150.00 |
| Fuel bought is stock until it burns | 20.00 |
| Labor belongs to what the job made | 31.50 |
| Station upkeep and its variance at a quoted price | 140.00 |
| A missing box at a quoted price | 34.00 |
| Cost of the goods that were sold | −58.84 |
| Cost of the fuel that burned | −2.40 |
| Cost of the goods the station used up | −22.48 |
| Cost of the water that was given away | −9.00 |
| Result in GAIAP | 402.83 |

| What the faction holds | ecdysis, cr | GAIAP, cr | Why |
|---|---:|---:|---|
| Cash | 6,063.05 | 6,063.05 | |
| Money set aside | 20.00 | 20.00 | |
| Tax paid ahead | 25.00 | 25.00 | |
| Stock | 1,051.68 | 252.16 | ecdysis: at bids. GAIAP: at cost |
| Stations, facilities, ships | 20,310.00 | 20,406.00 | The ship counts, materials stand at cost |
| Together | 27,469.73 | 26,766.21 | |

| What happened | ecdysis | GAIAP |
|---|---|---|
| 500.00 cr paid into the treasury, and nobody has read the treasury since | On its way | In the treasury |
| A pilot with 14.00 cr loses a ship. The clone costs 5.00 and the game lifts the wallet to 100.00 | 86.00 insurance income | 91.00 help, 5.00 lost, and the cargo lost at cost |
| A store holds seven more ore than the books | Nothing | Seven ore found, unexplained |
| A new policy for seven days | A cost today | One seventh of it each day |
| A missing box | A cost at a quoted price | Missing until somebody explains it, outside the result |

### A trade

ecdysis books what moved. Who was on the other side stands in the answer to the command, or in the message about a fill. Pilot 2 buys 2 water that pilot 1 offered.

```mermaid
flowchart LR
  W["pilot 1<br/>2 water"] -- "same cost as before" --> H["hold of<br/>pilot 2"]
  P["pilot 2 pays<br/>29.40"] -- "the price, 28.00" --> Q["wallet of<br/>pilot 1"]
  P -- "1.40" --> T["the station:<br/>a cost"]
```

| Case | In the books |
|---|---|
| A pilot of ours, or an offer of the faction, was on the other side | One move that keeps its price. Nothing is earned |
| Only one of these two sides is in the file | A trade with nobody. `notes` counts it |
| Something goes back to the one we got it from, within a week | It was not bought. It leaves at the price it came for, and only the difference counts |
| One answer names two sellers | Two purchases. The tax is shared by price |
| The names and prices do not add up to what moved, or more goods moved than the only message says | One trade with nobody. `notes` counts it |
| The Galactic Reserve added a bonus | Support, on a line of its own |
| More or less money came than the price, and nobody says why | One sum. `notes` counts it |
| The name has a space or another odd sign | `Station Market` becomes `Station.20Market`. Two names never become one |
| A gift to a pilot who joined us only later | Given to an outsider. No move |

### An offer

When we offer to buy, the station takes the price and its sales tax at once. ecdysis counts only the price as waiting, and the tax as spent. In GAIAP both wait until goods come or the offer ends.

```mermaid
flowchart LR
  W["wallet"] -- "9 ore at 10.00<br/>and 4.00 tax" --> O["the offer<br/>94.00"]
  O -- "4 ore come:<br/>40.00 and 1.78 tax" --> S["stock<br/>41.78"]
  O -- "it ends" --> B["back in the wallet<br/>52.22"]
  O -. "only 52.00 come back:<br/>the tax was higher" .-> F["a fee<br/>0.22"]
```

| Case | In the books |
|---|---|
| It finds a taker at once | That part is a trade. The rest waits |
| It is filled in parts | Each part takes its share of the tax from the running total, and the last one takes the rest |
| It ends, and a little more or less comes back than the books hold for it | The game counts the tax in whole credits. Up to 1.00 for each part is a fee of that day, or less of one. More than that stays open |
| It ends before the message about its last part comes | What did not come back is missing. The message makes it the cost of those goods |
| Its price changes | What was filled before costs the old price, what is filled after it the new one. If no message comes, the sums say how many units are missing |
| One answer calls off all offers | It names none of them, so the oldest end first |
| Nobody saw it placed | It never uses the money of another offer. What it gives back is found |
| We offer goods | The same. What did not come back is missing until the message about the sale comes |

### A message

Some things happen without a command of ours. ecdysis keeps the messages about them and does not read them, so the money stays unexplained there.

```mermaid
flowchart LR
  O["we offer<br/>2 water for 28.00"] --> C["message:<br/>offer accepted"]
  C -- "28.00 came,<br/>2 water went" --> S["a sale to the pilot<br/>that the offer names"]
  B["message:<br/>pirate destroyed, 25.00"] -- "31.00 came" --> E["25.00 earned<br/>6.00 unexplained"]
```

| Case | In the books |
|---|---|
| A message or an answer states a bounty, a fare or the reward for a rescue | Earned, up to what came in |
| The money shows a few seconds earlier or later than the message | The same, if both sums are equal and not more than ten seconds apart |
| The goods show in one reading and the money in the next | One trade, at the first of the two moments |
| Another faction's pilot accepts our offer | A sale, a purchase, or a swap in which the new goods take the cost of the old ones |
| A pilot of ours accepts it | One move |
| Nothing is asked, or nothing is given | A gift. Ours is a cost. Theirs is contributed, no income |
| The offer sells safe passage | `revenue:service`. For the one who pays it is a fee |
| A ship that we ordered is ready | One asset, at all that was paid and supplied for it |
| The order is called off | What does not come back is waste |
| A launched drone or an outpost is destroyed | Lost at cost. With the outpost go its store and its buildings |
| Fuel comes from a stranger's ship | A gift |
| A message states more than the books show | `notes` counts it |

### A ship

In ecdysis a ship is a cost on the day it is bought, and its modules stay fitted for ever. In GAIAP it is there until it goes.

```mermaid
flowchart LR
  P["ship bought<br/>90.00"] --> S["one asset<br/>102.00"]
  M["module fitted<br/>12.00"] --> S
  S -- "sold for 100.00" --> A["loss 2.00"]
  S -- "lost" --> B["loss 102.00. A payout<br/>is on another line"]
  S -- "scrapped" --> C["module 12.00 in the locker,<br/>loss 90.00"]
  S -- "refitted" --> D["module 12.00 in the locker,<br/>ship 90.00"]
```

| Case | In the books |
|---|---|
| A pilot buys a ship | They fly it from then on. The old ship stays at the station with its modules |
| A switch of ships unloads the cargo | It lies in the locker |
| A scrapped ship, and the answer does not mention its modules | The modules are missing |
| A ship goes, and nobody saw it come | It was ours at the start, at an unknown cost, so all that a buyer pays is a gain. A pilot who joined later brought it |
| The game gives a pilot a new ship after a loss | Given, at an unknown cost |
| We buy a ship that the books still hold | The old one had left us unseen. It is missing, with its modules |
| The ship goes, and its insurance still runs | The rest of the premium is used up that day |

ecdysis tells one loss in up to three facts, each with a part of the money. GAIAP puts them together.

```mermaid
flowchart LR
  O["order<br/>self_destruct"] --> D(["one loss"])
  L["fact<br/>ship_lost"] --> D
  M["message<br/>player_died"] --> D
  D --> W["what: one ship<br/>and all in it"]
  D --> S["how much:<br/>as the message says"]
  D --> T["when: at the reading<br/>that shows it"]
```

| Case | In the books |
|---|---|
| The money shows in a reading beside, not more than ten seconds away | It belongs to the loss, if the sum is exactly what is still open |
| The same reading holds a bounty or a trade, and only the balance shows | Each in full. Where 2.00 went, 5.00 are earned and 7.00 are lost |
| More came or went than all messages say | The rest is unexplained |
| The message names no sums | The money keeps the word that ecdysis gave it |
| Two orders, two messages, or an order that was sent after the loss | Two losses |
| `self_destruct` in a fight | No loss yet. It only starts a countdown |
| The ship is captured | The ship and all in it, without a payout |
| The message says who did it: `killerName`, `captorUsername`, `attackerName` | The loss names that player. The game's own are `pirates`, `wildlife`, `npcs`, and `empire` for the police |
| A hazard, or an order of our own | The loss names nobody |

### A trip

ecdysis books what a pilot mines without a cost, and the fuel as a cost of the day. In GAIAP the goods cost what the trip cost.

```mermaid
flowchart LR
  F["burned and shot<br/>50.00"] --> T(["the trip"])
  T -- "lands with 24 ore<br/>and 16 gas" --> G["ore 30.00<br/>gas 20.00"]
  T -- "lands with nothing" --> C["a cost of 50.00"]
```

| Case | In the books |
|---|---|
| The goods leave the hold, the ship is lost, the pilot ends the round or gets another order | The trip has landed |
| Something it brought has a price, or it earned money | They share its cost by what they are worth. The rest of the goods take what is left, or have no price |
| A round brings nothing, and the one before it on that order did | A cost when it ends |
| The trip still runs at the end of the window | Its cost is open work, and `on_trips` lists its goods |
| It may have begun before the books, or nobody saw a cost | The goods have no price |
| Repairs, fees and insurance on the way | A cost of the period |

## The mapping in short

The importer walks through the rows once for every moment at which something new became known.

```mermaid
flowchart LR
  A["tie legs to<br/>their receipt"] --> B["pair legs:<br/>from, to"]
  B --> C["open<br/>the books"]
  C --> D["tell each<br/>receipt"]
  D --> E["count what<br/>was seen"]
  E --> F["correct<br/>the past"]
```

A name stands for every account that begins with it. The longer name wins. [accounts.json](../examples/ecdysis/accounts.json) has all of them in full, and an account that is not in it is refused.

**What the faction holds**

| In ecdysis | In GAIAP |
|---|---|
| `asset:pilot_wallet` | `asset:cash` at the wallet |
| `asset:faction_treasury`<br>`asset:treasury_clearing`<br>`asset:transfer_control_in:treasury`<br>`asset:transfer_control_out:treasury` | `asset:cash` at the treasury. Four accounts, one chest |
| `asset:cash:restricted_reserve` | `asset:cash` at `prior-cash`, money from before the books |
| `asset:transfer_control_in:fleet`<br>`asset:transfer_control_out:fleet`<br>`stock:gift_transit`<br>`stock:fleet_trade_transit` | No account. The receipts of both pilots become one `move` |
| `asset:escrow`<br>`asset:ship_buy_order_escrow`<br>`asset:shipping_escrow`<br>`asset:faction_mission_escrow`<br>`asset:ship_commission` | `asset:restricted`, a lot for each offer, shipment, mission or ship |
| `asset:tax_prepayment`<br>`asset:faction_tax_prepaid` | `asset:advance:tax` |
| `liability:payable:tax_and_bounty` | `liability:payable` |
| `asset:ppe:facilities`<br>`asset:ppe:bases`<br>`asset:ppe:owned_bases`<br>`asset:ppe_materials` | `asset:plant`, a lot for each facility and station |
| `stock:pilot_cargo`<br>`stock:ship_tank`<br>`stock:pilot_storage`<br>`stock:self_transfer`<br>`stock:lockbox`<br>`stock:bunker`<br>`stock:drone_bay` | `held:free` where it is, with its cost in `asset:stock` |
| `expense:ship_fitting`<br>`stock:drone_field` | `held:service`, with its cost in `asset:plant`. A fitted module and a launched drone are still ours |
| `stock:market_escrow`<br>`stock:faction_market_escrow`<br>`stock:commission_materials`<br>`stock:faction_mission_escrow` | `held:reserved`, a lot for each offer, ship or mission |
| `stock:shipping_transit` | `held:away`, a lot for each shipment |
| `stock:carried_freight` | `held:custody`. Goods of others, without a cost |

**Why it came or went**

| In ecdysis | Event | In GAIAP |
|---|---|---|
| `equity:opening_balance` | `open` | `equity:opening`. A pilot who joins later brings `equity:contributed` |
| `expense:market_purchase`<br>`expense:fuel_purchase`<br>`expense:player_trade`<br>`revenue:purchase_volume`<br>`revenue:player_trade_volume` | `buy` | `asset:stock`. A ship goes to `asset:plant` |
| `revenue:market_sale`<br>`revenue:player_trade`<br>`expense:cogs_volume`<br>`expense:player_trade_volume` | `sell` | `revenue:goods`, and the cost to `expense:goods` |
| `expense:exchange_or_service_fee` | `spend` | `expense:fee` |
| `expense:fuel_burn` | `use` | `expense:fuel`. On a trip `asset:wip`, then what it brings |
| `expense:combat_ammo`<br>`expense:consumables` | `use` | `expense:supplies`. On a trip the same as fuel |
| `expense:hull_repair`<br>`expense:prize_service`<br>`expense:crew_medical` | `spend` for money<br>`use` for goods | `expense:upkeep` |
| `expense:station_mro_volume` | `use`, estimated | `expense:upkeep:station` |
| `expense:facility_labor`<br>`expense:craft_input`<br>`revenue:crafting_output`<br>`revenue:consumable_yield` | `begin`, `spend`, `yield` | `asset:wip` while the job runs, then `asset:stock` |
| `revenue:extraction_volume`<br>`revenue:combat_salvage` | `yield` when a trip lands<br>`gain` without a trip | Stock at the cost of the trip, else without a price. From our own wreck: `revenue:recovery` |
| `revenue:mission_or_bounty`<br>`revenue:mission_reward`<br>`revenue:passenger_fare`<br>`revenue:salvage_scrap`<br>`revenue:exploration`<br>`revenue:arena_prize` | `earn` for money<br>`gain` for goods | `revenue:service`. Goods come in without a price. Salvaged ones come from a trip |
| `revenue:insurance_payout` | `collect` | `revenue:recovery`. What lifts a wallet to 100 cr is `revenue:grant` |
| `expense:insurance_premium` | `begin`, then `wear` | `asset:advance`, then `expense:premium` day by day |
| `expense:casualty_or_disposal`<br>`expense:mission_forfeit` | `lose` | `expense:loss` |
| `expense:tax_and_bounty`<br>`expense:mission_penalty`<br>`expense:shipping_debt`<br>`expense:passenger_refund` | `spend` | `expense:penalty` |
| `expense:crew_payroll` | `spend` | `expense:labor`. On a trip the same as fuel |
| `expense:ship_license`<br>`expense:faction_creation_fee` | `spend` | `expense:fee` |
| `expense:combat`<br>`expense:espionage`<br>`expense:personal_quarters` | `spend` | `expense:other` |
| `expense:citizenship_fee` | `begin` | `asset:restricted` until the empire decides |
| `equity:unattributed`<br>`revenue:unclassified`<br>`expense:unclassified`<br>`revenue:unclassified_volume`<br>`expense:unclassified_volume`<br>`revenue:faction_treasury_unattributed`<br>`expense:faction_treasury_unattributed`<br>`expense:station_mro_variance_volume`<br>`expense:lockbox_shrinkage_volume` | `gap` | `equity:unidentified`, until a receipt explains it. In the treasury or a store it names no pilot and no order: who looks did not do it |
| `expense:station_mro`<br>`expense:station_mro_variance`<br>`expense:lockbox_shrinkage`<br>`asset:inventory_lockbox`<br>`asset:ppe:facilities_materials`<br>`asset:ppe:bases_materials`<br>`equity:ppe_material_capitalization` | None | Units times a quoted price. Listed in `left-out.json` |

**The same account after another command**

| In ecdysis | After | Means |
|---|---|---|
| `expense:market_purchase` | `create_buy_order`, `modify_order` | Money set aside for an offer, not spent |
| `revenue:market_sale` | `cancel_order` | That money comes back. Nothing was sold |
| `expense:cogs_volume` | `create_sell_order`, `cancel_order`, `modify_order` | Goods offered, or taken back |
| `revenue:purchase_volume` | `modify_order` | The same |
| `expense:cogs_volume` | `accept_mission`, `complete_mission` | Goods handed over for the reward |
| `expense:cogs_volume` | `deliver` | Goods of others leave our hands |
| `expense:market_purchase` | `buy_listed_ship` | A ship, not stock |
| `revenue:market_sale` | `sell_ship_to_order`, `sell` | A ship, or wrecks sold to a yard |
| `revenue:mission_or_bounty` | `attack`, `hunt`, `engage`, `advance`, `stance`, `target`, `reload`, `retreat` | A bounty |
| `revenue:mission_or_bounty` | `deliver` | Pay for freight |
| `revenue:mission_reward` | `accept_mission` | Goods in trust. The game takes them back when the mission is dropped |
| `expense:casualty_or_disposal` | `jettison`, `scrap_ship` | Goods thrown away, or parts of a scrapped ship |
| `expense:casualty_or_disposal`, `revenue:insurance_payout` | `self_destruct` in a fight | Unexplained. Nothing is lost yet |
| `expense:hull_repair` | `install_mod`, `uninstall_mod`, `switch_ship`, `refit_ship` | A fee for fitting |

**The orders**

| In ecdysis | In the policy |
|---|---|
| `orders` | A purpose with its parent, its aim and its budget |
| `order_revisions` | Its revisions, each with its officer, from the moment it was activated |
| `ended_at_ms`, `withdrawn_at_ms` | Closed from then on. What the order did before stays right |
| A draft | Paused. No work belongs to it yet |

**What the receipts are worth**

| Basis in ecdysis | Basis in GAIAP |
|---|---|
| `cash_realized`, `internal_transfer`, `starter_capital`, `casualty_writeoff` | `observed` |
| `audit_adjustment`, `physical_variance` | `unexplained` |
| `station_mro_accrual` | `estimated` for units. Its credits are not booked |
| `nrv_mark` | Not booked |
| `v1_shadow_tap`, `v1_shadow_tap_inferred`, `rw_cash_accrual`, `rw_shadow_meter`, `test_balanced` | Refused. They are no books |

## Where each report went

`trial` and the like are parts of the statement. The parts of `gaiap flows` say so.

| You asked ecdysis for | Now read | New |
|---|---|---|
| Trial balance | `trial` | Opening, both sides and the entries behind every account |
| Balance sheet, stock list | `position`, `resources` | At cost. What others bid stands apart, in `values` |
| Income statement | `performance`, `result` | What can repeat and what cannot. Who paid: friends, strangers or the game |
| Cash flow, equity | `cash`, `funds`, `equity` | No line called variance. What nobody can explain has a line of its own |
| Suspense | `open`, `doubts`, `verdicts` | Goods and hours too, and which answers an open item could turn |
| Order economics, order tree | `purposes`, and `purposes` of the flows | All that went in, what came back, what was lost, and a verdict |
| Pilot hours, rates | `hours`, and `pilots` of the flows | Hours add up to the period. Time nobody recorded is shown |
| Supply flows | `edges` and `origins` of the flows | Real moves with their entries, never a rate from the settings |
| Profit of a station | `places` | Every hold, locker and wallet too |
| Wealth | `liquidity`, `values`, `members` | Cost, price and debt are never added up |
| Fights | `outcomes`, and `purposes` with the aim `defend` | A loss in full, insurance on another line |
| Replay with new rules | Run `gaiap book` again | The old entry stays, and the correction says when it became known |
| Replacement, days of supply, too much at one place, supply targets | Section 500 of the [standard](../STANDARD.md) | See [not done yet](#not-done-yet) |

## What stays out

`left-out.json` lists it, so that nothing disappears.

| Part | Holds | Why |
|---|---|---|
| `estimates` | Credits that ecdysis made from a quoted price | No receipt says them |
| `stations` | Rent and guest income by station | ecdysis keeps sums by the hour and no receipts |
| `rent_owed` | What the last warning of each station says that we owe. `null` if it names no sum | ecdysis books no rent |
| `not_recorded` | Columns that are zero in every row, such as tokens | A zero here means that nobody measured |
| `booked_before_seen` | Money and goods that a receipt or a first count shows and ecdysis posts later, twice, at the wrong station or never | The two books differ by them at the end |
| `held_back` | Reserves and floors of an account | A plan. Nothing moved |
| `renamed` | Old amounts that ecdysis sorted under another account, too old for any file | They reached no wallet and no store, and no row says which entry it was |
| `price_levels` | How many offers were ours, the station's, a stranger's or from a list that was cut short | Our own and cut lists are no price |
| `on_trips` | Goods that a pilot has won, on a trip that still runs | They get their cost when it lands |
| `unfinished_jobs` | Jobs that go on after the window | Their goods and money are still tied up |
| `versions`, `books_begin_ms` | The epochs in the file, and where the opening ends | |
| `notes` | What the importer had to decide, and how often | |

## What ecdysis does not know

| The books need | The postings say | The receipt says | Else |
|---|---|---|---|
| What goods cost | Money and goods in one group, each balanced alone | | Goods that were there at the start have no price. What a trip brings costs what [the trip](#a-trip) cost |
| Who was on the other side | Nothing | `fills` with `counterparty`, `counterpartyPilotId`, `seller` and others | Nobody. The statement counts the deal among those with strangers |
| What a job took | What somebody saw move. For the faction the labor, but not the fee | `escrowed` with `labor`, `fee`, `inputs` | What somebody saw move |
| What a job made, and from what | Goods in and goods out, no link. A job of the faction delivers twice: at the message, and when the queue is read | `job_id`, `produces`, `runs`, and the message `crafting_update` | The oldest open job that expects these goods. If it delivers in parts, each part takes its share by units |
| What a job will still give | Nothing | `produces`, `runs` | The job stands without a product |
| What a cancelled job gave back | Nothing for the faction | `refunded`. The rest is waste | All of it, until a count says otherwise |
| What a bounty or a fare paid when no command caused it | Money that nobody can explain | `pirate_destroyed`, `passenger_arrivals`, `rescue_reward` | It stays unexplained |
| What became of an offer to another pilot | Money and goods that nobody can explain. The command that accepts one names only its number | `trade_offer` with its terms, `trade_offer_received`, `trade_complete` | The same |
| What became of an ordered ship, a drone, an outpost | Nothing | `ship_commission_complete`, `cancel_commission`, `drone_destroyed`, `base_destroyed` | They stay in the books |
| Which ship was lost | Its cargo | `switch_ship`, `buy_listed_ship`, `shipLost` | The one that the pilot had from the start |
| Payout, clone and help after a loss | One sum | `insurancePayout`, `cloneCost`, `selfDestructFee` | What lifts the wallet to 100 cr is help |
| Whose goods are on board | Freight only | `accept_mission`, `shipment_id` | |
| What a station cost | A number from management | | The basis stays `asserted` |
| What an order should reach | Nothing | | Write a goal into the policy, else the verdict is `unknown` |

## Ten things to get right

| | Rule | Else |
|---:|---|---|
| 1 | Open from the sums before the books. Check that the sums before, within and after the window add up to the balance | A week of rows looks like the whole life of the faction |
| 2 | A group is `(at_ms, group_id)`, and later legs can come from another receipt. Each run of legs that adds up to zero is one deal | Money of one deal pays for the goods of another |
| 3 | Goods and fuel are stock when they are bought. Selling and burning are the cost. What a trip burns is the cost of what it brings | A full shelf looks like a loss, and mined goods look free |
| 4 | An offer that is placed, changed or cancelled is no trade. Its fee is | Sales and costs that never happened |
| 5 | Four treasury accounts are one chest. Two receipts of one gift or trade between our pilots are one move | Cash counted twice, and a profit from ourselves |
| 6 | A quoted price is never a cost or an income. Our own offers are no price at all | We get rich by asking more |
| 7 | What nobody can explain stays open, outside the result. A receipt explains only what was seen since its command was sent, and at the time it was seen | Mistakes hide in other income, and the wrong amount is closed |
| 8 | Keep three clocks: happened, seen, booked. A correction points at what it corrects | Old reports change without a trace |
| 9 | Goods in trust are not ours. Buyers, jobs, ships, policies and losses are in the receipts, not in the postings | Freight becomes a sale, and every buyer a stranger |
| 10 | A first sight is no income. It completes the opening, or what a new pilot brought. What a receipt and a count both show is booked once | Every new store is a profit |

## The export

[rows.sql](../examples/ecdysis/rows.sql) writes `gaiap-ecdysis/1`: one line per row, one snapshot, no accounting. [columns.json](../examples/ecdysis/columns.json) has every column with its kind.

```json
{"table":"postings","row":{"posting_id":"32","group_id":"postgres:15","at_ms":"1800000120000",
 "epoch_id":"epoch:1.0.0:1799996400000","unit":"cr","line_no":"1","account_id":"expense:fuel_purchase","delta_scaled":"2000",
 "order_id":"trade-water","order_revision_id":"trade-water-r1","base_id":"borealis","pilot_id":"pilot-2",
 "procedure_key":"proc:shuttle-water@1","basis":"cash_realized","event_id":"postgres:15","interpretation_version":"1",
 "correction_of_group_id":null,"suspense_root_id":null}}
```

Whole numbers are text. A missing value is `null`. The tables come in the order below, sorted inside.

| Kind of private column | Holds | Before a line leaves the faction |
|---|---|---|
| who | A pilot, a player, an officer, a faction | Same name, same alias, in every column and document |
| where | A base, a system, a place | The same |
| thing | A ship, drone, wreck, facility, job, shipment, mission, trade or commission. Others can look it up in the game | The same |
| plan | An order, a revision, a procedure | The same |
| mixed | An id built from other ids, such as `asset:pilot_wallet:PILOT` | Replace each part, keep the shape |
| document | JSON that can name anyone and anything | Keep the fields that columns.json lists, drop the rest |
| text | Free text | Drop it |

| Table | One line is | Private columns |
|---|---|---|
| `export` | The first line: what was asked for, and when the snapshot was taken |  |
| `game_epochs` | One version of the game |  |
| `accounts` | One account with its balance now, its reserve and its floor | who: `pilot_id`<br>where: `base_id`<br>mixed: `account_id` |
| `balances` | One account, basis and epoch: the sums before the books, then before, within and after the window | mixed: `account_id` |
| `pilot_checkpoints` | One pilot | who: `pilot_id`, `name` |
| `sights` | The first and the last time in the window that somebody saw a pilot's cash, fuel and cargo | who: `pilot_id`<br>document: `cargo_json` |
| `storage_observation_latest` | The last count of one store | who: `owner_id`<br>where: `base_id`<br>document: `quantities_json` |
| `station_ops_latest` | One station with its daily rent, labor and upkeep as planned | where: `base_id`, `base_name`, `system_id` |
| `orders` | One order | who: `given_by`<br>where: `target_base_id`<br>plan: `order_id`, `parent_order_id`, `root_order_id`<br>text: `title`, `program`, `given_why`<br>document: `continuation_claim_json`, `compounding_claim_json` |
| `order_revisions` | One revision of an order | who: `created_by`<br>plan: `order_revision_id`, `order_id`, `parent_revision_id`, `procedure_key`<br>text: `created_why` |
| `postings` | One leg of a posting group in the window | who: `pilot_id`<br>where: `base_id`<br>plan: `order_id`, `order_revision_id`, `procedure_key`<br>mixed: `group_id`, `account_id`, `correction_of_group_id`, `suspense_root_id` |
| `suspense_roots` | One unexplained amount that was open in the window | who: `scope_key`<br>mixed: `root_id`, `suspense_account_id`, `source_group_id` |
| `fact_interpretations` | The version of the rules last used on one fact | mixed: `source_group_id` |
| `events` | One receipt that ecdysis kept | who: `pilot_id`<br>where: `base_id`, `system_id`, `poi_id`<br>plan: `order_id`, `order_revision_id`, `procedure_key`<br>document: `payload_json` |
| `game_facts` | When one receipt arrived |  |
| `rollup_revision_pilot_hourly` | One pilot on one order for one hour: time assigned, time connected, tokens | who: `pilot_id`<br>plan: `order_revision_id`, `order_id`, `root_order_id` |
| `order_cycles` | One round trip that ended in the window | who: `pilot_id`<br>plan: `order_revision_id`, `order_id`, `root_order_id` |
| `rollup_base_hourly` | One station for one hour: rent and guest income stand only here | where: `base_id` |
| `combat_conflicts` | One fight | where: `system_id`<br>mixed: `conflict_id` |
| `market_books` | The last offers seen at one station | where: `base_id`<br>document: `book_json` |
| `gaiap_cost_pool` | ecdysis's average cost of one item, `null` when a unit had no price |  |
| `audit_actions` | One change by hand | who: `actor`<br>text: `why`, `result_summary`<br>document: `args_json` |
| `end` | The last line: how many lines each table has |  |

Some words are no names. Keep `self` and `station` in an offer, and the word before the colon in `source` and `deliver_to`.

| Document | Names someone | Names a place | Names a thing | Built from ids |
|---|---|---|---|---|
| `events.payload_json` | `target`, `target_id`, `partner_id`, `counterparty_id`, `counterparty`, `counterpartyPilotId`, `from_player_id`, `to_player_id`, `player_id`, `sender`, `senderId`, `seller`, `shipper`, `carrier`, `formerOwnerId`, `killerId`, `killerName`, `captorId`, `captorUsername`, `attackerId`, `attackerName`, `ownerId`, `offererId`, `sourcePlayerId`, `sourceUsername` | `base_id`, `baseId`, `requestBaseId`, `stationId`, `wreckPoiId`, `wreckSystemId` | `ship_id`, `active_ship_id`, `stored_ship_id`, `old_ship_id`, `scrapped_ship_id`, `shipId`, `droneId`, `wreck_id`, `wreckId`, `job_id`, `facility_id`, `shipment_id`, `mission_id`, `commission_id`, `commissionId`, `order_id`, `orderId`, `trade_id`, `tradeId` | `id`, `source`, `deliver_to` |
| `market_books.book_json` | `ownerTag`, `source` | | | |
| `audit_actions.args_json` | | | | `sourceGroupId` |

## The oracle

The importer is tested against ecdysis itself. ecdysis's own code books an invented story, and its reports are the second opinion.

```mermaid
flowchart LR
  W["invented story<br/>examples/ecdysis/oracle"] --> B["ecdysis's own code<br/>on PGlite"]
  B -- "rows.sql" --> R["rows.ndjson"]
  B --> Q["reports.json<br/>ecdysis's reports"]
  R --> I["importer, book,<br/>close, flows"]
  I --> T{{"tests/ecdysis.py"}}
  Q --> T
  N["amounts worked out<br/>by hand"] --> T
  X["random stories"] --> I
```

| Story | Holds | In the repository |
|---|---|---|
| `lantern` | Four hours of a small faction: trade, offers, a job, freight, a gift, insurance, a lost ship, upkeep, late receipts, a pilot who joins | [Rows, events, policy and reports](../examples/ecdysis/lantern). The rows also as a file for the first hour, and as books that begin with the second |
| `every-rule` | Every account that ecdysis can write, at least once | [Rows](../examples/ecdysis/every-rule) |
| `late` | Seven sales and offers whose answers came late. One of them does not fit what was seen | [Rows](../examples/ecdysis/late) |
| `hour` | One busy hour with some 12,000 legs | Made when you run the oracle |

```sh
examples/ecdysis/oracle.sh ECDYSIS_DIR out
toolchain/tc check --only ecdysis
```

The first command needs a copy of ecdysis with its packages installed. It writes a folder `gaiap-oracle` into that copy and nothing else. It writes the same bytes every time, except `currentUtcDayStartMs` in the reports, where ecdysis looks at the clock of the machine.

## Not done yet

| Missing | Until then |
|---|---|
| The importer in Rattle, `gaiap import` | The Python one in [examples/ecdysis/reference](../examples/ecdysis/reference) shows every rule and refuses what it does not know |
| A tool that swaps names for aliases | Keep the rows and all that is made from them to yourself |
| Rows from the archive of ecdysis | Export in time |
| Sales that the game lists only when a pilot docks, in `trade_fills` | The money that came in stays unexplained. ecdysis does not read this list either |
| Books that go on without all the old files | Every import tells the story from its beginning |
| Jobs whose answer names no product: many in one command, or things broken down | The job stays open, and its goods come in without a price. The game says which job delivered. ecdysis does not keep it |
| Packages that go into a job or come out of one | Not followed |
| What it costs to bring our own goods from one of our places to another | The fuel is a cost of its day |
| A price for the goods at the start | They stand in the books without one, and the statement says how many |
| Ships that are given away, sold through a listing or put into a garage | Their cost stays in the books. Post the change yourself |
| Ships that nobody saw come and that are still ours | They enter the books when they go |
| Rounds that are loaded and not yet fired, and mines that are not yet laid | They count as used when they are loaded. ecdysis does not book what is left in a weapon |
| Goals in numbers | ecdysis has none. Write them into the policy |
| Rent and guest income | Only listed in `left-out.json` |
| Replacement, days of supply, raid risk | Section 500 of the [standard](../STANDARD.md) has the rules |

## One entry per posting group

The older way out. [export.sql](../examples/ecdysis/export.sql) writes one [`gaiap-ledger/1`](ledger.md) entry for each posting group, under names that you choose. Use it to show a slice of the journal. For a statement use the rows above.

```mermaid
flowchart LR
  P["postings and<br/>suspense roots"] --> Q{{"export.sql<br/>one snapshot"}}
  A["your private list<br/>of aliases"] --> Q
  Q --> E["entries<br/>gaiap-ledger/1"]
```

| Rule | Reason |
|---|---|
| Work on a private reporting copy with one faction in it | A list of members alone does not say who controls an account |
| Never take single legs out of a group | The rest no longer adds up |
| Save only a complete output without an error | One failed statement spoils the batch |
| Give each private key one alias, once, and use it in every report, replay and correction | A reader can follow the entry, and nobody else learns the key |

It creates three mapping tables and a function that vanish with the session. It changes no balance and no posting.

### Try the older export

[Four entries](../examples/ecdysis/export.ndjson) from the middle of a journal. Cash falls by 92.00 cr.

| Entry | Says |
|---|---|
| `purchase` | Ten water bought for 100.00 cr |
| `correction` | 1.50 cr of it was a fee. No cash moves again |
| `deposit` | 8.00 cr came in, and nobody knew why |
| `resolution` | It was pay for a service. No cash moves again |

In a PostgreSQL database that you can throw away, from the root of the repository. [fixture.sql](../examples/ecdysis/fixture.sql) stands in for the two input tables, [aliases.sql](../examples/ecdysis/aliases.sql) for your private list.

```sh
psql -X -qAt -v ON_ERROR_STOP=1 -d "$DEMO_DATABASE_URL" \
  -f examples/ecdysis/fixture.sql \
  -f examples/ecdysis/export.sql \
  -f examples/ecdysis/aliases.sql \
  -c "SELECT * FROM pg_temp.export_ledger('cooperative', 'books', 0, 400)"
```

The same in memory, with Node.js 22 and PGlite. The test also tries broken links, wrong groups and large numbers.

```sh
deps=$(mktemp -d)
npm install --prefix "$deps" --no-save --ignore-scripts @electric-sql/pglite@0.6.1
NODE_PATH="$deps/node_modules" node --test examples/ecdysis/check.cjs
```

### Fields of the older export

| Output | Comes from |
|---|---|
| `entity`, `source` | What you pass to the function |
| `epoch` | `postings.epoch_id` through `publish_names`. An epoch without an alias stops the export |
| `id`, `effectiveMs` | The pair `(at_ms, group_id)` through `publish_groups`. The time is that of the source in milliseconds, not an exact tick of the game |
| `observedMs`, `admittedMs` | Independent times from `publish_groups`, else `null`. The order of postings, the time of the export and the last edit of a rule cannot stand in for them |
| `evidence` | Aliases from `publish_evidence` for each pair `(at_ms, event_id)`. One receipt can cover several groups. An alias names a receipt, it does not prove it |
| `revision`, `corrects` | Groups with the same original, time and epoch, in the order of `interpretation_version`, counted from 1. Each names the one before it. Keep the source version in your private list |
| `legs[].line`, `unit`, `delta` | `line_no` inside each unit, and `delta_scaled` with its sign as text. Positive is debit. `usd` becomes `micro_usd`, all other units keep their name |
| `legs[].account`, `basis` | `account_id` through `publish_names`, and the source's own word for how it was measured |
| `legs[].clears` | The leg that opened the unexplained amount. Both legs of the pair that clears it name the same root. Count it once |

| Case | What happens |
|---|---|
| The interval | The first millisecond is in it, the last is not |
| The order | Groups by time and first posting, legs by unit and line |
| A name without an alias, a group with mixed data, a sum other than zero, a version twice, a missing original, two epochs in one chain | The export stops |
| A new version changed nothing | It gets no number. Versions 1, 2 and 5 become revisions 1, 2 and 3 |
| A late correction | It changes an old interval. Keep every file you gave out, with its cutoff |
| An unexplained amount from before the interval | The reader needs the earlier file too |
| No time of observation or admission | Call the cutoff provisional |

### What a market may learn

| You show | A reader can | So |
|---|---|---|
| Exact amounts, times, items and repeated aliases | See how you trade | Choose the audience before you hand out an entry |
| An expense account for purchases | See how the source sorted it | Cost still has to be matched with goods. A quoted price is a separate number |
| A statement in sums, and single trades both sides agreed on | Check what matters to them | This is enough for a market |

Account names, routes, pilots and raw receipts stay private. For a stronger claim a reader needs the opening, the rights, the missing evidence and independent sources.
