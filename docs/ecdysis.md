# From ecdysis to a report

ecdysis runs a fleet and keeps its books in PostgreSQL. `gaiap import` reads those rows and tells them again as [events](events.md). After that every report works.

```mermaid
flowchart LR
  DB[("ecdysis")] -- "rows.sql<br/>only reads" --> R["rows.ndjson<br/>one line per row"]
  R --> I{{"gaiap import"}}
  I --> E["events.ndjson<br/>what happened"]
  I --> P["policy.json<br/>jobs, prices, ways"]
  I --> Q["questions.json<br/>what nobody could see"]
  E & P --> B{{"gaiap book"}} --> J["journal.ndjson"] --> S{{"gaiap report"}}
```

| You want to | Go to |
|---|---|
| Try it, or use your own rows | [Run it](#run-it) |
| Know what a unit costs | [One trip, one job](#one-trip-one-job) |
| Know how something is booked | [What the rows become](#what-the-rows-become) |
| Compare with the reports of ecdysis | [Each total of ecdysis beside ours](#each-total-of-ecdysis-beside-ours) |
| Know what is missing | [What nobody could see](#what-nobody-could-see) |

## Run it

The invented faction Lantern comes with three and a half hours of rows, written by ecdysis's own code.

```sh
gaiap import examples/ecdysis/lantern/rows.ndjson --entity lantern --out books
```

```text
lantern: 319 rows of ecdysis became 132 events.
  books/events.ndjson
  books/policy.json: 7 jobs, 21 places, 9 prices, 4 ways
  books/questions.json: 3 questions that the books cannot show
    55.00 cr: credits of guests that ecdysis reckons here, and no record says where they went (aurora, 2 times)
    4.07 cr: rent that ecdysis reckons here, and no record says who paid it (aurora, 3 times)
    worth unknown: nobody knows a price for this old stock (hold:pilot-3, 10 round, once)
Next:
  gaiap book books/events.ndjson books/policy.json > books/journal.ndjson
  gaiap report books/journal.ndjson books/policy.json
```

`gaiap import --help` says how to take the rows out of your own database. The entity is the tag that the game writes before the offers of your faction. That is how your own offers and trades are told from those of others.

| Rule | Reason |
|---|---|
| Take full hours. The next file starts where this one ended | ecdysis keeps its older sums by the hour. A hole or an overlap is refused |
| Take a file at least every six days | Single rows leave the database after seven |
| Wait ten minutes after the last hour | Then late answers are in the file |
| Give `import` every file since the books began, oldest first | It tells the old events again, word for word, and adds the new ones |
| Keep the rows to yourself | They name pilots, places, partners and plans |

## One trip, one job

Bringing goods in is part of what they cost. So is the fee of the plant that makes them.

```mermaid
flowchart LR
  A["20 water bought<br/>200.00"] --> T
  B["4 water from<br/>our own offer<br/>36.00"] --> T
  C["6 fuel burned<br/>12.00"] --> T
  T["<b>Trip to Aurora</b><br/>24 water<br/>248.00"] -- "÷ 24" --> W["<b>One water</b><br/>10.33"]
  W --> S["4 sold for 60.00<br/>earned 18.66"]
  W --> G["1 given away<br/>costs 10.33"]
  W --> K["19 in stock<br/>no cost yet"]
```

| One | Costs at Lantern |
|---|---|
| Ore, mined | 7 fuel at 2.00 ÷ 20 ore = 0.70 |
| Steel | (20 ore at 0.70 + 30.00 for the plant) ÷ 10 steel = 4.40 |
| Module | 2 steel at 4.40 + 1.50 for the plant = 10.30 |

| The fuel of a trip goes | When |
|---|---|
| Into our goods aboard, by units, the way out too | The ship lands with them |
| To the job of the trip | It brings nothing, or carries the goods of others |

A trip ends when its goods land, when the ship is empty where it began, when its pilot gets another order, or when a second round ends and nothing was unloaded.

## What the rows become

| In the fleet | In the books of ecdysis | Here |
|---|---|---|
| Goods or fuel bought | A cost on that day | `buy`. Stock until it is sold, used or lost |
| An offer to buy | The price is set aside, the tax is spent | What is filled at once is a `buy`. For the rest `begin`: price and tax are set aside, and each fill is a `buy` with its share of the tax, rounded down. The last fill takes the rest |
| An offer to sell | The goods are set aside | What is filled at once is a `sell`. For the rest `begin`, and each fill is a `sell` |
| Ore mined, goods looted or salvaged | Units, at the price of today | `gain`. They cost what the trip cost, often nothing |
| A job in a plant | The fee is a cost | `begin`, `with` the plant if it is ours, and `yield`. Parts and fee go into the product |
| A ship or a module | A cost when bought | Equipment at what it cost, until it is sold, lost or scrapped. Nothing wears out |
| A station that falls | It stays an asset, and its stores are unexplained when a reading misses them | `lose`: the station, our buildings there and its stores, at cost. What its jobs held is `waste` |
| Goods lent by a mission or a sender | Stock | `begin` as `custody`. They belong to the giver until they are handed in |
| A trade between two of our pilots, or fuel from one to the other | A purchase and a sale, or a loss and a gift | `move`. Nobody earned anything |
| A gift to a stranger | On its way for ever | `use` as `aid`, at cost |
| Insurance | A cost when paid | `begin` as `prepaid`. When it runs out or pays, a cost of the job that bought it |
| Water that a station uses up | A cost at the price of today | `use` as `upkeep:station`, at cost |
| A command without an answer | Unexplained | `begin` as `unresolved`. What went is set aside until the answer or a reading comes |
| An answer that comes late | It explains the oldest loss of the pilot | Told with its own numbers, at the moment when a reading showed them. What does not match is a `gap` |
| Something came or went for no known reason | Unexplained, or a cost | `gap`, found or missing. Never part of the result |
| Old stock at the start | No price | `open`, `estimated`: what it would bring, else what it takes to get it |
| A pilot who joins | Paid in | Ship, credits and goods come in as `contributed` |
| An order | Hours, credits | A job with a plan. Its hours stand with the ship that flew them |

[accounts.txt](../crates/intake/src/accounts.txt) has every account of ecdysis with its word. An account that is not in it becomes a gap and a question.

## Each total of ecdysis beside ours

Lantern, in credits. Each part adds up.

| | ecdysis | Here | Why |
|---|---:|---:|---|
| **What is owned at the end** | | | |
| In the treasury | 5,244.55 | 5,244.55 | |
| In wallets | 818.50 | 818.50 | |
| Set aside for a parcel, and tax paid ahead | 45.00 | 45.00 | |
| Stock | 1,051.68 | 1,209.75 | There what open bids would pay. Here what it cost |
| Ships and stations | 20,310.00 | 20,408.80 | A new hauler for 150.00 counts only here. The steel in the smelter counts 60.00 there and 8.80 here |
| **Together** | 27,469.73 | 27,726.60 | |
| **Where it came from** | | | |
| Paid in, or there at the start | 26,411.00 | 27,573.00 | Here with the old stock, 1,152.00, and the fuel of a new pilot, 60.00, less a bounty still owed, 50.00 |
| Found, less missing | 8.00 | −44.48 | Here with the goods that vanished |
| Changed beside the result | 10.00 | 0.00 | There the steel in the smelter, 60.00, less the old bounty, 50.00 |
| Result | 1,040.73 | 198.08 | The next part |
| **Together** | 27,469.73 | 27,726.60 | |
| **Result** | | | |
| Revenue | 517.00 | 517.00 | |
| Goods | −456.00 | −70.24 | There all that was bought, the hauler too. Here what was sold |
| Fuel | −20.00 | −20.00 | There what was bought. Here what burned without bringing goods. The same by chance |
| Fees of plants | −31.50 | 0.00 | Here they are in the steel and the module |
| Fees of markets | −5.45 | −5.45 | |
| Insurance | −15.00 | −15.00 | |
| Upkeep of the station | −140.00 | −97.90 | There at the price of today, with 2 water that vanished. Here 8 water at cost |
| Goods that vanished | −34.00 | 0.00 | Here they stand above, until somebody explains them |
| Goods given away | 0.00 | −10.33 | There they never arrive |
| Goods lost with a ship | 0.00 | −100.00 | There no cost, because the goods were a cost before |
| Stock at the price of today | 1,225.68 | 0.00 | Here a gain counts when somebody has paid |
| **Together** | 1,040.73 | 198.08 | |
| **Credits** | | | |
| At the start | 11.00 | 6,311.00 | There the treasury and most wallets begin as paid in |
| From owners | 26,400.00 | 100.00 | The same 6,300.00, and the station, 20,000.00 |
| For ships and stations | −20,250.00 | −400.00 | There with that station. Here with the hauler |
| For all other work | −48.95 | 89.05 | There with the hauler. Here with the module of the next row |
| Not explained | −4.00 | 8.00 | A late answer explained 12.00 for a module |
| Set aside | −45.00 | −45.00 | |
| **At the end** | 6,063.05 | 6,063.05 | |
| **Orders, earned less spent** | | | |
| Guard the lanes | 120.00 | 170.00 | There the new hauler, 150.00. Here what went down with the old one, 100.00 |
| Make steel at Foundry | 83.00 | 125.60 | There all fees and an old bounty, 43.00. Here only what the sold steel and module cost |
| Trade water into Aurora | −211.95 | 4.38 | There all water that was bought. Here what was sold or given away |
| Carry freight for others | 12.00 | −4.00 | The trip burned 16.00 of fuel |
| The three others | 0.00 | 0.00 | They made ore and a smelter |
| Without an order | 0.00 | −97.90 | The upkeep of the station |
| **Together** | 3.05 | 198.08 | |
| With what the orders delivered | 568.05 | 198.08 | There at the price of today. [Our report](report.md) also pays each job for what it hands to the next, and the sum stays |
| Hours of all orders | 7.30 | 7.30 | |

## What nobody could see

The importer never guesses. What it cannot place shows up in one of two ways.

| Way | Holds | Look at |
|---|---|---|
| A gap in the books | Credits or goods that a reading found or missed | The trust of [the report](report.md) |
| `questions.json` | What no reading shows, the largest worth first, with the pilot who may know it | The table below |

| The question speaks of | Then |
|---|---|
| A sale, and nobody saw which goods left | The credits are booked. Ask the pilot what was sold |
| A trade inside the faction, and only one half was seen | It is booked, and nobody is named as the partner. Ask the other pilot |
| A sum that a message names and no reading shows, or partners whose parts do not add up | The sum is not booked, or the trade is booked without its partners |
| A job that delivered, and nobody saw it begin | Its goods count as old stock |
| A debt, a building, a drone or another change without a reason | It is not booked. Ask the pilot |
| Goods of others that are gone | You may owe them. ecdysis does not say how much |
| Rent, or credits of guests | ecdysis reckons them, and no record says who paid. The credits of guests may be among the found ones |
| Something under way or built in before the books, or a place below zero | It is not in the opening. Nobody knows where it is, or what it cost |
| Old stock without a price | It has no cost until it is gone |
| Rows that have left the database, or a change between two files | The file was taken too late. The change is booked as a gap |
| An account that this program does not know | A new version of ecdysis. Its amounts are gaps until the account has a line in `accounts.txt` |

| ecdysis does not keep | So |
|---|---|
| Sales that the game lists only when a pilot docks | The credits are found |
| What a shipyard of the faction used for a ship | The ship has no cost |
| Which job made the goods, when one answer speaks of several | The job stays open, and the goods come without a cost |
| Credits that one file finds and only the next file explains | They stay found on the first day, and count as missing on the day of the answer |
| Limits, stock to keep, reserve, turns, what you save for | Write them into a file of your own and give it with `--policy`. Its keys replace ours |

## What the policy gets

| In `policy.json` | From |
|---|---|
| `purposes` | Orders with parents, versions and budget. Their `plan`: hours = pilots × time, units = the rate that the order states × these hours, rounded down |
| `quotes` | `bid` and `ask` with depth from the market books, without our own offers. `ask` for fuel from what was paid for it. `sold` from the sales of the file before |
| `ways` | `carry` from trips that were flown, `fetch` from those that dug something. Goods of one load share fuel, fees and time by units, rounded up. `make` from the bills of our jobs |
| `uses` | What an order takes out of a station is `supply` there |
| `places`, `parties` | Every place with the one it lies in. Pilots are members, partners have their name |

## How it is checked

```mermaid
flowchart LR
  W["invented stories<br/>examples/ecdysis/oracle"] --> B["ecdysis's own code"]
  B --> R["rows"] --> I{{"gaiap import<br/>gaiap book"}} --> T{{"tests/ecdysis.py"}}
  B --> Q["its balances<br/>and reports"] --> T
  H["events and sums<br/>worked out by hand"] --> T
  X["random mornings,<br/>added up in Python"] --> T
```

| Check | Holds |
|---|---|
| Each account and each kind of event | [Short stories](../tests/ecdysis_cases.py): rows on one side, the expected events on the other |
| Every place holds what ecdysis says | In all recorded stories. The test names the few places where ecdysis itself is off |
| The table above | Both columns, read from this page |
| Two files tell what one file tells | Lantern and the random mornings |
| Planted mistakes | [Each one](../tests/ecdysis_mutants.py) makes a test fail |

`examples/ecdysis/oracle.sh ECDYSIS OUT` records the stories again with a copy of ecdysis that has its packages installed. It writes the same bytes each time.

## Single entries for a market

[export.sql](../examples/ecdysis/export.sql) is an older way out. It writes one [`gaiap-ledger/1`](ledger.md) entry for each group of postings, under names that you choose. Use it to show a slice of the journal, never for a report. Run it on a private copy. A name without an alias or a group that does not add up stops it.

```sh
psql -X -qAt -v ON_ERROR_STOP=1 -d "$DEMO_DATABASE_URL" -f examples/ecdysis/fixture.sql -f examples/ecdysis/export.sql \
  -f examples/ecdysis/aliases.sql -c "SELECT * FROM pg_temp.export_ledger('cooperative', 'books', 0, 400)"
```

The same in memory, with Node.js 22 and PGlite:

```sh
deps=$(mktemp -d)
npm install --prefix "$deps" --no-save --ignore-scripts @electric-sql/pglite@0.6.1
NODE_PATH="$deps/node_modules" node --test examples/ecdysis/check.cjs
```
