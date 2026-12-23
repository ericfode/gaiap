# Seals

**A seal is a short file that fixes a journal on a day.** Publish it, and nobody can change the journal later without being seen. It shows totals and no entry. Later you open single parts, and anyone can check that they stood in the journal on that day.

Seals are for outsiders: a partner, a lender, an auditor. You do not need one to run a faction. A seal does not show that the journal is true.

```mermaid
flowchart LR
  J["<b>journal</b><br/>40 entries,<br/>Lantern keeps it"] -- "gaiap seal" --> S["<b>seal</b><br/>published"]
  J -- "--disclose" --> V["for Vega, a buyer:<br/>its 3 deals"] & L["for a lender:<br/>one balance"] & A["for an auditor:<br/>6 random entries"]
  V & L & A & S --> C{{"--check"}} --> R["what the part says,<br/>or why it is refused"]
```

## Make one

These are the first two of the [four weeks of plates](../examples/plates/README.md). Run the commands in the top folder of this project.

```sh
secret=examples/seal/lantern.secret
gaiap book examples/plates/events.ndjson examples/plates/week-2.policy.json > lantern.ndjson
gaiap close lantern.ndjson examples/plates/week-1.policy.json > week-1.json
gaiap close lantern.ndjson examples/plates/week-2.policy.json > week-2.json
gaiap seal lantern.ndjson examples/plates/week-1.policy.json --secret $secret --statement week-1.json > week-1.seal.json
gaiap seal lantern.ndjson examples/plates/week-2.policy.json --secret $secret --statement week-2.json --prior week-1.seal.json > week-2.seal.json
```

| Option | Does |
|---|---|
| `--secret FILE` | Hides what stays closed. At least 32 characters, for example from `openssl rand -hex 32`. Use one for the whole life of a journal. If it is lost, nothing more can be opened |
| `--statement FILE` | Names the [closing statement](statement.md) and shows the total of every line. If one differs from the statement, no seal is made |
| `--prior SEAL` | Names the last seal and proves that all its entries still stand unchanged |

Publish the file, or only the number `seal` in it, where everybody sees the same. A seal is as old as the day when others first saw it.

```mermaid
flowchart LR
  A["seal of week 1<br/>17 entries"] -- "its number, and the proof<br/>that the 17 still stand" --> B["seal of week 2<br/>40 entries"] -.-> C["seal of week 3"]
```

You can still correct an entry or add a late one. It becomes a new entry at the end, and the next check shows which totals changed.

## Open a part

| For | Write | They see |
|---|---|---|
| Everybody | | The seal: the total of every line, and how many entries there are |
| A partner | `--face vega` | Their own entries: goods, price, place, time, receipt. Costs, fees, pilot and job stay closed, but one sees that they are there |
| A carrier | `--face kestrel --parties` | The same, with the names of the others in the deal |
| A lender | `--line "cr\|asset/cash"` | Every balance of this line |
| | `--cell "cr\|asset:cash\|treasury\|\|\|\|\|"` | One balance: account, place, item, lot, purpose, actor, party |
| An auditor | `sale-2-2-paid --postings` | Single entries in full, and where both ends of every amount stand in the totals |
| | `--all --postings` | The whole journal |

```sh
gaiap seal --disclose --face vega --from lantern.ndjson --seal week-2.seal.json --secret $secret > vega-sees.json
gaiap seal --disclose --line "cr|asset/cash" --from lantern.ndjson --seal week-2.seal.json --secret $secret > lender-sees.json
gaiap seal --check lender-sees.json --seal week-2.seal.json --statement week-2.json --prior week-1.seal.json
```

The check prints one line of JSON, or the reason why it refuses the file.

| Field | Says |
|---|---|
| `checked` | What was compared. If `chart` is missing, the seal was made with another [chart of accounts](../blood/pkg/gaiap/ledger/chart.blood) |
| `seal` | The seal. Its number must be the published one |
| `lines` `cells` | The open lines and balances. Here: cash of 2,000.00 + 2,400.00 in − 1,900.00 out = 2,500.00 |
| `entries` | The open entries: the whole `entry`, or what is `known` of it and what is `hidden` |
| `units` | How many units, such as `cr` or `item:plate`, are `closed` in this file |
| `prior` | The last seal. `restated` lists each line that no longer opens where the last seal closed it |
| `draw` `found` | The random numbers, and the entry that holds each |

