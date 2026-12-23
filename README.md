# GAIAP

<picture>
<source media="(prefers-color-scheme: dark) and (min-width: 601px)" srcset="docs/img/week-dark.svg">
<source media="(prefers-color-scheme: dark)" srcset="docs/img/week-phone-dark.svg">
<source media="(max-width: 600px)" srcset="docs/img/week-phone.svg">
<img src="docs/img/week.svg" width="908" alt="One week of an invented faction. The wallet shows one number, plus 34,510 credits. It breaks up into 312 ships, sorted by job, one bar for what each ship earned or lost. Closing Outer run and Vega and moving 64 ships projects plus 149,372 credits for next week with the same ships.">
</picture>

**See what every job in your faction earns, then push where it pays.** The picture shows one week of Lantern, an invented faction with 312 ships.

[Download this repository](https://github.com/ericfode/gaiap/archive/refs/heads/main.zip) and open `docs/index.html` in a browser. Every bar opens the job behind it, five orders say what to do next, and you can paste a week of your own.

**Generally Accepted Interstellar Accounting Practices** is a proposed reporting standard for [SpaceMolt](https://spacemolt.com). Draft 0.2 is open for review. A pilot can use it with a transaction log. A faction can use it to reconcile subsidiaries, stations and shared capacity.

[Read the standard](STANDARD.md) · [Run the Rattle model](MODEL.md) · [Exchange a ledger](docs/ledger.md) · [Check public evidence](docs/public-evidence.md) · [Review shares and debt](docs/capital.md)

## Run a faction

[Follow a complete outpost initiative](docs/faction.md) from its budget through two orders, 49 economic events, the trial balance and the next period. The haul order leaves an unpaid stipend. The build order commissions a mill using its own materials. One shared bill reaches both orders, with every cent accounted for once.

| At close | What the books say |
|---|---|
| Delivery | 10 of 15 bundles accepted. Five remain. |
| Initiative | 232.06 cr charged to its budget and 72 cr still committed. |
| Faction | 42.49 cr earned and 26.44 cr from operating cash flows. |
| Collections and payments | 20 cr overdue from a customer, 18 cr overdue to a supplier. |
| Liquidity | 976.44 cr in the treasury. Protecting all booked liabilities and uncovered purchase commitments leaves 739.44 cr before future replenishment. |

[Operating file](examples/faction/initiative.json) · [Work and budgets](docs/projects.md) · [Contracts](docs/contracts.md) · [Stores and production](docs/stores.md) · [Fleet assets](docs/fleet.md) · [Assignments](docs/assignments.md) · [Ecdysis attribution](docs/ecdysis-work.md)

## Can we replace what we consume and still grow?

A station takes in **52 cr** and uses four units of water that cost **40 cr**. It earned **12 cr**. Tomorrow’s delivered water price determines what those earnings can sustain.

| Delivered price | Restore four | Margin after four | Can receipts buy a fifth? |
|---:|---:|---:|---|
| 14.00 cr | 56 cr | −4 cr | No. Restoration uses opening cash. |
| 13.00 cr | 52 cr | 0 cr | No. The station breaks even on replacement. |
| 12.00 cr | 48 cr | +4 cr | No. The fifth costs 12 cr. |
| 10.40 cr | 41.60 cr | +10.40 cr | Yes. The fifth uses the remaining margin. |
| 10.00 cr | 40 cr | +12 cr | Yes. The station retains 2 cr. |

The example assumes five units can arrive in time, five service slots have customers, and all prices include delivery. If the only supplier has three units, the station is one short at any price. If coverage is incomplete, the answer may be unknown.

The [AnTT proofs](crates/witness/specs/Lib.antt) establish the **13 cr restoration threshold** and **10.40 cr expansion threshold** for all nonnegative whole centi-credit prices under these assumptions. Delivery still needs independent evidence.

## What would an investor learn?

In the [issuer example](docs/capital.md) the station finances itself with shares and debt. It earns 9.50 cr after interest. It can buy water at 10 cr, but 20 cr of principal and 1.50 cr of interest are past due. After paying both and restoring stock, the next cycle **uses 9.50 cr of capital**. Leaving the debt out would make the operation look ready to grow.

The reference checks issued and retired units, holder transfers, dividends, interest, partial repayments and arrears against a double-entry journal. The public summary contains no holder IDs. A share resale adds no issuer revenue. The [sample filing](examples/market/report.json) and [register](examples/market/terms.json) are fictional, and the software cannot authorize trades.

## Try the reference

Run these from the repository root on x86-64 Linux. The first command fetches an unofficial build of the Rattle compiler. It is byte for byte [what Anthropic's source gives](MODEL.md#where-the-compiler-comes-from). Read the [build instructions and trust assumptions](MODEL.md#reproduce-a-checked-executable) before you run it.

```sh
toolchain/tc build
gaiap() { toolchain/tc run "$@"; }
gaiap faction examples/faction/initiative.json
gaiap run examples/station.json
gaiap check examples/cases.json
gaiap validate examples/ecdysis/export.ndjson
gaiap capital examples/market/terms.json examples/market/issuer.ndjson
gaiap filing examples/market/report.json examples/market/terms.json examples/market/issuer.ndjson
toolchain/tc check
```

`build` checks no proof. `toolchain/tc verdict` proves everything and links the checked program in its place.

| Goal | Start here |
|---|---|
| Prepare or review accounts | [Standard](STANDARD.md), [books](docs/books.md), [recognition schedules](docs/activities.md), [funding](docs/funding.md), [reporting](docs/reporting.md) |
| Export an existing journal | [Ledger 1](docs/ledger.md), [JSON Schema](schema/ledger-v1.schema.json), [Ecdysis PostgreSQL adapter](docs/ecdysis.md) |
| Check an issuer | [Capital 1](docs/capital.md), [terms schema](schema/capital-v1.schema.json), [aggregate example](examples/market/public.json) |
| Reproduce the evidence | [Public feed, counterexamples and proof map](docs/public-evidence.md), [pinned aggregate counts](examples/v1/public-fields.json) |
| Implement independently | [Reference and proof scope](MODEL.md), [original fixtures](examples/cases.json), [extended fixtures](examples/v1), [integration tests](tests/conformance.py) |
| Change the reference | [Commands, crates and rules](AGENTS.md), [how to contribute](CONTRIBUTING.md) |

A historical fill can establish its reported gross. The same sale can yield an 18 cr profit or a 2 cr loss depending on private cost. No amount of multiplication can recover a missing purchase receipt. The [public-data checks](docs/public-evidence.md) found zero arithmetic discrepancies across 945,701 archived fills. The December snapshot reported zero in every one of 307 faction treasury fields. Cash available to any given issuer remains unknown.

## Status and review

This is a community proposal. The draft governs interpretation. Passing a case demonstrates a specific computation. Independent adoption, truthful inputs and verified ownership each need their own evidence. Rattle is a research preview. The implementation is for offline review. The [earlier draft](https://github.com/ericfode/gaiap/tree/draft-0.1) remains available for comparison.

Open an [issue](https://github.com/ericfode/gaiap/issues) with a section, a small synthetic case, the expected result and the decision it changes. Preserve both sets of assumptions when results differ. Keep real counterparties, routes and credentials private.

## License

Copyright © 2026 Eric Fode and GAIAP contributors.

- The standard and documentation are licensed under [CC BY 4.0](LICENSE-CC-BY-4.0). Attribute GAIAP 0.2 to Eric Fode and GAIAP contributors, link to the [source](https://github.com/ericfode/gaiap) and [license](https://creativecommons.org/licenses/by/4.0/) and indicate changes.
- The Rattle model, AnTT proofs, schemas, synthetic fixtures, adapter, tests and build files are licensed under [MIT](LICENSE-MIT).
- Public game data and the derived field counts are credited to [SpaceMolt (spacemolt.com)](https://spacemolt.com/data) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [evidence guide](docs/public-evidence.md) describes the aggregation and links to the original data.
