"""Give two GAIAP programs the same generated books and report every answer that differs.

Usage: python3 blood/compare.py REFERENCE CANDIDATE [--books N] [--changes N] [--seed N]
"""

import argparse
import copy
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import random
import subprocess
import tempfile


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
RANGE = ("Amount out of range", "Amounts exceed the range of one request")
WIDE = 2**27
LARGE = [2**27, 2**33, 2**40, 2**45]
NUMBERS = [0, 1, 2, 3, 5, 7, 10, 49, 50, 99, 100, 101, 1000, 9999, 10000, 123457, 10**12, -1, -3]


def load(path):
    return json.loads(path.read_text())


def rows(path):
    return [json.loads(row) for row in path.read_text().splitlines()]


def text(value):
    return value if isinstance(value, str) else json.dumps(value)


def ndjson(values):
    return "".join(json.dumps(value) + "\n" for value in values)


class Pair:
    def __init__(self, reference, candidate, folder):
        self.programs = [reference, candidate]
        self.folder = Path(folder)
        self.tally = Counter()
        self.differences = []

    def ask(self, program, command, files):
        done = subprocess.run([program, command, *files], capture_output=True, text=True)
        return done.returncode, done.stdout, done.stderr

    def compare(self, name, command, inputs):
        files = []
        for index, value in enumerate(inputs):
            path = self.folder / f"{name}.{index}"
            path.write_text(text(value))
            files.append(str(path))
        expected, received = (self.ask(program, command, files) for program in self.programs)
        if expected == received:
            self.tally[f"{command} {'answered' if expected[0] == 0 else 'refused'}"] += 1
        elif any(reason in received[2] for reason in RANGE) and wide(inputs):
            self.tally[f"{command} past the range"] += 1
        else:
            self.tally[f"{command} DIFFERENT"] += 1
            self.differences.append((command, inputs, expected, received))
        for path in files:
            Path(path).unlink()
        return expected


def wide(inputs):
    total = 0
    for value in inputs:
        for _, holder, key in places(value if not isinstance(value, str) else []):
            if type(holder[key]) is int:
                total += abs(holder[key])
    return total > WIDE or any(isinstance(value, str) for value in inputs)


def places(value, name=""):
    found = []
    entries = value.items() if isinstance(value, dict) else enumerate(value) if isinstance(value, list) else []
    for key, item in entries:
        label = key if isinstance(value, dict) else name
        found.append((label, value, key))
        found.extend(places(item, label))
    return found


def enlarge(rng, value):
    changed = copy.deepcopy(value)
    amounts = [(holder, key) for _, holder, key in places(changed) if type(holder[key]) is int]
    for holder, key in rng.sample(amounts, min(len(amounts), rng.choice([2, 3, 4, 8]))):
        holder[key] = rng.choice(LARGE)
    return changed


