"""Check gaiap book: small stories, the guide, Lantern, all that it refuses, and random worlds against a second calculation."""

from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import copy
from fractions import Fraction
from itertools import zip_longest
from multiprocessing import get_context
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
BOOK, LANTERN = ROOT / "examples/book", ROOT / "examples/lantern"
sys.path[:0] = [str(BOOK), str(LANTERN)]

from book_events import US, World, rows_of
from book_refused import AURORA, CHAINS, EDGES, EVENTS, FEE, FIELDS, FOUNDRY, HUGE, JOB, OPTIONAL, POLICIES, RIGHT, START, TRIP, VEGA, asset, begin, bill, cash, contributed, good, into, line, ore, quote, spend, till
from book_replay import COST, DIMS, INCOME, LOTS, MONEY, RANKS, TAKES, code, journal, replay
import make
import plan
import stories
import world as lantern
import source

PROGRAM = Path(sys.argv.pop(1)).resolve()
GUIDE = (ROOT / "docs/events.md").read_text()
SCHEMA = Draft202012Validator(json.loads((ROOT / "schema/event-v1.schema.json").read_text()))
POLICY = make.policy()
UNITS = ("cr", "ms", "count", "clock", "item:", "unpriced:", "metric:", "share:")
WORLDS, SIZE = 120, 45


def lines(rows):
    return "".join(json.dumps(row) + "\n" for row in rows)


def read(text):
    return [json.loads(line) for line in text.splitlines()]


def gaiap(*words, **files):
    with tempfile.TemporaryDirectory() as folder:
        for name, text in files.items():
            Path(folder, name).write_text(text)
        done = subprocess.run([PROGRAM, *words], cwd=folder, capture_output=True, text=True)
    return done.stdout, done.stderr.removeprefix("GAIAP: ").strip()


def book(events, policy=POLICY, prior=None):
    words, files = (["--prior", "prior"], {"prior": prior}) if prior is not None else ([], {})
    return gaiap("book", *words, "events", "policy", events=events if isinstance(events, str) else lines(events), policy=json.dumps(policy), **files)


class Saves:
    def __init__(self, folder, each, policy=POLICY):
        self.home, self.each, self.runs = Path(folder), str(each), 0
        self.at = self.home / "books"
        Path(self.home, "policy").write_text(json.dumps(policy))

    def book(self, events, *words, **files):
        for name, text in {"events": lines(events), **files}.items():
            Path(self.home, name).write_text(text)
        done = subprocess.run([PROGRAM, "book", "--saved", "books", "--per-file", self.each, *words, "events", "policy"], cwd=self.home, capture_output=True, text=True)
        return done.stdout, done.stderr.removeprefix("GAIAP: ").strip()

    def stop_before_the_end(self, events):
        before = self.home / f"before-{self.runs}"
        self.runs += 1
        shutil.copytree(self.at, before)
        said = self.book(events)
        for path in self.at.iterdir():
            if path.name != "books.json":
                shutil.copy(path, before)
        self.at = self.at.rename(self.home / f"after-{self.runs}")
        self.at = before.rename(self.home / "books")
        return said


def booked(events, policy=POLICY):
    out, why = book(events, policy)
    if why:
        raise AssertionError(why)
    return read(out)


def cells(entry, move):
    out = []
    for end in (move["from"], move["to"]):
        at = {**entry["at"], **end}
        out.append((move["unit"], end["account"], *(at.get(dim) if dim in TAKES[code(end["account"])] else None for dim in DIMS)))
    return out


def balances(entries, known=None, since=None, until=None):
    sums = Counter()
    for entry in entries:
        time = int(entry["effectiveMs"])
        if (known is None or int(entry["admittedMs"]) <= known) and (since is None or time > since) and (until is None or time <= until):
            for move in entry["moves"]:
                for cell, sign in zip(cells(entry, move), (-1, 1)):
                    sums[cell] += sign * int(move["amount"])
    return {cell: amount for cell, amount in sums.items() if amount}


def meant(sums, text):
    words = text.split()
    unit = words.pop(0) if words[0].startswith(UNITS) else "cr"
    own = dict(word.split("=", 1) for word in words[1:])
    exact = (unit, words[0], *(own.get(dim) for dim in DIMS))
    return [exact] if exact in sums else [cell for cell in sums if cell[:2] == exact[:2] and all(cell[2 + DIMS.index(dim)] == value for dim, value in own.items())]


def total(sums, *heads):
    return sum(amount for cell, amount in sums.items() if cell[0] == "cr" and cell[1].startswith(heads))


class Case(unittest.TestCase):
    maxDiff = 3000

    def agree(self, sums, worked):
        found = {text: meant(sums, text) for text in worked}
        self.assertEqual({text: str(sum(sums[cell] for cell in found[text])) for text in worked}, worked)
        named = {cell for own in found.values() for cell in own}
        self.assertEqual([cell for cell in sums if cell[0] == "cr" and not cell[1].startswith("memo:") and cell not in named], [], "nobody worked these out")

    def written(self, folder, files):
        for name, text in files.items():
            self.assertEqual((folder / name).read_text(), text, f"{name} is not what its maker writes")

    def sums_hold(self, text):
        found = re.findall(r"((?:−?[\d(][\d.,()]* [+−×÷] )+[\d.,()]+) = (−?[\d.,]*\d)", text)
        number = lambda words: eval(re.sub(r"[\d.]+", r"Fraction('\g<0>')", words.replace(",", "").translate(str.maketrans("−×÷", "-*/"))))
        self.assertGreater(len(found), 9)
        for worked, says in found:
            self.assertEqual(number(worked), number(says), f"{worked} = {says}")


class Stories(Case):
    def test_the_files_are_what_the_stories_say(self):
        self.written(BOOK, make.files())
        self.assertEqual({f"cases/{path.name}" for path in (BOOK / "cases").iterdir()}, {name for name in make.files() if name.startswith("cases/")})

    def test_every_story_ends_as_worked_out_by_hand(self):
        for name, worked in json.loads((BOOK / "expected.json").read_text()).items():
            with self.subTest(name):
                entries = booked((BOOK / "cases" / f"{name}.ndjson").read_text())
                self.agree(balances(entries), worked["end"])
                for time, then in worked.get("then", {}).items():
                    self.agree(balances(entries, known=int(time)), then)

    def test_every_kind_of_event_has_a_story(self):
        self.assertEqual({event[0] for case in make.CASES for event in case["events"]}, set(RANKS))

    def test_every_sum_in_the_text_is_right(self):
        self.sums_hold((BOOK / "README.md").read_text())


