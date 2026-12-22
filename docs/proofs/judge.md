# What a statement can prove to an outsider

[Standard](../../STANDARD.md) · [Formats](../formats.md) · [Public evidence](../public-evidence.md) · [What every proof rests on](../../MODEL.md#trusted-base)

An outsider has the statement and the public files of SpaceMolt, but not the books. For each claim, the crate `judge` says what those files decide: never more than they force, and never less. That is proven for every input, not for a sample, and also when [nobody knows at which moment a file was made](#files-made-at-an-unknown-moment). Files that are [out of order or too large](#conflicts-and-bad-files) get no verdict.

## At a glance

● the files can force it · ◐ they can only set limits · ○ no public file can ever settle it

| Claim in a statement | Best verdict | Why | Proof |
|---|---|---|---|
| What a public counter counted for all members in a period | ● `verified` if every rise between two readings [surely counts or surely does not](#counters). Else ◐ `bounded` at best. | Nobody sees when a counter rose between two readings. | `Crews.at_least` `Crews.at_most` `Told.reached` |
| "At least this much", from a counter or a list | ● `verified` | What the files show did happen. | `Crews.at_least` `Posts.entries-floor` |
| The exact amount of a list of deals | ● `verified` if the reader accepts that the list is complete. Else ◐ `bounded`: at least the list. | A list does not show what it leaves out. | `Posts.entries-ceiling` `Posts.entries-open` |
| Who was a member at a moment | ● if the next roster shows a stay that began by then. Else it can stay open. | Rosters give the day of joining, never the day of leaving. | `Roster.attends` |
| What members dealt, on a list of everybody's deals | ● if each name was surely a member or surely none. Else ◐ `bounded`: at least the deals of sure members, at most those of possible ones. | The same | `Roster.shares_out` |
| A value at a known price | The verdict of its quantity | The price only scales it. | `Products.value-verdict` |
| Profit, if the reader accepts limits for the private costs | ◐ `bounded` | The costs can be anywhere between their limits. | `Concluded.files-exact` |
| Profit | ○ `undetermined` | No file shows a private cost or a private income. | `Private.always-undetermined` |
| All cash at the close | ○ `undetermined`. [A page or board of that moment](#a-number-on-a-page-or-board) can set limits: ◐ `bounded`. | No file shows a private payment. | `Private.always-undetermined` `Posts.entries-floor` `Posts.entries-ceiling` |
| Debts | ○ `undetermined` | No file shows a private loan. | `Private.always-undetermined` |
| Who owns the goods in a store | ○ `undetermined` | No file shows what is held for others. | `Private.always-undetermined` |
| A list leaves nothing out and shows nothing twice | ○ `undetermined` | A deal without a public trace changes no file. | `Private.always-undetermined` `Hidden.left-out` |
| Who controls a station | ○ `undetermined` | A private agreement can hand control to somebody else. | `Private.always-undetermined` |
| Nothing is unexplained | ○ `undetermined` | No file shows what a count found. | `Private.always-undetermined` |

- ● and ◐ hold if the [premises](#premises) hold that are printed with the verdict. ○ needs none.
- ○ holds for every such claim that allows one possible amount and rules out another, whatever the files show, as long as they do not conflict.

| A proof named like | Is | Look in |
|---|---|---|
| `Crews.at_least` | A theorem in the module `Crews` | `crates/judge/specs/Theorems` |
| `judge.concluded` | The clause `concluded` in the contract of the function `judge` | `crates/judge/src` |

## The model

```mermaid
flowchart LR
  subgraph H["A history: what may really have happened"]
    direction TB
    A["Acts<br/>pilot, moment, amount"]
    M["Stays<br/>who was a member, and from when"]
    P["Private facts<br/>payments, costs, debts, agreements"]
  end
  subgraph F["Public files"]
    direction TB
    C["Readings of a counter"]
    R["Rosters"]
    L["Lists: deals, battles, stations"]
  end
  A --> C
  A --> L
  M --> R
  A --> X["Amount of the claim"]
  M --> X
  P --> X
  F --> Q{"Take every history<br/>that shows these files.<br/>Does the claim hold in it?"}
  X --> Q
  Q -- "in all" --> V1["verified"]:::yes
  Q -- "in none" --> V2["contradicted"]:::wrong
  Q -- "in some, and the files<br/>rule out some amounts" --> V3["bounded"]:::part
  Q -- "in some, and the files<br/>rule out nothing" --> V4["undetermined"]:::no
  Q -- "no such history" --> V5["conflict"]:::clash
  classDef yes fill:#1b7f4b,color:#ffffff,stroke:#0d4d2c
  classDef wrong fill:#b3261e,color:#ffffff,stroke:#6d1410
  classDef part fill:#f2b134,color:#1a1a1a,stroke:#a87410
  classDef no fill:#d5d9de,color:#1a1a1a,stroke:#8b939c
  classDef clash fill:#5b3fa0,color:#ffffff,stroke:#372465
```

No arrow leads from private facts to a public file. In the model that is proven, not assumed: `Hidden.rows-hide` `Hidden.posts-hide`.

| In a history | The files show | They do not show |
|---|---|---|
| Act: a pilot does something at a moment, and a counter or a list adds its amount. The books give it their own date and their own amount for the claim. | The sum of all acts up to each reading. On a list, each act with its pilot, moment and amount. | When the counter rose between two readings: `Hidden.only-builds`. The date and the amount in the books. |
| Stay: a pilot is a member from one moment on | On each roster, who is there and since when | When a stay ended |
| Private fact: a kind and an amount | Nothing | Everything |
| Moment at which a file was made | The first and the last moment that it can be | Which one it was |

The amount of a claim is what the books count of all acts that they date inside the period, if the pilot was a member when it happened. The private facts of its kind come on top.

## Verdicts

| Verdict | Among the histories that show exactly these files, the claim |
|---|---|
| `verified` | holds in all |
| `contradicted` | holds in none |
| `bounded` | holds in some and fails in others, and the files rule out some amounts |
| `undetermined` | holds in some and fails in others, and the files rule out nothing |
| `conflict` | cannot be judged, because there is no such history. A file or a premise is wrong. |

No two of the five can be true at once (`Verdicts.means-one`), and `judge` returns the true one (`judge.concluded`).

| With a verdict comes | What is proven about it | Proof |
|---|---|---|
| The range that the files allow | Each amount in it is true in some fitting history. No amount outside is true in any. | `Concluded.files-exact` |
| A history in which the claim holds, and one in which it fails | Both show exactly the same files. One is missing only if there is none. | `judge.concluded` |
| The [premises](#premises) it rests on | The fitting histories are exactly those that keep these premises. | `Premises.named` `rule.rests` |
| Only premises that count | `rule` drops a premise when the verdict, and the range of a `bounded` one, stay the same without it. | `rule.same` `rule.eased` |

An `undetermined` claim rests on no premise. It is open although all premises are granted, and every amount that was possible before is still possible: `Premises.open-bare`.

## Counters

A period holds the moments after its start, up to and including its end.

```mermaid
flowchart LR
  A["100 at 8"] --> S(["period starts<br/>after 10"]) --> B["110 at 12"]
  B == "30, surely inside" ==> C["140 at 18"]
  C --> E(["period ends<br/>with 20"]) --> D["150 at 22"]
  A -. "10, perhaps inside" .-> B
  C -. "10, perhaps inside" .-> D
```

At least 30 and at most 50. Every amount between them is possible.

| The moments after one reading, up to and including the next | Of the rise counts at least | At most |
|---|---|---|
| surely lie inside the period and inside a stay | all | all |
| perhaps lie inside | nothing | all |
| surely lie outside the period or outside every stay | nothing | nothing |
| come after the last reading, and perhaps lie inside | nothing | no limit |

- Before its first reading a counter starts from zero.
- Books and counter can date the same act differently, by the slack at most. A rise is surely inside only if it stays inside when it moves by the slack in either direction.
- Each line of the table: `Gaps.touch-none` `Gaps.touch-some` `Gaps.miss-none` `Gaps.miss-some`. A whole row of readings: `Rows.row-floor` `Rows.row-ceiling`.

### Numbers to try

The period starts after 10 and ends with 20. `100 at 8` is a counter of 100 read at moment 8, while the roster shows the pilot. `away` means that the roster does not show the pilot. `joined 15` is the date on the roster. Without it the pilot joined at 0. All premises are granted.

| Readings | Slack | Says | Verdict | The files allow | Why |
|---|---:|---|---|---|---|
| `100 at 10, 150 at 20` | 0 | 50 | `verified` | 50 | Both edges were read. |
| `100 at 8, 110 at 12, 140 at 18, 150 at 22` | 0 | 40 | `bounded` | 30 to 50 | The picture above |
| `100 at 8, 110 at 12, 140 at 18, 150 at 22` | 0 | 60 | `contradicted` | 30 to 50 | |
| `100 at 8, 110 at 12, 140 at 18, 150 at 22` | 0 | at least 30 | `verified` | 30 to 50 | "At least" needs the lower end only. |
| `100 at 8, 100 at 22` | 0 | 0 | `verified` | 0 | The counter stood still. |
| `100 at 8, 150 at 22` | 0 | 20 | `bounded` | 0 to 50 | There is no reading inside. |
| `110 at 12, 140 at 18, 150 at 22` | 0 | 40 | `bounded` | 30 to 150 | There is no reading before the start. All 110 can be new. |
| `100 at 8, 110 at 12, 140 at 18` | 0 | 40 | `bounded` | at least 30 | There is no reading after the end. |
| `100 at 8, 90 at 22` | 0 | 40 | `conflict` | nothing | A counter cannot fall. |
| `100 at 10, 150 at 20` | 2 | 50 | `undetermined` | at least 0 | The books can date an act at 11 before the period, and one at 21 inside it. |
| `100 at 8, 100 at 13, 150 at 18, 150 at 22` | 2 | 50 | `verified` | 50 | It stood still within 2 moments of each edge. |
| `40 at 8 away, 60 at 22 joined 15` | 0 | 10 | `bounded` | 0 to 20 | Nobody knows how much of the 20 came before joining. |
| `40 at 8 away, 40 at 14 away, 60 at 20 joined 15` | 0 | 20 | `verified` | 20 | It stood still until the pilot joined. |
| `100 at 10, 150 at 22 away` | 0 | 20 | `bounded` | 0 to 50 | Nobody knows when the pilot left. |

### Several pilots

The range of a group is the sum of the ranges of its pilots. It stays exact: `Crews.floor-append` `Crews.ceiling-append` `Told.reached`.

| Pilots | Says | Verdict | The files allow |
|---|---|---|---|
| `100 at 8, 110 at 12, 140 at 18, 150 at 22` and `40 at 8 away, 60 at 22 joined 15` | 60 | `bounded` | 30 to 70 |
| `100 at 10, 150 at 20` and `7 at 10, 9 at 20` | 52 | `verified` | 52 |

### What a premise buys

The claim is 50, and the readings are `100 at 10, 150 at 20`.

| Not granted | Verdict | The files allow |
|---|---|---|
| none is missing | `verified` | 50 |
| `counter-counts-only-this` | `bounded` | 0 to 50 |
| `counter-counts-all-of-this` | `bounded` | at least 50 |
| `roster-complete` | `bounded` | at least 50 |
| `counter-counts-only-this` `counter-counts-all-of-this` | `undetermined` | at least 0 |

Without `roster-complete` there is no upper limit, unless the period holds no moment. A member on no roster can have done anything: `Crews.open-ended`.

## Lists

A list shows single entries: a pilot, a moment and an amount. Entries outside the period do not count. To count battles, stations or members at a moment, give each one the amount 1.

| The list shows | Granted | Says | Verdict | The files allow |
|---|---|---|---|---|
| `6000 at 12, 2000 at 25` | `list-names-only-ours` `list-complete` | 6000 | `verified` | 6000 |
| `6000 at 12, 2000 at 25` | `list-names-only-ours` | 9000 | `bounded` | at least 6000 |
| `6000 at 12, 2000 at 25` | `list-names-only-ours` | 5000 | `contradicted` | at least 6000 |
| `6000 at 12, 2000 at 25` | `list-complete` | 9000 | `contradicted` | 0 to 6000 |
| `6000 at 12, 2000 at 25` | | 6000 | `undetermined` | at least 0 |

An entry can belong to the claim in part. So 1 is a possible amount in the fourth row, although no single entry has it.

### A number on a page or board

A number that a page or board shows at the close is a list of one entry, dated at the close.

- The treasury is a part of all cash. Grant `list-names-only-ours`.
- The wealth on the boards, less goods, facilities and ships, holds all cash and more. Grant `list-complete`. How a board adds up is a premise of the program that reads it.
- A page or board of another moment sets no limit. Leave it out. Cash rises and falls, so it says nothing about the close.

| Treasury | Wealth less goods, facilities and ships | All cash | Verdict | The files allow |
|---:|---:|---:|---|---|
| 9000 | | 15200 | `bounded` | at least 9000 |
| | 20000 | 15200 | `bounded` | 0 to 20000 |
| 9000 | 20000 | 15200 | `bounded` | 9000 to 20000 |
| 9000 | 20000 | 21000 | `contradicted` | 9000 to 20000 |

### Who was a member

| Answer | When | Proven |
|---|---|---|
| `always` | The first roster at or after the moment shows a stay that began by then. | In every fitting history the pilot is a member: `Roster.everyone-always` |
| `never` | The roster of that very moment does not show the pilot. Or the rosters are complete, the last one before does not show the pilot or there is none, and no later one shows a stay that began by then. | In no fitting history: `Roster.everyone-never` |
| `sometimes` | In all other cases | One fitting history says yes and one says no: `Roster.attends` |

The rosters were read at 8 and at 22.

| Pilot | Roster at 8 | Roster at 22 | At 5 | At 15 | At 22 | A deal at 15 |
|---|---|---|---|---|---|---:|
| `pilot-1` | joined 3 | joined 3 | `always` | `always` | `always` | 500 |
| `pilot-2` | joined 3 | away | `always` | `sometimes` | `never` | 300 |
| `pilot-3` | away | away | `never` | `never` | `never` | 200 |
| `pilot-3`, without `roster-complete` | away | away | `sometimes` | `sometimes` | `never` | 200 |

`by_members` splits a list of everybody's deals into two lists. One holds the entries of pilots who were `always` members, the other all but the `never` ones.

| Rosters | Members dealt at least | At most | Proof |
|---|---:|---:|---|
| complete | 500 | 800 | `Roster.shares_out` |
| not complete | 500 | 1000 | `Roster.shares_out` |

## Files made at an unknown moment

A public file is made at one moment between two known times. This page calls the time between them a stretch. `100 at 8 to 10` is a counter of 100 in a file that was made at moment 8, 9 or 10. The judge looks at the histories of all moments that fit, so its answer is exact here too: `Concluded.files-exact`.

The period starts after 10 and ends with 20, as before. The slack is 0.

| Files | Says | Verdict | The files allow | Why |
|---|---|---|---|---|
| `100 at 8 to 10, 110 at 12 to 13, 140 at 17 to 19, 150 at 22 to 24` | 40 | `bounded` | 30 to 50 | The same as for 8, 12, 17 and 22. No other moments allow more. |
| `100 at 8 to 10, 150 at 26 to 27` | 40 | `bounded` | 0 to 50 | The first file was made before the period starts. |
| `100 at 8 to 12, 150 at 26 to 27` | 40 | `bounded` | 0 to 150 | It can have been made at 12. Then all 100 can be from 11 and 12. |
| `100 at 10, 150 at 18 to 22` | 40 | `undetermined` | at least 0 | Made at 18, the last file sets no limit to what came after it. Made at 22, it can hold 50 from after the period. |
| `40 at 12 to 14 joined 13, 60 at 26 to 27 joined 13` | 50 | `bounded` | 0 to 60 | The first file shows the pilot, so it was made at 13 or 14. All 40 can have come after joining. |
| `40 at 12 to 14 away, 60 at 26 to 27 joined 13` | 50 | `contradicted` | 0 to 20 | It does not show the pilot, so it was made at 12. The 40 came before joining. |

### Which period to choose

The answer is exact for every period. But a period that starts or ends inside a stretch leaves two rises open there: the one before the file and the one after it. Anywhere else it is only one.

Here the files are `0 at 1 to 3, 10 at 11 to 13, 20 at 21 to 23, 30 at 31 to 33, 40 at 41 to 43`, and each period is 20 moments long.

```mermaid
flowchart TB
  subgraph I["The period starts after 12 and ends with 32: inside the orange files"]
    direction LR
    A["0 at 1 to 3"] -. "10, perhaps<br/>inside" .-> B["10 at 11 to 13"]:::cut -. "10, perhaps<br/>inside" .-> C["20 at 21 to 23"] -. "10, perhaps<br/>inside" .-> D["30 at 31 to 33"]:::cut -. "10, perhaps<br/>inside" .-> E["40 at 41 to 43"]
  end
  subgraph J["The period starts after 17 and ends with 37: between two files"]
    direction LR
    K["0 at 1 to 3"] -- "10, surely<br/>outside" --> L["10 at 11 to 13"] -. "10, perhaps<br/>inside" .-> M["20 at 21 to 23"] == "10, surely<br/>inside" ==> N["30 at 31 to 33"] -. "10, perhaps<br/>inside" .-> O["40 at 41 to 43"]
  end
  I ~~~ J
  classDef cut fill:#f2b134,color:#1a1a1a,stroke:#a87410
```

| The period starts after | Where that is | The files allow | If nothing happens during a stretch |
|---:|---|---|---|
| 11 | The first moment of a stretch | 10 to 30 | 20 |
| 12 | Inside a stretch | 0 to 40 | 20 |
| 13 | The last moment of a stretch | 10 to 30 | 20 |
| 17 | Between two files | 10 to 30 | 10 to 30 |

- So let a period end with the last moment of a stretch, not inside it.
- For the last column, take the edge of the period as the only moment of the file, and print the premise `quiet-at-edges`. A verdict that rests on it may confirm a claim, never refute it: one act in those moments would make an honest claim look false.

### Several pilots in one file

All pilots of a file share its moment. So the day on which one of them joined can say something about all the others.

| Files of `pilot-1` | Files of `pilot-2` | The files allow for both | After `narrowed` |
|---|---|---|---|
| `100 at 8 to 12, 150 at 26 to 27` | `0 at 8 to 12 away, 0 at 26 to 27 joined 9` | 0 to 150 | 0 to 50 |

The first file does not show `pilot-2`, who joined at 9. So it was made at 8, before the period.

- `narrowed` takes readings with the same stretch for one file. It makes the stretch as short as the joined dates of all pilots allow. Call it first. Then the verdict, the range and both histories are right for files whose pilots share one moment: `narrowed.together`.
- Without it the range can be too wide, never too narrow.
- Files that leave no moment get a `conflict`.
- In a period of one or two moments, two pilots of one file could need different moments. So the judge raises a slack of 0 to 1 there.
- That all counters and the roster of a file show one moment is a premise: `short-lag`.

### Rosters

`Evidence::rosters` takes the same files for the question who was a member. Here one was made at 8 to 10 and one at 22 to 24, and `roster-complete` is granted.

| Pilot | Roster at 8 to 10 | Roster at 22 to 24 | At 8 | At 9 | At 15 | At 24 |
|---|---|---|---|---|---|---|
| `pilot-1` | joined 3 | joined 3 | `always` | `always` | `always` | `sometimes` |
| `pilot-2` | joined 3 | away | `always` | `sometimes` | `sometimes` | `never` |
| `pilot-3` | away | joined 9 | `never` | `always` | `always` | `sometimes` |

The first roster does not show `pilot-3`, so it was made at 8.

| Answer | What is proven, whatever the moments were | Proof |
|---|---|---|
| `always`, `never`, both limits of `by_members` | They are true. | `Rolls.attests` |
| `sometimes` | The files leave it open: for some possible moments one history says yes and another says no. | `Picks.sometimes` |
| No conflict between the rosters | They fit a history for some possible moments. | `Picks.fits` |

## Several sources

Give the judge a counter and any number of lists for one amount. It takes what all of them allow together: `Cases.explained-shares` `Cases.shares-backed` `Joint.tale-fits`.

| Counter | A list that is complete | Says | Verdict | The files allow |
|---|---|---|---|---|
| `100 at 8, 110 at 12, 140 at 18, 150 at 22` | `35 at 12` | 40 | `contradicted` | 30 to 35 |
| `100 at 10, 150 at 20` | `30 at 12` | 50 | `conflict` | nothing |

`merged` makes one row of readings from two copies, such as two mirrors of the nightly files. It takes two readings with the same stretch for one file: `Merge.merge-means`.

## Derived amounts

Profit is public income less private costs. `net` takes the limits that the reader accepts for the costs.

| Public income | Private costs | Says | Verdict | The files allow |
|---:|---|---|---|---|
| 6000 | 4000 to 5000 | 1500 | `bounded` | 1000 to 2000 |
| 6000 | 4000 to 5000 | 3000 | `contradicted` | 1000 to 2000 |
| 6000 | at least 0 | 1500 | `bounded` | at most 6000 |
| 6000 | anything | 1500 | `undetermined` | anything |

A value is a quantity times a price. The verdict about the value is the verdict about the quantity: `Products.value-verdict` `Products.no-units`.

| Quantity | Price | Value | Proof |
|---|---:|---|---|
| 30 to 50 | 2 | 60 to 100 | `times.sound` `times.exact` |

| Value | Price | Whole units | Proof |
|---|---:|---|---|
| 61 to 99 | 2 | 31 to 49 | `per.some` |
| 61 | 2 | none | `per.none` |

## What no file can settle

Each row is one claim with two histories. Both histories show the same files. The claim holds in the first and fails in the second.

| Claim | Kind | The files show | Says | It holds with | It fails with |
|---|---|---:|---:|---|---|
| Profit | `profit` | 6000 | 3000 | private cost 3000 | private cost 3001 |
| All cash at the close | `cash` | | 15200 | private receipt 15200 | nothing private |
| Debts | `debt` | | 0 | nothing private | private loan 1 |
| Own goods in a store | `custody` | 500 | 500 | nothing private | goods held for others 500 |
| Deals missing on a list | `gaps` | | 0 | nothing private | deal the list leaves out 1 |
| Control of a station, 1 is yes | `control` | 1 | 1 | nothing private | control handed to someone else 1 |
| Unexplained items | `unexplained` | | 0 | nothing private | unexplained gain 1 |

`judge` prints two such histories for every open claim. More counters, rosters and lists of deals do not help: `Hidden.no-file-settles`. Only the books, the other side of a deal or a count can settle it.

## Conflicts and bad files

| Printed | It says | Then |
|---|---|---|
| `out-of-order` | Pilots, readings or lists do not rise in number or time, or one comes twice. A stretch ends before it starts. Two files leave no moment between them, and one of them has a stretch. | no verdict |
| `too-large` | All amounts together are above 2¹²⁰, or a pilot has the number 2⁶⁴ − 1. | no verdict |
| `counter-fell` | A later reading is smaller. | `conflict` |
| `joined-after-the-roster` | A roster gives a joined date later than itself. | `conflict` |
| `joined-but-not-shown-earlier` | A roster gives a joined date that an earlier roster should show and does not. | `conflict` |
| `sources-disagree` | No amount fits all sources, or none that fits was possible before. Two copies differ at one moment. The total of a deal is not quantity times price. | `conflict` |

- `judge` names the place too: the pilot, the reading or the list, or all files together. For a file with a stretch it gives a moment in it.
- A `conflict` is certain. No history shows such files under the premises: `Crews.conflict` `Stops.lists-clash` `judge.concluded`.
- "No verdict" is given only to files that break the rule in its line: `Stops.crews-large` `Stops.sum-large` `judge.concluded`. Print `unavailable` for it.
- No range is given in either case, so nothing can depend on it.

## Shares of a line

A line of a statement is made of parts. Each part has a claim and a range. `Cover::of` shares out every credit of the line once: `Coverage.covers`.

| A part of size S whose range is low to high | Share |
|---|---|
| `verified` | The first credits, up to low |
| `bounded` | From there up to high |
| `undetermined` | From there on, if there is no high. Also all credits of the line without a claim. |
| `contradicted` | What S has above high |
| `conflict` | All of S, if its sources disagree |
| `unavailable` | All of S, if there is no verdict |

| Line of 100 | The files allow | `verified` | `bounded` | `undetermined` | `contradicted` |
|---|---|---:|---:|---:|---:|
| 60 | 60 | 60 | 0 | 0 | 0 |
| 30 | 0 to 10 | 0 | 10 | 0 | 20 |
| the other 10 | no claim | 0 | 0 | 10 | 0 |
| all | | 60 | 10 | 10 | 20 |

- At least the `verified` share is real in every fitting history, and never the `contradicted` one: `Coverage.real-piece` `Coverage.backed-by-case`.
- If the files force more than S, the rest is `left_out`: the line is too small by at least that much. `Coverage.omitted-least` `Coverage.omitted-reached`
- A line below zero is shared out the same way, counted downwards from zero.
- Parts that are larger than the line, or run against it, get no answer: `Coverage.misfits`.

## Premises

A premise is what the reader must believe. `rule` prints the names next to each verdict that rests on them.

| Name | It says | Needed for |
|---|---|---|
| `files-authentic` | The public files show, unchanged, what was true when they were made. | Every file |
| `short-lag` | Each file shows one moment, no earlier than the first and no later than the last stated for it. | Every counter and every roster |
| `joined-dates-true` | A roster's joined date is the start of an unbroken stay. | Every roster |
| `counter-only-grows` | The counter never falls and is never reset. | Every counter |
| `counter-dated-right` | The books and the counter date the same activity within the stated slack. | Every counter |
| `counter-counts-only-this` | Everything the counter counts belongs to the claim. | The lower end of a counter |
| `counter-counts-all-of-this` | Everything that belongs to the claim is counted by the counter. | The upper end of a counter |
| `roster-complete` | Every stay of every member shows on some roster that was read. | The upper end of a counter, and `never` |
| `list-dated-right` | The list dates each entry as the books do. | Every list |
| `sources-tell-the-same` | Every source speaks of the amount in the claim. | Every list |
| `list-names-only-ours` | Everything on the list belongs to the claim. | The lower end of a list |
| `list-complete` | Everything that belongs to the claim is on the list. | The upper end of a list |
| `private-part-within` | The private part lies in the stated range. | Limits for private costs |
| `amount-possible` | The amount lies in the range that was possible before any file was read. | A claim whose amount was limited before |

- Nothing else is assumed. The fitting histories are exactly those that keep the premises in use: `Premises.named`.
- The answers about members need only those that `roster_premises` returns: `Premises.roster-named`.
- The caller grants `counter-counts-only-this`, `counter-counts-all-of-this` and `roster-complete` for the counter, and `list-names-only-ours` and `list-complete` for each list, or leaves them out. The others come with the file or the limit that is used.
- A program that turns files into readings has premises of its own. Examples: a name is the right pilot, a page was kept as it was. The judge does not know them. Print them too.

## For programs

No function asks for anything first. A bad input gets an answer that says so. Every function ends, and none stops on an overflow or a wrong index.

| Call | Answer |
|---|---|
| `narrowed(pilots)` | The same files, with stretches as short as the joined dates of all pilots allow. Call it first, for `Files` and for `rosters`. An error if the files are out of order. |
| `Files::rule(claim)` | The verdict and the premises that it needs. Afterwards the files grant only these. |
| `Files::judge(claim)` | The verdict with all premises that the files grant |
| `Files::dated(high)` | The files with the moments that a printed history gives them. `high` stands in that history. |
| `Evidence::since(who, at)` | When the pilot had joined. Ask it of the answer of `Files::dated`. |
| `Claim::plain(says)` | A claim about what the files show |
| `Claim::net(costs, says)` | A claim about the income less private costs |
| `Claim::hidden(kind, says)` | A claim that no file can settle |
| `Range::exactly(amount)` | "Equal". `None` if the amount is beyond 2¹²⁰. |
| `Range::between(low, high)` | "At least", "at most" or both. `None` if low is above high, or an end is beyond 2¹²⁰. |
| `Range::times(price)` | The range of a value from that of a quantity. `None` if an end goes beyond 2¹²⁰. |
| `Range::per(price)` | The quantities that give a value in this range. `None` if there are none. |
| `Post::sale(who, at, quantity, price, total)` | An entry of a list. An error if `total` is not quantity times price, or if the amount is above 2⁶⁴ − 1. |
| `merged(who, one, other)` | One row of readings from two copies |
| `Evidence::rosters(period, complete, pilots)` | Evidence for `members` and `by_members`, from the same `pilots` |
| `Evidence::members(posts)` | `always`, `sometimes` or `never` for the pilot and moment of each entry |
| `Evidence::by_members(posts, complete)` | Two lists, numbered 1 and 2, for `Files` whose counter has the number 0 |
| `Evidence::roster_premises()` | The premises behind the last two. Add them to those of the verdict. |
| `Outcome::support()` | What `Cover::of` needs to know about a part |
| `Cover::of(line, items)` | The shares of a line |

| Input | Meaning |
|---|---|
| `Files` | All files for one amount: the period, the premises that you grant, the readings of each pilot, and the lists. The counter has a number, and each list a higher one. |
| A statement's period, from `fromMs` up to but not including `toMs` | Add one to every moment. Then `after` is `fromMs` and `until` is `toMs`. |
| A period that is cut [with the last moment of a file](#which-period-to-choose) | `fromMs` or `toMs` is one more than that moment. |
| A pilot on no roster, but on a list | A row that is away on every roster. Without it the judge does not know that the rosters were read. |
| A roster was read and the counter was not | A reading without a count. It narrows the stays only. |
| A counter was read and the roster was not | Ask `members` about each moment at which it can have been read. Only `always`: take the joined date of the next roster. Only `never`: write it as away. Else leave the reading out. |
| A reading is missing | Leave it out. Never write zero. |
| A reading: `Look` | Everything up to `sure` is in the file, and nothing after `last`. If the moment is known, both are that moment. |
| Two stretches that touch or overlap | Leave one file out. |
| A period of one or two moments | If a file has a stretch, a slack of 0 counts as 1. Print the slack that `Files::dated` returns. |
| A number on a page or board | A list of one entry, dated `until` |
| A counter is known only as "at least" or "at most" | Leave it out. The judge takes exact readings. |
| Amounts | Whole numbers, both sides in the same unit. A count or an entry goes up to 2⁶⁴ − 1, the end of a range up to 2¹²⁰. |

## What no proof here says

| Open point | What covers it |
|---|---|
| A premise is true | The reader decides. That is why its name is printed. |
| The right counter was chosen for a claim, and files and names were read right | Tests of the program that reads them |
| Every premise that was granted and is printed is needed | Tests. In thousands of random cases no single one could be left out. |
| For files made at an unknown moment, the limits of `by_members` are the narrowest ones | Nothing. They are never too narrow. |
| `sometimes` stays open if the pilots of a file share one moment | Tests, after `narrowed` |
| Two open claims can be true together | Nothing. Each claim is judged alone. |
| Whole deals can add up to every amount of a `bounded` list | Nothing. An entry can belong in part. |
| The place that a conflict names, and the printed words | Tests |
| The statement makes all the claims it should | [Shares of a line](#shares-of-a-line) show what has no claim. |
| The compiler, the proof checker and the machine are right | [Trusted base](../../MODEL.md#trusted-base) |

## Check it yourself

| Command | Shows |
|---|---|
| `toolchain/tc prove judge` | Every proof on this page holds. |
| `toolchain/tc check --only judge` | The compiled functions agree with a search over all small histories, and with random files. The numbers in the tables, the names and the links on this page are right. |
| `toolchain/tc check --only judge --with --planted --only=slots` | Each mistake planted in the module `slots` is refused by a proof. Without the last word it plants all of them. |
