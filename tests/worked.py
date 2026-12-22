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
EXAMPLES, CASES, TABLES, SENTENCES = {}, {}, {}, {}
FREE = {"202": [9], "203": [5, 62, 6], "306": [Fraction(12, 5)], "311": [12, 2], "312": [100], "314": [70, 9], "315": [50], "317": [10]}


def listed(tests):
    return lambda place: lambda run: tests.setdefault(place, run)


example, case, drawn, told = map(listed, (EXAMPLES, CASES, TABLES, SENTENCES))


def number(text):
    return Fraction(text.replace(",", "").replace("−", "-").replace("+", ""))


def numbers(text):
    return [number(found) for found in re.findall(NUMBER, re.sub(r"`[^`]*`", "", text))]


def cr(amount):
    return int(amount * 100)


def rows(title):
    block = next(block for block in re.findall(r"(?:^\|.*\n)+", TEXT, re.M) if block.startswith(title))
    return [[cell.strip().replace("*", "") for cell in line.strip("|").split("|")] for line in block.splitlines()[2:]]


def answers(cell):
    return [word or number(figure) for word, figure in re.findall(rf"`([^`]*)`|({NUMBER})", cell.split(" = ")[-1])]


def table(title):
    return {row[0]: [found for cell in row[1:] for found in answers(cell)] for row in rows(title)}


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
        return self.tell(f"count-{day}", day, "count", cash=[till(amount)])

    def files(self):
        lines = "".join(json.dumps(event) + "\n" for event in self.events)
        return PROGRAM.save("events.ndjson", lines), PROGRAM.save("policy.json", json.dumps(self.policy))

    def journal(self, *prior):
        return Journal(PROGRAM.run("book", *prior, *self.files()))

    def report(self, command="close"):
        events, policy = self.files()
        return json.loads(PROGRAM.run(command, PROGRAM.save("journal.ndjson", PROGRAM.run("book", events, policy)), policy))


def till(amount=None):
    return {"place": "treasury", **({} if amount is None else {"amount": str(cr(amount))})}


def cash(amount=None):
    return {"as": "cash", **till(amount)}


def owed(word, lot, amount=None, **rest):
    return {"as": word, "lot": lot, **({} if amount is None else {"amount": str(cr(amount))}), **rest}


def good(item, units, amount=None):
    return {"item": item, "units": str(int(units)), **({} if amount is None else {"amount": str(cr(amount))})}


def purpose(name, title, aim="make", **revision):
    order = {"revision": 1, "effectiveMs": "0", "admittedMs": "0", "status": "active", "officer": "pilot-5", "authority": "pilot-5", **revision}
    return {"id": name, "parent": None, "title": title, "level": "standing", "aim": aim, "goals": [], "revisions": [order]}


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


@case(4)
@example("201")
def no_answer(first, second, aside):
    paid, units = max(first, second), min(first, second)
    story = Faction().tell("order", 1, "begin", at={"lot": "order-1", "place": "foundry", "party": "kestrel"}, cash=[till(paid)],
                           **{"as": "unresolved", "from": {"place": "treasury"}})
    journal = story.journal()
    same([journal.moved("asset:restricted"), journal.moved("held", "item:ore"), journal.moved("expense"), units], [cr(aside), 0, 0, 20])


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
    same([int(report["liquidity"]["lowest"]["amount"]), line(report, "position", "cash", "closing"), purse - paid], [cr(min(before, after)), cr(after), never])


@example("207")
def rolled_back(received):
    story = Faction().tell("plates", 0, "open", at={"place": "aurora"}, goods=[good("plate", 100, 500)]).sell("sale", 1, "plate", 100, received)
    journal = story.tell("back", 1, "void", known=2, revision=2, corrects="sale").journal()
    same([journal.moved("asset:cash"), journal.moved("held:free", "item:plate"), -WEEKS[1].moved("revenue:goods")], [cr(10_000), 100, cr(received)])


