"""Close journals with gaiap close: numbers worked out by hand, a second calculation, falsified pages and refusals."""

from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import copy
import json
from pathlib import Path
import random
import re
import subprocess
import sys
import tempfile
import unittest

from jsonschema import Draft202012Validator

from close_journals import note, pair
from close_reference import SECTIONS, Statement
import source

PROGRAM = Path(sys.argv.pop(1)).resolve()
SEEDS = range(*map(int, sys.argv.pop(1).split("-"))) if len(sys.argv) > 1 and sys.argv[1][0].isdigit() else range(240)
ROOT = Path(__file__).resolve().parents[1]
FOLDER, WEEKS = ROOT / "examples" / "close", ROOT / "examples" / "plates"
DAY, LARGEST = 86_400_000, 2 ** 63 - 1
GOODS = ("fuel", "ore", "plate", "hauler", "smelter")
SCHEMA = Draft202012Validator(json.loads((ROOT / "schema" / "statement-v1.schema.json").read_text()))
FALSE = (
    ("trial-balances", "plates", "trial/asset:cash|cr/debits", 1),
    ("lines-equal-trial", "plates", "trial/revenue:goods|cr/line", "services"),
    ("lines-equal-trial", "plates", "performance/sales", None),
    ("details-equal-lines", "plates", "position/stock/detail/0/in", 1),
    ("assets-equal-claims", "plates", "position/plant/element", "liability"),
    ("result-equals-performance", "plates", "result/repeatable", 1),
    ("flows-explain-cash", "plates", "liquidity/operating", 1),
    ("result-explains-net-assets", "plates", "equity/contributed/amount", 1),
    ("goods-roll-forward", "plates", "resources/ore|foundry/moved", 1),
    ("goods-cost-equals-lines", "losses", "resources/smelter|foundry/cost/closing", 1),
    ("cuts-sum-to-result", "plates", "purposes/smelt/direct", 1),
    ("gaps-equal-their-lines", "gaps/again", "trust/goods/missing", 1),
    ("share-follows-from-gaps", "gaps/again", "trust/share", 1),
    ("funds-roll-forward", "capital", "funds/treasury|hall-fund/paid", 1),
    ("holders-equal-shares", "capital", "instruments/share:lantern-a/retired", 1),
    ("hours-add-up", "ships", "hours/ship:hauler-1/waiting", 1),
    ("ages-add-up", "claims", "ageing/owed-to-us|receivables|cr/ages/day", 1),
    ("nothing-below-zero", "plates", "resources/plate|aurora/cost/closing", -1),
    ("opening-equals-prior-closing", "plates", "position/stock/prior/now", 1),
)


def gaiap(*words):
    return subprocess.run([PROGRAM, *map(str, words)], text=True, capture_output=True)


def close(*words):
    done = gaiap("close", *words)
    if done.returncode:
        raise AssertionError(done.stderr)
    return json.loads(done.stdout)


def checked(folder, page):
    file = Path(folder) / "page.json"
    file.write_text(json.dumps(page))
    return close("--check", file)


def saved(folder, rows, policy):
    journal, rules = Path(folder) / "journal.ndjson", Path(folder) / "policy.json"
    journal.write_text("".join(json.dumps(row) + "\n" for row in rows))
    rules.write_text(json.dumps(policy))
    return journal, rules


def step(here, part):
    if not isinstance(here, list):
        return (here or {}).get(part)
    if part.isdigit():
        return here[int(part)] if int(part) < len(here) else None
    words = part.split("|")
    found = [row for row in here if list(row.values())[:len(words)] in (words, [words])]
    assert len(found) == 1, f"{len(found)} rows begin with {part}"
    return found[0]


def pick(page, path):
    for part in path.split("/"):
        page = step(page, part)
    return page


def differ(got, want, path):
    if isinstance(want, dict) and isinstance(got, dict):
        return [line for key in want for line in differ(got.get(key), want[key], f"{path}/{key}")]
    if isinstance(want, list) and isinstance(got, list) and len(want) == len(got):
        return [line for at, pair in enumerate(zip(got, want)) for line in differ(*pair, f"{path}/{at}")]
    want = str(want) if isinstance(want, int) and not isinstance(want, bool) else want
    return [] if got == want else [f"{path} is {got}, not {want}"]


def failing(page):
    return [check["id"] for check in page["checks"] if not check["holds"]]


