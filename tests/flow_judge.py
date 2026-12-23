"""Work out a second time what gaiap flows says beside its amounts: facts of trips, ships and shelves, the verdict of every job, and every finding."""

from collections import Counter, defaultdict

from flow_twin import DUST, WORK, Twin, apart, asset_of, asset_told, behind, code, element, ending, flat, good, key, kind, kind_of, line, moves, names, rounding, serves, spot, tables, tail, turned, where

DAY, REST = 86_400_000, ("idle", "offline")
HELD = {"asset:restricted": "aside", "memo:claimed": "noted", "memo:due": "due", "asset:receivable": "owed", "asset:advance": "owed", "asset:lent": "owed"}
FREE = ("claims", "debts", "unexplained", "distributed", "contributed", "kept", "opening")
NAMES = {"went": ("unit", "from", "to", "what", "job"), "handed": ("from", "to", "item", "place"), "lots": ("id",), "hours": ("job", "ship", "state"), "stock": ("item", "place", "lot"), "assets": ("id", "kind", "place"), "origins": ("key",),
    "ends": ("unit", "end", "name", "what", "item", "job", "place", "lot"), "received": ("name", "what", "place"), "costs": ("name", "what", "place"), "lost": ("name", "what", "place"), "got": ("how", "item"), "sold": ("item",),
    "reached": ("metric",), "took": ("how", "from", "item", "place"), "gave": ("item", "place")}


def leaders(rows, least):
    return {name for name, amount in rows.items() if amount >= max(rows.values()) - least} or {None}


def listed(rows):
    out = Counter()
    for rank, size in rows:
        out[rank] += size
    return {rank: 1 + size - min(0, *out.values()) for rank, size in out.items()}


