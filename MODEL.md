# Executable standard and proof boundary

[Standard](STANDARD.md) · [Rattle source](crates/gaiap/src/main.rt) · [Verified functions](crates/witness/src/lib.rt) · [AnTT propositions](crates/witness/specs/Lib.antt) · [Conformance driver](tests/conformance.py)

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

Each of the six total functions in the [`witness` crate](crates/witness/src/lib.rt) has a checked input/output contract. The main program calls these functions. The first two columns of a fill are whole units and whole credits, as declared in the archive profile.

| Function | Statement checked for all inputs of the declared type |
|---|---|
| `allocated` | The smaller of remaining depth and demand. Neither limit is exceeded. |
| `count_matches` | True exactly when the observed and reported counts agree. |
| `increase` | Reconstructs the final counter when nondecreasing. Returns zero on a decline. The wrapper exposes a decline as a signed change with unknown continuous increase. |
| `gross` | Exact product of two unsigned 64-bit inputs in 128 bits. |
| `released` | Weighted average basis released as floor of (floor(stock / 2) + quantity × basis) / stock. Zero stock returns zero. The caller rejects invalid releases. |
| `funded` | True exactly when receipts cover other commitments plus restoration, including sums beyond 64 bits. |

The [34 AnTT statements](crates/witness/specs/Lib.antt) additionally prove relations over mathematical natural numbers. Gains and losses are separate sides of a signed equation.

- **Public observability.** Equal observations have equal deterministic outputs. Gross and counter change are unique given their defining equations. Two continuous changes telescope. A nonnegative omitted amount leaves the observed sum as a lower bound. Identical public inputs with different private costs, commitments or scalar claims contradict a universal estimator. See [projections and counterexamples](docs/public-evidence.md).
- **Books and transfers.** Equal extensions preserve balance. Acquisition swaps resources at cost. Identification preserves cash. Clearing cannot exceed a residual. Turnover conserves total holdings. Equal principal inflow and debt leave the residual unchanged. The freight identity relates cost, margin and transfer price.
- **Funding.** The reconciliation connects recognized income and replacement. A cash shortfall defines the minimum bridge at a binding prefix. Allocations respect shared capacity. An affordable expansion covers its baseline. Both implications for the 13 cr and 10.40 cr thresholds hold for all whole centi-credit prices under the example's assumptions.
- **Investor claims.** Proportional entitlements add over two holdings. Partial settlement cannot exceed declared claims. Retirement reconciles the remaining holding to cumulative issues and retirements.
- **Initiatives.** A two-order partition conserves the faction total. Adding the same positive child total again overstates it. Invoice recognition converts commitments without a second charge. Wallet custody, job completion and escrow returns conserve the relevant amount.

These are conditional lemmas. For example, the bridge lemma assumes a specified binding prefix. The cash forecast loop and its selection of that prefix are tested. The public proof assumes the stated observation model. It cannot certify an archive's completeness, a hidden contract's existence or the provenance of supplied bytes.

The rest of the executable uses Rattle's default program proofs and runtime checks. There is no end-to-end functional proof that arbitrary JSON maps to correct financial statements. Input parsing, chart mappings, dates, control decisions and the complete state machines do not have that stronger specification. The archived draft's proof statements are not all carried over verbatim. Conformance and theorems answer different questions.

## Reproduce a checked executable

Use a disposable x86-64-v3 Linux environment that has Python 3.11 with pip, Bash, curl, GNU tar, zstd and bubblewrap. [`toolchain/jail.sh`](toolchain/jail.sh) installs bubblewrap on Ubuntu.

```sh
toolchain/tc --fresh prove std
toolchain/tc verdict
toolchain/tc check
toolchain/tc run run examples/station.json
```

| Command | What it does |
|---|---|
| `--fresh prove std` | Fetches the compiler and proves the standard library that we use. `--fresh` refuses a cache that already holds a result. |
| `verdict` | Proves every crate and links `build/out/gaiap` with a theorem about the whole program. The digest that it prints is the same from any folder. |
| `check` | Runs every test on that program. |
| `run` | Runs that program. It can read this repository and the files that you name. |

The [driver](toolchain/build.py) computes the logic manifests and verifies the inputs of the pinned call model. It checks the logic, interfaces, contracts, theorems and types of each crate.

### Where the compiler comes from

```mermaid
flowchart LR
  source["Anthropic's source<br/>revision 3237c1496"]
  source --> other["Unofficial build<br/>by someone else"] -- "fetch.sh checks<br/>both digests" --> pinned["The compiler<br/>that we use"]
  source --> ours["Our builds on<br/>GitHub's runners"] -- "rebuild.yml and compiler.yml<br/>compare the bytes" --> pinned
  pinned --> jail["Jail without network,<br/>keys or your files"] --> program["The checked program"]
```

| Question | Answer |
|---|---|
| What do we run? | [`toolchain/fetch.sh`](toolchain/fetch.sh) retrieves an [unofficial build](https://github.com/Decryptu/rattle-prebuilt/releases/tag/build-3237c1496) of [Rattle revision 3237c1496](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56). It checks the digest of the archive before it unpacks it, and the digest of the compiler afterwards. |
| Does it belong to that source? | Yes. [`rebuild.yml`](.github/workflows/rebuild.yml) lets it build Anthropic's source on GitHub's runners. The result is the same compiler, byte for byte. [GitHub attests](https://github.com/ericfode/gaiap/attestations/84864954) that this run made the file with this digest. |
| How do I check the file that I fetched? | `gh attestation verify build/compiler/rattle/rattle/build/rattle --repo ericfode/gaiap` |
| Could it hide a change that it passes on to itself? | No. [`compiler.yml`](.github/workflows/compiler.yml) builds it without any earlier Rattle compiler: cargo builds the proof assistant AnTT, and AnTT makes the first stage. The [result](https://github.com/ericfode/gaiap/actions/runs/50909232320) is the same file, byte for byte, and [attested](https://github.com/ericfode/gaiap/attestations/84887900) as well. |

These builds tie the bytes to Anthropic's source. Review what [stays trusted](#trusted-base) before you run the compiler.

### Checks from outside the compiler

| Check | Command |
|---|---|
| rustc builds the same source. Both programs must answer every test alike. | `toolchain/tc rust` |
| No comments, private names, dead links or code without a proof | `toolchain/tc guard` |
| The examples fit their JSON Schemas | `toolchain/tc check` |
| The exports run in PostgreSQL | [PostgreSQL projection](docs/ecdysis.md) |

### Trusted base

Read Rattle's [threat model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md). This research preview depends on the compiler and its bootstrap, AnTT, lowering, contracts and definitions, build machinery, Linux and machine models. The driver uses upstream runtime slicing and the upstream unproved-module declarations in core, alloc and std. No GAIAP module is exempted. The runtime verdict checks the reachable slice. There is no global assertion of panic freedom, total CLI execution or immunity to resource exhaustion. Keep this offline and review inputs. Do not deploy it as a service handling untrusted submissions.
