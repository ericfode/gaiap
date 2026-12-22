"""A second reading of docs/seal.md in plain Python: seal, disclose, check, sample and draw without the program."""

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIMS = ("place", "item", "lot", "purpose", "actor", "party")
SHOWN = "gaiap-disclosure/1"
FORMAT = "gaiap-seal/1"
LIMIT = 2 ** 128
CELL, LINE, UNIT = 5, 6, 7
HEAD, STEP = 13, 18
TICK = 10_000


class Refused(Exception):
    pass


def need(holds, message):
    if not holds:
        raise Refused(message)


def sha(data):
    return hashlib.sha256(data).digest()


def number(value, size):
    return value.to_bytes(size, "big")


def read_chart():
    text = (ROOT / "crates/ledger/src/chart.rt").read_text()
    rows = []
    for kind, code, rest in re.findall(r'^    (row|contra|once)\("([^"]+)", (.*)\),$', text, re.M):
        parts = [part.strip().strip('"') for part in rest.split(",")]
        if kind == "contra":
            line, _, takes = parts
            element = "asset"
        elif kind == "once":
            element, line, _ = parts
            takes = "pilqaw"
        else:
            element, line, _, takes = parts
        rows.append((code, element.lower(), line, takes))
    return rows


CHART = read_chart()
CLASSES = {code: (element, line, takes) for code, element, line, takes in CHART}
CHART_PRINT = sha("".join("|".join(row) + "\n" for row in CHART).encode())


def class_of(account):
    return CLASSES[":".join(account.split(":")[:2])]


class Entry:
    def __init__(self, row):
        self.row = row
        self.id = row["id"]
        self.kind = row["kind"]
        self.clocks = [None if row[key] is None else int(row[key]) for key in ("effectiveMs", "observedMs", "admittedMs")]
        self.revision = row["revision"]
        self.corrects = row["corrects"] or ""
        at = row.get("at") or {}
        self.at = [at.get(dim) or "" for dim in DIMS]
        self.moves = []
        for move in row["moves"]:
            ends = []
            for side in ("from", "to"):
                end = move[side]
                takes = class_of(end["account"])[2]
                named = [(end[dim] or "") if dim in end else own for dim, own in zip(DIMS, self.at)]
                ends.append((end["account"], *(name if mark in takes else "" for mark, name in zip("pilqaw", named))))
            self.moves.append((move["unit"], int(move["amount"]), move["basis"], move["clears"] or "", *ends))
        self.evidence = sorted(row["evidence"])

    def slots(self):
        clock = ["" if time is None else str(time) for time in self.clocks]
        out = [self.id, self.kind, *clock, str(self.revision), self.corrects, *self.at]
        for unit, amount, basis, clears, start, end in self.moves:
            out += [unit, str(amount), basis, clears, *start, *end]
        return out + self.evidence

    def text(self, scope):
        return "".join(line + "\n" for line in ["gaiap-entry/1", *scope, str(len(self.moves)), str(len(self.evidence)), *self.slots()])

    def known(self):
        effective, observed, admitted = self.clocks
        return next((time for time in (admitted, observed, effective) if time is not None), None)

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
    size = 1
    while 2 * size < count:
        size *= 2
    return size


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


def regrow(old, count, nodes):
    nodes = list(nodes)
    need(0 < old <= count, "A tree never shrinks")

    def part(old, count):
        need(nodes, "A node is missing")
        if old == count:
            own = nodes.pop(0)
            return own, own
        size = half(count)
        if old <= size:
            before, now = part(old, size)
            need(nodes, "A node is missing")
            return before, join(now, nodes.pop(0))
        left = nodes.pop(0)
        before, now = part(old - size, count - size)
        return join(left, before), join(left, now)

    both = part(old, count)
    need(not nodes, "Nodes are left over")
    return both


def posting_sums(stage, side, amount):
    return {"later": (1, 0, 0, 0, 0), "before": (1, amount, 0, 0, 0) if side else (1, 0, amount, 0, 0)}.get(
        stage, (1, 0, 0, amount, 0) if side else (1, 0, 0, 0, amount))