class Judge:
    def __init__(self, page, twin):
        self.page, self.twin, self.least, self.out, self.now = page, twin, rounding(twin), tables(twin), twin.period["toMs"]
        self.idle = int((twin.policy.get("limits") or {}).get("idleMs") or 7 * DAY)
        self.rest = min(self.idle, self.now - twin.period["fromMs"])
        self.routes, self.found, self.vague, called = defaultdict(list), [], set(), defaultdict(list)
        for entry in twin.entries:
            for cell in [cell for move in entry.moves for cell in (move.near, move.far)]:
                if cell.lot and good(cell) and (code(cell) == "held:service" or spot(cell) == "plant"):
                    called[cell.lot].append(good(cell))
        here = {(pot.lot, pot.item) for pot in twin.pots if serves(twin, pot)}
        self.kinds = {lot: next((name for name in names if (lot, name) in here), names[0]) for lot, names in called.items()}
        for entry in twin.entries:
            for lot, cell in [(twin.lot(entry, move), move[side]) for side in (1, 2) for move in entry.moves]:
                if lot and cell.place and spot(cell) in ("stock", "goods") and self.routes[lot][-1:] != [cell.place]:
                    self.routes[lot].append(cell.place)
        self.lots = {lot: work for lot, work in twin.works.items() if work["ended"] is None or work["ended"] > twin.period["fromMs"]}
        self.hours = {way[1:]: int(ms) for way, ms in self.out.items() if way[0] == "hours" and ms}
        self.shelves, self.ships = self.shelve(), self.fleet()

    def time(self, rank):
        return self.twin.entries[rank].time

    def shelve(self):
        rows = defaultdict(lambda: {"goods": ([], Counter()), "stock": ([], Counter())})
        for pot, labels in self.twin.pots.items():
            if pot.spot in ("goods", "stock") and pot.code != "held:service" and sum(labels.values()) > DUST:
                last, holds = rows[pot.item, pot.place, pot.lot][pot.spot]
                last.append(self.twin.touched[pot])
                if kind_of(pot) != "unpriced":
                    for label, amount in labels.items():
                        holds[label.owner] += amount
        full = {way: row["goods"] if row["goods"][0] else row["stock"] for way, row in rows.items()}
        return {way: (max(last), leaders(holds, self.least) if holds else {None}) for way, (last, holds) in full.items()}

    def fleet(self):
        rows, works, pots = {}, self.twin.works, defaultdict(lambda: ([], []))
        for pot, labels in self.twin.pots.items():
            if serves(self.twin, pot) or pot.spot in ("plant", "right") and sum(labels.values()) > DUST:
                pots[asset_of(pot)][pot.spot != "goods"].append(pot)
        for way, (goods, costs) in pots.items():
            lot, kind = way[0], way[1] or self.kinds.get(way[0]) or line(costs[0].code)
            ship = rows[way] = {"kind": kind, "units": sum(sum(self.twin.pots[pot].values()) for pot in goods if pot.item == kind)}
            ranks = [work["last"] for work in works.values() if lot and work["ship"] == lot]
            ship["last"] = max([*(self.twin.touched[pot] for pot in goods or costs), self.twin.latest.get(lot, 0) if lot else 0, *ranks])
            stands = {pot: (pot.item == kind, self.twin.touched[pot], pot.place or "") for pot in goods or costs}
            ship["where"] = set()
            for pot in [pot for pot in stands if stands[pot] == max(stands.values())]:
                holds = Counter()
                for label, amount in self.twin.pots[pot].items():
                    holds[label.owner] += amount
                ship["where"] |= {(pot.place, job) for job in leaders(holds, .5)}
        for (lot, *_), ship in rows.items():
            trips = [(work["first"], name) for name, work in works.items() if lot and work["ship"] == lot and work["ended"] is None]
            ship["trip"] = max(trips)[1] if trips else None
            ship["worked"] = sum(ms for (_, name, state), ms in self.hours.items() if lot and name == lot and state not in REST)
        return rows

    def facts(self):
        page, wrong = self.page, []
        same = lambda what, one, other: None if one == other else wrong.append((what, one, other))
        same("undated", page["undated"], self.twin.undated)
        same("entries", page["entries"], str(len(self.twin.entries) - self.twin.start))
        same("lots", {row["id"]: (row["kind"], row["job"], row["ship"], int(row["begunMs"]), row["endedMs"] and int(row["endedMs"]), row["route"]) for row in page["lots"]["rows"]},
            {lot: (work["kind"], work["job"], work["ship"], work["begun"], work["ended"], self.routes[lot]) for lot, work in self.lots.items()})
        same("kinds", {(row["job"], row["ship"], row["state"]): row["kind"] for row in page["hours"]["rows"]}, {way: self.kinds.get(way[1]) for way in self.hours})
        same("pilots", {row["id"]: int(row["pilots"]) for row in page["jobs"]}, {row["id"]: len(self.twin.actors[row["id"]]) for row in page["jobs"]})
        stock = {(row["item"], row["place"], row["lot"]): row for row in page["stock"]["rows"]}
        same("shelves", set(self.shelves) - set(stock), set())
        for way in set(stock) & set(self.shelves):
            row, (last, jobs) = stock[way], self.shelves[way]
            same(way, (int(row["sinceMs"]), row["last"], row["job"] in jobs, row["cost"] is None), (self.time(last), self.twin.entries[last].id, True, row["cost"] in (None, "0") and int(row["unpriced"]) >= int(row["units"])))
        places = defaultdict(list)
        for row in stock.values():
            places[row["item"], row["place"]].append(row)
        for way, rows in places.items():
            says, takers = [row for row in rows if row["used"] != "0" or row["by"]], {job: units for job, units in self.twin.used[way].items() if units > 0}
            first = next((row for row in rows if row["lot"] is None), (says or rows)[0])
            same((way, "used"), (says in ([], [first]), first["by"] in (leaders(takers, 0) if takers else {None})), (True, True))
        ships = {asset_told(row): row for row in page["assets"]["rows"]}
        same("ships", set(ships), set(self.ships))
        for way in set(ships) & set(self.ships):
            row, ship = ships[way], self.ships[way]
            same(way, (row["kind"], int(row["units"]), row["trip"], int(row["sinceMs"]), row["last"], int(row["workedMs"]), (row["place"], row["job"]) in ship["where"]),
                (ship["kind"], round(ship["units"]), ship["trip"], self.time(ship["last"]), self.twin.entries[ship["last"]].id, ship["worked"], True))
        purposes = {row["id"]: row for row in self.twin.policy["purposes"]}
        for row in page["jobs"]:
            says = purposes.get(row["id"], {"parent": None, "title": row["id"] or "No purpose", "level": None, "aim": None, "goals": []})
            same(row["id"], ([row[name] for name in ("parent", "title", "level", "aim")], {one["metric"]: one["goal"] for one in row["reached"] if one["goal"]}),
                ([says[name] for name in ("parent", "title", "level", "aim")], {goal["metric"]: goal["amount"] for goal in says["goals"]}))
            same((row["id"], "told"), {one["metric"] for one in row["reached"] if one["achieved"] is not None}, {way[2] for way in self.out if way[0] == "reached" and way[1] == row["id"]})
            same((row["id"], "verdict"), (row["verdict"], row["because"]), self.verdict(row))
        return wrong

    def now_in_force(self, job):
        rows = next((row["revisions"] for row in self.twin.policy["purposes"] if row["id"] == job), [])
        return next((row for row in reversed(rows) if int(row["effectiveMs"]) <= self.now and int(row["admittedMs"]) <= self.twin.period["knownByMs"]), None)

    def family(self, job):
        rows, more = {job}, True
        while more:
            more = {row["id"] for row in self.twin.policy["purposes"] if row["parent"] in rows and row["parent"]} - rows
            rows |= more
        return rows

    def verdict(self, job):
        page, family = self.page, self.family(job["id"])
        rows = [row for row in page["jobs"] if row["id"] in family]
        amounts = lambda *names: sum(int(one["amount"]) for row in rows for name in names for one in row[name])
        got, used, held = amounts("received"), amounts("costs", "lost"), sum(int(row["equipment"]) for row in rows) > 0
        gave = [int(row["cost"]) for row in page["handed"]["rows"] if row["from"] in family and row["to"] not in family]
        runs = any(row["endedMs"] is None and row["job"] in family for row in page["lots"]["rows"])
        still, busy = runs or sum(int(row["stock"]) + int(row["work"]) for row in rows) > 0, runs or gave or any(row["got"] or row["sold"] for row in rows) or any(row["job"] in family for row in page["hours"]["rows"])
        state = self.now_in_force(job["id"])
        ends = job["level"] in ("order", "project") and not (state and state["status"] == "closed")
        goals = [row["achieved"] and int(row["achieved"]) >= int(row["goal"]) for row in job["reached"] if row["goal"]] if job["aim"] != "earn" else []
        blank = any(int(one["unpriced"]) > 0 for row in rows for one in row["sold"])
        return next((word, because) for word, because, holds in (("unknown", "Nobody said what this was for", not job["id"]), ("unknown", "It sold goods, and nobody knows what they had cost", blank and got >= used),
            ("serves", "It reached every goal", goals and all(goals)), ("earns", "It received no less than it used up", got >= used and got > 0), ("unfinished", "Its work or its goods are still open", ends and still),
            ("unfinished", "It has not reached its goal yet", ends and False in goals), ("costs", "It did not reach its goal", False in goals), ("feeds", "Other jobs use what it brings", sum(gave) > 0 and sum(gave) >= used),
            ("unknown", "Nobody recorded how far it came", goals), ("costs", "It used up more than it received", got > 0), ("unfinished", "What it has is not used or sold yet", still),
            ("costs", "It used up credits and nothing came back", used > 0), ("serves", "What it built is there", held and job["aim"] in ("build", "support")), ("unknown", "It only holds equipment", held),
            ("unknown", "It has hours or goods, and no goal says what they were for", busy), ("unknown", "Nothing happened", True)) if holds)

    def add(self, name, unit, amount, since, what=None, job=None, item=None, place=None, party=None, lots=(), loose=0, behind=()):
        self.found.append(((name, unit, what, job, item, place, party, len(lots), tuple(sorted(lots)[:0 if len(lots) > 8 else 8])), amount, since, loose, behind))

    def findings(self):
        self.gaps()
        self.booked()
        self.resting()
        self.waiting()
        self.working()
        self.spending()
        self.trading()
        return self.found

    def gaps(self):
        rows, said = defaultdict(list), {(row["what"], row["place"], row["item"]): row["job"] for row in self.page["findings"]["rows"] if row["kind"] == "unexplained"}
        for (_, missing, place, item, job, lot, rank, sort), size in [(way, size) for way, size in self.out.items() if way[0] == "hole" and way[-1] != "unpriced" and size > .5]:
            rows["missing" if missing else "found", place, item].append((job, lot, rank, sort, size))
        for (what, place, item), parts in rows.items():
            sort, jobs = "cost" if any(part[3] == "cost" for part in parts) else "units", Counter()
            for job, _, _, way, size in parts:
                jobs[job] += size if way == sort else 0
            likely = leaders(jobs, self.least)
            job = said.get((what, place, item)) if said.get((what, place, item)) in likely else min(likely, key=str)
            self.add("unexplained", "cr" if sort == "cost" else f"item:{item}", sum(jobs.values()), self.time(min(part[2] for part in parts)), what=what, job=job, place=place, item=item, lots={part[1] for part in parts} - {None},
                behind=listed((rank, size if way == sort else 0) for _, _, rank, way, size in parts))

    def booked(self):
        for way, size in self.out.items():
            if size <= self.least or way not in self.out.by:
                continue
            behind = self.out.by[way]
            if way[0] == "job" and way[2] == "lost":
                self.add("loss", "cr", size, self.time(min(behind)), what=": ".join(filter(None, way[3:5])), job=way[1], behind=behind)
            if way[0] == "blank":
                self.add("unpriced-input", f"item:{way[3]}", size, self.time(min(behind)), what=way[2], job=way[1], item=way[3], behind=behind)
        sums, behind = Counter(), defaultdict(Counter)
        for way, size in self.out.items():
            job, unit, name = (way[4], way[1], way[2]) if way[0] == "went" and way[5] and way[1] == "cr" else (way[1], "ms", way[3]) if way[0] == "hours" else ("", "", "")
            if job is None and name not in (*FREE, *REST):
                sums[unit, name] += size
                behind[unit, name].update(self.out.by[way])
        for (unit, name), size in sums.items():
            if size > (self.least if unit == "cr" else 0):
                self.add("no-purpose", unit, size, self.time(min(behind[unit, name])), what=name, behind=behind[unit, name])

    def resting(self):
        busy = {work["ship"] for work in self.twin.works.values()} | set(self.twin.latest)
        works, groups = {self.kinds[ship] for ship in busy if ship in self.kinds}, defaultdict(list)
        named = {asset_told(row): (row["place"], row["job"]) for row in self.page["assets"]["rows"]}
        for way, ship in self.ships.items():
            if (ship["kind"] in works or (way[0] or "").startswith("ship:")) and ship["units"] and not ship["trip"] and self.now - self.time(ship["last"]) >= self.rest:
                groups[ship["kind"], *named[way]].append(way)
        for (name, place, job), ways in groups.items():
            self.add("idle-ship", "cr", sum(self.out["asset", *way, "cost"] for way in ways), max(self.time(self.ships[way]["last"]) for way in ways), what=name, place=place, job=job, lots=[way[0] or "" for way in ways],
                behind=listed((self.ships[way]["last"], self.out["asset", *way, "cost"]) for way in ways))
        whole, waits, behind = Counter(), Counter(), defaultdict(Counter)
        for (job, ship, state), ms in self.hours.items():
            for name in {job, None} if state != "offline" else ():
                whole[name] += ms
            if state == "idle":
                waits[job] += ms
                behind[job].update(self.out.by["hours", job, ship, state])
        for job, ms in waits.items():
            if ms > 0 and ms * 4 >= whole[job]:
                self.add("idle-time", "ms", ms, self.time(min(behind[job])), job=job, behind=behind[job])

    def station(self, place):
        places = {row["id"]: row for row in self.twin.policy["places"]}
        at = place
        while at in places and places[at]["kind"] != "station":
            at = places[at]["parent"]
        return at if at in places else place

    def opened(self):
        steps, rows = defaultdict(list), {}
        for rank, entry in enumerate(self.twin.entries):
            for move in entry.moves:
                for cell, size in ((move.near, -move.amount), (move.far, move.amount)):
                    word = HELD.get(code(cell)) or ("marks" if code(cell) == "memo:open" and tail(cell).split(":")[0] not in ("busy", "product") else None)
                    if word:
                        steps[cell.lot, None if cell.lot else cell.party].append((rank, word, size, tail(cell), self.twin.job(entry, move), cell.party or entry.at["party"]))
        for way, changes in steps.items():
            sums, start = Counter(), None
            for at, (_, word, size, *_) in enumerate(changes):
                sums[word] += size
                live = any(sums[name] > 0 for name in ("marks", "aside", "owed", "noted"))
                start = (at if start is None else start) if live else None
            if start is not None:
                later, words = changes[start:], [change[3] for change in changes if change[1] == "marks"]
                rows[way] = {**{name: sums[name] for name in ("marks", "aside", "owed", "noted", "due")}, "kind": words[-1] if words else "", "since": self.time(later[0][0]), "job": later[0][4],
                    "moved": self.time(max(change[0] for change in later if change is later[0] or change[2] < 0 and change[1] != "due")), "party": next((change[5] for change in later if change[5]), None)}
                rows[way] |= {"doubt": sums["marks"] > 0 and rows[way]["kind"] in ("unresolved", "uncertain"), "behind": listed((change[0], abs(change[2])) for change in later)}
        return rows

    def waiting(self):
        rows, out = self.opened(), self.out
        named = {(row["item"], row["place"], row["lot"]): row["job"] for row in self.page["stock"]["rows"]}
        for (item, place, lot), (last, _) in self.shelves.items():
            row, units, since = rows.get((lot, None)) if lot else None, out["stock", item, place, lot, "units"], self.time(last)
            keep = sum(int(keep["units"]) for keep in self.twin.policy["keep"] if keep["item"] == item and self.station(keep["place"]) == self.station(place))
            if units - keep > .5 and self.now - since >= self.rest and not (row and (row["doubt"] or row["kind"] in WORK)):
                cost = out["stock", item, place, lot, "cost"] * (units - keep) / units
                self.add("still-stock", *(("cr", cost) if cost >= 1 else (f"item:{item}", units - keep)), since, item=item, place=place, job=named[item, place, lot], lots=[lot] if lot else [], behind={last: 1})
        for (lot, _), row in rows.items():
            claim, says = row["owed"] if row["owed"] > 0 else row["noted"], {"what": row["kind"] or None, "job": row["job"], "party": row["party"], "lots": [lot] if lot else [], "behind": row["behind"]}
            if row["doubt"]:
                held = row["aside"] + sum(size for way, size in out.items() if lot and way[0] == "stock" and way[3] == lot and way[4] == "cost")
                self.add("unresolved", "cr", held if held > .5 else None, row["since"], **says)
            elif row["aside"] > 0 and row["kind"] not in WORK and self.now - row["moved"] >= self.rest:
                self.add("still-credits", "cr", row["aside"], row["moved"], **says)
            if claim > 0 and (row["due"] <= self.now if row["due"] > 0 else self.now - row["since"] >= self.idle):
                self.add("old-claim", "cr", claim, row["since"], **says)

    def working(self):
        done, late, ways = defaultdict(list), defaultdict(list), defaultdict(list)
        for work in self.twin.works.values():
            if work["ended"] is not None:
                done[work["kind"], work["job"]].append(work["ended"] - work["begun"])
        for lot, work in self.lots.items():
            age, before = self.now - work["begun"], done[work["kind"], work["job"]]
            if work["ended"] is None and (age >= self.idle or len(before) >= 3 and age // 2 > max(before)):
                late[work["kind"], work["job"]].append(lot)
            if work["ended"] is not None and len(self.routes[lot]) > 1:
                ways[work["job"], tuple(self.routes[lot])].append(lot)
        for (name, job), lots in late.items():
            self.add("unfinished-job", "cr", sum(self.out["lot", lot, "holds"] for lot in lots), max(self.lots[lot]["begun"] for lot in lots), what=name, job=job, lots=lots,
                behind=listed((self.lots[lot]["first"], self.out["lot", lot, "holds"]) for lot in lots))
        sums = Counter()
        for way, size in self.out.items():
            if way[0] == "lot" and (way[2] in ("received", "lost", "result") or way[2] == "gave" and way[-1] == "received"):
                sums[way[1], "received" if way[2] == "gave" else way[2]] += size
        for (job, route), lots in ways.items():
            result = sum(sums[lot, "result"] + sums[lot, "lost"] for lot in lots)
            if result < -.5 and sum(sums[lot, "received"] for lot in lots) > .5:
                self.add("losing-route", "cr", -result, min(self.lots[lot]["begun"] for lot in lots), what=" > ".join(route), job=job, lots=lots, loose=sum(self.out.loose["lot", lot, "result"] for lot in lots),
                    behind=listed((self.lots[lot]["first"], -sums[lot, "result"] - sums[lot, "lost"]) for lot in lots))

    def spending(self):
        purses = {cell.lot for entry in self.twin.entries for move in entry.moves for cell in (move.near, move.far) if code(cell) == "asset:restricted"}
        pays = lambda cell: spot(cell) == "purse" and code(cell) not in ("asset:restricted", "asset:advance") or element(cell) == "Register"
        bears = lambda cell: code(cell) in ("asset:restricted", "asset:advance") or code(cell) == "memo:committed" and cell.lot not in purses or spot(cell) in ("stock", "job", "plant", "right") \
            or element(cell) == "Expense" and ending(code(cell)) not in ("lost", "wasted")
        moved = [(rank, turn.job, *self.twin.real(turn), turn.move.amount) for rank in range(len(self.twin.entries)) for turn in self.twin.turns(rank)]
        spent = [(rank, job, (bears(far) - bears(near)) * amount) for rank, job, near, far, amount in moved if pays(near) or pays(far)]
        for job in [row["id"] for row in self.twin.policy["purposes"]]:
            most, total, since, family, behind = (self.now_in_force(job) or {}).get("ceiling"), 0, None, self.family(job), Counter()
            for rank, whose, change in spent if most is not None else ():
                if whose in family and change:
                    total, behind[rank] = total + change, behind[rank] + abs(change)
                    since = (rank if since is None else since) if total > int(most) else None
            if since is not None:
                self.add("over-budget", "cr", total - int(most), self.time(since), job=job, behind=behind)

    def trading(self):
        fresh, sums, behind, books = int((self.twin.policy.get("limits") or {}).get("freshMs") or DAY), Counter(), defaultdict(Counter), defaultdict(dict)
        for row in self.twin.policy["quotes"]:
            if row["side"] != "sold":
                books[row["side"] == "bid", row["item"], self.station(row["place"])].setdefault(int(row["atMs"]), []).append((int(row["price"]), int(row["depth"] or 0)))
        for rank, item, bid, job, place, units, amount in sorted(self.deals(), key=lambda row: (*row[:1], *(str(word or "") for word in row[1:5]), *row[5:])):
            time, book = self.time(rank), books[bid, item, self.station(place)]
            near = sorted((abs(time - at), at) for at in book if abs(time - at) <= fresh)
            if not near:
                continue
            offers, wants, gain = sorted(book[near[0][1]], reverse=bid), units, 0
            for at, (price, depth) in enumerate(offers):
                part = min(wants, depth)
                wants, gain, offers[at] = wants - part, gain + part * (price - amount / units) * (1 if bid else -1), (price, depth - part)
            if gain >= -.5:
                book[near[0][1]] = offers
            if gain > DUST:
                sums[bid, job, item, place] += gain if gain >= 1 else 0
                behind[bid, job, item, place][rank] += gain
        for way, size in sums.items():
            (bid, job, item, place), gains = way, behind[way]
            if size:
                self.add("better-bid" if bid else "cheaper-source", "cr", size, self.time(min(rank for rank in gains if gains[rank] >= 1)), job=job, item=item, place=place, behind=gains)

    def deals(self):
        for rank, entry in list(enumerate(self.twin.entries))[self.twin.start:]:
            rows = {}
            for turn in self.twin.turns(rank):
                (near, far), sort = self.twin.real(turn), turn.kind
                if (code(far) == "out:sold" or code(near) == "revenue:goods") and sort != "unpriced":
                    row = rows.setdefault(good(near), [turn.job, where(entry, near), 0, 0])
                    row[3 if sort == "cost" else 2] += turn.move.amount
            yield from ((rank, item, True, *row) for item, row in rows.items() if row[2] and row[3])
        for way in [way for way in self.out if way[0] == "lot" and way[-2:] == ("out", "units")]:
            lot, item, place = way[1], way[3], way[4]
            units, cost = (self.out[(*way[:-1], sort)] for sort in ("units", "cost"))
            rank = max(max(self.out.by[one]) for one in ((*way[:-1], sort) for sort in ("units", "cost", "unpriced")) if one in self.out.by)
            if cost > self.least and rank >= self.twin.start:
                if units > 2 + len(self.twin.entries):
                    yield rank, item, False, self.twin.works[lot]["job"], place, units, cost
                else:
                    self.vague.add((item, self.station(place)))


def followed(twin):
    starts, ahead, ends = Counter(), Counter(), Counter()
    for _, label, size, _ in twin.births:
        starts[key(label.origin), label.born] += size if label.asked else 0
    for turn, old, new, size, filled in twin.parts:
        unit = turn.move.far.unit
        if new.asked and filled:
            ends[(unit, "overdrawn", *twin.way(turn.far, new.owner)[1:5], None, None)] += size
        elif new.asked:
            ahead[twin.entries[turn.rank].id, unit] += size
            starts[key(new.origin), new.born] += 0 if old.asked else size
            ends[(unit, *(twin.beyond(turn, new.owner) if turn.far is None else ["none"]))] += size
    for pot, labels in twin.pots.items():
        for label, amount in labels.items():
            ends[(pot.unit, *twin.way(pot, label.owner))] += amount if label.asked else 0
    return {"starts": starts, "ahead": ahead, "ends": {way: size for way, size in ends.items() if way[1] != "none"}}


def ended(twin, end, job):
    starts, mine = Counter(), lambda label: job is None or label.owner == job
    for turn, old, new, size, filled in twin.parts:
        if turn.inside and filled and end == "overdrawn" and mine(new) or turn.inside and not filled and turn.end == end and mine(new):
            starts[key(new.origin), new.born] += size
        if turn.inside and not filled and turn.was == end and mine(old):
            starts[key(old.origin), old.born] -= size
    for _, label, size in twin.held() if end == "held" else ():
        starts[key(label.origin), label.born] += size if mine(label) else 0
    return starts


def reached(twin, mine, within=True):
    out = defaultdict(Counter)
    for turn, old, new, size, filled in twin.parts:
        unit, name = turn.move.far.unit, twin.entries[turn.rank].id
        if mine(new) and (filled or turn.end) and turn.inside >= within:
            lands = twin.way(turn.far, new.owner) if turn.far else twin.beyond(turn, new.owner)
            out[(unit, "overdrawn", *lands[1:5], None, None) if filled else (unit, *lands)][name] += size
        if mine(old) and turn.was and not filled and turn.inside >= within:
            out[(unit, *twin.way(turn.near, old.owner))][name] += size
    for turn, label, size, new in twin.births:
        if not (within or new) and mine(label):
            out[(turn.near.unit, *twin.way(turn.near, label.owner))][twin.entries[turn.rank].id] -= size
    return out


def shown(page, twin, asked):
    ranks, sales = {entry.id: rank for rank, entry in enumerate(twin.entries)}, defaultdict(set)
    side = lambda pot, name: (*names(pot.code, pot.tail, pot.item), pot.place, pot.lot) if pot else (name, None, None, None)
    said = lambda cell: {name: getattr(cell, name) for name in ("account", "place", "item", "lot", "purpose", "party")}
    entry = twin.entries[ranks[asked["trace"]]] if "trace" in asked else None
    whole = entry and {"id": entry.id, "kind": entry.kind, "atMs": str(entry.time), "evidence": twin.rows[entry.id]["evidence"],
        "moves": [{"unit": move.far.unit, "amount": str(move.amount), "from": said(move.near), "to": said(move.far)} for move in entry.moves if kind(move.far) != "paper"]}
    wrong = [("shown", one, other) for one, other in ((page["asked"], asked), (page["entry"], whole)) if one != other]
    for row in page["starts"]["rows"]:
        entry = twin.entries[ranks[row["entry"]]]
        wrong += [("shown", row)] if (row["atMs"], row["evidence"]) != (str(entry.time), twin.rows[entry.id]["evidence"]) else []
    for name in ("back", "ahead"):
        seen = set()
        for row in page[name]["rows"]:
            rank, told = ranks[row["entry"]], (row["entry"], row["unit"], row["job"], *(tuple(row[way][word] for word in ("name", "what", "place", "lot")) for way in ("from", "to")))
            turns = [turn for turn in twin.turns(rank) if turn.near != turn.far and (row["entry"], turn.move.far.unit, turn.job, side(turn.near, twin.source(turn)), side(turn.far, turn.end)) == told]
            wrong += [("shown", row)] if told in seen or (row["atMs"], row["of"]) != (str(twin.entries[rank].time), str(sum(turn.move.amount for turn in turns))) or not 0 < abs(int(row["amount"])) <= int(row["of"]) else []
            seen.add(told)
            for turn in turns:
                if turn.end == "sold":
                    sales[(row["unit"], *twin.way(turn.far, turn.job))].add(rank)
    for row in page["ends"]["rows"]:
        sale = [(cell, amount) for rank in sales.get((row["unit"], *(row[name] for name in ("end", "name", "what", "item", "job", "place", "lot"))), ()) for move in twin.entries[rank].moves
            for cell, amount in ((move.near, -move.amount), (move.far, move.amount)) if (good(cell) or None) == row["item"]]
        whole = (str(sum(amount for cell, amount in sale if cell.unit == row["unit"] and ending(code(cell)) == "sold")), str(-sum(amount for cell, amount in sale if code(cell) == "revenue:goods"))) if sale else (None, None)
        wrong += [("shown", row, whole)] if (row["of"], row["received"]) != whole else []
    return wrong


def walked(ask, twin, wrong, *words):
    page = ask(*words)
    wrong += [*untidy(page)] + shown(page, twin, dict(zip((word[2:] for word in words[::2]), words[1::2])))
    ends = lambda row: (row["unit"], *(row[name] for name in ("end", "name", "what", "item", "job", "place", "lot")))
    out = {"starts": Counter(), "ahead": Counter(), "back": Counter(), "ends": Counter()}
    for name, way in (("starts", lambda row: (row["key"], row["entry"])), ("ahead", lambda row: (row["entry"], row["unit"])), ("back", lambda row: (row["entry"], row["unit"])), ("ends", ends)):
        for row in page[name]["rows"]:
            out[name][way(row)] += int(row["amount"])
    return {**out, "times": {name: Counter(row["entry"] for row in page[name]["rows"]) for name in ("back", "ahead")}, "rows": [(ends(row), row) for row in page["ends"]["rows"]]}


def unlike(one, other, least):
    return [(way, one[way], other[way]) for way in {*one, *other} if abs(one[way] - other[way]) > least]


def weight(name, row):
    if name in ("handed", "stock", "assets"):
        return row["cost"]
    if name in ("lots", "hours"):
        return row["result" if name == "lots" else "ms"]
    return (int(row["opening"]) + int(row["added"]) if name == "origins" else row["amount"]) if row.get("unit") == "cr" or row.get("key", "").startswith("cr,") or not {"unit", "key"} & set(row) else None


def cut(whole, short, most, unit="cr"):
    wrong = []
    for name, part in whole.items():
        if not isinstance(part, dict) or "rows" not in part:
            wrong += [("cut", name)] if short[name] != part else []
            continue
        rows, kept = part["rows"], short[name]["rows"]
        if name == "origins":
            keys = {row["key"]: row for row in rows}
            wrong += [fault for row in kept for fault in cut({**keys[row["key"]]}, row, most, "amount")]
            kept = [keys[row["key"]] for row in kept]
        left, sizes = [row for row in rows if row not in kept], lambda some: [-1 if weight(name, row) is None else abs(int(weight(name, row))) for row in some]
        rest = {"count": str(len(left)), "ms" if name == "hours" else unit: str(sum(int(weight(name, row) or 0) for row in left))} if left else None
        if [row for row in rows if row in kept] != kept or len(kept) != min(most, len(rows)) or left and min(sizes(kept)) < max(sizes(left)) or short[name]["rest"] != rest:
            wrong.append(("cut", name, most, short[name], rest))
    return wrong


def trails(ask, page, text, policy, pick):
    twin = Twin(text, policy)
    wrong, least, ranks = [], rounding(twin), {entry.id: rank for rank, entry in enumerate(twin.entries)}
    same = lambda what, one, other: wrong.extend((what, *row) for row in unlike(one, Counter(other), least))
    named = lambda one, by: wrong.extend(("entries", way, row["count"], row["entries"], dict(by[way])) for way, row in one["rows"] if not largest(row, by[way], least))
    if not twin.entries:
        return wrong
    entry = pick(twin.entries).id
    asked, most = Twin(text, policy, entry), pick(range(1, 9))
    one, other = walked(ask, twin, wrong, "--trace", entry), followed(asked)
    named(one, reached(asked, lambda label: label.asked, False))
    wrong += cut(page, ask(rows=most), most) + cut(ask("--trace", entry), ask("--trace", entry, rows=most), most)
    for name in ("starts", "ahead", "ends"):
        same((entry, name), one[name], other[name])

    def alone(what, later, one, reach):
        way = pick([way for way, size in one["back"].items() if size > 0 and one["times"]["back"][way[0]] == 1 and way[0] != later and ranks[way[0]] >= (0 if later else twin.start)] or [None])
        trail = way and walked(ask, twin, wrong, "--trace", way[0])
        if way and trail["times"]["ahead"][later or way[0]] == 1:
            same((what, "back"), {way: one["back"][way]}, {way: reach(trail)})

    alone(entry, entry, one, lambda trail: sum(size for way, size in trail["ahead"].items() if way[0] == entry))
    rows = page["origins"]["rows"]
    if rows:
        row = pick(rows)
        one = walked(ask, twin, wrong, "--origin", row["key"])
        unit = row["key"].split(",")[0]
        same((row["key"], "ends"), one["ends"], {(unit, *(end[name] for name in ("end", "name", "what", "item", "job", "place", "lot"))): int(end["amount"]) for end in row["ends"]["rows"]})
        same((row["key"], "starts"), Counter({None: sum(one["starts"].values())}), {None: int(row["added"])})
        ahead = Counter()
        for turn, old, _, size, filled in twin.parts:
            ahead[twin.entries[turn.rank].id, unit] += size if turn.inside and not filled and key(old.origin) == row["key"] else 0
        same((row["key"], "ahead"), one["ahead"], ahead)
        named(one, reached(twin, lambda label: key(label.origin) == row["key"]))
        end = pick([end for row in rows for end in row["ends"]["rows"]] or [{"end": "sold", "job": None}])
        for job in {None, end["job"]}:
            one = walked(ask, twin, wrong, "--end", end["end"], *(("--purpose", job) if job else ()))
            sums = Counter()
            for row in rows:
                for found in row["ends"]["rows"]:
                    if found["end"] == end["end"] and job in (None, found["job"]):
                        sums[(row["key"].split(",")[0], *(found[name] for name in ("end", "name", "what", "item", "job", "place", "lot")))] += int(found["amount"])
            same((end["end"], job, "ends"), one["ends"], sums)
            same((end["end"], job, "starts"), one["starts"], ended(twin, end["end"], job))
            named(one, reached(twin, lambda label: True))
            alone((end["end"], job), None, one, lambda trail: sum(size for way, size in trail["ends"].items() if way[1] == end["end"] and job in (None, way[5])))
    return wrong


def lists(page):
    for name, part in page.items():
        rows = part.get("rows") if isinstance(part, dict) else part
        if isinstance(rows, list) and rows and isinstance(rows[0], dict):
            yield name, rows
            for row in rows:
                yield from lists(row)


def untidy(page):
    for name, rows in lists(page):
        ways = [(row["id"] is None, row["id"] or "") if name == "jobs" else int(row["atMs"]) if "atMs" in row else [row.get(word) or "" for word in NAMES.get(name, ())] for row in rows]
        if ways != sorted(ways):
            yield "order", name, ways
        for row in rows:
            if name not in ("jobs", "lots", "origins", "findings", "reached", "checks", "moves") and not any(int(row.get(size) or 0) for size in ("amount", "ms", "units", "unpriced", "cost", "received")):
                yield "empty", name, row


def unseen(page, judge):
    ids, out = [entry.id for entry in judge.twin.entries], judge.out
    parts = {"handed": lambda way: [(*way, sort) for sort in ("units", "unpriced", "cost")],
        "went": lambda way: [one for one, back in ((way, False), ((*way[:-1], not way[-1]), True)) if out[one] * (-1 if back else 1) > DUST]}
    more = [(("handed", *(row[name] for name in ("from", "to", "item", "place"))), row) for row in page["handed"]["rows"]] + [(("origin", row["key"], "added"), row) for row in page["origins"]["rows"]]
    for way, row in [*behind(page), *more]:
        sizes = Counter()
        for one in parts.get(way[0], lambda way: [way])(way):
            sizes.update({ids[rank]: size for rank, size in out.by.get(one, {}).items()})
        if not largest(row, sizes, judge.least):
            yield way, row["count"], row["entries"], dict(sizes)


def largest(row, sizes, least):
    some, sure, names, count = {name for name in sizes if sizes[name] > DUST}, {name for name in sizes if sizes[name] > least}, set(row["entries"]), int(row["count"])
    smallest = min((sizes.get(name, 0) for name in names), default=0) if len(names) == 8 else 0
    return names <= some and len(sure) <= count <= len(some) and len(names) == len(row["entries"]) == min(count, 8) and all(sizes[name] <= smallest + least for name in sure - names)


def against(page, twin, close=True):
    judge = Judge(page, twin)
    one, other = whole(flat(page)), whole(turned(judge.out))
    exact = [("total", way, one[way], other[way]) for way in {*one, *other} if abs(one[way] - other[way]) > .25]
    return [*untidy(page), *exact] + ([*(("amount", *row) for row in apart(page, judge.out, judge.least)), *(("fact", *row) for row in judge.facts()), *(("finding", *row) for row in differ(page, judge)), *(("entries", *row) for row in unseen(page, judge))] if close else [])


def whole(sums):
    out = Counter()
    for way, size in sums.items():
        if way[0] == "job":
            out[way[0], *way[2:]] += size
        elif way[0] == "end":
            out[way[0], way[1].split(",")[0], *way[2:6], *way[7:]] += size
        elif way[0] == "origin":
            out[way[0], way[1].split(",")[0], way[2]] += size
        elif way[0] == "went":
            out[*way[:4], None] += size if way[5] else -size
        elif way[0] in ("gap", "hours", "reached") or way[0] == "stock" and way[-1] != "cost":
            out[way] += size
    return out


def halves(page, first, second):
    def grown(part):
        out = Counter({"gaps": sum(int(size) * (-1 if "Missing" in name else 1) for name, size in part["gaps"].items())})
        for way, size in whole(flat(part)).items():
            if way[0] == "job" and way[1] not in ("found", "missing", "stock", "work", "equipment") or way[0] == "end" and way[2] != "held" or way[2:] == ("added",):
                out[way] += size
            elif way[0] in ("hours", "reached"):
                out[way[0], way[3] if way[0] == "hours" else way[2]] += size
        return out

    def rests(part, side, at):
        out = Counter()
        for way, size in whole(flat(part)).items():
            out[way[1]] += size if way[0] == side and way[2] == at else 0
        return out

    there = lambda part, name: [{word: value for word, value in row.items() if word not in ("used", "by", "workedMs")} for row in part[name]["rows"]]
    both = grown(first)
    both.update(grown(second))
    late = [(name, row) for name in ("lots", "stock", "assets") for row in there(second, name) if row not in there(page, name)]
    return [*unlike(grown(page), both, 0), *unlike(rests(first, "end", "held"), rests(second, "origin", "opening"), 0), *late]


def told(page):
    for row in page["findings"]["rows"]:
        lots = row["lots"] or {"count": "0", "names": []}
        yield (row["kind"], row["unit"], *(row[name] for name in ("what", "job", "item", "place", "party")), int(lots["count"]), tuple(sorted(lots["names"])[:0 if int(lots["count"]) > 8 else 8])), row["amount"] and int(row["amount"]), row["sinceMs"] and int(row["sinceMs"]), 0, row


def differ(page, judge):
    rows, least, ids = defaultdict(lambda: ([], [])), judge.least, [entry.id for entry in judge.twin.entries]
    for side, found in enumerate((told(page), judge.findings())):
        for way, *more in found:
            rows[way][side].append(more)
    for way, sides in rows.items():
        if way[0] == "cheaper-source" and (way[4], judge.station(way[5])) in judge.vague:
            continue
        one, other = (sorted(side, key=lambda row: (row[1] or 0, row[0] or 0)) for side in sides)
        near = lambda a, b: a[1] == b[1] and (a[0] is b[0] or a[0] is not None and b[0] is not None and abs(a[0] - b[0]) <= least + b[2]) and largest(a[3], {ids[rank]: size for rank, size in b[3].items()}, least + b[2])
        if len(one) > 1:
            yield way, "two rows say the same"
        if len(one) != len(other) and max(row[0] or 0 for row in one + other) > 2 * least or len(one) == len(other) and not all(map(near, one, other)):
            yield way, one, other
