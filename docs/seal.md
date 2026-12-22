# Seal a journal, then show parts of it

**A seal is one small file that fixes a whole journal.** Publish it with the statement and keep the journal. Later you can show one deal, one balance or a random sample. Anyone can check that what you show was in the journal all along, and that the statement shows the sealed totals. A random sample tells whether those totals are made of the entries.

```mermaid
flowchart LR
  subgraph own["Lantern keeps"]
    J["journal.ndjson"]
    K["lantern.secret"]
  end
  S["statement.json"] --> M
  W["week-1.seal.json"] --> M
  J --> M{{"gaiap seal"}}
  K --> M
  M --> C["<b>seal.json</b><br/>for everyone"]
  J --> D{{"seal --disclose"}}
  K --> D
  C --> D
  D --> V["vega-sees.json<br/>for Vega"]
  D --> Q["kestrel-sees.json<br/>for Kestrel"]
  D --> L["lender-sees.json<br/>for the lender"]
  D --> A["auditor-sees.json<br/>for the auditor"]
  V --> T{{"seal --check"}}
  Q --> T
  L --> T
  A --> T
  C --> T
  T --> R["what the file shows,<br/>or why it is refused"]
```

| I am | Read |
|---|---|
| Publishing a statement | [Make a seal](#make-a-seal), [Seal every period](#seal-every-period) |
| Trading, carrying or lending | [What each party sees](#what-each-party-sees), [Compare two books](#compare-two-books) |
| Checking somebody's books | [Draw a sample](#draw-a-sample), [What a dishonest issuer can still do](#what-a-dishonest-issuer-can-still-do) |
| Writing another exporter | [The exact format](#the-exact-format), [What is proven](#what-is-proven) |

## Make a seal

All files are in [examples/seal](../examples/seal). Run the commands there.

```sh
gaiap seal journal.ndjson week-1.policy.json --secret lantern.secret > week-1.seal.json
gaiap seal journal.ndjson policy.json --secret lantern.secret --statement statement.json --prior week-1.seal.json > seal.json
gaiap seal --check seal.json --statement statement.json --prior week-1.seal.json
```

| Option | What it does |
|---|---|
| `--secret FILE` | At least 32 characters. It hides everything that stays closed. Use the same secret for the whole life of a journal. |
| `--statement FILE` | Puts the hash of the statement into the seal, opens the lines of every unit, and refuses if one total in the statement's `trial` differs. |
| `--prior SEAL` | Names the seal before and proves that its entries still stand unchanged at the front. If the statement names the one before it (`gaiap close --prior`), it must be the one under that seal. |
| `--open UNIT` | For a seal without a statement: opens the lines of one more unit, or of `all` units. The lines of `cr` are always open. |

| A statement holds | Checked by |
|---|---|
| Its `trial`: opening, in, out and closing of every line in every unit, and the line of every account | `gaiap seal --check seal.json --statement statement.json`, against the sealed totals |
| The other tables, such as position, result and cash | `gaiap close --check statement.json`, against the `trial` |
| What the `trial` cannot give, such as the lowest cash within the period, open doubts and notes | Closing the whole journal again |

| The secret is | Then |
|---|---|
| Lost | Nothing more can be opened. Published seals stay valid. |
| Leaked | Others can test their guesses about closed entries. They cannot forge one. |
| Changed | The next seal cannot follow the last one. |

## What each party sees

A seal stands on two trees. Every entry is a leaf of the first. Both ends of every move are leaves of the second.

```mermaid
flowchart TB
  N["<b>seal number</b><br/>SHA-256 of what is below"]:::open
  N --- H["entity, period, cutoff<br/>12 entries, 50 postings,<br/>3 units"]:::open
  N --- J["<b>journal tree</b><br/>entries in the order<br/>they became known"]:::open
  N --- B["<b>books tree</b><br/>five sums at every node"]:::open
  N --- T["hash of the statement<br/>hash of the chart<br/>number of the last seal"]:::open
  J --- I["entry<br/>paid-1"]:::part
  I --- F["field<br/>move 0, amount: 32,000"]:::shut
  B --- U["unit<br/>cr"]:::open
  U --- L["line<br/>asset/cash"]:::open
  L --- E["cell<br/>asset:cash, treasury"]:::shut
  E --- O["posting<br/>paid-1, move 0, in: 32,000"]:::shut
  F -. "must be the same" .- O
  classDef open fill:#d9f2e0,stroke:#2f7d4f,color:#12331f
  classDef part fill:#fdf0cc,stroke:#a67c13,color:#3d2d05
  classDef shut fill:#e7e7ec,stroke:#8b8b96,color:#33333b
```

Green is open to everyone. Grey is closed until Lantern opens it. A closed part is not hidden: its hash and its sums stay in the file, so nothing can vanish in it. Only a closed unit shows no sums, just its number of postings. That is why a seal with a statement opens them all.

Every amount stands under the seal twice: in its entry and in the books, which make the totals.

| `--check` compares | For all entries | For entries shown with their postings |
|---|---|---|
| How many amounts there are | yes | yes |
| Each amount, its line and its balance | no, so draw a sample | yes |

A sample and the whole journal come with postings. A partner's file does not.

| | Everyone | Vega, buyer | Kestrel, carrier | Lender | Auditor |
|---|---|---|---|---|---|
| How many entries, postings and units there are | yes | yes | yes | yes | yes |
| Opening, in, out and closing of every line, and how many balances and postings stand in it | yes | yes | yes | yes | yes |
| Deals: item, quantity, amount, time | | with Vega | with Kestrel | | drawn |
| Costs, fees, pilots, purposes | | | | | in drawn entries |
| Balances by place, item, loan or party | | | | cash and loans | where drawn entries stand |
| That the totals hold an entry with its own amounts | | | | | for drawn entries |
| Names of other parties | | | yes, by `--parties` | in opened balances | in drawn entries |

### Everyone

```mermaid
flowchart TB
  S["seal.json"]:::open
  S --- J["12 entries"]:::shut
  S --- C["cr<br/>14 lines"]:::open
  S --- P["item:plate<br/>5 lines"]:::open
  S --- W["item:water<br/>3 lines"]:::open
  C --- C1["asset/cash<br/>closes at 175,880"]:::open
  C --- C2["revenue/sales<br/>47,000"]:::open
  C --- C3["undated<br/>700 in, 700 out"]:::open
  C1 --- X1["1 cell"]:::shut
  C2 --- X2["2 cells"]:::shut
  C3 --- X3["2 cells"]:::shut
  classDef open fill:#d9f2e0,stroke:#2f7d4f,color:#12331f
  classDef shut fill:#e7e7ec,stroke:#8b8b96,color:#33333b
```

Some of the 22 lines that `--check` prints for `seal.json`. Amounts are in centi-credits.

| Unit | Line | Opening | In | Out | Closing |
|---|---|---:|---:|---:|---:|
| `cr` | `asset/cash` | 130000 | 47000 | 1120 | 175880 |
| `cr` | `asset/loans` | 50000 | 0 | 0 | 50000 |
| `cr` | `expense/cost-of-sales` | 0 | 30000 | 0 | 30000 |
| `cr` | `revenue/sales` | 0 | 0 | 47000 | -47000 |
| `cr` | `undated` | 0 | 700 | 700 | 0 |
| `item:plate` | `held/free` | 60 | 0 | 30 | 30 |

| Line | Holds | In the statement? |
|---|---|---|
| `asset/cash` and the like | Entries that happened by the end of the period and are admitted | Yes, and the totals must be equal |
| `undated` | Entries without the time they happened or were admitted, with their amounts | No, so everyone can see how much is left out |
| `later` | Entries that happened after the period: only how many postings | No, and their amounts come out in the next seal |

### Vega, who bought plates and borrowed money

```sh
gaiap seal vega.journal.ndjson vega.policy.json --secret vega.secret > vega.seal.json
gaiap seal --disclose --face vega --from journal.ndjson --seal seal.json --secret lantern.secret > vega-sees.json
gaiap seal --disclose --face lantern --from vega.journal.ndjson --seal vega.seal.json --secret vega.secret > vega-shows.json
gaiap seal --match vega-sees.json vega-shows.json > vega.match.json
```

```mermaid
flowchart TB
  J["12 entries of Lantern"]:::open
  J --- A["buy-1"]:::part
  J --- B["lend-1<br/>interest-1"]:::part
  J --- C["sell-1<br/>fix-1"]:::part
  J --- D["deliver-1"]:::part
  J --- E["paid-1"]:::part
  J --- F["5 others<br/>only the number of moves"]:::shut
  C --- C1["10 plate for 15,000<br/>at Aurora, fill-21, time"]:::open
  C --- C2["2 fees, cost of the goods<br/>pilot, purpose"]:::shut
  classDef open fill:#d9f2e0,stroke:#2f7d4f,color:#12331f
  classDef part fill:#fdf0cc,stroke:#a67c13,color:#3d2d05
  classDef shut fill:#e7e7ec,stroke:#8b8b96,color:#33333b
```

| The sale `sell-1` | Lantern's journal | Vega's file |
|---|---|---|
| Time, station, other side, reference | 691200000, Aurora, Vega, `fill-21` | the same |
| Goods and price | 10 plate for 15,000 | the same |
| Exchange fee | 300 | closed, but marked as a fee |
| Cost of the goods | 10,000 | closed, but marked as a cost |
| Pilot and purpose | `pilot-1`, `plate-trade` | closed |

The accounts of every move are open. That is how Vega knows that the amounts kept back are Lantern's own business and not part of the deal. `--check` also says under `belongs` where each entry belongs by its times: `before` the period, `during` it, `undated` or `later`. Whether the totals hold it there is shown to an auditor, with its postings.

### Kestrel, who carried the plates

```sh
gaiap seal kestrel.journal.ndjson kestrel.policy.json --secret kestrel.secret > kestrel.seal.json
gaiap seal --disclose --face kestrel --parties --from journal.ndjson --seal seal.json --secret lantern.secret > kestrel-sees.json
gaiap seal --disclose --face lantern --parties --from kestrel.journal.ndjson --seal kestrel.seal.json --secret kestrel.secret > kestrel-shows.json
gaiap seal --match kestrel-sees.json kestrel-shows.json > kestrel.match.json
```

```mermaid
flowchart TB
  J["12 entries of Lantern"]:::open
  J --- A["ship-1"]:::part
  J --- D["deliver-1"]:::part
  J --- F["10 others<br/>only the number of moves"]:::shut
  A --- A1["20 plate handed over<br/>ship-7, Aurora, time"]:::open
  D --- D1["800 freight paid<br/>20 plate went to Vega<br/>at Borealis"]:::open
  D --- D2["price and cost of the goods"]:::shut
  classDef open fill:#d9f2e0,stroke:#2f7d4f,color:#12331f
  classDef part fill:#fdf0cc,stroke:#a67c13,color:#3d2d05
  classDef shut fill:#e7e7ec,stroke:#8b8b96,color:#33333b
```

Kestrel knows who received the goods, so both sides use `--parties` and open the names of third parties.

### A lender, who asks about cash and loans

```sh
gaiap seal --disclose --line "cr|asset/cash" --line "cr|asset/loans" --from journal.ndjson --seal seal.json --secret lantern.secret > lender-sees.json
gaiap seal --check lender-sees.json --seal seal.json --statement statement.json --prior week-1.seal.json
```

One command checks the balances, the seal, the statement and the last seal.

```mermaid
flowchart TB
  B["books tree"]:::open
  B --- C["cr"]:::open
  B ---- U["2 other units<br/>14 postings"]:::shut
  C --- L1["asset/cash"]:::open
  C --- L2["asset/loans"]:::open
  C --- L3["12 other lines in 3 groups<br/>with the sums of each"]:::shut
  L1 --- E1["treasury<br/>130,000 + 47,000 − 1,120<br/>= 175,880"]:::open
  L2 --- E2["loan-1 to Vega<br/>50,000"]:::open
  E1 --- X1["8 postings"]:::shut
  E2 --- X2["1 posting"]:::shut
  classDef open fill:#d9f2e0,stroke:#2f7d4f,color:#12331f
  classDef shut fill:#e7e7ec,stroke:#8b8b96,color:#33333b
```

| To show | Use |
|---|---|
| All balances of a line | `--line "cr\|asset/cash"` |
| One balance: account, place, item, lot, purpose, actor, party | `--cell "cr\|asset:lent\|\|\|loan-1\|\|\|vega"` |
| Amounts without a date, which are in no balance | `--line "cr\|undated"` |
| Whole entries | their ids after `--disclose` |
| Whole entries and where both ends of each move are booked | the ids and `--postings` |
| The whole journal, to an auditor | `--all --postings` |

Closed neighbours of an opened balance show their sums. If two balances stand in one line and you open one, the sum of the other is visible.

A lender asks for the whole line. A single balance does not show whether the same name stands in the line a second time.

### An auditor, who draws a sample

From all entries:

```sh
gaiap seal --draw seal.json --share 1/4 --confidence 4/5 \
  --beacon 57ffdb61e1e11a260568022201ca52bad355d8dcfdab2cab4fb5e8c904cf0557 > draw.json
gaiap seal --disclose --share 1/4 --confidence 4/5 \
  --beacon 57ffdb61e1e11a260568022201ca52bad355d8dcfdab2cab4fb5e8c904cf0557 \
  --from journal.ndjson --seal seal.json --secret lantern.secret > auditor-sees.json
gaiap seal --check auditor-sees.json --seal seal.json --statement statement.json --prior week-1.seal.json \
  --share 1/4 --confidence 4/5 --beacon 57ffdb61e1e11a260568022201ca52bad355d8dcfdab2cab4fb5e8c904cf0557
```

From the amounts of one line, here sales:

```sh
gaiap seal --draw seal.json --by "cr|revenue/sales" --share 1/4 --confidence 4/5 \
  --beacon 57ffdb61e1e11a260568022201ca52bad355d8dcfdab2cab4fb5e8c904cf0557 > draw-sales.json
gaiap seal --disclose --by "cr|revenue/sales" --share 1/4 --confidence 4/5 \
  --beacon 57ffdb61e1e11a260568022201ca52bad355d8dcfdab2cab4fb5e8c904cf0557 \
  --from journal.ndjson --seal seal.json --secret lantern.secret > auditor-sales.json
gaiap seal --check auditor-sales.json --seal seal.json --by "cr|revenue/sales" --share 1/4 --confidence 4/5 \
  --beacon 57ffdb61e1e11a260568022201ca52bad355d8dcfdab2cab4fb5e8c904cf0557
```

From the entries that became known since the last seal:

```sh
gaiap seal --draw seal.json --since week-1.seal.json --share 1/4 --confidence 4/5 \
  --beacon 57ffdb61e1e11a260568022201ca52bad355d8dcfdab2cab4fb5e8c904cf0557
```

```mermaid
flowchart LR
  E["<b>a drawn entry, in full</b><br/>deliver-1, move 0<br/>32,000<br/>from revenue:goods<br/>to asset:receivable"]:::open
  J["journal tree<br/>place 5, counted from 0"]:::open --- E
  E --> F["books tree<br/>revenue/sales<br/>32,000 out"]:::open
  E --> T["books tree<br/>asset/receivables<br/>32,000 in"]:::open
  classDef open fill:#d9f2e0,stroke:#2f7d4f,color:#12331f
```

`--check` works out from the entry where both ends belong. An amount that is booked in another line, twice or not at all is refused.

| Drawn | Numbers | Entries shown |
|---|---|---|
| 5 of 12 entries | 0, 4, 8, 10, 11 | `open`, `ship-1`, `interest-1`, `note-1`, `sell-2` |
| 6 of 47000 centi-credits of sales | 12666, 26274, 28817, 34129, 34472, 43290 | `sell-1`, `deliver-1`, `fix-1` |

An entry and its corrections are always shown together.

| An auditor who gets the whole journal can | With |
|---|---|
| Check that it is the sealed one, entry by entry and line by line | `gaiap seal --check whole.json --seal seal.json` |
| Write it out as a journal and close it again. The statement must be the same, except for the hash of the journal file. | `gaiap seal --entries whole.json --seal seal.json > journal.ndjson` |

An auditor who may also have the secret needs no such file. Make the seal again from the journal, the policy, the secret, the statement and the last seal. It must be the published one, byte for byte. Whoever has the secret can also test guesses about later entries.

### What `--check` prints

One line of JSON. If anything is wrong it prints the reason instead, nothing else, and ends with exit code 1.

<details>
<summary>The fields of the result</summary>

| Field | Holds |
|---|---|
| `checked` | What was compared. `statement`, `prior` and `draw` are only in it if you gave them. `chart` is missing if the seal was made with another [chart of accounts](../crates/ledger/src/chart.rt) than this program has: a line may then mean something else. |
| `seal` | The head of the seal. Its `seal` must be the number that the issuer published. |
| `prior` | The last seal and how many `entries` it holds. `adjoins`: this period starts where that one ends. `compared`: the units that both seals open. `restated`: openings that differ from the last closing, or `null` if the periods do not touch. `statement`: the statement names the one under that seal as the one before it. `false` is right only for a report that replaces an older one. `null`: one of them names none. |
| `units` | How many are `sealed`, which are `opened` in full by this file, how many are `closed` in it, and `closedPostings`, how many postings those have |
| `lines`, `cells` | Every opened line and balance: `count` of postings, `opening`, `in`, `out`, `closing` |
| `entries` | Every opened entry: its place `at`, where it `belongs`, and the whole `entry`, or how many `moves` it has, what is `known` of it and what stays `hidden` |
| `draw`, `found` | What was drawn, and for each drawn number the entry that holds it. In a draw of amounts also the move and its side. |

Several files at once give a list, one result for each file.

</details>

## Compare two books

```mermaid
flowchart TB
  A["Lantern's file for Vega"] --> P
  B["Vega's file for Lantern"] --> P
  P["<b>1. Join</b><br/>an entry and its corrections,<br/>entries that share<br/>a reference"] --> Q
  Q["<b>2. Pair the rest</b><br/>same goods the other way,<br/>places that fit, times within<br/>one tick, nearest first"] --> C
  C["<b>3. Compare</b><br/>goods, custody, money<br/>and claims, each way,<br/>then the time"] --> V1["agrees"]:::open
  C --> V2["differs<br/>in this field, by this much"]:::bad
  C --> V3["missing<br/>on one side"]:::bad
  C --> V4["not-shown<br/>one side keeps it back"]:::shut
  classDef open fill:#d9f2e0,stroke:#2f7d4f,color:#12331f
  classDef bad fill:#fbdcd6,stroke:#b0452f,color:#4a160c
  classDef shut fill:#e7e7ec,stroke:#8b8b96,color:#33333b
```

| Deal | Lantern says | Vega says | Verdict |
|---|---|---|---|
| `fill-11` | 40 water in, 20,000 paid | the same | agrees |
| `fill-21` | 10 plate out, 15,000 received | the same | agrees |
| `pay-9` | 32,000 received | the same | agrees |
| `loan-1` | Vega owes 50,500 | owes 50,000 | differs by 500: interest that Vega has not booked |
| `fill-22` | 20 plate out, Vega owes 32,000 | owes 31,500 | differs by 500 |

Kestrel's file agrees on `ship-7`: 20 plate out, 20 back, 800 freight. The last times are 4,000 ms apart, less than one tick.

| Option | Use |
|---|---|
| `--within MS` | Largest gap between two times. The default is 10000, one tick. |
| `--names B_IN_A,A_IN_B` | The books call each other by other names than their own. |

| In the result | |
|---|---|
| `a.seal`, `b.seal` | Must be the numbers that the two sides published. A file made under another seal proves nothing. |
| `closedEntries` | How many entries a side leaves closed: here 5 of Lantern's 12 and 1 of Vega's 6 |
| `otherEntries` | Entries that a side shows although nothing changed hands in them |
| `matchedBy` | `reference`, or `likeness` for a pair that step 2 found |
| `paysFee` | Which side booked a fee or a tax for this deal |
| `not-shown` | A field that one side keeps back. It never counts as agreed. |
| `agrees` | Two parties say the same. That does not make it true. |

## Draw a sample

```mermaid
sequenceDiagram
  participant L as Lantern
  participant P as Nightly public file
  participant A as Auditor
  L->>A: seal.json
  Note over L,A: agree on share and confidence,<br/>and that the next file decides
  P-->>L: its SHA-256
  P-->>A: its SHA-256
  A->>A: seal --draw: these entries
  L->>A: seal --disclose: these entries, in full
  A->>A: seal --check: all of them, all under the seal
  A->>A: compare each with receipts, partners and public files
```

`gaiap seal --hash FILE` prints the SHA-256 of any file. Agree on the file, the share and the confidence before that file exists. Then nobody can choose the sample, neither Lantern nor the auditor.

| Draw by | What is drawn | Finds | Does not find |
|---|---|---|---|
| Entries | Every entry equally often | Many false entries, large or small | A few false entries, however large |
| New entries: `--since week-1.seal.json` | Only entries that became known after the last seal | The same, without drawing last week's entries again | The same |
| Amounts of a line: `--by "cr\|revenue/sales"` | An entry as often as it is large | A false share of the amount, also if it is one entry | Amounts that are too small or left out |

How many must be drawn? State two numbers: the share of false entries, or of false credits, that you want to catch, and how sure you want to be.

| Drawn from | False share | Confidence | False, at least | Drawn |
|---:|---:|---:|---:|---:|
| 20 | 1/20 | 19/20 | 1 | 19 |
| 100 | 1/20 | 19/20 | 5 | 45 |
| 1000 | 1/20 | 19/20 | 50 | 57 |
| 1000000 | 1/20 | 19/20 | 50000 | 59 |
| 1000 | 1/100 | 19/20 | 10 | 258 |
| 1000000 | 1/100 | 19/20 | 10000 | 299 |
| 1000000 | 1/100 | 99/100 | 10000 | 459 |
| 100000 | 1/1000 | 19/20 | 100 | 2950 |

<details>
<summary>How the size and the numbers are computed</summary>

| Step | Rule | 20 entries, 1/20, 19/20 |
|---|---|---|
| 1 | False = the share of all, rounded up | 1 |
| 2 | Chance = 10^18 parts of 10^18 | 1 |
| 3 | For each draw: chance × (left − false) ÷ left, rounded up | 19/20, then 18/20, then 17/20 |
| 4 | Stop when chance ≤ 1 − confidence | 1/20 after 19 draws |

Rounding up can add one draw when the chance falls exactly on the limit. It never leaves one out.

| Step | The numbers, from `n` things, `k` drawn |
|---|---|
| 1 | Take the turns `n − k` to `n − 1`, one after the other. |
| 2 | `x` = the first 16 bytes of SHA-256(`08`, seal number, public value, turn as 8 bytes), as a number, mod (turn + 1) |
| 3 | Draw `x`. If it is drawn already, draw the turn itself. |

This is Floyd's method. No number comes twice, and every set of `k` numbers is equally likely. The remainder in step 2 favours no number by more than one part in 2^64.

With `--since` the numbers are drawn from the new entries alone. The draw then lists their places in the whole journal.

A line's amounts are numbered through its cells and postings in sealed order. An amount of 300 takes 300 numbers. `--check` takes the total of the line from the seal, never from the answer, and works out which numbers a shown posting holds.

</details>

## Seal every period

```mermaid
flowchart LR
  subgraph one["Seal of week 1"]
    A["3 entries"]
  end
  subgraph two["Seal of week 2"]
    B["the same 3 entries"] --- C["9 entries that became known later"]
  end
  one -- "its number and the proof<br/>stand in the next seal" --> two
```

| After week 1 is sealed, Lantern wants to | |
|---|---|
| Correct an entry | Yes. The correction is a new entry at the end. |
| Give an undated entry its time | Yes. Take it back and book it again with its time, both at the end. |
| Add a late entry for week 1 | Yes, at the end. `--check --prior` lists every opening that no longer equals the last closing, under `restated`. |
| Change, drop, insert or reorder an old entry | Refused |
| Show another "week 1" to somebody else | The next seal can name only one of them |
| Compare week 2 with another "week 1" than the published one | Refused, if the statement names the one before it |

A seal has no clock. It is as old as the first moment when others saw its number. Publish it where everyone sees the same page.

## What a dishonest issuer can still do

Lantern stands for the issuer here. The right column names the test in [tests/seal.py](../tests/seal.py) that tries it.

| Refused at once | Because | Test |
|---|---|---|
| Change, drop, add or swap an entry | The journal gets another number | `test_a_swapped_order`, `test_an_entry_dropped_from_the_journal` |
| Change one bit of a disclosure, or add a word | Nothing in the file is without effect | `test_a_disclosed_entry_with_its_postings`, `test_words_that_are_not_sealed` |
| Publish other totals than the sealed ones | The seal names the statement and opens the same lines | `test_a_statement_with_other_totals` |
| Keep a loss in a unit that stays closed | It could be `cr` a second time. A seal with a statement opens every unit. | `test_the_seal_carries_the_statement` |
| Answer a lender or a draw from a second `cr` | The seal and all files under it are read together. One name has one place. | `test_a_second_unit_under_one_name` |
| Hide a loss as a negative amount in a closed part | In and out are two sums, never below zero, each at most 2^128 − 1, and a larger sum is refused | `test_a_negative_amount_hidden_in_a_sibling` |
| Leave an amount out of the books, or count one twice | The books and the journal must hold the same number of postings, and what moved in must have moved out | `test_a_seal_whose_numbers_do_not_fit` |
| Answer a draw with other entries | The numbers follow from the seal and the public value | `test_the_drawn_entries_must_all_be_shown` |
| Bury one large false sale among small ones | Drawn by amounts, a large sale is hit as often as it is large | `test_a_large_amount_cannot_hide_among_small_entries` |
| Rewrite the past | The new seal carries the proof about the old one | `test_the_past_cannot_change` |
| Compare this week with a last week that was never published | The statement names the one before it, and the last seal names its own. They must be the same. | `test_a_statement_follows_the_one_under_the_last_seal` |

| Not refused, but everyone sees it | Where | Test |
|---|---|---|
| Put an amount aside as undated | In the line `undated` | `test_random_journals` |
| Add a late entry to a closed period | The openings change, and `restated` lists them | `test_what_a_closed_period_says_now` |
| Keep a unit closed in a seal without a statement | `closed` and `closedPostings` count it | `test_a_second_unit_under_one_name` |

| Found when that part is opened or drawn | How | Test |
|---|---|---|
| Put another amount into the totals than the entry says | A drawn entry comes with both ends of every move, and the amounts must be the same | `test_another_amount_than_the_entry_says` |
| Book an amount in the wrong line or at the wrong place | The entry says where both ends belong | `test_a_posting_booked_elsewhere` |
| Leave one amount out and count another twice | The entry whose amount is missing cannot show both ends | `test_a_posting_that_is_missing_or_counted_twice` |
| Show one balance and keep a second one with the same name | All balances of the line are open, and one name comes twice | `test_a_second_balance_under_one_name` |
| Seal two entries under one name | Both names are read | `test_two_entries_with_one_name` |
| Move a cost out of its period with a false time | Compare the time with the partner or the public file | `test_random_deals_with_planted_differences` |
| Add an entry now and say that it was known last week | `--prior` and `--since` compare its time with the cutoff of the last seal, which does not hold it | `test_an_entry_known_before_the_last_seal` |

| Not stopped by a seal | What helps |
|---|---|
| Print a profit that does not follow from the `trial` | `gaiap close --check` works out the tables again |
| Print a false number that the `trial` cannot give, such as the lowest cash within the period | Only the whole journal shows it: close it again. The seal names the statement, so the false number stays on record. |
| Show a partner only some of their deals | A deal that only the partner knows comes out as `missing`. `closedEntries` counts what stays closed. |
| Leave something out before sealing | Counts, partners' books, public files |
| Seal an invented deal | Drawn entries compared with the partner and with public files |
| Agree on a lie with a friend | Names of related parties. Two friends count as one. |
| Keep back a correction when showing an entry by hand | The program shows both. Ask for the balance of the line, or draw. |
| Show two seals to two readers | One public place for the number |
| Refuse to open a part | The refusal is visible. Report it. |

## What a seal does not prove

```mermaid
flowchart LR
  A["The journal did not change<br/>after the seal"]:::open --- B["The statement shows<br/>the sealed totals"]:::open --- C["What is shown<br/>is in the journal"]:::open
  G["The totals are made<br/>of the entries"]:::part
  D["The entries are true"]:::bad --- E["Nothing is missing"]:::bad --- F["Estimates and lines<br/>are chosen well"]:::bad
  classDef open fill:#d9f2e0,stroke:#2f7d4f,color:#12331f
  classDef part fill:#fdf0cc,stroke:#a67c13,color:#3d2d05
  classDef bad fill:#fbdcd6,stroke:#b0452f,color:#4a160c
```

| Colour | |
|---|---|
| Green | Proven by the seal |
| Yellow | Proven for every entry that is shown with its postings. A sample makes it likely for the rest. |
| Red | Needs other evidence: partners, counts and the public files |

## The exact format

The fields of every file are in [seal-v1.schema.json](../schema/seal-v1.schema.json). A second reading of this page in plain Python is in [tests/seal_reference.py](../tests/seal_reference.py). It must give the same bytes as the program.

<details>
<summary>The bytes of an entry</summary>

Two exporters agree if their entries say the same, however the JSON is written. The entry becomes text, one value per line, each line ended by a line feed. Missing is an empty line.

| Lines | Values |
|---|---|
| 1 | `gaiap-entry/1` |
| 3 | `entity`, `source`, `epoch` |
| 2 | Number of moves, number of references |
| 13 | `id`, `kind`, `effectiveMs`, `observedMs`, `admittedMs`, `revision`, `corrects`, then `at`: `place`, `item`, `lot`, `purpose`, `actor`, `party` |
| 18 for each move | `unit`, `amount`, `basis`, `clears`, then from and to: `account` and the six dimensions |
| 1 for each reference | `evidence`, sorted by bytes |

The dimensions of an end are those that its account takes, filled from `at`, as in [Formats](formats.md#gaiap-ledger2-one-json-object-per-line).

`gaiap seal --canon journal.ndjson interest-1` prints this text. Its SHA-256 is `7928b783bbbbe8cd6ebeeab05bbf352df18e1f063aac571330b963e494f98760`.

```text
gaiap-entry/1
lantern
books
s1
1
1
interest-1
accrue
1123200000
1123200000
1123200500
1



loan-1


vega
cr
500
agreed

revenue:interest


loan-1


vega
asset:receivable


loan-1


vega
loan-1
```

`gaiap seal --canon journal.ndjson` prints the hash of every entry. Compare two lists to find where two exporters part.

</details>

<details>
<summary>What is hashed</summary>

`‖` joins bytes. `n4`, `n8` and `n16` are numbers of that many bytes, highest byte first. Every hash is SHA-256. The first byte says what is hashed, so no two kinds can be mistaken for each other.

| First byte | Hash of | Input after the first byte |
|---|---|---|
| `00` | Field | salt ‖ value |
| `01` | Node | left node ‖ right node, each hash ‖ five sums as n16 |
| `02` | Entry | moves n4 ‖ references n4 ‖ hashes of all its fields |
| `03` | Key and salt | see below |
| `04` | Posting | salt ‖ place of the entry n8 ‖ move n4 ‖ side ‖ five sums as n16 |
| `05` | Cell | postings n8 ‖ root of its postings ‖ name |
| `06` | Line | cells n8 ‖ root of its cells ‖ name |
| `07` | Unit | lines n8 ‖ root of its lines ‖ name |
| `08` | Draw | seal number ‖ public value ‖ turn n8 |

| Secret value | Made from |
|---|---|
| Key of an entry | `03` ‖ SHA-256(secret without outer spaces) ‖ SHA-256(text of the entry) |
| Salt of field `i` | `03` ‖ key ‖ `i` n4. Fields count from 0, starting with `id`. |
| Salt of a posting | The same with `i` = number of fields + 2 × move + side, where from is 0 and to is 1 |

Showing an entry in full shows its key. Showing single fields shows their salts and the hashes of the other fields.

</details>

<details>
<summary>The two trees and their sums</summary>

The shape is that of RFC 6962: the left part takes the largest power of two that is smaller than the number of leaves.

```mermaid
flowchart TB
  R["<b>12 entries</b><br/>the number in the seal"]:::open
  R --- A["0 to 7"]:::made
  R --- B["8 to 11"]:::shut
  A --- C["0 to 3"]:::shut
  A --- D["4 to 7"]:::made
  D --- E["4 and 5"]:::shut
  D --- F["6 and 7"]:::made
  F --- G["6"]:::shut
  F --- H["<b>7: paid-1</b><br/>shown"]:::open
  classDef open fill:#d9f2e0,stroke:#2f7d4f,color:#12331f
  classDef made fill:#ffffff,stroke:#2f7d4f,color:#12331f,stroke-dasharray:4 3
  classDef shut fill:#e7e7ec,stroke:#8b8b96,color:#33333b
```

To check `paid-1` the file brings four grey nodes, each a hash and five sums. White nodes are computed. The green root must be the one in the seal.

| Tree | Leaves | Five sums |
|---|---|---|
| Journal | Entries known by the cutoff, by the time they became known, then by id. That time is `admittedMs`, else `observedMs`, else `effectiveMs`. An entry with none of the three is refused. | 1, 2 × moves, 0, 0, 0 |
| Books | Units, in them lines, in them cells, in them postings. Names by bytes, postings by entry, move and side. | 1, in before the period, out before, in during it, out during it |

| Name | Form | Example |
|---|---|---|
| Line | `element/line` of the [chart](../crates/ledger/src/chart.rt), or `undated`, or `later` | `asset/cash` |
| Cell | account, place, item, lot, purpose, actor, party, joined by `\|` | `asset:lent\|\|\|loan-1\|\|\|vega` |

An undated posting puts its amount into the last two sums. A later one has only its count. A unit passes on only its count, because amounts of two units cannot be added.

| Rule for names | Why |
|---|---|
| Names rise with their places, in one file and in all files under one seal together | No unit, line or balance can stand there twice |
| A seal that names a statement opens every unit | A closed one could be `cr` a second time |

</details>

<details>
<summary>The number of a seal</summary>

SHA-256 of these lines, each ended by a line feed. What is absent is left empty after the equals sign.

```text
gaiap-seal/1
entity=
source=
epoch=
fromMs=
toMs=
knownByMs=
entries=
postings=
journal=
units=
ledger=
chart=
statement=
prior=
```

`journal` and `ledger` are the hashes of the two roots. Their sums follow from `entries` and `postings`. `chart` is the SHA-256 of the lines `code|element|line|dimensions`. `statement` is the SHA-256 of the statement's text, unpacked if the file is a `.gz`. `books` and `growth` in the file are not part of the number. They only open what the number fixes.

The statement names the policy by its hash. So the seal also fixes who is inside, the kind of each party, and the purposes, goals and limits. Show the policy file, and anyone can compare its `gaiap seal --hash` with `rules.policy` in the statement.

</details>

## What is proven

The proofs are in [crates/digest](../crates/digest). They hold for the functions that the program runs, for all inputs.

| In words | Function | Clause |
|---|---|---|
| The hash is SHA-256 of FIPS 180-4, for every input below 2^61 bytes | `sha256::sha256` | result |
| The sums of a root are the sums over all leaves | `tree::root` | `sums` |
| Only these leaves give this root ✱ | `tree::root` | `alone` |
| What is shown and what is closed add up to the root. Sums cannot be hidden. | `tree::rebuild` | `sums` |
| What is shown stands at that place among the sealed leaves ✱ | `tree::rebuild` | `members` |
| No place is shown twice | `tree::rebuild` | `ordered` |
| Two accepted files never contradict each other ✱ | `tree::rebuild` | `settled` |
| The old journal is the front of the new one ✱ | `tree::grow` | `extends` |
| The numbers that a posting holds in a draw are its own ✱ | `tree::ahead` | `before` |
| Every opened field is the sealed field ✱ | `shown::shown` | result |
| The hash of a field, entry, posting or part fixes what went in ✱ | `record::field`, `record::entry`, `record::posting`, `record::group` | `only` |
| What is shown of the books, be it a unit, a line, a balance or a posting, is what was sealed at that place ✱ | `books::groups`, `books::postings` | result |
| The draw is a function of seal, public value and size | `draw::draw` | result |
| Drawn numbers are in range and none comes twice | `draw::draw` | `fair` |
| Enough are drawn | `draw::sample` | result |
| The checksum of gzip, made with a table, is CRC-32 worked out bit by bit | `crc::crc32` | result |

✱ Unless two different inputs with the same SHA-256 stand among those that were hashed. This is a hypothesis of the theorem. Nobody has ever shown such a pair.

One more theorem, `posting_stands` in [Whole.antt](../crates/digest/proofs/Whole.antt), joins the four levels of the books:

```mermaid
flowchart LR
  A["The checks accept a unit,<br/>a line in it, a balance in that<br/>and a posting in that.<br/>Each root is the one<br/>named above it."]:::open --> B["The posting stands<br/>in the sealed book, in this<br/>balance, line and unit"]:::open
  A --> C["The five sums of the line<br/>are the sums over all<br/>postings of that line"]:::open
  classDef open fill:#d9f2e0,stroke:#2f7d4f,color:#12331f
```

| Not proven, only tested | How |
|---|---|
| Reading files and JSON, calling the checks in the right order, and handing the root of each level of the books to the level above | Every single-bit change of three files, random edits of whole parts, planted lies, random journals against the second reading in Python |
| Reading several files together | Books with units, lines and balances doubled at random, against the second reading |
| The comparison with the statement, and between two books | Weeks worked out by hand, random deals with planted differences |
| The frame of a gzip file | Python's own packer. The unpacking itself is proven by its authors. |
| That a hash hides its input | Nobody can prove this today. Salts have 32 bytes. |

## Limits

| | |
|---|---|
| A sum | Below 2^128. A larger one is refused. |
| A draw | At most 20000 numbers, from fewer than 2^64 |
| An unpacked file | At most 4 GiB. Journals, seals and statements may be `.gz` files. |
| 100,000 entries with 4 moves each, 105 MB | The seal has 2 kB with the lines of `cr` open. Two entries with their postings have 30 kB. |
| A seal with a statement opens every unit | 45 kB for `cr` and 120 goods with two lines each, 14 kB as a `.gz` |
| The whole journal in one file, with postings | About 2 kB for each entry. Making the file takes 40 kB of memory for each entry. |

| Also in this command | |
|---|---|
| `gaiap seal --hash FILE...` | SHA-256 of files |
| `gaiap seal --unpack FILE.gz` | The text in a gzip file |
| `gaiap seal --check FILE...` | Several files at once. Files under one seal must fit together. |

| For other crates | |
|---|---|
| `seal::agrees(seal, statement)` | Checks both and gives the number of the seal and of the one before |
| `seal::unpack(bytes)`, `seal::sha256(bytes)` | The same as the commands above |

Unpacking uses the proven inflate from the examples of Rattle, Copyright 2026 Anthropic PBC, Apache License 2.0. Its [notice](../crates/seal/NOTICE) goes with the program.
