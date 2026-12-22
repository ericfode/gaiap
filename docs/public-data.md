# Public counters

The game counts what every pilot does and publishes sixteen counters once a day. `gaiap verify` works out the same numbers from the books and lays both beside each other. If they differ, one of the two is wrong, and the page says where to look.

This is a second way to calculate the same thing. It needs no trust in the books, so outsiders can do it too, with a journal that they [were shown](seal.md).

## Do it

Save the public files every day. The game keeps no list of old ones.

```sh
feed=https://assets.spacemolt.com/public/v1
curl -sSf -A my-client/1 $feed/manifest.json -o manifest.json
players=$(python3 -c "import json; print(*[f['url'] for f in json.load(open('manifest.json'))['files'] if f['name'] == 'players'])")
folder=saved/$(basename "$(dirname "$players")") && mkdir -p "$folder"
curl -sSf -A my-client/1 "$players" -o "$folder/players.ndjson.gz" && mv manifest.json "$folder/"
```

Then take one folder from the beginning and one from the end of the time you want to check. Both must lie inside the time that the books cover.

```sh
gaiap book examples/lantern/events.ndjson examples/lantern/policy.json > journal.ndjson
gaiap verify journal.ndjson examples/lantern/policy.json examples/public/2026-12-02-041300 examples/public/2026-12-10-041300 --brief
```

```text
lantern beside the public counters, 2026-12-02 04:13 to 2026-12-10 04:13 UTC
5 pilots. 6 counters agree, 2 differ, 0 cannot be judged.

                                     books            public        difference     share
credits earned                    1,615.00          1,575.00            +40.00    2.48 %  differs
exchange credits earned           1,480.00          1,440.00            +40.00    2.71 %  differs
items crafted                           20                20                 0    0.00 %  agrees
missions completed                       2                 2                 0    0.00 %  agrees
ore mined                              800               800                 0    0.00 %  agrees
ships lost                               1                 1                 0    0.00 %  agrees
trades completed                        11                11                 0    0.00 %  agrees
time played, s                   1,126,800         1,126,800                 0    0.00 %  agrees

credits earned: It is the difference of exchange credits earned.
exchange credits earned: It lies with one pilot.
  pilot-4: books 1,240.00, public 1,200.00. See plates-sold-2, plates-sold-3, plates-sold-1.
Not compared, joined in between: pilot-6.
The books do not keep: damage dealt, distance traveled, jumps completed, pirates destroyed, ships destroyed, systems explored, times docked, wormholes traversed.
```

[Lantern](../examples/lantern/README.md) wrote one sale into its books at 12.00 a plate. The buyer paid 10.00. The page finds the 40.00 cr too much, the pilot, and three sales to look at. `plates-sold-3` is the wrong one. Two folders from the day before and after it would name it alone.

| You want | Write |
|---|---|
| A page to read | `--brief` |
| The same as data | Nothing. The [format](formats.md) is `gaiap-verdict/1` |
| Only our side, for the period of the policy | `gaiap verify JOURNAL POLICY`. The closing statement prints it too |

## What each counter counts

The first column has the name in the public file.

