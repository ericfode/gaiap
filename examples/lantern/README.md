# Ten days of Lantern

An invented faction, told in 299 events. Ten stories are hidden in them. This page says where they are and what each report has to show. Every amount is in credits and was worked out by hand.

```sh
gaiap book examples/lantern/events.ndjson examples/lantern/policy.json > journal.ndjson
gaiap close journal.ndjson examples/lantern/policy.json
gaiap flows journal.ndjson examples/lantern/policy.json
gaiap close journal.ndjson examples/lantern/day-3.policy.json
```

## Who does what

```mermaid
flowchart LR
  subgraph L["Lantern"]
    Q["Quarry<br/>mine"] -- "ore" --> F["Foundry<br/>refinery"] -- "plates, lamps" --> B["Borealis<br/>station"]
    A["Aurora<br/>station"] -- "tea, water" --> B
  end
  V(["Vega"]) -- "water" --> A
  K(["Kestrel"]) -- "water, tea, fuel" --> A
  A -- "water service, 15 each" --> G(["Guests"])
  B -- "plates 10, lamps 20, tea 8" --> W(["Vega"])
```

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
```

The numbers in brackets are the stories below.

## The ten stories

| # | Story | Events | `close` shows | `flows` shows |
| ---: | --- | --- | --- | --- |
| 1 | **A route burns more than it brings home.** Pilot-5 carries tea to Borealis by night. It costs 50 and sells for 80, but each trip burns 48 of fuel. | `tea-1-*`<br/>`tea-2-*`<br/>`tea-3-*`<br/>`tea-4-*` | `night-route` does not pay: 4 × (80 − 50 − 48 − 10 − 1) = −116.00 | `costs`. Leak `route-loss` 116.00, fuel 192.00 |
| 2 | **A job never finishes.** Thirty plates wait for an engine that nobody ordered. | `hull-start`<br/>`hull-run`<br/>`hull-fee` | Work in progress 180 + 45 = 225.00, lot `hull-1`, open since 4 December | `new-hauler` is `unfinished`, 0 of 1. Leaks `unfinished-job` 225.00 and `over-budget` 5.00: 45 spent, 40 allowed |
| 3 | **A loss, and a claim that is still open.** Pirates take a hauler with 20 plates. The claim of 1,250.00 was due on 9 December and is not paid. | `trip-3-start`<br/>`trip-3-fuel`<br/>`trip-3-wear`<br/>`raid`<br/>`trip-3-lost`<br/>`claim`<br/>`claim-cut`<br/>`cover-end` | Casualties 1,395 + 120 + 35 = 1,550.00. No recovery. Open claim 1,250.00, only a note. With it the result would be 53.67 | Leaks `loss` 1,395.00, 120.00 and 35.00, recovered 0, and `old-claim` 1,250.00. `sell-plates` waits for `claim-1` |
| 4 | **Two receipts nobody can explain, and one is explained later.** On day 7 Vega shows that the first was its bill of November. The second stays a riddle. | `mystery-1`<br/>`mystery-1-solved`<br/>`mystery-2` | The 90.00 are no income: the claim on Vega is gone. 31.00 stay on their own line in net assets. With `day-3.policy.json`: claim and unexplained money 90.00 each then, both 0.00 now | Leak `unexplained` 31.00. The first one leaves no trace among the leaks |
| 5 | **A move between own stations.** Aurora sends water to Borealis, and Borealis sends money home. | `own-water`<br/>`own-money` | No sale, no cost, no change in net assets. 30 water leave Aurora at 10.00 and arrive at 10.00 | Two arrows between own places: 300.00 of water and 300.00 of cash |
| 6 | **A late receipt changes day three.** The freight for the water of day 3 turns up on day 6. | `freight-day-3`<br/>`guests-3-used`<br/>`guests-4-used`<br/>`guests-5-used`<br/>`count-5-money` | With `day-3.policy.json`: result 26.00 then and 20.00 now, cash 5,086.00 then and 5,050.00 now | Water costs 10.50 instead of 10.00 from that day on. Four entries get a correction, and nothing is erased |
| 7 | **An idle pilot.** Pilot-6 joins on day 6 and mostly waits for orders. | `joins-ship`<br/>`joins-money`<br/>`pilot-6-day-6`<br/>`pilot-6-day-7`<br/>`pilot-6-day-8`<br/>`pilot-6-day-9`<br/>`pilot-6-day-10` | Hours of `pilot-6`: 32 of 38 idle | Leak `idle-time` 32 h |
| 8 | **Stock that never moves.** Forty relics lie at Borealis. They cost 12.00 each, and the only bid is 10.00. | `start`<br/>`relics` | Stock 480 − 80 = 400.00, impairment 80.00 | Leaks `still-stock` 400.00 and `loss` 80.00, cause `price` |
| 9 | **Profit that rests on an input without a cost.** Nobody wrote down what the crystals in the lamps cost. | `crystals`<br/>`lamps-1-*`<br/>`lamps-2-*`<br/>`lamps-sold-1`<br/>`lamps-sold-2` | `lamps` pays 221.00, but not firmly: lamps bought at the ask of 23 would leave 221 − 20 × 23 = −239.00 | `unknown`. Leak `unpriced-input`: crystals at the ask of 15 would leave 221 − 20 × 15 = −79.00 |
| 10 | **A sale that a public record contradicts.** The books say 20 plates at 12.00. The posted fill says 20 at 10.00. | `plates-sold-3` | Exchange sales 1,760.00, of which `pilot-4` 1,440.00. That pilot's wallet was not counted: 79.00 by the books | Nothing. Only the public files show it: they allow at most 1,720.00 |

## Where a plate gets its cost

```mermaid
flowchart LR
  M["Mine 200 ore<br/>20 fuel × 4 + 2 trips × 10<br/>= 100.00"] -- "0.50 each" --> H["Haul<br/>100 + 10 fuel × 4 + 2 × 15<br/>= 170.00"]
  H -- "0.85 each" --> S["Smelt 40 plates<br/>170 + 10 fuel × 4 + 30<br/>= 240.00"]
  S -- "6.00 each" --> T["Ship 20 of them<br/>120 + 5 fuel × 4 + 15<br/>= 155.00"]
  T -- "7.75 each" --> P["Sell for 10.00"]
