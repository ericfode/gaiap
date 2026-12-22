# What a statement answers

Each folder is one short story with one question. `journal.ndjson` holds what happened, `policy.json` the rules, and `expect.json` the numbers that were worked out by hand. The [guide](../../docs/statement.md) explains every line.

```sh
gaiap close examples/close/gaps/journal.ndjson examples/close/gaps/first.policy.json
```

| Folder | Question | Look at | Answer |
|---|---|---|---|
| [plates](plates) | How was a good week? | `result` `liquidity` `position` | 1,200 cr earned: 500 more in the purse and a hauler for 700. The journal is made from the [shared example](../plates/README.md) |
| [gaps](gaps) | Can I rely on it if something is missing? | `trust` `questions` | First 25 cr and 2 fuel are missing and 6 cr are found. That is 2.52%, so `unsure`. Then a receipt turns up for the 25 cr: 0.99%, `sound` |
| [counts](counts) | What did nobody count? | `counts` `questions` | Ore and fuel for 110 cr, a till with 50 cr, a purse with 30 cr, and whom to ask |
| [open-jobs](open-jobs) | What is under way, and what went silent? | `jobs` `custody` `questions` | A trip and its ship are silent since day 1. The answer to a sale was lost. 10 medicine belong to Vega |
| [claims](claims) | Who owes whom, and what is late? | `open` `ageing` `questions` | Vega is late with 700 cr. We are late with 100 cr to Kestrel |
| [late-receipt](late-receipt) | What does a late receipt change? | `equity` `notes` | The first week stays as it was printed. The second shows 25 cr more as a correction |
| [losses](losses) | What will not happen again? | `result` `performance` | Of the loss of 540 cr, 530 cr are once: a raid, a cracked smelter, and what the insurer paid |
| [members](members) | What did each member put in, take out and hold? | `members` `equity` | `pilot-1` put in 1,200 cr, took out 50 cr and holds 40 cr. `pilot-2` owes 5 cr |
| [capital](capital) | What belongs to outsiders, and what may I spend? | `outsiders` `funds` `liquidity` | Outsiders own 2,000 of 3,750 cr. 450 cr may only go into the hall |
| [old-stock](old-stock) | What if nobody knows what goods cost? | `resources` `notes` `questions` | 300 cr are marked as an estimate. 3 lamps have no cost and are asked for. Looted goods cost nothing |
| [ships](ships) | Where did the hours go? | `hours` `questions` | `ship:hauler-1` has 48 of 240 hours on record. Nobody has heard of `ship:hauler-2` since the first day |
| [one-pilot](one-pilot) | Does it work for one pilot? | `result` `hours` | 100 plates for 1,200 cr earn 400 cr in 40 hours |

[make.py](make.py) writes all of it. Run `python3 examples/close/make.py` after a change.