@example("302")
def ordered(units, aside, came, cost, free):
    each = aside / units
    story = Faction().tell("order", 1, "begin", at={"lot": "bid-1", "place": "foundry", "party": "kestrel"}, cash=[till(aside)], **{"as": "bid", "from": {"place": "treasury"}})
    same(story.journal().moved("asset:restricted"), cr(aside))
    story.tell("fill", 2, "buy", at={"place": "foundry", "party": "kestrel", "lot": "bid-1"}, goods=[{**good("ore", came, came * each)}], by=[{"as": "escrow", "lot": "bid-1"}], to={"place": "foundry", "lot": None})
    filled = story.journal()
    ended = story.tell("cancel", 3, "close", at={"lot": "bid-1"}, cash=[till()]).journal()
    same([filled.moved("asset:stock"), filled.moved("asset:restricted"), ended.moved("asset:cash") - filled.moved("asset:cash")], [cr(cost), cr(free), cr(free)])


@case(13)
@example("303")
def one_shelf(first, at_first, second, then, used, cost):
    story = Faction().tell("ore", 0, "open", at={"place": "foundry"}, goods=[good("ore", first, first * at_first)]).buy("more", 1, "ore", second, second * then)
    same(story.tell("used", 2, "use", at={"place": "foundry"}, goods=[good("ore", used)], into=[{"as": "supplies"}]).journal().moved("expense:supplies"), cr(cost))


@example("301")
def sold(plates, sales, cost):
    entry = WEEKS[1].entry("sale-1-2-paid")
    same([int(move["amount"]) for move in entry["moves"]], [cr(sales), cr(cost), plates])


def trip(story, name, day, burned, lands, work={}, **goods):
    story.buy(f"{name}-fuel", day, "fuel", burned / 5, burned, **work)
    story.tell(f"{name}-start", day, "begin", at={"lot": name, "place": "foundry", **work}, **{"as": "run", **goods})
    story.tell(f"{name}-burn", day, "use", at={"place": "foundry", **work}, goods=[good("fuel", burned / 5)], **{"from": {"place": "foundry"}, "into": [{"to": name, "as": "fuel"}]})
    return story.tell(f"{name}-land", day + Fraction(1, 6), "yield", at={"lot": name, **work}, final=True, **lands)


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


@case(1)
@example("306")
def dearer_ore(price, cost):
    results = []
    for asked in (2, price):
        quotes = [{"item": "ore", "place": "foundry", "side": side, "price": str(cr(asked)), "depth": "400", "atMs": str(7 * DAY)} for side in ("bid", "ask")]
        report = Faction(quotes=quotes).tell("ore", 0, "open", at={"place": "foundry"}, goods=[good("ore", 200, 200 * cost)]).report()
        results.append((int(report["result"]["net"]), line(report, "position", "stock", "closing")))
    landed = int(WEEKS[1].entry("ore-1-1-land")["moves"][0]["amount"])
    same(results + [cr(200 * cost)], [(0, landed)] * 2 + [landed])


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
    story, cargo = Faction().ship("hauler-3", 1, price), {}
    if plates:
        story.tell("plates", 0, "open", at={"place": "foundry"}, goods=[good("plate", plates, plates * 3)])
        cargo = {"goods": [good("plate", plates)]}
    story.tell("raid", 2, "lose", at={"place": "foundry"}, cause="raid", plant=[{"lot": "hauler-3"}], **cargo)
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


def owed_and_paid(word, cost, amount, day, paid):
    story = Faction(days=14).tell("owed", day, "spend", at={"party": "yard"}, by=[owed(word, "bill-1", amount)], into=[{"as": cost}])
    return story.tell("paid", paid, "pay", at={"party": "yard"}, to=[owed(word, "bill-1", amount)], **{"from": [cash()]}).journal()


@example("311")
def taxed(tax, week, paid, belongs):
    journal = owed_and_paid("tax", "tax", tax, 7 * week, 7 * paid)
    same([journal.moved("expense:tax"), int(journal.entry("owed")["effectiveMs"])], [cr(tax), 7 * belongs * DAY])