class Guide(Case):
    def test_every_example_moves_what_stands_below_it(self):
        events, chapters = [], []
        for body, told in re.findall(r"```json\n(.*?)```\n((?:> [^\n]*\n)?)", GUIDE, re.S):
            reader, rest, names = json.JSONDecoder(), body.strip(), []
            while rest:
                row, end = reader.raw_decode(rest)
                kind, data, at = row.pop("kind"), row.pop("data"), row.pop("at", {})
                rest, name = rest[end:].strip(), row.get("id", f"g{len(events) + 1}")
                if "effectiveMs" in row:
                    row["t"] = int(row.pop("effectiveMs"))
                events.append((kind, data, at, {**row, "id": name}))
                names.append(name)
            chapters.append((names, told.strip("> \n").split("<br/>")))
        entries = defaultdict(list)
        for entry in booked(make.written(events)):
            entries[entry["id"].split("/r")[0]].append(entry)
        shown = lambda unit, amount: f"{amount / 100:,.2f}" if unit == "cr" else f"{amount // 3_600_000} h" if unit == "ms" else f"{amount} {re.sub('^(item|metric|unpriced):', '', unit)}"
        for names, told in chapters:
            with self.subTest(names):
                sums = Counter()
                for entry in (entry for name in names for entry in entries[name]):
                    for move in entry["moves"]:
                        sums[entry["id"], move["from"]["account"], move["to"]["account"], move["unit"]] += int(move["amount"])
                rows = [f"`{source}` → `{target}` {shown(unit, amount)}" for (_, source, target, unit), amount in sums.items()]
                self.assertEqual([row for row in told if row not in rows], [])
                self.assertEqual([row for row in rows if row not in told and "`memo:" not in row], [])
        self.assertEqual({event[0] for event in events}, set(RANKS))

    def test_every_kind_has_a_row_with_its_lines_and_a_chapter(self):
        rows = re.findall(r"^\| \[`(\w+)`\]\(#(\w+)\) \| [^|]+ \|([^|]*)\|", GUIDE, re.M)
        table = [(kind.name, kind.name, [f"**{word}**" for word in kind.needs] + kind.takes) for kind in source.kinds()]
        said = [(name, link, sorted(re.sub(r"\*\*(.*?)\*\*", lambda bold: " ".join(f"**{word}**" for word in bold[1].split()), own).split())) for name, link, own in rows]
        self.assertEqual(sorted(said), sorted((name, link, sorted(own)) for name, link, own in table))
        self.assertEqual({name for name, *_ in rows}, set(re.findall(r"^### `(\w+)`$", GUIDE, re.M)))

    def test_guide_program_and_replay_know_the_same_words(self):
        self.assertEqual([source.words(name) for name in ("MONEY", "COSTS", "INCOME")], [MONEY, COST, INCOME])
        money, cost = (re.search(rf"^\| {head} word \|.*?\n\n", GUIDE, re.M | re.S)[0] for head in ("Money", "Cost"))
        self.assertEqual(dict(re.findall(r"`(\w+)` \| `([\w:]+)`", money)), MONEY)
        self.assertEqual(set(re.findall(r"`(\w+)` \|", cost)), set(COST))
        begins = re.search(r"^\| `begin` `as` \|.*?\n\n", GUIDE, re.M | re.S)[0].splitlines()[2:]
        said = {kind: set(re.findall(r"`((?:asset|held):[\w:]+)`", row)) for row in begins if row for kind in re.findall(r"`(\w+)`", row.split("|")[1])}
        self.assertEqual({kind: account for kind, account in said.items() if kind not in ("bid", "contract", "claim", "right", "prepaid")},
                         {kind: {account for account in (held, cost) if account} for kind, (held, _, cost, _) in LOTS.items() if kind not in ("bid", "contract", "claim", "right", "prepaid")})
        order = re.search(r"^\| By kind, in this order \| (.*) \|$", GUIDE, re.M)[1].replace("what is given up", "").split(";")
        self.assertEqual([set(re.findall(r"`(\w+)`", part)) for part in order[:-1]], [{kind for kind in RANKS if RANKS[kind] == rank} - {"void"} for rank in range(10)])

    def test_the_program_says_what_the_guide_quotes(self):
        quoted = re.findall(r"^\| `([^`]+)` \|", GUIDE.split("## What is refused")[1], re.M)
        said = [row[0] for row in EVENTS + FIELDS]
        self.assertGreater(len(quoted), 8)
        self.assertEqual([text for text in quoted if not any(one.endswith(f": {text}") for one in said)], [])

    def test_it_is_short(self):
        self.assertLessEqual(len(GUIDE.splitlines()), 600)


class Lantern(Case):
    @classmethod
    def setUpClass(cls):
        cls.told, cls.policy, cls.worked = read((LANTERN / "events.ndjson").read_text()), json.loads((LANTERN / "policy.json").read_text()), json.loads((LANTERN / "expected.json").read_text())
        cls.entries = booked(cls.told, cls.policy)
        cls.sums = balances(cls.entries)

    def test_the_files_are_what_the_makers_write(self):
        self.written(LANTERN, lantern.files())

    def test_ten_days_end_as_worked_out_by_hand(self):
        self.agree(self.sums, self.worked["closing"])
        held = Counter()
        for cell, units in self.sums.items():
            if cell[0].startswith("item:") and cell[1] in ("held:free", "held:reserved"):
                held[f"{cell[2]} {cell[0].removeprefix('item:')}"] += units
        self.assertEqual({name: str(units) for name, units in held.items()}, self.worked["held"])

    def test_every_purpose_brings_what_the_page_says(self):
        results = Counter()
        for cell, amount in self.sums.items():
            if cell[1].startswith(("revenue:", "expense:")) and cell[0] == "cr":
                results[cell[2 + DIMS.index("purpose")] or "unassigned"] -= amount
        self.assertEqual({name: str(amount) for name, amount in results.items()}, self.worked["results"])
        self.assertEqual(str(sum(results.values())), self.worked["net"])

    def test_a_late_receipt_changes_day_three(self):
        for which, known in (("then", plan.DAY_THREE_KNOWN), ("now", plan.KNOWN)):
            since, until = plan.DAY_THREE
            all_days, day = balances(self.entries, known, None, until), balances(self.entries, known, since, until)
            found = {"cash": total(all_days, "asset:cash"), "stock": total(all_days, "asset:stock"), "receivables": total(all_days, "asset:receivable"),
                     "unidentified": -total(all_days, "equity:unidentified"), "supplies": total(day, "expense:supplies"), "result": -total(day, "revenue:", "expense:")}
            self.assertEqual({name: str(amount) for name, amount in found.items()}, {name: row[which] for name, row in self.worked["dayThree"].items()}, which)

    def test_what_the_pilots_sold_between_two_public_files(self):
        days = balances(self.entries, plan.KNOWN, plan.moment("2 04:13"), plan.moment("10 04:13"))
        self.assertEqual(-total(days, "revenue:goods"), stories.SOLD_IN_EIGHT_DAYS)

    def test_every_story_names_events_that_are_there(self):
        for title, _, told, _ in stories.STORIES:
            for name in told:
                self.assertTrue(stories.names(self.told, name), f"{title}: {name}")
        for text, _ in stories.TRAPS:
            for name in re.findall(r"`([^`]+)`", text):
                self.assertTrue(stories.names(self.told, name) or any(event.get("at", {}).get("lot") == name for event in self.told), name)

    def test_every_sum_in_the_page_is_right(self):
        self.sums_hold((LANTERN / "README.md").read_text())

    def test_a_journal_that_grows_every_evening_is_the_same(self):
        whole, so_far = book(self.told, self.policy)[0], ""
        for evening in range(plan.START, plan.KNOWN + plan.DAY, plan.DAY):
            news, why = book([event for event in self.told if int(event["admittedMs"]) <= evening], self.policy, so_far or None)
            self.assertEqual(why, "")
            self.assertTrue(whole[len(so_far):].startswith(news))
            so_far += news
        self.assertEqual(so_far, whole)

    def test_saved_books_that_grow_every_evening_are_the_same(self):
        whole = book(self.told, self.policy)[0]
        for each in (1, 25, 4096):
            with self.subTest(each), tempfile.TemporaryDirectory() as folder:
                saves, so_far, last = Saves(folder, each, self.policy), "", -1
                for evening in range(plan.START, plan.KNOWN + plan.DAY, plan.DAY):
                    news, why = saves.book([event for event in self.told if last < int(event["admittedMs"]) <= evening])
                    self.assertEqual(why, "")
                    so_far, last = so_far + news, evening
                self.assertEqual(so_far, whole)