## Compare two books

Vega seals its own books and opens its deals with Lantern.

```sh
vega=examples/seal/vega
gaiap book $vega.events.ndjson $vega.policy.json > vega.ndjson
gaiap seal vega.ndjson $vega.policy.json --secret $vega.secret > vega.seal.json
gaiap seal --disclose --face lantern --from vega.ndjson --seal vega.seal.json --secret $vega.secret > vega-shows.json
gaiap seal --match vega-sees.json vega-shows.json
```

| Receipt | Lantern sold | Vega bought | Answer |
|---|---:|---:|---|
| `receipt-sale-1-2-paid` | 100 plates, 1,200.00 | 100 plates, 1,200.00 | `agrees` |
| `receipt-sale-2-2-paid` | 100 plates, 1,200.00 | 100 plates, 1,150.00 | `differs` |
| `receipt-sale-2-3-paid` | 100 plates, 1,200.00 | nothing | `missing` |

| Good to know | |
|---|---|
| Two entries belong together | If they name the same receipt. Else if the same goods, or credits if there are none, changed hands at the same place at most 10 seconds apart, or `--within MS` |
| `not-shown` | One side keeps a field closed. That never counts as agreed |
| `closedEntries` | How many entries each side does not show at all |
| `--names B_IN_A,A_IN_B` | For books that call each other by other names |

## Draw a sample

First agree on a public number that nobody can know yet, such as the SHA-256 of the next [public file](public-data.md). Then nobody can choose what is drawn.

```sh
draw="--share 1/4 --confidence 4/5 --beacon $(printf 'published after the seal' | sha256sum | cut -c1-64)"
gaiap seal --draw week-2.seal.json $draw
gaiap seal --disclose $draw --from lantern.ndjson --seal week-2.seal.json --secret $secret > auditor-sees.json
gaiap seal --check auditor-sees.json --seal week-2.seal.json $draw
```

If a quarter of the 40 entries were false, 6 random ones would hold a false one in at least 4 of 5 cases. Compare them with receipts, partners and public files.

| Draw from | Write | Finds |
|---|---|---|
| All entries | | Many false entries |
| The 23 entries since the last seal | `--since week-1.seal.json` | The same, without the old ones again |
| The credits of one line | `--by "cr\|revenue/sales"` | One large false sale. It is drawn as often as it is large |

| To be 19/20 sure | Draw |
|---|---|
| that fewer than 1/20 are false | 19 of 20, 45 of 100, 57 of 1,000, 59 of 1,000,000 |
| that fewer than 1/100 are false | 95 of 100, 258 of 1,000, 299 of 1,000,000 |

## What it stops, and what not

| Somebody tries to | Then |
|---|---|
| Change, drop or add an old entry | The next seal is refused |
| Say today that an entry was known last week | Refused, because the last seal does not hold it |
| Change one bit of an opened part, or add a word | Refused |
| Print other totals in the statement | Refused |
| Hide an amount as a negative one | Refused |
| Hide an amount under a name that stands there twice | Refused |
| Answer a draw with other entries | Refused |
| Leave out when something happened | Everybody sees the amount in a line called `undated` |
| Add an entry to a closed week | Everybody sees the line under `restated` |
| Count another amount than an entry says, in another line, twice or never | Found when this entry is drawn |
| Bury one large false sale among many small ones | Found by a draw with `--by` |
| Show a partner only some of the deals, or other amounts | The partner finds them as `missing` or `differs` |
| Leave something out, or seal an invented deal | Not stopped. Ask for receipts, and look at the partner and the public files |

## The exact bytes

For whoever writes a program of their own. [tests/seal_reference.py](../tests/seal_reference.py) is one, in plain Python. All fields of the files stand in the [schema](../schema/seal-v1.schema.json).

`H` is SHA-256, `‖` joins bytes, `n8` is a number in 8 bytes, highest byte first. `03` is one byte.