@example("312")
def given(member, ally):
    story = Faction().tell("dues", 1, "collect", at={"party": "pilot-1"}, to=[cash(member)], **{"from": [{"as": "contributed"}]})
    journal = story.tell("gift", 2, "collect", at={"party": "kestrel"}, to=[cash(ally)], **{"from": [{"as": "support"}]}).journal()
    same([-journal.moved("equity:contributed"), -journal.moved("revenue")], [cr(member), cr(ally)])


@example("313")
def berth(days, price, each):
    story = Faction(days=int(days)).tell("berth", 0, "begin", at={"lot": "berth-1", "party": "yard"}, cash=[till(price)], dueMs=str(int(days) * DAY), **{"as": "right"})
    used = [story.tell(f"day-{day}", day, "spend", at={"party": "yard"}, by=[owed("right", "berth-1")], into=[{"as": "upkeep"}]).journal().moved("expense:upkeep") for day in (1, int(days))]
    same(used, [cr(each), cr(price)])


@example("314")
def rent(amount, paid, day):
    journal = owed_and_paid("payable", "upkeep", amount, 7, paid)
    same([entry["id"] for entry in journal.entries if int(entry["effectiveMs"]) == day * DAY], ["owed"])


@example("315")
def fined(_, taken, cost):
    same(Faction().tell("fine", 1, "spend", by=[cash(taken)], into=[{"as": "penalty"}]).journal().moved("expense:penalty"), cr(cost))


@example("316")
def package(worst, listed):
    story = Faction().tell("package", 1, "begin", at={"lot": "package-1", "place": "foundry", "party": "kestrel"}, goods=[good("crate", 1)], exposed=str(cr(worst)), **{"as": "custody"})
    journal = story.journal()
    same([journal.moved("liability"), journal.moved("memo:exposed")], [0, cr(listed)])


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
    story = Faction(purposes=[purpose("smelt", "Make plates", ceiling=str(cr(allowed)))]).buy("ore", 2, "ore", spent / 2, spent, purpose="smelt")
    story.tell("order", 1, "begin", at={"lot": "bid-1", "place": "foundry", "party": "kestrel", "purpose": "smelt"}, cash=[till(aside)],
               committed=str(cr(aside)), **{"as": "bid", "from": {"place": "treasury"}})
    order, row = story.report("close")["purposes"][0], story.report("report")["jobs"]["rows"][0]
    left = [int(order["ceiling"]), int(order["committed"]), int(row["spent"])]
    same([*left, left[0] - left[1] - left[2]], [cr(amount) for amount in rest])


@example("1008")
def one_fuel_bill(whole, below):
    burned = [WEEKS[1].moved("out:used", "item:fuel", purpose=job) * 500 for job in ("bring-ore", "smelt", "sell-plates")]
    same([WEEKS[1].moved("out:used", "item:fuel") * 500, sum(burned)], [cr(whole), cr(below)])


@case(2)
def two_gaps(found, missing, gaps, net):
    story = Faction(credits=1_000).count(2, 1_000 + found).count(5, 1_000 + found - missing)
    cash = [row for row in story.report()["cash"] if row["activity"] == "unidentified"]
    same([sum(int(row["in"]) + int(row["out"]) for row in cash), sum(int(row["amount"]) for row in cash)], [cr(gaps), cr(net)])


@case(3)
def lent(crates):
    story = Faction().tell("lent", 1, "begin", at={"lot": "crate-1", "place": "foundry", "party": "vega"}, goods=[good("crate", crates)], **{"as": "custody"})
    before = story.journal()
    same([before.moved(account) for account in ("asset:stock", "revenue", "expense")] + [before.moved("held:custody", "item:crate")], [0, 0, 0, crates])
    story.tell("handed-in", 2, "close", at={"lot": "crate-1", "place": "aurora"}).tell("reward", 2, "earn", at={"party": "vega"}, services=[{"as": "mission"}], by=[cash(20)])
    after = story.journal()
    same([after.moved("revenue"), after.moved("held:custody", "item:crate")], [-2_000, 0])


@case(7)
def twice():
    story = Faction().buy("ore", 1, "ore", 10, 20)
    once = story.journal()
    story.events.append(story.events[-1])
    same(story.journal().moved("asset:stock"), once.moved("asset:stock"))


