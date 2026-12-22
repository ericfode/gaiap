"""Write an invented journal of any length and measure the program's commands on it."""

import argparse
import filecmp
import json
import os
import random
import subprocess
import time
from pathlib import Path


PLACES = {"aurora": "station", "borealis": "station", "foundry": "refinery", "treasury": "account"}
ITEMS = ("ore", "plate", "water")
COMMANDS = {"journal": ("journal",), "close": ("journal", "policy"), "flows": ("journal", "policy"),
            "seal": ("journal", "policy", "--secret", "secret")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("program", type=Path)
    parser.add_argument("folder", type=Path, help="Folder for the invented files and the answers")
    parser.add_argument("entries", type=int)
    parser.add_argument("commands", nargs="*", help=f"By default {', '.join(COMMANDS)}")
    args = parser.parse_args()
    if unknown := sorted(set(args.commands) - set(COMMANDS)):
        parser.error(f"{unknown[0]} is not measured")
    args.folder.mkdir(parents=True, exist_ok=True)
    files = {name: args.folder / name for name in ("journal", "policy", "secret")}
    with files["journal"].open("w") as out:
        for row in entries(args.entries):
            out.write(json.dumps(row, separators=(",", ":")) + "\n")
    files["policy"].write_text(json.dumps(policy(args.entries)))
    files["secret"].write_text("example-only-secret-of-lantern-never-reuse\n")
    print(f"{args.entries} entries, {files['journal'].stat().st_size / 1e6:.0f} MB", flush=True)
    for command in args.commands or COMMANDS:
        answer = args.folder / f"{command}.out"
        measure(command, [args.program, command, *(files.get(word, word) for word in COMMANDS[command])], answer)
        if command == "journal" and not filecmp.cmp(answer, files["journal"], shallow=False):
            raise SystemExit("The program did not write the journal that it read")


def measure(name, command, answer):
    start = time.monotonic()
    with answer.open("wb") as out, subprocess.Popen(command, stdout=out) as child:
        _, status, use = os.wait4(child.pid, 0)
        child.returncode = os.waitstatus_to_exitcode(status)
    if child.returncode:
        raise SystemExit(f"{name} failed")
    print(f"{name:8} {time.monotonic() - start:7.2f} s {use.ru_utime + use.ru_stime:7.2f} s of CPU "
          f"{use.ru_maxrss // 1024:6} MiB {answer.stat().st_size:12} bytes", flush=True)


def entries(count):
    pick = random.Random(count)
    held = {(place, item): (0, 0) for place in ("aurora", "borealis", "foundry") for item in ITEMS}
    cash = {"account": "asset:cash", "place": "treasury"}
    yield entry(0, "open", {}, [move("cr", 10**12, {"account": "equity:opening"}, cash)])
    for number in range(1, count):
        place, item = pick.choice(list(held))
        units, cost = held[place, item]
        buys = units < 50 or pick.random() < 0.5
        size = pick.randint(1, 50)
        price = size * pick.randint(800, 1500)
        moved = price if buys else cost * size // units
        held[place, item] = (units + size, cost + price) if buys else (units - size, cost - moved)
        lot = {"place": place, "item": item, "purpose": "guest-water", "actor": f"pilot-{number % 90}", "party": pick.choice(["kestrel", "vega"])}
        if buys:
            moves = [move("cr", price, cash, {"account": "asset:stock"}), move(f"item:{item}", size, {"account": "in:bought"}, {"account": "held:free"})]
        else:
            moves = [move("cr", price * 5 // 4, {"account": "revenue:goods"}, cash),
                     move("cr", moved, {"account": "asset:stock"}, {"account": "expense:goods"}, "allocated"),
                     move(f"item:{item}", size, {"account": "held:free"}, {"account": "out:sold"})]
        yield entry(number, "buy" if buys else "sell", lot, moves)


def entry(number, kind, at, moves):
    return {"format": "gaiap-ledger/2", "entity": "lantern", "source": "books", "epoch": "s1", "id": f"e{number}", "kind": kind,
            "effectiveMs": str(number * 9), "observedMs": str(number * 9 + 1), "admittedMs": str(number * 9 + 5), "revision": 1,
            "corrects": None, "evidence": [f"receipt-{number}"], "at": at, "moves": moves}


def move(unit, amount, giver, taker, basis="observed"):
    return {"unit": unit, "amount": str(amount), "from": giver, "to": taker, "basis": basis, "clears": None}


def policy(count):
    end = str(count * 9 + 9)
    return {"format": "gaiap-policy/1", "entity": "lantern", "period": {"fromMs": "0", "toMs": end, "knownByMs": end}, "prior": None,
            "pools": "place", "materiality": "1000",
            "purposes": [{"id": "guest-water", "parent": None, "title": "guest-water", "level": "standing", "aim": "serve", "goals": [], "revisions": []}],
            "places": [{"id": place, "parent": None, "kind": kind} for place, kind in PLACES.items()],
            "parties": [{"id": party, "kind": "independent"} for party in ("kestrel", "vega")],
            "uses": [], "quotes": [], "baseline": None, "public": None}


if __name__ == "__main__":
    main()