def posting(entry, key, place, step, side, stage):
    sums = posting_sums(stage, side, entry.moves[step][1])
    index = HEAD + STEP * len(entry.moves) + len(entry.evidence) + 2 * step + side
    body = b"\x04" + salt(key, index) + number(place, 8) + number(step, 4) + bytes([side]) + b"".join(number(x, 16) for x in sums)
    return sha(body), sums


def path_of(entry, step, side, stage):
    unit = entry.moves[step][0]
    end = entry.moves[step][4 + side]
    element, line, _ = class_of(end[0])
    return unit, stage if stage in ("later", "undated") else f"{element}/{line}", "|".join(end)


def group(kind, name, parts, inner):
    sums = (inner[1][0], 0, 0, 0, 0) if kind == UNIT else inner[1]
    return sha(bytes([kind]) + number(parts, 8) + node_bytes(inner) + name.encode()), sums


def entry_leaf(moves, evidence, hashes):
    return sha(b"\x02" + number(moves, 4) + number(evidence, 4) + b"".join(hashes)), (1, 2 * moves, 0, 0, 0)


def leaf(entry, key):
    hashes = [field(salt(key, at), value) for at, value in enumerate(entry.slots())]
    return entry_leaf(len(entry.moves), len(entry.evidence), hashes)


def show(node):
    return [node[0].hex(), *(str(value) for value in node[1])]


class Group:
    def __init__(self, kind, name, below):
        self.name = name
        self.below = below
        self.leaves = [part[0] if isinstance(part, tuple) else part.node for part in below]
        self.inner = root(self.leaves)
        self.node = group(kind, name, len(below), self.inner)


