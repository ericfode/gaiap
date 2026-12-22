"""Run the examples of the standard on the program: the numbers come from the text, the answers from the journal and the reports."""

from fractions import Fraction
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
PLATES = ROOT / "examples/plates"
TEXT = (ROOT / "STANDARD.md").read_text()
HOUR = 3_600_000
DAY = 24 * HOUR
NUMBER = r"[+−]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
OUTSIDE = {"vega": "independent", "kestrel": "independent", "yard": "autonomous", "insurer": "autonomous"}
PEOPLE = {"pilot-1": "member", "pilot-2": "member", "pilot-5": "member", **OUTSIDE}
EXAMPLES, CASES = {}, {}


def example(rule):
    return lambda run: EXAMPLES.setdefault(rule, run)


def case(number):
    return lambda run: CASES.setdefault(number, run)


def number(text):
    return Fraction(text.replace(",", "").replace("−", "-").replace("+", ""))


def numbers(text):
    return [number(found) for found in re.findall(NUMBER, re.sub(r"`[^`]*`", "", text))]


def cr(amount):
    return int(amount * 100)


def rows(title):
    lines = [line for line in TEXT.splitlines() if line.startswith("|")]
    start = next(at for at, line in enumerate(lines) if line.startswith(title))
    found = []
    for line in lines[start:]:
        cells = [cell.strip().replace("*", "") for cell in line.strip("|").split("|")]
        if found and len(cells) != len(found[0]):
            break
        found.append(cells)
    return found[:1] + found[2:]


def examples():
    pattern = r"(?m)^\| \*\*(\d{3,4}(?:\.\d)?)\*\* \|[^|]*\| ([^|]*) \|$"
    parts = re.split(r"(?m)^(?=\| \| Rule \|)", TEXT)
    shown = [part for part in parts if re.match(r"\| \| Rule \| (At Lantern|For example) \|", part)]
    return {rule: text for part in shown for rule, text in re.findall(pattern, part)}


class Program:
    def __init__(self, path):
        self.path, self.folder = path, Path(tempfile.mkdtemp())

    def run(self, command, *files):
        done = subprocess.run([self.path, command, *map(str, files)], cwd=ROOT, capture_output=True, text=True)
        if done.returncode:
            raise AssertionError(f"{command}: {done.stderr or done.stdout}")
        return done.stdout

    def save(self, name, text):
        path = self.folder / name
        path.write_text(text)
        return path


class Journal:
    def __init__(self, text):
        self.entries = [json.loads(line) for line in text.splitlines()]

    def within(self, period):
        part = Journal("")
        part.entries = [entry for entry in self.entries if int(period["fromMs"]) < int(entry["effectiveMs"]) <= int(period["toMs"])]
        return part

    def moved(self, account, unit="cr", **names):
        total = 0
        for entry in self.entries:
            for move in entry["moves"]:
                for side, sign in (("to", 1), ("from", -1)):
                    here = {**entry["at"], **move[side]}
                    if move["unit"] == unit and f"{here['account']}:".startswith(f"{account}:") and all(here.get(name) == value for name, value in names.items()):
                        total += sign * int(move["amount"])
        return total

    def entry(self, name):
        return next(entry for entry in self.entries if entry["id"] == name)


