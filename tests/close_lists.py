"""The lists of section 606 in the second close: members, goods with others, dates, wear, help and what the journal does not keep"""

import collections

from close_reference import big, good, head, natural, of, real, share

LISTS = {
    "boundary": ("101 1009", "parties members hours", ["who controls the group", "the dates of membership", "who is on the roster and left out", "what a pilot declared private, and when",
                                                    "the group that most pilots came from", "the whole that a part belongs to"]),
    "choices": ("303 318 803", "rules", ["the rules it departs from, and why", "the game version", "how late evidence is let in"]),
    "purposes": ("108 501 1001 1002", "purposes outcomes", ["the baseline of each operation", "the end date of an order", "what came of the last plan"]),
    "gaps": ("203 303 306", "values jobs", ["what the way to another place costs", "since when an item is for use"]),
    "evidence": ("201 202 205 206", "counts", ["records that disagree", "items at the edge of the period", "circles in one tick", "the record behind a price", "who checked the books"]),
    "judgment": ("106 403 803", "values", ["the method behind each estimate", "the record that shows a party to be independent"]),
    "friends": ("102 317", "parties friends trust dear favors", ["what a cheap ship from a friend saves before it is sold", "whether the game makes a customer pay"]),
    "open-items": ("302 308 310 318", "open ageing", ["what a thing is worth that others pledged"]),
    "exposure": ("310 313 316 507", "custody", ["dependence on rights and treaties", "how many pilots could empty the treasury"]),
    "equipment": ("307 314", "", ["repair bills", "upkeep that was needed and not delivered"]),
    "tax-and-penalties": ("311 315", "", ["the taxable result", "fines that nobody collected"]),
    "free-help": ("312", "", []),
    "calendar": ("204 806", "liquidity resources late", []),
    "capital": ("901 902 903 904", "instruments", ["terms", "the price of each issue", "disputes"]),
    "joint-work": ("1003 1005 1007", "purposes outcomes", ["shared charges"]),
    "withheld": ("608", "", [])}
PLACED = {"gaps": "unidentified unexplained-goods unpriced policy-gap:price-not-tested policy-gap:bid-at-most policy-gap:bid-without-depth policy-gap:bid-below-half",
          "evidence": "count stale-price clock-missing no-evidence not-followed suspected-repeat repeated-lines uncertain", "judgment": "estimated asserted unexplained",
          "friends": "related-party both-ways round-trip with-others", "open-items": "sits-still wrong-side insurance-claims pledged",
          "exposure": "commitments exposure concentration deposits", "boundary": "policy-gap:party-not-listed policy-gap:member-without-place",
          "purposes": "attribution other-purpose policy-gap:purpose-not-listed policy-gap:purpose-without-goal policy-gap:purpose-without-date "
                      "policy-gap:goal-without-result policy-gap:goal-set-late",
          "choices": "high-limit policy-change policy-gap", "equipment": "without-wear", "tax-and-penalties": "tax", "free-help": "help",
          "calendar": "correction prior-needs-restating seen-and-not-said admitted-late after-the-period known-later", "capital": "falls-due"}
WHERE = {kind: name for name, kinds in PLACED.items() for kind in kinds.split()}


def about(kind, side):
    return WHERE.get(f"{kind}:{side}", WHERE.get(kind))