class Book:
    def __init__(self, rows, secret, period, order=None):
        entries = [Entry(json.loads(row) if isinstance(row, str) else row) for row in rows]
        self.scope = [entries[0].row[key] for key in ("entity", "source", "epoch")]
        self.period = period
        self.entries = order(entries) if order else sorted((e for e in entries if e.known() <= period[2]), key=lambda e: (e.known(), e.id))
        master = sha(secret.strip().encode())
        self.keys = [sha(b"\x03" + master + sha(e.text(self.scope).encode())) for e in self.entries]
        self.leaves = [leaf(e, key) for e, key in zip(self.entries, self.keys)]
        self.stages = [e.stage(period[0], period[1]) for e in self.entries]
        self.units = self.gather()
        self.spots = {}
        for spot, cell in self.cells():
            for at, post in enumerate(cell.below):
                self.spots.setdefault(post[1:], (*spot, at))

    def cells(self):
        return [((u, l, c), cell) for u, unit in enumerate(self.units) for l, line in enumerate(unit.below) for c, cell in enumerate(line.below)]

    def named(self, u, l, c):
        unit = self.units[u]
        return unit.name, unit.below[l].name, unit.below[l].below[c].name

    def path(self, place, step, side):
        return path_of(self.entries[place], step, side, self.stages[place])

    def posting(self, place, step, side):
        return posting(self.entries[place], self.keys[place], place, step, side, self.stages[place])

    def listing(self):
        return [(place, step, side) for place, entry in enumerate(self.entries) for step in range(len(entry.moves)) for side in (0, 1)]

    def gather(self):
        held = {}
        for place, step, side in self.listing():
            unit, line, cell = self.path(place, step, side)
            held.setdefault(unit, {}).setdefault(line, {}).setdefault(cell, []).append((self.posting(place, step, side), place, step, side))
        return [Group(UNIT, unit, [Group(LINE, line, [Group(CELL, cell, posts) for cell, posts in sorted(cells.items(), key=lambda x: x[0].encode())])
                for line, cells in sorted(lines.items())]) for unit, lines in sorted(held.items())]

    def head(self, statement=None, prior=None):
        own = {"format": FORMAT, "seal": None, "entity": self.scope[0], "source": self.scope[1], "epoch": self.scope[2],
               "fromMs": str(self.period[0]), "toMs": str(self.period[1]), "knownByMs": str(self.period[2]),
               "entries": str(len(self.entries)), "postings": str(sum(2 * len(e.moves) for e in self.entries)),
               "journal": root(self.leaves)[0].hex(), "units": str(len(self.units)), "ledger": root([u.node for u in self.units])[0].hex(),
               "chart": CHART_PRINT.hex(), "statement": statement and sha(statement).hex(), "prior": prior and prior["seal"]}
        own["seal"] = seal_number(own)
        return own

    def document(self, statement=None, prior=None, opened=("cr",)):
        opened = ("all",) if statement else opened
        picks = {at: {line: {} for line in range(len(unit.below))} for at, unit in enumerate(self.units) if unit.name in opened or "all" in opened}
        own = self.head(statement, prior)
        own["books"] = books(self.units, picks)
        own["growth"] = [show(x) for x in growth(int(prior["entries"]), self.leaves)] if prior else None
        return own

    def disclose(self, head, places=(), postings=False, cells=(), lines=(), face=None, names=False):
        places = sorted(self.with_corrections(places))
        spots = [spot for spot, _ in self.cells() if self.wanted(*self.named(*spot), cells, lines)]
        if postings:
            spots += [self.spots[place, step, side] for place in places for step in range(len(self.entries[place].moves)) for side in (0, 1)]
        return self.showing(head, places, spots, face, names)

    def wanted(self, unit, line, cell, cells, lines):
        return f"{unit}|{cell}" in cells or f"{unit}|{line}" in lines

    def showing(self, head, places, spots, face=None, names=False):
        picks = {}
        for spot in spots:
            below = picks
            for at in spot:
                below = below.setdefault(at, {})
        rows = [self.whole(place) for place in places] if face is None else self.faced(places, face, names)
        journal = {"entries": rows, "shut": [show(x) for x in gaps(self.leaves, places)]} if places else None
        return {"format": SHOWN, "seal": head, "journal": journal, "books": books(self.units, picks) if picks else None}

    def amounts(self, path):
        held = []
        for place, step, side in self.listing():
            unit, line, cell = self.path(place, step, side)
            if f"{unit}|{line}" == path and self.stages[place] in ("during", "undated"):
                held.append((cell.encode(), place, step, side, self.entries[place].moves[step][1]))
        return sorted(held)

    def holders(self, path, numbers):
        found = []
        for number in numbers:
            start = 0
            for _, place, step, side, size in self.amounts(path):
                if start <= number < start + size:
                    found.append((place, step, side))
                start += size
        return found

    def with_corrections(self, places):
        chosen = set(places)
        at = {e.id: place for place, e in enumerate(self.entries)}
        links = [(at[e.corrects], place) for place, e in enumerate(self.entries) if e.corrects in at]
        while True:
            more = {place for link in links if chosen & set(link) for place in link}
            if more <= chosen:
                return chosen
            chosen |= more

    def whole(self, place):
        return {"at": str(place), "key": self.keys[place].hex(), "entry": canonical_row(self.entries[place])}

    def faced(self, places, party, names):
        roots = {}
        by_id = {e.id: e for e in self.entries}
        for place in places:
            own = self.entries[place]
            while own.corrects:
                own = by_id[own.corrects]
            roots[place] = own.id
        dealt = {roots[place] for place in places if any(stakes(move, self.entries[place].at[5], party) and not is_fee(move) for move in self.entries[place].moves)}
        rows = []
        for place in places:
            entry, key = self.entries[place], self.keys[place]
            slots = entry.slots()
            opened = visible(entry, party, names, roots[place] not in dealt)
            shown = [{"salt": salt(key, at).hex(), "value": value} if at in opened else field(salt(key, at), value).hex() for at, value in enumerate(slots)]
            rows.append({"at": str(place), "moves": str(len(entry.moves)), "evidence": str(len(entry.evidence)), "slots": shown})
        return rows