@case(8)
def late_receipt(week, arrives, *stays):
    early, late = [Faction(days=7 * end, known=7 * end, prior=prior) for end, prior in ((1, None), (2, {"fromMs": "0", "toMs": str(7 * DAY), "knownByMs": str(7 * DAY)}))]
    late.policy["period"]["fromMs"] = str(7 * DAY)
    results = [early.report()["result"]["net"]]
    for story in (early, late):
        story.tell("fuel", 6, "spend", known=9, by=[cash(30)], into=[{"as": "fuel"}])
    same([early.report()["result"]["net"], line(late.report(), "equity", "corrections")], [*results, -3_000])


@case(9)
def lost_and_insured(price, paid, loss, recovered):
    shot_down(price, 0, loss, paid, recovered)


@case(10)
def tank_nobody_counted():
    story = Faction().tell("fuel", 0, "open", at={"place": "foundry"}, goods=[good("fuel", 10, 50)])
    journal = story.tell("look", 5, "count", at={"place": "foundry"}, goods=[{"item": "fuel", "units": None}]).journal()
    same([journal.moved("held:free", "item:fuel"), journal.moved("equity:unidentified")], [10, 0])


@case(12)
def pilot_who_left():
    job = purpose("smelt", "Make plates")
    story = Faction(days=14, purposes=[job]).tell("trip", 1, "begin", at={"lot": "trip-1", "place": "foundry", "purpose": "smelt", "actor": "pilot-2"}, **{"as": "run"})
    report = story.report()
    same([row["lot"] for name in ("jobs", "open") for row in report[name]], ["trip-1"])
    same(report["purposes"][0]["officer"], "pilot-5")


def money(row, *names):
    return [Fraction(row[name]) / 100 for name in names]


def job(name):
    return next(row for row in REPORT["jobs"]["rows"] if row["title"].startswith(name))


def total(section, name, column="amount", item=None):
    found = [row for row in CLOSED[section] if name in (row["line"], row.get("element"), row.get("activity"))]
    parts = found if item is None else [part for row in found for part in row["detail"] if part["item"] == item]
    return Fraction(sum(int(part[column]) for part in parts), 100)


@drawn("| Position, cr |")
def position():
    both = lambda name, item=None: [total("position", name, side, item) for side in ("opening", "closing")]
    return {"Credits": both("cash"), "Haulers": both("plant", "hauler"), "Smelter": both("plant", "smelter"), "Owned": both("asset"), "Owed": both("liability"),
            "Unexplained: found, missing": both("unidentified") * 2, "Net assets": [total("equity", "opening"), total("equity", "closing")]}


@drawn("| Performance, cr |")
def performance():
    return {"Sales": [total("performance", "sales")], "Cost of sales": [-total("performance", "cost-of-sales")], "Losses": [total("performance", "casualties")],
            "Result": [Fraction(CLOSED["result"]["net"]) / 100], "Of it, what does not repeat": [Fraction(CLOSED["result"]["once"]) / 100]}


@drawn("| Cash, cr |")
def purse():
    flow = {name: Fraction(amount) / 100 for name, amount in CLOSED["liquidity"].items() if isinstance(amount, str)}
    return {"Received from buyers": [total("cash", "operating", "in")], "Paid for fuel and fees": [-total("cash", "operating", "out")], "From running it": [flow["operating"]],
            "Ships and stations": [flow["investing"]], "Owners and lenders": [flow["financing"]],
            "Unexplained: in, out": [total("cash", "unidentified", "in"), total("cash", "unidentified", "out")], "Change of the purse": [flow["closing"] - flow["opening"]]}


@drawn("| Goods, units |")
def goods():
    lines = {item: [row for row in CLOSED["resources"] if row["item"] == item] for item in ("fuel", "ore", "plate")}
    return {label: [sum(int(row[side]) if isinstance(row[side], str) else sum(map(int, row[side].values())) for row in lines[item]) for side in ("opening", "in", "out", "closing")]
            for label, item in (("Fuel", "fuel"), ("Ore", "ore"), ("Plates", "plate"))}


