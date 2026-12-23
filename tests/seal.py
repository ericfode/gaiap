"""Seal, open, check, match and draw with the program, against a second reading of the format in plain Python."""

import copy
import functools
import hashlib
import json
import random
import re
import subprocess
import sys
import tempfile
import unittest
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from jsonschema import Draft202012Validator

import seal_reference as ref

PAGE = ref.ROOT / "docs/seal.md"
SCHEMA = ref.ROOT / "schema/seal-v1.schema.json"
SECRET = "a secret that only the tests know, 42"
BEACON = hashlib.sha256(b"published after the seal").hexdigest()
CASH = {"account": "asset:cash", "place": "treasury"}
FEW = ["asset:cash", "asset:cash:reserve", "asset:stock", "asset:receivable", "liability:borrowed", "equity:opening", "revenue:goods", "expense:goods", "expense:fee", "expense:loss"]
KINDS = {"cr": ("asset", "liability", "equity", "revenue", "expense"), "item:plate": ("held", "custody", "in", "out"), "item:ore": ("held", "in", "out"),
         "ms": ("time",), "tokens": ("operator",), "metric:visits": ("outcome",), "share:lantern": ("register",)}
ENDS = {unit: [code for code, element, _, _ in ref.CHART if element in kinds] for unit, kinds in KINDS.items()}
NAMES = {"place": ["aurora", "borealis", "treasury"], "item": ["plate", "ore"], "lot": ["lot-1", "lot-2", "lot-3"],
         "purpose": ["sell-plates", "smelt"], "actor": ["pilot-1", "pilot-2"], "party": ["vega", "kestrel", "foundry"]}
BASES = ["observed", "agreed", "allocated", "estimated", "asserted", "unexplained"]


def text_of(rows):
    return "".join(json.dumps(row) + "\n" for row in rows)


def raw(document):
    return ref.dump(document).encode()


def policy_of(entity, period):
    return {"format": "gaiap-policy/1", "entity": entity, "period": dict(zip(("fromMs", "toMs", "knownByMs"), map(str, period)))}


def row_of(identity, moves, times, entity="lantern", evidence=(), at=None, corrects=None, revision=1):
    clocks = {key: None if time is None else str(time) for key, time in zip(ref.CLOCKS, times)}
    return {"format": "gaiap-ledger/2", "entity": entity, "source": "books", "epoch": "s1", "id": identity, "kind": "post", **clocks, "revision": revision,
            "corrects": corrects, "evidence": list(evidence), "at": at or {}, "moves": moves}


def move_of(unit, amount, start, end, basis="observed", clears=None):
    named = lambda own: own if isinstance(own, dict) else {"account": own}
    return {"unit": unit, "amount": str(amount), "from": named(start), "to": named(end), "basis": basis, "clears": clears}


def sale(name, amount, *times, **more):
    return row_of(name, [move_of("cr", amount, "revenue:goods", CASH)], times * 3 if len(times) == 1 else times, **more)


def random_dims(rng, chance):
    return {dim: rng.choice(names + [None]) for dim, names in NAMES.items() if rng.random() < chance}


def random_moves(rng, ends):
    moves = []
    for _ in range(rng.choice([1, 1, 2, 3, 5])):
        unit = rng.choice(list(ends))
        start, end = ({"account": code, **random_dims(rng, 0.2)} for code in rng.sample(ends[unit], 2))
        moves.append(move_of(unit, rng.choice([rng.randint(1, 9), rng.randint(1, 10 ** 6), rng.randint(1, 2 ** 63 - 1)]), start, end, rng.choice(BASES)))
    return moves


def random_rows(rng, count, latest=1000):
    rows, open_rows = [], []
    ends = {unit: rng.sample(codes, min(len(codes), rng.choice([2, 4, 9]))) for unit, codes in ENDS.items()}
    ends["cr"].append("asset:cash:reserve")
    for at in range(count):
        first = open_rows.pop(rng.randrange(len(open_rows))) if open_rows and rng.random() < 0.2 else None
        clocks = [time if rng.random() < 0.9 else None for time in sorted(rng.randint(0, latest) for _ in range(3))]
        if first:
            clocks = [first["effectiveMs"], None, max(int(first[key] or 0) for key in ref.CLOCKS) + rng.randint(0, latest)]
        elif clocks == [None] * 3:
            clocks[2] = rng.randint(0, latest)
        rows.append(row_of(f"{rng.choice('abcxyz')}-{at}", random_moves(rng, ends), clocks, evidence=rng.sample([f"ref-{n}" for n in range(9)], rng.randint(0, 3)),
                           at=random_dims(rng, 0.5), corrects=first and first["id"], revision=first["revision"] + 1 if first else 1))
        open_rows.append(rows[-1])
    if rng.random() < 0.3:
        rows += [row_of("found", [move_of("cr", 900, "equity:unidentified", CASH, "unexplained")], (5, 6, 7)),
                 row_of("named", [move_of("cr", 400, "revenue:goods", "equity:unidentified", clears="found:0")], (8, 9, 10))]
    rng.shuffle(rows)
    return rows


def random_period(rng, rows):
    known = max(rng.randint(100, 2000), min(ref.Entry(row).known() for row in rows))
    return *sorted(rng.randint(0, known) for _ in range(2)), known


def spelled_out(rng, row):
    base = {dim: row["at"].get(dim) for dim in NAMES}
    shuffled = lambda own: {key: own[key] for key in rng.sample(list(own), len(own))}
    ends = lambda move: {side: {"account": move[side]["account"], **base, **{k: v for k, v in move[side].items() if k != "account"}} for side in ref.SIDES}
    return {**shuffled(row), "at": {dim: name for dim, name in base.items() if name is not None or rng.random() < 0.5},
            "evidence": rng.sample(row["evidence"], len(row["evidence"])), "moves": [shuffled({**move, **ends(move)}) for move in row["moves"]]}


def trial_of(book):
    rows = defaultdict(lambda: [0, 0, 0])
    for place, step, side in book.listing():
        unit, line, cell = book.path(place, step, side)
        if line not in ("later", "undated"):
            before, amount = book.stages[place] == "before", book.entries[place].moves[step][1]
            rows[cell.split("|")[0], unit][0 if before else 2 - side] += amount if side or not before else -amount
    keys = "account", "unit", "element", "line", "opening", "debits", "credits", "closing"
    return [dict(zip(keys, (account, unit, *ref.class_of(account)[:2], *map(str, (*sums, sums[0] + sums[1] - sums[2]))))) for (account, unit), sums in sorted(rows.items())]


def statement_of(book):
    period = policy_of("lantern", book.period)["period"]
    return {"format": "gaiap-statement/1", **dict(zip(ref.SCOPE, book.scope)), "period": period, "trial": trial_of(book)}