def beside(documents):
    shelves = {}
    def put(within, at, name):
        shelf = shelves.setdefault(within, {})
        need(shelf.setdefault(at, name) == name, "One place with two names")
    def walk(level, within):
        for child in level["opened"]:
            if "name" in child:
                put(within, int(child["at"]), child["name"])
                walk({"opened": [], **child}, (*within, child["name"]))
    for document in documents:
        walk(document["books"] or {"opened": []}, ("books",))
        for item in document["journal"]["entries"] if document["format"] == SHOWN and document["journal"] else []:
            slots = item["entry"] if "entry" in item else {key: item["slots"][at]["value"] or None for key, at in (("id", 0), ("admittedMs", 4))}
            known = Entry(slots).known() if "entry" in item else slots["admittedMs"] and int(slots["admittedMs"])
            put(("ids",), int(item["at"]), slots["id"])
            if known is not None:
                put(("order",), int(item["at"]), (known, slots["id"]))
    for within, shelf in shelves.items():
        names = [shelf[at] for at in sorted(shelf)]
        need(len(set(names)) == len(names) and (within == ("ids",) or names == sorted(names)), "Names out of order")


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
            chosen = sorted(pick)
            row["opened"] = [{"at": str(x), "entry": str(own.below[x][1]), "move": str(own.below[x][2]), "side": ("from", "to")[own.below[x][3]]} for x in chosen]
            row["shut"] = [show(x) for x in gaps(own.leaves, chosen)]
        rows.append(row)
    return {"opened": rows, "shut": [show(x) for x in gaps([g.node for g in groups], sorted(picks))]}


def canonical_row(entry):
    row = entry.row
    given = dict(zip(DIMS, entry.at))
    moves = []
    for unit, amount, basis, clears, *ends in entry.moves:
        shown = []
        for end in ends:
            takes = class_of(end[0])[2]
            own = {"account": end[0]}
            for mark, dim, name in zip("pilqaw", DIMS, end[1:]):
                if name != (given[dim] if mark in takes else ""):
                    own[dim] = name or None
            shown.append(own)
        moves.append({"unit": unit, "amount": str(amount), "from": shown[0], "to": shown[1], "basis": basis, "clears": clears or None})
    clock = {key: None if time is None else str(time) for key, time in zip(("effectiveMs", "observedMs", "admittedMs"), entry.clocks)}
    return {"format": "gaiap-ledger/2", "entity": row["entity"], "source": row["source"], "epoch": row["epoch"], "id": entry.id, "kind": entry.kind, **clock,
            "revision": entry.revision, "corrects": entry.corrects or None, "evidence": row["evidence"],
            "at": {dim: name for dim, name in given.items() if name}, "moves": moves}


def seal_number(head):
    fields = ("entity", "source", "epoch", "fromMs", "toMs", "knownByMs", "entries", "postings", "journal", "units", "ledger", "chart", "statement", "prior")
    return sha((FORMAT + "\n" + "".join(f"{key}={head[key] or ''}\n" for key in fields)).encode()).hex()


WEIGHTS = {"asset:cash": ("money", 1), "asset:restricted": ("money", 1), "in:bought": ("goods", -1), "in:given": ("goods", -1), "out:sold": ("goods", -1),
           "out:given": ("goods", -1), "held:custody": ("custody", 1), "held:away": ("custody", -1)}
WEIGHTS.update({code: ("claims", 1) for code in ("asset:receivable", "asset:advance", "asset:lent", "liability:payable", "liability:deposit",
                                                 "liability:unearned", "liability:tax", "liability:borrowed", "liability:interest", "liability:declared")})


def short(account):
    return ":".join(account.split(":")[:2])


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
    chosen = {0, 1, 2, 4, 5, 6, 7} | set(range(HEAD + STEP * len(entry.moves), len(slots)))
    near = lambda at: names or slots[at] in ("", party)
    chosen |= {12} if near(12) else set()
    for step, move in enumerate(entry.moves):
        base = HEAD + STEP * step
        chosen |= {base + 4, base + 11} | {at for at in (base + 10, base + 17) if near(at)}
        if stakes(move, entry.at[5], party) and (fees or not is_fee(move)):
            chosen |= {base, base + 1, base + 2}
    return chosen


def decimal(text, limit):
    need(isinstance(text, str) and text.isdecimal() and text.isascii() and str(int(text)) == text and int(text) < limit, "Not a canonical number")
    return int(text)


def digits(text, size):
    need(isinstance(text, str) and re.fullmatch("[0-9a-f]*", text) and len(text) == 2 * size, "Not a canonical hash")
    return bytes.fromhex(text)


