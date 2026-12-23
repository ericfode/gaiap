"""Our totals by the rules of the public counters, and the same beside public files, on random weeks whose truth is known."""

from datetime import UTC, datetime
import gzip
import hashlib
import json
from pathlib import Path
import random
import re
import subprocess
import sys
import tempfile
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
MINUTE, HOUR, DAY = 60_000, 3_600_000, 86_400_000
START = 1793577600000
READING = 15 * MINUTE
UNITS = {
    "credits_earned": "cr", "exchange_credits_earned": "cr", "items_crafted": "item", "missions_completed": "mission", "ore_mined": "item", "ships_lost": "ship",
    "trades_completed": "trade", "time_played": "s", "damage_dealt": "point", "distance_traveled": "distance", "jumps_completed": "jump", "pirates_destroyed": "ship",
    "ships_destroyed": "ship", "systems_explored": "system", "times_docked": "docking", "wormholes_traversed": "passage",
}
COUNTERS = list(UNITS)
EARNED, EXCHANGE, CRAFTED, MISSIONS, MINED, LOST, TRADES, TIME = COUNTERS[:8]
LEFT_OUT = ["undated", "faction-order", "on-account", "other-service", "refuelling", "resting-order", "by-a-facility", "asset-built", "taken-not-destroyed"]
PILOTS = ["pilot-1", "pilot-2", "pilot-3", "pilot-4"]


def till(where, amount, pilot, name):
    if where == "account":
        return {"as": "payable" if name.startswith("buy") else "receivable", "lot": f"bill-{name}", "amount": str(amount)}
    return {"as": "cash", "place": f"wallet:{pilot}" if where == "purse" else where, "amount": str(amount)}


def reason(where, else_=None):
    return {"purse": else_, "treasury": "faction-order", "account": "on-account"}[where]