def small_rows(rng, count=9):
    moves = lambda: [move_of("cr", rng.randint(1, 9999), *rng.sample(FEW, 2)) for _ in range(rng.randint(1, 3))]
    return [row_of(f"e{at}", moves(), (100 * at, 100 * at, 100 * at + 1), evidence=[f"ref-{at}"], at={"place": "aurora", "party": "vega"}) for at in range(count)]


class Case(unittest.TestCase):
    maxDiff = 2000

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder, self.rng = Path(folder.name), random.Random(self.id())

    def save(self, name, content):
        path = self.folder / name
        path.write_bytes(content if isinstance(content, bytes) else content.encode() if isinstance(content, str) else raw(content))
        return path

    def tell(self, *args):
        return subprocess.run([BIN, "seal", *map(str, args)], capture_output=True)

    def ask(self, *args):
        done = self.tell(*args)
        self.assertEqual(done.returncode, 0, done.stderr.decode())
        return done.stdout.decode()

    def refuse(self, why, *args):
        done = self.tell(*args)
        self.assertEqual((done.returncode, done.stdout, done.stderr[:7]), (1, b"", b"GAIAP: "), (why, args))
        self.assertIn(why, done.stderr.decode())

    def right(self, document, *more):
        return json.loads(self.ask("--check", self.save("right.json", document), *more))

    def wrong(self, why, document, *more):
        self.refuse(why, "--check", self.save("wrong.json", document), *more)

    def books(self, rows, period, name="book"):
        return self.save(f"{name}.ndjson", text_of(rows)), self.save(f"{name}.policy.json", policy_of(rows[0]["entity"], period)), "--secret", self.save("secret", SECRET)

    def sealed(self, rows, period, *more, name="book"):
        journal, policy, *secret = self.books(rows, period, name)
        seal = self.save(f"{name}.seal.json", self.ask(journal, policy, *secret, *more))
        return seal, ["--from", journal, "--seal", seal, *secret]

    def accepted(self, contents, *more, size=400):
        def batch(start):
            with tempfile.TemporaryDirectory() as folder:
                paths = [f"{folder}/{at}" for at in range(len(contents[start:start + size]))]
                for path, content in zip(paths, contents[start:]):
                    Path(path).write_bytes(content)
                done = self.tell("--check", *paths, *more)
            said = done.stderr.decode(errors="replace")
            refused = {line.split(": ")[0] for line in said.splitlines()}
            self.assertTrue(done.returncode == 0 or f"{len(refused & set(paths))} of {len(paths)} files are refused" in said)
            return [path not in refused for path in paths]
        with ThreadPoolExecutor(4) as pool:
            return [own for part in pool.map(batch, range(0, len(contents), size)) for own in part]

    def reading(self, *documents):
        try:
            for document in documents:
                ref.check(document)
            ref.beside(documents)
            return True
        except (KeyError, IndexError, TypeError, ValueError, AttributeError):
            return False


class Sealing(Case):
    def test_random_journals(self):
        for turn in range(90):
            rows = random_rows(self.rng, self.rng.choice([1, 2, 3, 5, 8, 13, 24]))
            book = ref.Book(rows, SECRET, random_period(self.rng, rows))
            told = raw(statement_of(book)) if turn % 2 else None
            more = ["--statement", self.save("statement.json", told)] if told else []
            seal, files = self.sealed(rows, book.period, *more)
            others = [spelled_out(self.rng, row) for row in self.rng.sample(rows, len(rows))]
            again = self.sealed(others + others[:2], book.period, *more, name="again")[0]
            self.assertEqual((seal.read_text(), again.read_text()), (ref.dump(book.document(told)),) * 2)
            unit = self.rng.choice(book.units)
            line = self.rng.choice(unit.below)
            path, cell = f"{unit.name}|{line.name}", f"{unit.name}|{self.rng.choice(line.below).name}"
            every = range(len(book.entries))
            places = self.rng.sample(every, self.rng.randint(1, len(every)))
            ids, party = [book.entries[at].id for at in places], self.rng.choice(NAMES["party"])
            face = {"places": [at for at, entry in enumerate(book.entries) if party in entry.slots()], "face": party}
            for words, how in ((ids, {"places": places}), ([*ids, "--postings"], {"places": places, "postings": True}), (["--cell", cell], {"cells": [cell]}),
                               ([ids[0], "--line", path], {"places": places[:1], "lines": [path]}), *([(["--face", party], face), (["--face", party, "--parties"], {**face, "names": True})] if face["places"] else []),
                               (["--all", "--postings"], {"places": every, "postings": True})):
                shown = self.ask("--disclose", *words, *files)
                self.assertEqual(shown, ref.dump(book.disclose(book.head(told), **how)))
                checked = self.right(shown, "--seal", seal, *more)
            self.assertEqual([row["entry"] for row in checked["entries"]], [ref.canonical_row(entry) for entry in book.entries])
            self.assertEqual(self.sealed([row["entry"] for row in checked["entries"]], book.period, *more, name="again")[0].read_text(), seal.read_text())

    def test_what_cannot_be_sealed(self):
        one = sale("one", 5, 1)
        journal, policy, key, secret = self.books([one], (0, 9, 9))
        timeless = {**one, "id": "nowhen", **dict.fromkeys(ref.CLOCKS)}
        for why, *args in (("nowhen: no time says when it was known", self.save("timeless", text_of([one, timeless])), policy, key, secret),
                           ("--secret is missing", journal, policy), ("at least 32 characters", journal, policy, key, self.save("short", "too short to be a secret")),
                           ("about lantern and the policy about vega", journal, self.save("vega", policy_of("vega", (0, 9, 9))), key, secret),
                           ("No entry was known by 0", journal, self.save("early", policy_of("lantern", (0, 0, 0))), key, secret),
                           ("Use one of", journal), ("Use one of", journal, policy, key, secret, "--loud"), ("Use one of", journal, policy, key, secret, key, secret)):
            self.refuse(why, *args)
        seal, files = self.sealed([one], (0, 9, 9))
        for why, *args in (("The seal holds no entry two", "two"), ("The sealed books hold no item:gold", "--line", "item:gold|held/free"), ("No sealed entry names vega", "--face", "vega"),
                           ("The sealed books hold no cr|asset:cash|moon|||||", "--cell", "cr|asset:cash|moon|||||"), ("Use one of",)):
            self.refuse(why, "--disclose", *args, *files)
        for changed in ([*files[:5], self.save("other", SECRET + "!")], ["--from", self.save("changed", text_of([{**one, "evidence": ["later-thought"]}])), *files[2:]]):
            self.refuse("do not give that seal", "--disclose", "one", *changed)

    def test_leave_out_when_something_happened(self):
        lines = self.right(ref.Book([sale("sale", 5, None, 1, 1)], SECRET, (0, 9, 9)).document())["lines"]
        self.assertEqual([(row["line"], row["in"], row["out"]) for row in lines], [("undated", "5", "5")])

    def test_print_other_totals_in_the_statement(self):
        rows = small_rows(self.rng)
        book = ref.Book(rows, SECRET, (300, 700, 1000))
        good = statement_of(book)
        trial = good["trial"]
        variants = [({"period": {**good["period"], "toMs": "701"}}, "differ in toMs"), ({"epoch": "s2"}, "differ in epoch"),
                    ({"trial": [*trial, {**trial[0], "unit": "item:gold"}]}, "item:gold asset/cash: the statement says opening")]
        for at, row in enumerate(trial):
            put = lambda **new: {"trial": [*trial[:at], {**row, **new}, *trial[at + 1:]]}
            up = lambda key, by=1: str(int(row[key]) + by)
            variants += [({"trial": trial[:at] + trial[at + 1:]}, "the statement says opening"), (put(closing=up("closing")), "is not its opening + in - out"),
                         (put(line="sundries"), "the statement puts it in"), (put(account="x" + row["account"]), "outside the standard chart")]
            variants += [(put(**{key: up(key), "closing": up("closing", turn)}), "the statement says opening") for key, turn in (("opening", 1), ("debits", 1), ("credits", -1))]
        for change, why in variants:
            told = raw({**good, **change})
            saved = self.save("statement.json", told)
            self.wrong(why, book.document(told), "--statement", saved)
            self.refuse(why, *self.books(rows, book.period), "--statement", saved)
        told, saved = raw(good), self.save("statement.json", good)
        self.assertIn("statement", self.right(book.document(told), "--statement", saved)["checked"])
        self.wrong("does not name this statement", book.document(told), "--statement", self.save("spaced.json", json.dumps(good)))
        many = ref.Book(random_rows(self.rng, 12), SECRET, (0, 2000, 2000))
        told = raw(statement_of(many))
        for at, unit in enumerate(many.units):
            fewer = many.document(told, opened=[other for other in range(len(many.units)) if other != at])
            self.wrong(f"1 of {len(many.units)} units stay closed", fewer, "--statement", self.save("statement.json", told))
            self.assertEqual((self.right(fewer)["units"]["closed"], self.right(fewer)["units"]["closedPostings"]), ("1", str(unit.inner[1][0])))


