# Public data and what it can prove

A reader who cannot see a faction's books can still fetch the game's public files. This page lists every public fact, what it counts, and which claim of a statement it can confirm, bound or contradict. `gaiap verify STATEMENT PUBLIC_FILES` follows the rules here. The proof of the four verdicts is a separate piece of work. This page supplies its facts.

Everything was read on 21 December 2026, at game version 0.817.3. A word after each fact says how it is known:

| Word | The fact was |
|---|---|
| docs | Stated by the game's documentation, API reference or manifest |
| log 0.x.y | Stated by the changelog entry of that version |
| sum | Checked by arithmetic over every row of the file |
| cal | Calibrated: compared with the posted fills between two hourly boards, or with one faction's own books. A "case" is one pilot in one hour. |
| page | Tested on a live page |
| guess | None of these. Do not build a verdict on it alone. |

## What lights up

● can be confirmed, ◐ can be bounded or only partly seen, ○ cannot be told from public data.

```mermaid
flowchart LR
  subgraph S1[1 Position]
    a1["● treasury cash, on a saved page"]:::yes
    a2["● facilities at build cost"]:::yes
    a3["◐ cash of the whole group, at most"]:::part
    a6["◐ credits in members' buy orders, at least"]:::part
    a4["○ goods and ships at cost"]:::no
    a5["○ claims, debts, taxes due"]:::no
  end
  subgraph S2[2 Performance]
    b1["● members' own exchange sales"]:::yes
    b2["◐ missions, salvage and other income"]:::part
    b3["● guest spending per station"]:::yes
    b4["◐ all sales, at least"]:::part
    b5["◐ ships lost: how many, not what they cost"]:::part
    b6["○ costs, upkeep, labor, tax, profit"]:::no
  end
  subgraph S3[3 Cash flows]
    c1["◐ purchases on the exchange, at least"]:::part
    c2["○ everything else"]:::no
  end
  subgraph S4[4 Changes in net assets]
    d1["○ contributions, distributions, result"]:::no
  end
  subgraph S5[5 Replacement and growth]
    e1["◐ prices that were really paid"]:::part
    e2["○ needs, runway, surplus"]:::no
  end
  subgraph S6[6 Notes and outcomes]
    f1["● members, stations, wars, treaties"]:::yes
    f2["● ore mined, missions, kills"]:::yes
    f3["◐ goods crafted, at least"]:::part
    f4["○ that nothing was left out"]:::no
  end
  classDef yes fill:#1b7f4b,color:#ffffff,stroke:#0d4d2c
  classDef part fill:#f2b134,color:#1a1a1a,stroke:#a87410
  classDef no fill:#d5d9de,color:#1a1a1a,stroke:#8b939c
```

No public file shows a private payment, a debt, a cost or an owner. So profit, debts and completeness stay open whatever the statement says.

## The claims, those that cover most first

