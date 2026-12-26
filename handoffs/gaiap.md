# Handoff: the program and the standard

State of 26 December 2026, `main` at `9e5a59d`. Everything is merged and green. No issue is open and no code waits to be merged, and nothing runs in the background.

## Goal

A manager sees where every credit and every good goes, what came of it, and what to do next. A statement for members and a check against public data serve that goal. They are not the goal.

## What is there

| Part | State | Read |
|---|---|---|
| The program, in Blood 0.0.19 | `import` `book` `journal` `report` `wheel` `value` `flows` `close` `verify` `seal` all work | [README](../README.md), [AGENTS](../AGENTS.md) |
| The proven arithmetic, in Rattle | Proven, and held against the program by a test | [MODEL](../MODEL.md) |
| The standard | Draft with worked examples. Each example runs as a test | [STANDARD](../STANDARD.md) |
| Pictures and film | Follow the standard | [docs/atlas](../docs/atlas), [docs/film](../docs/film) |
| Both compilers | Pinned by digest. The Rattle one is rebuilt from source and attested | [toolchain](../toolchain) |

The last four changes:

| Pull request | What |
|---|---|
| 14 | A missing name is an `Option`, not an empty name |
| 18, issue 16 | Rule 806: the game's wallet record counts at its own time, and the treasury needs a count of its own |
| 19, issue 17 | `gaiap book --saved` remembers the books, so a day costs only its own events |
| 20 | Reports need a quarter less memory |

## Decisions that stand

| Question | Decision |
|---|---|
| Whom is it for? | The faction's own manager first |
| May the past be edited? | Yes. A late receipt corrects old days. Saved books are a copy for speed and must give the same bytes as a full run |
| A count that does not fit? | The period closes and shows the gap. Up to 1% unexplained is fine |
| Cash and disclosures? | Taken on trust, no machinery around them |
| Do ships wear? | No. They keep their cost until they are sold or lost |
| Prices? | Cautious ones, beside the books and never in them |
| Words? | Standard accounting terms: assets, liabilities, equity, revenue, expenses |

## Not done

None of this is started. The first three change what a manager would do.

| | What | Where |
|---|---|---|
| 1 | A product is judged by the buyers its policy has ways to. A buyer without a way is not seen, so good crafting can look like a loss | `value`, `intake` |
| 2 | Tax and fees inside a price vanish into the cost of the goods. No page names them | `book`, `manage` |
| 3 | Goods without a way have no lever, also when a buyer elsewhere wants them | `manage` |
| 4 | What is left of a job's budget is on no page | `manage` |
| 5 | `flows`, `wheel` and `report` use different words for one verdict | `flow`, `wheel`, `manage` |
| 6 | Rule 801 says that a sum that does not hold always stops a close. `gaiap close` prints the page as `unsure` and names the sum. One of the two should change | `STANDARD.md`, `close` |
| 7 | Rule 401 could say that an offer without a depth counts as one unit | `STANDARD.md` |
| 8 | Credits of an `open` inside the period look like credits received. Check it with a small case first | `close` |
| 9 | `attest` borrows two functions that write numbers from `manage`. They belong into a part that both may call | `attest`, `manage` |
| 10 | Reports still read the whole journal: 800,000 entries take 11 to 12 s and 1.7 GB. Reading on several cores is the next gain | `ledger` |
| 11 | One late purchase can write thousands of small corrections | `book` |
| 12 | Blood 0.0.21 is out. The program is pinned to 0.0.19 | `blood/compiler.sh`, links in `AGENTS.md` and `MODEL.md` |
| 13 | The hour at which the game writes the wallet record is not confirmed. The changelog and issue 16 disagree. Rule 806 holds for both | |

## Traps

| Trap | Instead |
|---|---|
| The repository is public | Only the invented Lantern world. Run `toolchain/tc guard --private FILE` with a list of real names before a push |
| `toolchain/tc` without `GAIAP_BUILD` builds inside the checkout | Set it to a folder elsewhere. `guard` needs none |
| Blood shows only the first error of a function | Run `blood check --all-errors` again after each fix |
| `mut if … else …` as an argument changes a copy without a word | Bind the value first |
| A derive that leaves out a method of its trait | Write every method |
| A sum of old entries in place of the journal | Tried and dropped: figures for jobs, stock and idle ships came out wrong |
| A change of the booking rules | Raise the number of `gaiap-saved/1`, or old saves are read with new rules |
| A refactoring that the tests like | Compare the output of the old and the new program on every call that the tests make. That found four mistakes that no test saw |

## Next step

Take 1 of the list. Write a small Lantern case in which a plate sells only at a station without a way, work out by hand what the page should say, and then decide whether the policy gets a table of routes or `import` writes one way for each route that was flown.

```sh
toolchain/tc guard
bash blood/gate.sh
```
