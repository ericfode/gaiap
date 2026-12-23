"""A second reading of docs/seal.md in plain Python: seal, disclose, check, sample and draw without the program."""

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIMS = ("place", "item", "lot", "purpose", "actor", "party")
MARKS = "pilqaw"
CLOCKS = ("effectiveMs", "observedMs", "admittedMs")
SCOPE = ("entity", "source", "epoch")
FORMAT, SHOWN = "gaiap-seal/1", "gaiap-disclosure/1"
FIELDS = (*SCOPE, "fromMs", "toMs", "knownByMs", "entries", "postings", "journal", "units", "ledger", "chart", "statement", "prior")
SIDES = ("from", "to")
LIMIT = 2 ** 128
CELL, LINE, UNIT = 5, 6, 7
HEAD, STEP = 13, 18


def need(holds, message):
    if not holds:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).digest()


def number(value, size):
    return value.to_bytes(size, "big")


def read_chart():
    rows = []
    for kind, code, rest in re.findall(r'^    (row|once)\("([^"]+)", (.*)\),$', (ROOT / "crates/ledger/src/chart.rt").read_text(), re.M):
        element, line, _, takes = [part.strip(' "') for part in rest.split(",")] + [MARKS] * (kind == "once")
        rows.append((code, element.lower(), line, takes))
    return rows


CHART = read_chart()
CLASSES = {code: (element, line, takes) for code, element, line, takes in CHART}
CHART_PRINT = sha("".join("|".join(row) + "\n" for row in CHART).encode())


def short(account):
    return ":".join(account.split(":")[:2])


def class_of(account):
    return CLASSES[short(account)]


class Entry:
    def __init__(self, row):
        self.row, self.id, self.kind, self.revision = row, row["id"], row["kind"], row["revision"]
        self.clocks = [None if row[key] is None else int(row[key]) for key in CLOCKS]
        self.corrects = row["corrects"] or ""
        self.at = [(row.get("at") or {}).get(dim) or "" for dim in DIMS]
        self.moves = [(move["unit"], int(move["amount"]), move["basis"], move["clears"] or "", *(self.end(move[side]) for side in SIDES)) for move in row["moves"]]
        self.evidence = sorted(row["evidence"])

    def end(self, end):
        named = [(end[dim] or "") if dim in end else own for dim, own in zip(DIMS, self.at)]
        return (end["account"], *(name if mark in class_of(end["account"])[2] else "" for mark, name in zip(MARKS, named)))

    def slots(self):
        clocks = ["" if time is None else str(time) for time in self.clocks]
        moves = [part for unit, amount, basis, clears, start, end in self.moves for part in (unit, str(amount), basis, clears, *start, *end)]
        return [self.id, self.kind, *clocks, str(self.revision), self.corrects, *self.at, *moves, *self.evidence]

    def text(self, scope):
        return "".join(line + "\n" for line in ["gaiap-entry/1", *scope, str(len(self.moves)), str(len(self.evidence)), *self.slots()])

    def known(self):
        return next((time for time in reversed(self.clocks) if time is not None), None)

    def stage(self, start, end):
        effective, _, admitted = self.clocks
        if effective is not None and effective > end:
            return "later"
        if effective is None or admitted is None:
            return "undated"
        return "before" if effective <= start else "during"


def salt(key, index):
    return sha(b"\x03" + key + number(index, 4))


def field(own, value):
    return sha(b"\x00" + own + value.encode())


def node_bytes(node):
    return node[0] + b"".join(number(value, 16) for value in node[1])


def join(left, right):
    sums = tuple(a + b for a, b in zip(left[1], right[1]))
    need(max(sums) < LIMIT, "The sums pass 2^128")
    return sha(b"\x01" + node_bytes(left) + node_bytes(right)), sums


def half(count):
    return 2 ** ((count - 1).bit_length() - 1)


def root(leaves):
    if len(leaves) == 1:
        return leaves[0]
    size = half(len(leaves))
    return join(root(leaves[:size]), root(leaves[size:]))


def gaps(leaves, wanted, start=0):
    inside = [at for at in wanted if start <= at < start + len(leaves)]
    if not inside:
        return [root(leaves)]
    if len(leaves) == 1:
        return []
    size = half(len(leaves))
    return gaps(leaves[:size], inside, start) + gaps(leaves[size:], inside, start + size)


