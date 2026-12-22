# Ten days of Lantern

An invented faction, told in 271 events. Ten stories are hidden in them. Every amount is in credits and was worked out by hand.

```sh
gaiap book examples/lantern/events.ndjson examples/lantern/policy.json > journal.ndjson
gaiap report journal.ndjson examples/lantern/policy.json --brief
gaiap close journal.ndjson examples/lantern/day-3.policy.json
```

## Who does what

```mermaid
flowchart LR
  subgraph L["Lantern"]
    Q["Quarry<br/>ship:miner-1"] -- "ore, ship:hauler-1" --> F["Foundry<br/>smelter-1"] -- "plates, lamps<br/>ship:hauler-1, then -2" --> B["Borealis"]
    A["Aurora"] -- "tea, ship:scout-1" --> B
  end
  V(["Vega"]) -- "water" --> A
  K(["Kestrel"]) -- "water, tea, fuel" --> A
  A -- "water service, 15 each" --> G(["Guests"])
  B -- "plates 10, lamps 20, tea 8" --> W(["Vega"])
```

Hours belong to a ship. Pilots 1 and 3 work without one.

## Ten days

```mermaid
---
displayMode: compact
---
gantt
  dateFormat YYYY-MM-DD HH:mm
  axisFormat %e Dec
  tickInterval 1day
  section Mine
  mine-1 :2026-12-01 06:00, 2026-12-01 13:00
  mine-2 :2026-12-03 06:00, 2026-12-03 13:00
  mine-3 :2026-12-05 06:00, 2026-12-05 13:00
  mine-4 :2026-12-07 06:00, 2026-12-07 13:00
  mine-5 :2026-12-09 06:00, 2026-12-09 13:00
  section Haul ore
  haul-1 :2026-12-02 06:00, 2026-12-02 12:00
  haul-2 :2026-12-04 06:00, 2026-12-04 12:00
  parcel-1 :2026-12-07 08:00, 2026-12-07 17:00
  haul-3 :2026-12-08 06:00, 2026-12-08 12:00
  section Smelt
  plates-1 :2026-12-01 08:00, 2026-12-01 16:00
  plates-2 :2026-12-03 08:00, 2026-12-03 16:00
  plates-3 :2026-12-05 08:00, 2026-12-05 16:00
  plates-4 :2026-12-08 08:00, 2026-12-08 16:00
  plates-5 :2026-12-09 08:00, 2026-12-09 16:00
  section Sell
  trip-1 :2026-12-02 14:00, 2026-12-02 19:00
  trip-2 :2026-12-04 14:00, 2026-12-04 19:00
  trip-3 :crit, 2026-12-06 10:00, 2026-12-06 13:00
  trip-4 :2026-12-08 16:30, 2026-12-08 19:00
  trip-5 :2026-12-10 08:00, 2026-12-10 11:00
  section Tea (1)
  tea-1 :crit, 2026-12-01 07:00, 2026-12-01 13:00
  tea-2 :crit, 2026-12-03 07:00, 2026-12-03 13:00
  tea-3 :crit, 2026-12-05 07:00, 2026-12-05 13:00
  tea-4 :crit, 2026-12-07 07:00, 2026-12-07 13:00
  section Hull (2)
  waits for an engine :crit, 2026-12-04 10:00, 2026-12-11 04:13
  section Claim (3)
  claim-1 :crit, 2026-12-06 14:00, 2026-12-11 04:13
  section Riddles (4)
  mystery-1 :active, 2026-12-02 15:00, 2026-12-07 14:00
  mystery-2 :crit, 2026-12-07 18:00, 2026-12-11 04:13
  section Receipt (6)
  missing freight bill :active, 2026-12-03 08:30, 2026-12-06 09:00
  section Pilot-6 (7)
  mostly idle :crit, 2026-12-06 12:00, 2026-12-11 04:13
  section Relics (8)
  never move :crit, 2026-12-01 04:13, 2026-12-11 04:13
  section No answer
  order-ammo :active, 2026-12-07 15:00, 2026-12-10 22:00
  offer-ore :crit, 2026-12-10 22:30, 2026-12-11 04:13
```

The numbers in brackets are the stories below.

## The ten stories