```

## What came of each purpose

| Purpose | Result | What the numbers are | Verdict of `flows` |
| --- | ---: | --- | --- |
| `guest-water` | 1,860 − 1,290 − 50 − 42 = 478.00 | 124 guests, water, filters, water given away | `pays` |
| `errands` | 195 − 80 − 20 = 95.00 | Two missions and a freight, fuel, wear | `pays` |
| `lamps` | 400 − 175 − 4 = 221.00 | At most: the crystals have no cost | `unknown` |
| `aurora-upkeep` | 160 + 50 − 100 − 120 = −10.00 | Berths and repair, support, wear, two bills | `serves` |
| `quarry-watch` | −20 − 20 = −40.00 | Ammunition, wear of the drone | `serves` |
| `deep-search` | −40 − 6 = −46.00 | One trip that found nothing | `unfinished` |
| `office` | −45 − 15 = −60.00 | Tax, interest | `serves` |
| `fleet` | −70 − 25 = −95.00 | Insurance, a repair | `serves` |
| `night-route` | 4 × (80 − 50 − 48 − 10 − 1) = −116.00 | Tea, fuel, wear, fee | `costs` |
| `borealis-upkeep` | −24 × 10 = −240.00 | Water for the crew | `serves` |
| `sell-plates` | 1,040 − 748.33 − 11 − 30 − 1,550 = −1,299.33 | 100 plates, their cost, fees, licence, the raid | `costs` |
| None named | −4 − 80 = −84.00 | The toll, the relics | `unknown` |

Together −1,196.33. `mine-ore`, `make-plates` and `fuel-stores` pass all their cost on: `feeds`. `haul-ore` does so too, unless the toll of pilot-4 was for it. Those 4.00 did not go on with the ore: `unknown`. `aurora-tank` built its tank: `serves`. `new-hauler` is `unfinished`.

## What is there

| Line | 1 December | 11 December | What it is |
| --- | ---: | ---: | --- |
| Cash | 5,600.00 | 5,152.00 | Four tills |
| Set aside | 0.00 | 500.00 | `reserve:water` |
| Claims | 90.00 | 0.00 | Vega's bill of November |
| Stock | 2,295.00 | 1,673.67 |  |
| Work in progress | 0.00 | 225.00 | `hull-1` |
| Ships, stations, machines | 12,300.00 | 12,604.00 | One hauler lost, one bought, one tank built |
| Rights | 0.00 | 60.00 | Licence with 20 days left |
| Debts | −1,060.00 | −1,875.00 | Loan 800, yard 1,060, interest 15 |
| **Net assets** | **19,225.00** | **18,339.67** |  |

19,225 + 380 brought by pilot-6 − 100 shared out + 31 unexplained − 1,196.33 = 18,339.67.

## What an outsider can check

```mermaid
flowchart LR
  S["plates-sold-3<br/>20 plates go to Vega"] --> B["Books<br/>20 × 12 = 240"] & P["Posted fill<br/>20 × 10 = 200"]
  B --> X["Statement<br/>sold on exchanges 1,760.00"]
  P --> C["Counters of the pilots<br/>rose by 1,720.00"]
  X & C --> N{{"contradicted"}}