class Faction:
    def __init__(self, days=7, known=None, credits=10_000, **policy):
        self.events, self.days = [], days
        self.policy = {"format": "gaiap-policy/1", "entity": "lantern", "period": {"fromMs": "0", "toMs": str(days * DAY), "knownByMs": str((days if known is None else known) * DAY)},
                       "pools": "place", "materiality": "100", "purposes": [], "places": [], "uses": [], "quotes": [],
                       "parties": [{"id": name, "kind": kind} for name, kind in PEOPLE.items()], **policy}
        if credits:
            self.tell("start", 0, "open", balances=[cash(credits)])

    def tell(self, name, day, kind, known=None, revision=1, corrects=None, receipt=True, at=None, **data):
        time = int(day * DAY)
        self.events.append({"format": "gaiap-event/1", "entity": "lantern", "source": "worked", "epoch": "s1", "id": name, "kind": kind, "effectiveMs": str(time),
                            "observedMs": str(time), "admittedMs": str(time if known is None else int(known * DAY)), "revision": revision, "corrects": corrects,
                            "evidence": [f"receipt-{name}"] if receipt else [], "at": at or {}, "data": data})
        return self

    def buy(self, name, day, item, units, amount, **at):
        return self.tell(name, day, "buy", at={"place": "foundry", "party": "kestrel", **at}, goods=[good(item, units, amount)], by=[cash()])

    def sell(self, name, day, item, units, amount, known=None, **at):
        return self.tell(name, day, "sell", known, at={"place": "aurora", "party": "vega", **at}, goods=[good(item, units, amount)], by=[cash()])

    def ship(self, name, day, amount):
        return self.tell(name, day, "buy", at={"place": "foundry", "party": "yard"}, plant=[{"lot": name, "item": "hauler", "amount": str(cr(amount))}], by=[cash()])

    def count(self, day, amount):
        return self.tell(f"count-{day}", day, "count", cash=[{"place": "treasury", "amount": str(cr(amount))}])

    def files(self):
        lines = "".join(json.dumps(event) + "\n" for event in self.events)
        return PROGRAM.save("events.ndjson", lines), PROGRAM.save("policy.json", json.dumps(self.policy))

    def journal(self, *prior):
        return Journal(PROGRAM.run("book", *prior, *self.files()))

    def report(self, command="close"):
        events, policy = self.files()
        return json.loads(PROGRAM.run(command, PROGRAM.save("journal.ndjson", PROGRAM.run("book", events, policy)), policy))


def cash(amount=None):
    return {"as": "cash", "place": "treasury", **({} if amount is None else {"amount": str(cr(amount))})}


def owed(word, lot, amount=None, **rest):
    return {"as": word, "lot": lot, **({} if amount is None else {"amount": str(cr(amount))}), **rest}


def good(item, units, amount=None):
    return {"item": item, "units": str(int(units)), **({} if amount is None else {"amount": str(cr(amount))})}


def same(shown, wanted):
    if shown != wanted:
        raise AssertionError(f"The program says {shown}, the standard says {wanted}")


def line(report, section, name, column="amount"):
    return sum(int(row[column]) for row in report[section] if row["line"] == name)


@example("103.2")
def shares(total, *parts):
    trips = [f"trip-{at}" for at in range(len(parts))]
    story = Faction()
    for lot in trips:
        story.tell(f"{lot}-start", 1, "begin", at={"lot": lot, "place": "foundry"}, **{"as": "run"})
    story.tell("tolls", 2, "spend", by=[cash(total)], into=[{"to": lot, "as": "fee", "weight": "1"} for lot in trips])
    journal = story.journal()
    same([journal.moved("asset:wip", lot=lot) for lot in trips], [cr(part) for part in parts])


@example("104")
def loan_and_purse(borrowed, purse):
    journal = Faction(credits=0).tell("loan", 1, "collect", at={"party": "vega"}, **{"from": [owed("borrowed", "loan-1")], "to": [cash(borrowed)]}).journal()
    same([journal.moved("asset:cash"), -journal.moved("liability:borrowed")], [cr(purse), cr(borrowed)])


@example("202")
def booked_later(day, booked, counts):
    on_time, later = [Faction(days=7, known=known).sell("sale", day - Fraction(1, 2), "plate", 0 + 10, 120, known=booked) for known in (booked - 1, booked)]
    for story in (on_time, later):
        story.tell("plates", 0, "open", at={"place": "aurora"}, goods=[good("plate", 10, 50)])
    same([line(story.report(), "performance", "sales") for story in (on_time, later)], [0, 12_000])
    same(int(counts), int(day))