def growth(old, leaves):
    if old == len(leaves):
        return [root(leaves)]
    size = half(len(leaves))
    if old <= size:
        return growth(old, leaves[:size]) + [root(leaves[size:])]
    return [root(leaves[:size])] + growth(old - size, leaves[size:])


def rebuild(count, opened, shut):
    opened, shut = list(opened), list(shut)
    need(count > 0, "An empty tree")

    def part(start, size):
        if not opened or opened[0][0] >= start + size:
            need(shut, "A node is missing")
            return shut.pop(0)
        if size == 1:
            at, node = opened.pop(0)
            need(at == start, "Places out of order")
            return node
        left = half(size)
        first = part(start, left)
        return join(first, part(start + left, size - left))

    whole = part(0, count)
    need(not opened and not shut, "Parts are left over")
    return whole


def posting_sums(stage, side, amount):
    sums = [1, 0, 0, 0, 0]
    if stage != "later":
        sums[(1 if stage == "before" else 3) + 1 - side] = amount
    return tuple(sums)


def posting(entry, key, place, step, side, stage):
    sums = posting_sums(stage, side, entry.moves[step][1])
    own = salt(key, len(entry.slots()) + 2 * step + side)
    return sha(b"\x04" + own + number(place, 8) + number(step, 4) + bytes([side]) + b"".join(number(x, 16) for x in sums)), sums


def path_of(entry, step, side, stage):
    unit, end = entry.moves[step][0], entry.moves[step][4 + side]
    element, line, _ = class_of(end[0])
    return unit, stage if stage in ("later", "undated") else f"{element}/{line}", "|".join(end)


def group(kind, name, parts, inner):
    sums = (inner[1][0], 0, 0, 0, 0) if kind == UNIT else inner[1]
    return sha(bytes([kind]) + number(parts, 8) + node_bytes(inner) + name.encode()), sums


def entry_leaf(moves, evidence, hashes):
    return sha(b"\x02" + number(moves, 4) + number(evidence, 4) + b"".join(hashes)), (1, 2 * moves, 0, 0, 0)


def leaf(entry, key):
    return entry_leaf(len(entry.moves), len(entry.evidence), [field(salt(key, at), value) for at, value in enumerate(entry.slots())])


def show(node):
    return [node[0].hex(), *(str(value) for value in node[1])]


class Group:
    def __init__(self, kind, name, below):
        self.name, self.below = name, below
        self.leaves = [part[0] if isinstance(part, tuple) else part.node for part in below]
        self.inner = root(self.leaves)
        self.node = group(kind, name, len(below), self.inner)


