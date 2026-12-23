# What is proven, and for whom it matters

The rules for arithmetic are written twice: in [Blood](https://github.com/anomalyco/blood), in which the program runs, and in [Rattle](https://github.com/anthropics/rattle), in which they are proven. A proof holds for every input that fits the types and says that the rule is right. That the Blood program follows the rule is tested, not proven.

```mermaid
flowchart LR
  A["The rule<br/>in Rattle"] -- "AnTT checks<br/>the proof" --> P["holds for<br/>every input"]
  A -- compiled --> C{{"The same questions,<br/>random and extreme"}}
  B["The rule<br/>in Blood"] -- compiled --> C
  N["Python's<br/>integers"] --> C
  C -- "all three agree" --> G["The program<br/>may be used"]
```

| Crate | Proven | Matters to |
|---|---|---|
| `tally`, `posting`, `views` | Shares of an amount add up to it. A shelf gives back all of its cost, the last hundredth with its last unit. One bid, ship or batch never serves more than it holds. What leaves one account arrives in another. No cost counts twice when jobs are added up. [All of it](docs/proofs/tally.md) | Everybody who reads a total |
| `value` | Each price that takes `gets` or `full` is reached by its own chain, and no known offer or way is cheaper | The manager who acts on a lever |
| `wheel` | Left over, outside money and what does not repeat equal what was put in, paid out and kept. More than the turn before is exactly its three parts. Each turn has one verdict, and `turns` only if every condition holds | The manager who buys the next ship |
| `digest` | A sealed journal cannot be changed unseen, unless somebody finds two texts with the same SHA-256 | Members and lenders who hold a seal |

| Not proven | What stands in for it |
|---|---|
| That the Blood program calculates as the proven rules do | [`tests/proofs/arithmetic.py`](tests/proofs/arithmetic.py) asks both programs the same questions. A sum that does not fit stops the program instead of giving a wrong number |
| What a public counter can have risen by between two files | [`tests/attest.py`](tests/attest.py) compares it with random weeks of known deals |
| That an entry is true, or that none is missing | Receipts, counts and the gaps (805) |
| That the program reads a file as you meant it | It refuses what it does not know, and names the line |
| That a report says what the standard says | [`tests/worked.py`](tests/worked.py) runs every example of the standard. Other tests calculate the same reports a second time in Python |

## Check it yourself

| Command | Does |
|---|---|
| `bash blood/gate.sh` | Builds the program and runs every test on it. Needs x86-64 Linux, Python 3.11 and [these packages](tests/requirements.txt) |
| `toolchain/tc --fresh prove std` | Fetches the Rattle compiler and proves its standard library from nothing |
| `toolchain/tc verdict` | Proves every crate and links the proven program |
| `toolchain/tc check` | Runs the tests of the arithmetic on that program |
| `toolchain/tc guard` | Refuses comments, private names, dead links and unproven crates |

`toolchain/tc` needs x86-64-v3 Linux, Python 3.11, Bash, curl, GNU tar, zstd and bubblewrap. [`toolchain/jail.sh`](toolchain/jail.sh) installs bubblewrap on Ubuntu.

### Where the compilers come from

Blood 0.0.19 comes from [its own releases](https://github.com/anomalyco/blood/releases/tag/v0.0.19). [`compiler.sh`](blood/compiler.sh) checks its digest. Rattle has no release:

| Question | Answer |
|---|---|
| What do we run? | An [unofficial build](https://github.com/Decryptu/rattle-prebuilt/releases/tag/build-3237c1496) of [Rattle, revision 3237c1496](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56). [`fetch.sh`](toolchain/fetch.sh) checks its digest |
| Does it belong to that source? | Yes. [`rebuild.yml`](.github/workflows/rebuild.yml) lets it build Anthropic's source and gets the same file, byte for byte, [attested by GitHub](https://github.com/ericfode/gaiap/attestations/84864954) |
| Could it hide a change that it passes on to itself? | No. [`compiler.yml`](.github/workflows/compiler.yml) builds it [without any earlier Rattle compiler](https://github.com/ericfode/gaiap/actions/runs/50909232320) and gets the [same file](https://github.com/ericfode/gaiap/attestations/84887900) |

### Trusted base

| For | You still trust |
|---|---|
| A report | The Blood compiler, which is young, the tests above, and your machine |
| A proof | The Rattle compiler and its [threat model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md), AnTT, and the contracts as they are written |

Run the program offline, not as a service for strangers.