@example("203")
def found_and_explained(counted, extra, learned, sold, again):
    story = Faction(credits=1_000).tell("plates", 0, "open", at={"place": "aurora"}, goods=[good("plate", 10, 50)]).count(counted, 1_000 + extra)
    same(-story.journal().moved("equity:unidentified"), cr(extra))
    journal = story.sell("sale", sold, "plate", 10, extra, known=learned).journal()
    same([journal.moved("equity:unidentified"), -journal.moved("revenue:goods"), int(journal.entry("sale")["effectiveMs"])], [0, cr(extra), again * DAY])


@example("204")
def corrected(right, wrong, back):
    story = Faction()
    story.tell("fee", 1, "spend", by=[cash(wrong)], into=[{"as": "fee"}])
    story.tell("fee-2", 1, "spend", known=2, revision=2, corrects="fee", by=[cash(right)], into=[{"as": "fee"}])
    journal = story.journal()
    same([journal.moved("expense:fee"), [cr(back)]], [cr(right), [int(move["amount"]) for entry in journal.entries if entry["corrects"] for move in entry["moves"]]])


@example("205")
def one_tick(purse, paid, received, before, after, never):
    story = Faction(credits=purse).tell("plates", 0, "open", at={"place": "aurora"}, goods=[good("plate", 100, 500)])
    report = story.sell("sale", 1, "plate", 100, received).ship("hauler-3", 1, paid).report()
    same([int(report["liquidity"]["lowest"]["amount"]), line(report, "position", "cash", "closing")], [cr(min(before, after)), cr(after)])


@example("207")
def rolled_back(received):
    story = Faction().tell("plates", 0, "open", at={"place": "aurora"}, goods=[good("plate", 100, 500)]).sell("sale", 1, "plate", 100, received)
    journal = story.tell("back", 1, "void", known=2, revision=2, corrects="sale").journal()
    same([journal.moved("asset:cash"), journal.moved("held:free", "item:plate")], [cr(10_000), 100])


@example("302")
def ordered(units, aside, came, cost, free):
    each = aside / units
    story = Faction().tell("order", 1, "begin", at={"lot": "bid-1", "place": "foundry", "party": "kestrel"}, cash=[{"place": "treasury", "amount": str(cr(aside))}], **{"as": "bid", "from": {"place": "treasury"}})
    same(story.journal().moved("asset:restricted"), cr(aside))
    story.tell("fill", 2, "buy", at={"place": "foundry", "party": "kestrel", "lot": "bid-1"}, goods=[{**good("ore", came, came * each)}], by=[{"as": "escrow", "lot": "bid-1"}], to={"place": "foundry", "lot": None})
    filled = story.journal()
    ended = story.tell("cancel", 3, "close", at={"lot": "bid-1"}, cash=[{"place": "treasury"}]).journal()
    same([filled.moved("asset:stock"), filled.moved("asset:restricted"), ended.moved("asset:cash") - filled.moved("asset:cash")], [cr(cost), cr(free), cr(free)])


@example("303")
def one_average(mined, at_first, bought, then, together, average):
    story = Faction().tell("ore", 0, "open", at={"place": "foundry"}, goods=[good("ore", mined, mined * at_first)]).buy("more", 1, "ore", bought, bought * then)
    story.tell("half", 2, "use", at={"place": "foundry"}, goods=[good("ore", together / 2)], into=[{"as": "supplies"}])
    same([mined + bought, story.journal().moved("expense:supplies")], [together, cr(together / 2 * average)])


@example("301")
def sold(plates, sales, cost):
    entry = WEEKS[1].entry("sale-1-2-paid")
    same([int(move["amount"]) for move in entry["moves"]], [cr(sales), cr(cost), plates])


