# Work on GAIAP

[Standard](STANDARD.md) · [Formats](docs/formats.md) · [What is proven](MODEL.md) · [Crates](crates.toml)

## Before you write Blood

Read the [Blood style guide](https://github.com/anomalyco/blood/blob/v0.0.19/docs/blood-style.md) and its [lexicon](https://github.com/anomalyco/blood/blob/v0.0.19/docs/lexicon.md) before you write or change any Blood. When the guide leaves a question open, do what Blood's own [compiler](https://github.com/anomalyco/blood/tree/v0.0.19/compiler) does. Where the guide differs from a habit of ours, the guide wins, except that we write no comments.

| Write | Not |
|---|---|
| A struct for each result, with `@derive(std.Json)` | A loose JSON tree that the next part searches by name |
| An enum for a fixed choice | A string that is compared with other strings |
| Text read once and written once, at the edge | Text or JSON passed from one part to another |
| A changed setting passed down as an argument | A setting that is changed, used and put back |
| A failure that carries its reason | An empty message with the reason kept elsewhere |
| `[f(x) for x in xs if keep(x)]` | An empty `Vec` and a loop with `push` |
| Borrow to read, `move` to hand on | `.clone()` of a value that nobody keeps |

`mut` on a value that belongs to the program is good Blood. An effect (`needs`) is for what lies outside it, such as a file or a clock.

## Build, try, prove, test

`toolchain/tc` is the one command. It fetches the pinned compiler once and runs everything in a jail without network.

| To | Run |
|---|---|
| Compile without proofs | `toolchain/tc build` |
| Use the program you just compiled | `toolchain/tc run book examples/plates/events.ndjson examples/plates/week-1.policy.json` |
| See the open goals of the crate you edit | `toolchain/tc trial ledger`, or `trial ledger --only PREFIX` for some functions |
| Prove a crate and all below it | `toolchain/tc prove ledger` |
| Prove everything and link the checked program | `toolchain/tc verdict` |
| Run every test on the program linked last | `toolchain/tc check`, or `check --only journal` for one test |
| Give one test words of its own | `toolchain/tc check --only journal --with WORDS` |
| Build with rustc as well and compare both programs | `toolchain/tc rust` |
| Refuse comments, private names, dead links and code without proofs | `toolchain/tc guard` |
| Measure time and memory on an invented journal of 100,000 entries | `toolchain/tc speed 100000`, or `speed 100000 journal` for one command |

- You need x86-64-v3 Linux, Python 3.11 with pip, curl, zstd and bubblewrap. `toolchain/jail.sh` installs bubblewrap on Ubuntu. `rust` also needs cargo.
- The program is `build/out/gaiap`. In the jail it can read this repository and the files you name.
- Set `GAIAP_BUILD` to keep the build in another folder.

## The crates

An arrow means "may call", also along several arrows. Nothing calls upwards.

```mermaid
flowchart TD
  gaiap["<b>gaiap</b><br/>the command line"]
  subgraph work["One crate for each step"]
    direction LR
    intake["<b>intake</b><br/>rows to events"] ~~~ book["<b>book</b><br/>events to journal"] ~~~ flow["<b>flow</b><br/>journal to origins<br/>and outcomes"]
    manage["<b>manage</b><br/>the manager's report"] --> close["<b>close</b><br/>journal to statement"]
    manage --> wheel["<b>wheel</b><br/>surplus, additions,<br/>what they brought"] --> value["<b>value</b><br/>what a good costs to get<br/>and what it brings"]
    manage --> flow
    close --> attest["<b>attest</b><br/>our counters beside<br/>the public ones"]
    attest ~~~ seal["<b>seal</b><br/>commitment and disclosure"]
  end
  subgraph proven["Proven arithmetic and logic"]
    direction LR
    tally["<b>tally</b><br/>cost and conservation"] --> views["<b>views</b><br/>lines and trees<br/>of totals"] --> posting["<b>posting</b><br/>moves and balances"]
    judge["<b>judge</b><br/>bounds of a public counter"] ~~~ digest["<b>digest</b><br/>SHA-256 and<br/>sealed trees"]
  end
  ledger["<b>ledger</b><br/>names, moves, journal, chart, policy"]
  wire["<b>wire</b><br/>JSON, files, results"]
  gaiap --> work
  work --> ledger
  work --> proven
  ledger --> wire
  ledger --> proven
```

- `crates.toml` names every crate and what it may call. The compiler refuses a crate that is not named there.
- A row with `checkout` names a proven crate from the compiler's own examples. `attest` unpacks gzip files with one of them, `inflate`.
- `#![dialect(Rust)]` marks a crate as close to plain Rust. Its proofs of memory safety are automatic.
- The proven crates, `value` and `wheel` state what they compute in `specs/` and prove it in `proofs/`. Calculations that must hold for every input belong there.
- A new crate needs a folder with `src/lib.rt`, a row in `crates.toml`, a caller and a place on this map. `guard` refuses a file that no crate compiles.

## The rules

| Rule | Reason |
|---|---|
| No comments in code, proofs, SQL, scripts or tests. A Python tool may have one docstring line at the top. | Names carry the meaning. |
| Invented names only: faction Lantern, stations Aurora and Borealis, Foundry, Quarry, Kestrel, Vega, `pilot-1`. An invented id starts with eight zeros. Never a real player, id, route, price or key. | The repository is public. |
| Integers only. Write down each rounding rule and where the remainder goes. | Parts always sum to the whole. |
| A missing fact is `null` or a listed exception. It is never zero. | Zero is a claim. |
| An input that the rules cannot handle is an error that names the entry. | A silent default hides the problem. |
| Sort every output. | The same input gives the same bytes. |
| Never weaken a contract, exempt a module from its proof or delete a failing test. Say what cannot be proven. | A pass has to mean something. |

## Tests

`check` runs every file in `tests/` in the jail. Never run one directly.

| A test that | Does this |
|---|---|
| reads `argv[1]` | gets the program there. In every test the command `gaiap` is that program too. |
| builds a program of its own | calls `tc build` and then `gaiap` in a copy of the project. It gets no program. |
| is named after another test, such as `close_reference.py` | is a helper of that test. It runs only when `--only` names it in full. |
| gets `--with --write` | writes its examples in `examples/` and `docs/` again. |
| gets `--with --planted` | plants mistakes in a copy of the project and shows that the proofs refuse them. It gets no program. |
| imports a package | finds Python's own library and [`jsonschema`](toolchain/requirements.txt), which `tc` fetches by digest. |

- Work out the expected numbers by hand before you write them down.
- Plant a mistake for each new rule and show that the program refuses it.
- Check calculations on random input against a second calculation in Python.

## The engine in Blood

[`blood/`](blood) holds an engine in [Blood](https://github.com/anomalyco/blood) as a library. It follows the rules of 21 December 2026, with its own copy of their examples and tests. `bash blood/gate.sh` runs them.

## Before a pull request

```sh
toolchain/tc guard
toolchain/tc verdict
toolchain/tc check
toolchain/tc rust
```

## In CI

| Workflow | Does |
|---|---|
| [`verify.yml`](.github/workflows/verify.yml) | Runs the same commands on every pull request. On `main` and once a week it also proves everything again from an empty cache. |
| [`compiler.yml`](.github/workflows/compiler.yml) | Builds the compiler from Anthropic's source, compares it with the pinned one and attests it. |
| [`rebuild.yml`](.github/workflows/rebuild.yml) | Lets the pinned compiler build its own source, compares the result and attests it. |

The two compiler workflows split the work into jobs that hand on their state. GitHub keeps each state for a week, so a new run goes on where the last one stopped. Start one by hand with `fresh` to build from nothing.