| # | Story | Events | In the books |
| ---: | --- | --- | --- |
| 1 | **A route burns more than it brings home.** Pilot-5 carries tea to Borealis by night. It costs 50 and sells for 80. The plan forgot the fuel. | `tea-1-*`<br/>`tea-2-*`<br/>`tea-3-*`<br/>`tea-4-*` | `night-route`: 4 × (80 − 50 − 48 − 1) = −76.00. The plan said 4 × (80 − 50 − 1) = 116.00 |
| 2 | **A ship is never finished.** Thirty plates wait for an engine that nobody ordered. | `hull-start`<br/>`hull-run`<br/>`hull-fee` | 120 + 45 = 165.00 in `hull-1`, a building site that is open since 4 December. Allowed were 40.00 in credits |
| 3 | **A loss, and a claim that is still open.** Pirates take a hauler with 20 plates. The claim of 1,250.00 was due on 9 December and is not paid. | `trip-3-start`<br/>`trip-3-fuel`<br/>`raid`<br/>`trip-3-lost`<br/>`claim`<br/>`claim-cut`<br/>`cover-end` | 1,500 + 80 + 24 = 1,604.00 lost, nothing recovered. The claim is a note. With it the result would be 450.33 |
| 4 | **Two receipts nobody can explain, and one is explained later.** On day 7 Vega shows that the first was its bill of November. The second stays a riddle. | `mystery-1`<br/>`mystery-1-void`<br/>`mystery-1-solved`<br/>`mystery-2` | The 90.00 are no income: the claim on Vega is gone. 31.00 stay unexplained. With `day-3.policy.json`: claim and gap 90.00 each then, both 0.00 now |
| 5 | **A move between own stations.** Aurora sends water to Borealis, and Borealis sends money home. | `own-water`<br/>`own-money` | No sale, no cost. 30 water leave Aurora at 10.00 and arrive at 10.00: 30 × 10 = 300.00 |
| 6 | **A late receipt changes day three.** The freight for the water of day 3 turns up on day 6. | `freight-day-3`<br/>`guests-3-used`<br/>`guests-4-used`<br/>`guests-5-used`<br/>`count-5-money` | Water costs 10.50 instead of 10.00 from that day on. With `day-3.policy.json`: result 36.00 then and 30.00 now |
| 7 | **An idle pilot.** Pilot-6 joins on day 6 with an own ship and mostly waits for orders. | `joins-ship`<br/>`joins-money`<br/>`pilot-6-day-*` | `ship:scout-2`: 32 of 38 hours idle |
| 8 | **Stock that never moves.** Forty relics lie at Borealis. Nobody knows their cost, so they opened at an estimate of 12.00 each. The only bid is 10.00. | `start-relics`<br/>`relics` | 480 − 80 = 400.00, written down once |
| 9 | **Profit that rests on an input without a cost.** Nobody wrote down what the crystals in the lamps cost. | `crystals`<br/>`lamps-1-*`<br/>`lamps-2-*`<br/>`lamps-sold-1`<br/>`lamps-sold-2` | `lamps` brings 280.00, but 20 lamps are unpriced. With crystals at the ask of 15 it would be 280 − 20 × 15 = −20.00 |
| 10 | **A sale that a public record contradicts.** The books say 20 plates at 12.00. The posted fill says 20 at 10.00. | `plates-sold-3` | Sales of 1,760.00. The public counters allow at most 1,720.00. The wallet of pilot-4 was not counted: 79.00 by the books |

## Where a plate gets its cost

```mermaid
flowchart LR
  M["Mine 200 ore<br/>20 fuel × 4<br/>= 80.00"] -- "0.40 each" --> H["Haul<br/>80 + 10 fuel × 4<br/>= 120.00"]
  H -- "0.60 each" --> S["Smelt 40 plates<br/>120 + 10 fuel × 4<br/>= 160.00"]
  S -- "4.00 each" --> T["Ship 20 of them<br/>80 + 6 fuel × 4<br/>= 104.00"]
  T -- "5.20 each" --> P["Sell for 10.00"]
```

Ships and machines keep their cost, so none of it is in a plate.

## What came of each purpose

| Purpose | Result | What the numbers are |
| --- | ---: | --- |
| `guest-water` | 1,860 − 1,290 − 50 − 42 = 478.00 | 124 guests, water, filters, water given away |
| `lamps` | 400 − 116 − 4 = 280.00 | At most: the crystals have no cost |
| `errands` | 195 − 80 = 115.00 | Two missions and a freight, fuel |
| `aurora-upkeep` | 160 + 50 − 120 = 90.00 | Berths and repair, support, two bills |
| `quarry-watch` | −40 × 0.5 = −20.00 | Ammunition |
| `deep-search` | −10 × 4 = −40.00 | One trip that found nothing |
| `office` | −45 − 15 = −60.00 | Tax, interest |
| `night-route` | 4 × (80 − 50 − 48 − 1) = −76.00 | Tea, fuel, fee |
| `fleet` | −70 − 25 = −95.00 | Insurance, a repair |
| `borealis-upkeep` | −24 × 10 = −240.00 | Water for the crew |
| `sell-plates` | 1,040 − 542.67 − 11 − 30 − 1,604 = −1,147.67 | 100 plates, their cost, fees, licence, the raid |
| None named | −4 − 80 = −84.00 | The toll, the relics |

Together −799.67. The other purposes pass all their cost on to goods, a tank or a hull.

## What is there