def without(row, *names):
    return {key: value for key, value in row.items() if key not in names}


def figures(page):
    out = {name: page[name] for name in SECTIONS}
    out["trust"], out["result"] = without(page["trust"], "status", "failing"), without(page["result"], "status")
    out["questions"], out["notes"] = [without(row, "ask") for row in page["questions"]], [without(row, "text") for row in page["notes"]]
    return out


def summed(rows, key):
    values = [row[key] for row in rows if key in row]
    if isinstance(values[0], dict):
        return {name: str(sum(int(value.get(name, 0)) for value in values)) for name in dict.fromkeys(name for value in values for name in value)}
    return str(sum(int(value) for value in values if value is not None))


def shortened(full, short, limit, path):
    kept = [row for row in short if "merged" not in row]
    named = lambda rows: [json.dumps(without(row, "detail")) for row in rows]
    left = [row for row, name in zip(full, named(full)) if name not in named(kept)]
    problems = [] if [name for name in named(full) if name in named(kept)] == named(kept) and len(kept) <= limit else [f"{path}: other rows"]
    if left:
        rest = {"merged": str(sum(int(row.get("merged", 1)) for row in left)), **{key: summed(left, key) for key in short[-1] if key != "merged"}}
        problems += [] if short[-1] == rest else [f"{path}: {short[-1]} is not {rest}"]
    for row in kept:
        whole = next(other for other, name in zip(full, named(full)) if name == named([row])[0])
        problems += shortened(whole["detail"], row["detail"], 2, f"{path}/detail") if "detail" in row else []
    return problems


def twice(seed):
    rows, policy = pair(seed)
    refs, out = (None, 3)[seed % 2], []
    with tempfile.TemporaryDirectory() as folder:
        files = saved(folder, rows, policy)
        page = close(*files, "--rows", "all", "--refs", refs or "all")
        want, got = Statement(rows, policy, refs).page(), figures(page)
        out += [f"{name}: {json.dumps(got[name])[:900]} is not {json.dumps(want[name])[:900]}" for name in SECTIONS if got[name] != want[name]]
        states = [amount for row in page["resources"] for amount in (row["cost"]["closing"], *row["states"].values())]
        kept = [row["closing"] for line in page["position"] + page["instruments"] if line.get("line", "cash") in ("cash", "restricted") for row in line["detail"]]
        gross = [int(line["gross"]["in"]) - int(line["gross"]["out"]) - int(line["closing"]) for line in page["position"] if "gross" in line]
        low = ["gaps-equal-their-lines"] * any(gross) + ["nothing-below-zero"] * any(int(amount) < 0 for amount in states + kept)
        out += [f"these checks fail: {failing(page)}"] if failing(page) != low or page["trust"]["failing"] != low else []
        share = page["trust"]["share"]
        status = "sound" if not low and share is not None and int(share) <= int(page["trust"]["limit"]) else "unsure"
        out += ["the status is wrong"] if [page["status"], page["trust"]["status"], page["result"]["status"]] != [status] * 3 else []
        short = close(*files, "--rows", "2", "--refs", refs or "all")
        for name in SECTIONS:
            if isinstance(page[name], list):
                out += shortened(page[name], short[name], len(page[name]) if name in ("position", "performance", "cash", "equity", "instruments", "ageing", "notes", "trial") else 2, name)
        out += [f"--rows 2 fails {failing(short)}"] if failing(short) != low else []
        out += [error.json_path + ": " + error.message for error in SCHEMA.iter_errors(short)][:3] if seed % 4 == 0 else []
        mixed = rows + rows[:3]
        random.Random(seed).shuffle(mixed)
        again = close(*saved(folder, mixed, policy), "--rows", "all", "--refs", refs or "all")
        out += ["the order of the lines matters"] if without(again, "rules") != without(page, "rules") or int(again["rules"]["repeats"]) != len(rows[:3]) else []
    return [f"seed {seed}, {line}" for line in out]


def cr(amount):
    whole, rest = divmod(abs(int(amount)), 100)
    return "−" * (int(amount) < 0) + f"{whole:,}" + (f".{rest:02}" if rest else "")