class Week:
    def __init__(self, dice, changes=0.15):
        self.dice, self.changes, self.events, self.plants, self.facts = dice, changes, [], [], []

    def say(self, name, kind, ms, at, data, admitted=None, receipt=None, **more):
        self.events.append({"format": "gaiap-event/1", "entity": "lantern", "source": "books", "epoch": "s1", "id": name, "kind": kind,
                            "effectiveMs": str(ms), "observedMs": str(admitted or ms), "admittedMs": str(admitted or ms),
                            "revision": 1, "corrects": None, "evidence": [f"receipt-{receipt or name}"], "at": at, "data": data, **more})

    def tell(self, name, kind, ms, at, data, admitted, **more):
        for half in range(len(data)):
            last = more.get("corrects")
            self.say(name + "-paid" * half, kind, ms, at, data[half], admitted, name, **{**more, **({"corrects": last + "-paid" * half} if last else {})})

    def happen(self, what, name, pilot, ms, where="purse", size=None, booked=None, dated=True):
        size = size or self.dice.randint(1, 50)
        before, build = getattr(self, what)(f"{name}", pilot, where)
        for at, (kind, dims, data) in enumerate(before):
            self.say(f"{name}-first-{at}", kind, ms - MINUTE * (len(before) - at), {"place": "aurora", "actor": pilot, **dims}, data)
        kind, dims, data, facts = build(size)
        booked = booked or ms
        at = {"place": "aurora", "actor": pilot, "party": f"buyer-{name}", **dims}
        halves = data if isinstance(data, tuple) else (data,)
        self.tell(name, kind, ms, at, halves, booked)
        versions, revision, last = [(booked, facts)], 1, name
        while self.dice.random() < self.changes and what != "built":
            revision, booked = revision + 1, booked + self.dice.randint(1, DAY)
            void = self.dice.random() < 0.4
            kind, dims, data, facts = ("void", {}, {}, []) if void else build(self.dice.randint(1, 50))
            halves = ({},) * len(halves) if void else data if isinstance(data, tuple) else (data,)
            self.tell(f"{name}-{revision}", kind, ms, {} if void else at, halves, booked, revision=revision, corrects=last)
            versions.append((booked, facts))
            last = f"{name}-{revision}"
            if void:
                break
        self.facts.append({"entry": name, "pilot": pilot, "ms": ms, "dated": dated, "versions": versions})

    def sold(self, name, pilot, where, first=(), lot=None, resting=False):
        price = 100 * self.dice.randint(1, 90)

        def build(size):
            amount, why = size * price, reason(where)
            goods = [{"item": "plate", "units": str(size), "amount": str(amount)}]
            data = {"goods": goods, "by": [till(where, amount, pilot, name)], **({"from": {"lot": lot}} if lot else {})}
            return "sell", {"lot": lot} if lot else {}, data, [(EARNED, why, amount), (EXCHANGE, why, amount), (TRADES, "resting-order" if resting else why, 1)]
        return first, build

    def ask(self, name, pilot, where):
        lot = f"lot-{name}"
        begin = ("begin", {"lot": lot}, {"as": "ask", "goods": [{"item": "plate", "units": "50"}], "from": {"place": "aurora"}})
        return self.sold(name, pilot, where, [begin], lot, True)

    def bought(self, name, pilot, where, item="plate", first=(), lot=None, resting=False):
        price = 100 * self.dice.randint(1, 90)

        def build(size):
            by = {"as": "escrow", "lot": lot, "amount": str(size * price)} if lot else till(where, size * price, pilot, name)
            why = "resting-order" if resting else reason(where, "refuelling" if item == "fuel" else None)
            return "buy", {"lot": lot} if lot else {}, {"goods": [{"item": item, "units": str(size)}], "by": [by], "to": {"place": "aurora"}}, [(TRADES, why, 1)]
        return first, build

    def fuel(self, name, pilot, where):
        return self.bought(name, pilot, where, "fuel")

    def bid(self, name, pilot, where):
        lot = f"lot-{name}"
        begin = ("begin", {"lot": lot}, {"as": "bid", "cash": [{"place": f"wallet:{pilot}", "amount": "1000000"}]})
        return self.bought(name, pilot, where, "plate", [begin], lot, True)

    def served(self, name, pilot, where):
        word = self.dice.choice(["mission", "rescue", "fare", "salvage", "repair", "berth"])

        def build(size):
            own = word in ("mission", "rescue", "fare", "salvage")
            facts = [(EARNED, reason(where) if own else "other-service", 100 * size)] + [(MISSIONS, None, 1)] * (word in ("mission", "rescue"))
            return "earn", {}, {"services": [{"as": word, "amount": str(100 * size)}], "by": [till(where, 100 * size, pilot, name)]}, facts
        return [], build

    def mined(self, name, pilot, _):
        lot = f"lot-{name}"
        first = [("begin", {"lot": lot}, {"as": "run"})]
        return first, lambda size: ("yield", {"lot": lot}, {"goods": [{"item": "ore", "units": str(size)}], "to": {"place": "aurora"}, "final": True}, [(MINED, None, size)])

    def made(self, name, pilot, _, machine=None):
        lot = f"lot-{name}"
        begin = {"as": "job", "goods": [{"item": "ore", "units": "10"}], "from": {"place": "aurora"}, **({"with": machine} if machine else {})}
        first = [("begin", {"lot": lot}, begin), ("use", {"lot": lot}, {"goods": [{"item": "ore", "units": "10"}], "from": {"lot": lot}})]
        why = "by-a-facility" if machine else None
        return first, lambda size: ("yield", {"lot": lot}, {"goods": [{"item": "plate", "units": str(size)}], "to": {"place": "aurora"}, "final": True}, [(CRAFTED, why, size)])

    def smelted(self, name, pilot, where):
        self.plants.append((f"smelter-{name}", "smelter"))
        return self.made(name, pilot, where, f"smelter-{name}")

    def built(self, name, pilot, _):
        lot = f"lot-{name}"
        goods = [{"item": "plate", "units": "10"}]
        first = [("begin", {"lot": lot}, {"as": "build", "goods": goods, "from": {"place": "aurora"}}), ("use", {"lot": lot}, {"goods": goods, "from": {"lot": lot}})]
        plant = [{"lot": f"ship:{name}", "item": "hauler", "place": "aurora"}]
        return first, lambda _: ("yield", {"lot": lot}, {"plant": plant, "final": True}, [(CRAFTED, "asset-built", 1)])

    def wrecked(self, name, pilot, _):
        ship, kind = self.dice.choice([(f"ship:{name}", "scout"), (f"hauler-{name}", "hauler")])
        self.plants.append((ship, kind))
        fitted = ("move", {}, {"goods": [{"item": "plate", "units": "2"}], "from": {"place": "aurora"}, "to": {"lot": ship}})
        cause = self.dice.choice(["battle", "raid", "accident", "boarding", "seizure", "theft"])
        why = "taken-not-destroyed" if cause in ("boarding", "seizure", "theft") else None
        return [fitted], lambda _: ("lose", {}, {"cause": cause, "plant": [{"lot": ship}]}, [(LOST, why, 1)])

    def dealt(self, name, pilot, where):
        self.plants.append((f"ship:{name}", "hauler"))
        where = "purse" if where == "account" else where
        return [], lambda size: ("sell", {}, {"plant": [{"lot": f"ship:{name}", "amount": str(100 * size)}], "by": [till(where, 100 * size, pilot, name)]}, [(EARNED, reason(where), 100 * size)])

    def worked(self, name, pilot, _):
        def build(size):
            spent = 60_000 * size
            time = [{"as": "work", "amount": str(spent)}, {"as": "wait", "amount": str(spent)}, {"as": "offline", "amount": str(spent)}]
            return "work", {"party": None}, {"time": time}, [(TIME, None, 2 * spent)]
        return [], build

    def handed(self, name, pilot, _):
        other = self.dice.choice([own for own in PILOTS if own != pilot])
        price = 100 * self.dice.randint(1, 90)

        def build(size):
            goods = {"goods": [{"item": "plate", "units": str(size)}], "from": {"place": "aurora"}, "to": {"place": f"hold:{pilot}"}}
            paid = {"cash": [{"place": f"wallet:{pilot}", "amount": str(size * price)}], "to": {"place": f"wallet:{other}"}}
            return "move", {"party": None}, (goods, paid), [(EARNED, None, size * price, other), (EXCHANGE, None, size * price, other), (TRADES, None, 1)]
        return [], build

    def filled(self, name, pilot, _):
        lot, hold = f"lot-{name}", {"place": f"hold:{pilot}"}
        first = [("move", {}, {"goods": [{"item": "plate", "units": "50"}], "from": {"place": "aurora"}, "to": hold}),
                 ("begin", {"lot": lot}, {"as": "bid", "cash": [{"place": "treasury", "amount": "1000000"}]})]
        price = 100 * self.dice.randint(1, 90)

        def build(size):
            goods = {"goods": [{"item": "plate", "units": str(size)}], "from": hold, "to": {"place": "aurora"}}
            paid = {"cash": [{"lot": lot, "amount": str(size * price)}], "to": {"place": f"wallet:{pilot}"}}
            return "move", {"party": None}, (goods, paid), [(EARNED, None, size * price), (EXCHANGE, None, size * price), (TRADES, None, 1)]
        return first, build

    KINDS = ("sold", "ask", "bought", "fuel", "bid", "served", "mined", "made", "smelted", "built", "wrecked", "dealt", "worked", "handed", "filled")

    def fill(self, count, begin, end, kinds=KINDS, **more):
        for _ in range(count):
            name, where = f"{self.dice.choice('abc')}-{len(self.facts)}", self.dice.choice(["purse", "purse", "treasury", "account"])
            self.happen(self.dice.choice(kinds), name, self.dice.choice(PILOTS), self.dice.randint(begin, end), where, **more)

    def told(self, known=None):
        for fact in self.facts:
            heard = [facts for admitted, facts in fact["versions"] if known is None or admitted <= known]
            for counter, why, amount, *who in heard[-1] if heard else []:
                yield {**fact, "counter": counter, "why": why, "amount": amount, "pilot": (who or [fact["pilot"]])[0]}

    def public(self, read, counting=(), without=()):
        stats = {pilot: dict.fromkeys(COUNTERS, 1000) for pilot in PILOTS}
        for fact in self.told():
            if fact["entry"] in without or fact["why"] is not None and fact["why"] not in counting:
                continue
            passed = read(fact["pilot"]) - fact["ms"]
            if fact["counter"] == TIME:
                stats[fact["pilot"]][TIME] += max(0, min(fact["amount"], passed + fact["amount"])) // 1000
            elif passed >= 0:
                stats[fact["pilot"]][fact["counter"]] += fact["amount"] // (100 if UNITS[fact["counter"]] == "cr" else 1)
        return stats

    def files(self, folder, begin, end, known, limit=None):
        opening = {"balances": [{"as": "cash", "place": place, "amount": "100000000"} for place in ["treasury", *(f"wallet:{pilot}" for pilot in PILOTS)]],
                   "goods": [{"item": item, "units": "100000", "amount": "50000000", "place": "aurora"} for item in ("plate", "ore", "fuel")],
                   "plant": [{"lot": lot, "item": item, "amount": "2500", "place": "aurora"} for lot, item in [("hall", "hall"), *self.plants]]}
        whole = Week(self.dice)
        whole.say("start", "open", START - DAY, {}, opening)
        whole.events += sorted(self.events, key=lambda event: int(event["admittedMs"]))
        (folder / "events").write_text("".join(json.dumps(event) + "\n" for event in whole.events))
        places = ["aurora", "treasury", *(f"{kind}:{pilot}" for kind in ("wallet", "hold") for pilot in PILOTS)]
        way = {"id": "fetch", "gives": {"item": "ore", "place": "aurora", "units": "1"}, "needs": [], "fees": "0", "ship": "hauler", "hoursMs": "1"}
        policy = {"format": "gaiap-policy/1", "entity": "lantern", "period": {"fromMs": str(begin), "toMs": str(end), "knownByMs": str(known)}, "prior": None, "materiality": "0",
                  "purposes": [], "places": [{"id": place, "parent": None, "kind": "station"} for place in places], "uses": [], "quotes": [], "ways": [way],
                  "parties": [{"id": pilot, "kind": "member"} for pilot in PILOTS],
                  **({"limits": {"unexplained": str(limit), "reason": "invented"}} if limit is not None else {})}
        (folder / "policy").write_text(json.dumps(policy))
        journal = run("book", folder / "events", folder / "policy")
        assert journal.returncode == 0, journal.stderr
        rows, undated = [json.loads(line) for line in journal.stdout.splitlines()], {fact["entry"] + half for fact in self.facts if not fact["dated"] for half in ("", "-paid")}
        for entry in rows:
            if entry["id"] in undated or entry["corrects"] in undated:
                undated.add(entry["id"])
                entry["effectiveMs"] = None
        (folder / "journal").write_text("".join(json.dumps(entry) + "\n" for entry in rows))
        return folder / "journal", folder / "policy"


