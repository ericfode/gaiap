# Work on GAIAP

[Standard](STANDARD.md) · [Formats](docs/formats.md) · [What is proven](MODEL.md) · [The program](blood/pkg/gaiap) · [The proofs](crates)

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

## Build, try and test the program

The program is written in Blood. `blood/compiler.sh` fetches the pinned compiler once, checks its digest and prints its folder.

```sh
export PATH="$(bash blood/compiler.sh):$PATH"
cd blood
```

| To | Run in `blood/` |
|---|---|
| Find every error at once | `blood check --all-errors` |
| Build the program | `blood build gaiap_main.main -o ../build/gaiap` |
| Run the tests inside the program | `blood test` |
| Hear what Blood's own style checker says | `blood lint` |
| Run one test from outside | `python3 -B ../tests/journal.py ../build/gaiap` |
| Run everything that a pull request needs | `bash gate.sh` |
| Measure time and memory on an invented journal of 100,000 entries | `python3 ../tests/speed.py ../build/gaiap FOLDER 100000`, or `100000 journal` for one command |

You need Linux on x86-64 or [Blood](https://github.com/anomalyco/blood) 0.0.19 of your own, and Python 3.11.

## The parts of the program

An arrow means "calls". Every part may call `ledger`, `policy`, `tally` and `wire`.

```mermaid
flowchart TD
  main["<b>gaiap_main</b><br/>the command line"]
  subgraph work["One part for each step"]
    direction LR
    intake["<b>intake</b><br/>rows to events"] --> book["<b>book</b><br/>events to journal"]
    manage["<b>manage</b><br/>the manager's report"] --> close["<b>close</b><br/>journal to statement"] --> attest["<b>attest</b><br/>our counters beside<br/>the public ones"]
    manage --> flow["<b>flow</b><br/>journal to origins<br/>and outcomes"]
    manage --> turns["<b>wheel</b><br/>surplus, additions,<br/>what they brought"] --> worth["<b>value</b><br/>what a good costs to get<br/>and what it brings"]
    seal["<b>seal</b><br/>commitment and disclosure"]
  end
  subgraph ground["What all of them share"]
    direction LR
    ledger["<b>ledger</b><br/>journal, accounts, chart"] ~~~ policy["<b>policy</b><br/>jobs, prices, limits"] ~~~ sums["<b>tally</b><br/>shares, pools, queues"] ~~~ forms["<b>wire</b><br/>derives that read<br/>and write JSON"]
  end
  main --> work --> ground
  main --> calls["<b>calls</b><br/>the arithmetic alone, for tests"] --> ground
```

- A folder in [`blood/pkg/gaiap`](blood/pkg/gaiap) is a namespace: `flow/` is `gaiap.flow`. A public name stands once in it, whatever the file.
- Each result is a struct. `@derive(gaiap.wire.Write)` prints it and `gaiap.wire.Read` reads it. Files are opened in `gaiap_main` and nowhere else.

## The proofs

[`crates/`](crates) holds the same arithmetic once more in [Rattle](https://github.com/anthropics/rattle), with proofs that hold for every input. [`tests/proofs/arithmetic.py`](tests/proofs/arithmetic.py) holds both programs against Python's integers. [What is proven](MODEL.md) says what that covers.

```mermaid
flowchart LR
  proven["<b>proven</b><br/>one command for tests"] --> value["<b>value</b><br/>check of a price"] & wheel["<b>wheel</b><br/>laws of a turn"] & digest["<b>digest</b><br/>SHA-256 and<br/>sealed trees"] & wire["<b>wire</b><br/>JSON"]
  value & wheel --> tally["<b>tally</b><br/>cost and conservation"] --> views["<b>views</b><br/>lines and trees<br/>of totals"] --> posting["<b>posting</b><br/>moves and balances"]
```

`toolchain/tc` fetches the pinned compiler once and runs everything in a jail without network.

| To | Run |
|---|---|
| Prove everything and link the proven program | `toolchain/tc verdict` |
| Run the tests in `tests/proofs/` on it | `toolchain/tc check` |
| See the open goals of the crate you edit | `toolchain/tc trial tally`, or `trial tally --only PREFIX` for some functions |
| Prove a crate and all below it | `toolchain/tc prove tally` |
| Compile without proofs | `toolchain/tc build` |
| Plant mistakes and see that the proofs refuse them | `toolchain/tc check --only arithmetic --with --planted tc` |
| Refuse comments, private names, dead links and code without proofs, in the whole repository | `toolchain/tc guard` |

- You need x86-64-v3 Linux, Python 3.11, curl, zstd and bubblewrap. `toolchain/jail.sh` installs bubblewrap on Ubuntu.
- `crates.toml` names every crate and what it may call. Each crate states what it computes in `specs/` and proves it in `proofs/`.
- When you change arithmetic in the program, change it here too. If a part has no proof, say so in [MODEL.md](MODEL.md).
- Set `GAIAP_BUILD` to keep the build in another folder.

## The rules

| Rule | Reason |
|---|---|
| No comments in code, proofs, SQL, scripts or tests. A Python tool may have one docstring line at the top. | Names carry the meaning. |
| Invented names only: faction Lantern, stations Aurora and Borealis, Foundry, Quarry, Kestrel, Vega, `pilot-1`. An invented id starts with eight zeros. Never a real player, id, route, price or key. | The repository is public. |
| Integers only. Write down each rounding rule and where the remainder goes. | Parts always sum to the whole. |
| A missing fact is `null` or a listed exception. It is never zero. | Zero is a claim. |
| An input that the rules cannot handle is an error that names the entry. | A silent default hides the problem. |
| Sort every output. | The same input gives the same bytes. |
| A change in what an event moves, or in what `gaiap book --saved` writes, takes the next number of `gaiap-saved`. | Books saved under the old rule must be refused and not carried on. |
| Never weaken a contract, exempt a module from its proof or delete a failing test. Say what cannot be proven. | A pass has to mean something. |

## Tests

`blood/gate.sh` runs the tests in `tests/` on the program it built. `toolchain/tc check` runs those in `tests/proofs/`.

| A test that | Does this |
|---|---|
| reads `argv[1]` | gets the program there. The command `gaiap` is that program too. |
| is named after another test, such as `close_reference.py` | is a helper of that test |
| gets `--write` | writes its examples in `examples/` and `docs/` again |
| imports a package | finds Python's own library and [`jsonschema`](tests/requirements.txt), pinned by digest |

- Work out the expected numbers by hand before you write them down.
- Plant a mistake for each new rule and show that the program refuses it.
- Check calculations on random input against a second calculation in Python.

## Before a pull request

```sh
toolchain/tc guard
bash blood/gate.sh
```

After a change in `crates/` also `toolchain/tc verdict` and `toolchain/tc check`.

## In CI

| Workflow | Does |
|---|---|
| [`verify.yml`](.github/workflows/verify.yml) | Runs the guard, the gate and the proofs on every pull request. On `main` and once a week it also proves everything again from an empty cache. |
| [`compiler.yml`](.github/workflows/compiler.yml) | Builds the Rattle compiler from Anthropic's source, compares it with the pinned one and attests it. |
| [`rebuild.yml`](.github/workflows/rebuild.yml) | Lets the pinned compiler build its own source, compares the result and attests it. |

The two compiler workflows split the work into jobs that hand on their state. GitHub keeps each state for a week, so a new run goes on where the last one stopped. Start one by hand with `fresh` to build from nothing.
