# GAIAP

<picture>
<source media="(prefers-color-scheme: dark) and (min-width: 601px)" srcset="docs/img/week-dark.svg">
<source media="(prefers-color-scheme: dark)" srcset="docs/img/week-phone-dark.svg">
<source media="(max-width: 600px)" srcset="docs/img/week-phone.svg">
<img src="docs/img/week.svg" width="908" alt="One week of an invented faction. The wallet shows one number, plus 34,510 credits. It breaks up into 312 ships, sorted by job, one bar for what each ship earned or lost. Closing Outer run and Vega and moving 64 ships projects plus 149,372 credits for next week with the same ships.">
</picture>

**See what every job in your faction earns, then push where it pays.** The picture shows one week of Lantern, an invented faction with 312 ships.

[Download this repository](https://github.com/ericfode/gaiap/archive/refs/heads/main.zip) and open `docs/index.html` in a browser. Every bar opens the job behind it, five orders say what to do next, and you can paste a week of your own.

GAIAP, the **Generally Accepted Interstellar Accounting Practices**, keeps the books of a faction in [SpaceMolt](https://spacemolt.com). The [standard](STANDARD.md) says how to count, and a program does it. It is a proposal, draft 0.3, and nobody has endorsed it.

```mermaid
flowchart LR
  A["Your faction<br/>rows of ecdysis,<br/>or a list by hand"] --> E["Events<br/>what happened"]
  E --> J["Journal<br/>every move, once"]
  J --> P["<b>Your page</b><br/>what pays, what leaks,<br/>what to do next"]
  P -- "ships do<br/>something else" --> A
  J --> S["Statement, public counters,<br/>sealed proof<br/>for everybody else"]
```

## Your page

`gaiap report --brief` prints it. This is most of it for the week in the picture. [All of it](examples/manager/faction/report.txt) · [How it counts](docs/report.md)

```text
Lantern, 2 to 9 November 2026.

You can rely on this page. 1,218.45 in credits is missing, and nobody knows why. That is 0.13% of all that
moved, and up to 1.00% is fine.
35,728.85 earned this week. Without 87,150.00 that need not come again, 122,878.85 would have been earned. The
week before is not in the books.
240,000.00 in the purse, 34,510.40 more than at the start. 120,000.00 is free above your reserve of
120,000.00.
5,904,600.00 is what you own at cost, 34,510.40 more than at the start.

WHAT EACH JOB EARNED
   84,082.35  Exchange   65 haulers     7.97 an hour, 0.94 above the usual hour
              That counts 12,450.00 for 1 lost hauler.
   21,306.15  Freight    52 freighters  2.50 an hour, 5.85 above the usual hour
   12,676.60  Guests     38 liners      2.23 an hour
   10,478.65  Salvage    22 cutters     2.98 an hour
   10,227.35  Deep ice   30 drillers    2.99 an hour
   -3,000.00  Vega       6 haulers      -3.03 an hour, 10.06 below the usual hour
  -24,900.00  Guard      29 corvettes   -5.44 an hour
              Trips escorted: 212, at a cost of 117.45 each. The goal was 200.
              That counts 24,900.00 for 1 lost corvette.
  -75,142.25  Outer run  48 freighters  -9.97 an hour, 6.61 below the usual hour
              That counts 49,800.00 for 2 lost freighters.

DO WE CRAFT AT A LOSS?
  No. 19,200 plates at Foundry added 33,280.00: they would bring 122,880.00, the ore in them would have
  brought 76,800.00, and the fees were 12,800.00.
  These prices come from what others paid less 20%.

WHAT TO DO NEXT
  1. +75,142.25 a week: stop Outer run. It lost 75,142.25, 49,800.00 of it with 2 lost freighters. That frees
     46 freighters.
  2. +21,120.00 a week: sell 7,200 more plates at Aurora for 9.10 each. Buy 14,400 ore at Quarry for it. Send
     24 idle haulers. It needs 44,400.00 for goods and fees first, and ends when the bid is filled.
  3. +15,600.00 a week: sell 4,800 more fares at Borealis for 9.25 each. Take 40 freighters from Outer run
     once you stop it. It needs 28,800.00 for goods and fees first, and ends when the bid is filled.
  4. +3,000.00 a week: stop Vega. It lost 3,000.00. That frees 6 haulers.
  Do 1, 2, 3 and 4. Together: +114,862.25 a week. This week would have ended at 150,591.10 instead of
  35,728.85.

DOES IT GROW BY ITSELF?
  Nobody can say yet: this is the first week. 35,728.85 was left over.
  Ships without work hold you back: 26 haulers stand idle while a bid for 7,200 more plates at Aurora waits.
  480,000.00 is the price of Second Foundry, and 120,000.00 of it is saved. The rest takes 11 more weeks like
  this one, if nothing else is bought.
```

## Ask

| You ask | Run | Read |
|---|---|---|
| **What is going on, and what do I do next?** | `gaiap report` | [Report](docs/report.md) |
| Does it grow by itself? What holds it back? | `gaiap wheel` | [Wheel](docs/wheel.md) |
| What does a good take to get, and what does it bring? Do we craft at a loss? | `gaiap value` | [Value](docs/value.md) |
| Where did this credit come from? What became of that ore? | `gaiap flows` | [Flows](docs/flows.md) |
| What do we show to members and lenders? | `gaiap close` | [Statement](docs/statement.md) |
| Do our books agree with what the game publishes? | `gaiap verify` | [Public counters](docs/public-data.md) |
| How do I prove one part and keep the rest private? | `gaiap seal` | [Seal](docs/seal.md) |

Every number names the entries behind it. What nobody knows is shown as unknown and never as zero.

## Try it

You need x86-64-v3 Linux, Python 3.11 with pip, curl, zstd and bubblewrap. [`toolchain/jail.sh`](toolchain/jail.sh) installs bubblewrap on Ubuntu. The first command fetches an [unofficial build of the Rattle compiler](MODEL.md#where-the-compiler-comes-from), which is byte for byte what Anthropic's source gives. Everything runs in a jail without network.

```sh
toolchain/tc build
gaiap() { toolchain/tc run "$@"; }
gaiap book examples/plates/events.ndjson examples/plates/week-2.policy.json > journal.ndjson
gaiap report journal.ndjson examples/plates/week-2.policy.json --brief
```

[Four weeks of plates](examples/plates/README.md) is small enough to follow with a pencil. `toolchain/tc verdict` proves everything and links the checked program in place of the quick one.

## Your own faction

| You have | Do this |
|---|---|
| ecdysis | [`gaiap import`](docs/ecdysis.md) makes events, jobs and prices out of its database |
| Another tool, or notes | Write [events](docs/events.md), one line for each purchase, trip, job, sale and loss, and a [policy](docs/formats.md) with your jobs, prices and limits |
| One ship | The same. [A pilot's page](examples/manager/pilot/report.txt) is short |
| A sheet, and no wish to install anything | Paste it under "Your books" in the pictures |

## Can you rely on it?

| Yes | No |
|---|---|
| The sums hold for every input that fits. That is [proven](MODEL.md), not only tested | That an entry is true. Gaps show only where somebody counts |
| Every example of the standard is run against the program. The same reports are calculated a second time in Python | Prices, plans and advice. They are estimates, stand beside the books and name their source |

[Change it](AGENTS.md) · [Contribute](CONTRIBUTING.md) · [Why the rules are as they are](docs/why.md) · [The engine in Blood](blood)

## License

Copyright © 2026 Eric Fode and GAIAP contributors.

- The standard and documentation are licensed under [CC BY 4.0](LICENSE-CC-BY-4.0). Attribute GAIAP 0.3 to Eric Fode and GAIAP contributors, link to the [source](https://github.com/ericfode/gaiap) and [license](https://creativecommons.org/licenses/by/4.0/) and indicate changes.
- The programs, proofs, schemas, invented examples, tests and build files are licensed under [MIT](LICENSE-MIT).
- Public game data and the [field counts](blood/examples/v1/public-fields.json) derived from it are credited to [SpaceMolt (spacemolt.com)](https://spacemolt.com/data) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