class Book:
    def __init__(self, rows, secret, period, order=None):
        entries = [Entry(json.loads(row) if isinstance(row, str) else row) for row in rows]
        self.scope, self.period = [entries[0].row[key] for key in SCOPE], period
        self.entries = order(entries) if order else sorted((e for e in entries if e.known() <= period[2]), key=lambda e: (e.known(), e.id))
        master = sha(secret.strip().encode())
        self.keys = [sha(b"\x03" + master + sha(e.text(self.scope).encode())) for e in self.entries]
        self.leaves = [leaf(e, key) for e, key in zip(self.entries, self.keys)]
        self.stages = [e.stage(*period[:2]) for e in self.entries]
        self.units = self.gather()
        self.cells = {(u, l, c): (unit.name, line.name, cell) for u, unit in enumerate(self.units) for l, line in enumerate(unit.below) for c, cell in enumerate(line.below)}
        self.spots = {}
        for spot, (_, _, cell) in self.cells.items():
            for at, post in enumerate(cell.below):
                self.spots.setdefault(post[1:], (*spot, at))

    def path(self, place, step, side):
        return path_of(self.entries[place], step, side, self.stages[place])

    def posting(self, place, step, side):
        return posting(self.entries[place], self.keys[place], place, step, side, self.stages[place])

    def listing(self):
        return [(place, step, side) for place, entry in enumerate(self.entries) for step in range(len(entry.moves)) for side in (0, 1)]

    twin = staticmethod(lambda place, step, side: (0, 0, 0))
    rank = staticmethod(lambda part: part[0])

    def gather(self):
        held = {}
        for spot in self.listing():
            unit, line, cell = zip(self.path(*spot), self.twin(*spot))
            held.setdefault(unit, {}).setdefault(line, {}).setdefault(cell, []).append((self.posting(*spot), *spot))
        return [Group(UNIT, unit, [Group(LINE, line, [Group(CELL, cell, posts) for (cell, _), posts in sorted(cells.items(), key=self.rank)])
                for (line, _), cells in sorted(lines.items(), key=self.rank)]) for (unit, _), lines in sorted(held.items(), key=self.rank)]

    def head(self, statement=None, prior=None):
        values = (*self.scope, *map(str, self.period), str(len(self.entries)), str(sum(2 * len(e.moves) for e in self.entries)), root(self.leaves)[0].hex(),
                  str(len(self.units)), root([u.node for u in self.units])[0].hex(), CHART_PRINT.hex(), statement and sha(statement).hex(), prior and prior["seal"])
        return numbered({"format": FORMAT, "seal": None, **dict(zip(FIELDS, values))})

    def document(self, statement=None, prior=None, opened=None):
        opened = opened or [at for at, unit in enumerate(self.units) if statement or unit.name == "cr"]
        nodes = [show(node) for node in growth(int(prior["entries"]), self.leaves)] if prior else None
        return {**self.head(statement, prior), "books": books(self.units, {at: dict.fromkeys(range(len(self.units[at].below)), {}) for at in opened}), "growth": nodes}

    def disclose(self, head, places=(), postings=False, cells=(), lines=(), face=None, names=False):
        places = sorted(self.with_corrections(places))
        spots = [spot for spot, (unit, line, cell) in self.cells.items() if f"{unit}|{cell.name}" in cells or f"{unit}|{line}" in lines]
        if postings:
            spots += [spot for (place, _, _), spot in self.spots.items() if place in places]
        return self.showing(head, places, spots, face, names)

    def showing(self, head, places, spots, face=None, names=False):
        picks = {}
        for spot in spots:
            below = picks
            for at in spot:
                below = below.setdefault(at, {})
        whole = [{"at": str(place), "key": self.keys[place].hex(), "entry": canonical_row(self.entries[place])} for place in places]
        rows = whole if face is None else self.faced(places, face, names)
        journal = {"entries": rows, "shut": [show(x) for x in gaps(self.leaves, places)]} if places else None
        return {"format": SHOWN, "seal": head, "journal": journal, "books": books(self.units, picks) if picks else None}

    def amounts(self, path):
        held = [(self.path(*spot), spot) for spot in self.listing() if self.stages[spot[0]] in ("during", "undated")]
        return sorted((cell, *spot, self.entries[spot[0]].moves[spot[1]][1]) for (unit, line, cell), spot in held if f"{unit}|{line}" == path)

    def holders(self, path, numbers):
        found, start = [], 0
        for _, *spot, size in self.amounts(path):
            found += [(at, tuple(spot)) for at in numbers if start <= at < start + size]
            start += size
        return [spot for _, spot in sorted(found)]

    def with_corrections(self, places):
        chosen, more = set(), set(places)
        at = {e.id: place for place, e in enumerate(self.entries)}
        links = [{at[e.corrects], place} for place, e in enumerate(self.entries) if e.corrects in at]
        while more - chosen:
            chosen |= more
            more = {place for link in links if chosen & link for place in link}
        return chosen

    def faced(self, places, party, names):
        by_id = {e.id: e for e in self.entries}
        first = lambda entry: first(by_id[entry.corrects]) if entry.corrects else entry.id
        roots = {place: first(self.entries[place]) for place in places}
        dealt = {roots[place] for place in places if any(stakes(move, self.entries[place].at[5], party) and not is_fee(move) for move in self.entries[place].moves)}
        rows = []
        for place in places:
            entry, key = self.entries[place], self.keys[place]
            opened = visible(entry, party, names, roots[place] not in dealt)
            shown = [{"salt": salt(key, at).hex(), "value": value} if at in opened else field(salt(key, at), value).hex() for at, value in enumerate(entry.slots())]
            rows.append({"at": str(place), "moves": str(len(entry.moves)), "evidence": str(len(entry.evidence)), "slots": shown})
        return rows


def books(groups, picks):
    rows = []
    for at, pick in sorted(picks.items()):
        own = groups[at]
        row = {"at": str(at), "name": own.name, "parts": str(len(own.below))}
        if not pick:
            row["root"] = show(own.inner)
        elif isinstance(own.below[0], Group):
            row.update(books(own.below, pick))
        else:
            row["opened"] = [{"at": str(x), "entry": str(own.below[x][1]), "move": str(own.below[x][2]), "side": SIDES[own.below[x][3]]} for x in sorted(pick)]
            row["shut"] = [show(x) for x in gaps(own.leaves, sorted(pick))]
        rows.append(row)
    return {"opened": rows, "shut": [show(x) for x in gaps([g.node for g in groups], sorted(picks))]}


