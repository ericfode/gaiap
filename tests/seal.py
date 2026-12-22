"""Seal, disclose, check, match and sample with the program, against a second reading of the format in plain Python."""

import contextlib
import copy
import functools
import gzip
import hashlib
import itertools
import json
import math
import os
import random
import re
import shlex
import subprocess
import sys
import tempfile
import unittest
import zlib
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import seal_reference as ref

EXAMPLES = ref.ROOT / "examples/seal"
GUIDE = ref.ROOT / "docs/seal.md"
SCHEMA = ref.ROOT / "schema/seal-v1.schema.json"
SECRET = "a secret that only the tests know, 42"
BEACON = hashlib.sha256(b"a value published after the seal").hexdigest()

PUBLISHED = [
    (b"", "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
    (b"abc", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"),
    (b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq", "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1"),
    (b"abcdefghbcdefghicdefghijdefghijkefghijklfghijklmghijklmnhijklmnoijklmnopjklmnopqklmnopqrlmnopqrsmnopqrstnopqrstu",
     "cf5b16a778af8380036ce59e7b0492370b249b11e8f07a51afac45037afee9d1"),
    (b"a" * 1_000_000, "cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0"),
    (bytes.fromhex("d3"), "28969cdfa74a12c82f3bad960b0b000aca2ac329deea5c2328ebc6f2ba9802c1"),
    (bytes.fromhex("11af"), "5ca7133fa735326081558ac312c620eeca9970d1e70a4b95533d956f072d1f98"),
    (bytes.fromhex("b4190e"), "dff2e73091f6c05e528896c4c831b9448653dc2ff043528f6769437bc7b975c2"),
]

WEEK_2 = """
cr asset/cash 130000 47000 1120
cr asset/loans 50000 0 0
cr asset/receivables 0 32500 32000
cr asset/restricted 0 800 800
cr asset/stock 80000 0 34000
cr equity/opening -260000 0 0
cr expense/cost-of-sales 0 30000 0
cr expense/fees 0 320 0
cr expense/freight 0 800 0
cr expense/supplies 0 4000 0
cr later 0 0 0
cr revenue/finance-income 0 0 500
cr revenue/sales 0 0 47000
cr undated 0 700 700
item:plate held/free 60 0 30
item:plate held/with-others 0 20 20
item:plate in/opening -60 0 0
item:plate later 0 0 0
item:plate out/sold 0 30 0
item:water held/free 40 0 8
item:water in/bought -40 0 0
item:water out/used 0 8 0
"""

VEGA_MATCH = """
fill-11 agrees buy-1 v-sell-1 | goods item:water lantern 40 40 | money cr vega 20000 20000
loan-1 differs lend-1,interest-1 v-loan-1 | money cr vega 50000 50000 | claims cr lantern 50500 50000
fill-21 agrees sell-1,fix-1 v-buy-1 | goods item:plate vega 10 10 | money cr lantern 15000 15000
fill-22 differs deliver-1 v-buy-2 | goods item:plate vega 20 20 | claims cr lantern 32000 31500
pay-9 agrees paid-1 v-pay-1 | money cr lantern 32000 32000 | claims cr vega 32000 32000
"""

KESTREL_MATCH = """
ship-7 agrees ship-1,deliver-1 k-take,k-give | custody item:plate kestrel 20 20 | custody item:plate lantern 20 20 | money cr kestrel 800 800
"""

FEW = ["asset:cash", "asset:cash:reserve", "asset:stock", "asset:writedown", "asset:receivable", "liability:borrowed", "equity:opening",
       "revenue:goods", "expense:goods", "expense:fee", "expense:loss"]
KINDS = {"cr": ("asset", "liability", "equity", "revenue", "expense"), "item:plate": ("held", "custody", "in", "out"), "item:water": ("held", "in", "out"),
         "ms": ("time",), "tokens": ("operator",), "metric:visits": ("outcome",), "share:lantern": ("register",)}
ENDS = {unit: [code for code, element, _, _ in ref.CHART if element in kinds] for unit, kinds in KINDS.items()}
NAMES = {"place": ["aurora", "borealis", "treasury"], "item": ["plate", "water"], "lot": ["lot-1", "lot-2", "lot-3"],
         "purpose": ["trade", "guest-water"], "actor": ["pilot-1", "pilot-2"], "party": ["vega", "kestrel", "foundry"]}
BASES = ["observed", "agreed", "allocated", "estimated", "asserted", "unexplained"]
CLOCKS = ("effectiveMs", "observedMs", "admittedMs")


def text_of(rows):
    return "".join(json.dumps(row) + "\n" for row in rows)


def policy_of(entity, period):
    return {"format": "gaiap-policy/1", "entity": entity, "period": dict(zip(("fromMs", "toMs", "knownByMs"), map(str, period)))}


def row_of(identity, moves, times, entity="lantern", kind="post", evidence=(), at=None, corrects=None, revision=1):
    return {"format": "gaiap-ledger/2", "entity": entity, "source": "books", "epoch": "s1", "id": identity, "kind": kind,
            **{key: None if time is None else str(time) for key, time in zip(CLOCKS, times)}, "revision": revision, "corrects": corrects,
            "evidence": list(evidence), "at": at or {}, "moves": moves}


def move_of(unit, amount, start, end, basis="observed", clears=None):
    return {"unit": unit, "amount": str(amount), "from": start if isinstance(start, dict) else {"account": start},
            "to": end if isinstance(end, dict) else {"account": end}, "basis": basis, "clears": clears}


def random_dims(rng, chance):
    return {dim: rng.choice(names + [None]) for dim, names in NAMES.items() if rng.random() < chance}


def random_moves(rng, ends):
    moves = []
    for _ in range(rng.choice([1, 1, 2, 3, 5])):
        unit = rng.choice(list(ends))
        start, end = rng.sample(ends[unit], 2)
        amount = rng.choice([rng.randint(1, 9), rng.randint(1, 10 ** 6), rng.randint(1, 2 ** 63 - 1)])
        moves.append(move_of(unit, amount, {"account": start, **random_dims(rng, 0.2)}, {"account": end, **random_dims(rng, 0.2)}, rng.choice(BASES)))
    return moves


def random_clocks(rng, latest):
    effective, observed, admitted = sorted(rng.randint(0, latest) for _ in range(3))
    clocks = [time if rng.random() < 0.9 else None for time in (effective, observed, admitted)]
    return clocks if any(time is not None for time in clocks) else [None, None, admitted]


def random_rows(rng, count, latest=1000):
    rows, open_ids = [], []
    ends = {unit: rng.sample(codes, min(len(codes), rng.choice([2, 4, 9]))) for unit, codes in ENDS.items()}
    ends["cr"].append("asset:cash:reserve")
    for at in range(count):
        first = rng.choice(open_ids) if open_ids and rng.random() < 0.2 else None
        clocks = random_clocks(rng, latest)
        if first:
            open_ids.remove(first)
            floor = max([int(first[key]) for key in CLOCKS if first[key] is not None])
            clocks = [None if first["effectiveMs"] is None else int(first["effectiveMs"]), None, rng.randint(floor, floor + latest)]
        rows.append(row_of(f"{rng.choice('abcxyz')}-{at}", random_moves(rng, ends), clocks, kind=rng.choice(["buy", "sell", "move"]),
                           evidence=rng.sample([f"ref-{n}" for n in range(9)], rng.randint(0, 3)), at=random_dims(rng, 0.5),
                           corrects=first and first["id"], revision=first["revision"] + 1 if first else 1))
        open_ids.append(rows[-1])
    if rng.random() < 0.3:
        root = move_of("cr", 900, "equity:unidentified", {"account": "asset:cash", "place": "treasury"}, "unexplained")
        rows += [row_of("found", [root], (5, 6, 7)),
                 row_of("named", [move_of("cr", 400, "revenue:goods", "equity:unidentified", clears="found:0")], (8, 9, 10))]
    rng.shuffle(rows)
    return rows


def random_period(rng, rows):
    known = max(rng.randint(100, 2000), min(ref.Entry(row).known() for row in rows))
    start, end = sorted(rng.randint(0, known) for _ in range(2))
    return start, end, known


def spelled_out(rng, row):
    base = {dim: row["at"].get(dim) for dim in NAMES}
    out = {key: row[key] for key in rng.sample(list(row), len(row))}
    out["at"] = {dim: name for dim, name in base.items() if name is not None or rng.random() < 0.5}
    out["evidence"] = rng.sample(row["evidence"], len(row["evidence"]))
    out["moves"] = []
    for move in row["moves"]:
        ends = {side: {"account": move[side]["account"], **base, **{k: v for k, v in move[side].items() if k != "account"}} for side in ("from", "to")}
        out["moves"].append({key: ends.get(key, move[key]) for key in rng.sample(list(move), len(move))})
    return out


def trial_of(book):
    rows = defaultdict(lambda: [0, 0, 0, 0])
    for entry in book.entries:
        stage = entry.stage(*book.period[:2])
        if stage in ("later", "undated"):
            continue
        for unit, amount, _, _, start, end in entry.moves:
            for sign, side in ((-1, start), (1, end)):
                row = rows[side[0], unit]
                row[3] += 1
                if stage == "before":
                    row[0] += sign * amount
                else:
                    row[1 if sign > 0 else 2] += amount
    out = []
    for (account, unit), (opening, debits, credits, count) in sorted(rows.items()):
        element, line, _ = ref.class_of(account)
        out.append({"account": account, "unit": unit, "element": element, "line": line, "opening": str(opening), "debits": str(debits),
                    "credits": str(credits), "closing": str(opening + debits - credits), "count": str(count), "entries": []})
    return out


def statement_of(book):
    return {"format": "gaiap-statement/1", **dict(zip(("entity", "source", "epoch"), book.scope)),
            "period": dict(zip(("fromMs", "toMs", "knownByMs"), map(str, book.period))), "trial": trial_of(book)}


def small_moves(rng):
    return [move_of("cr", rng.randint(1, 9999), *rng.sample(FEW, 2)) for _ in range(rng.randint(1, 3))]


def small_book(rng, count=9, period=(300, 700, 1000), **changes):
    rows = [row_of(f"e{at}", small_moves(rng), (100 * at, 100 * at, 100 * at + 1), evidence=[f"ref-{at}"], at={"place": "aurora", "party": "vega"})
            for at in range(count)]
    return changes.pop("kind", ref.Book)(rows, SECRET, period, **changes)


def commands():
    for block in re.findall(r"```sh\n(.*?)```", GUIDE.read_text(), re.S):
        for line in block.replace("\\\n", " ").splitlines():
            words = shlex.split(line)
            if words[:2] == ["gaiap", "seal"]:
                place = words.index(">") if ">" in words else len(words)
                yield words[1:place], words[place + 1] if place < len(words) else None


def table(start):
    lines = GUIDE.read_text().splitlines()
    first = next(at for at, line in enumerate(lines) if line.startswith(start))
    rows = itertools.takewhile(lambda line: line.startswith("|"), lines[first + 2:])
    return [[cell.strip().replace("\\|", "|") for cell in re.split(r"(?<!\\)\|", row)[1:-1]] for row in rows]


def drawn_rows():
    rows = []
    for draw, view, what in (("draw.json", "auditor-sees.json", "entries"), ("draw-sales.json", "auditor-sales.json", "centi-credits of sales")):
        own = json.loads((EXAMPLES / draw).read_text())
        shown = json.loads((EXAMPLES / view).read_text())["journal"]["entries"]
        rows.append([f"{own['size']} of {own['among']} {what}", ", ".join(own["drawn"]), ", ".join(f"`{row['entry']['id']}`" for row in shown)])
    return rows


def example_period(name):
    own = json.loads((EXAMPLES / name).read_text())["period"]
    return tuple(int(own[key]) for key in ("fromMs", "toMs", "knownByMs"))


def example_book(journal, policy, secret):
    rows = (EXAMPLES / journal).read_text().splitlines()
    return ref.Book(rows, (EXAMPLES / secret).read_text(), example_period(policy))


def example_files():
    first = example_book("journal.ndjson", "week-1.policy.json", "lantern.secret").document()
    lantern = example_book("journal.ndjson", "policy.json", "lantern.secret")
    statement = (EXAMPLES / "statement.json").read_bytes()
    seal = lantern.document(statement, first)
    head = {key: seal[key] for key in lantern.head(statement, first)}
    out = {"week-1.seal.json": first, "seal.json": seal}
    facing = lambda book, party: [at for at, entry in enumerate(book.entries) if party in {entry.at[5], *(end[6] for move in entry.moves for end in move[4:])}]
    for name in ("vega", "kestrel"):
        other = example_book(f"{name}.journal.ndjson", f"{name}.policy.json", f"{name}.secret")
        own = other.document()
        names = name == "kestrel"
        out[f"{name}.seal.json"] = own
        out[f"{name}-sees.json"] = lantern.disclose(head, facing(lantern, name), face=name, names=names)
        out[f"{name}-shows.json"] = other.disclose(other.head(), facing(other, "lantern"), face="lantern", names=names)
    out["lender-sees.json"] = lantern.disclose(head, lines=["cr|asset/cash", "cr|asset/loans"])
    for file, view, by in (("draw.json", "auditor-sees.json", "entries"), ("draw-sales.json", "auditor-sales.json", "cr|revenue/sales")):
        among = len(lantern.entries) if by == "entries" else sum(row[-1] for row in lantern.amounts(by))
        drawn = ref.draw(seal["seal"], BEACON, among, ref.smallest_sample(among, (1, 4), (4, 5)))
        out[file] = {"format": "gaiap-draw/1", "seal": seal["seal"], "beacon": BEACON, "by": by, "since": None, "among": str(among), "share": "1/4",
                     "atLeastFalse": str(-(-among // 4)), "confidence": "4/5", "size": str(len(drawn)), "drawn": [str(at) for at in drawn]}
        out[view] = lantern.disclose(head, drawn if by == "entries" else [at for at, _, _ in lantern.holders(by, drawn)], postings=True)
    return {name: ref.dump(document) for name, document in out.items()}


class Case(unittest.TestCase):
    maxDiff = 2000

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.rng = random.Random(self.id())

    def save(self, name, content):
        path = self.folder / name
        path.write_bytes(content if isinstance(content, bytes) else content.encode() if isinstance(content, str) else ref.dump(content).encode())
        return path

    def tell(self, *args, folder=None):
        return subprocess.run([BIN, "seal", *map(str, args)], capture_output=True, cwd=folder)

    def ask(self, *args, folder=None):
        done = self.tell(*args, folder=folder)
        self.assertEqual(done.returncode, 0, done.stderr.decode())
        return done.stdout.decode()

    def refuse(self, why, *args):
        done = self.tell(*args)
        self.assertEqual((done.returncode, done.stdout), (1, b""), args)
        self.assertTrue(done.stderr.startswith(b"GAIAP: "), done.stderr)
        self.assertIn(why, done.stderr.decode())

    def books(self, rows, period, name="book"):
        entity = rows[0]["entity"]
        return self.save(f"{name}.ndjson", text_of(rows)), self.save(f"{name}.policy.json", policy_of(entity, period)), "--secret", self.save("secret", SECRET)

    def seal(self, rows, period, *more, name="book"):
        return self.ask(*self.books(rows, period, name), *more)

    def refuse_all(self, variants, *more, size=400):
        batches = [variants[at:at + size] for at in range(0, len(variants), size)]
        with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
            accepted = [name for part in pool.map(lambda x: self.accepted(*x, more), enumerate(batches)) for name in part]
        self.assertEqual(accepted, [])

    def accepted(self, number, batch, more):
        folder = Path(tempfile.mkdtemp(dir=self.folder))
        paths = {str(folder / f"{at}.json"): name for at, (name, _) in enumerate(batch)}
        for path, (_, content) in zip(paths, batch):
            Path(path).write_bytes(content)
        done = self.tell("--check", *paths, *more)
        if len(batch) == 1:
            return [] if done.returncode == 1 and done.stderr.startswith(b"GAIAP: ") else [batch[0][0]]
        head, *lines = done.stderr.decode(errors="replace").splitlines() or [""]
        refused = {line.split(": ")[0] for line in lines}
        if done.returncode != 1 or not re.fullmatch(rf"GAIAP: \d+ of {len(batch)} files are refused", head):
            return [f"batch {number}: {head}"]
        for path in paths:
            Path(path).unlink()
        return [name for path, name in paths.items() if path not in refused]


class Hashing(Case):
    def test_published_vectors(self):
        paths = [self.save(f"vector-{at}", message) for at, (message, _) in enumerate(PUBLISHED)]
        self.assertEqual(self.ask("--hash", *paths), "".join(f"{digest}  {path}\n" for path, (_, digest) in zip(paths, PUBLISHED)))

    def test_random_lengths(self):
        lengths = [*range(300), *(self.rng.randint(300, 70_000) for _ in range(150)), 9_000_001]
        contents = [self.rng.randbytes(length) for length in lengths]
        paths = [self.save(f"random-{at}", content) for at, content in enumerate(contents)]
        self.assertEqual(self.ask("--hash", *paths), "".join(f"{hashlib.sha256(content).hexdigest()}  {path}\n" for content, path in zip(contents, paths)))


def packed(content, level=6, strategy=zlib.Z_DEFAULT_STRATEGY, flags=0, extra=b"\x05\x00\x01\x02\x03\x04\x05", name=b"journal\0", note=b"nightly\0"):
    head = b"\x1f\x8b\x08" + bytes([flags]) + b"\0\0\0\0\0\xff"
    head += (extra if flags & 4 else b"") + (name if flags & 8 else b"") + (note if flags & 16 else b"")
    if flags & 2:
        head += (zlib.crc32(head) & 0xffff).to_bytes(2, "little")
    engine = zlib.compressobj(level, zlib.DEFLATED, -15, 9, strategy)
    return head + engine.compress(content) + engine.flush() + zlib.crc32(content).to_bytes(4, "little") + (len(content) % 2 ** 32).to_bytes(4, "little")


class Unpacking(Case):
    def unpacked(self, data, name="file.gz"):
        return self.ask("--unpack", self.save(name, data))

    def test_every_way_to_pack(self):
        words = ["water", "plate", "aurora", "borealis", "\n", "42", "0" * 40]
        for size in (0, 1, 2, 70, 300, 5_000, 200_000):
            content = "".join(self.rng.choice(words) for _ in range(size)).encode()
            for level, strategy in ((0, zlib.Z_DEFAULT_STRATEGY), (1, zlib.Z_DEFAULT_STRATEGY), (9, zlib.Z_DEFAULT_STRATEGY), (6, zlib.Z_FIXED),
                                    (6, zlib.Z_HUFFMAN_ONLY), (6, zlib.Z_RLE)):
                self.assertEqual(self.unpacked(packed(content, level, strategy)).encode(), content)
            self.assertEqual(self.unpacked(gzip.compress(content)).encode(), content)

    def test_headers_and_members(self):
        parts = [f"part {flags}\n".encode() for flags in range(32)]
        for flags, part in enumerate(parts):
            self.assertEqual(self.unpacked(packed(part, flags=flags)).encode(), part)
        self.assertEqual(self.unpacked(b"".join(packed(part, flags=flags) for flags, part in enumerate(parts))).encode(), b"".join(parts))

    def test_broken_files(self):
        whole = packed(b"one journal line, one journal line, one more\n", flags=2 | 8)
        content = zlib.decompress(whole, 31)
        for size in range(len(whole)):
            self.refuse("", "--unpack", self.save("cut.gz", whole[:size]))
        self.refuse("Bytes after the end", "--unpack", self.save("longer.gz", whole + bytes(20)))
        self.refuse("Reserved gzip flags", "--unpack", self.save("flags.gz", packed(b"x", flags=32)))
        padding = len(whole) - 9
        for at in range(8 * len(whole)):
            changed = bytearray(whole)
            changed[at // 8] ^= 1 << at % 8
            done = self.tell("--unpack", self.save("changed.gz", bytes(changed)))
            if at // 8 == padding and done.returncode == 0:
                self.assertEqual(done.stdout, content)
            else:
                self.assertEqual(done.returncode, 1, f"bit {at} changes unseen")

    def test_a_packed_journal_is_the_same_journal(self):
        rows = random_rows(self.rng, 12)
        period = random_period(self.rng, rows)
        plain = self.seal(rows, period)
        journal, *rest = self.books(rows, period)
        self.assertEqual(self.ask(self.save("book.ndjson.gz", gzip.compress(journal.read_bytes())), *rest), plain)


class Sealing(Case):
    def test_random_journals(self):
        for turn in range(120):
            rows = random_rows(self.rng, self.rng.choice([1, 2, 3, 5, 8, 13, 24]))
            period = random_period(self.rng, rows)
            book = ref.Book(rows, SECRET, period)
            opened = ["cr"] if turn % 2 else ["cr", "all"]
            seal = self.seal(rows, period, *(["--open", "all"] if "all" in opened else []))
            self.assertEqual(seal, ref.dump(book.document(opened=opened)))
            ref.check(json.loads(seal))
            files = ["--from", self.folder / "book.ndjson", "--seal", self.save("seal.json", seal), "--secret", self.folder / "secret"]
            places = self.rng.sample(range(len(book.entries)), self.rng.randint(1, len(book.entries)))
            ids = [book.entries[at].id for at in places]
            for postings in (False, True):
                shown = self.ask("--disclose", *ids, *(["--postings"] if postings else []), *files)
                self.assertEqual(shown, ref.dump(book.disclose(book.head(), places, postings=postings)))
                ref.check(json.loads(shown))
            unit = self.rng.choice(book.units)
            line = self.rng.choice(unit.below)
            cell = self.rng.choice(line.below)
            path = f"{unit.name}|{cell.name}"
            self.assertEqual(self.ask("--disclose", "--cell", path, *files), ref.dump(book.disclose(book.head(), cells=[path])))
            path = f"{unit.name}|{line.name}"
            shown = self.ask("--disclose", ids[0], "--line", path, *files)
            self.assertEqual(shown, ref.dump(book.disclose(book.head(), places[:1], lines=[path])))
            checked = json.loads(self.ask("--check", self.save("shown.json", shown), "--seal", self.folder / "seal.json"))
            self.assertEqual([row["cell"] if "cell" in row else "|".join([row["account"], *(row[dim] or "" for dim in ref.DIMS)]) for row in checked["cells"]],
                             [below.name for below in line.below])

    def test_two_exporters_agree(self):
        for _ in range(40):
            rows = random_rows(self.rng, 9)
            period = random_period(self.rng, rows)
            others = [spelled_out(self.rng, row) for row in self.rng.sample(rows, len(rows))]
            others += self.rng.sample(others, 2)
            self.assertEqual(self.seal(rows, period), self.seal(others, period, name="other"))

    def test_an_old_journal_seals_as_its_moves(self):
        line = lambda at, account, delta: {"unit": "cr", "line": at, "account": account, "delta": str(delta), "basis": "observed", "clears": None}
        old = row_of("sale", [], (1, 2, 3))
        old = {**{key: value for key, value in old.items() if key not in ("kind", "at", "moves")}, "format": "gaiap-ledger/1",
               "legs": [line(1, "asset:cash", 580), line(2, "expense:fee", 20), line(3, "revenue:goods", -600)]}
        new = row_of("sale", [move_of("cr", 580, "revenue:goods", "asset:cash"), move_of("cr", 20, "revenue:goods", "expense:fee")], (1, 2, 3))
        self.assertEqual(self.seal([old], (0, 9, 9)), self.seal([new], (0, 9, 9)))

    def test_canonical_text(self):
        rows = random_rows(self.rng, 8)
        journal = self.save("book.ndjson", text_of(rows))
        listed = [ref.Entry(row) for row in rows]
        listed.sort(key=lambda entry: (entry.known(), entry.id))
        scope = ["lantern", "books", "s1"]
        self.assertEqual(self.ask("--canon", journal), "".join(f"{ref.sha(e.text(scope).encode()).hex()}  {e.id}\n" for e in listed))
        self.assertEqual(self.ask("--canon", journal, listed[0].id), listed[0].text(scope))

    def test_what_cannot_be_sealed(self):
        rows = [row_of("one", [move_of("cr", 5, "revenue:goods", "asset:cash")], (1, 1, 1))]
        journal, policy, key, secret = self.books(rows, (0, 9, 9))
        self.refuse("nowhen: no time says when it was known", self.save("timeless.ndjson", text_of(rows + [{**rows[0], "id": "nowhen", **dict.fromkeys(CLOCKS)}])), policy, key, secret)
        self.refuse("--secret is missing", journal, policy)
        self.refuse("at least 32 characters", journal, policy, key, self.save("short", "too short to be a secret"))
        self.refuse("The journal is about lantern and the policy about vega", journal, self.save("vega", policy_of("vega", (0, 9, 9))), key, secret)
        self.refuse("No entry was known by 0", journal, self.save("early", policy_of("lantern", (0, 0, 0))), key, secret)
        self.refuse("The sealed books hold no unit item:gold", journal, policy, key, secret, "--open", "item:gold")
        self.refuse("Use one of", journal, policy, key, secret, "--loud")
        self.refuse("Use one of", journal, policy, key, secret, key, secret)
        self.refuse("Use one of", journal)
        seal = self.save("seal.json", self.ask(journal, policy, key, secret))
        files = ["--from", journal, "--seal", seal, "--secret", secret]
        self.refuse("The seal holds no entry two", "--disclose", "two", *files)
        self.refuse("The sealed books hold no item:gold", "--disclose", "--line", "item:gold|held/free", *files)
        self.refuse("The sealed books hold no cr|asset:cash|moon|||||", "--disclose", "--cell", "cr|asset:cash|moon|||||", *files)
        self.refuse("No sealed entry names vega", "--disclose", "--face", "vega", *files)
        self.refuse("do not give that seal", "--disclose", "one", "--from", journal, "--seal", seal, "--secret", self.save("other", SECRET + "!"))
        changed = text_of([{**rows[0], "evidence": ["later-thought"]}])
        self.refuse("do not give that seal", "--disclose", "one", "--from", self.save("changed.ndjson", changed), "--seal", seal, "--secret", secret)


class Totals(Case):
    def test_the_seal_carries_the_statement(self):
        for _ in range(25):
            rows = random_rows(self.rng, 12)
            period = random_period(self.rng, rows)
            book = ref.Book(rows, SECRET, period)
            statement = statement_of(book)
            raw = ref.dump(statement).encode()
            path = self.save("statement.json", raw)
            seal = self.seal(rows, period, "--statement", path)
            self.assertEqual(seal, ref.dump(book.document(raw)))
            checked = json.loads(self.ask("--check", self.save("seal.json", seal), "--statement", path))
            self.assertIn("statement", checked["checked"])
            self.assertEqual(checked["units"], {"sealed": str(len(book.units)), "opened": [unit.name for unit in book.units], "closed": "0", "closedPostings": "0"})
            for unit in book.units:
                fewer = book.document(raw)
                fewer["books"] = ref.books(book.units, {at: {line: {} for line in range(len(other.below))} for at, other in enumerate(book.units) if other is not unit})
                path_of_fewer = self.save("fewer.json", fewer)
                self.refuse(f"1 of {len(book.units)} units stay closed", "--check", path_of_fewer, "--statement", path)
                told = json.loads(self.ask("--check", path_of_fewer))["units"]
                self.assertEqual((told["closed"], told["closedPostings"]), ("1", str(unit.inner[1][0])))
            lines = defaultdict(lambda: [0, 0, 0])
            for row in statement["trial"]:
                for at, key in enumerate(("opening", "debits", "credits")):
                    lines[row["unit"], f"{row['element']}/{row['line']}"][at] += int(row[key])
            shown = {(row["unit"], row["line"]): [int(row[key]) for key in ("opening", "in", "out")] for row in checked["lines"]}
            self.assertEqual({key: value for key, value in shown.items() if key[1] not in ("later", "undated")}, dict(lines))

    def test_a_statement_with_other_totals(self):
        book = small_book(self.rng)
        good = statement_of(book)
        variants = [("another period", {**good, "period": {**good["period"], "toMs": "701"}}, "differ in toMs"),
                    ("another epoch", {**good, "epoch": "s2"}, "differ in epoch"),
                    ("a unit the books lack", {**good, "trial": good["trial"] + [{**good["trial"][0], "unit": "item:gold"}]}, "item:gold asset/cash: the statement says opening")]
        for at, row in enumerate(good["trial"]):
            put = lambda **new: {**good, "trial": [{**row, **new} if other is row else other for other in good["trial"]]}
            up = lambda key, by=1: str(int(row[key]) + by)
            variants.append((f"without row {at}", {**good, "trial": good["trial"][:at] + good["trial"][at + 1:]}, "the statement says opening"))
            for key, turn in (("opening", 1), ("debits", 1), ("credits", -1)):
                variants.append((f"row {at} {key}", put(**{key: up(key), "closing": up("closing", turn)}), "the statement says opening"))
                variants.append((f"row {at} {key} alone", put(**{key: up(key)}), "is not its opening + in - out"))
            variants.append((f"row {at} closing", put(closing=up("closing")), "is not its opening + in - out"))
            variants.append((f"row {at} another account", put(account=next(code for code, element, line, _ in ref.CHART if (element, line) != (row["element"], row["line"]))), "the statement puts it in"))
            variants.append((f"row {at} no such account", put(account="x" + row["account"]), "outside the standard chart"))
        for name, statement, why in variants:
            with self.subTest(name):
                raw = ref.dump(statement).encode()
                self.refuse(why, "--check", self.save("seal.json", book.document(raw)), "--statement", self.save("statement.json", raw))
        self.save("seal.json", book.document(ref.dump(good).encode()))
        self.ask("--check", self.folder / "seal.json", "--statement", self.save("good.json", good))
        packed = self.save("good.json.gz", gzip.compress(ref.dump(good).encode()))
        self.ask("--check", self.folder / "seal.json", "--statement", packed)
        self.assertEqual(self.seal([entry.row for entry in book.entries], book.period, "--statement", packed), (self.folder / "seal.json").read_text())
        self.refuse("does not name this statement", "--check", self.folder / "seal.json", "--statement", self.save("spaced.json", json.dumps(good)))

    def test_a_seal_made_with_another_chart(self):
        book = small_book(self.rng)
        good = statement_of(book)
        rows = good["trial"]
        misplaced = {**good, "trial": [{**rows[0], "line": "sundries"}, *rows[1:]]}
        shown = book.disclose(book.head(), [3])
        shown["journal"]["entries"][0]["entry"]["kind"] = "gift"
        for chart in (ref.CHART_PRINT.hex(), hashlib.sha256(b"another chart").hexdigest()):
            hint = "" if chart == ref.CHART_PRINT.hex() else ". The seal was made with another chart of accounts"
            under = lambda own: {**own, "seal": ref.seal_number(own)}
            for statement in (good, misplaced):
                raw = ref.dump(statement).encode()
                done = self.tell("--check", self.save("seal.json", under({**book.document(raw), "chart": chart})), "--statement", self.save("statement.json", raw))
                if statement is good:
                    self.assertEqual("chart" in json.loads(done.stdout)["checked"], not hint)
                else:
                    self.assertTrue(done.stderr.decode().endswith(f"in asset/sundries, the chart in {rows[0]['element']}/{rows[0]['line']}{hint}\n"), done.stderr)
            done = self.tell("--check", self.save("shown.json", {**shown, "seal": under({**shown["seal"], "chart": chart})}))
            self.assertTrue(done.stderr.decode().endswith(f"not under the seal at the stated places{hint}\n"), done.stderr)

    def test_the_program_closes_and_seals_the_same_books(self):
        journal, policy = EXAMPLES / "journal.ndjson", EXAMPLES / "policy.json"
        done = subprocess.run([BIN, "close", journal, policy], capture_output=True)
        if done.returncode:
            self.assertIn(b"close is not built yet", done.stderr)
            self.skipTest("this program has no close")
        book = example_book("journal.ndjson", "policy.json", "lantern.secret")
        fields = ("unit", "element", "line", "opening", "debits", "credits", "closing")
        told = lambda rows: sorted(tuple(row[key] for key in fields) for row in rows if any(row[key] != "0" for key in fields[3:]))
        self.assertEqual(told(json.loads(done.stdout)["trial"]), told(trial_of(book)))
        path = self.save("statement.json", done.stdout)
        seal = self.save("seal.json", self.ask(journal, policy, "--secret", EXAMPLES / "lantern.secret", "--statement", path))
        self.ask("--check", seal, "--statement", path)


class Chains(Case):
    def test_each_seal_continues_the_one_before(self):
        for _ in range(20):
            rows = random_rows(self.rng, 20)
            times = sorted(ref.Entry(row).known() for row in rows)
            cuts = sorted(self.rng.sample(range(times[0], 2001), 3))
            prior, files = None, []
            for number, known in enumerate(cuts):
                period = (0, known, known)
                more = ["--prior", files[-1]] if files else []
                seal = self.seal(rows, period, *more)
                self.assertEqual(seal, ref.dump(ref.Book(rows, SECRET, period).document(prior=prior)))
                prior = json.loads(seal)
                files.append(self.save(f"seal-{number}.json", seal))
                self.ask("--check", files[-1], *more)
            self.refuse("names another prior seal", "--check", files[2], "--prior", files[0])

    def test_the_past_cannot_change(self):
        book = small_book(self.rng, period=(0, 500, 500))
        first = book.document()
        path = self.save("first.json", first)
        rows = [json.loads(json.dumps(entry.row)) for entry in small_book(random.Random(self.id())).entries]
        self.assertEqual(ref.Book(rows, SECRET, (0, 500, 500)).document(), first)
        lies = {"an old entry changed": [{**row, "evidence": ["another"]} if row["id"] == "e2" else row for row in rows],
                "an old entry dropped": [row for row in rows if row["id"] != "e2"],
                "an old entry added": rows + [{**rows[1], "id": "e1a"}]}
        for name, changed in lies.items():
            with self.subTest(name):
                self.refuse("does not start with the journal under the prior seal", *self.books(changed, (0, 900, 900)), "--prior", path)
                forged = ref.Book(changed, SECRET, (0, 900, 900))
                self.refuse("does not start with", "--check", self.save("forged.json", forged.document(prior=first)), "--prior", path)
        honest = ref.Book(rows, SECRET, (0, 900, 900)).document(prior=first)
        self.ask("--check", self.save("honest.json", honest), "--prior", path)
        for at in range(len(honest["growth"])):
            shorter = {**honest, "growth": honest["growth"][:at] + honest["growth"][at + 1:]}
            self.refuse("does not start with", "--check", self.save("shorter.json", shorter), "--prior", path)
        self.refuse("carries growth nodes", "--check", self.save("bare.json", {**honest, "growth": None}))
        later = small_book(random.Random(self.id()), period=(0, 900, 900)).document()
        self.refuse("holds more entries", *self.books(rows, (0, 500, 500)), "--prior", self.save("later.json", later))
        self.refuse("knew more", "--check", self.save("back.json", ref.Book(rows, SECRET, (0, 850, 850)).document(prior=later)), "--prior", self.folder / "later.json")
        strange = [{**row, "epoch": "s2"} for row in rows]
        self.refuse("about other books", *self.books(strange, (0, 900, 900)), "--prior", path)

    def test_an_entry_known_before_the_last_seal(self):
        row = lambda name, known: row_of(name, [move_of("cr", 5, "revenue:goods", CASH)], (known, known, known), at={"party": "vega"})
        rows, late = [row("a", 10), row("b", 20), row("c", 30)], [row("d", 60), row("late", 25)]
        old = ref.Book(rows, SECRET, (0, 50, 50)).document()
        prior = self.save("old.json", old)
        as_listed = lambda entries: entries
        def seen(book, place, *more, **how):
            seal = self.save("new.json", book.document(prior=old))
            self.ask("--check", seal, "--prior", prior)
            shown = self.save("shown.json", book.disclose(book.head(prior=old), [place], postings=not how, **how))
            self.ask("--check", shown, "--seal", seal)
            return ("--check", shown, "--seal", seal, *more)
        draw = ["--since", prior, "--beacon", BEACON, "--share", "1/9", "--confidence", "1/9"]
        forged = ref.Book(rows + late, SECRET, (50, 100, 100), order=as_listed)
        for how in ({}, {"face": "vega"}):
            self.refuse("late: known at 25, says the entry, but the last seal, cut at 50, does not hold it", *seen(forged, 4, "--prior", prior, **how))
            self.ask(*seen(forged, 3, "--prior", prior, **how))
        self.refuse("late: known at 25", *seen(forged, 4, *draw))
        old = ref.Book([row("a", 10), row("b", 20), row("soon", 70)], SECRET, (0, 50, 50), order=as_listed).document()
        prior = self.save("old.json", old)
        after = ref.Book([row("a", 10), row("b", 20), row("soon", 70), row("e", 80)], SECRET, (50, 100, 100))
        self.refuse("soon: known at 70, says the entry, but the last seal, cut at 50, holds it already", *seen(after, 2, "--prior", prior))

    def test_a_statement_follows_the_one_under_the_last_seal(self):
        rows = [row_of(f"e{at}", small_moves(self.rng), (100 * at,) * 3) for at in range(9)]
        book = lambda period: ref.Book(rows, SECRET, period)
        week = lambda number: (200 * number - 200, 200 * number, 200 * number + 50)
        naming = lambda own, last: {**statement_of(own), "rules": {"prior": last and {"statement": "sha256:" + hashlib.sha256(last).hexdigest(), "status": "final"}}}
        raw = lambda statement: ref.dump(statement).encode()
        first = raw(statement_of(book(week(1))))
        invented = raw({**statement_of(book(week(1))), "status": "final"})
        sealed = self.save("week-1.json", book(week(1)).document(first))
        journal, secret = self.save("journal.ndjson", text_of(rows)), self.save("secret", SECRET)
        def outcome(period, last, prior):
            statement = raw(naming(book(period), last))
            document = book(period).document(statement, json.loads(Path(prior).read_text()))
            paths = "--statement", self.save("statement.json", statement), "--prior", prior
            made = self.tell(journal, self.save("policy.json", policy_of("lantern", period)), "--secret", secret, *paths)
            done = self.tell("--check", self.save("seal.json", document), *paths)
            self.assertEqual(made.returncode, done.returncode)
            if done.returncode:
                self.assertEqual(made.stderr, done.stderr)
                return done.stderr.decode()
            self.assertEqual(made.stdout.decode(), ref.dump(document))
            return json.loads(done.stdout)["prior"]["statement"]
        self.assertIs(outcome(week(2), first, sealed), True)
        self.assertIsNone(outcome(week(2), None, sealed))
        self.assertIn("as the one before it, but the last seal was made with sha256:" + hashlib.sha256(first).hexdigest(), outcome(week(2), invented, sealed))
        self.assertIs(outcome(week(3), invented, sealed), False)
        self.assertIsNone(outcome(week(2), first, self.save("bare.json", book(week(1)).document())))
        second = self.save("week-2.json", book(week(2)).document(raw(naming(book(week(2)), first)), json.loads(sealed.read_text())))
        again = (*week(1)[:2], week(2)[2] + 100)
        self.assertIs(outcome(again, first, second), False)

    def test_what_a_closed_period_says_now(self):
        changed = 0
        for turn in range(40):
            rows = random_rows(self.rng, self.rng.randint(5, 40))
            earliest = min(ref.Entry(row).known() for row in rows)
            first, second = sorted(self.rng.randint(earliest, 2000) for _ in range(2))
            middle, end = sorted((self.rng.randint(0, first), self.rng.randint(0, second)))
            apart = self.rng.random() < 0.2
            books = [ref.Book(rows, SECRET, period) for period in ((0, middle, first), (middle + apart, end + apart, second))]
            opened = [tuple(self.rng.sample([unit.name for unit in book.units], self.rng.randint(1, len(book.units)))) for book in books]
            prior = books[0].document(opened=opened[0])
            files = [self.save("prior.json", prior), self.save("now.json", books[1].document(prior=prior, opened=opened[1]))]
            known = [set(names) if len(names) < len(book.units) else None for names, book in zip(opened, books)]
            compared = sorted(unit for unit in {*opened[0], *opened[1]} if all(names is None or unit in names for names in known))
            closed, opens = defaultdict(int), defaultdict(int)
            for book, sums, key in ((books[0], closed, "closing"), (books[1], opens, "opening")):
                for row in trial_of(book):
                    if row["unit"] in compared:
                        sums[row["unit"], f"{row['element']}/{row['line']}"] += int(row[key])
            restated = [{"unit": at[0], "line": at[1], "closed": str(closed[at]), "opens": str(opens[at])} for at in sorted({*closed, *opens}) if closed[at] != opens[at]]
            told = json.loads(self.ask("--check", files[1], "--prior", files[0]))["prior"]
            self.assertEqual(told, {"seal": prior["seal"], "entries": prior["entries"], "adjoins": not apart, "compared": compared, "restated": None if apart else restated, "statement": None})
            changed += bool(restated)
        self.assertGreater(changed, 10)


class EveryBit(Case):
    def variants(self, content):
        out = []
        for at in range(8 * len(content)):
            changed = bytearray(content)
            changed[at // 8] ^= 1 << at % 8
            out.append((f"bit {at % 8} of byte {at // 8}, near {content[max(0, at // 8 - 20):at // 8 + 20]}", bytes(changed)))
        return out

    def rows(self):
        water = move_of("cr", 6000, "revenue:goods", {"account": "asset:cash", "place": "treasury"})
        return [row_of("open", [move_of("cr", 90000, "equity:opening", {"account": "asset:cash", "place": "treasury"})], (0, 0, 1)),
                row_of("sale", [water], (5, 5, 6), kind="sell", evidence=["fill-1"], at={"party": "vega"})]

    def test_a_disclosed_entry_with_its_postings(self):
        journal, policy, *secret = self.books(self.rows(), (2, 8, 9))
        seal = self.save("seal.json", self.ask(journal, policy, *secret))
        shown = self.ask("--disclose", "sale", "--postings", "--from", journal, "--seal", seal, *secret)
        self.refuse_all(self.variants(shown.encode()))

    def test_a_face_and_a_seal_with_its_prior(self):
        journal, policy, *secret = self.books(self.rows(), (2, 8, 9))
        first = self.save("first.json", self.ask(journal, self.save("first", policy_of("lantern", (0, 2, 2))), *secret))
        seal = self.save("seal.json", self.ask(journal, policy, *secret, "--prior", first))
        shown = self.ask("--disclose", "sale", "--face", "vega", "--from", journal, "--seal", seal, *secret)
        self.refuse_all(self.variants(shown.encode()))
        self.refuse_all(self.variants(seal.read_bytes()), "--prior", first)


class Misfiled(ref.Book):
    def path(self, place, step, side):
        unit, line, cell = super().path(place, step, side)
        if (self.entries[place].id, step, side) == ("e4", 0, 1):
            return unit, "expense/other-costs", "expense:other" + cell[cell.index("|"):]
        return unit, line, cell


class Edited(Case):
    def spots(self, value, at=()):
        yield at, value
        inside = value.items() if isinstance(value, dict) else enumerate(value) if isinstance(value, list) else ()
        for key, own in inside:
            yield from self.spots(own, (*at, key))

    def edit(self, document):
        document = copy.deepcopy(document)
        reach = lambda at: functools.reduce(lambda own, key: own[key], at, document)
        spots = [(at, own) for at, own in self.spots(document) if at]
        way = self.rng.choice(["swap", "drop", "double", "step", "copy", "exchange", "null"])
        if way in ("swap", "drop", "double"):
            rows = self.rng.choice([own for _, own in spots if isinstance(own, list) and len(own) > (way == "swap")])
            if way == "swap":
                first, second = self.rng.sample(range(len(rows)), 2)
                rows[first], rows[second] = rows[second], rows[first]
            else:
                first = self.rng.randrange(len(rows))
                rows[first:first + 1] = [rows[first], copy.deepcopy(rows[first])] if way == "double" else []
            return document
        (*into, key), own = self.rng.choice([(at, own) for at, own in spots if way != "step" or isinstance(own, str) and own.isdigit()])
        if way in ("null", "step"):
            reach(into)[key] = None if way == "null" else str(abs(int(own) + self.rng.choice([-1, 1])))
            return document
        (*other_into, other_key), other = self.rng.choice([(at, value) for at, value in spots if type(value) is type(own) and type(at[-1]) is type(key)])
        own, other = copy.deepcopy(own), copy.deepcopy(other)
        reach(into)[key] = other
        with contextlib.suppress(KeyError, IndexError, TypeError):
            if way == "exchange":
                reach(other_into)[other_key] = own
        return document

    def reading(self, document):
        try:
            ref.check(document)
            ref.beside([document])
            return True
        except (ref.Refused, KeyError, IndexError, TypeError, ValueError, AttributeError):
            return False

    def test_random_edits_of_whole_parts(self):
        verdicts = defaultdict(int)
        for turn in range(150):
            rows = random_rows(self.rng, self.rng.randint(2, 9))
            book = ref.Book(rows, SECRET, random_period(self.rng, rows))
            some = lambda most: self.rng.sample(range(len(book.entries)), self.rng.randint(1, most))
            files = [book.document(opened=("all",)), book.document(), book.disclose(book.head(), some(len(book.entries)), postings=True),
                     book.disclose(book.head(), some(1), face="vega"), book.showing(book.head(), [], [self.rng.choice([spot for spot, _ in book.cells()])])]
            for file in files * 6:
                edited = self.edit(file)
                if edited == file:
                    continue
                done = self.tell("--check", self.save("edited.json", edited))
                self.assertEqual((done.returncode, done.stderr[:7]), (0, b"") if self.reading(edited) else (1, b"GAIAP: "), (done.stderr, edited))
                verdicts[done.returncode] += 1
        self.assertGreater(verdicts[1], 3000)
        self.assertGreater(verdicts[0], 3)


class Inflated(ref.Book):
    def posting(self, place, step, side):
        entry = copy.copy(self.entries[place])
        if entry.id == "e4":
            entry.moves = [(unit, 10 * amount, *rest) for unit, amount, *rest in entry.moves]
        return ref.posting(entry, self.keys[place], place, step, side, self.stages[place])


class Unlisted(ref.Book):
    def listing(self):
        return [(5, 0, side) if place == 4 else (place, step, side) for place, step, side in super().listing()]


class Forgeries(Case):
    def files(self, book, *places, **more):
        return self.save("forged.seal.json", book.document()), self.save("forged.json", book.disclose(book.head(), places, **more))

    def test_an_entry_left_out_of_a_disclosure(self):
        book = small_book(self.rng)
        whole = book.disclose(book.head(), [2, 5, 6], postings=True)
        self.ask("--check", self.save("whole.json", whole))
        for at in range(3):
            fewer = json.loads(json.dumps(whole))
            gone = fewer["journal"]["entries"].pop(at)
            self.refuse("not under the seal at the stated places", "--check", self.save("fewer.json", fewer))
            place = int(gone["at"])
            fewer["journal"]["shut"] = [ref.show(node) for node in ref.gaps(book.leaves, sorted({2, 5, 6} - {place}))]
            self.refuse("which is not disclosed in full", "--check", self.save("closed.json", fewer))

    def test_an_entry_dropped_from_the_journal(self):
        rows = [entry.row for entry in small_book(self.rng).entries]
        book, fewer = ref.Book(rows, SECRET, (300, 700, 1000)), ref.Book(rows[:4] + rows[5:], SECRET, (300, 700, 1000))
        seal, shown = book.document(), fewer.disclose(fewer.head(), [4])
        self.save("seal.json", seal)
        self.refuse("belongs to seal", "--check", self.save("shown.json", shown), "--seal", self.folder / "seal.json")
        self.refuse("not under the seal", "--check", self.save("shown.json", {**shown, "seal": book.head()}))

    def test_a_negative_amount_hidden_in_a_sibling(self):
        limit, plain = ref.LIMIT, ref.posting_sums
        self.addCleanup(setattr, ref, "LIMIT", limit)
        self.addCleanup(setattr, ref, "posting_sums", plain)
        rows = [row_of(f"e{at}", [move_of("cr", 1000 + at, "revenue:goods", CASH)], (at + 1, at + 1, at + 1)) for at in range(8)]
        for hidden in range(8):
            ref.posting_sums = lambda stage, side, amount: (1, 0, 0, limit - 500, 0) if side and amount == 1000 + hidden else plain(stage, side, amount)
            book = Wrapped(rows, SECRET, (0, 9, 9))
            ref.posting_sums = plain
            line = next(line for line in book.units[0].below if line.name == "asset/cash")
            self.assertEqual(line.inner[1][3], sum(1000 + at for at in range(8)) - 1000 - hidden - 500)
            neighbour = hidden ^ 1
            document = book.disclose(book.head(), [neighbour], postings=True)
            self.refuse("or their sums pass 2^128", "--check", self.save("forged.json", document))
        ref.posting_sums = plain
        honest = ref.Book(rows, SECRET, (0, 9, 9))
        document = honest.disclose(honest.head(), [3], postings=True)
        self.ask("--check", self.save("honest.json", document))
        cell = document["books"]["opened"][0]["opened"][0]["opened"][0]
        for sum_shown, why in (("-500", "unsigned decimal"), (str(limit), "unsigned decimal"), ("+5", "Noncanonical"), ("05", "Noncanonical"), (str(limit - 1), "or their sums pass 2^128")):
            cell["shut"][0][4] = sum_shown
            self.refuse(why, "--check", self.save("forged.json", document))

    def test_a_swapped_order(self):
        book = small_book(self.rng)
        swapped = lambda entries: [entries[at] for at in (0, 1, 2, 4, 3, 5, 6, 7, 8)]
        forged = small_book(random.Random(self.id()), order=swapped)
        seal, shown = self.files(forged, 3, 4)
        self.ask("--check", seal)
        self.refuse("e4 and e3 are not in the sealed order", "--check", shown)
        whole = book.disclose(book.head(), [3, 4], postings=True)
        rows = whole["journal"]["entries"]
        rows[0]["at"], rows[1]["at"] = "4", "3"
        self.refuse("", "--check", self.save("places.json", whole))
        rows.reverse()
        self.refuse("not in the sealed order", "--check", self.save("places.json", whole))

    def test_an_entry_known_after_the_seal(self):
        rows = [entry.row for entry in small_book(self.rng).entries]
        rows[-1]["admittedMs"] = "1001"
        seal, shown = self.files(ref.Book(rows, SECRET, (300, 700, 1000), order=lambda entries: entries), 8)
        self.refuse("e8: known after the seal", "--check", shown)

    def test_a_posting_booked_elsewhere(self):
        forged = small_book(self.rng, kind=Misfiled)
        seal, shown = self.files(forged, 4, postings=True)
        self.ask("--check", seal)
        self.refuse("e4: move 0 is booked under cr expense/other-costs expense:other", "--check", shown)
        self.ask("--check", self.save("silent.json", forged.disclose(forged.head(), [4])))
        document = json.loads(shown.read_text())
        honest = small_book(random.Random(self.id()))
        document["books"] = honest.disclose(honest.head(), [4], postings=True)["books"]
        self.refuse("The books do not give the sealed ledger", "--check", self.save("mixed.json", document))

    def test_another_amount_than_the_entry_says(self):
        rows, period = [entry.row for entry in small_book(self.rng).entries], (300, 700, 1000)
        louder = [{**row, "moves": [{**move, "amount": move["amount"] + "0"} for move in row["moves"]]} if row["id"] == "e4" else row for row in rows]
        raw = ref.dump(statement_of(ref.Book(louder, SECRET, period))).encode()
        book = Inflated(rows, SECRET, period)
        head = book.head(raw)
        seal, *told = self.save("seal.json", book.document(raw)), "--statement", self.save("statement.json", raw)
        self.ask("--check", seal, *told)
        for name, how in (("the entry alone", {}), ("a partner's view", {"face": "vega"}), ("another entry", {"postings": True})):
            with self.subTest(name):
                shown = book.disclose(head, [3 if "postings" in how else 4], **how)
                checked = json.loads(self.ask("--check", self.save("shown.json", shown), "--seal", seal, *told))
                self.assertEqual((checked["entries"][0]["belongs"], "postings" in checked["checked"]), ("before", True) if "postings" in how else ("during", False))
        self.refuse("The books do not give the sealed ledger", "--check", self.save("full.json", book.disclose(head, [4], postings=True)), "--seal", seal, *told)

    def test_a_posting_that_is_missing_or_counted_twice(self):
        forged = small_book(self.rng, kind=Unlisted)
        seal, shown = self.files(forged, 5, postings=True)
        self.ask("--check", seal, shown)
        both = forged.disclose(forged.head(), [4, 5])
        both["books"] = json.loads(shown.read_text())["books"]
        self.refuse("e4: the books do not show both ends of move 0", "--check", self.save("both.json", both))
        alone = forged.disclose(forged.head(), [4])
        alone["books"] = both["books"]
        self.refuse("which is not disclosed in full", "--check", self.save("alone.json", alone))
        honest = small_book(random.Random(self.id()))
        document = honest.disclose(honest.head(), [4], postings=True)
        line = document["books"]["opened"][0]["opened"][0]
        post = line["opened"][0]["opened"]
        post.append({**post[0], "at": str(int(post[0]["at"]) + 1)})
        self.refuse("is booked twice", "--check", self.save("twice.json", document))

    def test_a_seal_whose_numbers_do_not_fit(self):
        book = small_book(self.rng)
        seal = book.document()
        def forged(**fields):
            head = {**seal, **fields}
            return self.save("forged.json", {**head, "seal": ref.seal_number(head)})
        self.refuse("do not give its number", "--check", self.save("number.json", {**seal, "entries": "8"}))
        self.refuse("do not give the sealed ledger", "--check", forged(postings=str(int(seal["postings"]) + 2)))
        self.refuse("do not make one tree of 2", "--check", forged(units="2"))
        self.refuse("Impossible period", "--check", forged(fromMs="701"))
        self.refuse("Impossible period", "--check", forged(toMs="1001"))
        self.refuse("Unexpected field note", "--check", forged(note="nothing to see"))
        self.refuse("Expected a gaiap-seal/1", "--check", forged(format="gaiap-seal/2"))
        head = {**book.head(), "entries": "10"}
        shown = book.disclose({**head, "seal": ref.seal_number(head)}, [4])
        self.refuse("not under the seal", "--check", self.save("shown.json", shown))
        lines = seal["books"]["opened"][0]["opened"]
        moved_in, moved_out = 4, 5
        lines[0]["root"][moved_in] = str(int(lines[0]["root"][moved_in]) + 1)
        self.refuse("cr: what moved in is not what moved out", "--check", self.save("sums.json", seal))
        lines[1]["root"][moved_out] = str(int(lines[1]["root"][moved_out]) + 1)
        self.refuse("The books do not give the sealed ledger", "--check", self.save("sums.json", seal))

    def test_two_parts_with_one_name(self):
        rows = [row_of(f"e{at}", [move_of("cr", 10 + at, "revenue:goods", {"account": "asset:cash", "place": "aurora"})], (at, at, at)) for at in range(4)]
        forged = Split(rows, SECRET, (0, 3, 9))
        self.assertEqual([line.name for line in forged.units[0].below], ["asset/cash", "asset/cash", "revenue/sales"])
        self.refuse("Two sealed parts are named asset/cash", "--check", self.save("seal.json", forged.document()))

    def test_a_correction_needs_the_entry_it_corrects(self):
        rows = [entry.row for entry in small_book(self.rng).entries]
        rows.append(row_of("e3-fixed", [move_of("cr", 1, "asset:cash", "expense:fee")], (300, 300, 900), corrects="e3", revision=2))
        book = ref.Book(rows, SECRET, (300, 700, 1000))
        at = [entry.id for entry in book.entries].index("e3-fixed")
        document = book.disclose(book.head(), [at])
        self.ask("--check", self.save("both.json", document))
        self.assertEqual([item["entry"]["id"] for item in document["journal"]["entries"]], ["e3", "e3-fixed"])
        alone = {**document, "journal": {"entries": document["journal"]["entries"][1:], "shut": [ref.show(node) for node in ref.gaps(book.leaves, [at])]}}
        self.refuse("e3-fixed corrects e3, which is not disclosed", "--check", self.save("alone.json", alone))
        original = {**document, "journal": {"entries": document["journal"]["entries"][:1], "shut": [ref.show(node) for node in ref.gaps(book.leaves, [3])]}}
        self.ask("--check", self.save("original.json", original))

    def test_words_that_are_not_sealed(self):
        book = small_book(self.rng)
        document = book.disclose(book.head(), [4], postings=True)
        self.ask("--check", self.save("plain.json", document))
        entry = document["journal"]["entries"][0]["entry"]
        first = entry["moves"][0]
        self.assertNotIn("q", ref.class_of(first["to"]["account"])[2])
        for name, more in (("a pilot at an account that takes none", {"moves": [{**first, "to": {**first["to"], "actor": "pilot-1"}}, *entry["moves"][1:]]}),
                           ("an empty place", {"at": {**entry["at"], "lot": None}}), ("a note", {"note": "approved"})):
            with self.subTest(name):
                shown = {**document["journal"], "entries": [{**document["journal"]["entries"][0], "entry": {**entry, **more}}]}
                self.refuse("Unexpected field note" if "note" in more else "e4: the file says more than was sealed", "--check", self.save("more.json", {**document, "journal": shown}))

    def test_two_entries_with_one_name(self):
        rows = [entry.row for entry in small_book(self.rng).entries]
        twin = Twin(rows, SECRET, (300, 700, 1000))
        self.refuse("Two sealed entries are named e3", "--check", self.save("faces.json", twin.disclose(twin.head(), [3, 4], face="vega")))


    def test_a_second_unit_under_one_name(self):
        sale = lambda at, amount: row_of(f"sale-{at:02}", [move_of("cr", amount, "revenue:goods", CASH)], (1001 + at,) * 3)
        rows, period, path = [sale(at, 10) for at in range(40)] + [sale(40, 50_000)], (1000, 2000, 2000), "cr|revenue/sales"
        book = Doubled(rows, SECRET, period, unit=lambda entry: int(entry.id != "sale-40"))
        self.assertEqual([(unit.name, unit.inner[1]) for unit in book.units], [("cr", (2, 0, 0, 50_000, 50_000)), ("cr", (80, 0, 0, 400, 400))])
        seal = self.save("seal.json", book.opening({0}))
        checked = json.loads(self.ask("--check", seal))
        self.assertEqual(checked["units"], {"sealed": "2", "opened": ["cr"], "closed": "1", "closedPostings": "80"})
        lie = statement_of(ref.Book(rows[40:], SECRET, period))
        raw = ref.dump(lie).encode()
        self.refuse("1 of 2 units stay closed", "--check", self.save("stated.json", book.opening({0}, raw)), "--statement", self.save("statement.json", raw))
        self.refuse("Two sealed parts are named cr", "--check", self.save("both.json", book.opening({0, 1}, raw)), "--statement", self.folder / "statement.json")
        terms = ["--beacon", BEACON, "--share", "1/2", "--confidence", "19/20", "--by", path]
        among = json.loads(self.ask("--draw", seal, *terms))["among"]
        self.assertEqual(among, "50000")
        numbers = ref.draw(book.head()["seal"], BEACON, 400, ref.smallest_sample(400, (1, 2), (19, 20)))
        self.assertGreater(len(numbers), 3)
        lines = [spot for spot, _ in book.cells() if spot[0] == 1]
        for name, answer in (("small sales instead of the large one", book.disclose(book.head(), sorted({number // 10 for number in numbers}), postings=True)),
                             ("other balances", book.showing(book.head(), [], lines)), ("a small sale", book.disclose(book.head(), [5], postings=True))):
            with self.subTest(name):
                shown = self.save("shown.json", answer)
                self.ask("--check", shown)
                self.refuse("Two sealed parts are named cr, here and in the seal or another file", "--check", shown, "--seal", seal)
                self.refuse("Two sealed parts are named cr, here and in the seal or another file", "--check", shown, "--seal", seal, *terms)
                self.refuse("--by needs the file of the seal", "--check", shown, "--seal", book.head()["seal"], *terms)
        honest = self.save("large.json", book.disclose(book.head(), [40], postings=True))
        self.assertEqual({row["entry"] for row in json.loads(self.ask("--check", honest, "--seal", seal, *terms))["found"]}, {"sale-40"})

    def test_a_second_balance_under_one_name(self):
        loan, period = {"account": "asset:lent", "lot": "loan-1", "party": "vega"}, (0, 9, 9)
        rows = [row_of("lend", [move_of("cr", 50_000, CASH, loan)], (1, 1, 1)), row_of("repaid", [move_of("cr", 50_000, loan, CASH)], (2, 2, 2))]
        book = Doubled(rows, SECRET, period, cell=lambda entry, step, side: int(entry.id == "repaid"))
        spots = [spot for spot, _ in book.cells() if book.named(*spot)[1] == "asset/loans"]
        self.assertEqual([book.named(*spot)[2] for spot in spots], ["asset:lent|||loan-1|||vega"] * 2)
        seal = self.save("seal.json", book.opening({0}))
        first, second = (self.save(f"{name}.json", book.showing(book.head(), [], [spot])) for name, spot in zip(("owed", "repaid"), spots))
        told = json.loads(self.ask("--check", first, "--seal", seal))
        self.assertEqual((told["cells"][0]["closing"], told["checked"]), ("50000", ["seal", "chart", "names", "cells"]))
        self.assertEqual(json.loads(first.read_text())["books"]["opened"][0]["opened"][0]["shut"], [ref.show(book.units[0].below[1].below[1].node)])
        self.refuse("Two sealed parts are named asset:lent|||loan-1|||vega, here and in the seal or another file", "--check", first, second, "--seal", seal)
        self.refuse("Two sealed parts are named asset:lent|||loan-1|||vega", "--check", self.save("line.json", book.showing(book.head(), [], spots)))

    def test_files_of_one_seal_fit_together(self):
        verdicts = defaultdict(int)
        for turn in range(320):
            rows = random_rows(self.rng, self.rng.randint(3, 14))
            period = random_period(self.rng, rows)
            chances = self.rng.choice([(0, 0, 0), (0.5, 0, 0), (0, 0, 0.5), (0.1, 0.1, 0.1)])
            book = Doubled(rows, SECRET, period, *(lambda *_, chance=chance: int(self.rng.random() < chance) for chance in chances))
            opened = set(self.rng.sample(range(len(book.units)), self.rng.randint(1, min(2, len(book.units)))))
            seal = book.opening(opened)
            spots = [spot for spot, _ in book.cells()]
            files = [book.disclose(book.head(), self.rng.sample(range(len(book.entries)), 1), postings=self.rng.random() < 0.7) if self.rng.random() < 0.6
                     else book.showing(book.head(), [], self.rng.sample(spots, self.rng.randint(1, min(3, len(spots))))) for _ in range(3)]
            paths = [self.save(f"{at}.json", file) for at, file in enumerate(files)]
            sealed = self.save("seal.json", seal)
            alone = [self.fits([file]) for file in [seal, *files]]
            self.assertEqual([self.tell("--check", path).returncode == 0 for path in (sealed, *paths)], alone)
            if not alone[0]:
                verdicts["a seal with twins"] += 1
                self.refuse("Two sealed parts are named", "--check", *paths, "--seal", sealed)
                continue
            each = [fine and self.fits([seal, file]) for fine, file in zip(alone[1:], files)]
            self.assertEqual([self.tell("--check", path, "--seal", sealed).returncode == 0 for path in paths], each)
            together = all(alone) and self.fits([seal, *files])
            self.assertEqual(self.tell("--check", *paths, "--seal", sealed).returncode == 0, together)
            if together:
                self.assertTrue(all("names" in row["check"]["checked"] for row in json.loads(self.ask("--check", *paths, "--seal", sealed))["files"]))
            verdicts["together" if together else "only one by one" if all(each) else "refused beside the seal" if all(alone) else "refused alone"] += 1
        self.assertEqual(len(verdicts), 5, verdicts)
        self.assertGreater(min(verdicts.values()), 5, verdicts)

    def fits(self, documents):
        try:
            ref.beside(documents)
            return True
        except ref.Refused:
            return False


class Doubled(ref.Book):
    def __init__(self, rows, secret, period, unit=None, line=None, cell=None):
        self.second = [choose or (lambda *_: 0) for choose in (unit, line, cell)]
        super().__init__(rows, secret, period)

    def gather(self):
        of_unit, of_line, of_cell = self.second
        aside = [of_unit(entry) for entry in self.entries]
        held = {}
        for place, step, side in self.listing():
            unit, line, cell = self.path(place, step, side)
            own = (self.entries[place], step, side)
            lines = held.setdefault((unit, aside[place]), {})
            lines.setdefault((line, of_line(*own)), {}).setdefault((cell, of_cell(*own)), []).append((self.posting(place, step, side), place, step, side))
        return [ref.Group(ref.UNIT, unit[0], [ref.Group(ref.LINE, line[0], [ref.Group(ref.CELL, cell[0], posts) for cell, posts in sorted(cells.items())])
                for line, cells in sorted(lines.items())]) for unit, lines in sorted(held.items())]

    def opening(self, units, statement=None):
        own = self.head(statement)
        own["books"] = ref.books(self.units, {at: {line: {} for line in range(len(self.units[at].below))} for at in units})
        own["growth"] = None
        return own


class Wrapped(ref.Book):
    def gather(self):
        plain = ref.join
        def join(left, right):
            sums = tuple((a + b) % ref.LIMIT for a, b in zip(left[1], right[1]))
            return ref.sha(b"\x01" + ref.node_bytes(left) + ref.node_bytes(right)), sums
        ref.join = join
        try:
            return super().gather()
        finally:
            ref.join = plain

    def disclose(self, *args, **more):
        plain = ref.root
        ref.root = lambda leaves: wrapped_root(leaves)
        try:
            return super().disclose(*args, **more)
        finally:
            ref.root = plain


def wrapped_root(leaves):
    if len(leaves) == 1:
        return leaves[0]
    size = ref.half(len(leaves))
    left, right = wrapped_root(leaves[:size]), wrapped_root(leaves[size:])
    return ref.sha(b"\x01" + ref.node_bytes(left) + ref.node_bytes(right)), tuple((a + b) % ref.LIMIT for a, b in zip(left[1], right[1]))


class Split(ref.Book):
    def gather(self):
        unit = super().gather()[0]
        cash = next(line for line in unit.below if line.name == "asset/cash")
        halves = [ref.Group(ref.LINE, "asset/cash", [ref.Group(ref.CELL, cash.below[0].name, part)])
                  for part in (cash.below[0].below[:2], cash.below[0].below[2:])]
        return [ref.Group(ref.UNIT, unit.name, halves + [line for line in unit.below if line is not cash])]


class Twin(ref.Book):
    def __init__(self, rows, secret, period):
        rows = [dict(row) for row in rows]
        rows[4]["id"] = "e3"
        super().__init__(rows, secret, period)


class Sampling(Case):
    def test_sizes_and_draws(self):
        book = small_book(self.rng)
        spare = 0
        for _ in range(150):
            entries = self.rng.choice([self.rng.randint(1, 30), self.rng.randint(1, 3000), self.rng.randint(1, 10 ** 7)])
            share = sorted(self.rng.sample(range(1, 60), 2))
            sure = sorted(self.rng.sample(range(1, 200), 2))
            seal = {**book.document(), "entries": str(entries)}
            seal["seal"] = ref.seal_number(seal)
            draw = json.loads(self.ask("--draw", self.save("seal.json", seal), "--beacon", BEACON, "--share", "/".join(map(str, share)), "--confidence", "/".join(map(str, sure))))
            false = -(-entries * share[0] // share[1])
            size = int(draw["size"])
            unseen = lambda turns: math.comb(entries - false, turns) * sure[1] <= (sure[1] - sure[0]) * math.comb(entries, turns)
            self.assertTrue(unseen(size) and (size == 1 or not unseen(size - 2)), draw)
            spare += unseen(size - 1)
            self.assertEqual(draw["atLeastFalse"], str(false))
            self.assertEqual((draw["by"], draw["among"]), ("entries", str(entries)))
            self.assertEqual(draw["drawn"], [str(at) for at in ref.draw(seal["seal"], BEACON, entries, size)])
            self.assertEqual(len(set(draw["drawn"])), size)
        self.assertLess(spare, 5)

    def test_worked_sizes(self):
        book = small_book(self.rng)
        for entries, share, confidence, size in ((100, "1/20", "19/20", 45), (1000, "1/20", "19/20", 57), (10 ** 9, "1/20", "19/20", 59), (10, "1/10", "9/10", 9), (1, "1/2", "1/2", 1)):
            seal = {**book.document(), "entries": str(entries)}
            seal["seal"] = ref.seal_number(seal)
            draw = json.loads(self.ask("--draw", self.save("seal.json", seal), "--beacon", BEACON, "--share", share, "--confidence", confidence))
            self.assertEqual(draw["size"], str(size), entries)
        many = {**seal, "entries": "30001"}
        self.save("many.json", {**many, "seal": ref.seal_number(many)})
        self.refuse("22501 draws are needed, more than 20000: ask for the whole journal", "--draw", self.folder / "many.json", "--beacon", BEACON, "--share", "1/30001", "--confidence", "3/4")
        for bad in ("0/5", "5/5", "6/5", "1/0", "01/20", "1", "a/b", "-1/5", "1/99999999999"):
            self.refuse("expected a fraction", "--draw", self.folder / "seal.json", "--beacon", BEACON, "--share", bad, "--confidence", "19/20")
        self.refuse("--beacon: Expected 64", "--draw", self.folder / "seal.json", "--beacon", "today", "--share", "1/5", "--confidence", "19/20")

    def test_every_pair_is_drawn_equally_often(self):
        found = defaultdict(int)
        for turn in range(20_000):
            found[tuple(ref.draw("00" * 32, turn.to_bytes(32, "big").hex(), 5, 2))] += 1
        self.assertEqual(len(found), 10)
        self.assertTrue(all(abs(count - 2000) < 200 for count in found.values()), found)

    def test_the_drawn_entries_must_all_be_shown(self):
        rows = [entry.row for entry in small_book(self.rng, count=40, period=(300, 700, 9000)).entries]
        journal, policy, *secret = self.books(rows, (300, 700, 9000))
        seal = self.save("seal.json", self.ask(journal, policy, *secret))
        terms = ["--beacon", BEACON, "--share", "1/8", "--confidence", "9/10"]
        shown = self.save("shown.json", self.ask("--disclose", *terms, "--from", journal, "--seal", seal, *secret))
        checked = json.loads(self.ask("--check", shown, "--seal", seal, *terms))
        self.assertIn("draw", checked["checked"])
        other = ["--beacon", "11" * 32, *terms[2:]]
        self.refuse("is not disclosed with its postings", "--check", shown, *other)
        self.refuse("is not disclosed with its postings", "--check", shown, *terms[:-1], "99/100")
        book = ref.Book(rows, SECRET, (300, 700, 9000))
        places = [int(at) for at in json.loads(self.ask("--draw", seal, *terms))["drawn"]]
        self.assertEqual(checked["found"], [{"number": str(at), "entry": book.entries[at].id, "move": None, "side": None} for at in places])
        self.refuse("is not disclosed with its postings", "--check", self.save("bare.json", book.disclose(book.head(), places)), *terms)
        self.refuse("is not disclosed with its postings", "--check", self.save("fewer.json", book.disclose(book.head(), places[1:], postings=True)), *terms)

    def test_entries_known_since_the_last_seal(self):
        for turn in range(12):
            rows = random_rows(self.rng, self.rng.randint(12, 40))
            times = sorted(ref.Entry(row).known() for row in rows)
            first, second = times[len(times) // 3], times[-1]
            books = [ref.Book(rows, SECRET, (0, known, known)) for known in (first, second)]
            files = []
            for name, known in (("old", first), ("new", second)):
                journal, policy, *secret = self.books(rows, (0, known, known))
                files.append(self.save(f"{name}.json", self.ask(journal, policy, *secret, *(["--prior", files[0]] if files else []))))
            old, new = files
            terms = ["--beacon", BEACON, "--share", self.rng.choice(["1/9", "1/3"]), "--confidence", "9/10"]
            before, among = len(books[0].entries), len(books[1].entries) - len(books[0].entries)
            if not among:
                self.refuse("No entry became known since that seal", "--draw", new, "--since", old, *terms)
                continue
            draw = json.loads(self.ask("--draw", new, "--since", old, *terms))
            seal = json.loads(new.read_text())
            self.assertEqual((draw["since"], draw["among"]), (seal["prior"], str(among)))
            self.assertEqual(int(draw["size"]), ref.smallest_sample(among, tuple(map(int, terms[3].split("/"))), (9, 10)))
            places = [before + at for at in ref.draw(seal["seal"], BEACON, among, int(draw["size"]))]
            self.assertEqual(draw["drawn"], [str(at) for at in places])
            shown = self.ask("--disclose", "--since", old, *terms, "--from", journal, "--seal", new, *secret)
            self.assertEqual(shown, ref.dump(books[1].disclose(books[1].head(prior=json.loads(old.read_text())), places, postings=True)))
            path = self.save("shown.json", shown)
            checked = json.loads(self.ask("--check", path, "--seal", new, "--since", old, *terms))
            self.assertEqual([row["number"] for row in checked["found"]], draw["drawn"])
            self.refuse("--since needs the file of the seal", "--check", path, "--seal", seal["seal"], "--since", old, *terms)
            self.refuse("names another prior seal", "--check", path, "--seal", new, "--since", new, *terms)
            self.refuse("--since draws entries", "--draw", new, "--since", old, *terms, "--by", "cr|asset/cash")

    def test_the_whole_journal(self):
        for turn in range(12):
            rows = random_rows(self.rng, self.rng.randint(1, 30))
            period = random_period(self.rng, rows)
            book = ref.Book(rows, SECRET, period)
            journal, policy, *secret = self.books(rows, period)
            seal = self.save("seal.json", self.ask(journal, policy, *secret))
            shown = self.ask("--disclose", "--all", "--postings", "--from", journal, "--seal", seal, *secret)
            self.assertEqual(shown, ref.dump(book.disclose(book.head(), range(len(book.entries)), postings=True)))
            self.assertEqual(json.loads(shown)["journal"]["shut"], [])
            path = self.save("shown.json", shown)
            told = self.ask("--entries", path, "--seal", seal)
            self.assertEqual(told, "".join(ref.dump(ref.canonical_row(entry)) for entry in book.entries))
            self.assertEqual([row["entry"] for row in json.loads(self.ask("--check", path, "--seal", seal))["entries"]], list(map(json.loads, told.splitlines())))
            self.assertEqual(self.ask(self.save("again.ndjson", told), policy, *secret), seal.read_text())
            self.refuse(f"shows 0 of {len(book.entries)} entries in full. A journal needs them all", "--entries", seal)
            fewer = book.disclose(book.head(), range(len(book.entries) - 1))
            count = len(fewer["journal"]["entries"]) if fewer["journal"] else 0
            if 0 < count < len(book.entries):
                self.refuse(f"shows {count} of {len(book.entries)} entries in full. A journal needs them all", "--entries", self.save("fewer.json", fewer))
            self.refuse("belongs to seal", "--entries", path, "--seal", "00" * 32)

    def test_amounts_of_a_line(self):
        for turn in range(25):
            rows = random_rows(self.rng, self.rng.randint(8, 40))
            period = random_period(self.rng, rows)
            book = ref.Book(rows, SECRET, period)
            journal, policy, *secret = self.books(rows, period)
            seal = self.save("seal.json", self.ask(journal, policy, *secret, "--open", "all"))
            paths = [f"{unit.name}|{line.name}" for unit in book.units for line in unit.below]
            still = [path for path in paths if not book.amounts(path)]
            terms = ["--beacon", BEACON, "--share", self.rng.choice(["1/20", "1/3", "9/10"]), "--confidence", self.rng.choice(["1/2", "19/20"])]
            if still:
                self.refuse(f"{still[0]}: nothing moved in the period", "--draw", seal, *terms, "--by", still[0])
            for path in self.rng.sample([path for path in paths if path not in still], min(3, len(paths) - len(still))):
                among = sum(row[-1] for row in book.amounts(path))
                if among >= 2 ** 64:
                    self.refuse(f"{path}: 2^64 or more moved", "--draw", seal, *terms, "--by", path)
                    continue
                draw = json.loads(self.ask("--draw", seal, *terms, "--by", path))
                numbers = ref.draw(json.loads(seal.read_text())["seal"], BEACON, among, int(draw["size"]))
                self.assertEqual((draw["by"], draw["among"], draw["drawn"]), (path, str(among), [str(at) for at in numbers]))
                holders = book.holders(path, numbers)
                self.assertEqual(len(holders), len(numbers))
                shown = self.ask("--disclose", *terms, "--by", path, "--from", journal, "--seal", seal, *secret)
                self.assertEqual(shown, ref.dump(book.disclose(book.head(), [at for at, _, _ in holders], postings=True)))
                checked = json.loads(self.ask("--check", self.save("shown.json", shown), "--seal", seal, *terms, "--by", path))
                self.assertEqual(checked["found"], [{"number": str(number), "entry": book.entries[at].id, "move": str(step), "side": ("from", "to")[side]}
                                                    for number, (at, step, side) in zip(numbers, holders)])

    def test_a_large_amount_cannot_hide_among_small_entries(self):
        sale = lambda at, amount: row_of(f"sale-{at}", [move_of("cr", amount, {"account": "revenue:goods", "item": "plate", "purpose": "trade"}, {"account": "asset:cash", "place": "treasury"})], (1000 + at,) * 3)
        rows = [sale(at, 10) for at in range(300)] + [sale(300, 3000)]
        period = (1000, 2000, 2000)
        book = ref.Book(rows, SECRET, period)
        journal, policy, *secret = self.books(rows, period)
        seal = self.save("seal.json", self.ask(journal, policy, *secret))
        path = "cr|revenue/sales"
        seen = {"entries": 0, path: 0}
        for turn in range(30):
            terms = ["--beacon", f"{turn:064x}", "--share", "1/2", "--confidence", "19/20"]
            for by in seen:
                draw = json.loads(self.ask("--draw", seal, *terms, "--by", by))
                self.assertEqual(draw["size"], "5")
                numbers = [int(at) for at in draw["drawn"]]
                seen[by] += 300 in (numbers if by == "entries" else [at for at, _, _ in book.holders(path, numbers)])
        self.assertGreaterEqual(seen[path], 26)
        self.assertLessEqual(seen["entries"], 3)

    def test_a_posting_that_holds_a_drawn_amount_must_be_shown(self):
        rows = [entry.row for entry in small_book(self.rng, count=40, period=(300, 3000, 9000)).entries]
        period = (300, 3000, 9000)
        book = ref.Book(rows, SECRET, period)
        journal, policy, *secret = self.books(rows, period)
        seal = self.save("seal.json", self.ask(journal, policy, *secret))
        path = max((f"cr|{line.name}" for unit in book.units if unit.name == "cr" for line in unit.below), key=lambda path: len({row[1] for row in book.amounts(path)}))
        terms = ["--beacon", BEACON, "--share", "1/4", "--confidence", "9/10", "--by", path]
        numbers = [int(at) for at in json.loads(self.ask("--draw", seal, *terms))["drawn"]]
        places = sorted({at for at, _, _ in book.holders(path, numbers)})
        self.assertGreater(len(places), 2)
        whole = self.save("all.json", book.disclose(book.head(), places, postings=True))
        self.ask("--check", whole, "--seal", seal, *terms)
        self.refuse("--by needs the file of the seal", "--check", whole, *terms)
        self.refuse("--by needs the file of the seal", "--check", whole, "--seal", book.head()["seal"], *terms)
        self.refuse("a disclosure. The file of the seal is needed here", "--check", whole, "--seal", whole, *terms)
        self.refuse("a disclosure. The file of the seal is needed here", "--draw", whole, *terms)
        for left_out in places:
            fewer = book.disclose(book.head(), [at for at in places if at != left_out], postings=True)
            self.refuse(f"of {path} is not disclosed", "--check", self.save("fewer.json", fewer), "--seal", seal, *terms)
        self.refuse(f"of {path} is not disclosed", "--check", self.save("bare.json", book.disclose(book.head(), places)), "--seal", seal, *terms)
        self.refuse("the seal does not open that line", "--draw", seal, *terms[:-1], "cr|asset/nothing")
        self.refuse("The sealed books hold no", "--disclose", *terms[:-1], "cr|asset/nothing", "--from", journal, "--seal", seal, *secret)


CASH = {"account": "asset:cash", "place": "treasury"}
CLAIMS = ["asset:receivable", "asset:lent", "asset:advance", "liability:payable", "liability:borrowed", "liability:deposit"]


def flow_move(rng, kind, unit, inward, amount):
    if kind == "goods":
        ends = (rng.choice(["in:bought", "in:given"]), "held:free") if inward else ("held:free", rng.choice(["out:sold", "out:given"]))
    elif kind == "custody":
        ends = rng.choice([("custody:owner", "held:custody"), ("held:away", "held:free")] if inward else [("held:custody", "custody:owner"), ("held:free", "held:away")])
    else:
        far, near = ("equity:contributed", CASH) if kind == "money" else ("expense:other", rng.choice(CLAIMS))
        ends = (far, near) if inward else (near, far)
    return move_of(unit, amount, *ends)


class Matching(Case):
    def entries(self, entity, other, deal, flows, time, secrets):
        moves = [flow_move(self.rng, kind, unit, receiver == entity, amount) for kind, unit, receiver, amount in flows]
        cost = next(secrets)
        moves.append(move_of("cr", cost, {"account": "asset:stock", "item": "plate"}, {"account": "expense:goods", "item": "plate", "purpose": f"{entity}-plan"}))
        self.rng.shuffle(moves)
        at = {"place": deal["place"], "party": other}
        return row_of(f"{entity}-{deal['name']}", moves, (time, time, time + 3), entity=entity, evidence=deal["refs"][entity], at=at)

    def deal(self, number):
        kinds = self.rng.sample(["goods", "custody", "money", "claims"], self.rng.randint(1, 3))
        flows = [(kind, "cr" if kind in ("money", "claims") else self.rng.choice(["item:plate", "item:water"]), self.rng.choice(["lantern", "vega"]),
                  1000 * number + self.rng.randint(1, 999)) for kind in kinds]
        shared = self.rng.random() < 0.7
        refs = {name: [f"deal-{number}" if shared else f"{name}-note-{number}"] for name in ("lantern", "vega")}
        return {"name": f"deal-{number}", "place": self.rng.choice(["aurora", "borealis"]), "flows": flows, "refs": refs, "time": 100_000 * number, "shared": shared}

    def test_random_deals_with_planted_differences(self):
        for turn in range(40):
            deals = [self.deal(number) for number in range(1, 9)]
            books, expected = {"lantern": [], "vega": []}, {}
            secrets = {"lantern": iter(range(7_000_001, 7_100_000, 13)), "vega": iter(range(8_000_001, 8_100_000, 17))}
            for deal in deals:
                views = {name: list(deal["flows"]) for name in books}
                times = {name: deal["time"] for name in books}
                plant = self.rng.choice(["none", "none", "amount", "direction", "unit", "time", "tick", "missing"]) if deal["shared"] else "none"
                liar = self.rng.choice(["lantern", "vega"])
                at = self.rng.randrange(len(deal["flows"]))
                kind, unit, receiver, amount = deal["flows"][at]
                if plant == "amount":
                    views[liar][at] = (kind, unit, receiver, amount + self.rng.choice([-1, 1, 500]))
                elif plant == "direction":
                    views[liar][at] = (kind, unit, "vega" if receiver == "lantern" else "lantern", amount)
                elif plant == "unit" and unit != "cr":
                    views[liar][at] = (kind, "item:water" if unit == "item:plate" else "item:plate", receiver, amount)
                elif plant == "time":
                    times[liar] += self.rng.choice([-10_001, 10_001, 50_000])
                elif plant == "tick":
                    times[liar] += self.rng.choice([-10_000, 9_999, 10_000])
                elif plant == "missing":
                    views[liar] = None
                for name, other in (("lantern", "vega"), ("vega", "lantern")):
                    if views[name] is not None:
                        books[name].append(self.entries(name, other, deal, views[name], times[name], secrets[name]))
                fields = {}
                for column, name in enumerate(("lantern", "vega")):
                    for kind, unit, receiver, amount in views[name] or []:
                        fields.setdefault((kind, unit, receiver), [None if views["lantern"] is None else 0, None if views["vega"] is None else 0])[column] = amount
                gap = abs(times["lantern"] - times["vega"])
                same = all(a == b for a, b in fields.values()) and gap <= 10_000
                verdict = "missing" if None in views.values() else "agrees" if same else "differs"
                expected[f"deal-{deal['name'].split('-')[1]}"] = (verdict, {key: tuple(value) for key, value in fields.items()}, gap)
            self.compare(books, expected)

    def compare(self, books, expected):
        sides = []
        for name, other in (("lantern", "vega"), ("vega", "lantern")):
            spare = row_of(f"{name}-alone", [move_of("cr", 9_999_991, "revenue:goods", {"account": "asset:cash", "place": "treasury"})], (1, 1, 1), entity=name)
            rows = books[name] + [spare]
            self.rng.shuffle(rows)
            journal, policy, *secret = self.books(rows, (0, 10 ** 7, 10 ** 7), name)
            seal = self.save(f"{name}.seal.json", self.ask(journal, policy, *secret))
            if len(rows) == 1:
                return
            shown = self.ask("--disclose", "--face", other, "--from", journal, "--seal", seal, *secret)
            book = ref.Book(rows, SECRET, (0, 10 ** 7, 10 ** 7))
            places = [at for at, entry in enumerate(book.entries) if entry.at[5] == other]
            self.assertEqual(shown, ref.dump(book.disclose(book.head(), places, face=other)))
            told = json.loads(self.ask("--check", self.save("face.json", shown)))["entries"]
            self.assertEqual([(row["at"], row["belongs"]) for row in told], [(str(at), book.stages[at]) for at in places])
            if places:
                self.refuse("shows 0 of", "--entries", self.folder / "face.json")
            for hidden in ("9999991", "expense-plan", f"{name}-plan", "treasury", *(move["amount"] for row in books[name] for move in row["moves"] if move["to"]["account"] == "expense:goods")):
                self.assertNotIn(f'"{hidden}"', shown)
            sides.append(self.save(f"{name}-shows.json", shown))
        found = json.loads(self.ask("--match", *sides))
        seen = {}
        for deal in found["deals"]:
            name = "deal-" + (deal["a"] or deal["b"])[0].split("-")[-1]
            fields = {(row["field"], row["unit"], row["to"]): tuple(None if row[key] is None else int(row[key]) for key in ("a", "b")) for row in deal["fields"] if row["to"]}
            clock = next((row for row in deal["fields"] if row["field"] == "time"), None)
            seen[name] = (deal["verdict"], fields, int(clock["difference"]) if clock else expected[name][2])
        self.assertEqual(seen, expected)
        counts = {verdict: sum(1 for value in expected.values() if value[0] == verdict) for verdict in ("agrees", "differs", "missing")}
        self.assertEqual({key: int(found[key]) for key in counts}, counts)
        self.assertEqual(found["verdict"], next(verdict for verdict in ("differs", "missing", "agrees") if counts[verdict]))
        self.assertEqual((found["a"]["closedEntries"], found["b"]["closedEntries"]), ("1", "1"))
        back = json.loads(self.ask("--match", *reversed(sides)))
        self.assertEqual({key: back[key] for key in ("agrees", "differs", "missing", "verdict")}, {key: found[key] for key in ("agrees", "differs", "missing", "verdict")})

    def match(self, ours, theirs, *more, faces=()):
        sides = []
        for rows, other in ((ours, "vega"), (theirs, "lantern")):
            name = rows[0]["entity"]
            journal, policy, *secret = self.books(rows, (0, 10 ** 7, 10 ** 7), name)
            seal = self.save(f"{name}.seal.json", self.ask(journal, policy, *secret))
            sides.append(self.save(f"{name}-shows.json", self.ask("--disclose", "--face", other, *faces, "--from", journal, "--seal", seal, *secret)))
        return json.loads(self.ask("--match", *sides, *more))

    def test_a_corrected_entry_counts_once(self):
        at = {"place": "aurora", "party": "vega"}
        ours = [row_of("sale", [move_of("cr", 900, "revenue:goods", CASH), move_of("cr", 9, CASH, "expense:fee")], (50, 50, 51), evidence=["fill-1"], at=at),
                row_of("fix", [move_of("cr", 100, "revenue:goods", CASH), move_of("cr", 1, CASH, "expense:fee")], (50, 60, 61), evidence=["fill-1"], at=at, corrects="sale", revision=2)]
        theirs = [row_of("buy", [move_of("cr", 1000, CASH, "asset:stock")], (52, 52, 53), entity="vega", evidence=["fill-1"], at={"party": "lantern"})]
        found = self.match(ours, theirs)
        self.assertEqual((found["verdict"], found["deals"][0]["a"], found["deals"][0]["paysFee"]), ("agrees", ["sale", "fix"], {"a": True, "b": False}))
        self.assertEqual(self.match(ours[:1], theirs)["deals"][0]["fields"][0], {"field": "money", "unit": "cr", "to": "lantern", "a": "900", "b": "1000", "difference": "-100", "agrees": False})

    def test_a_third_party_in_the_deal(self):
        ours = [row_of("sale", [move_of("cr", 900, "revenue:goods", CASH), move_of("cr", 70, CASH, {"account": "expense:freight", "party": "kestrel"})], (50, 50, 51),
                       evidence=["fill-1"], at={"party": "vega"})]
        theirs = [row_of("buy", [move_of("cr", 900, CASH, "asset:stock")], (52, 52, 53), entity="vega", evidence=["fill-1"], at={"party": "lantern"})]
        self.assertEqual(self.match(ours, theirs)["verdict"], "not-shown")
        self.assertEqual(self.match(ours, theirs, faces=["--parties"])["verdict"], "agrees")

    def test_names_differ_between_the_books(self):
        ours = [row_of("sale", [move_of("cr", 900, "revenue:goods", CASH)], (50, 50, 51), evidence=["fill-1"], at={"party": "vega"})]
        theirs = [row_of("buy", [move_of("cr", 900, CASH, "asset:stock")], (52, 52, 53), entity="vega-trading", evidence=["fill-1"], at={"party": "lantern"})]
        found = self.match(ours, theirs)
        self.assertEqual((found["verdict"], found["a"]["otherEntries"], found["deals"][0]["b"]), ("missing", ["sale"], ["buy"]))
        self.assertEqual(self.match(ours, theirs, "--names", "vega,lantern")["verdict"], "agrees")


def summary(found):
    out = []
    for deal in found["deals"]:
        fields = [f"{row['field']} {row['unit']} {row['to']} {row['a']} {row['b']}" for row in deal["fields"] if row["to"]]
        out.append(" | ".join([f"{'+'.join(deal['refs'])} {deal['verdict']} {','.join(deal['a'])} {','.join(deal['b'])}", *fields]))
    return out


class Examples(Case):
    def test_stored_files_and_commands(self):
        stored = {name: (EXAMPLES / name).read_text() for name in example_files()}
        if json.loads(stored["seal.json"])["chart"] != ref.CHART_PRINT.hex():
            self.fail("The chart of accounts changed. Run: toolchain/tc check --only seal --with --write")
        for name, text in example_files().items():
            self.assertEqual(stored[name], text, name)
        seen = set()
        for words, name in commands():
            done = self.ask(*words[1:], folder=EXAMPLES)
            if name:
                self.assertEqual(done, (EXAMPLES / name).read_text(), name)
                seen.add(name)
        self.assertEqual(set(stored) - seen, set(), "Files that no command in docs/seal.md makes")

    def test_hand_worked_week(self):
        checked = json.loads(self.ask("--check", "seal.json", "--statement", "statement.json", "--prior", "week-1.seal.json", folder=EXAMPLES))
        self.assertEqual(checked["checked"], ["seal", "chart", "lines", "statement", "prior"])
        lines = [f"{row['unit']} {row['line']} {row['opening']} {row['in']} {row['out']}" for row in checked["lines"]]
        self.assertEqual(lines, WEEK_2.split("\n")[1:-1])

    def test_one_command_for_a_lender(self):
        given = ["--seal", "seal.json", "--statement", "statement.json", "--prior", "week-1.seal.json"]
        checked = json.loads(self.ask("--check", "lender-sees.json", *given, folder=EXAMPLES))
        self.assertEqual(checked["checked"], ["seal", "chart", "names", "cells", "statement", "prior"])
        self.assertEqual({row["account"]: row["closing"] for row in checked["cells"]}, {"asset:cash": "175880", "asset:lent": "50000"})
        self.assertEqual(checked["prior"], json.loads(self.ask("--check", "seal.json", *given[2:], folder=EXAMPLES))["prior"])
        for option in (given[2:4], given[4:]):
            done = self.tell("--check", "lender-sees.json", *option, folder=EXAMPLES)
            self.assertEqual((done.returncode, done.stderr.decode()), (1, f"GAIAP: {option[0]} needs the file of the seal\n"))

    def test_hand_worked_matches(self):
        for name, expected, closed in (("vega", VEGA_MATCH, ("5", "1")), ("kestrel", KESTREL_MATCH, ("10", "1"))):
            found = json.loads(self.ask("--match", f"{name}-sees.json", f"{name}-shows.json", folder=EXAMPLES))
            self.assertEqual((found["a"]["closedEntries"], found["b"]["closedEntries"]), closed)
            self.assertEqual(sorted(summary(found)), sorted(line for line in expected.split("\n") if line))

    def test_nobody_sees_the_cost(self):
        closed = {"vega": {"buy-1": [], "lend-1": [], "sell-1": [1, 2], "deliver-1": [1, 2], "paid-1": [], "interest-1": [], "fix-1": [0]},
                  "kestrel": {"ship-1": [0], "deliver-1": [0, 1]}}
        for name, amounts in closed.items():
            entries = json.loads(self.ask("--check", f"{name}-sees.json", folder=EXAMPLES))["entries"]
            self.assertEqual({row["known"]["id"]: [int(slot.split("/")[1]) for slot in row["hidden"] if slot.endswith("/amount")] for row in entries}, amounts)
        shown = {name: (EXAMPLES / f"{name}-sees.json").read_text() for name in closed}
        self.assertFalse([amount for amount in ("10000", "300", "800") if f'"{amount}"' in shown["vega"]])
        self.assertFalse([amount for amount in ("15000", "20000", "32000") if f'"{amount}"' in shown["kestrel"]])

    def test_schema(self):
        try:
            from jsonschema import Draft202012Validator
        except ImportError:
            self.skipTest("jsonschema is not installed")
        schema = json.loads(SCHEMA.read_text())
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        for path in sorted(EXAMPLES.glob("*.json")):
            document = json.loads(path.read_text())
            if document["format"] in ("gaiap-policy/1", "gaiap-statement/1"):
                continue
            validator.validate(document)
            self.assertFalse(validator.is_valid({**document, "extra": 1}), path.name)
        for words, _ in commands():
            validator.validate(json.loads(self.ask(*words[1:], folder=EXAMPLES)))
        validator.validate(json.loads(self.ask("--check", "vega-sees.json", "seal.json", folder=EXAMPLES)))


class Guide(Case):
    def test_lines(self):
        told = json.loads(self.ask("--check", "seal.json", folder=EXAMPLES))["lines"]
        lines = [[f"`{row['unit']}`", f"`{row['line']}`", row["opening"], row["in"], row["out"], row["closing"]] for row in told]
        self.assertEqual([row for row in table("| Unit | Line |") if row not in lines], [])
        self.assertIn(f"Some of the {len(lines)} lines", GUIDE.read_text())

    def test_sample_sizes(self):
        book = small_book(self.rng)
        for among, share, confidence, false, size in table("| Drawn from |"):
            seal = {**book.document(), "entries": among}
            seal["seal"] = ref.seal_number(seal)
            draw = json.loads(self.ask("--draw", self.save("seal.json", seal), "--beacon", BEACON, "--share", share, "--confidence", confidence))
            self.assertEqual((draw["atLeastFalse"], draw["size"]), (false, size), among)
            self.assertEqual(ref.smallest_sample(int(among), *[tuple(map(int, part.split("/"))) for part in (share, confidence)]), int(size))

    def test_drawn_numbers(self):
        self.assertEqual(table("| Drawn | Numbers |"), drawn_rows())

    def test_deals(self):
        told = {deal["refs"][0]: deal for deal in json.loads((EXAMPLES / "vega.match.json").read_text())["deals"]}
        rows = table("| Deal | Lantern says |")
        self.assertEqual({row[0].strip("`") for row in rows}, set(told))
        for reference, _, _, verdict in rows:
            deal = told[reference.strip("`")]
            wrong = [field["difference"] for field in deal["fields"] if not field["agrees"] and field["unit"] == "cr"]
            self.assertEqual(verdict.split(":")[0], f"differs by {wrong[0]}" if wrong else deal["verdict"], reference)

    def test_diagrams(self):
        read = lambda name: json.loads((EXAMPLES / name).read_text())
        many = lambda count, word: f"{count} {word}" if int(count) == 1 else f"{count} {word[:-1]}ies" if word.endswith("y") else f"{count} {word}s"
        seal, lender = read("seal.json"), read("lender-sees.json")["books"]
        lines = {(unit["name"], line["name"]): line for unit in seal["books"]["opened"] for line in unit["opened"]}
        cash, loans = lender["opened"][0]["opened"]
        before_in, before_out, moved_in, moved_out = map(int, cash["opened"][0]["root"][2:])
        opening = before_in - before_out
        whole = json.loads(self.ask("--disclose", "paid-1", "--from", "journal.ndjson", "--seal", "seal.json", "--secret", "lantern.secret", folder=EXAMPLES))
        told = [f"{many(seal['entries'], 'entry')}, {many(seal['postings'], 'posting')}, {many(seal['units'], 'unit')}",
                *(f'["{unit["name"]}<br/>{many(unit["parts"], "line")}"]' for unit in seal["books"]["opened"]),
                *(f'{node}["{many(lines["cr", line]["parts"], "cell")}"]' for node, line in (("X1", "asset/cash"), ("X2", "revenue/sales"), ("X3", "undated"))),
                f"{int(seal['units']) - 1} other units<br/>{many(sum(int(node[1]) for node in lender['shut']), 'posting')}",
                f"{int(lender['opened'][0]['parts']) - 2} other lines in {len(lender['opened'][0]['shut'])} groups",
                f"treasury<br/>{opening:,} + {moved_in:,} − {moved_out:,} = {opening + moved_in - moved_out:,}",
                f'X1["{many(cash["opened"][0]["root"][1], "posting")}"]', f'X2["{many(loans["opened"][0]["root"][1], "posting")}"]',
                *(f"{int(seal['entries']) - len(read(name)['journal']['entries'])} others<br/>" for name in ("vega-sees.json", "kestrel-sees.json")),
                f"{whole['journal']['entries'][0]['at']}: paid-1", f"the file brings {('no', 'one', 'two', 'three', 'four', 'five')[len(whole['journal']['shut'])]} grey nodes",
                f"here {read('vega.match.json')['a']['closedEntries']} of Lantern's {seal['entries']} and {read('vega.match.json')['b']['closedEntries']} of Vega's {read('vega.seal.json')['entries']}",
                f"{many(read('week-1.seal.json')['entries'], 'entry')}", f"{int(seal['entries']) - int(read('week-1.seal.json')['entries'])} entries that became known later"]
        flat = lambda text: text.replace("<br/>", " ")
        self.assertEqual([text for text in told if flat(text) not in flat(GUIDE.read_text())], [])

    def test_texts(self):
        blocks = re.findall(r"```text\n(.*?)```", GUIDE.read_text(), re.S)
        entry = next(block for block in blocks if block.startswith("gaiap-entry/1\n"))
        self.assertEqual(self.ask("--canon", "journal.ndjson", "interest-1", folder=EXAMPLES), entry)
        self.assertIn(hashlib.sha256(entry.encode()).hexdigest(), GUIDE.read_text())
        head = next(block for block in blocks if block.startswith("gaiap-seal/1\n"))
        for name in ("seal.json", "week-1.seal.json"):
            own = json.loads((EXAMPLES / name).read_text())
            text = "".join(line + (own[line[:-1]] or "") + "\n" if line.endswith("=") else line + "\n" for line in head.splitlines())
            self.assertEqual(hashlib.sha256(text.encode()).hexdigest(), own["seal"])

    def test_printed_fields(self):
        parts = json.loads(SCHEMA.read_text())["$defs"]
        result = parts["check"]["properties"]
        printed = set(result).union(result["units"]["properties"], *(parts[name]["properties"] for name in ("kept", "read", "glimpsed")))
        told = {name for row in table("| Field | Holds |") for name in re.findall(r"`(\w+)`", " ".join(row))}
        self.assertEqual(printed - told, {"format"})

    def test_names(self):
        tests = set(re.findall(r"def (test_\w+)", Path(__file__).read_text()))
        self.assertEqual(set(re.findall(r"`(test_\w+)`", GUIDE.read_text())) - tests, set())
        for _, functions, clause in table("| In words | Function |"):
            for module, name in re.findall(r"`(\w+)::(\w+)`", functions):
                source = (ref.ROOT / f"crates/digest/src/{module}.rt").read_text()
                promises = re.search(rf"^pub fn {name}\(.*?^{{$", source, re.S | re.M).group()
                self.assertIn("ensures {" if clause == "result" else f"ensures {clause.strip('`')} {{", promises, name)
        theorem, file = re.search(r"theorem, `(\w+)` in \[\w+\.antt\]\(\.\./([^)]+)\)", GUIDE.read_text()).groups()
        self.assertIn(f"pub {theorem} : ", (ref.ROOT / file).read_text())


def write_examples():
    done = subprocess.run([BIN, "close", EXAMPLES / "journal.ndjson", EXAMPLES / "policy.json"], capture_output=True, text=True)
    if done.returncode == 0:
        (EXAMPLES / "statement.json").write_text(done.stdout)
    for name, text in example_files().items():
        (EXAMPLES / name).write_text(text)
    for words, name in commands():
        if words[1] == "--match":
            (EXAMPLES / name).write_text(subprocess.run([BIN, *words], capture_output=True, text=True, check=True, cwd=EXAMPLES).stdout)
    guide = GUIDE.read_text()
    for old, new in zip(table("| Drawn | Numbers |"), drawn_rows()):
        guide = guide.replace("| " + " | ".join(old) + " |", "| " + " | ".join(new) + " |")
    GUIDE.write_text(guide)


if __name__ == "__main__":
    BIN = str(Path(sys.argv[1]).resolve())
    if "--write" in sys.argv:
        write_examples()
        sys.argv.remove("--write")
    unittest.main(argv=[sys.argv[0], *sys.argv[2:]])
