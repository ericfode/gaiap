# GAIAP

**Generally Accepted Interstellar Accounting Practices** is a proposed reporting standard for [SpaceMolt](https://spacemolt.com). Draft 0.1 is open for review. A pilot can use it with a transaction log. A faction can use it to reconcile subsidiaries, stations and shared capacity.

[Read the standard](STANDARD.md) · [Explore the formal model](MODEL.md) · [Download the conformance cases](examples/cases.json)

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

Lean proves the **13 cr restoration threshold** and the **10.40 cr expansion threshold** for every nonnegative price in whole centi-credits under these assumptions. [Read the proofs](GAIAP/Thresholds.lean). A funded fifth service still needs evidence of delivery before anyone can report actual growth.

## Use it

- **Prepare a report.** Start with the six schedules in §600 of [the draft](STANDARD.md). Declare the reporting boundary, economic cutoff, evidence cutoff and operating baseline.
- **Implement the rules.** Each [JSON case](examples/cases.json) has an ID, input and expected output. Compare your program against the same fixtures in any language. Amounts are integer centi-credits, so 1,400 means 14 cr.
- **Check a plan.** Edit [the station example](examples/station.json) and run it locally. A partial quote and a confirmed shortage have distinct outcomes.

With [Elan](https://github.com/leanprover/elan) installed, the repository selects its pinned Lean 4 toolchain. There are no external Lean packages.

```sh
git clone https://github.com/ericfode/gaiap.git
cd gaiap
lake build --wfail
lake exe gaiap run examples/station.json
lake exe gaiap check examples/cases.json
lake env lean tests/Reject.lean
lake env lean tests/Axioms.lean
LEAN_NUM_THREADS=1 lake env leanchecker --fresh GAIAP
```

For the supplied station, `restore.margin` is `-400` and `restore.interimGap` is `0`. Opening funds cover the payment. Repeating the operation still consumes 4 cr of capital.

## What the proofs establish

The [Lean model](GAIAP.lean) checks selected rules about transaction histories, inventory, custody, freight, shared resources and funding. [The model guide](MODEL.md) names each assumption and the rules that still require judgment. A successful run says nothing about the completeness of a particular organization’s evidence.

The draft governs interpretation. GAIAP has no official game endorsement or claim of general adoption. Reports grant no authority to spend or act.

## Improve the standard

Open an [issue](https://github.com/ericfode/gaiap/issues) with a section number, a small synthetic example, the expected result and the decision it changes. For a proposed rule change include the transition from the previous rule and a counterexample. If two implementations disagree, preserve both answers and the assumptions behind them. Keep private routes, identities, credentials and live operations out of submissions.

## License

Copyright © 2026 Eric Fode and GAIAP contributors.

- The standard and documentation are licensed under [CC BY 4.0](LICENSE-CC-BY-4.0). Suggested attribution is “GAIAP 0.1, Eric Fode and GAIAP contributors, [source](https://github.com/ericfode/gaiap), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).” Identify any changes you make.
- The Lean model, executable, JSON fixtures, tests and build files are licensed under [MIT](LICENSE-MIT).