class Saved(Case):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.saves = Saves(folder.name, 1)
        self.told = make.written([START, spend(5, *FEE), TRIP, (*spend(7, into("trip-1")), {"t": 30_000}), ("void", {}, {}, {"corrects": "e4", "revision": 2, "known": 50_000}), (*spend(6, *FEE), {"t": 9_000, "known": 60_000})])
        self.whole = book(self.told)[0]

    def refuse(self, why, events, *words, **files):
        with self.subTest(why):
            before = {path.name: path.read_bytes() for path in self.saves.at.glob("*")}
            self.assertEqual(self.saves.book(events, *words, **files), ("", why))
            self.assertEqual({path.name: path.read_bytes() for path in self.saves.at.glob("*")}, before)

    def test_only_new_events_are_told_and_known_ones_change_nothing(self):
        first = self.saves.book(self.told[:3])[0]
        self.assertEqual(self.saves.book(self.told[1:3]), ("", ""))
        self.assertEqual(self.saves.book([]), ("", ""))
        self.assertEqual((first + self.saves.book(self.told[2:])[0], self.saves.book(self.told)), (self.whole, ("", "")))

    def test_an_old_journal_can_begin_the_saved_books(self):
        prior = book(self.told[:4])[0]
        self.assertEqual(self.saves.book(self.told[:4], "--prior", "prior", prior=prior), ("", ""))
        self.refuse("These books are saved already. Leave out --prior", self.told, "--prior", "prior", prior=prior)
        self.assertEqual(prior + self.saves.book(self.told[4:])[0], self.whole)

    def test_what_saved_books_do_not_take(self):
        self.assertEqual(self.saves.book([]), ("", "No events"))
        self.assertEqual(self.saves.book(self.told[:5])[1], "")
        late = self.told[5]
        self.refuse("e2: the same identity tells two stories", [{**self.told[1], "evidence": []}])
        self.refuse("e6: Mixed scope", [{**late, "epoch": "s2"}])
        self.refuse("e6: The saved books cover all that was known by 50000. News needs a later admittedMs", [{**late, "observedMs": None, "admittedMs": "50000"}])
        void = {**self.told[4], "id": "e9", "admittedMs": "70000"}
        self.refuse("e9: The corrected event is missing", [{**void, "corrects": "e7"}])
        for own in ({}, {"corrects": "e2", "effectiveMs": "31000"}):
            self.refuse("e9: What it corrects has another time, or was corrected before", [{**void, "observedMs": None, **own}])
        policy = self.saves.home / "policy"
        policy.write_text(json.dumps({**POLICY, "entity": "vega"}))
        self.refuse("The policy is for another entity", [late])

    def test_what_was_over_or_missing_long_ago_is_remembered(self):
        ship, pause = [asset("hauler-1")], spend(1, *FEE)
        gone = [("gap", {"how": "missing", "goods": ore(3), "cash": [till(40)]}, FOUNDRY), ("gap", {"how": "missing", "plant": ship})]
        told = make.written([
            START, TRIP, spend(7, into("trip-1")), ("close", {"into": [line("waste")]}, {"lot": "trip-1"}), pause, pause, spend(8, into("trip-1")), pause, begin("trip-1", "run"), pause,
            *gone, pause, pause, ("gap", {"how": "found", "plant": ship}), pause, gone[1], pause, pause, ("gap", {"how": "given-up", "goods": ore(None), "cash": [till(None)]}, FOUNDRY), pause,
            ("gap", {"how": "given-up", "plant": ship}), pause, pause, ("count", {"goods": [good("hauler", 0, lot="hauler-1")]}), pause, ("count", {"goods": [good("hauler", 1, lot="hauler-1")]}), pause])
        taken, so_far, refused = [], "", []
        for event in told:
            out, why = book([*taken, event])
            news, said = self.saves.book([event])
            self.assertEqual((so_far + news if not said else "", said), (out, why), event["id"])
            if why:
                refused.append(why)
            else:
                taken, so_far = [*taken, event], out
        self.assertEqual(refused, ["e7: trip-1 has ended", "e27: hauler-1 has ended"])

    def test_a_run_that_was_stopped_leaves_no_trace(self):
        for path in (self.saves, twin := Saves(tempfile.mkdtemp(dir=self.saves.home), 4)):
            path.each = "4"
            path.book(self.told[:2])
        events = make.written([START, spend(5, *FEE), TRIP, begin("trip-2", "run"), *[("yield", {"final": True}, {"lot": name}) for name in ("trip-1", "trip-2")], begin("trip-3", "run"), ("yield", {"final": True}, {"lot": "trip-3"})])
        for part in (events[2:6], events[6:]):
            self.assertEqual(self.saves.stop_before_the_end(part), twin.book(part))
            self.saves.book(part)
            self.assertEqual(*[{path.name: path.read_bytes() for path in saves.at.iterdir()} for saves in (self.saves, twin)])

    def test_damaged_books_say_so(self):
        broken = "The saved books are damaged, or another version of gaiap wrote them. Delete their folder and book all events again, with --prior"
        self.saves.book(self.told[:5])
        for path in sorted(self.saves.at.iterdir()):
            if path.name == "lock":
                continue
            good = path.read_bytes()
            for bad in (None, b"{}\n", good[:-9], good.replace(b"gaiap-saved/1", b"gaiap-saved/0")):
                path.unlink() if bad is None else path.write_bytes(bad)
                if bad != good and not (bad is None and path.name == "books.json"):
                    said = self.saves.book(self.told[5:])
                    self.assertIn(said, [("", broken), (self.whole[-len(said[0]):], "")], f"{path.name}: {bad}")
                    if path.name.startswith(("books", "index")):
                        self.assertEqual(said, ("", broken), path.name)
            path.write_bytes(good)

    def test_a_folder_that_cannot_be_written(self):
        Path(self.saves.home, "books").write_text("")
        self.assertEqual(self.saves.book(self.told), ("", "Cannot write books"))