@drawn("| Week 1 | cr |")
def earned_and_kept():
    return {"100 plates sold at 12.00": [total("performance", "sales")], "What they had cost: fuel 400, smelter 100": [-total("performance", "expense")],
            "Result": [Fraction(CLOSED["result"]["net"]) / 100], "Paid for one more hauler": [total("cash", "investing")], "More in the purse": purse()["Change of the purse"]}


def went(side, item, job=None):
    return Fraction(sum(int(row["amount"]) for row in REPORT["went"]["credits"][side]["rows"] if row["item"] == item and job in (None, row["job"])), 100)


@drawn("| Section | You ask |")
def ten_answers():
    return {"`trust`": [], "`result`": money(REPORT["result"], "result"), "`went`": [went("in", "plate"), went("out", "hauler"), went("out", "fuel"), went("out", None)],
            "`jobs`": money(job("Sell plates"), "perHour") + money(job("Bring ore"), "perHour"), "`crafts`": [each / int(row["units"]) for row in REPORT["crafts"]["rows"] for each in money(row, "adds")],
            "`stock`": [], "`stuck`": [Fraction(REPORT["stuck"]["ships"][0]["hoursMs"]) / HOUR], "`levers`": money(REPORT["levers"]["rows"][0], "adds"),
            "`wheel`": [], "`ask`": [int(job("Sell plates")["goals"][0]["goal"])]}


@drawn("| Lever | Adds a week |")
def two_levers():
    opening, other = [next(row for row in REPORT["levers"]["rows"] if row["kind"] == kind) for kind in ("open", "move")]
    (first, needs), (second, still) = [[*money(row, "adds"), *money(row["needs"], "credits")] for row in (opening, other)]
    return dict(zip(table("| Lever | Adds a week |"), [[first, needs, int(opening["units"]) + WEEKS[1].moved("out:sold", "item:plate")], [second, still, first - second]]))


@case(5)
def one_bid(last, once):
    units = {row["name"]: int(row["units"]) for row in REPORT["levers"]["rows"] if "bid" in [shared["what"] for shared in row["shares"]]}
    same([*units.values(), sum(int(row["units"]) for row in REPORT["levers"]["plan"]["levers"] if row["lever"] in units)], [last, last, once])


@told("**Do:** Ask what of it repeats")
def free_to_spend(*shown):
    same(money(REPORT["result"]["credits"], "end", "reserve", "free"), [*shown])


@drawn("| Missing, found |")
def unexplained():
    out = {}
    for label in table("| Missing, found |"):
        missing, found = numbers(label)
        story = Faction(credits=2_000).tell("fuel", 1, "spend", by=[cash(1_200)], into=[{"as": "fuel"}]).count(2, 800 - missing)
        story.tell("help", 3, "collect", at={"party": "vega"}, to=[cash(1_200)], **{"from": [{"as": "support"}]}).count(5, 2_000 - missing + found)
        trust = story.report("report")["trust"]
        out[label] = [*money(trust, "gaps", "share"), trust["status"]]
    return out


@drawn("| Week 1 | In the books |")
def jobs_with_hand_overs():
    out = {}
    for name in ("Bring ore", "Make plates", "Sell plates"):
        row = job(name)
        books, result = money(row, "books", "result")
        out[name] = [books, result - books, result, *([Fraction(row["hoursMs"]) / HOUR, *money(row, "perHour", "above")] if row["perHour"] else [])]
    sums = [sum(row[at] for row in out.values() if len(row) > at) for at in range(6)]
    return {**out, "Lantern": sums[:4] + sums[5:]}


@drawn("| On the list | Costs you |")
def waiting():
    hours = Fraction(REPORT["stuck"]["ships"][0]["hoursMs"]) / HOUR
    usual = money(REPORT["jobs"]["usual"][0], "perHour")[0]
    return {label: [hours, hours * usual] if label == "Ships without a job" else [] for label in table("| On the list | Costs you |")}


@drawn("| What | From | To |")
def three_moves():
    named = {"cr": lambda amount: f"{Fraction(amount) / 100:,.2f} cr", "item:plate": lambda amount: f"{amount} plates"}
    found = {named[move["unit"]](int(move["amount"])): [move[side]["account"] for side in ("from", "to")] for move in WEEKS[1].entry("sale-1-2-paid")["moves"]}
    return {next(label for label in table("| What | From | To |") if label.startswith(amount)): accounts for amount, accounts in found.items()}