```

| The books say | Amount | The public files allow | Verdict |
| --- | ---: | ---: | --- |
| **Sold on exchanges by its pilots** | **1,760.00** | **1,440.00 to 1,720.00** | **contradicted** |
| All goods sold | 1,760.00 | 1,440.00 or more | bounded |
| Missions | 135.00 | 135.00 | verified |
| Mined | 1,020 | 1,020 | verified |
| Made by hand | 220 | 220 | verified |
| Missions done | 2 | 2 | verified |
| Ships lost | 1 | 1 | verified |
| Ships lost in battles | 1 | 1 | verified |
| Bought from Kestrel | 1,260.00 | 860.00 to 1,560.00 | bounded |
| Hours online | 428 h | 313 h to 428 h | bounded |
| Members at the end | 6 | 6 | verified |
| Stations at the end | 4 | 4 | verified |
| Cash at the end | 5,152.00 | 0.00 or more | undetermined |

The rules are in [Public data](../../docs/public-data.md). `public/` holds the files, `public/claims.json` the assumptions behind each verdict. This galaxy has nothing to do with the one in `examples/public`, only the names are the same.

## Small traps

| Where | What is right |
| --- | --- |
| `guests-7` stands in the file twice | It counts once |
| `fuel-quarry-again`, `fuel-quarry-void` | The same fuel entered twice, then taken back |
| `errand-2`, `errand-2-right` | Typed 54, corrected to 45 |
| `count-5-quarry` | Nobody could count: unknown, never zero |
| `count-5-money` | 36.00 short on day 5. The late receipt of story 6 explains it, and the books close the gap themselves |
| `water-day-6` | Freight inside the price: 60 water cost 600 + 30, so 10.50 each |
| `trip-2-land`, `trip-4-land` | One trip, two goods. The bids seen on landing share the 35.00: 20 × 10 against 10 × 20, so 17.50 each |
| `parcel-1` | Kestrel carries 200 ore for 110.00. It costs 1.05 each instead of 0.85. The next haul joins the pool before the job ends: (210 + 170) ÷ 400 = 0.95 each, so 80 plates cost 6.50 instead of 6.00 |
| `bid-1`, `ask-1` | Orders that fill in part. The rest comes back |
| `package` | One price for three services, shared by the posted prices |
| `berth-ahead`, `berth-done` | Paid on day 3, earned on day 7 |
| `crates-1` | Thirty medicine of Vega on board. They are never stock of Lantern |
| `contract-1` | A promise to buy 100 water: a commitment of 1,000.00, no debt |
| `reserve:water` | 500.00 set aside. It is counted, so nobody calls it forgotten |
| `share`, `share-paid` | 120.00 for the members. No cost. Pilot-6 had paid in 100.00 less than a week before, so these 20.00 are a loan that goes back, and 100 − 20 = 80 stay paid in |
| `toll` | 4.00 without a purpose. The flows ask what it was for. Pilot-4 paid it and also hauled ore, so they cannot say what came of `haul-ore` |

## Change the world

```mermaid
flowchart LR
  W["world.py<br/>what happened"] & P["plan.py<br/>purposes, prices"] & S["stories.py<br/>amounts by hand"] & O["public/world.json,<br/>claims.json"] --> R{{"python3<br/>world.py"}}
  R --> E["events, policies,<br/>public files, this page"] --> T{{"python3 tests/book.py<br/>PROGRAM Lantern"}}
```

The test compares the program with the amounts in `stories.py`. After a change, work them out again by hand first.