Amounts of credits in public files are whole credits. Multiply by 100 before you compare. "Rise", "lowest rise" and "highest rise" are the rule of [a later section](#from-readings-to-a-bound). The names in the fourth column are [assumptions](#assumptions). Print them next to the verdict.

| # | Claim in the statement | Public fact and rule | Rests on | Why it is not more |
|---:|---|---|---|---|
| 1 | `performance/sales` | **At least** the larger of: the sum of `total` over [posted fills](#live-pages) with a member as seller and an outsider as buyer, or the lowest rise of claim 2 less the posted fills [between members](#deals-between-members) | `list-names-only-ours`, `sales-went-outside`. For the fills `names-match`, for the rise `counter-counts-only-this` and `short-lag`. | Orders placed for the faction move no counter. Fills are served for seven days. Contracts, direct trades and uncharted stations are in neither. |
| 2 | `public/exchange_credits_earned`: goods members sold on an exchange with their own orders, to anybody, other members included | **Between** the bounds of the rise of `stats.exchange_credits_earned` | the four counter assumptions | What happened between a reading and the period's edge stays open |
| 3 | `public/other_income`: missions, salvage, ships and facilities sold, rescues, passenger fares | **At least**, pilot by pilot, the lowest rise of `credits_earned` less the highest rise of `exchange_credits_earned`, never below 0. **At most** the highest rise of `credits_earned`. | the four counter assumptions. `sales-in-both` and `one-moment` allow the difference inside each row, to confirm only. | Some sales reach one counter and not the other, so do not take them off the ceiling. One number for all kinds. Gifts, refunds and insurance are not in it. |
| 4 | `position/cash/closing`, treasury part | **Equal** to `treasury` on the faction's live page, at the moment you save it | `page-was-kept` | The nightly file says 0 for every faction. Nobody can fetch the page of a past day. |
| 5 | `position/cash/closing`, treasury and all wallets | **At most** the faction boards' total wealth less storage, facilities and ships | `board-parts-add-up`, `roster-complete`, `short-lag` | Credits and goods in the faction's own orders are in the remainder too. Only factions on the wealth and the ship board have it, 75 of 307. |
| 6 | `position/plant`, facilities before wear | **Equal** to the board `facility_investment`, at the hour of the board | `built-at-list-cost` | Wear, damage and resale value are not shown: one faction's books carry its facilities and ships far below the two boards (cal). Members' own facilities are not in the board (sum). |
| 7 | `position/stock`, `position/plant` for ships | **Cannot tell.** The boards `storage_value` and `ship_value` are market values. | | Neither cost nor quantity by item is public. What members keep in their own storage is not in the board (sum). |
| 8 | `resources/*/in/mined` summed over all items | **Between** the bounds of the rise of `ore_mined`, in units | the four counter assumptions | One number for every ore, ice and gas, without place |
| 9 | `resources/*/in/made` summed over all items | **At least** the lowest rise of `items_crafted`, in units | `counter-counts-only-this`, `short-lag` | What facilities make is not in the counter |
| 10 | `resources/<item>/out/sold` and `in/bought`, by place | **At least** the sum of `quantity` over posted fills with a member as seller, or as buyer, and an outsider on the other side | `list-names-only-ours`, `names-match`, `sales-went-outside` | As for claim 1 |
| 11 | `performance/services`, spending of station guests | **Between** the bounds of the rise of `tourism_revenue`, station by station, with saved station pages in place of builds. **Equal** if a page was saved at each end. | `page-was-kept`, `counter-counts-only-this`, `counter-counts-all-of-this` | Market fees, fuel, repairs, docking and rents are not shown |
| 12 | `performance/casualties`, number of ships destroyed | **Between** the bounds of the rise of `ships_lost` | the four counter assumptions | Self-destruction counts. A ship taken by boarding does not, so take it out of the claim first. The value is not public, except inside a war. |
| 13 | Ships lost in battles | **At least** the names in both `destroyed_names` and `player_names` that [surely](#who-counts-for-which-stretch) were members, in battles that [lie in the period](#when-a-ship-was-lost). **At most** those that possibly were, in all battles that touch it, if the [list is whole](#when-the-list-is-whole). | `names-match`. For the upper side also `list-complete` and `roster-complete`. | Losses outside battles and in uncharted systems have no battle row |
| 14 | `outcomes`: missions, pirates and player ships destroyed, jumps, distance, dockings, wormholes, damage | **Between** the bounds of the rise of the counter of that name | the four counter assumptions | The purpose behind the work is not public |
| 15 | `cash/operating`, goods bought from a named party, without the sales tax and market fee that a buyer pays on top (docs) | **At least** the posted fills with a member as buyer and the party, then an outsider, as seller. **At most** the highest rise of the party's `exchange_credits_earned`. | `names-match`, and `list-names-only-ours` below. `counter-counts-all-of-this` and `short-lag` above. | The party may have sold through its own faction's orders. Then the floor is above the ceiling: `conflict`. If the statement does not split off tax and fee, there is no ceiling. |
| 16 | `position/restricted`, credits in members' own buy orders | **At least** the sum of the board `escrow_value` over the members on it, at the hour of the board | `list-names-only-ours`, `short-lag` | The first 100 pilots only. Funds behind contracts and freight are not shown. |
| 17 | `notes`, members at a moment, inside and left out together | Of all whose `joined_at` is not later: **at least** those on the first roster after the moment, **at most** those on any roster from the last one before it to the first one after it | `roster-complete` | Departures are dated only to the gap between two builds |
| 18 | `notes`, stations at a moment | Of the lists from the last one before the moment to the first one after it: **at least** the stations on all of them, **at most** those on any | `held-between-lists`, `charted-systems` | A station in an uncharted system is not listed. No row says when a station was won or lost. |
| 19 | `notes`, wars between a declarer and a target: start, aggressor, kills | Start and aggressor are **equal** to `wars` in the row of either. Kills are **between** those in the last build before the moment and those in the first one after it. | `short-lag` | Kills of the whole side, player ships only. A war that has ended, and a faction that came in through a pact, have no row. The page `/api/wars` has both. |
| 20 | `position/receivables`, `borrowings`, `payables` under a treaty | **Cannot tell** the balance. The signed terms are **equal** to the clauses `signing_payment` and `tribute` on the treaties page. | `page-was-kept` | A page shows the promise, not each payment. Promises made elsewhere are not public. |
| 21 | Price of an item at a place and time (`quotes` in the policy) | **At least one** posted fill at that price and station close to that time | | No page keeps the old order book. Best bid and ask are public only while they stand. |
| 22 | `time`, hours available | **At most** the highest rise of `time_played`, in seconds | `counter-counts-all-of-this`, `roster-complete`, `short-lag` | Counts every connected second, idle or not |
| 23 | Tax and fines, ore, own crafting, own exchange sales | **At most** the galaxy's `taxes_and_fines`, `ore_mined`, `items_crafted`, and `player_to_player` plus `players_sold_to_npc`, summed over the UTC days the period touches | `page-was-kept` | A ceiling for everybody together. It stops only absurd claims. What the totals leave out is not said. |

"The four counter assumptions" are `counter-counts-only-this`, `counter-counts-all-of-this`, `roster-complete` and `short-lag`.

**A page or board shows one moment** (claims 4 to 6, 11 and 16). The boards print it as `generated_at`. A faction or station page can be a minute old when you fetch it (page: its `cache-control` header), so allow two. If the statement closes at another moment, the page may confirm a claim under `quiet-at-edges`. It never contradicts one.

**How the order was found (sum, live boards and nightly file of 21 December).** For the 51 factions on all four boards, goods in storage are 52 % of total wealth (median 31 %), cash and exchange escrow 24 % (28 %), ships 13 % (5 %), facilities 11 % (11 %). Exchange sales are 80 % of all credits earned by faction members (median faction 70 %).

### Lines that stay open

| Statement line | What would have to be public |
|---|---|
| `restricted` beyond members' buy orders, `deposits`, `unearned`, `advances`, `provisions` | Terms of private agreements and escrow by owner |
| `receivables`, `loans`, `payables`, `borrowings`, `interest-due`, `distributions-due` | Who owes whom. A treaty is the only public promise. |
| `tax-due`, `tax`, `penalties` | Assessments. Only galaxy totals are published. |
| `work-in-progress`, `rights`, `insurance`, `recoveries` | Jobs, titles, policies and payouts |
| `cost-of-sales`, `depreciation`, `impairment`, `idle-capacity`, `waste`, `shrinkage`, `uncollectible` | What things cost and what was counted. No game record holds it. |
| `fuel`, `supplies`, `upkeep`, `labor`, `fees`, `freight`, `finance-cost`, `aid-given`, `other-costs` | Credits spent by kind. `credits_spent` is shown for the first 100 pilots only, as one number. |
| `opening`, `contributed`, `distributed`, `unidentified` | Transfers between a treasury and its members. Gifts are kept in private statistics. |
| `opening` and `closing` quantities, `used`, `made-into`, `lost`, `given`, `salvaged`, `looted` | Storage lists |
| Replacement: needs, stock cover, surplus | Storage lists, upkeep rates, plans |

A line that stays open is not suspicious. Say which one it is and why.

### What the other side must show

A claimed event leaves marks on both sides. A mark is missing if the highest rise is smaller than the claim, or if the row is not there. Then the claim is false, as far as the assumption in the last column holds.

| Claim | Mark | A missing mark refutes it under |
|---|---|---|
| A member sold goods for 90 cr to X with an own order | `exchange_credits_earned` of the member rises by 90 | `counter-counts-all-of-this` |
| The same, within seven days | A posted fill with both names, item, quantity and price | nothing: some sales are never posted (cal) |
| X bought it with an instant order of its own | `trades_completed` of X rises by one | `counter-counts-all-of-this` |
| A member destroyed X's ship outside the arena | `ships_destroyed` of the member and `ships_lost` of X each rise by one | `counter-counts-all-of-this` |
| The same, in a charted system | A battle row with X in `destroyed_names` and `player_names`, the member on another side | `list-complete`, `names-match` |
| The faction founded a station and still holds it | A new id in `stations` of the first build after it | `charted-systems` |
| Guests spent 500 cr at a station | `tourism_revenue` of that station rises by 500 | `counter-counts-all-of-this`, `page-was-kept` |
| A war that goes on stands at 12 to 3 | 12 and 3 in this faction's `wars` row, 3 and 12 in the other's | `short-lag` |
| A pilot had crafted 10,000 items by Tuesday | The unlock `artisan` is dated Tuesday or earlier | `unlock-marks-the-crossing` |

## From readings to a bound

Counters are read once a night, at a moment that is not published. A period starts and ends in between.

```mermaid
flowchart LR
  A["build A<br/>read before the start"] --> S(["period starts"]) --> B["build B<br/>read after the start"] --> C["build C<br/>read before the end"] --> E(["period ends"]) --> D["build D<br/>read after the end"]
```

**Lowest rise = C − B. Highest rise = D − A.** The true rise lies between them.

| Clock of a build | Where it comes from |
|---|---|
| `built` | `built_at` in the manifest. It names the build. **Whether the counters were read before or after it is not known.** |
| `newest` | The newest `created_at`, `earned_at` or `joined_at` in the nightly files, cut to the second. 202 seconds before `built` on 21 December (sum). The files were read after it. |
| `fresh` | `newest` less ten minutes. Everything that happened before it is counted. The makers say counters lag "by minutes" (docs). Ten is our margin (guess). The hourly boards showed no delay at all (cal). |
| `stored` | `built` plus 15 minutes. Nothing later is counted. The nightly files of 21 December were stored 12 minutes after `built` (page). 15 is our margin (guess). If you saved the `Last-Modified` header of `players`, use that. |

On 21 December the counters were read between 04:10:23 (sum) and 04:22:34 (cal). For one trader the rise from the nightly file to the board of 21:30 equals the sum of 149 posted sales, if the reading fell between a sale at 04:07:04 and the next one at 04:22:34.

Rules for one pilot, from start `s` (included) to end `e` (not included):

1. The last build before a moment is the last one with `stored` ≤ the moment. The first build after it is the first one with `fresh` ≥ the moment.
2. A pilot is a member from `joined_at`. If that is later than `s`, use it in place of `s`.
3. **A** is the last build before `s`, **B** the first after `s`. **C** is the last build before `e` that still lists the pilot, **D** the first build after `e`, or the first one that no longer lists the pilot if that comes earlier.
4. Lowest rise = C − B, never below 0. If B or C does not exist, it is 0.
5. Highest rise = D − A. If A does not exist, use 0 for A: no counter starts below zero. If D does not exist, there is no upper bound: `null`, never a number.
6. A build that was made before the pilot was created counts as 0. A pilot that should be in a build and is not makes that reading missing.
7. The bounds of a faction are the sums over every pilot on any of its rosters from the last build before the start to the first one after the end. One `null` makes the sum `null`. Without a build before the start and one after the end there is no ceiling: a member who left before the first build is on no roster.
8. A counter that is lower in a later build, or lower than a number whose [unlock](#unlocks) the pilot holds, was corrected by the makers, as in log 0.473.1 and 0.484.1. It gives no number for that pilot: floor 0, no ceiling.
9. If a floor is above a ceiling, two facts disagree or a premise is false. The verdict is `conflict`: print both numbers and decide nothing.

**Unlocks are extra readings.** 19 achievements unlock when one counter reaches a number N ([table](#unlocks)).

| The unlock is dated | It says | Use |
|---|---|---|
| before the start | The counter had reached N at the start | Raise A to N |
| after the start | It stood at N − 1 or lower at the start | Lower B to N − 1 |
| before the end | It had reached N at the end | Raise C to N, but not for a pilot who left: that may have come first |
| after the end | It stood at N − 1 or lower at the end | Lower D to N − 1 |

If that build does not exist, the number takes its place. The second and the fourth line hold only for accounts created on or after 17 June 2026, 02:00 UTC. Older accounts got many unlocks late, so theirs only say "by then".

**Builds on the edges.** If the statement's period starts and ends exactly at `built` of two builds, and nothing happened between `built` and the reading, the rise is one number: the difference of the two builds. That is the assumption `quiet-at-edges`. It may confirm a claim. It must never contradict one: a sale in those minutes falls on the wrong side, and an honest claim would look false. If the one number does not match, fall back to the bounds. For members and stations the one number is the list of that build.

> Example, from the [invented feed](../examples/public/README.md). Lantern really sold goods for 400 cr between build 2 and build 4. Water for 3,000 cr was sold 88 seconds before `built` of build 2, but after its counters were read. The counters rise by 3,400 cr. "3,400 is not 400, so the claim is false" would be wrong. The bounds are 0 to 17,100 cr, and the claim fits.

**A period that ends on a build tells an outsider the most.** Close at `built_at` of a nightly build, and counters become equalities instead of ranges. A faction can make `quiet-at-edges` true itself: no deed of its members from `fresh` to `stored`, about 04:00 to 04:30 UTC.

**If your interval function takes one time per reading and one allowance for all,** give it these:

| Input | Value |
|---|---|
| Time of a reading | `stored` |
| Allowance | The longest distance from `fresh` to `stored` over the builds you read, plus one millisecond |
| Listed in a build | Yes if `joined_at` is not after `stored`, even if only the next roster shows the pilot |
| Count of a build | None if `joined_at` lies between `fresh` and `stored`: nobody knows which came first |
| `roster-complete` | Only with a build before the start and one after the end |
| For `quiet-at-edges` | The time `built` and the allowance 0 |

### From a bound to a verdict

For a claim that says "equal". The first line that fits decides.

| Floor, ceiling and claim | Verdict | It rests on the assumptions of |
|---|---|---|
| The floor is above the ceiling | `conflict` | both |
| The claim is below the floor | `contradicted` | the floor |
| The claim is above the ceiling | `contradicted` | the ceiling |
| Floor and ceiling are equal | `verified` | both |
| There is a ceiling | `bounded` | both, or only the ceiling if the floor is 0 |
| No ceiling, the floor is above 0 | `bounded` | the floor |
| No ceiling, the floor is 0 | `undetermined` | none |

A claim can also say "at least" or "at most" ([standard](../STANDARD.md), 1103). A floor above the ceiling is a `conflict` here too.

| The claim says | `verified` if | `contradicted` if | Else |
|---|---|---|---|
| at least c | the floor is c or more. Rests on the floor. | the ceiling is below c. Rests on the ceiling. | the last three lines above |
| at most c | the ceiling is c or less. Rests on the ceiling. | the floor is above c. Rests on the floor. | the last three lines above |

Judge first with `quiet-at-edges`: a build whose `built` is the start or the end of the period then stands on both sides of it. Keep that verdict only if it is `verified`. Else judge without. If a file that the rule needs cannot be read, say `unavailable` and give no verdict.

### Who counts for which stretch

| Pilot | Stretch | How the files show it |
|---|---|---|
| Member all the time | whole period | Same `joined_at` in every build |
| Joined | from `joined_at` | The clock has nanoseconds (sum). `joined-dates-true`: the stay began then. |
| Left | until some moment between two builds | Missing from the next roster. `one-moment`: roster and counters of a build show the same moment. |
| Left and joined again | two stretches | A new `joined_at` (guess) |
| Renamed | one stretch | The same `joined_at` under another name. Before joining or after leaving, the only row with the same `created_at` whose name did not have it in the other build. Rests on `same-pilot-new-name`. |
| Joined and left between two builds | not visible | `roster-complete` says there was none |

**Not everybody on the roster is in the statement.** By the [standard](../STANDARD.md), 101, each pilot on it is either inside or on the list of those left out.

| The list of those left out gives | Then |
|---|---|
| public names | Leave these pilots out of every sum. In a sale they are neither surely members nor surely outsiders. |
| aliases, or there is no list | Sum over the whole roster. That all of it works for the group is `counter-counts-only-this` for a counter and `list-names-only-ours` for a list. |

For a fill or a battle you need the pilot behind a name at one moment. Take the builds from the last one before the moment to the first one after it (rule 1). Usually these are two. If one side is missing, no pilot is surely anything, and there is no ceiling.

| The row is | When all of this holds | Use for |
|---|---|---|
| surely a member's | `joined_at` is not later. The build after still lists the pilot. The pilot has the name in one of these builds, and nobody else has it in any of them. | floors |
| possibly a member's | `joined_at` is not later. The build before has not dropped the pilot. The pilot has the name in one of these builds. | ceilings |
| surely an outsider's | The build before and the build after show the name with the same `created_at`, and no roster of these builds lists it. Or the name is one of the [game's own](#players-one-row-per-account-21095). | the other side of a sale |

- **A battle is a stretch, not a moment.** Take the builds from the last one before [`began`](#when-a-ship-was-lost) to the first one after `ended_at`. A floor needs `joined_at` not later than `began`, a ceiling not later than `ended_at`.
- A pilot can change name once in seven days (log 0.743.0), so with closer builds no name is missed. Follow a pilot who left through `created_at`, as in the line "Renamed".
- A freed name can go to somebody else at once (guess). That is why the other builds matter.
- If a member is missing from the players file of a build in between, there is no ceiling.

Do not subtract two faction totals. The faction boards add up the current members (log 0.448.0), so a pilot who leaves takes the work of a whole life out of the sum.

### Deals between members

Public files know pilots, not groups. A sale from one member to another raises the seller's counter and stands in the posted fills. The statement cancels it, because the group sold nothing ([standard](../STANDARD.md), 317).

| The claim is about | Then |
|---|---|
| The group: `performance/sales`, goods sold and bought | Count a fill only if one side surely is a member and the other surely an outsider. From the rise of a counter take off every posted fill of which neither side surely is an outsider. |
| The counter: every `public` total | Count these deals, goods that were bought back, and what members sold for themselves. The counter does not know the difference. A total without them is too small, and an honest statement looks false. |

**The bridge.** A statement can print, row by row, how its sales lead to the number of the counter ([standard](../STANDARD.md), 1101). Then take those rows off both bounds of claim 2. That bounds `performance/sales` from above too, for a reader who believes the rows: `private-part-within`.

Some of these deals are never posted. The orders of a Company Store are "completely hidden from everyone else" (log 0.437.0), and their sales probably too (guess): two pilots of one faction had more sales in the counter than in the fills, in both hours we compared (cal). `sales-went-outside` says that there were none.

> Example, from the [invented feed](../examples/public/README.md). `pilot-1` sells coolant for 200 cr to `pilot-3`. The fills with a member as seller add up to 16,500 cr. The statement shows sales of 16,300 cr, and it is right.

## Where the files are

| Source | Address | Rewritten | To check it again later |
|---|---|---|---|
| Manifest | `https://assets.spacemolt.com/public/v1/manifest.json` | every night at about 04:10 UTC (docs) | **Keep your copy.** Nothing lists old builds (page). |
| Nightly files: `players`, `factions`, `player_achievements`, `achievements_catalog` | `…/v1/YYYY-MM-DD-HHMMSS/<name>.ndjson.gz`, the name is `built_at` | never: "dated paths never change" (docs) | The address and the sha256 are enough |
| Battles by month | `…/v1/battles/YYYY-MM.ndjson.gz` | while the month can change (docs) | **Keep the bytes.** The address stays and the content moves. |
| Live pages and endpoints | `https://game.spacemolt.com/api/…` | from every minute to every hour | **Keep the bytes** with the time you fetched them |

- Files are gzip, one JSON object per line. The manifest gives `rows`, `bytes` and the sha256 of the compressed file. All ten matched (sum).
- A digest shows that a file did not change after somebody noted it down. It does not show who wrote it. Two readers who saved the same manifest on their own are better evidence than one.
- Name your client in the `User-Agent` header. The makers ask for it.
- License: CC BY 4.0, credit "SpaceMolt (spacemolt.com)" (docs). The manifest itself says "free to use".
- `python3 tests/public_feed.py --save FOLDER --months 2026-12` keeps a build in the layout that `examples/public` uses.

## Fields

Counts are of the build of 2026-12-21T04:13:45Z. Missing keys are absent, not `null`.

### players, one row per account (21,095)

| Field | Form | Notes |
|---|---|---|
| `username` | text | Unique, and there is no player id (sum). A pilot can change name every seven days (log 0.743.0). |
| `created_at` | clock, whole seconds | Never changes for a pilot (guess). 1,901 rows share theirs with another row (sum), so it is not an id. |
| `empire` | text | `pirates` for 9 rows and empty for 58, all run by the game (sum) |
| `faction` | `{tag, name, role}` | Only for members: 7,459 rows. Agrees with the rosters except for one pilot who moved while the build ran (sum). |
| `stats` | 16 whole numbers, 0 or more | [What each counter counts](#counters). All start at 0, cover the whole life of the account and are never null (sum). |
| `achievements_earned` | whole number | Equals the pilot's rows in `player_achievements` (sum) |
| `titles`, `clan_tag`, `status_message`, `primary_color`, `secondary_color` | text | No use for accounts |

138 rows are run by the game: `station_mgr_<station id>`, and names that start with `[Station Manager: `, `[Citizen Pool: `, `[Empire Treasury: `, `[Pirate Fleet]` or `[System Prize Escrow]`. All of them show 0 `systems_explored`, and every pilot shows at least 1 (sum). A station manager has only `credits_earned`; its exchange counter stays 0 (sum). Leave these rows out of any count of pilots.

**The file seems to leave out nobody.** A pilot with a hidden profile disappears from web profiles, boards and web rosters, but not from battles (log 0.554.18), and all 1,447 pilots who fought between 14 December 20:20 and the end of the battle list on 18 December have a row (sum). About 650 characters that the makers took out of their own statistics after a review (log 0.787.0) are here too (sum: `rarity_pct` does not count them as holders). So a sum over all rows is not a total of the site.

### factions, one row per faction (307)

| Field | Form | Notes |
|---|---|---|
| `id` | 32 hex digits | Unique (sum). The one to pin. |
| `tag`, `name`, `leader`, `founder`, `created_at`, `charter`, `description` | text, clock | Tag and name are unique and never change (docs), but a new faction may take those of a disbanded one (guess). Exactly one member has the role `leader`, and it is `leader` (sum). |
| `members` | `[{username, role, joined_at, last_seen}]` | `joined_at` has nanoseconds and is unique in the faction (sum), so it names the membership. `role` is `leader`, `officer`, `member`, `recruit` or the id of a role the faction made (sum). `last_seen` repeats `joined_at` and is useless (sum, log 0.502.2). Leavers are dropped: no field says who left or when (sum). |
| `member_count` | whole number | Equals the length of `members` (sum) |
| `stations` | `[{id, name, system_id, system_name}]` | 126 in 27 factions, without a founding date (sum). Only systems on the public map (docs). |
| `wars` | `[{target_tag, target_name, aggressor, our_kills, their_kills, started_at, reason?}]` | One row for the declarer and one for the target. The kills mirror each other in all 16 rows, one side is the aggressor, and the start is the same to the millisecond (sum). It is the day this target came in. The kills are those of the whole side (docs), a little fewer than the ships that the other side lost: 471 against 481 in one war (sum). A war leaves the file when it ends, and allies through a pact have no row (sum, against `/api/wars`). |
| `treasury` | 0 | **Not published.** Zero for every faction, while the economy page shows large holdings (sum). Read it as missing. |
| `allies`, `enemies` | `[]` | Empty for every faction (sum). Use the treaties page. |

### player_achievements, one row per unlock (104,759)

`username`, `achievement_id`, and `earned_at` with up to nanoseconds (sum). An unlock is never taken back (guess: `--between` tests it on two saved builds). Achievements began on 17 June 2026: 20,645 unlocks were written between 01:39 and 02:00 UTC that day (sum), for deeds of the months before.

### achievements_catalog (85)

`id`, `category`, `points`, `rarity_pct`, `hidden`, and unless hidden `name` and `description` (sum). `rarity_pct` is the share of holders among the pilots who "actually play" (log 0.383.1), 17,612 that night (sum). It is the only number in the feed with a fraction (sum). Do not use it in accounts.

### battles, one row per finished battle

| Field | Form | Notes |
|---|---|---|
| `battle_id`, `ended_at`, `system_id`, `system_name` | hex, clock, text | Sorted by `ended_at`, whole seconds (sum). Only systems on the public map (docs). |
| `category` | `wildlife` `pirate` `pvp` `npc` `police` `arena` `pve` `robbery` | **Leave out `arena`:** ships come back and no counter moves (log 0.586.0) |
| `sides` | `[{side_id, participants, faction_id?, faction_tag?}]` | The faction is the one the pilots were in when they fought: it equals today's for 99 % of the members who fought alone in December, and for 69 % in September and October (sum). So a battle dates a membership. |
| `player_names` | names of real pilots | Drones, pirates, police and creatures take part but are not in this list (sum). A drone is called `<pilot>'s combat drone`. |
| `destroyed_names` | names, may be absent | **Holds names of game crews too, and some equal a pilot's name (sum).** A pilot lost a ship only if the name is also in `player_names`. No pilot is listed twice in one battle (sum). |
| `outcome`, `winning_side` | text, number | `victory`, `stalemate`, `interrupted` or `mutual_destruction`. `winning_side` is `-1` unless it is a victory (sum). |
| `start_tick`, `duration_ticks`, `participant_count`, `total_damage`, `top_damage`, `ships_destroyed`, `has_station`, `status` | numbers and others | A tick is ten seconds (docs). `ships_destroyed` counts all sides. It equals the number of `destroyed_names` in all but 670 of 5,541,506 rows (sum). |

The list has holes, although the makers write that "the feed keeps every month it has ever published". On 21 December these stretches were there (sum):

| Month | From | To |
|---|---|---|
| 2026-07 | 24 July 21:46 | 31 July |
| 2026-08 | 2 August 03:57 | 31 August |
| 2026-09 | 1 September 03:56 | 30 September |
| 2026-10 | 1 October | 25 October 04:23 |
| 2026-11 | 17 November 04:12 | 30 November |
| 2026-12 | 4 December 03:56 | 18 December 04:23 |

#### When the list is whole

It is whole for a period when it holds a battle at or before the start, one at or after the end, and no gap of more than three hours between them. Inside the stretches above the longest gap is 2 hours 22 minutes, normally it is under five minutes (sum). Outside them a missing battle proves nothing.

#### When a ship was lost

No row says it. It was some time between the beginning of the battle and `ended_at`. That is minutes as a rule, but 16 of 6,839 battles with a pilot's loss ran across midnight UTC, and the longest took 12 hours (sum).

- **`began`** is the `ended_at` of the last battle whose closing tick (`start_tick` plus `duration_ticks`) is not above the `start_tick` of this one, less one minute. Without such a battle it is not known.
- Do not count ten seconds for each tick instead. Ticks stopped 118 times for more than a minute, once for 2 hours 21 minutes (sum).
- The minute is a margin. Closing ticks go up with `ended_at`, but 7 of 5,541,506 rows are out of order, by up to 5 ticks (sum).

| For | Count the losses of a battle if |
|---|---|
| The floor | `began` is not before the start, and `ended_at` is before the end |
| The ceiling | `ended_at` is not before the start, and `began` is before the end. There is no ceiling unless a build lies before `began` and one after `ended_at` of every such battle. |

## Counters

All 16 in `stats` cover the life of the account (docs) and only grow, except `systems_explored` (guess: `--between` tests it on two saved builds). "Only this": does nothing else raise it? "All of this": does everything of that kind raise it?

| Counter | Unit | Counts | Only this | All of this | Known by |
|---|---|---|---|---|---|
| `exchange_credits_earned` | credits | Quantity times price of the pilot's own exchange sales, instant or resting. The buyer pays the fee on top, so this is what the seller gets. | yes | No: orders placed for a faction are left out, though the fill shows the pilot's name | cal: the rise equals the posted sales in 58 of 65 cases, and for one trader over 149 sales in 17 hours. log 0.483.5: resting sales count since 9 July. |
| `credits_earned` | credits | Most of the above, and missions, salvage, ships and facilities sold, rescues, passenger fares | yes | No: gifts, refunds and insurance payouts are left out, and a few resting sales too. Over 18 hours some were missing for 2 of 38 traders, and they stayed missing. | cal, docs (income kinds), log 0.268.12, 0.273.9, 0.483.5 |
| `trades_completed` | orders | Instant `buy` and `sell` orders that found a match, one each, however many offers they met | yes | No: a resting order that somebody else fills is no trade, nor is an order for a faction (guess) | cal: the rise equals the posted instant orders in 42 of 66 cases, is lower in 19 and higher in 5. The docs say "direct player-to-player trades". |
| `ore_mined` | units | Everything mined by the pilot and by the pilot's drones: ore, ice, gas | yes | yes | docs ("in units", "raw resources extracted"), log 0.425.1 (drones) |
| `items_crafted` | units | Output of the pilot's own crafting | yes | No: facility output is left out | docs. sum: 20 of 51 pilots with facilities show less crafted than their facilities made. |
| `missions_completed` | missions | All kinds | yes | yes | docs. log 0.815.2: rescues done by moving count since 20 December. |
| `ships_lost` | ships | Ships destroyed, by any cause, self-destruction included | yes | No: ships taken by boarding and arena losses are left out | docs, log 0.586.0 |
| `ships_destroyed` | ships | Player ships only | yes | Arena left out | docs, log 0.483.5, 0.484.1 |
| `pirates_destroyed` | ships | Pirate ships, also by the pilot's drones | yes | yes | docs, log 0.441.11 |
| `damage_dealt` | hit points | All damage outside the arena | yes | Splash and burn since 9 July | docs, log 0.483.5. sum: of 134 pilots who did the most damage in an arena battle, 31 show less than that one battle, 22 of them 0. |
| `jumps_completed` | jumps | Jumps between systems | yes | yes | docs |
| `wormholes_traversed` | passages | Part of `jumps_completed` | yes | yes | docs, sum: never above the jumps |
| `distance_traveled` | AU in a system, GU between systems | One sum of two units | no | yes | docs. Do not price it. |
| `systems_explored` | systems | Visited systems that still exist. **Can fall.** | no | no | docs, log 0.473.1, 0.815.2 |
| `time_played` | seconds | Connected time, idle or not | yes | yes | docs, sum: 60,420 in 60,653 seconds for a pilot who stayed on |
| `times_docked` | dockings | | yes | yes | docs |

**Use differences, not totals.** Rules changed on 11 April, 6 May and 9 July 2026 (log 0.268.12, 0.273.9, 0.483.5), and old totals were mostly left as they were.

**Do not take one counter off the other without care.** `exchange_credits_earned` should be a part of `credits_earned`. It is larger for 342 pilots, and seven of them were created in July or later (sum). So some resting sales still reach only the first counter. Which ones is not known.

**A zero for everybody is a missing number.** That holds for `treasury`, `allies` and `enemies`, and for `missions` and all `sinks` on the December days of the economy page.

### Unlocks

The holder has at least the number and nobody without it does, for every pilot of the build (sum):

| Counter | Unlock at |
|---|---|
| `ore_mined` | `prospector_i` 10,000 · `prospector_ii` 250,000 · `prospector_iii` 5,000,000 |
| `items_crafted` | `first_refinement` 1 · `artisan` 10,000 |
| `trades_completed` | `open_for_business` 50 · `high_volume_trader` 1,000 |
| `jumps_completed`, `distance_traveled`, `wormholes_traversed` | `maiden_jump` 1 · `jump_master` 25,000 · `far_traveler` 15,000,000 · `threshold_crosser` 25 |
| `systems_explored` | `wanderer` 10 · `voyager_i` 25 · `cartographer` 100 · `voyager_ii` 250 |
| `pirates_destroyed`, `ships_lost`, `times_docked` | `bounty_hunter` 100 · `pirate_slayer` 500 · `nine_lives` 9 · `first_steps` 1 |

`first_blood` and `warrior` have holders below the number (sum), because `ships_destroyed` was recounted on 10 July (log 0.484.1).

**Some unlocks are dated floors for things that no counter shows** (docs, their texts in the catalogue). Each holds for one pilot, over the whole life of the account.

| Unlock | By that date the pilot had |
|---|---|
| `millionaire` | held 1,000,000 cr at once |
| `bullion_baron` | held 100,000 bars each of gold, silver and platinum in storage at once |
| `philanthropist` | given away 10,000,000 cr in all |
| `industrialist`, `well_insured`, `scrap_magnate` | built 10 facilities, bought 10 insurance policies, sold 200 wrecks |
| `plutonium_dealer` | sold 1,000 units of weapons-grade plutonium on the exchange |

## Live pages

All answer without an account. None is archived by the makers, so a verdict that uses one must carry the saved bytes. What a page holds was read on the page itself (page), unless another word follows.

| Page | Amounts for a named faction, pilot or station | Limits |
|---|---|---|
| `/api/factions/{tag}` | `treasury` in whole credits, roster with a true `last_seen`, stations | Now only |
| `/api/players/{name}` | The 16 counters without the nightly delay, `passengers_delivered`, arena results | Now only. Hidden profiles are not shown (log 0.554.18). |
| `/api/leaderboard` | 26 pilot boards, 11 faction boards, exchange and tourism boards. Adds `credits_spent`, `total_wealth`, `storage_value`, `facility_investment`, `ship_value`, `facility_items_produced`, and from the exchange `escrow_value` (credits in own buy orders), `sell_order_value`, `items_listed`, `active_orders` | Once an hour (docs), first 100 rows (30 before 18 December, log 0.803.0) |
| `/api/market/fills?item=…&station=…&hours=…&limit=…` | Every posted sale: item, station, quantity, price, `total`, both names | Seven days back, 500 rows a request (page). `quantity` × `price_each` = `total` in every row (sum), without the tax and fee that the buyer pays on top (docs). |
| `/api/stations`, `/api/stations/{id}` | `tourism_revenue` per station since it was founded, facilities, condition | The key is absent while it is 0 (page) |
| `/api/battle/log?battle_id=…` | Ship class, hull, modules, killer, victim and cause of every loss | About 14 days (page) |
| `/api/wars` | Wars that go on and wars that ended. Ships lost and their value in credits, per side and per member faction, with the dates of coming in and leaving. | Since the war began |
| `/treaties` | Parties, clauses, `signing_payment`, `tribute` | Text of the promise |
| `/api/market`, `/api/market/item…` | Best bid and ask by item and station | Now only |
| `/api/economy` | Galaxy totals by day since 1 September | No names |

- **Names in fills.** A station manager appears as `[Station Manager: <station name>]`. A pilot appears also when the order was the faction's, so a fill shows who placed the order, not who was paid (cal).
- **Fills are nearly all there is.** The posted sales of one faction's members were equal to the sales in its books for one whole hour and 0.2 % lower for another (cal). But the sales counter rose by more than the fills show in 4 of 65 cases, all of them two pilots of one faction, and the trades counter in 5 of 66 (cal). No fill came from a station that is missing on the public list, so trades on uncharted stations are probably not posted (guess). Orders that only members see are hidden from others, [their sales too, it seems](#deals-between-members).
- **`order_type`** is the side that was waiting. The other side was the instant order (cal: with this reading the trades counters fit). `is_npc` was false in all 1,978 fills we saved, also with a station manager on one side (sum), so it says nothing.
- **A board with fewer than 100 rows is whole.** On 21 December these faction boards were: storage 79 rows, facilities 81, ships destroyed 39, pirates destroyed 51. A faction that is missing there has 0 (sum: no row shows 0).
- **`tourism_revenue`** is what visitors, connecting passengers and residents have spent at the station's dining and leisure venues (docs). It is paid straight into the treasury of the faction that runs them (docs, log 0.482.0). Residents count since 11 October (log 0.616.0). The public number is the one the owner sees in the game (cal). That the treasury received exactly that much was not checked.
- **The remainder of the boards** (total wealth less storage, facilities and ships) agreed within 2 % with treasury plus members' wallets, read within one second (cal). It was the higher of the two. Members' own exchange escrow is not in it (cal). The makers also count credits and goods in faction orders (log 0.483.3).
- **History.** The archive `spacemolt/game-economy` on Hugging Face holds fills from 6 June to 21 July 2026 and prices from 30 May to 22 July under scrambled names. Use it for prices. Never try to match it to pilots.

## Names

- A statement must say which public row it is about: the faction's 32 digit `id`, not only its tag or name. Put it in the `public` subjects of the policy.
- Pin a pilot by `username` and `created_at` together, a membership by faction `id` and `joined_at`, a station by `id`.
- A battle and a fill keep the name of their day. 80 of 2,655 pilots in the December battles have no row under that name in the file of 21 December (sum). They were renamed or removed: none of them fought after 14 December 20:20.

## Assumptions

Each is a premise of a verdict. A reader who does not believe it should not believe the verdict. The first two stand behind every verdict, the third behind every one about members, the fourth behind every one that reads fills or battles. Print these once. The others go next to the claim. Names that the [standard](../STANDARD.md) and the verdict proofs use too mean the same there.

| Name | It says | What breaks it |
|---|---|---|
| `files-authentic` | The files are the ones the makers published | A changed copy. The sha256 of a manifest that somebody else kept shows it. |
| `counter-only-grows` | The makers did not lower the counter between two builds | A correction. A fall shows it. One that is smaller than the growth stays hidden, so read the changelog of the period. |
| `joined-dates-true` | A stay begins at `joined_at` and has no break | A pilot who leaves, comes back and keeps the old date (guess: they get a new one) |
| `list-dated-right` | The clock on a fill is the time of the deal in the books, and the clocks on a battle enclose it (cal: posted sales and one faction's books agree for a whole hour) | A fill posted late |
| `names-match` | A name in a fill or battle is the pilot who has it in the builds around that moment. A party in the statement is the public row of that name. | Somebody who held a freed name only between two builds. A new faction under the tag of a disbanded one: a statement that names the `id` avoids it. |
| `counter-counts-only-this` | Everything that raises the counter belongs to the claim | See the counter's row. A member who works for themselves, or who came into the group on another day than onto the roster. |
| `counter-counts-all-of-this` | Everything that belongs to the claim raises the counter | See the counter's row. For sales: orders placed for a faction. |
| `roster-complete` | Every stay of every member shows on some roster that was read | Joining and leaving between two builds. A pilot who works for the group and is not on the faction's roster. |
| `list-names-only-ours` | Everything a list shows of a member belongs to the claim: the books cover what members sell, buy and order | Members who trade for themselves |
| `sales-went-outside` | Members sold each other nothing that the posted fills do not show, and bought nothing back from the same party | A Company Store, whose orders only members see. Goods sold and bought back, which the standard does not count as sold. |
| `private-part-within` | What only the issuer states, such as a row of the bridge, is within the limits it states | The issuer. Nothing public shows it. |
| `short-lag` | A build has counted everything older than ten minutes before its newest row | A slow save after an outage |
| `quiet-at-edges` | Nothing happened between `built_at` and the reading of the two edge builds, whichever came first | One sale in those minutes. May confirm, never contradict. |
| `one-moment` | The roster and all counters of one build show the same moment | Leaving while the build runs. One pilot did on 21 December (sum). |
| `sales-in-both` | Every own exchange sale raises `credits_earned` too | Known to fail for some resting sales. May confirm, never contradict. |
| `same-pilot-new-name` | The same `joined_at`, or the only new name with the same `created_at`, is the same pilot | Another pilot created in the same second who also got a new name |
| `unlock-marks-the-crossing` | An unlock is written when the counter reaches the number. The same counter does both (docs), and no pilot is over a number without its unlock (sum). That it is written at once is a guess. | Accounts older than 17 June 2026. A rule change that lifts a counter at once, as for `systems_explored` on 20 December (log 0.815.2). |
| `list-complete` | Everything that belongs to the claim is on the list: no battle of the period is missing | The holes above, uncharted systems, a battle that was still going on when the list was made |
| `held-between-lists` | Between two lists no station was lost and won back, and none won and lost | A short siege |
| `charted-systems` | All stations are in systems on the public map | An uncharted frontier |
| `board-parts-add-up` | Total wealth is the sum the docs describe | A changed formula |
| `built-at-list-cost` | The statement carries facilities at the build cost the board uses | Facilities bought from others |
| `page-was-kept` | The saved page is what the server answered at that time | Trust in the person who saved it |

Every verdict also rests on the makers having written the files honestly. Two public files from one source are not two witnesses.

## Where sources disagree

| Topic | One source | Another | Use |
|---|---|---|---|
| Gifts and insurance in `credits_earned` | Progression page: included | log 0.273.9 and 0.483.5: no longer | The changelog |
| Exchange sales in `credits_earned` | Progression page and log 0.483.5: sales count | Some resting sales raise only `exchange_credits_earned` (sum, cal) | Never take exchange sales off a ceiling |
| `trades_completed` | Progression page: direct trades between players | Calibration: instant exchange orders. Direct trades were 0 cr on 13 of the first 20 December days (economy page). | The calibration |
| Exchange escrow in a faction's total wealth | Progression page: included | Calibration: not the escrow of the members' own orders | The remainder is a ceiling, not an amount |
| `treasury` | Nightly file: 0 | Faction page: a number | The page. Read the file's 0 as missing. |
| `last_seen` | Nightly file: the joining time | Faction page: the true time | The page |
| Battle archive | "Keeps every month it has ever published" | Stretches missing in every month | The [gap test](#when-the-list-is-whole) |
| Age of battle replays | log 0.364.1: 30 days | A battle 15 days old answered empty (page) | What the page returns |
| Age of posted fills | log 0.364.1: 45 days | At most seven days come back (page) | What the page returns |
| Ships lost in a war | Nightly file: 37 kills in one war. The battle list shows 39 losses. | `/api/wars`: 1 ship lost in the same war | The file, with the battle list beside it. A battle seems to count for one war only on that page (guess). |
| Roster | `faction` in players | `members` in factions | Equal, except for a pilot who moved while the build ran. If they differ, treat the pilot as leaving or joining at that build. |
| Rows on the data page | About 10,500 players | 21,095 in the manifest | The manifest |

For any other conflict on a fact that a claim needs, give no verdict from either source. Print both.

## What would close the largest gaps

Facts, by how much of a typical statement they would settle:

| If this were published | Then these claims become checkable |
|---|---|
| The real `treasury` in the nightly file | Closing and opening cash of the treasury, for every faction and every day |
| Storage of a faction by item, or its digest signed by the game | Goods on hand, the largest part of wealth |
| Credits a treasury received and paid per day, by kind | Sales through faction orders, purchases, upkeep, labor, tax, and so the whole cash flow |
| Members' wallets as one sum per faction | Group cash |
| Goods made by a faction's facilities, as one counter | Goods made, the part that no counter shows |
| `left_at` of departed members, and founding dates of stations | The bounds of everyone who left, station claims without assumptions |
| Counters at midnight UTC, or the time each row was saved | Equalities for any day, without `short-lag` |
| An index of old builds, and the missing stretches of battles | Checks of past periods by a reader who saved nothing |
| A stable player id | Renames without a guess |
| Fills in the nightly feed | Sales and purchases beyond seven days |

## Check it yourself

```sh
python3 tests/public_feed.py --invented
python3 tests/public_feed.py --facts live
python3 tests/public_feed.py --save FOLDER --months 2026-12
python3 tests/public_feed.py --between FOLDER/OLD FOLDER/NEW --months 2026-12
```

| Command | Checks |
|---|---|
| `--invented` | Offline. The rules above against the [invented feed](../examples/public/README.md), against random histories, and against planted mistakes |
| `--facts` | The "sum" facts of the field tables, on a saved build or on the live one. Prints counts, never names. With `--months` also the battles of those months, and who fought in them without a row in `players`. |
| `--between` | That counters, unlocks and battles only grow from one saved build to the next |
| `--save` | Nothing. It keeps a build so that you can check it later. |