def worth(**sold):
    policy = json.loads(json.dumps(POLICIES[1]))
    for quote in policy["quotes"]:
        if quote["side"] == "sold" and quote["item"] in sold:
            quote["price"] = str(cr(sold[quote["item"]]))
    return json.loads(PROGRAM.run("value", WEEK, PROGRAM.save("policy.json", json.dumps(policy)), "hauler=750"))


@drawn("| Week 1, each | Ore at Foundry |")
def three_words():
    found = {(row["item"], row["place"]): row for row in worth()["prices"]}
    goods = [("ore", "foundry"), ("plate", "foundry"), ("plate", "aurora")]
    return {f"`{word}`": [Fraction(found[good][word]["amount"]) / 100 for good in goods] for word in ("gets", "brings", "full")}


@drawn("| 100 plates | Week 1 |")
def crafted():
    both = [worth()["crafts"][0], worth(ore=3)["crafts"][0]]
    each = lambda name, sign=1: [sign * amount for row in both for amount in money(row, name)]
    return {"The plates bring, at 5.60": each("brings"), "Their 200 ore would have brought": [-amount for row in both for amount in money(row["parts"][0], "brings")],
            "Fee of the smelter": each("fees", -1), "Crafting adds": each("adds")}


@told("`saves` answers another question")
def make_or_buy(units, bought, made):
    row = worth()["crafts"][0]
    same([int(row["units"]), *money(row, "saves", "cost")], [units, bought - made, made])


@told("For these plates")
def next_hundred(takes, before):
    opening, on_shelf = worth()["openings"][0], next(row for row in worth()["prices"] if (row["item"], row["place"]) == ("plate", "aurora"))
    same([money(opening, "first")[0] / int(opening["units"]), *money(on_shelf["gets"], "amount")], [takes, before])


@told('  V["Vega"]')
def arrows(sold, *paid):
    uses = [("fuel", "sell-plates"), ("fuel", "bring-ore"), (None, "smelt"), ("hauler", None)]
    same([went("in", "plate", "sell-plates"), *(went("out", *use) for use in uses)], [sold, *paid])


def station(price):
    quotes = [{"item": "water", "place": "aurora", "side": "ask", "price": str(cr(price)), "depth": "100", "atMs": str(14 * DAY)}]
    story = Faction(days=14, turnMs=str(7 * DAY), quotes=quotes).tell("water", 0, "open", at={"place": "aurora"}, goods=[good("water", 8, 80)])
    for week in range(2):
        story.tell(f"used-{week}", 7 * week + 3, "use", at={"place": "aurora"}, goods=[good("water", 4)], into=[{"as": "supplies"}])
        story.tell(f"guests-{week}", 7 * week + 4, "earn", at={"place": "aurora", "party": "vega"}, services=[{"as": "docking"}], by=[cash(52)])
    return story


@drawn("| Water now takes | Left over |")
def dearer_water():
    out = {}
    for label in table("| Water now takes | Left over |"):
        turn = station(*numbers(label)).report("wheel")["turns"][-1]
        out[label] = [*money(turn, "left"), *([turn["verdict"]] if turn["verdict"] == "runs down" else [12])]
    return out


@drawn("| cr | Week 1 | Week 2 |")
def four_turns():
    turns = WHEELS[4]["turns"]
    each = lambda *names, sign=1: [sign * amount for turn in turns for part in [turn[names[0]] if len(names) > 1 else turn] if part for amount in money(part, names[-1])]
    crews = [len({move["to"]["lot"] for entry in WEEKS[week].entries for move in entry["moves"] if move["to"]["account"] == "time:work" and entry["at"]["purpose"] == job})
             for week in WEEKS for job in ("bring-ore", "sell-plates")]
    return {"Haulers that mine, that carry": crews, "Received": each("received", "amount"), "Fuel, smelter, bought ore": each("paid", "amount", sign=-1), "Left over": each("left"),
            "Put into a hauler": each("putIn", "amount"), "Kept": each("kept", "amount"), "More than the turn before": each("more", "amount"),
            "of it more ship hours, at the old pace": each("more", "hours"), "of it better or worse use": each("more", "use"),
            "What holds it back": [WHEELS[week]["turns"][-1]["holdsBack"]["by"] for week in WEEKS], "Verdict": [turn["verdict"] for turn in turns]}