def trip(story, name, day, burned, lands, **goods):
    story.buy(f"{name}-fuel", day, "fuel", burned / 5, burned)
    story.tell(f"{name}-start", day, "begin", at={"lot": name, "place": "foundry"}, **{"as": "run", **goods})
    story.tell(f"{name}-burn", day, "use", at={"place": "foundry"}, goods=[good("fuel", burned / 5)], **{"from": {"place": "foundry"}, "into": [{"to": name, "as": "fuel"}]})
    return story.tell(f"{name}-land", day + Fraction(1, 6), "yield", at={"lot": name}, final=True, **lands) if lands else story


@example("304")
def mined(burned, units, each):
    journal = trip(Faction(), "trip-1", 1, burned, {"goods": [good("ore", units)], "to": {"place": "foundry"}}).journal()
    same(journal.moved("asset:stock", item="ore"), cr(units * each))


@example("305")
def smelted(ore, fee, plates, each):
    story = Faction().tell("ore", 0, "open", at={"place": "foundry"}, goods=[good("ore", ore, ore)])
    story.tell("job", 1, "begin", at={"lot": "job-1", "place": "foundry"}, goods=[good("ore", ore)], **{"as": "job", "from": {"place": "foundry"}})
    story.tell("fee", 1, "spend", at={"lot": "job-1", "party": "yard"}, by=[cash(fee)], into=[{"to": "job-1", "as": "fee"}])
    story.tell("done", 2, "yield", at={"lot": "job-1"}, used=[good("ore", ore)], goods=[good("plate", plates)], to={"place": "foundry"}, final=True)
    same(story.journal().moved("asset:stock", item="plate"), cr(plates * each))


@example("306")
def dearer_ore(price, cost):
    results = []
    for asked in (2, price):
        quotes = [{"item": "ore", "place": "foundry", "side": side, "price": str(cr(asked)), "depth": "400", "atMs": str(7 * DAY)} for side in ("bid", "ask")]
        report = Faction(quotes=quotes).tell("ore", 0, "open", at={"place": "foundry"}, goods=[good("ore", 200, 200 * cost)]).report()
        results.append((int(report["result"]["net"]), line(report, "position", "stock", "closing")))
    same(results, [(0, cr(200 * cost))] * 2)


@example("307")
def after_a_year(price, still):
    report = Faction(days=365).ship("hauler-3", 1, price).report()
    same([line(report, "position", "plant", "closing"), int(report["result"]["net"])], [cr(still), 0])


@example("308")
def carried(plates, cost, burned, each):
    story = Faction().tell("plates", 0, "open", at={"place": "foundry"}, goods=[good("plate", plates, cost)])
    load = [good("plate", plates)]
    journal = trip(story, "trip-1", 1, burned, {"how": "landed", "goods": load, "to": {"place": "aurora"}}, goods=load, **{"from": {"place": "foundry"}}).journal()
    same(journal.moved("asset:stock", place="aurora"), cr(plates * each))


@example("309")
def shot_down(price, plates, loss, paid, recovered):
    story = Faction().ship("hauler-3", 1, price).tell("plates", 0, "open", at={"place": "foundry"}, goods=[good("plate", plates, loss - price)])
    story.tell("raid", 2, "lose", at={"place": "foundry"}, cause="raid", plant=[{"lot": "hauler-3"}], goods=[good("plate", plates)])
    story.tell("insured", 3, "collect", at={"party": "insurer"}, to=[cash(paid)], **{"from": [{"as": "recovery"}]})
    journal = story.journal()
    same([journal.moved("expense:loss"), -journal.moved("revenue:recovery")], [cr(loss), cr(recovered)])