class Refusals(Case):
    def refuse(self, why, *given, **more):
        with self.subTest(why):
            self.assertEqual(book(*given, **more), ("", why))

    def test_what_the_books_cannot_take(self):
        for why, *events in EVENTS + CHAINS:
            self.refuse(why, make.written([START, *events]))

    def test_a_line_that_is_no_event(self):
        good = make.written([START, spend(5, *FEE)])
        for why, fields in FIELDS:
            self.refuse(why, [good[0], {**good[1], **fields}])
        for key in good[1].keys() - {"at"}:
            self.refuse(f"Line 2: {'' if key == 'id' else 'e2: '}Missing field {key}", [good[0], {name: value for name, value in good[1].items() if name != key}])
        text = lines(good)
        self.refuse("No events", "")
        self.refuse("Line 1: Missing field format", "{}\n")
        self.refuse("Line 1: This is no JSON: expected a JSON value at byte 0", "events\n")
        self.refuse("Line 3: This is no JSON: expected a proper string at byte 1", f"{text}{{\n")
        self.refuse("Line 3: This is no JSON: expected a JSON value at byte 0", f"{text}\n")

    def test_a_policy_that_means_nothing(self):
        for why, change in POLICIES:
            policy = copy.deepcopy(POLICY)
            change(policy)
            self.refuse(why, make.written([START]), policy)

    def test_a_policy_names_the_row_and_the_field_it_cannot_read(self):
        full = {**json.loads((LANTERN / "policy.json").read_text()), "prior": POLICY["period"], "limits": {"freshMs": "1", "idleMs": "1", "unexplained": "1", "reason": "Why"}}
        wrong = {(".".join(step for step in path if isinstance(step, str)), str(other)): (path, how, other) for path, how, other in bent(full) if isinstance(path[-1], str) and other not in ("-1", "0x1")}
        self.assertGreater(len(wrong), 150)
        for (name, _), (path, how, other) in wrong.items():
            why = book(make.written([START]), told_wrong(full, path, how, other))[1]
            *above, last = [rf"{step} {at + 1}( \S+)?: " if isinstance(at, int) else f"{step}: " for step, at in zip(path, (*path[1:], "")) if isinstance(step, str)]
            what = f"Missing field {path[-1]}" if how == "drop" else "Unexpected field colour" if path[-1] == "colour" else f"{last}Expected .*"
            if how == "drop" and name in OPTIONAL:
                self.assertEqual(why, "", name)
            else:
                self.assertRegex(why, f"^{''.join(above)}({what}|format: gaiap-policy/1 belongs here, not .*|A way that takes time names its ship.*|sold needs in depth.*)$")

    def test_a_policy_at_the_edge_of_what_fits(self):
        policy = copy.deepcopy(POLICY)
        for change in EDGES:
            change(policy)
            self.assertEqual(book(make.written([START]), policy)[1], "")

    def test_a_policy_that_lists_no_places_takes_them_all(self):
        policy = {**POLICY, "places": [], "purposes": []}
        quote(place="moon")(policy)
        self.assertEqual(book(make.written([START, ("move", {"goods": ore(), "to": {"place": "moon"}}, {**FOUNDRY, "purpose": "fun"})]), policy)[1], "")

    def test_a_prior_journal_that_tells_something_else(self):
        events = make.written([START, spend(5, *FEE), spend(6, *FEE)])
        prior = book(events[:2])[0]
        self.assertEqual(book(events, prior=prior), (book(events)[0].removeprefix(prior), ""))
        self.assertEqual(book(events, prior=book(events)[0]), ("", ""))
        self.refuse("The prior journal has another scope", [{**event, "epoch": "s2"} for event in events], prior=prior)
        self.refuse("The prior journal covers 10000 but tells another story at e2", [events[0], {**events[1], "evidence": []}], prior=prior)
        self.refuse("These events do not lead to e2 of the prior journal", events[:1], prior=prior)
        self.refuse("These events do not lead to e2 of the prior journal", [events[0], events[2]], prior=prior)

    def test_words_that_are_no_command(self):
        use = ("Usage: gaiap book [--prior JOURNAL.ndjson] EVENTS.ndjson POLICY.json\n"
               "       gaiap book --saved FOLDER [--per-file N] [--prior JOURNAL.ndjson] NEW-EVENTS.ndjson POLICY.json")
        for words in ([], ["events"], ["events", "policy", "more"], ["--after", "prior", "events", "policy"], ["events", "policy", "--saved"], ["--per-file", "0", "events", "policy"], ["--per-file", "few", "events", "policy"]):
            self.assertEqual(gaiap("book", *words), ("", use))
        self.assertEqual(gaiap("book", "events", "policy"), ("", "Cannot read events"))

    def test_the_largest_number_and_the_longest_name_fit(self):
        for gifts in (map(contributed, [HUGE, HUGE - 1]), [contributed(HUGE - 1 + HUGE - 1)], [("gain", {"how": "mined", "goods": [good("x" * 180, 1)]}, FOUNDRY)]):
            self.assertEqual(book(make.written([START, *gifts]))[1], "")

    def test_events_that_come_to_nothing(self):
        bought = {"known": 20_000}
        self.refuse("These events change nothing", make.written([("gain", {"how": "mined", "goods": [{"item": "ore", "units": "1", "place": "foundry"}]}, {}, bought), ("void", {}, {}, {"corrects": "e1", "revision": 2, **bought})]))

    def test_what_no_longer_fits_leaves_the_books(self):
        moment = {"t": 30_000}
        events = make.written([START, TRIP, *[(*spend(5, into("trip-1")), moment)] * 2, ("void", {}, {}, {"corrects": "e2", "revision": 2, "known": 50_000}),
                               *[("void", {}, {}, {"corrects": name, "revision": 2, "known": 60_000}) for name in ("e3", "e4")]])
        out, why = book(events)
        self.assertEqual(book(events[::-1]), (out, why))
        for known, cash in ((20_000, 100_00), (30_000, 99_90), (50_000, 100_00), (60_000, 100_00)):
            self.agree(balances(read(out), known=known), {"equity:opening": "-18000", "asset:stock": "1000", "asset:plant": "7000", "asset:cash": str(cash), "asset:wip": str(100_00 - cash)})

    def test_the_same_line_twice_counts_once(self):
        good = make.written([START, spend(5, *FEE)])
        turned = {key: dict(reversed(value.items())) if isinstance(value, dict) else value for key, value in reversed(good[1].items())}
        self.assertEqual(book([*good, turned, good[0]]), book(good))

    def test_every_text_of_the_program_is_heard_in_these_tests(self):
        said, own = [row[0] for row in EVENTS + CHAINS + FIELDS + POLICIES], Path(__file__).read_text()
        for path in [*source.HOME.glob("book/*.blood"), *source.HOME.glob("policy/*.blood")]:
            for text in source.said(path.read_text()):
                if not re.match(r"[A-Z\0].* ", text):
                    continue
                words = ".*".join(map(re.escape, text.split("\0")))
                self.assertTrue(any(re.search(f"{words}$", why) for why in said) or re.search(words, own), f"{path.name}: {text}")