@told("The first new hauler paid for itself")
def paybacks(*shown):
    more = [turn["more"] and money(turn["more"], "amount")[0] for turn in WHEELS[4]["turns"]]
    lot = [money(row, "amount")[0] for turn in WHEELS[4]["turns"] for row in turn["putIn"]["rows"]]
    back = [Fraction(turn["payback"]) / 10_000 for turn in WHEELS[4]["turns"] if turn["payback"]]
    same([lot[0], more[1], back[0], lot[1], more[2], back[1]], [*shown])


@told("Lantern saves for a second smelter")
def target(price, purse, reserve, saved, week):
    kept = cr(reserve) + sum(WEEKS[at].moved("asset:cash") for at in range(1, int(week) + 1))
    same([*money(WHEELS[week]["target"], "saved", "price"), Fraction(kept, 100)], [saved, price, purse])
    same(int(POLICIES[week]["reserve"]), cr(reserve))


@told("**508 · For each good you make and use yourself")
def loops(rule, whole, *shown):
    ore = {week: next(row for row in WHEELS[week]["loops"] if row["item"] == "ore") for week in (1, 2, 3)}
    fuel = next(row for row in WHEELS[3]["turns"][-1]["paid"]["rows"] if row["item"] == "fuel")
    same([figure for week, row in ore.items() for figure in (int(row["made"]), int(row["used"]), Fraction(row["ratio"]) / 10_000, week)] + money(fuel, "amount"), [*shown])


@case(6)
def old_pile():
    story = Faction(days=21, turnMs=str(7 * DAY)).tell("pile", 0, "open", at={"place": "aurora"}, goods=[good("relic", 100, 100)])
    for week in range(3):
        story.tell(f"guests-{week}", 7 * week + 2, "earn", at={"place": "aurora", "party": "vega"}, services=[{"as": "docking"}], by=[cash(100)])
        story.sell(f"relics-{week}", 7 * week + 3, "relic", 10 * (week + 1), 100 * (week + 1))
    turns = story.report("wheel")["turns"]
    same([[int(turn["received"]["amount"]) for turn in turns], [turn["verdict"] for turn in turns[1:]]], [[20_000, 30_000, 40_000], ["stands", "stands"]])


@case(11)
def profit_and_less(water, cost, received, price, profit, left):
    report = station(price)
    same([int(report.report("close")["result"]["net"]), report.report("wheel")["turns"][-1]["left"], water * cost], [2 * cr(profit), str(cr(left)), received - profit])


@drawn("| One hauler, one week | cr |")
def alone():
    ship, work = "ship:hauler-2", {"purpose": "sell-plates", "actor": "pilot-2"}
    story = Faction(purposes=[purpose("sell-plates", "Sell plates", "earn")], reserve="0", turnMs=str(7 * DAY), ways=[], haircut="2000")
    story.tell("hauler", 0, "open", at={"place": "foundry"}, plant=[{"lot": ship, "item": "hauler", "amount": "70000"}]).buy("plates", 1, "plate", 100, 600, **work)
    load = [good("plate", 100)]
    trip(story, "trip-1", 1, 200, {"how": "landed", "goods": load, "to": {"place": "aurora"}}, work, goods=load, **{"from": {"place": "foundry"}, "with": ship})
    story.sell("sale", 2, "plate", 100, 1_200, **work).tell("hours", 2, "work", at=work, time=[{"as": "work", "amount": str(40 * HOUR), "lot": ship}])
    row = story.report("report")["jobs"]["rows"][0]
    spent = {line["what"]: money(line, "amount")[0] for line in row["spentOn"]}
    return {"100 plates sold to Vega": money(row, "received"), "Bought for 6.00 each": [-spent["plate"]], "Fuel": [-spent["fuel"]], "Earned": money(row, "result"), "Per ship hour, 40 hours": money(row, "perHour")}