@example("310")
def paid_back(borrowed, back, cost):
    story = Faction().tell("loan", 1, "collect", at={"party": "vega"}, to=[cash(borrowed)], **{"from": [owed("borrowed", "loan-1")]})
    story.tell("interest", 5, "spend", at={"party": "vega"}, by=[owed("interest", "loan-1", back - borrowed)], into=[{"as": "interest"}])
    story.tell("repaid", 6, "pay", at={"party": "vega"}, to=[owed("borrowed", "loan-1", borrowed), owed("interest", "loan-1", back - borrowed)], **{"from": [cash(back)]})
    journal = story.journal()
    same([journal.moved("expense"), journal.moved("liability"), journal.moved("asset:cash")], [cr(cost), 0, cr(10_000 - cost)])


@example("317")
def handed_over(plates):
    story = Faction().tell("plates", 0, "open", at={"place": "hold:pilot-2"}, goods=[good("plate", plates, 30)])
    journal = story.tell("hand-over", 1, "move", at={"actor": "pilot-2"}, goods=[good("plate", plates)], to={"place": "hold:pilot-1"}, **{"from": {"place": "hold:pilot-2"}}).journal()
    same([journal.moved("revenue"), journal.moved("asset:stock", place="hold:pilot-1")], [0, 3_000])


def earned(journal, job):
    return -journal.moved("revenue", purpose=job) - journal.moved("expense", purpose=job)


@example("1001")
def goal(plates):
    job = next(job for job in POLICIES[1]["purposes"] if job["title"].startswith("Sell plates"))
    same([job["aim"], job["goals"][0]["amount"]], ["earn", str(plates)])


@example("1002")
def all_jobs(*parts):
    same([earned(WEEKS[1], job) for job in ("bring-ore", "smelt", "sell-plates")], [cr(part) for part in parts[:3]])
    same(earned(WEEKS[1], None) + sum(cr(part) for part in parts[:3]), cr(parts[3]))


@example("1003")
def budget(allowed, aside, spent, *rest):
    job = {"id": "smelt", "parent": None, "title": "Make plates", "level": "standing", "aim": "make", "goals": [],
           "revisions": [{"revision": 1, "effectiveMs": "0", "admittedMs": "0", "status": "active", "officer": "pilot-5", "authority": "pilot-5", "ceiling": str(cr(allowed))}]}
    story = Faction(purposes=[job]).buy("ore", 2, "ore", spent / 2, spent, purpose="smelt")
    story.tell("order", 1, "begin", at={"lot": "bid-1", "place": "foundry", "party": "kestrel", "purpose": "smelt"}, cash=[{"place": "treasury", "amount": str(cr(aside))}],
               committed=str(cr(aside)), **{"as": "bid", "from": {"place": "treasury"}})
    left = story.report("flows")["purposes"][0]["authority"]
    same([int(left[name]) for name in ("ceiling", "committed", "charged", "remaining")], [cr(amount) for amount in (allowed, aside, spent, rest[-1])])


@example("1008")
def one_fuel_bill(whole, below):
    burned = [WEEKS[1].moved("out:used", "item:fuel", purpose=job) * 500 for job in ("bring-ore", "smelt", "sell-plates")]
    same([WEEKS[1].moved("out:used", "item:fuel") * 500, sum(burned)], [cr(whole), cr(below)])


class Examples(unittest.TestCase):
    def test_each_example_of_a_rule(self):
        shown = {rule: text for rule, text in examples().items() if numbers(text)}
        for rule, text in shown.items():
            with self.subTest(rule=rule, text=text):
                self.assertIn(rule, EXAMPLES)
                EXAMPLES[rule](*numbers(text))
        self.assertEqual(sorted(set(EXAMPLES) - set(shown)), [])


if __name__ == "__main__":
    PROGRAM = Program(sys.argv.pop(1))
    POLICIES = {week: json.loads((PLATES / f"week-{week}.policy.json").read_text()) for week in range(1, 5)}
    WHOLE = Journal(PROGRAM.run("book", PLATES / "events.ndjson", PLATES / "week-4.policy.json"))
    WEEKS = {week: WHOLE.within(policy["period"]) for week, policy in POLICIES.items()}
    unittest.main()