def bent(value, path=()):
    if path:
        wrong = {str: [5, "-1", "0x1"], bool: ["true"], int: ["1"], list: [{}, "ore"], dict: [[], "ore"], type(None): [5]}[type(value)]
        yield from ((path, "set", other) for other in wrong)
        yield path, "drop", None
    if isinstance(value, dict):
        yield (*path, "colour"), "set", "red"
    for key, child in value.items() if isinstance(value, dict) else enumerate(value) if isinstance(value, list) else ():
        yield from bent(child, (*path, key))


def told_wrong(event, path, how, other):
    out = copy.deepcopy(event)
    *steps, last = path
    place = out
    for step in steps:
        place = place[step]
    if how == "drop":
        place.pop(last)
    else:
        place[last] = other
    return out


FORM = r"Missing field|Unexpected field|Expected |Noncanonical|Invalid public|Invalid revision|Unknown (?:kind|word|event version|basis)|an empty list|Goods need an item|Say when it happened|Nobody spends time"


def misjudged(job):
    before, event, after, path, how, other = job
    wrong = told_wrong(event, path, how, other)
    why, fits = book([*before, wrong, *after])[1], SCHEMA.is_valid(wrong)
    if not fits and not why or fits and why.startswith(f"Line {len(before) + 1}") and re.search(FORM, why):
        return f"{event['kind']} {'.'.join(map(str, path))} {how} {other}: the schema {'takes' if fits else 'refuses'} it, the program says {why or 'nothing'}"
    return None


class Form(Case):
    def test_the_schema_takes_every_event_that_is_booked(self):
        for path in [*(BOOK / "cases").iterdir(), LANTERN / "events.ndjson"]:
            for event in read(path.read_text()):
                self.assertEqual([error.message for error in SCHEMA.iter_errors(event)], [], event["id"])

    def test_the_schema_refuses_what_the_reader_refuses(self):
        jobs = {}
        for case in make.CASES:
            events = make.written(case["events"])
            for at, event in enumerate(events):
                for path, how, other in bent({key: event[key] for key in ("at", "data")} if at else event):
                    shape = (event["kind"], *(step for step in path if isinstance(step, str)), how, str(other))
                    jobs.setdefault(shape, (events[:at], event, events[at + 1:], path, how, other))
        self.assertGreater(len(jobs), 1000)
        with ProcessPoolExecutor(4, get_context("fork")) as pool:
            self.assertEqual([why for why in pool.map(misjudged, jobs.values(), chunksize=16) if why], [])


HEAD = ("id", "kind", "effectiveMs", "observedMs", "admittedMs", "revision", "corrects", "evidence", "at")


def told(entry):
    moves = Counter()
    for move in entry["moves"]:
        moves[(*cells(entry, move), move["basis"])] += int(move["amount"])
    return {**{key: entry[key] for key in HEAD}, "moves": moves}


def explained(entries, roots):
    lines, cleared = defaultdict(list), 0
    for entry in entries:
        time, root = int(entry["effectiveMs"]), roots[entry["id"]]
        for at, move in enumerate(entry["moves"]):
            ends, name = cells(entry, move), f"{entry['id']}:{at}"
            open_ends = [cell for cell in ends if code(cell[1]) in ("equity:unidentified", "in:found", "out:missing")]
            if len(open_ends) != 1:
                assert move["clears"] is None, name
                continue
            inward, own = open_ends[0] == ends[0], lines[open_ends[0]]
            fits = sorted((line for line in own if line["left"] and line["inward"] != inward and line["since"] <= time and line["entry"] != entry["id"]), key=lambda line: (line["root"] != root, line["since"]))
            assert move["clears"] == (fits[0]["name"] if fits else None), name
            if fits:
                fits[0]["left"] -= int(move["amount"])
                assert fits[0]["left"] >= 0, name
                cleared += 1
            else:
                own.append({"name": name, "root": root, "entry": entry["id"], "since": time, "inward": inward, "left": int(move["amount"])})
    return cleared


def twice(name, events):
    out, why = book(events)
    assert not why, f"{name}: {why}"
    entries, worked = read(out), journal(events, US)
    for found, row in zip_longest(map(told, entries), worked):
        assert row and found == {key: row[key] for key in (*HEAD, "moves")}, f"{name}: {found} and not {row}"
    return out, entries, explained(entries, {row["id"]: row["root"] for row in worked})


def judged(seed):
    world, seen = World(seed, SIZE), Counter()
    for events in (world.events, world.late()):
        out, entries, cleared = twice(seed, events)
        seen["cleared"] += cleared
        seen["corrected"] += sum(entry["revision"] > 1 for entry in entries)
        mixed = [*events, world.one(events)]
        world.pick.shuffle(mixed)
        assert book(mixed) == (out, ""), f"{seed}: the order of the lines matters"
        assert gaiap("journal", "journal", journal=out) == (out, ""), f"{seed}: the journal reads back different"
        known = max(int(world.one(events)["admittedMs"]), int(events[0]["admittedMs"]))
        early = [event for event in events if int(event["admittedMs"]) <= known]
        prior, why = book(early)
        assert why == "These events change nothing" or bool(why) == bool(replay(early, US)[2]), f"{seed}: at {known} the books say {why or 'nothing'}"
        assert why or out.startswith(prior) and book(events, prior=prior) == (out[len(prior):], ""), f"{seed}: the books of {known} do not grow into these"
        assert all(map(SCHEMA.is_valid, events)), f"{seed}: the schema refuses an event"
    for before, event, held in world.refused:
        out, why = book([*world.events[:before], event])
        assert not out and re.match(rf"(Line \d+: )?({event['id']}|{held[0][0]}): ", why), f"{seed}: {event['id']} is not refused for {held}, but {why or 'booked'}"
        seen["refused"] += 1
    return seen + Counter(event["kind"] for event in world.events)