def told(page):
    trust, total = page["trust"], lambda key: sum(int(row[key]) for row in page["position"] if row["element"] == "asset")
    parts = lambda *amounts, sign=", ": sign.join(map(cr, amounts))
    share = lambda amount: f"{int(amount) / 100:.2f}%"
    yield [parts(trust["gaps"], trust["gaps"]), parts(trust["received"], trust["paid"], sign=" + "), share(trust["share"]), share(trust["limit"]), f"`{page['status']}`"]
    for element in ("asset", "equity"):
        for row in page["position"]:
            if row["element"] == element:
                yield [f"`{row['line']}`", *(cr(row[key]) for key in ("opening", "in", "out", "closing"))]
        owned = ["**Assets**" if element == "asset" else "**Liabilities 0 + equity**"]
        yield owned + [f"**{cr(total('opening'))}**", "", "", f"**{cr(total('closing'))}**"]
    for row in page["performance"]:
        sign = 1 if row["element"] == "revenue" else -1
        yield [f"`{row['line']}`", *(cr(sign * int(amount)) for amount in (row["prior"]["then"], row["amount"]))]
    yield ["**`net`**", *(f"**{cr(result['net'])}**" for result in (page["result"]["prior"]["then"], page["result"]))]
    yield ["of it `once`", *(cr(result["once"]) for result in (page["result"]["prior"]["then"], page["result"]))]
    named = {"fuel": ": fuel", "ore": ": ore", "plates-2": ": fees of the smelter", "hauler": ": the fourth hauler", "plate": ""}
    purse = page["liquidity"]
    for activity in ("operating", "investing"):
        for row in sorted((row for row in page["cash"] if row["activity"] == activity), key=lambda row: int(row["amount"]) < 0):
            merged = {named[part.get("item", part.get("lot"))]: part for part in row["detail"]}
            for name in merged:
                yield [f"`{row['line']}`{name}", *(cr(row[key] if len(merged) == 1 else merged[name][key]) for key in ("in", "out")), ""]
        yield [f"**`{activity}`**", "", "", f"**{cr(purse[activity])}**"]
    yield [f"**More in the purse: {cr(purse['closing'])} − {cr(purse['opening'])}**", "", "", f"**{cr(int(purse['closing']) - int(purse['opening']))}**"]
    for row in page["equity"]:
        if int(row["amount"]):
            yield [f"`{row['line']}`", cr(row["amount"])]
    ways = lambda units: ", ".join(f"{amount} `{way}`" for way, amount in units.items())
    signed = lambda units: units.replace("-", "−")
    for row in sorted(page["resources"], key=lambda row: (GOODS.index(row["item"]), row["cost"].get("moved", "0"), "place" in row)):
        yield [row["item"], row.get("place", "in space"), row["opening"], ways(row["in"]), ways(row["out"]), signed(row["moved"]), row["closing"], cr(row["cost"]["closing"])]
    for row in page["purposes"]:
        yield [row["id"] + (f", for {row['parent']}" if "parent" in row else ""), *(cr(row[key]) for key in ("revenue", "cost", "net"))]
    for row in page["hours"]:
        yield [row["ship"].removeprefix("ship:"), " ".join(row["pilots"]), *(f"{int(row[key]) // 3_600_000} h" for key in ("working", "owned", "notRecorded"))]
    for row in page["questions"]:
        yield [f"`{row['kind']}`", row["purpose"], f"{row['amount']} {row['item']}", row["ask"]]


def resolved(part):
    while "$ref" in part:
        part = SCHEMA.schema["$defs"][part["$ref"].rsplit("/", 1)[1]]
    return part


def names(part):
    part = resolved(part)
    for inner in (*part.get("anyOf", ()), *([part["items"]] if "items" in part else ())):
        yield from names(inner)
    for name, inner in part.get("properties", {}).items():
        yield name
        yield from names(inner)


def choices(part):
    part = resolved(part)
    yield from part.get("enum", ())
    for inner in (*part.get("anyOf", ()), *([part["items"]] if "items" in part else ()), *part.get("properties", {}).values()):
        yield from choices(inner)


def part_of(small, large):
    if isinstance(small, dict):
        return isinstance(large, dict) and all(key in large and part_of(value, large[key]) for key, value in small.items())
    if isinstance(small, list):
        return isinstance(large, list) and all(any(part_of(value, other) for other in large) for value in small)
    return small == large


