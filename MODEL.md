# Executable standard and proof boundary

[Standard](STANDARD.md) · [Rattle source](src/main.rt) · [Verified functions](kernel/src/lib.rt) · [AnTT propositions](kernel/specs/Lib.antt) · [Conformance driver](tests/conformance.py)

There is one accounting implementation. Rattle executes the calculations. AnTT is Rattle's proof language. Python drives the toolchain, reads public data and checks outputs. SQL maps existing postings to the exchange format. Neither adapter decides what the issuer earned.

## What runs

Each row gives a way to exercise the topic. A report can contain estimates or professional judgments. The program accepts those inputs, checks their consequences and carries disclosed gaps through to the result. A balance sheet cannot discover assets the issuer has omitted.

| Draft | Entry points | What to supply or review |
|---|---|---|
| 100–105 | [Books](docs/books.md), [report](docs/reporting.md), `funds` | Control, beneficiary and power evidence, opening balances, elimination residuals, source of funds, units and reporting boundary |
| 201–204 | `journal`, `suspense`, `exchange`, [validate](docs/ledger.md) | Evidence identities, two cutoffs, recognition, actual observation clocks, missing receipts and accountable parties |
| 300 | `ledger`, `orderBook`, `freight`, `handoff`, `endAssignment`, `jobLedger` | Economic events, custody, performance, cost pools, escrow and open obligations |
| 300 | [Activity schedules](docs/activities.md) for `bundle`, `production`, `stockReview`, `asset`, `coverage`, `credit`, `tax`, `funds`, `access` | Contract rights, allocation weights, useful life, loss evidence, recoverability and tax assumptions |
| 400–402 | [Valuation and bids](docs/funding.md) | Comparable counts, prices, eligible external depth, discounts and uses shared across sites |
| 501–505 | `plan`, `station`, `continuity` | Dated baseline, resource limits, stock, recurring operations, replacement, cash floors and expansion. A candidate plan establishes feasibility under its inputs. Optimality requires bounds on alternatives. |
| 600 | [Six schedules](docs/reporting.md), `report` | Opening positions, period movements, closing position, replacement, earnings bridge, notes, scope and comparatives |
| 700 | `disclosure` for merchant, producer, carrier, venture, lender, insurer, defense or operator | Evidence specific to the activity. Defense counts need dated operational evidence. Present readiness cannot be read from historical battle totals. |
| 801–804 | `report`, `compareReports` | Exceptions, materiality, rule transitions and comparison between claimed implementations. Reviewers decide independence, policy and adoption. |
| 901–904 | [Capital register and filing](docs/capital.md), [witnesses](docs/public-evidence.md) | Issuance terms, record dates, holder movements, settlement and public observations. A first filing uses a restricted chart from inception. |
| 1001–1008 | [Faction close](docs/faction.md), `faction`, `post`, `dimensions`, `allocate` | Initiative, project and order revisions, balanced journals, budgets, open claims, fleet, jobs, operator costs, delivery and counts |

[Original cases](examples/cases.json) preserve all 26 previous examples. [Additional cases](examples/v1) cover recognition, books, dated plans, reporting and public observation. `gaiap check` evaluates an array of `{id,input,expected}` or `{id,input,reject:true}` records. Copy one `input` object to its own file for `gaiap run`. The ledger, register and filing also have [integration cases](tests/conformance.py), including balanced but misleading entries. `public-fields.json` is a data manifest.

The [operating tests](tests/operations.py) exercise the full initiative, independent subledgers, ten period partitions, authority changes, missing counts, adverse inputs and a round trip into a privately attributed journal. The public operating example is synthetic. Keep real work attribution private.

## What has a functional proof

Each of the six total functions in the [kernel](kernel/src/lib.rt) has a checked input/output contract. The main program calls these functions. The first two columns of a fill are whole units and whole credits, as declared in the archive profile.

| Function | Statement checked for all inputs of the declared type |
|---|---|
| `allocated` | The smaller of remaining depth and demand. Neither limit is exceeded. |
| `count_matches` | True exactly when the observed and reported counts agree. |
| `increase` | Reconstructs the final counter when nondecreasing. Returns zero on a decline. The wrapper exposes a decline as a signed change with unknown continuous increase. |
| `gross` | Exact product of two unsigned 64-bit inputs in 128 bits. |
| `released` | Weighted average basis released as floor of (floor(stock / 2) + quantity × basis) / stock. Zero stock returns zero. The caller rejects invalid releases. |
| `funded` | True exactly when receipts cover other commitments plus restoration, including sums beyond 64 bits. |