SHIP, ORDER, QUARRY, NOON, LATER = {"lot": "hauler-1"}, {"lot": "order-1", **FOUNDRY}, {"place": "quarry"}, {"t": 50_000}, {"known": 90_000}
SEEN = [("count", {"goods": ore(5)}, QUARRY, NOON), ("move", {"goods": ore(2), "from": SHIP, "to": QUARRY}, {}, NOON)]
SMALL = {
    "a write-down before the count never happened": [
        ("impair", {"plant": [asset("hauler-1", 45)]}, {}, {**NOON, "id": "second"}), ("count", {"goods": [good("hauler", 1, **SHIP)]}, QUARRY, {**NOON, "id": "first"}),
        ("void", {}, {}, {"corrects": "second", "revision": 2, **LATER})],
    "a purchase elsewhere changes what found goods are worth": [*SEEN, ("buy", {"goods": ore(10, amount=30_00), "by": [cash(30_00)]}, AURORA, {"t": 20_000, **LATER})],
    "a purchase that cost less changes what found goods are worth": [
        ("buy", {"goods": ore(10, amount=30_00), "by": [cash(30_00)]}, AURORA, {"id": "bought"}), *SEEN,
        ("buy", {"goods": ore(10, amount=20_00), "by": [cash(20_00)]}, AURORA, {"corrects": "bought", "revision": 2, **LATER})],
    "old goods without a price turn out to be free": [
        ("open", {"goods": ore(10, amount=None)}, AURORA, {"id": "old"}), *SEEN, ("open", {"goods": ore(10, amount=0)}, AURORA, {"corrects": "old", "revision": 2, **LATER})],
    "goods from elsewhere had joined a command without an answer": [
        ("open", {"goods": ore(10, amount=30_00)}, QUARRY), begin("order-1", "unresolved", cash=[till(5)]), ("count", {"goods": ore(10)}, FOUNDRY, NOON), ("move", {"goods": ore(3), "from": QUARRY, "to": ORDER}, {}, {"t": 40_000, **LATER})],
    "what was set aside was a command without an answer": [
        ("open", {"goods": ore(10, amount=30_00)}, QUARRY), (*begin("order-1", "reserve", cash=[till(5)]), {"id": "order"}), ("move", {"goods": ore(3), "from": QUARRY, "to": ORDER}),
        ("count", {"goods": ore(12)}, FOUNDRY), (*begin("order-1", "unresolved", cash=[till(5)]), {"corrects": "order", "revision": 2, **LATER})],
    "a trip had brought what was moved on in the same moment": [
        TRIP, ("move", {"goods": ore(3), "from": QUARRY, "to": AURORA}, {}, NOON), ("yield", {"goods": ore(3), "to": QUARRY, "final": True}, {"lot": "trip-1"}, {**NOON, **LATER})],
    "a gap before the loss that is still open never was": [
        ("gap", {"how": "missing", "goods": ore(2)}, FOUNDRY, {"id": "seen"}), ("gap", {"how": "given-up", "goods": ore(None)}, FOUNDRY), ("gap", {"how": "missing", "goods": ore(5)}, FOUNDRY),
        ("void", {}, {}, {"corrects": "seen", "revision": 2, **LATER})],
    "somebody counts the goods of others": [
        ("begin", {"as": "custody", "goods": [good("medicine", 3), good("tea", 4)]}, {**AURORA, "lot": "crates-1", "party": "empire"}),
        *[("count", {"goods": [good(item, units, lot="crates-1")]}) for item, units in (("medicine", 5), ("tea", 1), ("medicine", None))],
        ("move", {"goods": [good("medicine", 5)], "from": {"lot": "crates-1"}, "to": AURORA}), ("close", {}, {"lot": "crates-1"})],
    "a count of a lot settles no command, and a count of the shelf the oldest first": [
        begin("job-1", "job", goods=ore(4)), (*begin("order-2", "unresolved", goods=ore(2), cash=[till(5), till(7, "wallet:pilot-1")]), {"t": 30_000}), (*begin("order-1", "unresolved", goods=ore(3)), {"t": 20_000}),
        ("begin", {"as": "reserve", "cash": [till(9)]}, {"lot": "reserve-1"}, {"t": 30_000}),
        ("count", {"goods": ore(5, lot="job-1"), "cash": [{"lot": "reserve-1", "place": "treasury", "amount": "8"}]}, FOUNDRY, {"t": 40_000}), ("count", {"goods": ore(2, lot="order-1")}, FOUNDRY),
        ("count", {"goods": ore(None)}, FOUNDRY), ("count", {"goods": ore(4), "cash": [till(99_98)]}, FOUNDRY), ("count", {"cash": [{"lot": "reserve-1", "amount": "8"}]}),
        ("close", {"cash": [till()]}, {"lot": "reserve-1"}), ("count", {"cash": [{"lot": "reserve-1", "amount": "0"}]})],
    "a command that never happened gives everything back": [
        begin("order-1", "unresolved", goods=ore(2), cash=[till(5)]), ("close", {}, {"lot": "order-1"})],
    "each way to tell a gap": [
        ("gap", {"how": "found", "goods": ore(2), "plant": [asset("hauler-2", item="hauler")], "cash": [till(5), till(7, "wallet:pilot-1")]}, FOUNDRY), ("gap", {"how": "missing", "goods": ore(12), "cash": [till(100_05)]}, FOUNDRY),
        *[("gap", {"how": how, "plant": [asset("hauler-1")]}) for how in ("missing", "missing", "found", "missing")],
        ("gap", {"how": "given-up", "goods": ore(None), "cash": [till(None)]}, FOUNDRY), ("gap", {"how": "given-up", "plant": [asset("hauler-1")]})],
    "what an order misses is given up, first the goods and then the credits": [
        begin("order-1", "reserve", goods=[*ore(4), good("plate", 1)], cash=[till(7)]), ("gap", {"how": "missing", "goods": [*ore(3, **ORDER), good("plate", 1, **ORDER)], "cash": [{**ORDER, "amount": "2"}]}),
        ("gap", {"how": "given-up", "goods": ore(None, **ORDER)}), ("gap", {"how": "given-up", "cash": [{**ORDER, "amount": None}]})],
    "a module of a missing ship is given up before the ship comes back": [
        ("move", {"goods": ore(4), "from": FOUNDRY, "to": SHIP}), ("gap", {"how": "missing", "plant": [asset("hauler-1")]}),
        ("gap", {"how": "given-up", "goods": ore(None, **SHIP)}), ("gap", {"how": "found", "plant": [asset("hauler-1")]})],
    "ten receipts arrive after the count": [("count", {"cash": [till(99_00)]}, {}, NOON), *[(*spend(5, *FEE), {"t": 20_000 + number, **LATER}) for number in range(10)]],
    "a trip ends in the moment in which the last of its cargo is sold": [
        begin("trip-1", "run", goods=ore(3)), ("yield", {"goods": ore(2), "to": AURORA, "final": True}, {"lot": "trip-1"}, NOON), ("sell", {"goods": ore(3, amount=9_00, lot="trip-1"), "by": [cash()]}, VEGA, NOON)],
    "an unanswered command keeps goods without a price": [
        ("open", {"goods": [good("plate", 6)]}, FOUNDRY), begin("order-1", "unresolved", goods=[good("plate", 4)]), ("count", {"goods": [good("plate", 5)]}, FOUNDRY)],
    "a till turns out to be short, and then not": [
        (*spend(60_00, *FEE), NOON), (*spend(50_00, *FEE), {"t": 20_000, "known": 80_000}), ("collect", {"from": [line("support", 30_00)], "to": [cash()]}, {}, {"t": 10_000, **LATER})],
    "a second payment of the moment came out of the same till": [
        (*spend(100_05, *FEE), NOON), ("spend", {"by": [cash(5, "wallet:pilot-1")], "into": FEE}, {}, {**NOON, "id": "other"}), (*spend(5, *FEE), {"corrects": "other", "revision": 2, **LATER})],
    "goods turn up in the hold of a missing ship": [
        ("gap", {"how": "missing", "plant": [asset("hauler-1")]}), ("gap", {"how": "found", "goods": ore(2, **SHIP)})],
    "an order keeps goods of another station, and somebody counts them there": [
        ("move", {"goods": ore(6), "from": FOUNDRY, "to": AURORA}), begin("order-1", "unresolved", goods=ore(4, **AURORA)), ("count", {"goods": ore(3, **{**ORDER, **AURORA})})],
    "a gift from the insurer settles no claim": [
        begin("claim-1", "claim", claimed="500"), ("collect", {"from": [line("support", 1_00)], "to": [cash()]}, {"lot": "claim-1"})],
    "a debt without a lot was paid and never was one": [
        ("spend", {"by": [line("payable", 5_00)], "into": FEE}, {"party": "yard"}, {"id": "owed"}), ("pay", {"from": [cash(5_00)], "to": [line("payable")]}, {"party": "yard"}),
        ("void", {}, {}, {"corrects": "owed", "revision": 2, **LATER})],
    "too much was paid for a debt without a lot, and what is missing is given up": [
        ("spend", {"by": [line("payable", 5_00)], "into": FEE}, {"party": "yard"}), ("pay", {"from": [cash(7_00)], "to": [line("payable")]}, {"party": "yard"}),
        ("gap", {"how": "given-up", "cash": [{"amount": None}]}), ("spend", {"by": [line("payable", 1_00)], "into": FEE}, {"party": "yard"}, {"t": 5_000, **LATER})],
    "a gift does not fit while another one stands in its way": [
        contributed(HUGE), contributed(HUGE - 1), (*contributed(1), {"t": 5_000, "id": "more", "known": 80_000}), ("void", {}, {}, {"corrects": "more", "revision": 2, **LATER})],
    "what was missing in an order and given up had been on a trip": [
        (*begin("order-1", "reserve", goods=ore(4)), {"id": "order"}), ("gap", {"how": "missing", "goods": ore(3, **ORDER)}), ("gap", {"how": "given-up", "goods": ore(None, **ORDER)}),
        (*begin("order-1", "run", goods=ore(4)), {"corrects": "order", "revision": 2, **LATER})],
    "two gaps of one moment are given up in the order in which they were told": [
        *[("gap", {"how": "missing", "goods": ore(units)}, FOUNDRY, NOON) for units in (2, 3)], ("gap", {"how": "given-up", "goods": ore(None)}, FOUNDRY, {"t": 60_000})],
    "a debt to two parties falls due, and one of them is paid": [
        bill("rent"), bill("rent", "bank"), *[("amend", {"dueMs": "50000"}, {"lot": "rent", "party": party}) for party in ("yard", "bank")],
        ("pay", {"from": [cash(5_00)], "to": [line("payable", lot="rent")]}, {"party": "yard"})],
    "a contract keeps its date, and a cost the name of its bill, after they are paid": [
        ("begin", {"as": "contract", "dueMs": "50000"}, {"lot": "contract-1", "party": "yard"}), *[("spend", {"by": [line("payable", 5_00)], "into": FEE}, {"lot": name, "party": "yard"}) for name in ("contract-1", "rent")],
        *[("pay", {"from": [cash(5_00)], "to": [line("payable", lot=name)]}, {"party": "yard"}) for name in ("contract-1", "rent")]],
    "a job was under way when the books began": [
        (*begin("job-1", "job"), {"t": 0}), ("open", {"into": [into("job-1", "fee", 5_00)]}, {}, {"t": 0})],
    "fuel comes off the shelf for a trip that carries ore, a ship and an open command": [
        ("open", {"goods": [good("fuel", 9, 9_00)]}, FOUNDRY), begin("trip-1", "run", goods=ore(4)), begin("order-1", "unresolved", goods=ore(3)),
        *[("use", {"goods": [good("fuel", 2)], "into": FEE}, {**FOUNDRY, "lot": name}) for name in ("trip-1", "order-1", "hauler-1")]],
    "a licence that runs longer passes evenly until its new end": [
        RIGHT, *[("amend", {word: str(now)}, {"lot": "licence-1"}, {"t": time}) for word, now, time in (("dueMs", 50_000, 12_000), ("committed", 5, 14_000))],
        ("spend", {"by": [line("right", lot="licence-1")], "into": FEE}, {}, {"t": 30_000})],
    "fuel without a price leaves what the trip brings without one": [
        ("open", {"goods": [good("fuel", 4)]}, FOUNDRY), TRIP, ("use", {"goods": [good("fuel", 3)], "into": [into("trip-1", "fuel")]}, FOUNDRY),
        ("yield", {"goods": ore(7), "to": AURORA, "final": True}, {"lot": "trip-1"})],
    "a trip that cost nothing brings nothing, and nothing is left in it": [TRIP, ("yield", {"final": True}, {"lot": "trip-1"}), ("count", {"goods": ore(0, lot="trip-1")})],
    "a gap told in the moment of the count is no second one": [
        *[(*event, {"t": 20_000}) for event in (("count", {"goods": ore(7)}, FOUNDRY), ("gap", {"how": "missing", "goods": ore(3)}, FOUNDRY))]],
    "a new plan takes the place of the old one, and what was made is no longer to be made": [
        begin("job-1", "job", goods=ore(4), makes=[good("plate", 10)]), ("amend", {"makes": [good("plate", 5), good("slag", 1)]}, {"lot": "job-1"}),
        ("yield", {"used": ore(2), "goods": [good("plate", 2)], "left": "3"}, {**FOUNDRY, "lot": "job-1"})],
    "a ship taken apart gives its own cost and that of its scanner": [
        ("buy", {"goods": [good("scanner", 1)], "by": [cash(5_00)]}, FOUNDRY), ("move", {"goods": [good("scanner", 1)], "to": {"lot": "hauler-1"}}, FOUNDRY),
        ("yield", {"goods": [good("plate", 5)], "to": FOUNDRY, "final": True}, {"lot": "hauler-1"})],
    "a ship that was given up is a new one when it turns up": [
        *[("gap", {"how": how, "plant": [asset("hauler-1", **more)]}, FOUNDRY) for how, more in (("missing", {}), ("given-up", {}), ("found", {"item": "hauler"}))]],
    "goods for a gift, for pay and for members are given, the others are used": [
        *[("use", {"goods": ore(), "into": [line(word)]}, FOUNDRY) for word in ("aid", "labor", "distributed", "supplies")]],
    "a part of a unit without a cost is a whole unit without one": [
        *[("gain", {"how": "contributed", "goods": [good("crystal", units, amount)]}, FOUNDRY) for units, amount in ((3, None), (7, 7_00))],
        begin("job-1", "job", goods=[good("crystal", 10)]), ("yield", {"used": [good("crystal", 10)], "goods": [good("lamp", 5)], "final": True}, {**FOUNDRY, "lot": "job-1"})],
    "nothing was paid too much when a late bill explains it, so nothing is given up": [
        *[("spend", {"by": [line("payable", 5_00)], "into": FEE}, {"party": "yard"}, clocks) for clocks in ({}, {"t": 15_000, "known": 90_000})],
        ("pay", {"from": [cash(10_00)], "to": [line("payable")]}, {"party": "yard"}, {"t": 20_000}), ("gap", {"how": "given-up", "cash": [{"amount": None}]}, {}, {"t": 30_000})],
    "goods beside a lot that holds the same say where they lie": [
        JOB, *[("use", {"goods": ore(1, **where), "into": FEE}, {"lot": "job-1"}) for where in (FOUNDRY, {"lot": "job-1"})]],
    "a small part of a cost keeps the name of the part that has one": [
        TRIP, spend(1, into("trip-1")), spend(5, into("trip-1", "fuel")), ("close", {"into": [line("kind", 1), line("fee")]}, {"lot": "trip-1"})],
    "a trip brings what it mined and what it found on the way": [
        TRIP, spend(5, into("trip-1")), ("yield", {"goods": [*ore(3, how="mined"), good("scrap", 2, how="looted")], "to": AURORA, "final": True}, {"lot": "trip-1"})],
    "a trip says of each good where it lands": [
        TRIP, spend(5, into("trip-1")), ("yield", {"goods": [*ore(2, **AURORA), *ore(3, **SHIP)], "final": True}, {"lot": "trip-1"})],
    "what a building site leaves over lies where it stands": [
        begin("site-1", "build"), spend(5, into("site-1")), ("yield", {"goods": ore(2), "final": True}, {**FOUNDRY, "lot": "site-1"})],
    "a ship with a part without a price is taken apart": [
        ("open", {"goods": [good("scanner", 1)]}, FOUNDRY), ("move", {"goods": [good("scanner", 1)], "from": FOUNDRY, "to": SHIP}),
        ("yield", {"goods": [good("scrap", 9)], "to": FOUNDRY, "final": True}, SHIP)],
    "a ship is taken apart before its trip ends": [
        begin("trip-1", "run", **{"with": "hauler-1"}), ("yield", {"goods": [good("scrap", 9)], "to": FOUNDRY, "final": True}, SHIP), ("yield", {"final": True}, {"lot": "trip-1"})],
    "ships go to a member, to an ally, to waste and into a new ship, and only the first had a date": [
        ("buy", {"plant": [asset(name, 10_00, item="hauler") for name in ("ally-1", "waste-1", "part-1")], "by": [cash()]}, FOUNDRY), begin("site-1", "build"), ("amend", {"dueMs": "50000"}, SHIP),
        *[("close", {"into": [{**way, "party": "pilot-1"}]}, {"lot": name}) for name, way in (("hauler-1", line("distributed")), ("ally-1", line("aid")), ("waste-1", line("waste")), ("part-1", into("site-1")))]],
    "a scanner and crystals without a cost are in all that is made of them, also by way of another lot": [
        ("open", {"goods": [good("scanner", 1), good("crystal", 4)]}, FOUNDRY), ("move", {"goods": [good("scanner", 1)], "from": FOUNDRY, "to": SHIP}), begin("site-1", "build"), begin("job-1", "job"), begin("job-2", "job"),
        ("use", {"goods": [good("crystal", 4)], "into": [into("job-1")]}, FOUNDRY), spend(5, into("job-1")), ("close", {"into": [into("site-1")]}, SHIP), ("close", {"into": [into("job-2")]}, {"lot": "job-1"}),
        ("yield", {"plant": [asset("hauler-2", item="hauler")], "final": True}, {**FOUNDRY, "lot": "site-1"}), ("yield", {"goods": [good("lamp", 3)], "final": True}, {**FOUNDRY, "lot": "job-2"})],
    "a drone leaves the shelf, is seen and is lost": [
        begin("drone-1", "plant", goods=ore()), ("count", {"goods": ore(1, lot="drone-1")}), ("lose", {"cause": "raid", "plant": [asset("drone-1")]})],
    "plates share by units what the ore beside them did not cost": [
        ("buy", {"goods": [*ore(5, amount=10_00), good("plate", 1), good("plate", 3, **AURORA)], "by": [cash(18_00)]}, FOUNDRY)],
    "a refund goes into the till that paid, and ore is swapped for ore": [
        ("spend", {"by": [cash(100)], "back": [cash(10)], "into": FEE}), ("buy", {"goods": ore(5), "by": [cash(100)], "back": [cash(10, "wallet:pilot-1")]}, FOUNDRY),
        ("buy", {"goods": ore(5), "give": ore(4)}, FOUNDRY)],
    "ore pays for a part of the plates, and credits for the rest": [("buy", {"goods": [good("plate", 2, 20_00)], "give": ore(4), "by": [cash()]}, FOUNDRY)],
    "a sale under a contract lowers what it promised": [
        begin("contract-1", "contract", promised="900"), ("sell", {"goods": ore(2, amount=5_00, **FOUNDRY), "by": [cash()]}, {"lot": "contract-1", **VEGA})],
    "a ship with a module flies to another station and is sold for less than it cost": [
        ("move", {"goods": ore(2), "from": FOUNDRY, "to": SHIP}), ("move", {"plant": [asset("hauler-1")], "to": AURORA}), ("sell", {"plant": [asset("hauler-1", 60_00)], "by": [cash()]}, VEGA)],
}