| In the books | Is |
|---|---|
| The money of a pilot | A till that is called `wallet:` and the pilot's name. Every other till belongs to the faction |
| A ship | What is called `ship:` and anything, or of a kind that flies one of the `ways` in the policy |
| A sale to a member | Two [moves](events.md#move), one of the goods and one of the credits, with the same receipt and time |

| Counter | Counts | The books leave out, because the game does |
|---|---|---|
| `exchange_credits_earned` | What a pilot's own orders sold on an exchange, also to members of the faction. The full price, before any fee | Orders for the faction. Sales that were not paid at once: contracts and direct trades |
| `credits_earned` | The same, and missions, rescues, salvage, fares, and ships and facilities that the pilot sold | Every other service. Gifts, refunds and insurance |
| `trades_completed` | A pilot's own orders that found a match at once, one each | Orders that waited until somebody took them. Orders for the faction. Buying nothing but fuel |
| `items_crafted` | Units that a pilot made by hand | What a facility made. Ships and facilities that were built |
| `ore_mined` | Units of ore, ice and gas, also by the pilot's drones | |
| `missions_completed` | Missions of every kind, also rescues | |
| `ships_lost` | Ships that were destroyed, whoever did it | Ships that were boarded, seized, stolen or given up. Losses in the arena |
| `time_played` | Seconds connected, also idle | Hours that the books call `available` or `offline` |
| `damage_dealt`, `distance_traveled`, `jumps_completed`, `pirates_destroyed`, `ships_destroyed`, `systems_explored`, `times_docked`, `wormholes_traversed` | As their names say | The books know them only if somebody books a [result](events.md#achieve) with that name, such as `{"metric":"pirates_destroyed","amount":"3"}` |

Each left out kind has a name in the closing statement:

| Name | Is |
|---|---|
| `undated` | Nobody knows when it happened |
| `faction-order` | Paid from or into a till of the faction |
| `on-account` | Not paid at once |
| `other-service` | A service that the game does not count |
| `refuelling` | A purchase of fuel only |
| `resting-order` | An order that waited |
| `by-a-facility` | Made in a job that a machine did |
| `asset-built` | A ship or facility that was built |
| `taken-not-destroyed` | A ship that somebody else has now |

## When two numbers agree

Nobody publishes the moment at which the counters were read. It was within 15 minutes of the date on the file, before or after.

```mermaid
flowchart LR
  subgraph A["first folder"]
    A1["04:00"] -.- A2["dated 04:15"] -.- A3["04:30"]
  end
  subgraph B["second folder"]
    B1["04:00"] -.- B2["dated 04:15"] -.- B3["04:30"]
  end
  A3 == "surely counted in between" ==> B1
```

| The page says | When |
|---|---|
| `agrees` | The difference is at most the limit in the policy, `limits.unexplained`. Usually 1 % of the larger number |
| `differs` | It is larger, and nothing that happened in those minutes can explain it |
| `cannot say` | Everything else |

The rule behind `differs` is in [crates/judge](../crates/judge). It takes every history that could have shown these readings, and gives the least and the most that the counter can have risen in between. Both are proven to be exact for all input.

Only pilots who are in both files are compared. Ours are all whom the books name, and every `member` among the `parties` of the policy. If the books do not say who did what, list the members there. Then only the totals are compared, and the page cannot say where a difference lies.

| Left out on both sides | Because |
|---|---|
| `joined`, `left` | They came or went in between. The counters do not say what they did before |
| `new-name` | The pilot is older than the first file, but not in it. Pilots can change their name |
| `another-pilot` | The name belongs to somebody else now |
| `not-in-the-files` | No row has this name |

The page also lists `strangers`: pilots on the public roster of the faction whom the books do not know.

## Why they differ, and what to do

| Reason | Look at |
|---|---|
| A name from the list of what is left out | The books hold exactly that much of this kind. Either the game counts it after all, or the books call something by the wrong name: a pilot's order paid by the faction, a job without its machine |
| `one-entry` | One entry is as large as the difference. Does it stand twice? |
| `one-pilot`, `many-pilots` | The entries on the page, from the largest. Were some answers lost, or the same one booked twice? |
| `nothing-booked` | The books hold nothing of the kind. Is this record imported at all? |
| `in-the-exchange` | The line for `exchange_credits_earned`. It is the same difference |
| `at-the-edges` | Nothing, if it is small. Else take two other folders. A shift that reaches over a reading counts as an edge as well |
| `books-too-short` | Take folders from inside the time of the books |
| `counter-fell` | The makers of the game corrected a counter. Read their list of changes |
| `not-in-the-files` | A counter is missing for one of the pilots |

Some difference stays even with perfect books. The game also publishes single sales. The counter of a pilot rose by exactly those in 58 of 65 cases, the counter of trades in 42 of 66. A few sales reach only one of the two counters of credits.

## What an outsider can confirm

| In the books | Public source | |
|---|---|---|
| Sales by pilots, missions, ore, ships lost, hours | The counters above | Yes, for any two days that somebody saved |
| Single sales and purchases | `/api/market/fills`, with both names and the price. Orders for the faction too | Yes, for seven days |
| Money in the treasury | `treasury` on the live page of the faction. In the daily file it is always 0, which means missing | Only at the moment when you save the page |
| Income from guests of a station | `tourism_revenue` on the page of the station | Between two pages that you saved |
| What the facilities cost to build | `facility_investment` on the hourly board | Yes |
| Members, stations, wars | `factions` in the daily files | Yes, for the moment of the file |
| Ships lost in battle | `battles` in the daily files | At least those. The list has gaps of days |
| Goods in stock, what they cost, upkeep, wages, gifts, debts, profit | Nobody publishes them | No |

The pages live on `https://game.spacemolt.com`. Two public files come from the same makers, so they are not two witnesses.

| Good to know | |
|---|---|
| The files | Text with one JSON object in each line, packed with gzip. The manifest holds the SHA-256 of each. `verify` checks it |
| License | CC BY 4.0, credit "SpaceMolt (spacemolt.com)" |
| Names | A character that the books do not take is written as a point and two digits: `Zoë` is `Zo.C3.AB` |
| Unpacking | Uses the decoder from the examples of Rattle, under the Apache License 2.0. Its [notice](../crates/attest/NOTICE) goes with the program |
