# An invented public feed

Five nightly builds of a made-up galaxy in the exact form of the real files, with the true history beside them. Use it to test a verifier: every verdict below was worked out by hand from the log. The rules are in [Public data](../../docs/public-data.md).

```mermaid
gantt
  dateFormat YYYY-MM-DD HH:mm
  axisFormat %e %b
  section Builds
  build 1 :milestone, 2026-11-02 04:13, 0m
  build 2 :milestone, 2026-11-04 04:12, 0m
  build 3 :milestone, 2026-11-07 04:14, 0m
  build 4 :milestone, 2026-11-09 04:13, 0m
  build 5 :milestone, 2026-11-12 04:13, 0m
  section Periods
  the week :2026-11-03 00:00, 2026-11-10 00:00
  on builds 2 and 4 :2026-11-04 04:12, 2026-11-09 04:13
  on builds 3 and 4 :2026-11-07 04:14, 2026-11-09 04:13
  section Lantern
  pilot-1, pilot-3, pilot-5 :2026-11-01 12:00, 2026-11-12 12:00
  pilot-2 until 8 Nov 09.00 :2026-11-01 12:00, 2026-11-08 09:00
  pilot-4 from 5 Nov 12.00 :2026-11-05 12:00, 2026-11-12 12:00
```

| File | What it is |
|---|---|
| `world.json` | Opening counters, factions, stations. Build times: `counters` is the moment the counters were read, which a real reader never learns. |
| `activity.ndjson` | What really happened, 36 events. The only source of every number. |
| `2026-11-*/` | One folder per build: manifest, players, factions, achievements, battles |
| `saved/fills.json` | The live page of posted fills as saved on 10 November at 00:20 |
| `claims.json` | Nineteen claims of a careless statement, with the truth and the verdict to reach. `assumes` leaves out `files-authentic` and `counter-only-grows`, which stand behind every verdict, and `joined-dates-true`, which stands behind every one about members. |
| `make.py` | Writes the files from the log. `--check` compares the committed ones with it. |

## The claims

Amounts of credits are centi-credits. "Allowed" is what the files leave possible.

| Claim | Period | Says | True | Allowed | Verdict |
|---|---|---:|---:|---|---|
| Items crafted | builds 2 to 4 | 335 | 335 | 335 | verified |
| Items crafted | builds 3 to 4 | 135 | 135 | 0 to 245 | bounded |
| Missions | builds 2 to 4 | 1 | 1 | 1 | verified |
| Income besides the exchange | builds 2 to 4 | 90,000 | 90,000 | 90,000 | verified |
| Members' own exchange sales | builds 2 to 4 | 40,000 | 40,000 | 0 to 1,710,000 | bounded |
| **Items crafted** | week | **700** | **485** | **335 to 545** | **contradicted** |
| Items crafted | from 5 November | 335 | 335 | 186 to 395 | bounded |
| Ore mined | week | 370 | 370 | 120 to 910 | bounded |
| Members' own exchange sales | week | 1,440,000 | 1,440,000 | 300,000 to 1,710,000 | bounded |
| Income besides the exchange | week | 90,000 | 90,000 | 90,000 to 1,350,000 | bounded |
| Sales of the group | week | 1,630,000 | 1,630,000 | 1,630,000 or more | bounded |
| Trades | week | 5 | 5 | 2 to 7 | bounded |
| Ships lost | week | 2 | 2 | 2 | verified |
| Ships lost in battles | week | 1 | 1 | 1 | verified |
| Bought from Kestrel | week | 100,000 | 100,000 | 100,000 | verified |
| Bought from Vega | week | 50,000 | 50,000 | at least 50,000, at most 0 | conflict |
| Stations at the end | week | 3 | 3 | 3 | verified |
| Members at the end | week | 4 | 4 | 4 | verified |
| Closing cash | week | 1,520,000 | not in the log | 0 or more | undetermined |

| Limit | Where it comes from |
|---|---|
| Crafted since 5 November, at least 186 | An unlock. `pilot-3` reached 10,000 items on 5 November, so the counter stood at 9,999 or less when that day began. Without it the floor would be 120. |
| Bought from Kestrel, exactly 100,000 | The posted fill is the floor. The rise of Kestrel's own counter is the ceiling. Lantern pays neither tax nor fee at its own station. |
| Bought from Vega, floor above ceiling | Vega sold through its faction's order, which moves no counter. An outsider cannot know that. So there is no verdict: print both numbers. |
| Lost in battles, at most 1 | This galaxy is quiet, so its battle list counts as whole up to gaps of three days (`longestGapMs`). For the real list the limit is three hours. |

## Traps in the log

| Event | A careless verifier says |
|---|---|
| Water sold on 4 November at 04:11:30, after the counters were read and before `built_at` | The counters rose by at least 300,000, so the true 40,000 is a lie |
| 15 plates made on 7 November at 04:16, after `built_at` and before the counters were read | The counters rose by 120 from build 3 to build 4, so the true 135 is a lie |
| `pilot-2` leaves on 8 November and mines 500 more the next hour | Lantern mined those too |
| `pilot-4` sold plates two hours before joining | Lantern sold them |
| `pilot-5` is called `pilot-6` from 10 November | One member left and a stranger with five lost ships came |
| A pirate crew member named `kestrel` is destroyed on 9 November | The carrier Kestrel lost a ship |
| `pilot-5` loses a second ship in an uncharted system on 6 November | The battle list shows one loss, so the claim of two is a lie |
| `pilot-3` sells plates for the faction on 8 November | The counters show less than the statement, so the statement is a lie |
| `pilot-1` sells coolant to `pilot-3` on 3 November | The fills of members add up to 1,650,000, so the 1,630,000 of the statement hide a sale |
| A sale of `pilot-1` on 9 November reaches `exchange_credits_earned` but not `credits_earned` | Take one counter off the other: the members earned less than nothing besides the exchange, so the mission is a lie |
| Nine deals name a member, but only five were a member's instant order | Four trades are missing from the counter |
| Vega sells coolant to `pilot-3` through its faction's order on 7 November | Vega's counter did not rise, so the purchase is made up |

## Run it

```sh
python3 examples/public/make.py --check
python3 tests/public_feed.py --invented
```