class Weeks(Case):
    def test_change_drop_or_add_an_old_entry(self):
        rows, week = small_rows(self.rng), (0, 900, 900)
        first = ref.Book(rows, SECRET, (0, 500, 500)).document()
        path, why = self.save("first.json", first), "does not start with the journal under the prior seal"
        for changed in ([{**row, "evidence": ["another"]} if row["id"] == "e2" else row for row in rows], [row for row in rows if row["id"] != "e2"], [*rows, {**rows[1], "id": "e1a"}]):
            self.refuse(why, *self.books(changed, week), "--prior", path)
            self.wrong(why, ref.Book(changed, SECRET, week).document(prior=first), "--prior", path)
        honest = ref.Book(rows, SECRET, week).document(prior=first)
        self.right(honest, "--prior", path)
        for at in range(len(honest["growth"])):
            self.wrong(why, {**honest, "growth": honest["growth"][:at] + honest["growth"][at + 1:]}, "--prior", path)
        later = ref.Book(rows, SECRET, week).document()
        for seal, growth in ((honest, None), (later, honest["growth"])):
            self.wrong("carries growth nodes", {**seal, "growth": growth})
        self.refuse("holds more entries", *self.books(rows, (0, 500, 500)), "--prior", self.save("later.json", later))
        self.wrong("knew more", ref.Book(rows, SECRET, (0, 850, 850)).document(prior=later), "--prior", self.folder / "later.json")
        self.refuse("about other books", *self.books([{**row, "epoch": "s2"} for row in rows], week), "--prior", path)

    def test_say_today_that_an_entry_was_known_last_week(self):
        def seen(old, new, place, *more, **how):
            prior, book = (ref.Book([sale(f"e{at}", 5, at, at={"party": "vega"}) for at in known], SECRET, period, order=list)
                           for known, period in ((old, (0, 50, 50)), (new, (50, 100, 100))))
            seal = book.document(prior=prior.document())
            before = self.save("old.json", prior.document())
            self.right(seal, "--prior", before)
            shown = book.disclose(book.head(prior=prior.document()), [place], postings=not how, **how)
            return shown, "--seal", self.save("new.json", seal), *(more or ["--prior", before])
        for how in ({}, {"face": "vega"}):
            self.right(*seen((10, 20), (10, 20, 60, 25), 2, **how))
            self.wrong("e25: known at 25, says the entry, but the last seal, cut at 50, does not hold it", *seen((10, 20), (10, 20, 60, 25), 3, **how))
            self.wrong("e70: known at 70, says the entry, but the last seal, cut at 50, holds it already", *seen((10, 70), (10, 70, 80), 1, **how))
        self.wrong("e25: known at 25", *seen((10, 20), (10, 20, 60, 25), 3, "--since", self.folder / "old.json", "--beacon", BEACON, "--share", "1/9", "--confidence", "1/9"))

    def test_add_an_entry_to_a_closed_week(self):
        changed = 0
        for _ in range(40):
            rows = random_rows(self.rng, self.rng.randint(5, 40))
            first, second = sorted(self.rng.randint(min(ref.Entry(row).known() for row in rows), 2000) for _ in range(2))
            middle, end = sorted((self.rng.randint(0, first), self.rng.randint(0, second)))
            apart = self.rng.random() < 0.2
            books = [ref.Book(rows, SECRET, period) for period in ((0, middle, first), (middle + apart, end + apart, second))]
            opened = [self.rng.sample(range(len(book.units)), self.rng.randint(1, len(book.units))) for book in books]
            prior = books[0].document(opened=opened[0])
            told = self.right(books[1].document(prior=prior, opened=opened[1]), "--prior", self.save("prior.json", prior))["prior"]
            names = [{book.units[at].name for at in places} for book, places in zip(books, opened)]
            whole = [len(own) == len(book.units) for own, book in zip(names, books)]
            compared = sorted(unit for unit in names[0] | names[1] if all(full or unit in own for full, own in zip(whole, names)))
            sums = [Counter(), Counter()]
            for own, book, key in zip(sums, books, ("closing", "opening")):
                for row in trial_of(book):
                    own[row["unit"], f"{row['element']}/{row['line']}"] += int(row[key]) if row["unit"] in compared else 0
            restated = [{"unit": at[0], "line": at[1], "closed": str(sums[0][at]), "opens": str(sums[1][at])} for at in sorted({*sums[0], *sums[1]}) if sums[0][at] != sums[1][at]]
            self.assertEqual(told, {"seal": prior["seal"], "entries": prior["entries"], "adjoins": not apart, "compared": compared, "restated": None if apart else restated})
            changed += bool(restated)
        self.assertGreater(changed, 10)