def change(rng, value):
    if rng.random() < 0.3:
        return enlarge(rng, value)
    changed = copy.deepcopy(value)
    for _ in range(rng.choice([1, 1, 1, 2, 3])):
        spots = places(changed)
        if not spots:
            return changed
        name, holder, key = rng.choice(spots)
        item = holder[key]
        kind = rng.random()
        if kind < 0.05:
            del holder[key]
        elif kind < 0.1 and isinstance(holder, list):
            holder.insert(rng.randrange(len(holder) + 1), copy.deepcopy(item))
        elif kind < 0.13:
            holder[key] = rng.choice([None, True, [], {}, "", "x", 1, "12", "é"])
        elif kind < 0.16 and isinstance(holder, dict):
            holder[rng.choice(["amount", "note", "units"])] = rng.choice(NUMBERS)
        elif type(item) is int:
            holder[key] = rng.choice([item + 1, item - 1, item * 2, item // 2, -item, rng.choice(NUMBERS)])
        elif isinstance(item, str) and item.lstrip("-").isdigit():
            holder[key] = str(rng.choice([int(item) + 1, int(item) - 1, -int(item), rng.choice(NUMBERS)]))
        elif isinstance(item, bool):
            holder[key] = not item
        else:
            same = [h[k] for n, h, k in spots if n == name and type(h[k]) is type(item)]
            holder[key] = copy.deepcopy(rng.choice(same))
    return changed


def published():
    found = []
    for path in [EXAMPLES / "cases.json", *sorted((EXAMPLES / "v1").glob("*.json"))]:
        if path.name != "public-fields.json":
            found.extend(("run", [case["input"]]) for case in load(path))
    found.append(("run", [load(EXAMPLES / "station.json")]))
    market = EXAMPLES / "market"
    issuer = rows(market / "issuer.ndjson")
    found.extend([("capital", [load(market / "terms.json"), issuer]), ("validate", [issuer]), ("validate", [rows(EXAMPLES / "ecdysis/export.ndjson")])])
    found.append(("filing", [load(market / "report.json"), load(market / "terms.json"), issuer]))
    demo = EXAMPLES / "faction"
    base = load(demo / "initiative.json")
    found.extend((command, [base]) for command in ("faction", "post", "dimensions"))
    for name in ("assignments", "contracts", "fleet", "stores"):
        book = dict(base, work=load(demo / "work.json"), counts=[], events=[base["events"][0], *load(demo / f"{name}.json")])
        found.append(("faction", [book]))
    return found


def streamed(command, inputs):
    stream = {"validate": [0], "capital": [1], "filing": [2], "allocate": [1, 2]}.get(command, [])
    return [ndjson(value) if index in stream and isinstance(value, list) else value for index, value in enumerate(inputs)]


ACTIONS = {
    "capital": "amount", "borrow": "amount loan", "repay": "amount loan", "interest": "amount loan", "grant": "amount",
    "service": "amount", "overhead": "amount", "taxPaid": "amount", "distribute": "amount", "reserve": "amount", "unreserve": "amount",
    "unidentifiedIn": "amount owner needed", "unidentifiedOut": "amount owner needed", "identify": "entry amount classification",
    "progress": "unit quantity", "purchase": "place item units landed", "mine": "place item units cost",
    "transferStock": "from to item units", "issueStock": "job place item units", "convertJob": "job inputs cost",
    "returnStock": "job place item units", "cancelJob": "job writeOff", "completeJob": "job place item units",
    "useStock": "place item units", "loseStock": "place item units", "sellStock": "place item units gross fee",
    "buildWithStock": "place item units serial", "placeOrder": "order side place item units limit",
    "fillOrder": "order units price fee", "cancelOrder": "order", "purchaseCommit": "contract party amount deadline",
    "vendorAdvance": "contract amount", "vendorRefund": "contract amount",
    "vendorInvoice": "contract delivery invoice expense tax applyAdvance retained due", "vendorPayment": "contract invoice amount",
    "releaseRetention": "contract invoice amount", "releaseCommitment": "contract amount",
    "serviceContract": "contract party amount deadline", "customerDeposit": "contract amount", "customerRefund": "contract amount",
    "performService": "contract delivery amount applyDeposit", "billCustomer": "contract delivery invoice amount due",
    "collectInvoice": "contract invoice amount", "releaseService": "contract amount",
    "acquireAsset": "serial class amount life", "constructAsset": "serial class amount", "commissionAsset": "serial life",
    "fitModule": "serial host", "unfitModule": "serial host", "improveAsset": "serial amount life", "deployAsset": "serial",
    "returnAsset": "serial", "useAsset": "serial meter", "impairAsset": "serial amount", "repairAsset": "serial amount",
    "loseAsset": "serial", "retireAsset": "serial", "sellAsset": "serial proceeds", "recoverAsset": "serial loss amount",
    "assignPilot": "assignment", "recordDuty": "assignment productiveMs idleMs tokens microUsd imputedCenti stipendCenti",
    "releasePilot": "assignment", "settleStipend": "assignment amount", "advanceWallet": "assignment amount",
    "spendWallet": "assignment amount purpose", "returnWallet": "assignment amount", "sharedBill": "amount weights policy",
}
NAMES = {
    "loan": ["bank", "guild"], "owner": ["clerk"], "needed": ["receipt"], "classification": ["service", "grant", "capital", "fee", "tax", "overhead"],
    "unit": ["crates", "rounds"], "place": ["dock", "yard"], "from": ["dock", "yard"], "to": ["dock", "yard"], "item": ["ore", "plate"],
    "job": ["j1", "j2"], "order": ["m1", "m2", "m3"], "side": ["buy", "sell"], "contract": ["c1", "c2", "c3"], "party": ["vendor"],
    "delivery": ["d1", "d2", "d3", "d4"], "invoice": ["i1", "i2", "i3", "i4"], "serial": ["s1", "s2", "s3"], "host": ["s1", "s2", "s3"],
    "class": ["ship", "module", "station"], "assignment": ["a1", "a2", "a3"], "purpose": ["fee", "repair", "rent", "service", "fuel"], "policy": ["even"],
}


def field(rng, name, at, ids):
    if name in NAMES:
        return rng.choice(NAMES[name])
    if name in ("entry", "loss"):
        return rng.choice(ids or ["none"])
    if name in ("due", "deadline"):
        return at + rng.choice([0, 5, 40])
    if name == "life":
        return {"measure": "jumps", "remaining": rng.choice([3, 10, 97]), "residual": rng.choice([0, 0, 7, 100])}
    if name == "weights":
        return [{"work": work, "revision": 1, "weight": rng.choice([1, 2, 3, 7])} for work in ("build", "haul")]
    if name == "inputs":
        return [{"item": item, "units": rng.choice([1, 2, 3])} for item in rng.sample(["ore", "plate"], rng.choice([0, 1, 1, 2]))]
    if name in ("units", "quantity", "meter", "productiveMs", "idleMs"):
        return rng.choice([0, 1, 2, 3, 5, 7, 11])
    if name in ("fee", "tax", "applyAdvance", "retained", "applyDeposit", "writeOff"):
        return rng.choice([0, 0, 1, 3, 10])
    return rng.choice([0, 1, 3, 10, 17, 50, 101, 400, 1999])


def candidate(rng, index, at, ids):
    kind = rng.choice(list(ACTIONS))
    observed = at + rng.choice([0, 0, 1])
    work = rng.choice([None, "build", "build", "haul"])
    return {
        "id": f"e{index}", "at": at, "observed": observed, "admitted": observed + rng.choice([0, 0, 2, 60]), "ref": f"r{index}",
        "work": work, "revision": None if work is None else rng.choice([1, 1, 1, 1, 2]), "pilot": rng.choice([None, "ann", "ann", "bo"]),
        "site": rng.choice([None, "dock", "dock", "dock", "yard"]),
        "action": {kind: {name: field(rng, name, at, ids) for name in ACTIONS[kind].split()}},
    }


def empty(rng):
    def node(name, kind, parent, ceiling, **more):
        return dict({"id": name, "kind": kind, "parent": parent, "revision": 1, "effective": 0, "admitted": 0, "status": "active",
                     "officer": "lead", "authority": "vote", "ceiling": ceiling, "unit": "crates", "planned": 9}, **more)
    work = [node("grow", "initiative", None, 9000), node("line", "project", "grow", 8000),
            node("build", "order", "line", rng.choice([200, 3000])), node("haul", "order", "line", 3000)]
    if rng.random() < 0.5:
        work.append(node("haul", "order", "line", rng.choice([100, 4000]), revision=2, effective=60, admitted=rng.choice([60, 90]),
                         status=rng.choice(["active", "paused", "closed"])))
    opening = {"id": "open", "at": 1, "observed": 1, "admitted": 1, "ref": "r-open", "work": None, "revision": None, "pilot": None,
               "site": None, "action": {"capital": {"amount": rng.choice([500, 20000])}}}
    return {"format": "gaiap-faction/1", "entity": "Example", "source": "generated", "epoch": "e1", "start": rng.choice([0, 30]),
            "end": rng.choice([120, 400]), "knowledge": 500, "work": work, "events": [opening], "counts": []}


def grow(pair, name, rng, steps):
    book = empty(rng)
    at = 1
    kept = []
    for index in range(steps):
        event = candidate(rng, index, at, kept)
        trial = dict(book, events=book["events"] + [event])
        if pair.compare(name, "faction", [trial])[0] == 0:
            book = trial
            kept.append(event["id"])
            at += rng.choice([0, 1, 3, 9])
    finish(pair, name, rng, book)


def finish(pair, name, rng, book):
    ledger = pair.compare(name, "post", [book])
    dimensions = pair.compare(name, "dimensions", [book])
    pair.compare(name, "validate", [ledger[1]])
    scope = {key: book[key] for key in ("entity", "source", "epoch", "start", "end", "knowledge", "work")}
    pair.compare(name, "allocate", [scope, ledger[1], dimensions[1]])
    trial = json.loads(pair.compare(name, "faction", [book])[1])["financial"]["trial"]
    counts = [{"unit": row["unit"], "account": row["account"], "at": book["end"], "admitted": book["end"] + 1, "ref": "count",
               "quantity": max(0, row["closing"] + rng.choice([0, 0, 0, 1, -2]))} for row in trial if counted(row)]
    pair.compare(name, "faction", [dict(book, counts=counts)])
    shuffled = book["events"][:]
    rng.shuffle(shuffled)
    pair.compare(name, "faction", [dict(book, events=shuffled + rng.sample(shuffled, 1))])


def counted(row):
    if row["unit"] == "cr":
        return row["account"].startswith(("asset:treasury", "asset:protected", "asset:wallet:", "asset:escrow:"))
    return row["unit"].startswith(("item:", "serial:")) and row["account"].startswith("stock:")


def altered(pair, name, rng, seeds):
    wanted = rng.choice(["run", "run", "run", "faction", "faction", "post", "capital", "validate", "filing"])
    command, inputs = rng.choice([seed for seed in seeds if seed[0] == wanted])
    chosen = rng.randrange(len(inputs))
    changed = [change(rng, value) if index == chosen else value for index, value in enumerate(inputs)]
    pair.compare(name, command, streamed(command, changed))


def main():
    options = argparse.ArgumentParser()
    options.add_argument("reference")
    options.add_argument("candidate")
    options.add_argument("--books", type=int, default=20)
    options.add_argument("--steps", type=int, default=400)
    options.add_argument("--changes", type=int, default=6000)
    options.add_argument("--seed", type=int, default=1)
    given = options.parse_args()
    seeds = published()
    with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(4) as pool:
        pair = Pair(given.reference, given.candidate, folder)
        for index, (command, inputs) in enumerate(seeds):
            pair.compare(f"p{index}", command, streamed(command, inputs))
        jobs = [pool.submit(grow, pair, f"b{index}", random.Random(f"{given.seed}:book:{index}"), given.steps) for index in range(given.books)]
        jobs += [pool.submit(altered, pair, f"c{index}", random.Random(f"{given.seed}:change:{index}"), seeds) for index in range(given.changes)]
        for job in jobs:
            job.result()
    for name, count in sorted(pair.tally.items()):
        print(f"{count:7} {name}")
    for command, inputs, expected, received in pair.differences[:5]:
        print(f"\n{command} {' '.join(text(value)[:1500] for value in inputs)}\n  reference {expected}\n  candidate {received}"[:4000])
    raise SystemExit(1 if pair.differences else 0)


if __name__ == "__main__":
    main()