class Lists:
    def has_place(self, name):
        return any(name in self.up("place", p["id"]) for p in self.listed("place"))

    def members(self):
        now, out = self.now, []
        for name in sorted(p["id"] for p in self.p.get("parties", []) if p["kind"] == "member"):
            mine = [c for c in self.book.cells if c.party == name]
            turned = lambda code: sum(now.turn(c) for c in mine if of(c).code == code)
            owed = [c for c in mine if of(c).element == "liability" or of(c).code in ("asset:receivable", "asset:advance", "asset:lent")]
            tied = {*owed, *(c for c in mine if of(c).code in ("equity:contributed", "equity:distributed", "expense:labor"))}
            paid, taken = -turned("equity:contributed"), turned("equity:distributed")
            holds = sum(now.last[c] for c in self.book.cells if of(c).element == "asset" and name in self.up("place", c.place)) if self.has_place(name) else None
            worked = {c.purpose for e in now.during for m in e.moves for c in (m.a, m.b) if c.purpose and self.who(e, m) == name}
            out.append({"member": name, "paidIn": str(paid), "takenOut": str(taken), "net": str(paid - taken), "paidForWork": str(turned("expense:labor")),
                        "owed": str(-sum(now.last[c] for c in owed)), "holds": big(holds), **dict(zip(("gained", "lost"), map(str, self.prices(name)))), "purposes": sorted(worked), **self.trail_of(now.during, tied)})
        return out

    def within(self, line):
        if line == "plant":
            names = ("in-service", "under-construction", "wear")
            part = lambda c: "wear" if of(c).contra else "under-construction" if (c.account + ":").startswith("asset:plant:building:") else "in-service"
            sums = collections.Counter()
            for c in self.book.cells:
                if of(c).line == "plant":
                    sums[part(c)] += self.now.last[c]
        elif line == "stock":
            names, sums = ("supply", "sale", "undesignated", "with-others"), self.stock_within()
        else:
            return []
        return [{"part": name, "amount": str(sums[name])} for name in names]

    def stock_within(self):
        last, sums = self.now.last, collections.Counter()
        ready = [c for c in self.book.cells if of(c).element == "held" and real(c) and of(c).code not in ("held:service", "held:custody")]
        held = [c for c in self.book.cells if of(c).element == "held" and real(c) and of(c).code not in ("held:service", "held:job")]
        stock = [c for c in self.book.cells if of(c).line == "stock"]
        lots = {(good(c.unit)[0], c.lot) for c in ready if of(c).code == "held:away" and c.lot and last[c]}
        use = lambda item, place: self.usage(item, place) or "undesignated"
        for c in stock:
            sums["with-others" if (c.item, c.lot) in lots else use(c.item, c.place)] += last[c]
        held = [c for c in held if not c.lot or (good(c.unit)[0], c.lot) not in self.costed_lots(self.now)]
        scopes = {(good(c.unit)[0], "" if self.wide else c.place) for c in held}
        for item, place in scopes:
            inside = [c for c in held if good(c.unit)[0] == item and (self.wide or c.place == place)]
            cost = sum(last[c] for c in stock if not c.lot and c.item == item and (self.wide or c.place == place))
            lent = share(cost, sum(last[c] for c in inside if of(c).code == "held:away"), sum(last[c] for c in inside))
            sums["with-others"] += lent
            sums[use(item, place)] -= lent
        return sums

    def opened(self, wanted):
        return [o for o in self.opens() if wanted(o)]

    def open_note(self, kind, side, line, subject, unit, opens, needs, **more):
        oldest = min((o.since for o in opens if o.since is not None), default=None)
        amount = sum(-o.amount if o.wrong else o.amount for o in opens)
        return self.note(kind, side, line, subject, unit, amount, more.get("of"), len(opens), oldest, needs, [e for o in opens for e in o.pieces])

    def both_notes(self):
        sales, services = ("revenue:goods", "revenue:service"), ("fuel", "supplies", "upkeep", "labor", "fees", "freight", "insurance")
        sold, bought, seen = collections.Counter(), collections.Counter(), collections.defaultdict(dict)
        for e in self.now.during:
            for m in e.moves:
                for a, b, amount in ((m.a, m.b, m.amount), (m.b, m.a, -m.amount)):
                    if of(a).code in sales:
                        sold[a.party] += amount
                        seen[a.party][e.id] = e
                    pays = of(a).code in (*sales, "asset:advance") or of(a).line in ("cash", "restricted") or of(a).element == "liability"
                    if pays and of(b).line in ("stock", "work-in-progress", "plant", "rights", *services):
                        bought[b.party or e.at["party"]] += amount
                        seen[b.party or e.at["party"]][e.id] = e
        out = []
        kind = lambda name: self.kinds.get(name, "unknown")
        for name in sorted(n for n in sold if n and kind(n) not in ("self", "member") and sold[n] > 0 and bought[n] > 0):
            goods = self.dealt_goods([c for c in self.book.cells if c.party == name])
            traded = {item: units for item, units in goods.items() if units["bought"] or units["sold"]}
            out.append(self.note("both-ways", kind(name), None, name, amount=min(sold[name], bought[name]), count=len(seen[name]), needs="an independent price for both trades",
                                 entries=seen[name].values(), sold=str(sold[name]), bought=str(bought[name]), goods=self.goods_rows(traded)))
        return out

    def unsaid_notes(self):
        if not self.then:
            return []
        known = self.then.known
        found = [e for e in self.again.all if e.id not in self.then.ids and e.observed is not None and e.observed <= known]
        if not found:
            return []
        return [self.note("seen-and-not-said", amount=sum(e.credits() for e in found), count=len(found), oldest=min(e.effective for e in found),
                          needs="a word on why the report before did not say it", entries=found, sizes=self.weights(found), leadMs=str(known - min(e.observed for e in found)))]

    def lent_notes(self):
        away = self.opened(lambda o: of(o.cell).code == "held:away")
        return [self.open_note("with-others", None, None, party or None, unit, [o for o in away if (o.cell.party, o.cell.unit) == (party, unit)],
                               "their return, or what became of them" if party else "who holds them") for party, unit in sorted({(o.cell.party, o.cell.unit) for o in away})]

    def pledge_notes(self):
        out, last = [], self.now.last
        for code, side, owes, needs in (("memo:exposed", "behind-our-debts", "owed-by-us", "payment of the debts it stands behind"), ("memo:claimed", "behind-claims", "owed-to-us", "payment of the claims it stands behind")):
            marks = self.opened(lambda o: o.kind == "pledged" and not o.wrong and of(o.cell).code == code)
            for thing in sorted({o.cell.lot for o in marks}):
                mine = [o for o in marks if o.cell.lot == thing]
                debts = sorted({":".join(o.cell.account.split(":")[3:]) for o in mine})
                owed = sum(natural(of(c).element, last[c]) for c in self.book.cells if self.kind(c) == owes and c.lot in debts)
                worth = sum(last[c] for c in self.book.cells if of(c).element == "asset" and c.lot == thing) if owes == "owed-by-us" else None
                clear = "" not in debts
                out.append(self.note("pledged", side, None, thing or None, "cr", owed if clear else None, worth, len([debt for debt in debts if debt]), min(o.since for o in mine), needs, [e for o in mine for e in o.pieces],
                                     names=[debt for debt in debts if debt], uncovered=str(max(0, owed - max(worth, 0))) if clear and worth is not None else None))
        return out

    def handed_notes(self):
        moved = [(e, m) for e in self.now.during for m in e.moves if m.a.unit == "cr" and m.a.account == m.b.account and m.a.purpose != m.b.purpose]
        seen = [e for e in self.now.during if any(e is x for x, _ in moved)]
        return [self.note("other-purpose", amount=sum(m.amount for _, m in moved), count=len(seen), oldest=min(e.effective for e in seen),
                          needs="the reason, the first purpose stays readable", entries=seen)] if moved else []

    def deposit_notes(self):
        held = self.opened(lambda o: of(o.cell).code == "liability:deposit")
        free = sum(self.now.last[c] for c in self.book.cells if of(c).line == "cash")
        return [self.open_note("deposits", None, "deposits", None, "cr", held, "free cash to give them back", of=free)] if held else []

    def due_notes(self):
        debts, out = self.opened(lambda o: of(o.cell).element == "liability" and not o.wrong), []
        when = lambda o: "no-date" if o.due is None else "not-yet-due" if o.due > self.now.end else "past-due"
        for side, needs in (("past-due", "payment, or a new date"), ("not-yet-due", "payment on its date"), ("no-date", "a date")):
            mine = [o for o in debts if when(o) == side]
            out += [self.open_note("falls-due", side, None, None, "cr", mine, needs)] if mine else []
        return out

    def wear_notes(self):
        key = lambda c: c.lot or (c.place, c.item)
        worn = {key(c) for c in self.book.cells if of(c).code == "asset:wear" and self.now.last[c]}
        fresh = [c for c in self.book.cells if of(c).code == "asset:plant" and self.now.last[c] and key(c) not in worn and not (c.account + ":").startswith("asset:plant:building:")]
        if not fresh:
            return []
        names = sorted({c.lot or c.item or c.place for c in fresh})
        oldest = min((e.effective for e in self.now.all if any(m.b in fresh for m in e.moves)), default=None)
        return [self.note("without-wear", None, "plant", amount=sum(self.now.last[c] for c in fresh), count=len(names), oldest=oldest,
                          needs="its age, a repair bill and the losses of its kind, or a rule for wear", names=names)]

    def help_notes(self):
        out = []
        given = [c for c in self.book.cells if of(c).code == "in:given" and real(c)]
        for party, unit in sorted({(c.party, c.unit) for c in given}):
            mine = [c for c in given if (c.party, c.unit) == (party, unit)]
            seen = [e for e in self.now.during if e.touches(lambda c: c in mine)]
            amount = -sum(self.now.turn(c) for c in mine)
            if amount:
                out.append(self.note("help", None, None, party or None, unit, amount, None, len(seen), min(e.effective for e in seen), None, seen))
        return out

    def lists(self):
        told = collections.Counter(note["about"] for note in self.notes())
        size = lambda name: len(getattr(self, name)()) if name not in ("rules", "liquidity") else 1
        out = []
        for name, (rules, sections, unkept) in LISTS.items():
            rows = [{"section": x, "rows": str(size(x))} for x in sections.split()]
            out.append({"about": name, "rules": rules.split(), "says": "listed" if told[name] or any(r["rows"] != "0" for r in rows) else "none", "notes": str(told[name]),
                        "sections": rows, "notKept": unkept})
        return out