def canonical_row(entry):
    row, given = entry.row, dict(zip(DIMS, entry.at))

    def end(own):
        takes = class_of(own[0])[2]
        return {"account": own[0], **{dim: name or None for mark, dim, name in zip(MARKS, DIMS, own[1:]) if name != (given[dim] if mark in takes else "")}}

    moves = [{"unit": unit, "amount": str(amount), "from": end(start), "to": end(stop), "basis": basis, "clears": clears or None}
             for unit, amount, basis, clears, start, stop in entry.moves]
    return {"format": "gaiap-ledger/2", **{key: row[key] for key in SCOPE}, "id": entry.id, "kind": entry.kind,
            **{key: None if time is None else str(time) for key, time in zip(CLOCKS, entry.clocks)}, "revision": entry.revision, "corrects": entry.corrects or None,
            "evidence": row["evidence"], "at": {dim: name for dim, name in given.items() if name}, "moves": moves}


def numbered(head):
    return {**head, "seal": sha((FORMAT + "\n" + "".join(f"{key}={head[key] or ''}\n" for key in FIELDS)).encode()).hex()}


CLAIMS = "asset:receivable asset:advance asset:lent liability:payable liability:deposit liability:unearned liability:tax liability:borrowed liability:interest liability:declared"
WEIGHTS = {"asset:cash": ("money", 1), "asset:restricted": ("money", 1), "in:bought": ("goods", -1), "in:given": ("goods", -1), "out:sold": ("goods", -1),
           "out:given": ("goods", -1), "held:custody": ("custody", 1), "held:away": ("custody", -1), **dict.fromkeys(CLAIMS.split(), ("claims", 1))}


def is_fee(move):
    return any(short(end[0]) in ("expense:fee", "expense:tax") for end in move[4:])


def stakes(move, entry_party, party):
    out = {}
    for turn, own, other in ((-1, move[4], move[5]), (1, move[5], move[4])):
        if short(own[0]) not in WEIGHTS:
            continue
        kind, sign = WEIGHTS[short(own[0])]
        taking = [end for end in (own, other) if "w" in class_of(end[0])[2]]
        name = next((end[6] for end in taking if end[6]), "") if taking else entry_party
        if name == party:
            out[kind] = out.get(kind, 0) + turn * sign
    return {kind: sign for kind, sign in out.items() if sign}


def visible(entry, party, names, fees):
    slots = entry.slots()
    near = lambda *places: {at for at in places if names or slots[at] in ("", party)}
    chosen = {0, 1, 2, 4, 5, 6, 7} | set(range(HEAD + STEP * len(entry.moves), len(slots))) | near(12)
    for step, move in enumerate(entry.moves):
        base = HEAD + STEP * step
        chosen |= {base + 4, base + 11} | near(base + 10, base + 17)
        if stakes(move, entry.at[5], party) and (fees or not is_fee(move)):
            chosen |= {base, base + 1, base + 2}
    return chosen


def decimal(text, limit=2 ** 63):
    need(isinstance(text, str) and text.isdecimal() and text.isascii() and str(int(text)) == text and int(text) < limit, "Not a canonical number")
    return int(text)


def digits(text):
    need(isinstance(text, str) and re.fullmatch("[0-9a-f]{64}", text), "Not a canonical hash")
    return bytes.fromhex(text)


def read_node(row):
    need(isinstance(row, list) and len(row) == 6, "Not a node")
    return digits(row[0]), tuple(decimal(x, LIMIT) for x in row[1:])


def check(document):
    alone = document["format"] == FORMAT
    need(alone or document["format"] == SHOWN and (document["journal"] or document["books"]), "Nothing is shown")
    head, shown = document if alone else document["seal"], {}
    need(head["format"] == FORMAT and digits(head["seal"]).hex() == numbered(head)["seal"], "The seal's fields do not give its number")
    if not alone and document["journal"]:
        opened = []
        for item in document["journal"]["entries"]:
            at = decimal(item["at"])
            opened.append((at, open_entry(item, head, at, shown) if "entry" in item else open_slots(item)))
        whole = rebuild(int(head["entries"]), opened, [read_node(x) for x in document["journal"]["shut"]])
        need(whole == (digits(head["journal"]), (int(head["entries"]), int(head["postings"]), 0, 0, 0)), "Not under the seal")
    if alone or document["books"]:
        check_books(document["books"], head, shown)