class Examples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.room = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.room.cleanup)
        cls.pages, cls.files = {}, {}
        for case in sorted(path.parent for path in FOLDER.glob("*/expect.json")):
            journal = case / "journal.ndjson"
            if not journal.exists():
                journal = Path(cls.room.name) / "journal.ndjson"
                journal.write_text(gaiap("book", WEEKS / "events.ndjson", WEEKS / "week-2.policy.json").stdout)
            for name, told in json.loads((case / "expect.json").read_text()).items():
                key = "/".join(part for part in (case.name, name.removesuffix("policy.json").strip(".")) if part)
                page = Path(cls.room.name) / f"{key.replace('/', '-')}.json"
                after = ["--prior", Path(cls.room.name) / f"{case.name}-{told['after'].removesuffix('.policy.json')}.json"] if "after" in told else []
                page.write_text(json.dumps(close(journal, case / name, *after)))
                cls.pages[key], cls.files[key] = (json.loads(page.read_text()), told["values"]), (journal, case / name)

    def test_the_files_come_from_the_script(self):
        texts = dict(note.texts())
        for path, text in texts.items():
            with self.subTest(path):
                self.assertEqual((FOLDER / path).read_text(), text)
        self.assertEqual({str(file.relative_to(FOLDER)) for file in FOLDER.glob("*/*") if file.suffix != ".pyc"}, set(texts))

    def test_each_page_shows_the_numbers_worked_out_by_hand(self):
        for key, (page, values) in self.pages.items():
            for path, want in values.items():
                with self.subTest(key, path=path):
                    self.assertEqual(differ(pick(page, path), want, path), [])

    def test_each_page_fits_the_schema_and_its_own_checks(self):
        for key, (page, _) in self.pages.items():
            with self.subTest(key):
                again = checked(self.room.name, page)
                SCHEMA.validate(page)
                SCHEMA.validate(again)
                self.assertEqual(failing(page) + failing(again), [])
                self.assertEqual([again["holds"], again["says"], again["status"]], [True, page["status"], page["status"]])

    def test_a_changed_number_breaks_the_identity_that_holds_it(self):
        self.assertEqual({check["id"] for check in self.pages["plates"][0]["checks"]}, {name for name, *_ in FALSE})
        for name, key, path, change in FALSE:
            page = copy.deepcopy(self.pages[key][0])
            *way, last = path.split("/")
            row = pick(page, "/".join(way))
            if change is None:
                row.remove(step(row, last))
            else:
                row[last] = str(int(row[last]) + change) if isinstance(change, int) else change
            with self.subTest(name, path=path):
                again = checked(self.room.name, page)
                self.assertIn(name, failing(again))
                self.assertEqual([again["holds"], again["status"]], [False, "unsure"])

    def test_a_page_cannot_call_itself_sound(self):
        page = copy.deepcopy(self.pages["gaps/first"][0])
        page["status"] = page["trust"]["status"] = page["result"]["status"] = "sound"
        again = checked(self.room.name, page)
        self.assertEqual([again["holds"], again["says"], again["status"], failing(again)], [False, "sound", "unsure", []])

    def test_the_last_statement_comes_out_again_unless_somebody_changed_it(self):
        file, (journal, policy) = Path(self.room.name) / "last.json", self.files["late-receipt/week-2"]
        changes = {"": None, "a line": lambda page: page["position"][0].update(closing="1"), "one good": lambda page: page["resources"][0].update(closing="1"),
                   "the result": lambda page: page["result"].update(net="1"), "a line too many": lambda page: page["position"].append({**page["position"][0], "element": "asset", "line": "loans", "closing": "1"})}
        for name, change in changes.items():
            with self.subTest(name):
                last = copy.deepcopy(self.pages["late-receipt/week-1"][0])
                if change:
                    change(last)
                file.write_text(json.dumps(last))
                now = close(journal, policy, "--prior", file)
                again = checked(self.room.name, now)
                self.assertEqual([failing(now), now["status"]], [["prior-statement-comes-out-again"], "unsure"] if change else [[], "sound"])
                self.assertEqual([again["journal"], again["status"], again["holds"]], [["prior-statement-comes-out-again"], now["status"], not change])