| Line | 1 December | 11 December | What it is |
| --- | ---: | ---: | --- |
| Cash | 5,510.00 | 5,152.00 | Four tills |
| Set aside | 0.00 | 500.00 | `reserve:water` |
| Claims | 90.00 | 0.00 | Vega's bill of November |
| Stock | 2,244.00 | 1,553.33 | With 40.00 of ore that nobody answered for |
| Ships, stations, machines | 12,300.00 | 13,295.00 | One hauler lost, one bought, one tank built, `hull-1` begun |
| Rights | 90.00 | 60.00 | A licence for 30 days, 10 are over |
| Debts | −1,060.00 | −1,875.00 | Loan 800, yard 1,060, interest 15 |
| **Net assets** | **19,174.00** | **18,685.33** |  |

19,174 + 400 brought by pilot-6 − 120 shared out + 31 unexplained − 799.67 = 18,685.33.

## How Lantern can get its goods

The `ways` of the policy, one run each. The policy also has plans for four purposes and what outsiders paid (`sold`).

| Way | Gives | Needs | Fee | Takes |
| --- | --- | --- | ---: | --- |
| `mine-ore` | 200 ore at quarry | 20 fuel at quarry |  | 7 h of a miner |
| `haul-ore` | 200 ore at foundry | 200 ore at quarry, 10 fuel at quarry |  | 6 h of a hauler |
| `smelt-plates` | 40 plate at foundry | 200 ore at foundry, 10 fuel at foundry |  |  |
| `make-lamps` | 10 lamp at foundry | 10 plate at foundry, 10 crystal at foundry | 10 |  |
| `carry-plates` | 30 plate at borealis | 30 plate at foundry, 6 fuel at foundry |  | 5 h of a hauler |
| `carry-lamps` | 30 lamp at borealis | 30 lamp at foundry, 6 fuel at foundry |  | 5 h of a hauler |
| `carry-tea` | 10 tea at borealis | 10 tea at aurora, 12 fuel at aurora |  | 6 h of a scout |

## What an outsider can check

```mermaid
flowchart LR
  S["plates-sold-3<br/>20 plates go to Vega"] --> B["Books<br/>20 × 12 = 240"] & P["Posted fill<br/>20 × 10 = 200"]
  B --> X["Sold on exchanges<br/>1,760.00"]
  P --> C["Counters of the pilots<br/>rose by 1,720.00"]
  X & C --> N{{"They do not agree"}}
```

`public/` holds the public files of these days, explained in [Public data](../../docs/public-data.md). This galaxy has nothing to do with the one in `examples/public`, only the names are the same.

## Small traps

| Where | What is right |
| --- | --- |
| `guests-7` stands in the file twice | It counts once |
| `fuel-quarry-again`, `fuel-quarry-void` | The same fuel entered twice, then taken back |
| `errand-2`, `errand-2-right` | Typed 54, corrected to 45 |
| `count-5-quarry` | Nobody could count: unknown, never zero |
| `count-5-money` | 36.00 short on day 5. The late receipt of story 6 explains it, and the gap closes by itself |
| `water-day-6` | Freight inside the price: 60 water cost 600 + 30, so 10.50 each |
| `trip-2-land`, `trip-4-land` | One trip, two goods. They share the 24.00 by units: 16 for 20 plates, 8 for 10 lamps |
| `parcel-1`, `plates-4` | Kestrel carries 200 ore for 110.00. It costs 0.95 each instead of 0.60. The smelter sets it aside before the next haul lands, so 40 plates cost 190 + 40 = 230.00 and the next 40 cost 160.00 |
| `bid-1`, `ask-1` | Orders that fill in part. The rest comes back |
| `order-ammo`, `count-10-money` | No answer came: 20.00 stay aside. The count of day 10 finds the credits, so they come back |
| `offer-ore` | No answer came, and nobody has counted since: 100 ore are still `unresolved` |
| `scanner` | A module moves from the shelf into `ship:scout-1` at its cost of 50.00. The first item of a lot is the ship, the others are fitted |
| `package` | One price for three services, shared by the posted prices |
| `berth-ahead`, `berth-done` | Paid on day 3, earned on day 7 |
| `crates-1` | Thirty medicine of Vega on board. They are never stock of Lantern |
| `contract-1` | A promise to buy 100 water: a commitment of 1,000.00, no debt |
| `reserve:water` | 500.00 set aside, and counted |
| `share`, `share-paid` | 120.00 for the members. No cost |
| `toll` | 4.00 without a purpose. Somebody has to say what it was for |

## Change the world

```mermaid
flowchart LR
  W["world.py<br/>what happened"] & P["plan.py<br/>purposes, prices, ways"] & S["stories.py<br/>amounts by hand"] --> R{{"python3<br/>world.py"}}
  R --> E["events, policies,<br/>public files, this page"] --> T{{"toolchain/tc check<br/>--only book"}}
```

The test compares the program with the amounts in `stories.py`. After a change, work them out again by hand first.