def open_entry(item, head, at, shown):
    entry = Entry(item["entry"])
    need(canonical_row(entry) == item["entry"], "The entry is not written as it was sealed")
    need(all(entry.row[key] == head[key] for key in SCOPE), "Another ledger")
    need(entry.known() <= int(head["knownByMs"]), "Known after the seal")
    shown[at] = entry, digits(item["key"])
    return leaf(*shown[at])


def open_slots(item):
    hashes = [digits(x) if isinstance(x, str) else field(digits(x["salt"]), x["value"]) for x in item["slots"]]
    need(len(hashes) == HEAD + STEP * int(item["moves"]) + int(item["evidence"]), "Slots do not fit")
    return entry_leaf(int(item["moves"]), int(item["evidence"]), hashes)


def check_books(row, head, shown):
    used = set()

    def level(row, kind, path, count):
        names = [child["name"] for child in row["opened"]] if kind >= CELL else []
        need(names == sorted(set(names)), "Names out of order")
        return rebuild(count, [(decimal(child["at"]), one(child, kind, path)) for child in row["opened"]], [read_node(x) for x in row["shut"]])

    def one(child, kind, path):
        if kind < CELL:
            place, step, side = int(child["entry"]), int(child["move"]), SIDES.index(child["side"])
            entry, key = shown[place]
            stage = entry.stage(int(head["fromMs"]), int(head["toMs"]))
            need(path_of(entry, step, side, stage) == path and (place, step, side) not in used, "Booked elsewhere")
            used.add((place, step, side))
            return posting(entry, key, place, step, side, stage)
        path, parts = (*path, child["name"]), decimal(child["parts"])
        inner = read_node(child["root"]) if "root" in child else level(child, kind - 1, path, parts)
        need(kind != UNIT or inner[1][1] == inner[1][2] and inner[1][3] == inner[1][4], "Out of balance")
        return group(kind, child["name"], parts, inner)

    whole = level(row, UNIT, (), int(head["units"]))
    need(whole == (digits(head["ledger"]), (int(head["postings"]), 0, 0, 0, 0)), "Not the sealed ledger")
    need(not used or used == {(at, step, side) for at, (entry, _) in shown.items() for step in range(len(entry.moves)) for side in (0, 1)}, "A posting is missing")


def beside(documents):
    shelves = {}

    def put(within, at, name):
        need(shelves.setdefault(within, {}).setdefault(int(at), name) == name, "One place with two names")

    def walk(level, within):
        for child in level.get("opened", []):
            if "name" in child:
                put(within, child["at"], child["name"])
                walk(child, (*within, child["name"]))

    for document in documents:
        walk(document["books"] or {}, ("books",))
        for item in document["journal"]["entries"] if document["format"] == SHOWN and document["journal"] else []:
            entry = item.get("entry") or {key: item["slots"][at]["value"] or None for key, at in (("id", 0), ("admittedMs", 4))}
            known = Entry(entry).known() if "entry" in item else entry["admittedMs"] and int(entry["admittedMs"])
            put(("ids",), item["at"], entry["id"])
            if known is not None:
                put(("order",), item["at"], (known, entry["id"]))
    for within, shelf in shelves.items():
        names = [shelf[at] for at in sorted(shelf)]
        need(len(set(names)) == len(names) and (within == ("ids",) or names == sorted(names)), "Names out of order")


def draw(seal, beacon, count, size):
    chosen = []
    for top in range(count - size, count):
        pick = int.from_bytes(sha(b"\x08" + bytes.fromhex(seal) + bytes.fromhex(beacon) + number(top, 8))[:16], "big") % (top + 1)
        chosen.append(top if pick in chosen else pick)
    return sorted(chosen)


def smallest_sample(count, share, confidence):
    false = -(-count * share[0] // share[1])
    size, left, all_of = 0, 1, 1
    while left * confidence[1] > (confidence[1] - confidence[0]) * all_of:
        left *= max(count - false - size, 0)
        all_of *= count - size
        size += 1
    return size


def dump(document):
    return json.dumps(document, separators=(",", ":"), ensure_ascii=False) + "\n"