@drawn("| Sell plates | Plan |")
def plan_and_actual():
    plan = [{"measure": "units:plate", "amount": "200"}, {"measure": "received", "amount": "240000"}]
    story = Faction(purposes=[{**purpose("sell-plates", "Sell plates", "earn"), "plan": plan}]).tell("plates", 0, "open", at={"place": "aurora"}, goods=[good("plate", 200, 1_000)])
    row = next(row for row in story.sell("sale", 2, "plate", 180, 2_070, purpose="sell-plates").report("report")["jobs"]["rows"] if row["id"] == "sell-plates")
    return {"Received, cr": money(row["plan"][1], "plan", "actual", "more", "quantity", "price")}


@drawn("| Lantern, one trip of 4 hours |")
def one_trip():
    trips = [job(name) for name in ("Sell plates", "Bring ore")]
    step = lambda row, *kinds: sum(money(step, "each")[0] for step in row["trip"]["steps"] if step["as"] in kinds) / 10
    return {"Worth there": [step(row, "received", "gave") for row in trips], "Would cost you here": [step(row, "took") for row in trips], "Fuel": [step(row, "spent") for row in trips],
            "The trip makes": [money(row["trip"], "each")[0] / 10 for row in trips], "Per hour": [money(row, "perHour")[0] for row in trips]}


class Examples(unittest.TestCase):
    def test_each_example_of_a_rule(self):
        shown = {rule: text for rule, text in examples().items() if numbers(text)}
        for rule, text in shown.items():
            with self.subTest(rule=rule, text=text):
                self.assertIn(rule, EXAMPLES)
                EXAMPLES[rule](*numbers(text))
        self.assertEqual(sorted(set(EXAMPLES) - set(shown)), [])

    def test_each_case_every_program_must_get_right(self):
        shown = {int(row[0]): [*numbers(row[1]), *numbers(row[2])] for row in rows("| | Given |")}
        for case, given in shown.items():
            with self.subTest(case=case):
                self.assertIn(case, CASES)
                CASES[case](*given)

    def test_every_number_of_an_example_counts(self):
        for rule, text in examples().items():
            given = numbers(text) if rule in EXAMPLES else []
            for at in [at for at, figure in enumerate(given) if figure not in FREE.get(rule, [])]:
                with self.subTest(rule=rule, number=given[at]), self.assertRaises((AssertionError, ValueError)):
                    EXAMPLES[rule](*given[:at], given[at] + 1, *given[at + 1:])

    def test_each_table(self):
        for title, run in TABLES.items():
            with self.subTest(table=title):
                self.assertEqual(table(title), run())

    def test_each_sentence_with_numbers_of_the_program(self):
        for start, run in SENTENCES.items():
            with self.subTest(sentence=start):
                run(*numbers(TEXT[TEXT.index(start):].split("\n\n")[0]))


if __name__ == "__main__":
    PROGRAM = Program(sys.argv.pop(1))
    POLICIES = {week: json.loads((PLATES / f"week-{week}.policy.json").read_text()) for week in range(1, 5)}
    WHOLE = Journal(PROGRAM.run("book", PLATES / "events.ndjson", PLATES / "week-4.policy.json"))
    WEEKS = {week: WHOLE.within(policy["period"]) for week, policy in POLICIES.items()}
    WEEK = PROGRAM.save("week-1.ndjson", PROGRAM.run("book", PLATES / "events.ndjson", PLATES / "week-1.policy.json"))
    CLOSED, REPORT = [json.loads(PROGRAM.run(command, WEEK, PLATES / "week-1.policy.json")) for command in ("close", "report")]
    BOOKS = PROGRAM.save("week-4.ndjson", PROGRAM.run("book", PLATES / "events.ndjson", PLATES / "week-4.policy.json"))
    WHEELS = {week: json.loads(PROGRAM.run("wheel", BOOKS, PLATES / f"week-{week}.policy.json")) for week in POLICIES}
    unittest.main()