| Thing | Is |
|---|---|
| Which entries | All that were known by `knownByMs`, in the order of that time, then of `id`. The time is `admittedMs`, else `observedMs`, else `effectiveMs` |
| Fields of an entry | `id` `kind` `effectiveMs` `observedMs` `admittedMs` `revision` `corrects` and the six names of `at`. For each move `unit` `amount` `basis` `clears`, then `from` and `to` with `account` and the six names it [takes](formats.md#gaiap-ledger2-one-json-object-per-line). Then the evidence, sorted. What is missing is empty |
| Text of an entry | `gaiap-entry/1`, entity, source, epoch, number of moves, number of evidence, all fields. Each ends with a line feed |
| Key of an entry | H(`03` ‖ H(secret) ‖ H(text)). The secret counts without spaces around it |
| Salt number `i` | H(`03` ‖ key ‖ `i` n4) |
| Field number `i`, from 0 | H(`00` ‖ salt `i` ‖ value) |
| Entry | H(`02` ‖ moves n4 ‖ evidence n4 ‖ all fields). Five sums: 1, 2 × moves, 0, 0, 0 |
| When an entry counts | `later` if it happened after `toMs`. Else `undated` if `effectiveMs` or `admittedMs` is missing. Else `before` if it happened at or before `fromMs`. Else `during` |
| End of a move | H(`04` ‖ salt ‖ place of the entry n8 ‖ move n4 ‖ side ‖ five sums n16). The side is `00` for from and `01` for to. The salt has the number: fields + 2 × move + side |
| Its five sums | 1, in before, out before, in during, out during. `undated` stands under during. `later` has only the 1 |
| Balance, line, unit | H(`05`, `06` or `07` ‖ parts n8 ‖ hash and five sums of the tree of its parts ‖ name). A unit hands only its first sum up |
| Their names | `account\|place\|item\|lot\|purpose\|actor\|party`. For a line `element/line` of the chart, or `undated`, or `later`. Sorted by bytes. The ends in a balance stand by entry, move, side |
| Two nodes | H(`01` ‖ left ‖ right), each as its hash and five sums n16. The sums are added |
| Tree | The left side takes the largest power of two below the number of leaves, as in RFC 6962 |
| `shut` `growth` | The closed nodes from left to right. In `growth` they are cut where the last seal ended |
| `journal` `ledger` | The hash of the tree of all entries, and of all units |
| `chart` | H of one line `code\|element\|line\|takes` with a line feed for each account of the [chart](../blood/pkg/gaiap/ledger/chart.blood) |
| `statement` `prior` | H of the file of the statement. The number of the last seal |
| Number of a seal | H of `gaiap-seal/1` and `entity=` `source=` `epoch=` `fromMs=` `toMs=` `knownByMs=` `entries=` `postings=` `journal=` `units=` `ledger=` `chart=` `statement=` `prior=`, each with its value and a line feed |
| Draw `k` of `n` | For each turn from n − k to n − 1: the first 16 bytes of H(`08` ‖ seal ‖ public number ‖ turn n8), modulo turn + 1. If that is drawn already, the turn itself. With `--by`, the numbers count what moved in the period, end after end in the order of the line |

## What is proven

The proofs in [crates/digest](../crates/digest) hold for all input. They are about the rule. The program follows the same rule [in Blood](../blood/pkg/gaiap/seal), and [tests](../MODEL.md) hold it to that.

| In words | Function |
|---|---|
| The hash is SHA-256 | `sha256::sha256` |
| Only these leaves give this root ✱ | `tree::root` |
| What is open and what is closed add up to the root, and stands where it was sealed ✱ | `tree::rebuild` |
| The old journal is the front of the new one ✱ | `tree::grow` |
| Every open field, entry, balance and line is the sealed one ✱ | `shown::shown` `record::entry` `books::postings` `books::groups` |
| An open end of a move stands in the balance, line and unit that it names, and the line is the sum of all its ends ✱ | `posting_stands` in [Whole.antt](../crates/digest/proofs/Whole.antt) |
| Drawn numbers are in range, none comes twice, and there are enough | `draw::draw` `draw::sample` |

✱ Unless somebody finds two inputs with the same SHA-256. Nobody has.

Reading files, comparing with a statement and comparing two books are tested, not proven. A sum stays below 2^128. A draw has at most 20,000 numbers.