class Broken(Case):
    def test_change_one_bit_of_an_opened_part_or_add_a_word(self):
        rows = [row_of("open", [move_of("cr", 90000, "equity:opening", CASH)], (0, 0, 1)), sale("sale", 6000, 5, 5, 6, evidence=["fill-1"], at={"party": "vega"})]
        first = self.sealed(rows, (0, 2, 2), name="first")[0]
        seal, files = self.sealed(rows, (2, 8, 9), "--prior", first)
        for content, *more in ((self.ask("--disclose", "sale", "--postings", *files).encode(),), (self.ask("--disclose", "sale", "--face", "vega", *files).encode(),), (seal.read_bytes(), "--prior", first)):
            changed = [bytes([*content[:at // 8], content[at // 8] ^ 1 << at % 8, *content[at // 8 + 1:]]) for at in range(8 * len(content))]
            self.assertEqual([at for at, fine in enumerate(self.accepted(changed, *more)) if fine], [])
        shown = json.loads(self.ask("--disclose", "sale", *files))
        entry = shown["journal"]["entries"][0]["entry"]
        for why, more in (("the file says more than was sealed", {"moves": [{**entry["moves"][0], "to": {**CASH, "actor": "pilot-1"}}]}),
                          ("the file says more than was sealed", {"at": {**entry["at"], "lot": None}}), ("Unexpected field note", {"note": "approved"})):
            shown["journal"]["entries"][0]["entry"] = {**entry, **more}
            self.wrong(why, shown)

    def spots(self, value, at=()):
        yield at, value
        for key, own in value.items() if isinstance(value, dict) else enumerate(value) if isinstance(value, list) else ():
            yield from self.spots(own, (*at, key))

    def edit(self, document):
        document = copy.deepcopy(document)
        spots = list(self.spots(document))[1:]
        (*into, key), own = self.rng.choice(spots)
        ways = [None, copy.deepcopy(self.rng.choice([value for _, value in spots if type(value) is type(own)]))]
        ways += [str(int(own) + 1)] if isinstance(own, str) and own.isdigit() else [own[::-1], own[1:], own[:1] + own] if isinstance(own, list) else []
        functools.reduce(lambda within, at: within[at], into, document)[key] = self.rng.choice(ways)
        return document

    def test_random_edits_of_whole_parts(self):
        files = []
        for _ in range(150):
            rows = random_rows(self.rng, self.rng.randint(2, 9))
            book = ref.Book(rows, SECRET, random_period(self.rng, rows))
            some = lambda most: self.rng.sample(range(len(book.entries)), self.rng.randint(1, most))
            files.append([book.document(b"told"), book.document(), book.disclose(book.head(), some(len(book.entries)), postings=True), book.disclose(book.head(), some(1), face="vega"),
                          book.showing(book.head(), [], [self.rng.choice(list(book.cells))])])
        verdicts = Counter()
        for turn in range(30):
            edited = [(own[turn % 5], self.edit(own[turn % 5])) for own in files]
            edited = [after for before, after in edited if after != before]
            expected = [self.reading(document) for document in edited]
            self.assertEqual([at for at, fine in enumerate(self.accepted([raw(own) for own in edited])) if fine != expected[at]], [])
            verdicts.update(expected)
        self.assertTrue(verdicts[False] > 3000 and verdicts[True], verdicts)


class Forged(ref.Book):
    def __init__(self, rows, period, **ways):
        vars(self).update(ways)
        super().__init__(rows, SECRET, period)


class Lies(Case):
    period = 300, 700, 1000

    def setUp(self):
        super().setUp()
        self.rows = small_rows(self.rng)
        self.book = ref.Book(self.rows, SECRET, self.period)
        self.head = self.book.head()

    def test_what_is_left_out_of_an_opened_part(self):
        whole = self.book.disclose(self.head, [2, 5, 6], postings=True)
        self.right(whole)
        for at in range(3):
            fewer = copy.deepcopy(whole)
            rest = {2, 5, 6} - {int(fewer["journal"]["entries"].pop(at)["at"])}
            self.wrong("not under the seal at the stated places", fewer)
            fewer["journal"]["shut"] = [ref.show(node) for node in ref.gaps(self.book.leaves, sorted(rest))]
            self.wrong("which is not disclosed in full", fewer)

    def test_entries_in_another_order_or_known_too_late(self):
        swapped = ref.Book(self.rows, SECRET, self.period, order=lambda entries: [entries[at] for at in (0, 1, 2, 4, 3, 5, 6, 7, 8)])
        self.right(swapped.document())
        self.wrong("e4 and e3 are not in the sealed order", swapped.disclose(swapped.head(), [3, 4]))
        self.rows[-1]["admittedMs"] = "1001"
        late = ref.Book(self.rows, SECRET, self.period, order=list)
        self.wrong("e8: known after the seal", late.disclose(late.head(), [8]))

    def test_count_another_amount_than_an_entry_says_in_another_line_twice_or_never(self):
        louder = ref.Entry({**self.rows[4], "moves": [{**move, "amount": move["amount"] + "0"} for move in self.rows[4]["moves"]]})
        ways = {"The books do not give the sealed ledger": {"posting": lambda place, step, side: ref.posting(
                    louder if place == 4 else self.book.entries[place], self.book.keys[place], place, step, side, self.book.stages[place])},
                "e4: move 0 is booked under cr expense/other-costs expense:other": {
                    "path": lambda *spot: ("cr", "expense/other-costs", "expense:other||||||") if spot == (4, 0, 1) else self.book.path(*spot)},
                "e4: the books do not show both ends of move 0": {"listing": lambda: [(5, 0, spot[2]) if spot[0] == 4 else spot for spot in self.book.listing()]}}
        for why, way in ways.items():
            forged = Forged(self.rows, self.period, **way)
            self.right(forged.document())
            for places, postings in (([4, 5], False), ([3], True)):
                self.right(forged.disclose(forged.head(), places, postings))
            self.wrong(why, forged.disclose(forged.head(), [4, 5], postings=True))
        twice = self.book.disclose(self.head, [4], postings=True)
        cell = twice["books"]["opened"][0]["opened"][0]["opened"][0]["opened"]
        cell.append({**cell[0], "at": str(int(cell[0]["at"]) + 1)})
        self.wrong("is booked twice", twice)

    def test_a_name_or_word_that_does_not_fit(self):
        for path, why in ((("cr", "asset/treasure", "asset:cash||||||"), "cr: the chart has no line asset/treasure"), (("cr", "undated", "held:free||||||"), "the account cannot hold cr"),
                          (("cr", "revenue/sales", "expense:goods||||||"), "the chart puts this account in another line than revenue/sales")):
            forged = Forged(self.rows, self.period, path=lambda *spot: path if spot == (4, 0, 1) else self.book.path(*spot))
            self.wrong(why, forged.showing(forged.head(), [], list(forged.cells)))
        row = sale("sale", 5, 1, at={"party": "vega"})
        honest = ref.Entry(row).slots()
        for slots, why in ((honest[:15] + ["guessed"] + honest[16:], "moves/0/basis cannot be guessed"), ([*honest, "more"], "slots do not fit 1 moves and 0 references")):
            with patch.object(ref.Entry, "slots", lambda entry: slots):
                forged = ref.Book([row], SECRET, (0, 9, 9))
                self.wrong(why, forged.disclose(forged.head(), [0], face="vega"))

    def test_hide_an_amount_as_a_negative_one(self):
        plain, rows = ref.posting_sums, [sale(f"e{at}", 1000 + at, at + 1) for at in range(8)]
        wrapped = lambda left, right: (ref.sha(b"\x01" + ref.node_bytes(left) + ref.node_bytes(right)), tuple((a + b) % ref.LIMIT for a, b in zip(left[1], right[1])))
        for hidden in range(8):
            forged = lambda stage, side, amount: (1, 0, 0, ref.LIMIT - 500, 0) if side and amount == 1000 + hidden else plain(stage, side, amount)
            with patch.object(ref, "join", wrapped), patch.object(ref, "posting_sums", forged):
                book = ref.Book(rows, SECRET, (0, 9, 9))
                shown = book.disclose(book.head(), [hidden ^ 1], postings=True)
            self.assertEqual(book.units[0].below[0].inner[1][3], sum(range(1000, 1008)) - 1000 - hidden - 500)
            self.wrong("or their sums pass 2^128", shown)
        honest = ref.Book(rows, SECRET, (0, 9, 9))
        shown = honest.disclose(honest.head(), [3], postings=True)
        self.right(shown)
        for text, why in (("-500", "unsigned decimal"), (str(ref.LIMIT), "unsigned decimal"), ("+5", "Noncanonical"), ("05", "Noncanonical"), (str(ref.LIMIT - 1), "or their sums pass 2^128")):
            shown["books"]["opened"][0]["opened"][0]["opened"][0]["shut"][0][4] = text
            self.wrong(why, shown)

    def test_a_seal_that_does_not_fit(self):
        seal, fewer = self.book.document(), ref.Book(self.rows[1:], SECRET, self.period)
        shown = fewer.disclose(fewer.head(), [4])
        self.wrong("belongs to seal", shown, "--seal", self.save("seal.json", seal))
        self.wrong("not under the seal at the stated places\n", {**shown, "seal": self.head})
        self.wrong("places. The seal was made with another chart of accounts\n", {**shown, "seal": ref.numbered({**self.head, "chart": "ab" * 32})})
        self.assertEqual([self.right(ref.numbered({**seal, "chart": chart}))["checked"] for chart in (seal["chart"], "ab" * 32)], [["seal", "chart", "lines"], ["seal", "lines"]])
        self.wrong("do not give its number", {**seal, "entries": "8"})
        for why, change in (("do not give the sealed ledger", {"postings": str(int(seal["postings"]) + 2)}), ("do not make one tree of 2", {"units": "2"}), ("knownByMs is not before its end", {"fromMs": "701"}),
                            ("knownByMs is not before its end", {"toMs": "1001"}), ("Unexpected field note", {"note": "nothing to see"}), ("Expected a gaiap-seal/1", {"format": "gaiap-seal/2"})):
            self.wrong(why, ref.numbered({**seal, **change}))
        self.wrong("not under the seal", self.book.disclose(ref.numbered({**self.head, "entries": "10"}), [4]))
        lines = seal["books"]["opened"][0]["opened"]
        for line, side, why in ((0, 4, "cr: what moved in is not what moved out"), (1, 5, "The books do not give the sealed ledger")):
            lines[line]["root"][side] = str(int(lines[line]["root"][side]) + 1)
            self.wrong(why, seal)

    def test_a_correction_needs_the_entry_it_corrects(self):
        fixed = row_of("fixed", [move_of("cr", 1, "asset:cash", "expense:fee")], (300, 300, 900), corrects="e3", revision=2)
        book = ref.Book([*self.rows, fixed], SECRET, self.period)
        shown = book.disclose(book.head(), [9])
        self.assertEqual([row["entry"]["id"] for row in self.right(shown)["entries"]], ["e3", "fixed"])
        only = lambda row, at: {**shown, "journal": {"entries": [shown["journal"]["entries"][row]], "shut": [ref.show(node) for node in ref.gaps(book.leaves, [at])]}}
        self.wrong("fixed corrects e3, which is not disclosed", only(1, 9))
        self.right(only(0, 3))

    def test_hide_an_amount_under_a_name_that_stands_there_twice(self):
        twins = ref.Book([{**row, "id": "e3"} if row["id"] == "e4" else row for row in self.rows], SECRET, self.period)
        self.wrong("Two sealed entries are named e3", twins.disclose(twins.head(), [3, 4], face="vega"))
        rows, period = [sale(f"sale-{at}", 10, 1001 + at) for at in range(40)] + [sale("sale-large", 50_000, 1099)], (1000, 2000, 2000)
        self.wrong("Two sealed parts are named asset/cash", Forged(rows, period, twin=lambda place, step, side: (0, place % 2, 0)).document())
        book = Forged(rows, period, twin=lambda place, step, side: (int(place < 40), 0, 0))
        told, seal = raw(statement_of(ref.Book(rows[40:], SECRET, period))), self.save("seal.json", book.document(opened=[0]))
        self.wrong("1 of 2 units stay closed", book.document(told, opened=[0]), "--statement", self.save("statement.json", told))
        self.wrong("Two sealed parts are named cr", book.document(told), "--statement", self.folder / "statement.json")
        terms = ["--beacon", BEACON, "--share", "1/4", "--confidence", "4/5", "--by", "cr|revenue/sales"]
        self.assertEqual(json.loads(self.ask("--draw", seal, *terms))["among"], "50000")
        for shown in (book.disclose(book.head(), [5], postings=True), book.showing(book.head(), [], [spot for spot in book.cells if spot[0] == 1])):
            self.right(shown)
            for more in ([], terms):
                self.wrong("Two sealed parts are named cr, here and in the seal or another file", shown, "--seal", seal, *more)
        self.assertEqual({row["entry"] for row in self.right(book.disclose(book.head(), [40], postings=True), "--seal", seal, *terms)["found"]}, {"sale-large"})

    def test_files_of_one_seal_fit_together(self):
        verdicts = Counter()
        for _ in range(250):
            rows = random_rows(self.rng, self.rng.randint(3, 14))
            chances = self.rng.choice([(0, 0, 0), (0.5, 0, 0), (0, 0, 0.5), (0.1, 0.1, 0.1)])
            units = [int(self.rng.random() < chances[0]) for _ in rows]
            book = Forged(rows, random_period(self.rng, rows), rank=self.rng.choice([lambda part: part[0], lambda part: part[0][::-1]]),
                          twin=lambda place, *_: (units[place], *(int(self.rng.random() < chance) for chance in chances[1:])))
            seal = book.document(opened=self.rng.sample(range(len(book.units)), self.rng.randint(1, min(2, len(book.units)))))
            files = [book.disclose(book.head(), self.rng.sample(range(len(book.entries)), 1), postings=self.rng.random() < 0.7) if self.rng.random() < 0.6
                     else book.showing(book.head(), [], self.rng.sample(list(book.cells), self.rng.randint(1, min(3, len(book.cells))))) for _ in range(3)]
            paths, sealed = [self.save(f"{at}.json", file) for at, file in enumerate(files)], self.save("seal.json", seal)
            passes = lambda *words: self.tell("--check", *words, "--seal", sealed).returncode == 0
            alone = [self.reading(seal, file) for file in files]
            self.assertEqual([passes(path) for path in paths], alone)
            self.assertEqual(passes(*paths), self.reading(seal, *files))
            verdicts[(self.reading(seal), all(alone), self.reading(seal, *files))] += 1
        self.assertTrue(len(verdicts) == 4 and min(verdicts.values()) > 5, verdicts)


class Drawing(Case):
    def test_sizes(self):
        plain, spare = ref.Book([sale("one", 5, 1)], SECRET, (0, 9, 9)).document(), Counter()
        for _ in range(150):
            entries = self.rng.choice([self.rng.randint(1, 30), self.rng.randint(1, 3000), self.rng.randint(1, 10 ** 7)])
            share, sure = (sorted(self.rng.sample(range(1, most), 2)) for most in (60, 200))
            seal = ref.numbered({**plain, "entries": str(entries)})
            draw = json.loads(self.ask("--draw", self.save("seal.json", seal), "--beacon", BEACON, "--share", "{}/{}".format(*share), "--confidence", "{}/{}".format(*sure)))
            spare[int(draw["size"]) - ref.smallest_sample(entries, share, sure)] += 1
            self.assertEqual((draw["by"], draw["among"], draw["atLeastFalse"]), ("entries", str(entries), str(-(-entries * share[0] // share[1]))))
            self.assertEqual(draw["drawn"], [str(at) for at in ref.draw(seal["seal"], BEACON, entries, int(draw["size"]))])
        self.assertTrue(set(spare) <= {0, 1} and spare[1] < 5, spare)
        many = self.save("many.json", ref.numbered({**plain, "entries": "30001"}))
        for beacon, share, confidence, why in ((BEACON, "1/30001", "3/4", "22501 draws are needed, more than 20000: ask for the whole journal"), ("today", "1/5", "1/2", "--beacon: Expected 64"),
                                               *((BEACON, bad, "1/2", "expected a fraction") for bad in ("0/5", "5/5", "6/5", "1/0", "01/20", "1", "a/b", "-1/5", "1/99999999999"))):
            self.refuse(why, "--draw", many, "--beacon", beacon, "--share", share, "--confidence", confidence)

    def test_answer_a_draw_with_other_entries(self):
        kinds = Counter()
        for _ in range(30):
            rows = random_rows(self.rng, self.rng.randint(8, 40))
            times = sorted(ref.Entry(row).known() for row in rows)
            first = (0, times[len(times) // 3], times[len(times) // 3])
            old, _ = self.sealed(rows, first, name="old")
            before, prior = len(ref.Book(rows, SECRET, first).entries), json.loads(old.read_text())
            book = ref.Book(rows, SECRET, (first[1], times[-1], times[-1]))
            told = raw(statement_of(book))
            seal, files = self.sealed(rows, book.period, "--prior", old, "--statement", self.save("statement.json", told))
            self.assertEqual(seal.read_text(), ref.dump(book.document(told, prior)))
            self.ask("--check", seal, "--prior", old)
            head, new = book.head(told, prior), len(book.entries) - before
            paths = self.rng.sample([f"{unit.name}|{line.name}" for unit in book.units for line in unit.below], 3)
            share = self.rng.choice([(1, 9), (1, 3), (9, 10)])
            terms = ["--beacon", BEACON, "--share", "{}/{}".format(*share), "--confidence", "9/10"]
            for by, among, *more in (("entries", len(book.entries)), ("entries", new, "--since", old), *((path, sum(row[-1] for row in book.amounts(path)), "--by", path) for path in paths)):
                if not 0 < among < 2 ** 64:
                    self.refuse("nothing moved in the period" if by != "entries" and not among else "No entry became known since" if not among else "2^64 or more moved", "--draw", seal, *terms, *more)
                    continue
                draw = json.loads(self.ask("--draw", seal, *terms, *more))
                numbers = [at + (before if "--since" in more else 0) for at in ref.draw(head["seal"], BEACON, among, int(draw["size"]))]
                self.assertEqual((draw["by"], draw["among"], draw["drawn"]), (by, str(among), [str(at) for at in numbers]))
                holders = book.holders(by, numbers) if "--by" in more else [(at, None, None) for at in numbers]
                shown = self.ask("--disclose", *terms, *more, *files)
                self.assertEqual(shown, ref.dump(book.disclose(head, [at for at, *_ in holders], postings=True)))
                names = [{"number": str(at), "entry": book.entries[place].id, "move": None if step is None else str(step), "side": None if side is None else ref.SIDES[side]}
                         for at, (place, step, side) in zip(numbers, holders)]
                self.assertEqual(self.right(shown, "--seal", seal, *terms, *more)["found"], names)
                left_out = self.rng.choice(holders)[0]
                rest = {at for at, *_ in holders} - book.with_corrections([left_out])
                why = "is not disclosed" if rest else "shows nothing that is under the seal"
                self.wrong(why, book.disclose(head, rest, postings=True), "--seal", seal, *terms, *more)
                self.wrong("is not disclosed", book.disclose(head, [at for at, *_ in holders]), "--seal", seal, *terms, *more)
                kinds[by if by == "entries" else "line", bool(more)] += 1
        self.assertGreater(min(kinds.values()), 10, kinds)
        by = [*terms, "--by", "cr|asset/cash"]
        for why, *args in (("--by needs the file of the seal", "--check", self.folder / "right.json", *by), ("--since needs the file of the seal", "--check", self.folder / "right.json", *terms, "--since", old),
                           ("names another prior seal", "--draw", seal, *terms, "--since", seal), ("--since draws entries", "--draw", seal, *by, "--since", old),
                           ("a disclosure. The file of the seal is needed here", "--draw", self.folder / "right.json", *terms), ("the seal does not open that line", "--draw", seal, *by[:-1], "cr|asset/nothing")):
            self.refuse(why, *args)

    def test_bury_one_large_false_sale_among_many_small_ones(self):
        rows, period, seen = [sale(f"sale-{at}", 3000 if at == 300 else 10, 1000 + at) for at in range(301)], (1000, 2000, 2000), Counter()
        seal, files = self.sealed(rows, period)
        for turn in range(30):
            for by in ("entries", "cr|revenue/sales"):
                terms = ["--beacon", f"{turn:064x}", "--share", "1/2", "--confidence", "19/20", "--by", by]
                found = [row["entry"] for row in self.right(self.ask("--disclose", *terms, *files), "--seal", seal, *terms)["found"]]
                seen[by] += "sale-300" in found
                if others := {*found} - {found[0]}:
                    self.wrong("is not disclosed", self.ask("--disclose", *others, "--postings", *files), "--seal", seal, *terms)
        self.assertTrue(seen["entries"] <= 3 and seen["cr|revenue/sales"] >= 26, seen)


class Matching(Case):
    def flow(self, own, kind, unit, receiver, amount):
        inward = receiver == own
        if kind == "goods":
            ends = [self.rng.choice(["in:bought", "in:given"]), "held:free"] if inward else ["held:free", self.rng.choice(["out:sold", "out:given"])]
        elif kind == "custody":
            ends = self.rng.choice([["custody:owner", "held:custody"], ["held:away", "held:free"]] if inward else [["held:custody", "custody:owner"], ["held:free", "held:away"]])
        else:
            ends = (["equity:contributed", CASH] if kind == "money" else ["expense:other", self.rng.choice(ref.CLAIMS.split())])[::1 if inward else -1]
        return move_of(unit, amount, *ends)

    def match(self, books, *more, faces=()):
        paths = []
        for own, rows in books.items():
            files = self.sealed(rows, (0, 10 ** 7, 10 ** 7), name=own)[1]
            paths.append(self.save(f"{own}-shows.json", self.ask("--disclose", "--face", next(row["at"]["party"] for row in rows if row["at"]), *faces, *files)))
        return json.loads(self.ask("--match", *paths, *more)), [path.read_text() for path in paths]

    def test_show_a_partner_only_some_of_the_deals_or_other_amounts(self):
        for _ in range(40):
            books, expected = {"lantern": [], "vega": []}, {}
            for number in range(1, 9):
                flows = [(kind, "cr" if kind in ("money", "claims") else self.rng.choice(["item:plate", "item:ore"]), self.rng.choice(list(books)), 1000 * number + self.rng.randint(1, 999))
                         for kind in self.rng.sample(["goods", "custody", "money", "claims"], self.rng.randint(1, 3))]
                shared, place, liar = self.rng.random() < 0.7, self.rng.choice(["aurora", "borealis"]), self.rng.choice(list(books))
                plant = self.rng.choice(["none", "none", "amount", "direction", "time", "tick", "missing"]) if shared else "none"
                views, late = {own: list(flows) for own in books}, {"time": [-10_001, 10_001, 50_000], "tick": [-10_000, 9_999, 10_000]}.get(plant, [0])
                kind, unit, receiver, amount = flows[0]
                if plant in ("amount", "direction"):
                    views[liar][0] = (kind, unit, receiver, amount + self.rng.choice([-1, 1, 500])) if plant == "amount" else (kind, unit, ({*books} - {receiver}).pop(), amount)
                fields = {}
                for column, own in enumerate(books):
                    if plant == "missing" and own == liar:
                        continue
                    time = 100_000 * number + (self.rng.choice(late) if own == liar else 0)
                    cost = move_of("cr", 7_000_000 + 10 * number + column, {"account": "asset:stock", "item": "plate"}, {"account": "expense:goods", "purpose": f"{own}-plan"})
                    moves = [self.flow(own, *flow) for flow in views[own]] + [cost]
                    books[own].append(row_of(f"{own}-{number}", self.rng.sample(moves, len(moves)), (time, time, time + 3), entity=own, evidence=[f"deal-{number}" if shared else f"{own}-{number}"],
                                             at={"place": place, "party": "vega" if own == "lantern" else "lantern"}))
                    for *key, size in views[own]:
                        fields.setdefault(tuple(key), [None if plant == "missing" and own == liar else 0 for own in books])[column] = size
                expected[number] = {"missing": "missing", "none": "agrees", "tick": "agrees"}.get(plant, "differs"), fields
            for own, rows in books.items():
                rows.append(row_of(f"{own}-alone", [move_of("cr", 9_999_991, "revenue:goods", CASH)], (1, 1, 1), entity=own))
            found, shown = self.match(books)
            told = {}
            for deal in found["deals"]:
                told[int((deal["a"] or deal["b"])[0].split("-")[1])] = deal["verdict"], {(row["field"], row["unit"], row["to"]): [None if row[key] is None else int(row[key]) for key in "ab"] for row in deal["fields"] if row["to"]}
            self.assertEqual(told, expected)
            counts = Counter(verdict for verdict, _ in expected.values())
            self.assertEqual([int(found[key]) for key in ("agrees", "differs", "missing", "notShown")], [counts["agrees"], counts["differs"], counts["missing"], 0])
            self.assertEqual((found["a"]["closedEntries"], found["b"]["closedEntries"]), ("1", "1"))
            for own, text in zip(books, shown):
                self.assertEqual([hidden for hidden in ("9999991", "expense-plan", f"{own}-plan", "treasury", *(str(7_000_000 + 10 * number + column) for number in range(1, 9) for column in (0, 1))) if f'"{hidden}"' in text], [])

    def test_deals_without_a_common_receipt(self):
        ends = {"lantern": (("held:free", "out:sold"), ("revenue:goods", CASH)), "vega": (("in:bought", "held:free"), (CASH, "asset:stock"))}
        deals = lambda own, other, *rows: [row_of(name, [move_of("item:plate", 5, *ends[own][0]), move_of("cr", price, *ends[own][1])], [time] * 3, entity=own, evidence=[name],
                                                  at={"place": place, "party": other}) for name, place, time, price in rows]
        one, two, apart = ("s", "aurora", 1000, 50), ("t", "aurora", 2000, 50), {"s": "missing", "b": "missing"}
        for sold, bought, told in (([one], [("b", "aurora", 11_000, 50)], {"s b": "agrees"}), ([one], [("b", "aurora", 11_001, 50)], apart), ([one], [("b", "borealis", 1000, 50)], apart),
                                   ([one], [("b", None, 1000, 40)], {"s b": "differs"}), ([one, two], [("b", "aurora", 1900, 50), ("c", "aurora", 9000, 50)], {"t b": "agrees", "s c": "agrees"})):
            found = self.match({"lantern": deals("lantern", "vega", *sold), "vega": deals("vega", "lantern", *bought)})[0]
            self.assertEqual({" ".join([*deal["a"], *deal["b"]]): deal["verdict"] for deal in found["deals"]}, told)

    def test_corrections_third_parties_and_other_names(self):
        at = {"place": "aurora", "party": "vega"}
        fee, freight = move_of("cr", 77_777, CASH, "expense:fee"), move_of("cr", 70, CASH, {"account": "expense:freight", "party": "kestrel"})
        nobody = move_of("cr", 5, *({"account": own, "party": None} for own in ("liability:payable", "expense:other")))
        entry = lambda name, amount, *moves, known=51, **more: row_of(name, [move_of("cr", amount, "revenue:goods", CASH), *moves], (50, 50, known), evidence=["fill-1"], at=at, **more)
        bought = lambda own, amount: {own: [row_of("buy", [move_of("cr", amount, CASH, "asset:stock")], (52, 52, 53), entity=own, evidence=["fill-1"], at={"party": "lantern"})]}
        found, shown = self.match({"lantern": [entry("sale", 900, fee, nobody), entry("fix", 100, fee, known=61, corrects="sale", revision=2)], **bought("vega", 1000)})
        self.assertEqual((found["verdict"], found["deals"][0]["a"], found["deals"][0]["paysFee"], '"77777"' in shown[0]), ("agrees", ["sale", "fix"], {"a": True, "b": False}, False))
        toll = lambda own, other, *ends: {own: [row_of("toll", [move_of("cr", 9, *ends)], (50, 50, 51), entity=own, evidence=["toll-1"], at={"party": other})]}
        self.assertEqual(self.match({**toll("lantern", "vega", CASH, "expense:fee"), **toll("vega", "lantern", "revenue:service", CASH)})[0]["verdict"], "agrees")
        books = {"lantern": [entry("sale", 900, freight)], **bought("vega", 900)}
        self.assertEqual([self.match(books, faces=faces)[0]["verdict"] for faces in ((), ["--parties"])], ["not-shown", "agrees"])
        books = {"lantern": [entry("sale", 900)], **bought("vega-trading", 900)}
        self.assertEqual([self.match(books, *more)[0]["verdict"] for more in ((), ("--names", "vega,lantern"))], ["missing", "agrees"])


class Page(Case):
    def test_commands_and_numbers(self):
        page = PAGE.read_text()
        (self.folder / "examples").symlink_to(ref.ROOT / "examples")
        done = subprocess.run(["bash", "-ec", "\n".join(re.findall(r"```sh\n(.*?)```", page, re.S))], cwd=self.folder, capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        read = lambda name: (self.folder / name).read_bytes()
        periods = [tuple(int(json.loads(read(f"examples/{name}.policy.json"))["period"][key]) for key in ("fromMs", "toMs", "knownByMs")) for name in ("plates/week-1", "plates/week-2", "seal/vega")]
        week_1, week_2, vega = (ref.Book(read(f"{own}.ndjson").decode().splitlines(), read(f"examples/seal/{own}.secret").decode(), period) for own, period in zip(("lantern", "lantern", "vega"), periods))
        first = week_1.document(read("week-1.json"))
        second = week_2.document(read("week-2.json"), first)
        head = week_2.head(read("week-2.json"), first)
        lender, match, draw, auditor = map(json.loads, done.stdout.splitlines())
        facing = lambda book, party: [at for at, entry in enumerate(book.entries) if entry.at[5] == party]
        made = {"week-1.seal.json": first, "week-2.seal.json": second, "vega.seal.json": vega.document(), "vega-sees.json": week_2.disclose(head, facing(week_2, "vega"), face="vega"),
                "vega-shows.json": vega.disclose(vega.head(), facing(vega, "lantern"), face="lantern"), "lender-sees.json": week_2.disclose(head, lines=["cr|asset/cash"]),
                "auditor-sees.json": week_2.disclose(head, map(int, draw["drawn"]), postings=True)}
        self.assertEqual([name for name, document in made.items() if read(name) != raw(document)], [])
        cash = lambda key: f"{int(lender['lines'][0][key]) // 100:,}.00"
        paid = lambda deal, side: next(f"{row['a' if side else 'b'] and '100 plates, '}{int(row['a' if side else 'b']) / 100:,.2f}" if row["a" if side else "b"] else "nothing" for row in deal["fields"] if row["field"] == "money")
        told = [f"<br/>{first['entries']} entries", f"<br/>{second['entries']} entries", f"its {len(made['vega-sees.json']['journal']['entries'])} deals", f"{draw['size']} random entries",
                f"of the {draw['among']} entries were false, {draw['size']} random ones", f"The {len(week_2.entries) - len(week_1.entries)} entries since",
                f"cash of {cash('opening')} + {cash('in')} in − {cash('out')} out = {cash('closing')}",
                *(f"| `{deal['refs'][0]}` | {paid(deal, 1)} | {paid(deal, 0)} | `{deal['verdict']}` |" for deal in match["deals"]),
                *(f"that fewer than 1/{of} are false | " + ", ".join(f"{ref.smallest_sample(many, (1, of), (19, 20))} of {many:,}" for many in sizes) + " |"
                  for of, sizes in ((20, (20, 100, 1000, 10 ** 6)), (100, (100, 1000, 10 ** 6))))]
        self.assertEqual([text for text in told if text not in page], [])
        validator = Draft202012Validator(json.loads(SCHEMA.read_text()))
        for document in (*made.values(), lender, match, draw, auditor, self.right(made["lender-sees.json"], self.folder / "week-2.seal.json")):
            validator.validate(document)
            self.assertFalse(validator.is_valid({**document, "extra": 1}))

    def test_every_row_has_a_test_and_every_name_a_function(self):
        page = PAGE.read_text()
        rows = re.findall(r"^\| ([^|]+) \|", page[page.index("| Somebody tries to |"):page.index("## The exact bytes")], re.M)[1:]
        tests = {name for case in Case.__subclasses__() for name in vars(case)}
        self.assertEqual([row for row in rows if "test_" + re.sub(r"\W+", "_", row.lower()) not in tests], ["Leave something out, or seal an invented deal"])
        for module, name in re.findall(r"`(\w+)::(\w+)`", page):
            self.assertRegex((ref.ROOT / f"crates/digest/src/{module}.rt").read_text(), rf"(?m)^pub fn {name}\(")


if __name__ == "__main__":
    BIN = sys.argv.pop(1)
    unittest.main()