The [34 AnTT statements](kernel/specs/Lib.antt) additionally prove relations over mathematical natural numbers. Gains and losses are separate sides of a signed equation.

- **Public observability.** Equal observations have equal deterministic outputs. Gross and counter change are unique given their defining equations. Two continuous changes telescope. A nonnegative omitted amount leaves the observed sum as a lower bound. Identical public inputs with different private costs, commitments or scalar claims contradict a universal estimator. See [projections and counterexamples](docs/public-evidence.md).
- **Books and transfers.** Equal extensions preserve balance. Acquisition swaps resources at cost. Identification preserves cash. Clearing cannot exceed a residual. Turnover conserves total holdings. Equal principal inflow and debt leave the residual unchanged. The freight identity relates cost, margin and transfer price.
- **Funding.** The reconciliation connects recognized income and replacement. A cash shortfall defines the minimum bridge at a binding prefix. Allocations respect shared capacity. An affordable expansion covers its baseline. Both implications for the 13 cr and 10.40 cr thresholds hold for all whole centi-credit prices under the example's assumptions.
- **Investor claims.** Proportional entitlements add over two holdings. Partial settlement cannot exceed declared claims. Retirement reconciles the remaining holding to cumulative issues and retirements.
- **Initiatives.** A two-order partition conserves the faction total. Adding the same positive child total again overstates it. Invoice recognition converts commitments without a second charge. Wallet custody, job completion and escrow returns conserve the relevant amount.

These are conditional lemmas. For example, the bridge lemma assumes a specified binding prefix. The cash forecast loop and its selection of that prefix are tested. The public proof assumes the stated observation model. It cannot certify an archive's completeness, a hidden contract's existence or the provenance of supplied bytes.

The rest of the executable uses Rattle's default program proofs and runtime checks. There is no end-to-end functional proof that arbitrary JSON maps to correct financial statements. Input parsing, chart mappings, dates, control decisions and the complete state machines do not have that stronger specification. The archived draft's proof statements are not all carried over verbatim. Conformance and theorems answer different questions.

## Reproduce a checked executable

Use a disposable x86-64-v3 Linux environment with Python 3.11+, Bash, curl, GNU tar, zstd, sha256sum and sufficient memory and temporary storage. The build reads [Rattle revision 3237c1496](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56). The convenience script retrieves an [unofficial bootstrapped distribution](https://github.com/Decryptu/rattle-prebuilt/releases/tag/build-3237c1496). It checks the archive digest before extraction and the compiler digest afterwards. Review this trust decision before running it. A matching hash pins bytes. It provides no assurance of authorship.

```sh
work=$(mktemp -d)
bash toolchain/fetch.sh "$work/compiler"
python3 toolchain/verify.py "$work/compiler/rattle" --cache "$work/checked" --threads 4
python3 tests/conformance.py "$work/checked/gaiap"
python3 tests/operations.py "$work/checked/gaiap"
export PATH="$work/checked:$PATH"
gaiap run examples/station.json
```

Use a fresh empty output directory per build. Add `--kernel-only` with a different directory to check the general logic, core and accounting kernel without a CLI. The [driver](toolchain/verify.py) computes logic manifests, verifies the pinned call model inputs, checks the logic and builds interfaces, contracts, theorems and typing artifacts. The final Linux `verdict` produces the executable. CI also runs the [PostgreSQL projection](docs/ecdysis.md). For optional independent wire checks use `uv run --no-project --with jsonschema==4.25.1 python tests/schema.py`.

### Trusted base

Read Rattle's [threat model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md). This research preview depends on the compiler and its bootstrap, AnTT, lowering, contracts and definitions, build machinery, Linux and machine models. The driver uses upstream runtime slicing and the upstream unproved-module declarations in core, alloc and std. No GAIAP module is exempted. The runtime verdict checks the reachable slice. There is no global assertion of panic freedom, total CLI execution or immunity to resource exhaustion. Keep this offline and review inputs. Do not deploy it as a service handling untrusted submissions.