def clock(ms):
    return datetime.fromtimestamp(ms // 1000, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def row(pilot, stats, created=START - 30 * DAY, tag="LANT"):
    return {"username": pilot, "created_at": clock(created), "stats": stats, **({"faction": {"tag": tag, "name": tag, "role": "member"}} if tag else {})}


def save(folder, built, pilots, packed=None, **changes):
    packed = gzip.compress("".join(json.dumps(row) + "\n" for row in pilots).encode(), mtime=0) if packed is None else packed
    told = {"name": "players", "rows": len(pilots), "bytes": len(packed), "sha256": hashlib.sha256(packed).hexdigest(), **changes}
    folder.mkdir(exist_ok=True)
    (folder / "players.ndjson.gz").write_bytes(packed)
    (folder / "manifest.json").write_text(json.dumps({"version": "v1", "built_at": clock(built), "files": [{"name": "factions"}, told]}))
    return folder


def run(*words):
    return subprocess.run([PROGRAM, *words], text=True, capture_output=True)


class Case(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def page(self, *words):
        out = run("verify", *words)
        self.assertEqual((out.returncode, out.stderr), (0, ""))
        return out.stdout if "--brief" in words else json.loads(out.stdout)

    def refused(self, *words):
        out = run("verify", *words)
        self.assertEqual((out.returncode, out.stdout), (1, ""))
        return out.stderr


class Ours(Case):
    def test_random_weeks_equal_what_happened(self):
        for seed in range(40):
            with self.subTest(seed=seed):
                week, begin, end = Week(random.Random(seed)), START, START + 5 * DAY
                known = end + week.dice.randint(0, 2 * DAY)
                week.fill(40, START - DAY // 2, end + DAY)
                week.fill(3, START, end, ("sold", "bought", "fuel", "served", "wrecked", "dealt", "worked", "handed"), dated=False)
                for at, ms in enumerate([begin, begin + 1, end, end + 1]):
                    week.happen(week.dice.choice(week.KINDS), f"bound-{at}", "pilot-1", ms)
                for at in range(3):
                    week.happen("sold", f"late-{at}", "pilot-2", end - HOUR, booked=known + at)
                self.assertEqual(self.page(*week.files(self.folder, begin, end, known)), self.expected(week, begin, end, known))

    def expected(self, week, begin, end, known):
        sums, kept = {}, set(COUNTERS[:7])
        for fact in week.told(known):
            kept.add(fact["counter"])
            why = fact["why"] if fact["dated"] else "undated"
            if begin < fact["ms"] <= end or not fact["dated"]:
                sums[fact["counter"], why] = sums.get((fact["counter"], why), 0) + fact["amount"]
        amount = lambda counter, why: sums.get((counter, why), 0) // (1000 if counter == TIME else 1)
        return [{"counter": counter, "unit": UNITS[counter], "amount": str(amount(counter, None)),
                 "leftOut": [{"why": why, "amount": str(amount(counter, why))} for why in LEFT_OUT if amount(counter, why)]} for counter in COUNTERS if counter in kept]


class Beside(Case):
    def test_random_weeks_beside_public_files(self):
        met = set()
        for seed in range(60):
            with self.subTest(seed=seed):
                week = Week(random.Random(seed))
                dice = week.dice
                before, after = START + dice.randrange(0, DAY, 1000), START + 5 * DAY + dice.randrange(0, 2 * DAY, 1000)
                week.fill(40, START, START + 6 * DAY)
                for built in (before, after):
                    week.fill(dice.choice([0, 0, 2]), built - 2 * READING, built + 2 * READING)
                limit = dice.choice([0, 100, 500, None])
                books = week.files(self.folder, START, START + DAY, START + DAY, limit)
                old, new = ({pilot: built + dice.randint(-READING, READING) for pilot in PILOTS} for built in (before, after))
                stats = [week.public(old.get), week.public(new.get)]
                planted = dice.random() < 0.5 and (dice.choice(PILOTS), dice.choice(COUNTERS[:8]), dice.choice([1, 5, 50, 500]))
                if planted:
                    stats[1][planted[0]][planted[1]] += planted[2]
                folders = [save(self.folder / name, built, [row(pilot, stats[at][pilot]) for pilot in PILOTS]) for at, (name, built) in enumerate([("old", before), ("new", after)])]
                page = self.page(*books, *folders)
                self.assertEqual((page["pilots"], page["apart"], page["strangers"]), ("4", [], []))
                heard = max(int(event["admittedMs"]) for event in week.events)
                for line in page["rows"]:
                    known = {key: line[key] for key in ("ours", "theirs", "difference", "share", "verdict")}
                    self.assertEqual(known, self.expected(week, line["counter"], before, after, stats, 100 if limit is None else limit, heard))
                    met.add((line["verdict"], line["reason"]))
                    if not planted:
                        self.assertNotEqual(line["verdict"], "differs")
        self.assertLessEqual({("agrees", None), ("cannot say", "at-the-edges"), ("cannot say", "books-too-short"), ("differs", "one-pilot")}, met)

    def expected(self, week, counter, before, after, stats, limit, heard):
        def held(test):
            facts = [fact for fact in week.told() if (fact["counter"], fact["why"], fact["dated"]) == (counter, None, True)]
            return sum(fact["amount"] for fact in facts if test(fact["ms"] - (fact["amount"] if counter == TIME else 0), fact["ms"])) // (1000 if counter == TIME else 1)
        theirs = sum(stats[1][pilot][counter] - stats[0][pilot][counter] for pilot in PILOTS) * (100 if UNITS[counter] == "cr" else 1)
        ours = held(lambda begun, ended: before < ended <= after)
        least = held(lambda begun, ended: begun > before + READING and ended <= after - READING)
        most = held(lambda begun, ended: ended > before - READING and begun <= after + READING)
        gap, larger = abs(ours - theirs), max(ours, theirs, 1)
        far = least > theirs or most < theirs and heard >= after + READING
        verdict = "agrees" if gap * 10000 <= limit * larger else "differs" if far else "cannot say"
        return {"ours": str(ours), "theirs": str(theirs), "difference": str(ours - theirs), "share": str(-(-gap * 10000 // larger)), "verdict": verdict}


class Reasons(Case):
    BEFORE, AFTER = START + DAY, START + 5 * DAY
    WORDS = {"undated": ("sold", "purse"), "faction-order": ("sold", "treasury"), "on-account": ("sold", "account"), "other-service": ("served", "purse"), "refuelling": ("fuel", "purse"),
             "resting-order": ("ask", "purse"), "by-a-facility": ("smelted", "purse"), "asset-built": ("built", "purse"), "taken-not-destroyed": ("wrecked", "purse")}

    def week(self, seed=0, kinds=("sold", "bought", "made", "handed")):
        week = Week(random.Random(seed), changes=0)
        for at, kind in enumerate(kinds):
            week.happen(kind, f"usual-{at}", PILOTS[at % 4], START + 2 * DAY + at * HOUR, size=10)
        week.happen("mined", "last", "pilot-1", START + 6 * DAY)
        return week

    def rows(self, week, change=lambda old, new: None, after=AFTER, **public):
        stats = [week.public(lambda _, built=built: built, **public) for built in (self.BEFORE, after)]
        change(*stats)
        folders = [save(self.folder / str(built), built, [row(*pilot) for pilot in own.items()]) for built, own in zip((self.BEFORE, after), stats)]
        books = week.files(self.folder, START, START + DAY, START + DAY)
        self.assertNotIn(": .", self.page(*books, *folders, "--brief"))
        return {line["counter"]: line for line in self.page(*books, *folders)["rows"]}

    def says(self, line, verdict, reason, look=None):
        self.assertEqual((line["verdict"], line["reason"]), (verdict, reason))
        if look is not None:
            self.assertEqual({place["pilot"]: place["entries"] for place in line["look"]}, look)

    def test_a_kind_that_the_rules_leave_out_is_named(self):
        for word, (kind, where) in self.WORDS.items():
            with self.subTest(word):
                weeks = (self.week(seed) for seed in range(99))
                for week in weeks:
                    week.happen(kind, "odd", "pilot-2", START + 3 * DAY, where, 40, dated=word != "undated")
                    odd = [fact["counter"] for fact in week.told() if fact["entry"] == "odd" and (word == "undated" or fact["why"] == word)]
                    if odd:
                        break
                rows = self.rows(week, counting=(word,))
                self.assertEqual({counter for counter, line in rows.items() if line["verdict"] == "differs"}, set(odd))
                for counter in odd:
                    same = counter == EARNED and EXCHANGE in odd
                    self.says(rows[counter], "differs", "in-the-exchange" if same else word, {} if same else {"pilot-2": ["odd"]})

    def test_a_deal_that_stands_twice(self):
        week = self.week()
        week.happen("sold", "twice", "pilot-3", START + 3 * DAY, size=7)
        self.says(self.rows(week, without=("twice",))[EXCHANGE], "differs", "one-entry", {"pilot-3": ["twice"]})

    def test_one_pilot_or_many(self):
        week = self.week()
        for at in range(3):
            week.happen("sold", f"odd-{at}", "pilot-4", START + 3 * DAY, size=7 + at)
        self.assertEqual(self.rows(week, without=("odd-0", "odd-1"))[EXCHANGE]["reason"], "one-pilot")
        week = self.week()
        for pilot in PILOTS:
            week.happen("made", f"odd-{pilot}", pilot, START + 3 * DAY, size=7)
        odd = {pilot: [f"odd-{pilot}"] for pilot in PILOTS}
        self.says(self.rows(week, without=[f"odd-{pilot}" for pilot in PILOTS])[CRAFTED], "differs", "many-pilots", {**{pilot: odd[pilot] for pilot in ("pilot-1", "pilot-2")}, "pilot-3": ["usual-2", "odd-pilot-3"]})

    def test_nothing_booked(self):
        self.says(self.rows(self.week(), lambda _, new: new["pilot-2"].update(ore_mined=1500))[MINED], "differs", "nothing-booked", {"pilot-2": []})

    def test_the_minutes_around_a_reading(self):
        for ms, verdict, reason in ((self.BEFORE + 5 * MINUTE, "cannot say", "at-the-edges"), (self.BEFORE + 16 * MINUTE, "differs", "one-entry")):
            week = self.week()
            week.happen("sold", "early", "pilot-3", ms, size=40)
            self.says(self.rows(week, without=("early",))[EXCHANGE], verdict, reason, {"pilot-3": ["early"]})

    def test_a_shift_that_reaches_over_a_reading(self):
        for hours, verdict, reason in ((3, "cannot say", "at-the-edges"), (1, "differs", "one-entry")):
            week = self.week()
            week.happen("worked", "shift", "pilot-3", self.BEFORE + 2 * HOUR, size=hours * 30)
            self.says(self.rows(week, without=("shift",))[TIME], verdict, reason, {"pilot-3": ["shift"]})

    def test_books_that_end_too_soon(self):
        self.says(self.rows(self.week(), lambda _, new: new["pilot-2"].update(ore_mined=1500), START + 7 * DAY)[MINED], "cannot say", "books-too-short", {"pilot-2": []})

    def test_counters_that_fall_or_are_missing(self):
        for change, reason in ((lambda _, new: new["pilot-2"].update(ore_mined=999), "counter-fell"), (lambda _, new: new["pilot-2"].pop(MINED), "not-in-the-files"),
                               (lambda _, new: new["pilot-2"].update(ore_mined=None), "not-in-the-files")):
            line = self.rows(self.week(), change)[MINED]
            self.assertEqual((line["theirs"], line["difference"], line["share"]), (None, None, None))
            self.says(line, "cannot say", reason, {})


class Pilots(Case):
    def test_who_is_compared(self):
        week = Week(random.Random(1), changes=0)
        for at, pilot in enumerate(PILOTS):
            week.happen("sold", f"sale-{at}", pilot, START + 3 * DAY, size=10)
        stats = dict.fromkeys(COUNTERS, 1000)
        usual, books = {pilot: row(pilot, stats) for pilot in PILOTS}, week.files(self.folder, START, START + DAY, START + DAY)
        born = START + 2 * DAY
        cases = (
            ("joined", {"pilot-4": row("pilot-4", stats, tag="ELSE")}, {}), ("left", {}, {"pilot-4": row("pilot-4", stats, tag=None)}),
            ("new-name", {"pilot-4": None}, {}), ("another-pilot", {}, {"pilot-4": row("pilot-4", stats, created=born)}), ("not-in-the-files", {}, {"pilot-4": None}),
            (None, {"pilot-4": None}, {"pilot-4": row("pilot-4", stats, created=born)}),
        )
        for why, *changes in cases:
            with self.subTest(why):
                folders = [save(self.folder / str(at), START + (1 + 4 * at) * DAY, [own for own in {**usual, **changed}.values() if own]) for at, changed in enumerate(changes)]
                page = self.page(*books, *folders)
                sales = [fact["amount"] for fact in week.told() if fact["counter"] == EXCHANGE]
                self.assertEqual(page["apart"], [{"pilot": "pilot-4", "why": why}] if why else [])
                self.assertEqual((page["pilots"], page["rows"][1]["ours"], page["rows"][1]["theirs"]), ("3" if why else "4", str(sum(sales[:3 if why else 4])), "0" if why else "100000"))
        folders = [save(self.folder / str(at), START + (1 + 4 * at) * DAY, [*usual.values(), row("Zoë 7", stats), row("vega", stats, tag="ELSE")]) for at in (0, 1)]
        self.assertEqual(self.page(*books, *folders)["strangers"], ["Zo.C3.AB.207"])

    def test_books_that_name_no_pilot(self):
        week = Week(random.Random(1), changes=0)
        for at, kind in enumerate(("sold", "bought", "made", "mined", "dealt", "worked", "wrecked")):
            week.happen(kind, kind, PILOTS[at % 4], START + 3 * DAY, size=10)
        journal, policy = week.files(self.folder, START, START + DAY, START + DAY)
        folders = [save(self.folder / str(built), built, [row(*pilot) for pilot in week.public(lambda _, built=built: built).items()]) for built in (START + DAY, START + 5 * DAY)]
        usual = self.page(journal, policy, *folders)
        journal.write_text(re.sub(r'"pilot-[1-4]"', "null", re.sub(r"wallet:pilot-[1-4]", "wallets", journal.read_text())))
        self.assertEqual((self.page(journal, policy, *folders), {line["verdict"] for line in usual["rows"]}), (usual, {"agrees"}))
        policy.write_text(json.dumps({**json.loads(policy.read_text()), "parties": []}))
        self.assertIn("The books name no pilot, and the policy lists no member", self.refused(journal, policy, *folders))


class PublicFiles(Case):
    def setUp(self):
        super().setUp()
        week = Week(random.Random(1), changes=0)
        week.happen("mined", "ore", "pilot-1", START + 2 * DAY, size=10)
        self.books = week.files(self.folder, START, START + DAY, START + DAY)
        self.rows = [row(pilot, dict.fromkeys(COUNTERS, 1000)) for pilot in PILOTS]
        self.before, self.built = save(self.folder / "before", START + DAY, self.rows), START + 5 * DAY

    def test_spoiled_files_are_refused_by_name(self):
        wrong = lambda **change: [{**self.rows[0], **change}, *self.rows[1:]]
        stats = lambda value: wrong(stats={**self.rows[0]["stats"], MINED: value})
        packed = gzip.compress(b"x" * 1000, mtime=0)
        cases = (
            (self.rows, {"sha256": "0" * 64}, "another SHA-256"), (self.rows, {"rows": 3}, "another number of rows"), (self.rows, {"name": "pilots"}, "does not list it"),
            ([*self.rows, self.rows[0]], {}, "Line 5: A name stands twice"), (stats(-1), {}, "Line 1: "), (stats(1.5), {}, "Line 1: "), (stats("1"), {}, "Line 1: "),
            (wrong(created_at="2026-02-30T00:00:00Z"), {}, "2026-02-30T00:00:00Z is no time"), (wrong(created_at="yesterday"), {}, "yesterday is no time"), (wrong(username=7), {}, "Line 1: "),
            (self.rows, {"packed": b"plain"}, "gzip"), (self.rows, {"packed": packed[:-9]}, ""), (self.rows, {"packed": packed + b"more"}, ""),
            (self.rows, {"packed": packed[:-5] + bytes([packed[-5] ^ 1]) + packed[-4:]}, ""), (self.rows, {"packed": gzip.compress(b"\xff\xfe")}, "Not a text file"), (self.rows, {"packed": packed}, "Line 1: "),
        )
        for at, (rows, changes, says) in enumerate(cases):
            with self.subTest(at=at, says=says):
                after = save(self.folder / "after", self.built, rows, **changes)
                error = self.refused(*self.books, self.before, after)
                self.assertIn(f"{after / 'players.ndjson.gz'}: ", error)
                self.assertIn(says, error)

    def test_folders_that_do_not_fit_are_refused(self):
        after = save(self.folder / "after", self.built, self.rows)
        self.assertIn("later than the first", self.refused(*self.books, after, self.before))
        near = save(self.folder / "near", START + DAY + 30 * MINUTE, self.rows)
        self.assertIn("at least half an hour later", self.refused(*self.books, self.before, near))
        others = save(self.folder / "others", self.built, [row("vega", self.rows[0]["stats"])])
        self.assertIn("None of our 4 pilots", self.refused(*self.books, self.before, others))
        for name, old, new in (("version", "v1", "v2"), ("time", clock(self.built), "2026-13-01T00:00:00Z"), ("files", '"files"', '"file"')):
            with self.subTest(name):
                other = save(self.folder / name, self.built, self.rows)
                (other / "manifest.json").write_text((other / "manifest.json").read_text().replace(old, new))
                self.assertIn(f"{other}", self.refused(*self.books, self.before, other))
        (after / "players.ndjson.gz").unlink()
        self.assertIn("Cannot be read", self.refused(*self.books, self.before, after))
        (after / "manifest.json").unlink()
        self.assertIn(f"Cannot read {after / 'manifest.json'}", self.refused(*self.books, self.before, after))
        policy = json.loads(self.books[1].read_text())
        (self.folder / "other").write_text(json.dumps({**policy, "entity": "vega"}))
        self.assertIn("The journal is about lantern and the policy about vega", self.refused(self.books[0], self.folder / "other", self.before, near))
        for words in ((), (*self.books, self.before), (*self.books, "--brief"), (*self.books, self.before, near, "--long"), (*self.books, self.before, near, near)):
            self.assertIn("Use one of", self.refused(*words))

    def test_a_date_means_the_same_moment_in_every_year(self):
        for day in ((2026, 12, 31), (2027, 2, 28), (2028, 2, 28), (2028, 2, 29), (2028, 12, 31), (2100, 2, 28), (2400, 2, 29)):
            with self.subTest(day):
                week, before = Week(random.Random(1), changes=0), int(datetime(*day, 13, 14, 15, tzinfo=UTC).timestamp()) * 1000
                after = before + DAY
                for size, ms in ((1, before), (2, before + 1), (4, after), (8, after + 1)):
                    week.happen("mined", f"ore-{size}", "pilot-1", ms, size=size)
                folders = [save(self.folder / str(built), built, self.rows) for built in (before, after)]
                self.assertEqual(self.page(*week.files(self.folder, START, START + DAY, START + DAY), *folders)["rows"][4]["ours"], "6")

    def test_every_way_to_pack_a_file_is_read(self):
        dice = random.Random(2)
        extra = [row(f"stranger-{at}", {name: dice.randrange(10 ** dice.randint(1, 9)) for name in COUNTERS}, tag=None) for at in range(3000)]
        rows = [*self.rows, *extra]
        plain = "".join(json.dumps(row) + "\n" for row in rows).encode()
        head = b"\x1f\x8b\x08\x1e" + bytes(6) + b"\x03\x00abc" + b"players\0" + b"a note\0"
        tail = zlib.crc32(plain).to_bytes(4, "little") + len(plain).to_bytes(4, "little")
        pack = lambda level, strategy: (lambda own: own.compress(plain) + own.flush())(zlib.compressobj(level, zlib.DEFLATED, -15, 9, strategy))
        ways = {f"level {level}": gzip.compress(plain, level, mtime=1) for level in (0, 1, 6, 9)}
        ways.update({f"strategy {way}": b"\x1f\x8b\x08" + bytes(7) + pack(9, way) + tail for way in (zlib.Z_FIXED, zlib.Z_RLE, zlib.Z_HUFFMAN_ONLY)})
        ways["parts"] = b"".join(gzip.compress(plain[at:at + 200_000], mtime=0) for at in range(0, len(plain), 200_000))
        ways["every field"] = head + (zlib.crc32(head) & 0xFFFF).to_bytes(2, "little") + pack(6, zlib.Z_DEFAULT_STRATEGY) + tail
        pages = {name: self.page(*self.books, self.before, save(self.folder / "after", self.built, rows, packed)) for name, packed in ways.items()}
        for page in pages.values():
            page["after"].pop("sha256")
        self.assertEqual(pages["level 6"]["rows"][4]["difference"], "10")
        for name, page in pages.items():
            self.assertEqual(page, pages["level 6"], name)

    def test_a_damaged_file_is_refused(self):
        plain, dice = "".join(json.dumps(row) + "\n" for row in self.rows).encode(), random.Random(3)
        packed = gzip.compress(plain, mtime=0)
        noted = b"\x1f\x8b\x08\x12" + bytes(6) + b"a note\0"
        noted += (zlib.crc32(noted) & 0xFFFF).to_bytes(2, "little") + packed[10:]
        flips = [packed[:at // 8] + bytes([packed[at // 8] ^ 1 << at % 8]) + packed[at // 8 + 1:] for at in dice.sample(range(8 * len(packed)), 150)]
        cuts = [packed[:size] for size in range(0, len(packed), 9)]
        said = {}
        for spoiled in [packed, noted, *flips, *cuts, noted.replace(b"a note", b"a joke"), packed[:3] + b"\x20" + packed[4:], packed[:2] + b"\x07" + packed[3:]]:
            try:
                whole = spoiled[3:4] < b"\x20" and b"a joke" not in spoiled and gzip.decompress(spoiled) == plain
            except (EOFError, OSError, zlib.error):
                whole = False
            after = save(self.folder / "after", self.built, self.rows, spoiled)
            said.setdefault(whole, []).append(self.page(*self.books, self.before, after)["rows"] if whole else f"{after}/players.ndjson.gz: " in self.refused(*self.books, self.before, after))
        self.assertGreater(len(said[True]), 2)
        self.assertEqual((said[True], said[False]), (said[True][:1] * len(said[True]), [True] * len(said[False])))


class Worked(Case):
    def test_the_four_weeks_of_plates(self):
        folder = ROOT / "examples" / "plates"
        for week, (sold, plates, ore, deals, hours) in {1: (1200, 100, 200, 3, 80), 2: (2400, 200, 200, 6, 120), 3: (2400, 200, 400, 6, 160), 4: (2400, 200, 400, 6, 160)}.items():
            policy = folder / f"week-{week}.policy.json"
            (self.folder / "journal").write_text(run("book", folder / "events.ndjson", policy).stdout)
            found = {line["counter"]: (int(line["amount"]), {row["why"]: int(row["amount"]) for row in line["leftOut"]}) for line in self.page(self.folder / "journal", policy)}
            self.assertEqual(found, {
                EARNED: (0, {"faction-order": 100 * sold}), EXCHANGE: (0, {"faction-order": 100 * sold}), CRAFTED: (0, {"by-a-facility": plates}), MISSIONS: (0, {}),
                MINED: (ore, {}), LOST: (0, {}), TRADES: (0, {"faction-order": deals}), TIME: (3600 * hours, {})})

    def test_the_guide_shows_what_the_program_prints(self):
        lantern, public, guide = ROOT / "examples" / "lantern", ROOT / "examples" / "public", ROOT / "docs" / "public-data.md"
        (self.folder / "journal").write_text(run("book", lantern / "events.ndjson", lantern / "policy.json").stdout)
        page = self.page(self.folder / "journal", lantern / "policy.json", public / "2026-12-02-041300", public / "2026-12-10-041300", "--brief")
        start, shown, end = re.split(r"(?<=```text\n)(.*?)(?=```)", guide.read_text(), maxsplit=1, flags=re.S)
        if WRITE:
            guide.write_text(start + page + end)
        else:
            self.assertEqual(shown, page, "If the example has changed: toolchain/tc check --only attest --with --write")

    def test_the_invented_files_come_from_their_script(self):
        folder = ROOT / "examples" / "public"
        subprocess.run([sys.executable, folder / "build.py", self.folder], check=True)
        for path in folder.glob("2026-*"):
            packed = [gzip.decompress((where / "players.ndjson.gz").read_bytes()) for where in (path, self.folder / path.name)]
            self.assertEqual(*packed)

    def test_the_guide_explains_every_word(self):
        guide = (ROOT / "docs" / "public-data.md").read_text()
        sources = "".join((ROOT / "crates" / "attest" / "src" / f"{name}.rt").read_text() for name in ("facts", "verify"))
        words = set(re.findall(r'"([a-z]+(?:-[a-z]+)+)"', sources)) - {"given-up"} | {"joined", "left", "undated", "refuelling", "agrees", "differs", "cannot say", *COUNTERS}
        self.assertEqual({word for word in words if f"`{word}`" not in guide}, set())


if __name__ == "__main__":
    PROGRAM = Path(sys.argv.pop(1)).resolve()
    WRITE = "--write" in sys.argv and not sys.argv.remove("--write")
    unittest.main()