class Corners(unittest.TestCase):
    def closed(self, rows, policy):
        with tempfile.TemporaryDirectory() as folder:
            return close(*saved(folder, rows, policy))

    def test_a_share_at_the_limit_is_sound_and_one_above_it_is_not(self):
        rows = [json.loads(line) for line in (FOLDER / "gaps" / "journal.ndjson").read_text().splitlines()]
        policy = json.loads((FOLDER / "gaps" / "first.policy.json").read_text())
        for limit, status in ((252, "sound"), (251, "unsure")):
            page = self.closed(rows, {**policy, "limits": {"unexplained": str(limit)}})
            self.assertEqual([page["trust"]["share"], page["trust"]["limit"], page["status"]], ["252", str(limit), status])

    def test_a_gap_is_a_gap_when_no_credit_moved(self):
        start = note.entry("start", "open", 0, *note.goods("plate", 10, 3_000, "aurora"))
        relics = note.entry("relics", "gain", 1, note.units("relic", 6, "in:looted place=aurora", "held:free place=aurora"))
        plates = note.entry("count-1", "count", 3, note.units("plate", 2, "held:free place=aurora", "out:missing place=aurora"),
                            note.credits(600, "asset:stock place=aurora item=plate", f"{note.MISSING} place=aurora item=plate"))
        relic = note.entry("count-2", "count", 4, note.units("relic", 1, "held:free place=aurora", "out:missing place=aurora"))
        lamp = note.entry("count-3", "count", 5, note.units("lamp", 1, "in:found place=aurora", "held:free place=aurora"))
        cases = (([], "sound", "0", "0", "0"), ([relic], "sound", "0", "0", "0"), ([lamp], "sound", "0", "0", "1"), ([relic, lamp, plates], "unsure", None, "600", "1"))
        for gaps, status, share, worth, unknown in cases:
            trust = self.closed([start, relics, *gaps], note.policy(7))["trust"]
            self.assertEqual([trust[key] for key in ("status", "share", "gaps", "unknown")], [status, share, worth, unknown])

    def test_an_old_gap_that_is_explained_now_moves_no_credits(self):
        rows = [note.entry("start", "open", 0, note.credits(1_000, note.START, note.TILL)),
                note.entry("count", "count", 1, note.credits(25, note.TILL, note.MISSING)),
                note.entry("receipt", "spend", 8, note.credits(25, note.MISSING, "expense:fee", clears="count:0"))]
        page = self.closed(rows, note.policy(14, first=7))
        self.assertEqual([page["cash"], page["trust"]["gaps"], page["result"]["net"], page["liquidity"]["closing"]], [[], "0", "-25", "975"])

    def test_four_weeks_follow_each_other(self):
        weeks, before, last = [], None, []
        with tempfile.TemporaryDirectory() as folder:
            for week in range(1, 5):
                policy = {**json.loads((WEEKS / f"week-{week}.policy.json").read_text()), "prior": before}
                journal, rules = saved(folder, [], policy)
                journal.write_text(gaiap("book", WEEKS / "events.ndjson", rules).stdout)
                page = close(journal, rules, *last)
                weeks.append([page["status"], failing(page), page["result"]["net"], page["liquidity"]["closing"]])
                before, last = policy["period"], ["--prior", Path(folder) / "last.json"]
                last[1].write_text(json.dumps(page))
        self.assertEqual(weeks, [["sound", [], str(net), str(credits)] for net, credits in ((70_000, 200_000), (120_000, 250_000), (140_000, 390_000), (140_000, 530_000))])

    def test_one_buyer_stands_out_only_above_half(self):
        for more, names in ((0, []), (1, ["vega"])):
            sale = lambda party, amount: note.entry(f"sale-{party}", "earn", 1, note.credits(amount, "revenue:service", note.TILL), party=party)
            page = self.closed([sale("vega", 500 + more), sale("kestrel", 500)], note.policy(7))
            self.assertEqual([row["names"] for row in page["notes"] if row["about"] == "buyers"], [names] if names else [])