def saved(seed):
    world, seen = World(seed, SIZE), Counter()
    for events in (world.events, world.late()):
        whole, why = book(events)
        assert not why, f"{seed}: {why}"
        with tempfile.TemporaryDirectory() as folder:
            saves, so_far, waiting = Saves(folder, world.pick.randint(1, 12)), "", []
            times = sorted({int(event["admittedMs"]) for event in events})
            stops = sorted({times[-1], *world.pick.sample(times, min(len(times), 9))})
            for since, until in zip([-1, *stops], stops):
                waiting += [event for event in events if since < int(event["admittedMs"]) <= until]
                known = [event for event in events if int(event["admittedMs"]) <= until]
                told = [*waiting, *world.pick.sample(known, min(len(known), 3))]
                world.pick.shuffle(told)
                if saves.at.joinpath("books.json").exists() and world.chance(0.4):
                    part = [event for event in waiting if int(event["admittedMs"]) <= world.one([since + 1, until])]
                    saves.stop_before_the_end(part)
                    seen["stopped"] += 1
                news, why = saves.book(told)
                assert bool(why) == bool(book(known)[1]), f"{seed}: at {until} the saved books say {why or 'nothing'}"
                assert why or whole[len(so_far):].startswith(news), f"{seed}: at {until} the saved books tell another story"
                if not why:
                    seen["grown"] += bool(so_far)
                    seen["reopened"] += any(int(event["effectiveMs"]) <= since for event in waiting)
                    so_far, waiting = so_far + news, []
            assert so_far == whole, f"{seed}: the saved books are not whole"
    return seen


class Worlds(Case):
    def test_saved_books_of_random_worlds_are_the_same(self):
        with ProcessPoolExecutor(4, get_context("fork")) as pool:
            seen = sum(pool.map(saved, range(WORLDS)), Counter())
        self.assertEqual([word for word in ("grown", "reopened", "stopped") if seen[word] < 100], [])

    def test_small_worlds_agree_with_a_second_calculation(self):
        for name, events in SMALL.items():
            with self.subTest(name):
                twice(name, make.written([START, *events]))

    def test_random_worlds_agree_with_a_second_calculation(self):
        with ProcessPoolExecutor(4, get_context("fork")) as pool:
            seen = sum(pool.map(judged, range(WORLDS)), Counter())
        self.assertEqual([word for word in [*RANKS, "cleared", "corrected", "refused"] if seen[word] < 20], [])


if __name__ == "__main__":
    unittest.main()
