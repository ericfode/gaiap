# What is proven, and for whom it matters

A proof here holds for every input that fits the types, not for a sample. The proofs are checked by AnTT, the proof language of Rattle, each time the program is built with `toolchain/tc verdict`.

| Crate | Proven | Matters to |
|---|---|---|
| `tally`, `posting`, `views` | Shares of an amount add up to it. A shelf gives back all of its cost, the last hundredth with its last unit. One bid, ship or batch never serves more than it holds. What leaves one account arrives in another. No cost counts twice when jobs are added up. [All of it](docs/proofs/tally.md) | Everybody who reads a total |
| `value` | Each price that takes `gets` or `full` is reached by its own chain, and no known offer or way is cheaper | The manager who acts on a lever |
| `wheel` | Left over, outside money and what does not repeat equal what was put in, paid out and kept. More than the turn before is exactly its three parts. Each turn has one verdict, and `turns` only if every condition holds | The manager who buys the next ship |
| `judge` | The least and the most that a public counter can have risen between two files, whatever happened at their edges. Only a number outside of that `differs` | Outsiders, and the manager who checks the books against public counters |
| `digest` | A sealed journal cannot be changed unseen, unless somebody finds two texts with the same SHA-256 | Members and lenders who hold a seal |
| All others | No reading outside of memory. A sum that does not fit stops the program instead of giving a wrong number | Whoever runs it |

| Not proven | What stands in for it |
|---|---|
| That an entry is true, or that none is missing | Receipts, counts and the gaps (805) |
| That the program reads a file as you meant it | It refuses what it does not know, and names the line |
| That a report says what the standard says | [`tests/worked.py`](tests/worked.py) runs every example of the standard. Other tests calculate the same reports a second time in Python |

## Reproduce a checked executable

You need x86-64-v3 Linux with Python 3.11 and pip, Bash, curl, GNU tar, zstd and bubblewrap. [`toolchain/jail.sh`](toolchain/jail.sh) installs bubblewrap on Ubuntu.

| Command | Does |
|---|---|
| `toolchain/tc --fresh prove std` | Fetches the compiler and proves the standard library, without any earlier result |
| `toolchain/tc verdict` | Proves every crate and links the program |
| `toolchain/tc check` | Runs every test on that program |
| `toolchain/tc rust` | Builds the same source with rustc. Both programs must answer alike |
| `toolchain/tc guard` | Refuses comments, private names, dead links and code without a proof |

### Where the compiler comes from

| Question | Answer |
|---|---|
| What do we run? | An [unofficial build](https://github.com/Decryptu/rattle-prebuilt/releases/tag/build-3237c1496) of [Rattle, revision 3237c1496](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56). [`fetch.sh`](toolchain/fetch.sh) checks its digest |
| Does it belong to that source? | Yes. [`rebuild.yml`](.github/workflows/rebuild.yml) lets it build Anthropic's source and gets the same file, byte for byte, [attested by GitHub](https://github.com/ericfode/gaiap/attestations/84864954) |
| Could it hide a change that it passes on to itself? | No. [`compiler.yml`](.github/workflows/compiler.yml) builds it [without any earlier Rattle compiler](https://github.com/ericfode/gaiap/actions/runs/50909232320) and gets the [same file](https://github.com/ericfode/gaiap/attestations/84887900) |

### Trusted base

You still trust the compiler and its [threat model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md), AnTT, the contracts as they are written, and your machine. Run the program offline, in the jail that `tc` gives it, and not as a service for strangers.