def read_node(row):
    need(isinstance(row, list) and len(row) == 6, "Not a node")
    return digits(row[0], 32), tuple(decimal(x, LIMIT) for x in row[1:])


def check_head(head):
    need(head["format"] == FORMAT and digits(head["seal"], 32).hex() == seal_number(head), "The seal's fields do not give its number")


def check(document):
    if document["format"] == FORMAT:
        check_head(document)
        return {"lines": check_books(document["books"], document, {}), "entries": {}}
    need(document["format"] == SHOWN, "Unknown format")
    need(document["journal"] or document["books"], "Nothing is shown")
    head = document["seal"]
    check_head(head)
    shown = {}
    if document["journal"]:
        opened = []
        for item in document["journal"]["entries"]:
            at = decimal(item["at"], 2 ** 63)
            if "entry" in item:
                entry = Entry(item["entry"])
                need(canonical_row(entry) == item["entry"], "The entry is not written as it was sealed")
                need([entry.row[key] for key in ("entity", "source", "epoch")] == [head[key] for key in ("entity", "source", "epoch")], "Another ledger")
                need(entry.known() <= int(head["knownByMs"]), "Known after the seal")
                shown[at] = (entry, digits(item["key"], 32))
                opened.append((at, leaf(*shown[at])))
            else:
                hashes = [digits(x, 32) if isinstance(x, str) else field(digits(x["salt"], 32), x["value"]) for x in item["slots"]]
                need(len(hashes) == HEAD + STEP * int(item["moves"]) + int(item["evidence"]), "Slots do not fit")
                opened.append((at, entry_leaf(int(item["moves"]), int(item["evidence"]), hashes)))
        whole = rebuild(int(head["entries"]), opened, [read_node(x) for x in document["journal"]["shut"]])
        need(whole == (digits(head["journal"], 32), (int(head["entries"]), int(head["postings"]), 0, 0, 0)), "Not under the seal")
    lines = check_books(document["books"], head, shown) if document["books"] else {}
    return {"lines": lines, "entries": shown}


def check_books(row, head, shown):
    period = int(head["fromMs"]), int(head["toMs"])
    lines, used = {}, set()

    def level(row, kind, path, count):
        names = [child["name"] for child in row["opened"]] if kind >= CELL else []
        need(names == sorted(set(names)), "Names out of order")
        opened = [(decimal(child["at"], 2 ** 63), one(child, kind, path)) for child in row["opened"]]
        return rebuild(count, opened, [read_node(x) for x in row["shut"]])

    def one(child, kind, path):
        if kind < CELL:
            place, step, side = int(child["entry"]), int(child["move"]), ("from", "to").index(child["side"])
            entry, key = shown[place]
            stage = entry.stage(*period)
            need(path_of(entry, step, side, stage) == path and (place, step, side) not in used, "Booked elsewhere")
            used.add((place, step, side))
            return posting(entry, key, place, step, side, stage)
        path = (*path, child["name"])
        parts = decimal(child["parts"], 2 ** 63)
        inner = read_node(child["root"]) if "root" in child else level(child, kind - 1, path, parts)
        need(0 < parts <= inner[1][0], "Too few postings")
        if kind == UNIT:
            need(inner[1][1] == inner[1][2] and inner[1][3] == inner[1][4], "Out of balance")
        if kind == LINE:
            lines[path] = inner[1]
        return group(kind, child["name"], parts, inner)

    whole = level(row, UNIT, (), int(head["units"]))
    need(whole == (digits(head["ledger"], 32), (int(head["postings"]), 0, 0, 0, 0)), "Not the sealed ledger")
    if used:
        need(used == {(at, step, side) for at, (entry, _) in shown.items() for step in range(len(entry.moves)) for side in (0, 1)}, "A posting is missing")
    return lines


def draw(seal, beacon, count, size):
    chosen = []
    for top in range(count - size, count):
        pick = int.from_bytes(sha(b"\x08" + bytes.fromhex(seal) + bytes.fromhex(beacon) + number(top, 8))[:16], "big") % (top + 1)
        chosen.append(top if pick in chosen else pick)
    return sorted(chosen)


def falling(number_of, turns):
    out = 1
    for turn in range(turns):
        out *= number_of - turn
    return out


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