class Wallet(unittest.TestCase):
    def closed(self, folder, seen):
        wallet, known = "wallet:pilot-1", str(2 * DAY)
        told = (
            ("open", 0, {}, {"balances": [{"as": "cash", "place": wallet, "amount": "100000"}], "goods": [{"item": "plate", "units": "10", "amount": "5000", "place": "aurora"}]}),
            ("sell", DAY + 1_200_000, {"place": "aurora", "purpose": "plates", "party": "vega"}, {"goods": [{"item": "plate", "units": "10", "amount": "12000"}], "by": [{"as": "cash", "place": wallet}]}),
            ("count", seen, {}, {"cash": [{"place": wallet, "amount": "112000"}]}),
        )
        events = [
            {"format": "gaiap-event/1", "entity": "lantern", "source": "books", "epoch": "s1", "id": kind, "kind": kind, "effectiveMs": str(time),
             "observedMs": str(DAY + 2_400_000), "admittedMs": known, "revision": 1, "corrects": None, "evidence": [f"record-{kind}"], "at": at, "data": data}
            for kind, time, at, data in told
        ]
        policy = json.loads((ROOT / "examples" / "book" / "policy.json").read_text())
        pages = []
        for day in range(2):
            policy["period"] = {"fromMs": str(day * DAY), "toMs": str((day + 1) * DAY), "knownByMs": known}
            rows, rules = saved(folder, events, policy)
            booked = gaiap("book", rows, rules)
            self.assertEqual(booked.stderr, "")
            journal = folder / "booked.ndjson"
            journal.write_text(booked.stdout)
            pages.append(close(journal, rules)["trust"])
        return [(page["status"], page["credits"]["found"], page["credits"]["missing"]) for page in pages]

    def test_the_log_of_the_game_counts_a_wallet_at_its_own_time(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(self.closed(Path(folder), DAY + 2_400_000), [("sound", "0", "0"), ("sound", "0", "0")])
            self.assertEqual(self.closed(Path(folder), DAY - 1)[0], ("unsure", "12000", "0"))


class Random(unittest.TestCase):
    def test_a_second_calculation_agrees_on_random_journals(self):
        with ProcessPoolExecutor(4, get_context("fork")) as pool:
            problems = next((lines for lines in pool.map(twice, SEEDS) if lines), [])
            pool.shutdown(cancel_futures=True)
        self.assertEqual(problems, [])


class Guide(unittest.TestCase):
    TEXT = (ROOT / "docs" / "statement.md").read_text()

    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as room:
            (Path(room) / "examples").symlink_to(ROOT / "examples")
            commands = "\n".join(re.findall(r"```sh\n(.*?)```", cls.TEXT, re.S))
            cls.done = subprocess.run(["bash", "-euc", commands], cwd=room, text=True, capture_output=True)
            cls.page = json.loads((Path(room) / "week-2.json").read_text())

    def rows(self, first, last):
        tables = re.findall(r"(?:^\|.*\n)+", self.TEXT.split(f"## {first}\n")[1].split(f"\n## {last}\n")[0] + "\n", re.M)
        return [[cell.strip() for cell in row.strip("|").split("|")] for table in tables for row in table.splitlines()[2:]]

    def test_the_commands_run_and_the_tables_show_what_they_print(self):
        self.assertEqual((self.done.returncode, self.done.stderr), (0, ""))
        self.assertEqual(json.loads(self.done.stdout)["holds"], True)
        self.assertEqual(self.rows("Week 2 of Lantern, from top to bottom", "Every line"), list(told(self.page)))

    def test_every_line_is_explained(self):
        words = lambda rows, width: set(re.findall(r"`([^`]+)`", " ".join(cell for row in rows for cell in row[:width])))
        table, checks = self.rows("Every line", "What must hold"), self.rows("What must hold", "Good to know")
        known = {row.line for row in source.chart() if row.element not in ("Custody", "Time", "Operator", "Outcome", "Register")}
        for name, part in resolved(SCHEMA.schema["oneOf"][0])["properties"].items():
            known |= {name, *names(part), *choices(part)}
        self.assertEqual(sorted(known - words(table, 3) - words(checks, 1)), [])
        self.assertEqual(sorted((words(table, 2) | words(checks, 1)) - known), [])

    def test_the_sample_of_the_formats_is_printed_like_that(self):
        section = (ROOT / "docs" / "formats.md").read_text().split("## gaiap-statement/1\n")[1].split("\n## ")[0]
        page, check = [json.loads(text) for text in re.findall(r"```json\n(.*?)```", section, re.S)]
        self.assertEqual([part_of(page, self.page), part_of(check, json.loads(self.done.stdout))], [True, True])

    def test_the_examples_are_listed_with_their_answers(self):
        listed = re.findall(r"^\| \[([\w-]+)\]\(\1\) .*?\| ([^|]*) \|$", (FOLDER / "README.md").read_text(), re.M)
        self.assertEqual(sorted(name for name, _ in listed), sorted(path.parent.name for path in FOLDER.glob("*/expect.json")))
        for name, answer in listed:
            values = set(re.findall(r"-?\d+", (FOLDER / name / "expect.json").read_text()))
            shown = {form for value in map(int, values) for form in (str(value), cr(abs(value)), f"{abs(value) / 100:.2f}", str(value // 3_600_000), str(value // DAY))}
            for number in re.findall(r"(?<![\w-])\d[\d,.]*\d|(?<![\w-])\d", answer):
                with self.subTest(name, number=number):
                    self.assertIn(number, shown)


class Refusals(unittest.TestCase):
    def refused(self, says, *words):
        done = gaiap("close", *words)
        self.assertEqual((done.returncode != 0, any(part in done.stderr for part in says.split("|"))), (True, True), done.stderr or done.stdout[:300])

    def test_words_that_the_command_does_not_know(self):
        journal, policy = FOLDER / "gaps" / "journal.ndjson", FOLDER / "gaps" / "first.policy.json"
        for words in ((), (journal,), (journal, policy, "--rows"), (journal, policy, "--rows", "many"), (journal, policy, "--compare", policy), ("--check",), ("--check", journal, policy)):
            with self.subTest(words):
                self.refused("Use close JOURNAL.ndjson POLICY.json", *words)

    def test_what_does_not_fit_together(self):
        journal, first, again = (FOLDER / "gaps" / name for name in ("journal.ndjson", "first.policy.json", "again.policy.json"))
        rows, policy = [json.loads(line) for line in journal.read_text().splitlines()], json.loads(first.read_text())
        period = policy["period"]
        later = lambda **change: {**policy, "prior": {**period, **change}}
        loop = [{"id": "aurora", "parent": "dock", "kind": "station"}, {"id": "dock", "parent": "aurora", "kind": "dock"}]
        crossed = copy.deepcopy(rows)
        crossed[1]["moves"][0]["to"]["account"] = "memo:open:job"
        way = ["in:opening", "held:service lot=ship:hauler-1", "out:lost"]
        fleet = [note.entry(f"fleet-{at}", "count", at, note.units("hauler", LARGEST, *way[at // 4:][:2])) for at in range(1, 6)]
        forever = {**policy, "period": {"fromMs": "0", "toMs": str(LARGEST), "knownByMs": str(LARGEST)}}
        with tempfile.TemporaryDirectory() as folder:
            page = Path(folder) / "statement.json"
            page.write_text(gaiap("close", journal, first).stdout)
            self.refused("cannot be issued before its cutoff", journal, first, "--at", int(period["knownByMs"]) - 1)
            self.refused("The policy names no prior period", journal, first, "--prior", page)
            self.refused("gaiap-statement/1 belongs here, not gaiap-policy/1", "--check", first)
            other = Path(folder) / "other.json"
            for says, words, old, new in (("about another entity or epoch", (journal, again, "--prior"), '"entity":"lantern"', '"entity":"vega"'),
                                          ("about another entity or epoch", (journal, again, "--prior"), '"epoch":"s1"', '"epoch":"s2"'),
                                          ("closing: Noncanonical decimal string", ("--check",), '"closing":"278100"', '"closing":"0278100"'),
                                          (f"trust: gaps: {2 ** 100}", ("--check",), '"gaps":"', f'"gaps":"{2 ** 100}')):
                other.write_text(page.read_text().replace(old, new))
                self.refused(says, *words, other)
            for says, now, rules in (
                    ("The journal is about lantern and the policy about vega", rows, {**policy, "entity": "vega"}),
                    ("The prior report is this report", rows, later()),
                    ("The prior report knew more than this one", rows, later(knownByMs=str(int(period["knownByMs"]) + 1))),
                    ("The prior period overlaps this period", rows, later(toMs=str(int(period["toMs"]) - 1))),
                    ("contains itself", rows, {**policy, "places": loop}),
                    ("The hours of ship:hauler-1 are too large a number|An amount needs more than 64 bits", fleet, forever),
                    ("fuel-1: nothing can move from asset:cash to memo:open:job, they are separate books", crossed, policy)):
                with self.subTest(says):
                    self.refused(says, *saved(folder, now, rules))
            shifted = {**json.loads(again.read_text()), "prior": {**period, "fromMs": "1"}}
            self.refused("The prior statement has another fromMs", *saved(folder, rows, shifted), "--prior", page)


if __name__ == "__main__":
    unittest.main()
