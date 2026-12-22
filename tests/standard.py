"""Check the standard: every number in its examples, its links, its chart, its diagrams and its registers."""

import collections
from fractions import Fraction
import functools
import itertools
import math
from pathlib import Path
import random
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
STANDARD = ROOT / "STANDARD.md"
GAPS = ROOT / "docs/gaps.md"
RATIONALE = ROOT / "docs/rationale.md"
CHART = ROOT / "crates/ledger/src/chart.rt"

POWERS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
NUMBER = r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?"
RULE = r"\d{3,4}(?:\.\d)?"
SIGNS = "+−×÷()=≤ "
MONEY = ("asset", "liability", "equity", "revenue", "expense")
GOODS = ("held", "custody", "in", "out")
SIDES = {"time", "operator", "outcome", "memo", "holder"}
STATES = {"settled", "settled, needs code", "settled, needs a format", "refused", "open"}


def body(path):
    text = path.read_text()
    return re.sub(r"```.*?```", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)


def slug(title):
    kept = "".join(c for c in title.lower() if c.isalnum() or c in " -_")
    return kept.replace(" ", "-")


def cells(row):
    return [c.strip() for c in re.split(r"(?<!\\)\|", row.strip().strip("|"))]


def plain(text):
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return text.replace("**", "").replace("`", "")


def tables(text):
    found, block = [], []
    for line in text.split("\n") + [""]:
        if line.startswith("|"):
            block.append(cells(plain(line)))
        elif block:
            if len(block) > 2:
                found.append((block[0], block[2:]))
            block = []
    return found


def tokens(text):
    text = text.strip()
    out, at = [], 0
    while at < len(text):
        c = text[at]
        if c == " ":
            at += 1
            continue
        m = re.match(NUMBER, text[at:])
        if m:
            value = Fraction(m.group(0).replace(",", ""))
            at += m.end()
            power = re.match(r"[⁰¹²³⁴⁵⁶⁷⁸⁹]+", text[at:])
            if power:
                value **= int(power.group(0).translate(POWERS))
                at += power.end()
            if text[at:at + 2] == " %":
                at += 2
                value /= 100
            out.append(value)
            continue
        out.append(c)
        at += 1
    return out


def value(text):
    items = tokens(text)

    def atom(i):
        if i < len(items) and items[i] == "(":
            got, i = total(i + 1)
            if i >= len(items) or items[i] != ")":
                raise ValueError(text)
            return got, i + 1
        if i < len(items) and items[i] in ("−", "+"):
            got, j = atom(i + 1)
            return (-got if items[i] == "−" else got), j
        if i < len(items) and isinstance(items[i], Fraction):
            return items[i], i + 1
        raise ValueError(text)

    def product(i):
        got, i = atom(i)
        while i < len(items) and items[i] in ("×", "÷"):
            other, j = atom(i + 1)
            got = got * other if items[i] == "×" else got / other
            i = j
        return got, i

    def total(i):
        got, i = product(i)
        while i < len(items) and items[i] in ("+", "−"):
            other, j = product(i + 1)
            got = got + other if items[i] == "+" else got - other
            i = j
        return got, i

    got, end = total(0)
    if end != len(items):
        raise ValueError(text)
    return got


def balanced(side):
    more = side.count("(") - side.count(")")
    return side.lstrip("(") if more > 0 else side.rstrip(")") if more < 0 else side


def sums(text):
    text = re.sub(r"(\d)(?: (?!and\b|or\b|so\b)[A-Za-z%][A-Za-z-]*)+(?= [+−×÷=≤] ?)", r"\1", text)
    pattern = rf"(?:(?:{NUMBER})[⁰¹²³⁴⁵⁶⁷⁸⁹]*(?: %)?|[{re.escape(SIGNS)}])+"
    for m in re.finditer(pattern, text):
        chunk = re.sub(r"^[ )×÷=≤]+|[ (+−×÷=≤]+$", "", m.group(0))
        sides = [balanced(s.strip()) for s in re.split(r"[=≤]", chunk)]
        if len(sides) > 1 and all(re.search(r"\d", s) for s in sides):
            yield chunk, sides


def expression(text):
    text = text.strip()
    if re.fullmatch(rf"(?:{NUMBER}|[+−×÷() ])+", text) and re.search(r"\d.* [+−×÷] .*\d", text):
        return text
    return None


def number(text):
    text = text.strip()
    return value(text) if re.fullmatch(rf"[+−]?(?:{NUMBER})", text) else None


def share(amount, weights):
    whole, parts, running, given = sum(weights), [], 0, 0
    for weight in weights:
        running += weight
        reached = (2 * amount * running + whole) // (2 * whole)
        parts.append(reached - given)
        given = reached
    return parts


def round_alone(amount, whole):
    return (2 * amount + whole) // (2 * whole)


def built_up(whole, passed, term):
    return round_alone(whole * passed, term)


def up(amount):
    return f"+{amount:,}" if amount > 0 else f"−{-amount:,}" if amount < 0 else "0"


def raised(number):
    return str(number).translate(str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹"))


def day(hours):
    return (hours - 1) // 24 + 1


def clock(hours):
    return f"{hours % 24:02d}:00"


def cr(cents):
    sign = "−" if cents < 0 else ""
    whole, rest = divmod(abs(cents), 100)
    return f"{sign}{whole:,}" + (f".{rest:02d}" if rest else "")


def exact(cents):
    return f"{cents // 100:,}.{cents % 100:02d}"


Step = collections.namedtuple("Step", "name start end takes gives pays", defaults=({}, {}, 0))
Outcome = collections.namedtuple("Outcome", "works failed stock cash lowest")


def staffed(step, source, target, *crew):
    return step._replace(takes={**step.takes, **{(source, who): 1 for who in crew}}, gives={**step.gives, **{(target, who): 1 for who in crew}})


def follow(stock, cash, steps, floors=None, deadline=math.inf, room=None):
    left, lowest = collections.Counter(stock), cash
    waiting, running = sorted(steps, key=lambda s: (s.start, s.name)), []
    for moment in sorted({t for s in steps for t in (s.start, s.end)}):
        for step in [s for s in running if s.end == moment]:
            left.update(step.gives)
            running.remove(step)
        starting = [s for s in waiting if s.start == moment]
        while starting:
            ready = next((s for s in starting if all(left[k] >= n for k, n in s.takes.items())), None)
            if ready is None:
                return Outcome(False, starting[0].name, left, cash, lowest)
            starting.remove(ready)
            waiting.remove(ready)
            left.subtract(ready.takes)
            cash -= ready.pays
            lowest = min(lowest, cash)
            if ready.end == moment:
                left.update(ready.gives)
            else:
                running.append(ready)
        full = next((spot for spot, most in (room or {}).items() if left[spot] > most), None)
        if full:
            return Outcome(False, next(s.name for s in steps if s.end == moment and s.gives.get(full)), left, cash, lowest)
    late = [s.name for s in steps if s.end > deadline]
    short = [k for k, n in (floors or {}).items() if left[k] < n]
    return Outcome(not late and not short, (late or short or [None])[0], left, cash, lowest)


def buy_here(stock, floors, asks):
    steps, offers = [], {}
    for (place, item), floor in floors.items():
        need = floor - stock.get((place, item), 0)
        for n, (price, depth) in enumerate(sorted(asks.get((place, item), []))):
            units = max(0, min(need, depth))
            offers[f"offer-{n}", item] = depth
            if units:
                steps.append(Step(f"buy {item} at {price}", 0, 0, {(f"offer-{n}", item): units}, {(place, item): units}, units * price))
            need -= units
    return steps, offers


def restored(works, could_all_sources, surplus, step_passes):
    if not works:
        return "unknown" if could_all_sources else "physically-short"
    if surplus < 0:
        return "draws-on-capital"
    return "growth-funded" if step_passes else "self-maintaining"


Week = collections.namedtuple("Week", "opening closing floors cash asks receipts bought given running debts losses reach plan growth deadline",
                              defaults=((), {}, {}, (), (), (0, 0, 0), {}, None, None, 1))
Paid = collections.namedtuple("Paid", "kind amount fair tie", defaults=(None, "none"))
Debt = collections.namedtuple("Debt", "amount due counted", defaults=(None, False))


def by_item(stock):
    held = collections.Counter()
    for (_, item), units in stock.items():
        held[item] += units
    return held


def old_amounts(week, floors):
    start, least = by_item(week.opening), by_item(floors)
    return {item: max(start[item], least[item]) for item in {*start, *least}}


def cheapest(offers, units):
    taken = []
    for spot, price, depth in sorted(offers, key=lambda offer: (offer[1], offer[0])):
        taken += [(spot, price, min(units, depth))] if units and depth else []
        units -= min(units, depth)
    return taken, units


def hopes(bid, place, units, asks):
    brings = costs = 0
    for _, ask, depth in sorted((spot != place, ask, depth) for spot, ask, depth in asks if ask):
        taken = min(depth, units)
        units, brings, costs = units - taken, brings + taken * bid, costs + taken * ask
    return 2 * brings < costs


def looked(place, at, bids, asks, trades):
    lowest = min((ask for spot, ask, _ in asks if spot == place), default=math.inf)
    paid = [(min(price, lowest), units) for spot, when, price, units, tied in trades if spot == place and at - 24 < when <= at and not tied]
    return sorted((offer for offer in bids + paid if not hopes(offer[0], place, offer[1], asks)), reverse=True)


def bring(offers, units):
    brings = 0
    for price, depth in offers:
        taken = min(units, depth)
        units, brings = units - taken, brings + taken * price
    return brings, units


def buy_back(week, floors):
    held, steps = collections.Counter(week.closing), []
    left = {spot: dict(asks) for spot, asks in week.asks.items()}

    def buy(spots, units):
        for spot, price, took in cheapest([(spot, price, depth) for spot in spots for price, depth in left.get(spot, {}).items()], units)[0]:
            left[spot][price] -= took
            held[spot] += took
            steps.append(Step(f"buy {len(steps)}", 0, 0, {}, {spot: took}, took * price))

    for spot, floor in sorted(floors.items()):
        buy([spot], max(0, floor - held[spot]))
    for item, units in sorted(old_amounts(week, floors).items()):
        buy(sorted({spot for spot in (*week.opening, *floors) if spot[1] == item}), max(0, units - by_item(held)[item]))
    return steps


def judged(week, floors):
    plan, need, now = buy_back(week, floors) if week.plan is None else week.plan, old_amounts(week, floors), by_item(week.closing)
    after = follow(week.closing, 0, plan, floors, week.deadline)
    if not after.works:
        most = lambda spot: week.closing.get(spot, 0) + sum(depth for _, depth in week.asks.get(spot, [])) + week.reach.get(spot, 0)
        return "unknown" if all(most(spot) >= floor for spot, floor in floors.items()) else "physically-short", None, None, None, None
    short = by_item({spot: max(0, floor - week.opening.get(spot, 0)) for spot, floor in floors.items()})
    came = {item: week.bought.get(item, (0, 0))[0] + week.given.get(item, 0) for item in need}
    gone = {item: by_item(week.opening)[item] + came[item] - now[item] + short[item] for item in need}
    cost, gifts = sum(step.pays for step in plan), 0
    for item, lot in week.bought.items():
        units, paid, fair = (*lot, lot[1])[:3]
        useful = min(units, gone[item])
        gone[item] -= useful
        spent = round_alone(paid * useful, units)
        cost += spent
        gifts += math.inf if fair is None else max(0, round_alone(fair * useful, units) - spent)
    for item, units in week.given.items():
        useful = min(units, gone[item])
        taken, lacking = cheapest([(spot, price, depth) for spot, asks in week.asks.items() if spot[1] == item for price, depth in asks], useful)
        gifts = math.inf if lacking else gifts + sum(price * took for _, price, took in taken)
    if sum(1 for loss in week.losses if loss) > 1:
        cost += max(0, round_alone(sum(week.losses), 3) - week.losses[-1])
    fair = lambda paid: min(paid.amount, paid.fair or 0)
    earned = sum(paid.amount if paid.tie == "none" else fair(paid) for paid in week.receipts if paid.kind == "customer")
    unsure = sum(paid.amount - fair(paid) for paid in week.receipts if paid.kind == "customer" and paid.tie == "unknown")
    support = sum(paid.amount - (fair(paid) if paid.kind == "customer" else 0) for paid in week.receipts if paid.kind == "support" or paid.tie == "friend")
    opening, closing, floor = week.cash
    near = [debt for debt in week.debts if debt.due is None or debt.due <= week.deadline]
    surplus = earned - sum(week.running) - cost - sum(debt.amount for debt in near if not debt.counted) - max(0, floor - opening)
    left = lowest = closing
    for _, amount in sorted([(step.start, step.pays) for step in plan] + [(debt.due or 0, debt.amount) for debt in near]):
        left -= amount
        lowest = min(lowest, left)
    back = all(by_item(after.stock)[item] >= units for item, units in need.items())
    low, high = surplus - gifts, surplus + unsure - (0 if gifts == math.inf else gifts)
    word = "draws-on-capital" if not back or high < 0 or lowest < floor else "unknown" if low < 0 else "self-maintaining"
    return word, low, high, lowest, surplus + support


def at_worst(sales, inputs):
    tied = lambda kind, paid, fair: min(paid, fair or 0) if kind in ("related", "unknown") else paid
    dear = lambda kind, paid, fair: max(paid, math.inf if fair is None else fair) if kind in ("related", "unpriced") else paid
    return sum(itertools.starmap(tied, sales)) - sum(itertools.starmap(dear, inputs))


def ways(line, item, lost):
    rest = tuple(at for at in line if at != item)
    clock = next((spot for spot, at in enumerate(rest) if at not in lost and at > item), len(rest))
    return [rest, *((*rest[:spot], item, *rest[spot:]) for spot in (range(1, len(rest) + 1) if item in lost else [clock]))]


def turned(line, item, alone, lost):
    rest, *others = ways(line, item, lost)
    if item not in alone:
        return rest
    before = alone[alone.index(item) - 1] if item in lost else None
    return others[0] if before is None else others[rest.index(before)] if before in rest else line


def in_rounds(answer, books, loose, lost=(), together=True):
    met, opened = [], [*loose, *lost]
    for line in (tuple(books), tuple(at for at in books if at not in opened)):
        while True:
            now, at_once = answer(line), line
            for item in opened:
                alone = min(ways(line, item, lost), key=answer)
                met.append(answer(alone))
                if answer(alone) < now:
                    at_once = turned(at_once, item, alone, lost)
            both = [second for one, other in itertools.combinations(opened, 2) for first in ways(line, one, lost) for second in ways(first, other, lost)]
            met.append(now)
            line = min([at_once, *both * together], key=answer)
            if answer(line) >= now:
                break
    return min(met)


def one_case(steps):
    units, held, made, gone, short = 0, 0, 0, 0, 0
    for kind, amount, credits in steps:
        if kind == "in":
            units, held = units + amount, held + credits
            continue
        leaves = max(units - amount, 0) if kind == "count" else amount
        cost = round_alone(held * min(leaves, units), units) if units else 0
        short += max(leaves - units, 0)
        units, held = amount if kind == "count" else max(units - leaves, 0), held - cost
        made += (credits - cost) * (kind == "out")
        gone += cost * (kind == "count")
    return made - gone, made, short


def widest(moments, without):
    cases = [without, *([case for case in moments if not case[2]] or moments)]
    return min(low for low, _, _ in cases), max(high for _, high, _ in cases)


def every_line(books, loose, lost=()):
    lines = {tuple(at for at in books if at not in lost and at not in out) for many in range(len(loose) + 1) for out in itertools.combinations(loose, many)}
    for item in lost:
        lines = {way for line in lines for way in ways(line, item, lost)}
    return lines


def one_pool(steps, line):
    units, held, made = 0, 0, 0
    for at in line:
        kind, amount, paid, counts = steps[at]
        cost = paid if kind == "in" else round_alone(held * amount, units)
        units, held = (units + amount, held + paid) if kind == "in" else (units - amount, held - cost)
        made += (paid - cost) * (kind == "out" and counts)
    return made


def counted_pool(steps, line, seen):
    units, held, made, purse, gone, found = 0, 0, 0, 0, 0, 0
    for at in line:
        if at in seen:
            goods, money = seen[at]
            cost = round_alone(held * max(units - goods, 0), units) if units else 0
            gone, found = gone + cost + max(purse - money, 0), found + max(money - purse, 0)
            units, held, purse = goods, held - cost, money
            continue
        kind, amount, paid, counts = steps[at]
        cost = paid if kind == "in" else round_alone(held * min(amount, units), units) if units else 0
        units, held = (units + amount, held + paid) if kind == "in" else (max(units - amount, 0), held - cost)
        purse += paid if kind == "out" else -paid
        made += (paid - cost) * (kind == "out" and counts)
    return made - gone, made + found


def revised(versions):
    seen, possible = set(), [0]
    for amount, records in versions:
        shown = records if amount else records - seen
        possible = [amount] if shown else [*possible, amount]
        seen |= records
    return min(possible), possible[-1], max(possible)


def for_use(ask, independent=0, related=0, unknown=0, own=0, brought=0, opening=0):
    gave = independent + related + unknown + own
    cost = gave + brought + opening
    worth = cost - related - brought if ask is None else max(min(cost, ask), independent)
    return worth, min(cost - worth, gave - independent)


def continued(week):
    now = judged(week, week.floors)
    if now[0] == "self-maintaining" and week.growth:
        larger = {spot: week.floors.get(spot, 0) + week.growth.get(spot, 0) for spot in {*week.floors, *week.growth}}
        if judged(week._replace(plan=None), larger)[0] == "self-maintaining":
            return "growth-funded", *now[1:]
    return now


class Shelves:
    def __init__(self, held, idle=7, holds=()):
        self.held, self.idle = {place: [*goods, 0] for place, goods in held.items()}, idle
        self.left, self.freight, self.holds = [], 0, holds

    def buy(self, place, units, cost):
        stock, worth, added = self.held[place]
        self.held[place] = [stock + units, worth + cost, added]

    def trip(self, day, source, target, units, cost):
        stock, worth, added = self.held[source]
        moved, rest = share(worth, [units, stock - units])
        came, stays = share(added, [units, stock - units])
        self.held[source] = [stock - units, rest, stays]
        if source not in self.holds:
            self.left.append([day, source, units, moved])
        back, before = 0, 0
        for lot in self.left:
            took = min(lot[2], units - back) if lot[1] == target and day - lot[0] <= self.idle else 0
            if took:
                part, lot[3] = share(lot[3], [took, lot[2] - took])
                lot[2], back, before = lot[2] - took, back + took, before + part
        above = max(0, share(moved + cost, [back, units - back])[0] - before)
        freight = min(above, share(came + cost, [back, units - back])[0])
        self.freight += freight
        self.held[target] = [have + more for have, more in zip(self.held[target], (units, moved + cost - freight, came + cost - freight))]


def by_price(amount, worth, rest):
    whole = sum(worth.values())
    if whole and (not rest or amount <= whole):
        return {**dict(zip(worth, share(amount, list(worth.values())))), **dict.fromkeys(rest)}
    return {**worth, **dict(zip(rest, share(amount - whole, list(rest.values()))))}


def repeats(past, now):
    return sum(before != 0 and before * now >= 0 and 10 * abs(before) >= abs(now) for before in past) > 1


def one_time(costs):
    rare = {line: amounts for line, amounts in costs.items() if not repeats(amounts[:3], amounts[3])}
    *past, now = [sum(amounts[period] for amounts in rare.values()) for period in range(4)]
    return [] if repeats(past, now) else [line for line, amounts in rare.items() if amounts[3]]


def runs_from(last, due=None):
    return last if due is None else min(due, last + 30)


def last_word(began, payments):
    return max([began, *(day for day, paid, due in payments if paid >= due)])


def loan_ages(dealings, limit=7):
    claims, returned = [], []
    for day, amount in sorted(dealings):
        if amount > 0:
            claims.append([day, day, amount])
        rest = max(0, -amount)
        for claim in sorted(claims, key=lambda c: c[1]):
            took = min(claim[2], rest)
            if took:
                claim[2], rest = claim[2] - took, rest - took
                returned.append([day, claim[1], took])
        for paid in returned:
            for claim in list(claims):
                took = min(claim[2], paid[2]) if abs(paid[0] - claim[0]) <= limit and paid[1] < claim[1] else 0
                if took:
                    claim[2], paid[2] = claim[2] - took, paid[2] - took
                    claims.append([claim[0], paid[1], took])
    ages = collections.Counter()
    for _, since, amount in claims:
        ages[since] += amount
    return dict(sorted((+ages).items()))


def kind_on(when, kind, begins, ends=math.inf, near=7):
    if begins <= when < ends:
        return "related"
    return "unknown" if 0 < begins - when <= near or 0 <= when - ends < near else kind


def kind_of(said, record=None):
    return "unknown" if said is None or said == "independent" and record is None else said


def normal_runs(said, before, done):
    return max(said, -(-sum(before) // len(before)) if before else 0, done)


def dated(earliest, latest, shown, later):
    return max([earliest, *shown]), min([latest, *(joined - 1 for joined in later if joined not in shown)])


def undone(cost, sold, back=None):
    joined = back is None
    return {"stock": cost, "result": 0 if joined else sold - back, "paid in": sold if joined else 0}


def to_and_fro(stock, deals, outsider=True, limit=7):
    shelf, waiting, sold, result = {place: list(held) for place, held in stock.items()}, [], 0, 0
    for day, way, units, price, place, *docked in sorted(deals, key=lambda deal: (deal[0], deal[1] == "out")):
        held, station, found, new = shelf.setdefault(place, [0, 0]), docked[0] if docked else place, [], units
        for old in waiting:
            part = min(new, old["units"])
            if old["way"] == way or not part or day - old["day"] > limit or outsider and None not in (old["station"], station) and old["station"] != station:
                continue
            found.append((old, part))
            new -= part
        again, price = share(price, [units - new, new])
        result += again if way == "out" else -again
        for old, part in found:
            old["units"] -= part
            (first, old["price"]), (cost, old["cost"]) = share(old["price"], [part, old["units"]]), share(old["cost"], [part, old["units"]])
            if way == "in":
                held[0], held[1] = held[0] + part, held[1] + cost
                sold, result = sold - first, result + cost
            else:
                cost = held[1] if part == held[0] else min(first, held[1])
                held[0], held[1] = held[0] - part, held[1] - cost
                result -= cost
        if not new:
            continue
        cost = price if way == "in" else share(held[1], [new, held[0] - new])[0]
        held[0], held[1] = (held[0] + new, held[1] + cost) if way == "in" else (held[0] - new, held[1] - cost)
        sold, result = (sold, result) if way == "in" else (sold + price, result + price - cost)
        waiting.append({"day": day, "way": way, "units": new, "price": price, "cost": cost, "station": station})
    return {"sold": sold, "result": result, "shelf": {place: tuple(held) for place, held in shelf.items()}}


def traced(steps):
    pool, sold, lost, own = {}, collections.Counter(), collections.Counter(), collections.Counter()
    for kind, purpose, amount in steps:
        if kind == "in":
            pool[purpose] = pool.get(purpose, 0) + amount
            continue
        parts = dict(zip(pool, share(amount, list(pool.values()))))
        pool = {origin: held - parts[origin] for origin, held in pool.items()}
        for origin, part in parts.items():
            if kind == "sold":
                sold[purpose] += part
            else:
                lost[purpose or origin] += part
                own[origin] += part
    return pool, sold, lost, own


def told(rows):
    moved = collections.Counter()
    for row in rows:
        moved.update(row["moved"])
    return {cell: amount for cell, amount in moved.items() if amount}, {row["other"] for row in rows}, max(row["time"] for row in rows)


def beside(log, entries, private=()):
    head = {name: name for name in [*log, *(name for entry in entries for name in entry["names"])]}

    def first(name):
        while head[name] != name:
            name = head[name]
        return name

    for entry in entries:
        for name in entry["names"]:
            head[first(name)] = first(entry["names"][0])
    sides = collections.defaultdict(lambda: ([], []))
    for name in log:
        sides[first(name)][0].append(name)
    for entry in entries:
        sides[first(entry["names"][0])][1].append(entry)
    differs, alone = {}, []
    for records, named in sides.values():
        if not named:
            alone += [name for name in records if name not in private]
        elif records:
            fields = zip(("amount, item or place", "other side", "time"), told([log[name] for name in records]), told(named))
            wrong = [field for field, shown, said in fields if shown != said]
            if wrong:
                differs[tuple(sorted(records))] = wrong
    return differs, sorted(alone), [at for at, entry in enumerate(entries) if any(name not in log for name in entry["names"])]


def holes(balances, records, length):
    return [day for day, (here, there) in enumerate(itertools.pairwise(balances))
            if here + sum(amount for time, amount in records if day * length < time <= (day + 1) * length) != there]


def with_loose_ends(margin, loose):
    worst, best = (margin + sum(end(0, gain) for gain in loose) for end in (min, max))
    return "pays" if worst >= 0 else "costs" if best < 0 else "unknown"


def shares_of_a_holder(paid, paid_in):
    distributed = min(paid, paid_in)
    return paid - distributed, distributed


def periods_paid(lowest, gap):
    return None if gap <= 0 else 0 if lowest < 0 else 1 + lowest // gap


def paid_from_capital(earned, distributed):
    return max(0, distributed - max(0, earned))


class Text(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = STANDARD.read_text()
        cls.text = body(STANDARD)
        cls.rules, cls.titles, cls.states = {}, {}, {}
        current, century = None, None
        for line in cls.text.split("\n"):
            m = re.match(r"#{2,4} (\d+(?:\.\d+)?|Annex [A-Z]) · (.+)$", line)
            if m:
                current = m.group(1)
                if current in cls.rules:
                    raise ValueError(f"{current} is defined twice")
                cls.rules[current] = []
                cls.titles[current] = line.lstrip("#").strip()
                if re.fullmatch(r"\d+00", current):
                    century = current
                elif century and century in cls.states and not current.startswith("Annex"):
                    cls.states[current] = cls.states[century]
            elif re.match(r"## ", line):
                current = None
            if current:
                cls.rules[current].append(line)
                if re.match(r"\*(New in 0\.3|Changed in 0\.3|As in 0\.2)", line):
                    cls.states[current] = line.strip("*")
        cls.rules = {k: "\n".join(v) for k, v in cls.rules.items()}
        cls.front = cls.text[:cls.text.index("\n## 100 ")]

    def numbered(self, rule):
        return [int(n) for n in re.findall(r"^(\d+)\. ", self.rules[rule], flags=re.M)]

    def words(self, rule):
        return plain(self.front if rule == "front" else self.rules[rule])

    def has(self, rule, *fragments):
        for fragment in fragments:
            self.assertIn(fragment, self.words(rule), f"{rule}: {fragment}")

    def row(self, rule, *parts):
        wanted = "| " + " | ".join(str(p) for p in parts) + " |"
        self.assertIn(wanted.replace("|  |", "| |").replace("|  |", "| |"), self.words(rule), rule)

    def drawn(self, *fragments):
        for fragment in fragments:
            self.assertIn(fragment, self.raw)


class Numbers(Text):
    def test_every_sum_is_true(self):
        seen = 0
        for path in (STANDARD, GAPS, RATIONALE):
            for line in body(path).split("\n"):
                pieces = cells(plain(line)) if line.startswith("|") else [plain(line)]
                for piece in pieces:
                    read = sum(len(sides) - 1 for _, sides in sums(piece))
                    self.assertGreaterEqual(read, len(re.findall(r"[\d)%⁰-⁹](?: [a-z]+)? [=≤] [+−(]?\d", piece)), piece)
                    for chunk, sides in sums(piece):
                        seen += 1
                        results = [value(s) for s in sides]
                        if "≤" in chunk:
                            self.assertLessEqual(results[0], results[-1], chunk)
                        else:
                            self.assertEqual(len(set(results)), 1, f"{chunk} in: {line}")
                    for left, rounded in re.findall(rf"((?:{NUMBER}|[+×÷() ])+), so (\d+)", piece):
                        seen += 1
                        self.assertEqual(math.ceil(value(left)), int(rounded), piece)
        self.assertGreater(seen, 130)

    def test_every_row_gives_its_result(self):
        seen = 0
        for path in (STANDARD, GAPS, RATIONALE):
            for _, rows in tables(body(path)):
                for row in rows:
                    for left, right in zip(row, row[1:]):
                        found = expression(left.rsplit(": ", 1)[-1])
                        if found and number(right) is not None:
                            seen += 1
                            self.assertEqual(value(found), number(right), row)
        self.assertGreaterEqual(seen, 25)

    def test_every_total_is_the_sum_of_its_column(self):
        seen = 0
        for head, rows in tables(self.text):
            label = rows[-1][0]
            if label not in ("Total", "Together"):
                continue
            for column in range(1, len(head)):
                parts = [number(r[column]) for r in rows[:-1] if column < len(r)]
                total = number(rows[-1][column]) if column < len(rows[-1]) else None
                if total is not None and all(p is not None for p in parts):
                    seen += 1
                    self.assertEqual(sum(parts), total, head)
        self.assertGreaterEqual(seen, 4)

    def test_a_blank_line_ends_every_block(self):
        kinds = (("table", r"\|"), ("heading", "#"), ("quote", ">"), ("item", r"\d+\. |[-*] "), ("link", r"\[[\d.]+\]: "), ("tag", "</?[a-z]"), ("fence", "```"))
        for path in (STANDARD, GAPS, RATIONALE):
            above, drawing = "", False
            for line in path.read_text().split("\n"):
                kind = next((name for name, start in kinds if re.match(start, line)), "text") if line else ""
                if not drawing:
                    self.assertTrue(not above or not kind or kind == above and kind not in ("heading", "tag"), f"{path.name}: no blank line before {line[:80]}")
                drawing ^= kind == "fence"
                above = "" if drawing else kind

    def test_a_fold_holds_what_its_title_says(self):
        titled, seen = re.compile(r"^> \*\*Example, ([^*]+)\.\*\*", re.M), 0
        for path in (STANDARD, GAPS, RATIONALE):
            whole = body(path)
            folds = re.findall(r"^<details(?: open)?><summary>(.*?)</summary>\n\n(.*?)\n\n</details>$", whole, re.M | re.S)
            self.assertEqual([len(folds)] * 2, [whole.count("<details"), whole.count("</details>")])
            for title, inside in folds:
                named, cases = re.sub("</?b>", "", title), titled.findall(inside)
                many = re.search(r"\b(\d+) (more cases|cases|codes|more rows|rows)\b", named)
                if many:
                    seen += 1
                    self.assertEqual(int(many.group(1)), len(cases) if "cases" in many.group(2) else len(tables(inside)[0][1]), named)
                if "all settled" in named:
                    self.assertEqual({row[-1] for row in tables(inside)[0][1]}, {"settled"})
                if "more cases" in named:
                    self.assertEqual(named.split(": ", 1)[1], ", ".join(cases))
        self.assertGreaterEqual(seen, 19)

    def test_every_case_stands_in_the_table_in_front_of_the_folds(self):
        for rule, head, columns in (("607", "It looks like", (1, 2)), ("805", "What is judged", (1, 2, 3))):
            told = {title.lower(): text for title, text in re.findall(r"^> \*\*Example, ([^*]+)\.\*\* (.*)$", self.rules[rule], re.M)}
            rows = next(rows for heads, rows in tables(self.rules[rule]) if head in heads)
            self.assertEqual([row[0].lower() for row in rows], list(told))
            for row in rows:
                for amount in (found for column in columns for found in re.findall(r"−?\d+(?:[.,]\d+)*", row[column])):
                    self.assertRegex(told[row[0].lower()], rf"(?<![\d.,]){re.escape(amount)}(?![\d.,]*\d)", row)

    def test_first_columns_count_up(self):
        seen = 0
        for path in (STANDARD, GAPS, RATIONALE):
            for head, rows in tables(body(path)):
                if head[0] in ("", "Step") and rows[0][0] == "1":
                    seen += 1
                    self.assertEqual([r[0] for r in rows], [str(n + 1) for n in range(len(rows))], head)
        self.assertGreaterEqual(seen, 3)
        for anchor, label in re.findall(r'<a id="r(\d+)"></a>(\d+)', self.text):
            self.assertEqual(anchor, label)


class Examples(Text):
    def test_the_first_decision(self):
        cash, stock, each, used, sales = 100, 10, 10, 4, 52
        cost, left = used * each, cash + sales
        gain, worth = sales - cost, cash + stock * each
        self.drawn(f'["Start<br/>{cash} cr of cash<br/>{stock} water at {each} cr"]', f'"{used} guests pay {sales} cr<br/>and use {used} water"',
                   f'["Close<br/>{left} cr of cash<br/>{stock - used} water"]', f'"{used} water arrive<br/>before the next run"',
                   f'["The same again:<br/>{stock} water"]', f'"{used + 1} water arrive"')
        self.row("front", "Unrestricted cash, cr", cash, up(sales), left)
        self.row("front", "Water, units", stock, up(-used), stock - used)
        self.row("front", "Water at cost, cr", stock * each, up(-cost), stock * each - cost)
        self.row("front", "Net assets, cr", worth, up(gain), worth + gain)
        self.has("front", f"Move {sales} from service revenue to cash. Move {cost} from the stock of water to supplies used. "
                 f"Profit is {sales} − {cost} = {gain} cr.")
        answers = {
            14: f"No. Even four use {used * 14 - sales} cr of opening cash.", 13: "No. The station can stand still.",
            12: f"No. Retain {sales - used * 12} cr.", 10: f"Yes. Pay 10 more and retain {sales - used * 10 - 10} cr.",
        }
        for price, answer in answers.items():
            spare = sales - used * price
            self.assertEqual("Yes" in answer, spare >= price)
            self.row("front", f"Five at {price} cr", used * price, left - used * price, up(spare), answer)
        self.row("front", "Three at 8 cr, no other source", "Not possible", "n/a", "n/a", "One unit short even with ample cash.")
        paid, kept = used * 14, left - used * 14
        self.row("front", f"Why {gain} cr of profit are not enough at 14 cr", "cr")
        self.row("front", "Profit", gain)
        self.row("front", "Water used, at its old cost", up(cost))
        self.row("front", f"New water, {used} at 14 cr", up(-paid))
        self.row("front", f"Left of the receipts: {gain} + {cost} − {paid}", up(sales - paid))
        self.has("front", f"{kept} of cash and {stock * each - cost + paid} of stock are still {kept} + {stock * each - cost + paid} = {worth + gain}.",
                 "At 10 cr the fifth service is funded.")

    def test_101_leaving(self):
        ship, cash = 80, 12
        self.has("101", f"a ship carried at {ship} cr and {cash} cr of cash. The distribution is {ship} + {cash} = {ship + cash} cr.")

    def test_101_everybody_on_the_roster_has_a_place(self):
        roster, inside = 12, 9
        left_out = roster - inside
        self.has("101", f"{roster} names stand on Lantern's public roster. {inside} are inside. {left_out} keep what they earn and stand on the list: {inside} + {left_out} = {roster}.")
        self.row("1109", "Who runs which pilot", "That the boundary is complete", "The roster. Everybody on it is inside or listed as left out ([101] (5))")

    def test_805_a_sale_on_own_money(self):
        lent, price, cost, less = 500, 500, 80, 100
        gain = price - cost
        self.has("805", f"On day 1 Lantern lends Vega {lent} cr, and on day 3 Vega pays {price} cr for plates that cost {cost} cr. The cash is as before, and the books show {price} − {cost} = {up(gain)} cr. "
                 f"Vega is independent, so no other row fits. At worst it paid with Lantern's own money. The sale brought nothing, the loan does not come back, and {gain} − {min(price, lent)} = {up(gain - min(price, lent))} cr. "
                 f"With a loan of {less} cr it would be {gain} − {less} = {up(gain - min(price, less))} cr, and the answer would stand.")
        self.assertTrue(gain - min(price, lent) < 0 <= gain - min(price, less))
        self.row("805", "A customer that the game does not run holds money of the group at the close, or gets some by the cutoff: a loan, an advance, or what the group paid for a right or a share",
                 "What it paid since it got that money, and within the idle limit ([318]) before that, came out of it, up to its sum and the earliest sale first. These sales brought that much less, and that money does not come back",
                 "It paid with money of its own")

    def test_805_a_customer_on_aid(self):
        aid, price, cost = 500, 500, 80
        shown, back = {"shop": price - cost, "recruiting": -aid}, min(aid, price)
        worst = {"shop": shown["shop"] - back, "recruiting": shown["recruiting"] + back}
        self.assertEqual([sum(shown.values()), worst], [-cost, {"shop": -80, "recruiting": 0}])
        self.assertEqual(sum(worst.values()), sum(shown.values()))
        self.has("805", f"The recruiting officer gives a newcomer {aid} cr. Two days later the newcomer pays the shop {price} cr for plates that cost {cost} cr. The shop shows {price} − {cost} = {up(shown['shop'])} cr. "
                 f"At worst it was the group's own money that came back: {shown['shop']} − {back} = {up(worst['shop'])} cr for the shop, and no cost for recruiting. The group gave plates away for {cost} cr either way.")
        self.row("805", "Aid in credits to a customer that the game does not run, less than the idle limit ([318]) before or after it paid for something",
                 "It paid with that money, up to its sum and the earliest sale first. These sales brought that much less, and so much of the aid cost nothing", "It paid with money of its own")

    def test_805_owes_more_than_it_ever_paid(self):
        price, cost, before = 500, 80, 5
        shown = price - cost
        lost = lambda owed, *paid: owed if owed > sum(paid) else 0
        self.assertEqual([lost(price, before), lost(price, price), lost(price, 300, 200), lost(50, 200)], [price, 0, 0, 0])
        self.has("301", "The amount is fixed, and it is paid or owed.", "Whether what is owed will come is no part of the test: [805] asks it.")
        self.has("805", f"On the last day the shop sells Vega plates that cost {cost} cr for {price} cr, payable in a week. Before that Vega had bought water for {before} cr. The books show {price} − {cost} = {up(shown)} cr. "
                 f"A payment of {before} cr says nothing about {price} cr. At worst nothing comes, and {shown} − {price} = {up(shown - price)} cr. Had Vega paid {price} cr for other goods, at once or in parts, the answer would stand. What it paid on an old bill of the opening counts too.")
        self.row("805", "What an independent party owes for sales and has not paid by the cutoff, if the game does not enforce it and it is more than all that the party has paid for sales by then", "It never comes, and these sales brought nothing", "All of it comes")

    def test_805_dear_both_ways(self):
        cost, price, bid, paid, ask = 80, 200, 50, 240, 100
        shown, theirs, ours = price - cost, price - bid, paid - ask
        fro = min(theirs, ours)
        self.assertEqual([fro, shown - fro, paid - fro], [ours, bid - cost + theirs - ours, ask])
        self.has("805", f"The shop sells Vega plates that cost {cost} cr for {price} cr. Others bid {bid} cr for them. Two days later Lantern buys a hauler from Vega for {paid} cr, while others ask {ask} cr. The books show {price} − {cost} = {up(shown)} cr. "
                 f"Vega paid {price} − {bid} = {theirs} cr too much, and Lantern {paid} − {ask} = {ours} cr. At worst the smaller sum only went to and fro: {shown} − {fro} = {up(shown - fro)} cr, and the hauler has cost {paid} − {fro} = {paid - fro} cr.")
        self.row("805", "Dear both ways: an independent party paid the group more than others bid ([403]), or gave it something for nothing, and less than the idle limit ([318]) before or after, the group paid it more than others ask",
                 "The smaller of the two excesses only went to and fro, the earliest sale first. The sale or the gift brought that much less, and what was bought cost that much less. A thing without an independent price is printed as \"price not tested\"", "Both were agreed apart")
        self.has("317", "Two prices that are too high pay for each other, and both sides show a profit. [805] tests that.")

    def test_805_a_friend_owes_for_what_is_back(self):
        cost, price, back = 80, 100, 60
        shown, worst, given = undone(cost, price, back)["result"], undone(cost, 0, back)["result"], undone(cost, 0)["result"]
        self.assertEqual([shown - price, given], [worst, 0])
        self.has("805", f"A friend takes 10 crates that cost {cost} cr for {price} cr, payable later. Two days later the group buys them back for {back} cr. "
                 f"The sale is undone ([317] (6)), and the difference is a gain: {price} − {back} = {up(shown)} cr. "
                 f"At worst the friend never pays. Then the group gave {back} cr for its own crates, and {shown} − {price} = {up(worst)} cr.")
        self.row("805", "What a related or unknown party owes the group or holds for it, as far as nothing came by the cutoff",
                 "It never comes. If it arose in what is judged, it is a loss there: a sale brought nothing, even if the goods are back, and a loan or an advance was a gift", "All of it comes")

    def test_805_one_claim_and_two_purposes(self):
        cost, price, back, units, again = 80, 100, 30, 10, 5
        (returned, stays), (kept, gone) = share(price, [again, units - again]), share(cost, [again, units - again])
        shop, order = stays - gone, undone(kept, returned, back)["result"]
        lost, trip = shop - price, undone(kept, returned, returned)["result"]
        self.assertEqual([shop + order, lost + order], [undone(cost, price, back)["result"] - gone, back - price])
        self.assertEqual([lost, trip], [-90, 0])
        self.has("805", f"The shop sells a friend {units} crates that cost {cost} cr for {price} cr, payable later. Two days later an order buys {again} of them back for {back} cr. "
                 f"The books show {stays} − {gone} = {up(shop)} cr for the shop and {returned} − {back} = {up(order)} cr for the order. At worst the friend never pays. "
                 f"The claim began with the shop, so the shop loses all of it, as it would if somebody gave it up ([607] (5)): {shop} − {price} = {up(lost)} cr. "
                 "The order gained by the two prices of a friend, so at worst it gained nothing ([607] (10)).")

    def test_805_a_loan_to_a_friend(self):
        earns, lent = 20, 80
        worst = lambda before: earns - (0 if before else lent)
        self.assertEqual([worst(False), worst(True)], [-60, 20])
        self.has("805", f"The shop earns {earns} cr and lends a friend {lent} cr. At worst the friend never pays, so the loan was a gift: {earns} − {lent} = {up(worst(False))} cr. "
                 "The verdict of the shop is unknown. A report that begins after the loan tests it by [318], like any claim.")

    def test_101_a_tie_has_two_ends(self):
        self.row("101", "related", "Outside, but with a tie: shares an operator, an officer or the public roster with the group, has a right to part of what is left in it, or passes goods on to someone who does. "
                 "The same if the group has a right to part of what is left in them", "Count, on their own line. Never set a price ([403])")

    def test_101_the_end_of_a_group(self):
        workshop, people, each = 40, 3, 30
        cash = people * each
        self.has("101", f"Lantern ends with {cash} cr of cash and a workshop carried at {workshop} cr. The station takes the workshop back: a loss of {workshop} cr. "
                 f"Three members share the cash, {people} × {each} = {cash} cr. Net assets were {cash} + {workshop} = {cash + workshop} cr, "
                 f"and {cash + workshop} − {workshop} − {cash} = {cash + workshop - workshop - cash} are left.")

    def test_102_goods_with_a_friend(self):
        cost = 30
        self.has("102", f"Lantern leaves 20 plates that cost {cost} cr", f"Stock stays {cost} cr: 0 free and {cost} with others.")

    def test_103_side_by_side(self):
        guests, result, hours, spent, dollars = 4, 1800, Fraction(2), 40000, 60
        self.assertEqual(result, 6000 - 4200)
        self.row("103", "guest-water, one week, 4 guests", "Total", "Per guest")
        self.row("103", "Result", f"{cr(result)} cr", f"{exact(result // guests)} cr")
        self.row("103", "Pilot time", f"{hours} h", f"{float(hours / guests)} h")
        self.row("103", "Tokens", f"{spent:,}", f"{spent // guests:,}")
        self.row("103", "Operator cost", f"{exact(dollars)} USD", f"{exact(dollars // guests)} USD")

    def test_103_1_a_recipe(self):
        ore, fuel = 30, 6
        self.row("103.1", "Ore", "In the job", "Made into something", "3 ore")
        self.row("103.1", "Plate", "Made", "Shelf at Foundry", "1 plate")
        self.row("103.1", "Cost of ore and of fuel", "Work in progress", "Stock of plates", f"{ore} + {fuel} = {ore + fuel} cr")

    def test_101_shares_of_others(self):
        net, shares, held = 130, 100, 30
        theirs = Fraction(net * held, shares)
        self.has("101", f"Lantern has net assets of {net} cr and {shares} shares. Vega holds {held} of them: {net} × {held} ÷ {shares} = {theirs} cr. "
                 f"The group and its members have the other {net} − {theirs} = {net - theirs} cr.")

    def test_101_a_part_for_the_whole(self):
        aurora, borealis, lantern = 40, 30, -100
        self.has("101", f"A report on Aurora alone shows a result of {aurora} cr. {borealis} cr of it were earned from Borealis, so {aurora} − {borealis} = {aurora - borealis} cr "
                 f"are left without friends. Lantern as a whole lost {-lantern} cr. The report prints all three.",
                 "It treats the rest of the group as related, and prints the result and the net assets of the whole beside its own.")

    def test_101_a_later_friend(self):
        gave, given, late, soon = 5, 3, 12, 9
        self.assertEqual([kind_on(given, "independent", joins) for joins in (late, soon, given)], ["independent", "unknown", "related"])
        self.assertEqual([kind_on(when, "independent", 20, 30) for when in (12, 13, 19, 20, 29, 30, 36, 37)],
                         ["independent", "unknown", "unknown", "related", "related", "unknown", "unknown", "independent"])
        self.has("101", f"`pilot-7` is independent, gives Lantern {gave} cr on day {given} and joins on day {late}. That is {late} − {given} = {late - given} days later, so the {gave} cr stay support. "
                 f"Had the pilot joined on day {soon}, only {soon} − {given} = {soon - given} days later, nobody could tell. The kind on day {given} would be `unknown`, and the {gave} cr a contribution ([312]).".replace("`", ""),
                 "everybody in the 7 days before a tie begins and after it ends")
        self.has("312", "From an owner, a related or an unknown party: a contribution,")

    def test_101_a_word_is_no_record(self):
        self.assertEqual([kind_of(None), kind_of("independent"), kind_of("independent", "roster-1"), kind_of("related"), kind_of("autonomous")],
                         ["unknown", "unknown", "independent", "related", "autonomous"])
        self.has("101", "So is one that is called independent, autonomous or authority without a record that shows it", "its own faction on a public roster, or its trades with others")

    def test_101_private_after_the_fact(self):
        paid, bad, good = 60, 45, 75
        self.has("101", f"pilot-2 buys ore for {paid} cr, sells it for {bad} cr and then calls the deal private. No earlier record says so, so {bad} − {paid} = {up(bad - paid)} cr are Lantern's. "
                 f"Had the ore brought {good} cr, the gain of {good} − {paid} = {good - paid} cr would be Lantern's too.",
                 "is outside only if a record from before the deal says so")

    def test_104_a_loss_in_advance(self):
        earned, aside = [20, 0], 8
        shown = [earned[0] - aside, earned[1] + aside]
        self.assertEqual(sum(shown), sum(earned))
        self.has("104", f"Week 1 earns {earned[0]} cr and books {aside} cr for raids that have not happened. It shows {earned[0]} − {aside} = {shown[0]} cr. "
                 f"Week 2 earns nothing, takes the {aside} cr back and shows {shown[1]} cr. In fact it was {earned[0]} cr and nothing.")
        self.row("805", "Write-off above what its rule said at that moment, or a cost for what has not happened ([104] (7))", "It stays", "It is taken back")

    def test_103_2_rounding(self):
        amount, weights = 1005, [6, 1, 1, 2]
        parts = share(amount, weights)
        reached = [Fraction(amount * sum(weights[:i + 1]), sum(weights)) for i in range(4)]
        self.row("103.2", f"Share {amount:,} centi-cr over", *weights, "Sum")
        self.row("103.2", "Running total, exact", *[f"{float(r):,g}" for r in reached], "")
        self.row("103.2", "Running total, rounded", *[f"{sum(parts[:i + 1]):,}" for i in range(4)], "")
        self.row("103.2", "Part", *parts, f"{amount:,}")
        first, second = share(5, [1, 1])
        self.has("103.2", f"Two units cost 5 centi-cr. The first to leave takes {first} and the second takes {second}. {first} + {second} = 5.")

    def test_103_2_kinds_of_cost(self):
        cost = {"fuel": 3, "fees": 3}
        whole, names = sum(cost.values()), sorted(cost)
        [taken, _] = share(whole, [1, 1])
        parts, alone = dict(zip(names, share(taken, [cost[name] for name in names]))), [share(kind, [1, 1])[0] for kind in cost.values()]
        self.has("103.2", f"A job has cost {cost['fuel']} centi-cr of fuel and {cost['fees']} of fees. Half of what it makes is done and takes {whole} ÷ 2 = {taken} centi-cr. "
                 f"\"Fees\" comes first by name, so these are {parts['fees']} of fees and {parts['fuel']} of fuel. Rounded kind by kind it would take {alone[0]} + {alone[1]} = {sum(alone)}.",
                 "Where no order is given, sort by name.")
        chance = random.Random(1032)
        for _ in range(500):
            kinds, units = [chance.randrange(0, 40) for _ in range(chance.randrange(1, 6))], chance.randrange(1, 30)
            whole = sum(kinds)
            while units and sum(kinds):
                out = chance.randrange(1, units + 1)
                [taken, _] = share(sum(kinds), [out, units - out])
                parts = share(taken, kinds)
                self.assertTrue(sum(parts) == taken and all(0 <= part <= kind for part, kind in zip(parts, kinds)))
                kinds, units, whole = [kind - part for kind, part in zip(kinds, parts)], units - out, whole - taken
            self.assertEqual((sum(kinds), whole), (0, 0))

    def test_103_2_a_test_compares_whole_amounts(self):
        part, whole = 33, 100
        in_full = 3 * part >= whole
        rounded = round_alone(100 * part, whole) >= round_alone(100, 3)
        self.assertEqual((in_full, rounded), (False, True))
        self.has("103.2", f"Is {part} cr at least a third of {whole} cr? 3 × {part} = {3 * part} and not {whole}, so no. "
                 f"Rounded to {round_alone(100, 3)} % the two would look the same.", "multiplies whole amounts")

    def test_103_rounding_loses_nothing(self):
        draw = random.Random(103)
        for _ in range(3000):
            weights = [draw.choice((0, 1, 2, draw.randrange(1, 10**6))) for _ in range(draw.randrange(1, 9))]
            if not sum(weights):
                continue
            amount = draw.randrange(0, 10**9)
            parts = share(amount, weights)
            self.assertEqual(sum(parts), amount)
            self.assertTrue(all(p >= 0 for p in parts))
            self.assertTrue(all(p == 0 for p, w in zip(parts, weights) if w == 0))
            if amount <= sum(weights):
                self.assertTrue(all(p <= w for p, w in zip(parts, weights)))
            for p, w in zip(parts, weights):
                self.assertLessEqual(abs(Fraction(amount * w, sum(weights)) - p), 1)

    def test_103_withdrawals_empty_a_pool_exactly(self):
        draw = random.Random(303)
        for _ in range(1000):
            units, cost = draw.randrange(1, 500), draw.randrange(0, 10**6)
            unpriced = draw.randrange(0, units + 1)
            first, carried = cost, unpriced
            while units:
                out = draw.randrange(1, units + 1)
                gone, cost = share(cost, [out, units - out])
                blind, unpriced = share(unpriced, [out, units - out])
                self.assertLessEqual(blind, out)
                units, first, carried = units - out, first - gone, carried - blind
            self.assertEqual((cost, unpriced, first, carried), (0, 0, 0, 0))

    def test_105_income_is_not_every_receipt(self):
        sale, bonus, loan, own, dark = 52, 5, 20, 15, 8
        total = sale + bonus + loan + own + dark
        self.row("105", f"{total} cr reach the treasury", "cr", "What it is")
        for name, amount, kind in (("Guests pay for water served", sale, "Revenue"), ("The Galactic Reserve adds a supply bonus", bonus, "Support"),
                                   ("Vega lends", loan, "Debt"), ("Moved from the wallet of pilot-1", own, "Own transfer"), ("Nobody knows", dark, "Unexplained")):
            self.row("105", name, amount, kind)
        self.row("105", "Total", total, "")
        self.has("105", f"Earned: {sale}. Income with support: {sale} + {bonus} = {sale + bonus}. New money for the group: {total} − {own} = {total - own}.")

    def test_106_a_sale(self):
        units, cost, price, fee = 4, 10, 15, 2
        sales, released = units * price, units * cost
        self.has("106", f"Four units that cost {cost} cr each are sold at {price} cr each with a fee of {fee} cr. "
                 f"Profit is {sales} − {released} − {fee} = {sales - released - fee} cr. Cash rises by {sales} − {fee} = {sales - fee} cr.")
        self.drawn(f'-- "{sales} cr" -->', f'-- "{fee} cr" -->', f'-- "{released} cr" -->', f'-- "{units} water" -->')

    def test_108_hours_and_coverage(self):
        hours = {"Working": 150, "Travelling": 40, "Waiting": 20, "Idle": 10, "Offline": 0, "Not recorded": 20}
        [listed] = [rows for head, rows in tables(self.rules["108"]) if head == ["One pilot, ten days", "Means", "Hours"]]
        self.assertEqual({name: int(amount) for name, _, amount in listed}, {**hours, "Total": 10 * 24})
        self.has("108", "Held up by something with a name: a job, a queue, a detention", "Online, and nothing held them up")
        self.assertEqual(sum(hours.values()), 10 * 24)
        cost, named = 108, 81
        self.has("108", f"Of {cost} cr of cost, {named} cr have a purpose. {named} ÷ {cost} = {100 * named // cost} %. "
                 f"The report prints the {cost - named} cr that have none: {named} + {cost - named} = {cost}.")

    def test_108_an_entry_without_a_pilot(self):
        self.row("108", "actor", "Who did it?", "The log the event came from", "The pilot whose own place it came from ([1009]). Otherwise shown as unassigned")
        self.has("1009", "The policy lists these places below the pilot. If it lists none, what the pilot holds is unknown and not zero.")
        self.has("607", "If the entry leaves the pilot out too, the ship that the fuel came from says who it was ([108]).")

    def test_108_the_one_who_counted(self):
        made, crates, cost = 20, 5, 40
        keepers = {"wallet:pilot-2": "pilot-2", "hold:ship-7": "pilot-3"}
        actor = lambda kind, wrote, place: keepers.get(place) if kind in ("count", "write-down", "give-up") else wrote or keepers.get(place)
        told = [("count", "pilot-1", "aurora"), ("count", "pilot-1", "wallet:pilot-2"), ("write-down", "pilot-1", "aurora"), ("give-up", "pilot-1", "aurora"),
                ("use", "pilot-1", "aurora"), ("use", None, "hold:ship-7"), ("use", None, "aurora")]
        self.assertEqual([actor(*entry) for entry in told], [None, "pilot-2", None, None, "pilot-1", "pilot-3", None])
        self.has("108", "Who counts something, writes down its value or gives up looking for it is not the one who lost it. The actor of such an entry is the pilot whose own place it is, or nobody.",
                 f"pilot-1 runs a shop that made {made} cr, and counts the store. {crates} crates are missing. They cost {cost} cr and were there when the books began. "
                 f"The loss stands under no pilot and no purpose. Put down to the one who counted, it would turn the shop into {made} − {cost} = {up(made - cost)} cr, and soon nobody would count.")

    def test_101_a_new_name(self):
        came, new, owed = 10, 12, 500
        self.assertGreater(2 * came, new)
        self.has("101", f"Vega ends and still owes {owed} cr. A week later {came} of its pilots are inside a new group of {new}. "
                 f"That is more than half, 2 × {came} > {new}. The new group's report names Vega, its last report and the {owed} cr.")

    def test_202_three_clocks(self):
        start, end, known = 0, 7 * 24, 8 * 24
        filled, noticed, booked, late = (6 * 24 + 23, 7 * 24 + 2, 7 * 24 + 3, 8 * 24 + 3)
        self.row("202", "A fill, in game time", "Clock", f"In the report for days 1 to {end // 24}, known by day {known // 24}?")
        self.assertTrue(start < filled <= end and booked <= known < late)
        self.row("202", f"Filled on day {day(filled)} at {clock(filled)}", "Effective", "Yes, this is its period")
        self.row("202", f"Noticed on day {day(noticed)} at {clock(noticed)}", "Observed", "It does not decide. It shows since when you knew ([806] (5))")
        self.row("202", f"Booked on day {day(booked)} at {clock(booked)}", "Admitted", "Yes, before the cutoff")
        self.row("202", f"Had it been booked on day {day(late)}", "Admitted", "No. It becomes a correction ([204])")

    def test_203_clearing(self):
        gap, sale, seen, proven = 100, 62, 2, 5
        self.has("203", f"On day {seen} the treasury is {gap} cr higher than the books. On day {proven} a fill of {sale} cr from day {seen} turns up. "
                 f"{sale} becomes a sale and {gap} − {sale} = {gap - sale} stays open, aged from day {seen}.")
        self.has("203", f"The treasury rises {gap} cr and later falls {gap} cr without explanation. The net is zero. "
                 f"The report shows {gap} found and {gap} missing, {gap} + {gap} = {2 * gap} cr of open lines.")

    def test_203_a_first_look_completes_the_opening(self):
        def opened(counted, came, went):
            before = counted - came + went
            return max(before, 0), max(-before, 0)

        counted, came, few = 40, 10, 4
        self.has("203", f"It holds {counted} water, and {came} of them came in on day 2. The opening was {counted} − {came} = {opened(counted, came, 0)[0]} water, unpriced. "
                 f"Had it held only {few}, the opening was zero, and {came} − {few} = {opened(few, came, 0)[1]} are missing.")
        for counted, came, went in itertools.product(range(6), repeat=3):
            opening, missing = opened(counted, came, went)
            self.assertEqual(opening + came - went - missing, counted)
            self.assertTrue(opening >= 0 and missing >= 0 and not (opening and missing))

    def test_203_a_purse_that_nobody_knew(self):
        read, logged = 500, 40
        opened = lambda counted, age, log: (counted, 0) if age <= 24 else (min(log or 0, counted), counted - min(log or 0, counted))
        self.assertEqual([opened(read, age, log) for age, log in ((12, None), (72, logged), (72, None))], [(500, 0), (40, 460), (0, 500)])
        self.has("203", "Money completes nothing unless the count is fresh ([206]) at the start or at the joining, or the log shows the balance of that day ([201] (7)). Money that somebody saw only later was found.")
        self.has("203", f"On day 3 an officer reads {read} cr in a wallet that the books never named, and says that they were there all along. The log of the game shows {logged} cr for the first day. "
                 f"{logged} cr complete the opening, and {read} − {logged} = {read - logged} cr are an open line.")

    def test_201_borrowed_for_the_count(self):
        store, taken = 100, 90
        log = [("own", -taken), ("lent", taken), ("lent", -taken)]
        lies = lambda records, whose=("own", "lent"): store * ("own" in whose) + sum(units for owner, units in records if owner in whose)
        self.assertEqual((lies([]), lies(log[:2]), lies(log[:2], ["own"]), lies(log)), (store, store, store - taken, store - taken))
        worst = min(lies(some, ["own"]) for size in range(len(log) + 1) for some in itertools.combinations(log, size))
        self.assertEqual(worst, 10)
        store_log = {f"move-{at}": {"moved": {("aurora", "plates"): units}, "other": who, "time": at} for at, (who, units) in enumerate([("the officer", -taken), ("a friend", taken), ("a friend", -taken)])}
        differs, alone, asserted = beside(store_log, [])
        self.assertEqual((differs, alone, asserted, store_log[alone[0]]["other"]), ({}, ["move-0", "move-1", "move-2"], [], "the officer"))
        self.has("201", f"The store holds {store} plates. An officer takes {taken} out and says nothing. An hour before the count a friend puts {taken} in, and an hour after it takes them out again. "
                 f"The count finds {store} − {taken} + {taken} = {lies(log[:2])} plates, just as the books say. The log of the store holds three records that stand in no entry, and the first one names the officer. "
                 f"At worst {store} − {taken} = {worst} plates are left.")
        self.has("201", "List what differs, and each record that moved or counted something and stands in no entry and among no private deals ([101] (13)). It happened, so it is an open item until somebody books it ([805]).")
        self.has("201", "A log that nobody read, or only a part of it: the report says whose")
        self.row("607", "Do the books say what the game wrote down, and all of it?", "[201] (9)")

    def test_201_the_right_receipt_and_the_wrong_name(self):
        paid, cost, worst = 152, 80, 0
        self.has("201", f"A friend pays {paid} cr for 10 crates that cost {cost} cr. An officer books Kestrel as the buyer, names the true receipt, and shows {paid} − {cost} = {up(paid - cost)} cr. "
                        "The purse agrees with its count. But the public list of fills names the friend ([317] (3)). "
                        f"If nobody else bids for crates, the friend's price is worth nothing at worst ([805]): {worst} − {cost} = {up(worst - cost)} cr.")
        fill = {"moved": {("treasury", "cr"): paid, ("aurora", "crates"): -10}, "other": "a friend", "time": 5}
        self.assertEqual(beside({"fill-7": fill}, [{**fill, "names": ["fill-7"], "other": "kestrel"}]), ({("fill-7",): ["other side"]}, [], []))
        self.has("201", "Put the records beside the entries that name them. Both sides have to agree: amount, item, place, other side and time. The record is right.")
        self.row("805", "Entry that says something else than its record ([201] (9))", "The worse of the two is true", "The better of the two is true")
        self.has("805", f"If the friend's price is worth nothing, it made {worst} − {cost} = {up(worst - cost)} cr.")
        self.has("317", "The public list of fills shows both names for about 7 days. The action log does not keep it.")

    def test_201_a_log_with_a_hole(self):
        morning, records, next_morning = 150, (75, 30, -25, -7), 221
        moved = sum(records)
        self.has("201", f"The log gives pilot-1 {morning} cr at the start of day 3 and {next_morning} cr at the start of day 4. "
                        f"The records in between add up to 75 + 30 − 25 − 7 = {up(moved)} cr, and {morning} + {moved} = {morning + moved}. "
                        f"So the log has a hole on day 3, and {morning + moved} − {next_morning} = {morning + moved - next_morning} cr went through it.")
        self.assertEqual(holes([morning, next_morning], [(at + 1, amount) for at, amount in enumerate(records)], 24), [0])
        self.has("201", "The records between two counts add up to their difference, and for a wallet the log has a count each day ((7)). Where they do not, a part of the log is missing, and the report names the days.")

    def test_201_records_beside_entries(self):
        chance, length = random.Random(201), 100
        others, goods, places = ("a friend", "kestrel", "vega"), ("crates", "plates"), ("aurora", "borealis")
        for _ in range(300):
            log = {}
            for at, time in enumerate(sorted(chance.sample(range(1, 3 * length + 1), 9))):
                units = chance.choice((-1, 1)) * chance.randint(2, 9)
                moved = {("treasury", "cr"): -units * chance.randint(1, 20), (chance.choice(places), chance.choice(goods)): units}
                log[f"fill-{at}"] = {"moved": moved, "other": chance.choice(others), "time": time}
            entries, left = [], list(log)
            while left:
                names, how = [left.pop(0)], chance.choice(("whole", "in halves", "summed"))
                like = [name for name in left if log[name]["other"] == log[names[0]]["other"] and log[name]["moved"].keys() == log[names[0]]["moved"].keys()]
                if how == "summed" and like:
                    names.append(like[0])
                    left.remove(like[0])
                moved, (other,), time = told([log[name] for name in names])
                half = {cell: amount // 2 for cell, amount in moved.items()} if how == "in halves" else {}
                parts = [half, {cell: amount - half[cell] for cell, amount in moved.items()}] if half else [moved]
                entries += [{"names": names, "moved": part, "other": other, "time": time} for part in parts]
            self.assertEqual(beside(log, entries), ({}, [], []))
            at = chance.randrange(len(entries))
            true, names = entries[at], tuple(sorted(entries[at]["names"]))
            where = max(log[names[0]]["moved"], key=lambda cell: cell[1] != "cr")
            lies = {"amount, item or place": [{"moved": {**true["moved"], ("treasury", "cr"): true["moved"].get(("treasury", "cr"), 0) + 1}},
                                              {"moved": {**true["moved"], where: 1 + true["moved"].get(where, 0), ("elsewhere", where[1]): -1}}],
                    "other side": [{"other": other} for other in others if other != true["other"]], "time": [{"time": true["time"] + 1}]}
            for field, changes in lies.items():
                for change in changes:
                    self.assertEqual(beside(log, [*entries[:at], {**true, **change}, *entries[at + 1:]]), ({names: [field]}, [], []))
            rest = [entry for entry in entries if set(entry["names"]).isdisjoint(names)]
            self.assertEqual((beside(log, rest), beside(log, rest, names)), (({}, list(names), []), ({}, [], [])))
            self.assertEqual(beside(log, [*entries, {**true, "names": ["fill-99"]}]), ({}, [], [len(entries)]))
            purse, balances = [(record["time"], record["moved"][("treasury", "cr")]) for record in log.values()], [5000]
            for day in range(3):
                balances.append(balances[-1] + sum(amount for time, amount in purse if day * length < time <= (day + 1) * length))
            self.assertEqual(holes(balances, purse, length), [])
            for at, (time, _) in enumerate(purse):
                self.assertEqual(holes(balances, purse[:at] + purse[at + 1:], length), [(time - 1) // length])
        self.has("1107", "To look for a missing one, draw records from the game's log and ask for the entry of each ([201] (9)).")

    def test_203_a_count_without_a_record(self):
        def worst(books, counts):
            read = [amount for amount, record in counts if record]
            return min(read[-1:] + [books]) if read else 0

        books, taken = 100, 40
        there = books - taken
        self.assertEqual([worst(books, []), worst(books, [(books, False)]), worst(books, [(there, True)]), worst(books, [(there, True), (books, False)])], [0, 0, there, there])
        self.has("203", f"An officer takes {taken} of the {books} cr in the treasury and writes \"counted: {books}\". No answer of the game stands behind it, so the {books} cr were not checked. "
                 f"The answer would have shown {books} − {taken} = {there} cr.")
        self.has("203", "A count without a record ([201]) checks nothing either: book the difference that it reports, and the amount stays unchecked.")
        self.row("805", "No count, a stale one or one without a record, wherever the thing is ([203] (8))", "Nothing is there", "The last count that has a record, and all that came in since, are there")

    def test_203_a_lost_ship(self):
        haulers, cost, named = 3, 80, 2
        self.has("203", "Count all that you have, as the next table says. A count that nobody took is not a difference.")
        self.row("203", "Money and goods, wherever they are: on a shelf, in a hold, fitted to a ship, set aside, on their way or with others ([302] (8))", "Amount", "What the count lacks")
        self.row("203", "Ships, facilities and rights, also those under construction", "Number, one by one", "Each one that the game's list does not show")
        self.has("203", f"The books hold three haulers of {cost} cr, {haulers} × {cost} = {haulers * cost} cr. The game's list names two of them. "
                 f"{haulers * cost} − {named} × {cost} = {haulers * cost - named * cost} cr are missing, and stay open until the notice of the loss turns up. "
                 f"Had nobody looked, the report would say that {haulers * cost} cr were not checked.")
        self.row("201", "A count of a wallet, tank, store or fleet, or of what is set aside", "The quantity at that moment", "Price, owner or cause")

    def test_203_a_job_that_is_gone(self):
        ore, fee, plates, other = 40, 3, 5, 2
        missing = lambda held, listed: share(held, [plates - listed, listed])[0]
        self.assertEqual([missing((ore + fee) * 100, listed) for listed in (plates, other, 0)], [0, 2580, 4300])
        for held in range(60):
            gone = [missing(held, listed) for listed in range(plates + 1)]
            self.assertEqual((gone[-1], gone[0], gone), (0, held, sorted(gone, reverse=True)))
            landed = lambda whole, listed: share(whole, [1] * plates)[: plates - listed]
            self.assertTrue(all(sum(landed(held, listed)) == gone[listed] for listed in range(plates)))
        self.row("203", "A job, whether it runs or still waits", "What it still has to give. The goods in it and what it has cost go with that, in the same share ([403.1] (8))",
                 "What the list no longer shows as still to come, with its share. If the list does not show the job, all of it")
        self.has("403.1", "If only a part has arrived, first take the share of its units in all that is still to come.")
        self.has("203", f"The shop puts ten ore that cost {ore} cr into a job and pays a fee of {fee} cr. Five plates are to come. On day 7 the game's list of jobs does not show it, and nobody has seen a plate. "
                 f"{ore} + {fee} = {ore + fee} cr are missing. At worst they are lost, and the loss is one of the shop, which began the job ([607] (5)). Had the list shown the job with five plates to come, nothing would be open, whether it runs or still waits. "
                 f"With two to come, {ore + fee} × {plates - other} ÷ {plates} = {exact(missing((ore + fee) * 100, other))} cr would be missing until somebody finds the other three plates.")

    def test_203_an_event_known_only_by_the_time_of_its_record(self):
        self.row("203", "An event of which only the time of its record is known", "That of the line, the latest possible moment ([202] (3))", "Cleared as far as the event goes")
        self.has("202", "When only an interval is known, use its latest possible moment, and keep the interval.")
        happened = lambda recorded, seen: min(recorded, seen)
        for seen, recorded in itertools.product(range(9), repeat=2):
            possible = [at for at in range(9) if at <= recorded and at <= seen]
            self.assertEqual(happened(recorded, seen), max(possible))

    def test_203_a_cause_from_before_the_count(self):
        books, counted, fee, count_day, fee_day = 100, 90, 10, 4, 2
        self.assertTrue(fee_day < count_day and books - fee == counted)
        self.has("203", f"On day {count_day} somebody counts {counted} cr, and the books say {books}. Then a receipt turns up for a fee of {fee} cr on day {fee_day}. It is booked on day {fee_day}. "
                 f"The books now say {books} − {fee} = {books - fee} on day {count_day} as well, and nothing is open.")
        self.row("203", "One event for two lines, such as goods missing here and found there", "That of the later line", "Both cleared")
        self.row("203", "Something that happened after the count", "", "Stays open")

    def test_204_two_mistakes(self):
        booked, true = 3, 2
        self.has("204", f"A fee was booked with {booked} cr and was in fact {true} cr. The difference comes back, {booked} − {true} = {booked - true} cr. "
                 f"Another fee of {booked} cr was for a different purpose. Its {booked} cr come back, and {booked} cr are booked there.")

    def test_204_a_bill_typed_away(self):
        earned, bill, right = 20, 50, 5
        self.has("204", "A correction needs a record too ([805]). A changed entry may name the old record again. "
                 "An entry that is only taken back needs another one, because the old one shows that it happened.",
                 f"The shop earns {earned} cr. Vega repairs it for {bill} cr, payable later, so the result is {earned} − {bill} = −{bill - earned} cr.",
                 f"The books say +{earned} cr. At worst the bill stands, and the result is −{bill - earned} cr.")
        first = (-bill, {"bill"})
        self.assertEqual(revised([first]), (-bill, -bill, -bill))
        self.assertEqual([revised([first, (0, shown)]) for shown in ({"note"}, set(), {"bill"})], [(0, 0, 0), (-bill, 0, 0), (-bill, 0, 0)])
        self.assertEqual([revised([first, (-right, shown)]) for shown in ({"bill"}, set())], [(-right, -right, -right), (-bill, -right, -right)])
        draw = random.Random(204)
        for _ in range(300):
            versions = [(draw.randint(-3, 3), set(draw.sample("abc", draw.randint(0, 2)))) for _ in range(draw.randint(1, 5))]
            low, value, high = revised(versions)
            self.assertTrue(low <= value <= high)
            self.assertEqual(value, versions[-1][0])
            self.assertLessEqual({low, high}, {amount for amount, _ in versions} | {0})
            for amount in (0, 3):
                self.assertEqual(revised([*versions, (amount, {"d"})]), (amount, amount, amount))

    def test_204_a_purchase_typed_away(self):
        units, cost, bought, sold, days = 10, 100, 210, 200, 2
        deals = [(1, "in", units, bought, "aurora"), (1 + days, "out", units, sold, "aurora")]
        stands, gone = (to_and_fro({"aurora": (units, cost)}, rows) for rows in (deals, deals[1:]))
        self.assertEqual([(end["sold"], end["result"]) for end in (stands, gone)], [(0, sold - bought), (sold, sold - cost)])
        self.has("204", f"The shop's ten plates cost {cost} cr. It buys ten more from Vega for {bought} cr, and two days later Vega buys ten for {sold} cr. "
                 f"So nothing was bought or sold ([317] (6)), and {sold} − {bought} = {up(stands['result'])} cr. Then somebody types that the purchase never was, and names its receipt. "
                 f"The books say {sold} − {cost} = {up(gone['result'])} cr. At worst the purchase stands, and it is {up(stands['result'])} cr. The ten plates that a count still finds say so too.",
                 "What was taken back did not happen. No sum, verdict, number of deals or limit in days uses it. Only the list of corrections names it.")
        self.assertEqual([units + sum(amount if way == "in" else -amount for _, way, amount, *_ in rows) for rows in (deals, deals[1:])], [10, 0])

    def test_204_a_late_receipt(self):
        profit, fuel = 12, 3
        self.has("204", f"reported a profit of {profit} cr. A fuel receipt of {fuel} cr for that week arrives. This week shows −{fuel} cr as a correction. "
                 f"The old week now reads {profit} as known then and {profit} − {fuel} = {profit - fuel} as known now.")

    def test_205_one_tick(self):
        units, cost, more, paid, gone = 10, 100, 10, 140, 4
        each = (cost + paid) // (units + more)
        out, left = share((cost + paid) * 100, [gone, units + more - gone])
        self.row("205", "Before", units, cost)
        self.row("205", "Bought", up(more), up(paid))
        self.row("205", "Average", units + more, f"{cost + paid} ÷ {units + more} = {each} each")
        self.row("205", "Sold", up(-gone), f"{gone} × {each} = {cr(out)}")
        self.row("205", "After", units + more - gone, f"{cost + paid} − {cr(out)} = {cr(left)}")
        lost = 32
        self.row("205", "Written down", "", up(-lost))
        self.row("205", "Left", units + more - gone, f"{cr(left)} − {lost} = {cr(left - lost * 100)}")
        early = share((cost + paid - lost) * 100, [gone, units + more - gone])[0]
        self.has("205", f"With the write-down first, the sale would cost {gone} × ({cost + paid} − {lost}) ÷ {units + more} = {cr(early)} cr instead of {cr(out)}.")

    def test_205_to_and_fro_in_one_tick(self):
        ore = 10

        def lies(stock, trips, by_name=False):
            stock, waiting = dict(stock), sorted(trips)
            while waiting:
                there = [trip for trip in waiting if stock[trip[1]] >= trip[3]]
                trip = waiting[0] if by_name or not there else there[0]
                _, source, target, units = trip
                stock[source] = max(stock[source], units) - units
                stock[target] += units
                waiting.remove(trip)
            return stock

        self.has("205", f"{ore} ore lie at Aurora. In one tick one ship takes {ore} ore from Aurora to Borealis, and another takes {ore} from Borealis to Aurora. "
                 f"The first begins, because its ore is there, whatever its entry is called: {ore} − {ore} + {ore} = {ore} ore. "
                 f"If the other one began, {ore} ore would be found that nobody ever had, and {ore} + {ore} = {ore + ore} would lie there.",
                 "begin with one whose goods are there, the lowest entry id first. List them, and mark their costs estimated ([106]).")
        for there, back in (("a", "z"), ("z", "a")):
            trips = [(there, "aurora", "borealis", ore), (back, "borealis", "aurora", ore)]
            self.assertEqual(lies({"aurora": ore, "borealis": 0}, trips), {"aurora": ore, "borealis": 0})
        self.assertEqual(sum(lies({"aurora": ore, "borealis": 0}, [("z", "aurora", "borealis", ore), ("a", "borealis", "aurora", ore)], by_name=True).values()), ore + ore)
        pick, places = random.Random(205), ("aurora", "borealis", "foundry", "quarry")
        for _ in range(300):
            ring, units, start = pick.sample(places, pick.randrange(2, 5)), pick.randrange(1, 9), pick.randrange(4)
            names = pick.sample("abcdefgh", len(ring))
            stock = {place: 0 for place in places} | {ring[start % len(ring)]: units}
            self.assertEqual(lies(stock, [(name, place, ring[(n + 1) % len(ring)], units) for n, (name, place) in enumerate(zip(names, ring))]), stock)

    def test_206_age(self):
        end, count, price = 7 * 24, 6 * 24 + 12, 5 * 24
        self.assertTrue(end - count <= 24 < end - price)
        self.has("206", "The period ends on day 7 at 24:00. The tank was counted on day 7 at 12:00. "
                 f"Its age is 24 − 12 = {end - count} hours, so it counts. A price from day 5 at 24:00 is {end - price} hours old, so it is stale. "
                 f"With a limit of three days, 3 × 24 = {3 * 24} hours, and a reason it would count.")
        self.assertTrue(end - price <= 3 * 24)

    def test_206_counted_after_the_end(self):
        found, came = 8, 2
        self.has("206", f"Somebody looks into the tank on day 8 at 00:05 and finds {found} water. {came} of them came in since the end, so {found} − {came} = {found - came} were there at the end. "
                 f"The books say {found - came} as well")
        pick = random.Random(206)
        for _ in range(500):
            moves, end, seen = [(pick.randrange(1, 40), pick.randrange(-3, 4)) for _ in range(6)], 20, pick.randrange(1, 40)
            books = lambda moment: 50 + sum(units for time, units in moves if time <= moment)
            between = sum(units * (1 if seen > end else -1) for time, units in moves if min(seen, end) < time <= max(seen, end))
            self.assertEqual(books(seen) - between, books(end))

    def test_207_bridge_and_swap(self):
        closing, wiped, granted = 212, 150, 30
        self.row("207", "Closing net assets, old epoch", closing)
        self.row("207", "Wiped by the reset", up(-wiped))
        self.row("207", "Granted by the reset", up(granted))
        self.row("207", "Opening net assets, new epoch", closing - wiped + granted)
        self.has("207", f"{closing} − {wiped} + {granted} = {closing - wiped + granted}.")
        office, cash, plates = 900, 600, 40
        self.has("207", f"an office carried at {office} cr for {cash} cr of cash and {plates} plates. The plates cost {office} − {cash} = {office - cash} cr, "
                 f"or {office - cash} ÷ {plates} = {exact((office - cash) * 100 // plates)} cr each.")

    def test_207_one_set_of_books(self):
        self.has("207", "One epoch has one set of books. They may be split into files, but a report reads all of them: the older entries say where things came from, how old they are and what they cost. "
                 "Where older books are gone, every report says since when these run.")
        self.row("606", "Calendar", "Since when the books run. Corrections since the last report and which of them had been seen before it, events after the close, late entries, lowest cash and stock in the period",
                 "[204], [207], [806]")

    def test_301_bundle(self):
        price, trip, meal = 90, 80, 20
        first, second = (p // 100 for p in share(price * 100, [trip, meal]))
        self.row("301", f"Bundle for {price} cr", "Independent price", "Share", "Earned")
        self.row("301", "Trip to Borealis", trip, f"{price} × {trip} ÷ {trip + meal} = {first}", "On arrival")
        self.row("301", "Meal at Aurora", meal, f"{price} × {meal} ÷ {trip + meal} = {second}", "When served")
        self.has("301", f"After the meal and before the trip: revenue {second}, unearned {first}, together {second} + {first} = {price}.")

    def test_302_escrow(self):
        units, limit, filled, price = 4, 1000, 2, 900
        aside, paid, two = (n * p * 101 // 100 for n, p in ((units, limit), (filled, price), (filled, limit)))
        self.row("302", f"Buy order: {units} water at {cr(limit)} cr, fee 1 %", "cr")
        self.row("302", "Set aside", f"{units} × {cr(limit)} × 1.01 = {exact(aside)}")
        self.row("302", "Two filled at 9 cr", f"{filled} × {cr(price)} × 1.01 = {exact(paid)}")
        self.row("302", "Comes back: set aside for two, less paid", f"{exact(two)} − {exact(paid)} = {exact(two - paid)}")
        self.row("302", "Still set aside for two", exact(aside - two))
        self.has("302", f"{exact(paid)} + {exact(two - paid)} + {exact(aside - two)} = {exact(aside)}.")

    def test_203_gone_on_the_way(self):
        held, loaded, cost = 10, 8, 100
        away, shelf = share(cost, [loaded, held - loaded])
        self.assertEqual((away, shelf), (80, 20))
        self.has("203", f"A ship leaves Aurora with {loaded} of {held} plates that cost {cost} cr, and the pilot sells them on the way. Nobody books that. Somebody counts {held - loaded} plates on the shelf, just as the books say, and nobody looks into the hold. "
                 f"So {cost} × {loaded} ÷ {held} = {away} cr were not checked, and at worst {cost} − {away} = {shelf} cr are left ([805]).")
        self.row("606", "Gaps", "Unexplained lines, what nobody counted, unpriced goods, stock and things for use whose price was not tested", "[203], [303], [306], [805]")

    def test_302_an_order_that_is_gone(self):
        def left(purse, books, looked):
            return purse + (books if looked is None else looked), purse + (looked or 0)

        whole, aside = 1000, 900
        purse = whole - aside
        self.assertEqual([left(purse, aside, looked) for looked in (aside, 0, None)], [(whole, whole), (purse, purse), (whole, purse)])
        self.has("302", "A receipt shows that something was set aside, not that it still is. Orders, queued jobs, posted missions and freight that nobody has taken yet can be cancelled, and then it comes back. So count what they hold like a purse or a shelf, by the game's lists of what is open ([203] (8)).",
                 f"An officer sets {aside} of 1,000 cr aside for a purchase and shows the receipt. An hour later the officer cancels the order and takes the credits. The purse holds {purse} cr, just as the books say. "
                 f"Only the list of open orders shows that {aside} cr are missing. If nobody looks at it, these {aside} cr were not checked, and at worst 1,000 − {aside} = {whole - aside} cr are left ([805]).")

    def test_303_for_nothing(self):
        free, paid, cost, sold, price, ask = 10, 10, 80, 10, 100, 6
        known, blank = share(cost, [sold, free + paid - sold])[0], share(free, [sold, free + paid - sold])[0]
        self.has("303", "What came for a price of zero is a gift, and unpriced as well.",
                 f"Vega lets Lantern have {free} water for 0 cr, and {paid} more cost {cost} cr. Then {sold} of the {free + paid} are sold for {price} cr. "
                 f"Their known cost is {sold} × {cost} ÷ {free + paid} = {known} cr, and {sold} × {free} ÷ {free + paid} = {blank} of them are unpriced. {price} − {known} = {up(price - known)} cr is \"at most\". "
                 f"With water at {ask} cr it is {price - known} − {blank} × {ask} = {up(price - known - blank * ask)} cr ([805]).")

    def test_303_cost_of_a_purchase(self):
        parts = {"Price": 100, "Market fee": 1, "Sales tax": 3, "Freight inward": 6}
        self.row("303", "10 units bought", "cr")
        for name, amount in parts.items():
            self.row("303", name, amount)
        self.row("303", "Cost: " + " + ".join(map(str, parts.values())), sum(parts.values()))

    def test_303_set_aside(self):
        old, new, units, sold = 50, 150, 10, 80
        cost = (old + new) * units // (2 * units)
        self.has("303", f"{units} plates that cost {old} cr are set aside, and {units} more are bought for {new} cr. Then {units} of the {2 * units} are sold for {sold} cr. "
                 f"Whichever they are, they cost {units} × {old + new} ÷ {2 * units} = {cost} cr, and {sold} − {cost} = {up(sold - cost)} cr. "
                 f"Who could choose would sell the old ones and show {sold} − {old} = {up(sold - old)} cr.",
                 "are one pool, also those that are set aside there for an order, a contract or a job")
        self.has("302", "The goods stay in their pool ([303]).")

    def test_303_one_fee_for_two_goods(self):
        ore, gas, fee = 600, 300, 90
        parts = share(fee, [ore, gas])
        self.has("303", f"Ore for {cr(ore)} cr and gas for {cr(gas)} cr come with one fee of {cr(fee)} cr. "
                 f"The ore takes {cr(fee)} × {cr(ore)} ÷ {cr(ore + gas)} = {cr(parts[0])} cr and the gas {cr(fee)} − {cr(parts[0])} = {cr(parts[1])} cr.")

    def test_303_pool_with_unpriced_units(self):
        units, cost, blind, sold = 10, 60, 4, 5
        gone, left = share(cost * 100, [sold, units - sold])
        dark, rest = share(blind, [sold, units - sold])
        self.row("303", "Held", units, cost, blind)
        self.row("303", f"{sold} sold", up(-sold), f"−{cr(gone)}", up(-dark))
        self.row("303", "Left", units - sold, cr(left), rest)
        self.has("303", f"The sale has a known cost of {cr(gone)} cr, and {dark} of its {sold} units rest on no cost at all.")

    def test_303_barter(self):
        ore, cash, plates = 40, 10, 8
        self.has("303", f"10 ore that cost {ore} cr and {cash} cr of cash go for {plates} plates. The plates cost {ore} + {cash} = {ore + cash} cr, "
                 f"or {ore + cash} ÷ {plates} = {exact((ore + cash) * 100 // plates)} cr each.")

    def test_304_trips(self):
        cost, ore, gas = 50, 24, 16
        first, second = (p // 100 for p in share(cost * 100, [ore, gas]))
        both = f"{cost} × {ore} ÷ {ore + gas} = {first} and {cost} × {gas} ÷ {ore + gas} = {second}"
        self.row("304", "Mining, no independent price", cost, f"{ore} ore, {gas} gas", both)
        cost, pay, worth = 46, 200, 30
        first, second = (p // 100 for p in share(cost * 100, [pay, worth]))
        both = f"{cost} × {pay} ÷ {pay + worth} = {first} and {cost} × {worth} ÷ {pay + worth} = {second}"
        self.row("304", "Mission that also finds ore", cost, f"{pay} cr reward, ore worth {worth} cr", both)
        self.row("304", "Search that finds nothing", 12, "nothing", "12 to fuel and supplies")

    def test_304_sold_on_the_way(self):
        burnt, ore, sold, home = 1000, 5, 2, 400
        gone, left = share(burnt, [sold, ore - sold])
        self.has("304", "It lands when the first of its goods are stored, sold or used, when the pilot ends the round or when another order begins, whichever comes first. What is spent after that belongs to the next trip.",
                 f"Fuel for {cr(burnt)} cr brings {ore} ore. The pilot sells {sold} of them at Borealis. So the trip has landed, and the two cost {cr(burnt)} × {sold} ÷ {ore} = {cr(gone)} cr. "
                 f"The way home burns fuel for {cr(home)} cr more. That is the next trip. It brings home the other {ore - sold}, which now cost {cr(left)} + {cr(home)} = {cr(left + home)} cr ([308] (2)).")

    def test_305_jobs(self):
        cost, plates, scrap = 48, 60, 4
        first, second = (p // 100 for p in share(cost * 100, [plates, scrap]))
        self.row("305", "Plates and scrap", f"Cost {cost} cr. Independent value {plates} and {scrap}. "
                 f"Shares {cost} × {plates} ÷ {plates + scrap} = {first} and {cost} × {scrap} ÷ {plates + scrap} = {second}")
        rent, normal, done = 60, 12, 8
        into, idle = (p // 100 for p in share(rent * 100, [done, normal - done]))
        self.row("305", "Idle capacity", f"Rent {rent} cr a day for {normal} normal runs, {done} done. "
                 f"Into goods {rent} × {done} ÷ {normal} = {into}. Idle {rent} − {into} = {idle}")
        before, said = (12, 12, 9), 8
        least = normal_runs(said, before, 0)
        self.assertEqual([least, normal_runs(14, before, 0), normal_runs(said, before, 13), normal_runs(said, (12, 12, 10), 0), normal_runs(said, (), 0)], [11, 14, 13, 12, 8])
        self.row("305", "Normal runs", f"{before[0]}, {before[1]} and {before[2]} runs a day in the last three periods, and the policy says {said}. "
                 f"At least ({before[0]} + {before[1]} + {before[2]}) ÷ 3 = {least} are normal")
        says, used, each = 30, 33, 2
        self.row("305", "Waste", f"The recipe says {says} ore for 10 plates. {used} were used at {each} cr. Waste ({used} − {says}) × {each} = {(used - says) * each}")
        blind, ore, made = 10, 30, 10
        self.row("305", "Input without a cost", f"{blind} of {ore} ore are unpriced. Of the {made} plates {made} × {blind} ÷ {ore}, "
                 f"so {-(-made * blind // ore)} are unpriced")

    def test_306_what_a_word_covers(self):
        units, price, used, floor = 1000, 3, (20, 30, 10), 0
        covered = min(units, max(sum(used), floor))
        self.has("306", f"{units:,} plates that cost {units * price:,} cr are declared for use. The last three periods used {used[0]}, {used[1]} and {used[2]}, and there is no floor. "
                 f"So {used[0]} + {used[1]} + {used[2]} = {covered} plates are for use. The other {units - covered}, {units - covered} × {price} = {(units - covered) * price:,} cr, are printed")
        here, carried, there = sum(used), 500, 40
        counts = lambda elsewhere: min(here + carried, here + elsewhere)
        self.assertEqual([counts(0), counts(there)], [here, here + there])
        self.has("306", f"Had {carried} more been carried to Borealis and sold there, it would still be {counts(0)}. Had Borealis used up {there} of them, it would be {here} + {there} = {counts(there)}.")

    def test_306_write_down(self):
        units, cost, wanted, bids = 10, 80, 6, 36
        covered, rest = (p // 100 for p in share(cost * 100, [wanted, units - wanted]))
        off = covered - bids
        self.row("306", f"{units} plates for sale, cost {cost} cr", "Units", "Cost, cr", "Would bring, cr")
        self.row("306", "Covered by bids", wanted, covered, bids)
        self.row("306", "No bid", units - wanted, rest, "not tested")
        self.has("306", f"Write off {covered} − {bids} = {off}. Carry {cost} − {off} = {cost - off}, of which {rest} are not tested. "
                 f"Tested again with the same bids: {covered} − {bids} − {off} = {covered - bids - off}, so nothing more is written off.")

    def test_306_the_same_bids_take_nothing_twice(self):
        def missing(units, gross, written, bids):
            left, brings = units, 0
            for price, depth in sorted(bids, reverse=True):
                took = min(left, depth)
                left, brings = left - took, brings + took * price
            return max(share(gross, [units - left, left])[0] - brings - written, 0) if left < units else 0
        pick, crept = random.Random(306), 0
        for _ in range(2000):
            units, gross = pick.randrange(1, 30), pick.randrange(3000)
            bids = [(pick.randrange(100), pick.randrange(12)) for _ in range(3)]
            first = missing(units, gross, 0, bids)
            self.assertEqual(missing(units, gross, first, bids), 0)
            self.assertTrue(0 <= first <= gross)
            lower = [(price // 2, depth) for price, depth in bids]
            self.assertGreaterEqual(first + missing(units, gross, first, lower), missing(units, gross, 0, lower))
            crept += missing(units, gross - first, 0, bids) > 0
        self.assertGreater(crept, 200)
        self.assertEqual([missing(10, 8000 - gone, 0, [(600, 6)]) for gone in (0, 1200, 1200 + 480)], [1200, 480, 192])

    def test_307_plant(self):
        price, days, gone = 60, 30, 10
        tank, repair, small, large = 40, 12, 100, 150
        self.assertGreater(large, small)
        self.has("307", "A drone or a beacon in space is an asset of its own until it is lost or picked up. A mine is used when it is laid ([306] (7)): anybody may clear it and keep it.")
        self.has("306", "Ammunition is used when fired, a mine when laid.")
        self.row("Annex A", "Lay a mine, fire ammunition", "asset:stock → expense:supplies", "held:free → out:used", "[306]")
        self.row("307", f"A tank for {tank} cr raises storage from {small} to {large}. A repair costs {repair} cr", f"The station carries {tank} more. The {repair} are upkeep of the period")
        self.row("307", f"Permit for {days} days, cost {price} cr",
                 f"{price} ÷ {days} = {price // days} a day. After {gone} days {price} − {price // days * gone} = {price - price // days * gone} is left. "
                 f"After {days + 1} days it has cost {min(price, price // days * (days + 1))}, not {price // days * (days + 1)}")
        held, bid, charge = 80, 50, 1
        self.row("307", f"A hauler carried at {held} cr is offered for sale. An independent bid is {bid} cr, the fee {charge} cr",
                 f"It would bring {bid} − {charge} = {bid - charge}. Written off {held} − {bid - charge} = {held - (bid - charge)}")
        whole, core = 160, 60
        self.row("307", f"Station of {whole} cr (core {core}, founding fee {whole - core}) is dismantled, the core comes back",
                 f"Core returns at {core}. Loss {whole} − {core} = {whole - core}")
        price, held, fee = 840, 700, 40
        self.row("307", f"Station sold for {price} cr, carried at {held}, fees {fee}", f"Gain {price} − {held} = {price - held} and fees {fee}, on two lines. Together {price - held} − {fee} = {price - held - fee}")
        worth = [500, 100, 100]
        parts = [p // 100 for p in share(price * 100, worth)]
        self.row("307", f"The buyer shares {price} cr over facilities, stock and a ship worth {worth[0]}, {worth[1]} and {worth[2]}",
                 f"{price} × 5 ÷ 7 = {parts[0]}, then {parts[1]} and {parts[2]}")

    def test_308_freight(self):
        price, cost, freight = 90, 60, 8
        self.has("308", f"A sealed lot that cost {cost} cr goes to an independent buyer for {price} cr, payable on delivery. The seller pays the carrier {freight} cr.")
        self.row("308", "Revenue", price, "", freight)
        self.row("308", "Cost", f"{cost} + {freight}", "", "own costs")
        self.row("308", "Profit", f"{price} − {cost} − {freight} = {price - cost - freight}", 0, f"{freight} less own costs")
        self.row("308", "Stock after delivery", 0, price, 0)
        self.has("308", f"The stock costs {cost} + {freight} = {cost + freight} cr and there is no profit.")
        self.drawn(f"sets {freight} cr aside", f"own goods on the way {cost}", f"sales {price}, cost {cost}, freight {freight}",
                   f"service revenue {freight}", f"stock {price}, owes {price}", f"pays {price}")

    def test_308_what_comes_back(self):
        crates, each, out, back, again = 10, 300, 800, 4, 500
        shelves = Shelves({"Aurora": [crates, crates * each], "Borealis": [0, 0]})
        whole = crates * each
        shelves.trip(1, "Aurora", "Borealis", crates, out)
        there = shelves.held["Borealis"][1]
        shelves.trip(2, "Borealis", "Aurora", back, again)
        (home, cheap, _), (away, rest, _) = shelves.held["Aurora"], shelves.held["Borealis"]
        went = there - rest
        self.assertEqual((home, away), (back, crates - back))
        self.has("308", f"{crates} crates at {cr(each)} cr leave Aurora for Borealis, and the trip costs {cr(out)} cr. {back} of them come back, and that trip costs {cr(again)} cr.")
        self.row("308", "Before", cr(whole), "", "")
        self.row("308", f"All at Borealis: {cr(whole)} + {cr(out)}", "", cr(there), "")
        self.row("308", f"{back} leave: {cr(there)} × {back} ÷ {crates} = {cr(went)}", "", cr(rest), "")
        self.row("308", f"They arrive with {cr(went)} + {cr(again)} = {cr(went + again)}. They had left with {back} × {cr(each)} = {cr(back * each)}",
                 cr(cheap), cr(rest), cr(shelves.freight))
        together = cheap + rest + shelves.freight
        self.assertEqual(together, whole + out + again)
        self.has("308", f"{cr(cheap)} + {cr(rest)} + {cr(shelves.freight)} = {cr(together)}, and {cr(whole)} + {cr(out)} + {cr(again)} = {cr(together)}.")
        self.has("308", f"the same {back} crates on the same shelf would cost {cr(went + again)} cr")

    def test_308_a_dearer_shelf(self):
        crates, old, fare, more, dear, back, again = 10, 3000, 1000, 10, 8000, 4, 200
        shelves = Shelves({"Aurora": [crates, old], "Borealis": [0, 0]})
        shelves.trip(1, "Aurora", "Borealis", crates, fare)
        shelves.buy("Borealis", more, dear)
        units, worth, added = shelves.held["Borealis"]
        shelves.trip(2, "Borealis", "Aurora", back, again)
        came, left, limit = back * worth // units + again, back * old // crates, added * back // units + again
        self.assertEqual((shelves.freight, shelves.held["Aurora"][:2]), (limit, [back, came - limit]))
        self.has("308", f"{crates} crates that cost {cr(old)} cr come to Borealis for {cr(fare)} cr. There lie {more} more, bought for {cr(dear)} cr.",
                 f"So {units} crates cost {cr(old)} + {cr(fare)} + {cr(dear)} = {cr(worth)} cr, and {cr(added)} cr of it are from a trip. {back} of them go back for {cr(again)} cr.",
                 f"They arrive with {back} × {cr(worth // units)} + {cr(again)} = {cr(came)} cr. As many had left with {back} × {cr(old // crates)} = {cr(left)} cr.",
                 f"That is {cr(came)} − {cr(left)} = {cr(came - left)} cr less, but only {cr(added)} × {back} ÷ {units} + {cr(again)} = {cr(limit)} cr came from trips.",
                 f"So {cr(limit)} cr are freight, and the crates cost {cr(came)} − {cr(limit)} = {cr(came - limit)} cr.")

    def test_308_the_same_ship_twice(self):
        units, cost, fare, ship = 10, 10000, 800, "hold:pilot-1"
        freight = []
        for holds in ((ship,), ()):
            shelves = Shelves({"Aurora": [units, cost], "Quarry": [units, cost], "Borealis": [0, 0], ship: [0, 0]}, holds=holds)
            shelves.trip(1, "Aurora", ship, units, 0)
            shelves.trip(1, ship, "Borealis", units, 0)
            shelves.trip(2, "Quarry", "Borealis", units, fare)
            held, worth, _ = shelves.held["Borealis"]
            shelves.trip(3, "Borealis", ship, units, 0)
            freight.append((shelves.freight, shelves.held[ship][1]))
        loaded = worth * units // held
        self.assertEqual(freight, [(0, loaded), (loaded - cost, cost)])
        self.has("308", f"{units} water that cost {cr(cost)} cr go to Borealis in the hold of pilot-1. {units} more, bought for {cr(cost)} cr, come there on a trip for {cr(fare)} cr. "
                 f"Then pilot-1 loads {units} of the {held}. They cost {cr(worth)} × {units} ÷ {held} = {cr(loaded)} cr, and none of it is freight. "
                 f"If the hold were a place, water would have come back to it, and {cr(loaded)} − {cr(cost)} = {cr(loaded - cost)} cr would be a cost of the period.",
                 "Goods that come back to a place ([108] (6)) within the idle limit ([318]) cost at most what as many units cost when they left it")

    def test_308_a_hold_on_the_way_changes_nothing(self):
        chance = random.Random(3083)
        for _ in range(300):
            stations, ships = ["a", "b", "c"], ["hold-1", "hold-2"]
            goods = {place: [chance.randint(5, 30), chance.randint(0, 9000)] for place in stations}
            straight, loaded = Shelves(goods), Shelves({**goods, **{ship: [0, 0] for ship in ships}}, holds=ships)
            for day in range(1, chance.randint(2, 12)):
                source, target = chance.sample(stations, 2)
                units, fare, ship = chance.randint(1, max(1, straight.held[source][0])), chance.randint(0, 900), chance.choice(ships)
                if straight.held[source][0] >= units:
                    straight.trip(day, source, target, units, fare)
                    loaded.trip(day, source, ship, units, 0)
                    loaded.trip(day, ship, target, units, fare)
            self.assertEqual((loaded.freight, [loaded.held[place] for place in stations]), (straight.freight, [straight.held[place] for place in stations]))

    def test_308_no_circle_makes_goods_dearer(self):
        chance = random.Random(308)
        for _ in range(400):
            places = ["a", "b", "c", "d"][: chance.randint(2, 4)]
            units, worth = chance.randint(1, 30), chance.randint(0, 9000)
            shelves, spent, trips = Shelves({p: [units, worth] if p == "a" else [0, 0] for p in places}), 0, 0
            for _ in range(chance.randint(1, 12)):
                source = chance.choice([p for p in places if shelves.held[p][0]])
                cost = chance.randint(0, 900)
                shelves.trip(1, source, chance.choice(places), chance.randint(1, shelves.held[source][0]), cost)
                spent, trips = spent + cost, trips + 1
            for source in places[1:]:
                if shelves.held[source][0]:
                    cost = chance.randint(0, 900)
                    shelves.trip(2, source, "a", shelves.held[source][0], cost)
                    spent, trips = spent + cost, trips + 1
            self.assertEqual(shelves.held["a"][0], units)
            self.assertLessEqual(shelves.held["a"][1], worth + trips)
            self.assertEqual(sum(g[1] for g in shelves.held.values()) + shelves.freight, worth + spent)
        around = Shelves({"a": [10, 3000], "b": [0, 0], "c": [0, 0]})
        for source, target, cost in [("a", "b", 800), ("b", "c", 500), ("c", "a", 400)]:
            around.trip(1, source, target, 10, cost)
        self.assertEqual((around.held["a"], around.freight), ([10, 3000, 0], 1700))
        slow = Shelves({"a": [10, 3000], "b": [0, 0]})
        slow.trip(1, "a", "b", 10, 800)
        slow.trip(9, "b", "a", 10, 500)
        self.assertEqual((slow.held["a"], slow.freight), ([10, 4300, 1300], 0))

    def test_309_loss_and_recovery_stay_apart(self):
        ship, crates, each, paid, back = 80, 10, 30, 60, 4
        lost, found = ship + each, share(each * 100, [back, crates - back])[0] // 100
        self.row("309", f"pilot-2 loses a ship carried at {ship} cr with {crates} crates that cost {each} cr", "cr")
        self.row("309", f"Loss: {ship} + {each}", lost)
        self.row("309", "Insurance pays", paid)
        self.row("309", f"pilot-1 picks up {back} of the {crates} crates: {each} × {back} ÷ {crates}", found)
        self.row("309", f"Recoveries: {paid} + {found}", paid + found)
        self.row("309", f"Net, shown beside and never instead: {lost} − {paid + found}", lost - paid - found)

    def test_309_a_policy_that_ends_early(self):
        left, new, returned = 14, 21, 13
        self.has("309", "If the policy ends early, because it paid, the ship is gone or a new one takes its place, what the insurer gives back is your own money. The rest is used up that day.",
                 f"{left} cr of a premium are left when a policy for {new} cr takes the place of the old one, and the insurer gives {returned} cr back. So {new} − {returned} = {new - returned} cr are paid. "
                 f"The new advance is {new} cr, and {left} − {returned} = {left - returned} cr is used up. Had the ship been captured, all {left} cr would be used up that day.")
        advance, cash = new - left, returned - new
        self.assertEqual(advance + cash, returned - left)

    def test_310_interest(self):
        lent, days, interest, passed = 100, 10, 10, 4
        due = share(interest * 100, [passed, days - passed])[0] // 100
        self.has("310", f"Lantern lends Vega {lent} cr for {days} days at {interest} cr of interest. After {passed} days Lantern has a claim of {lent} "
                 f"and interest of {interest} × {passed} ÷ {days} = {due}. Vega's books show the same {due} as a cost.")

    def test_310_pledged_twice(self):
        ship, loans = 80, [60, 50]
        self.assertTrue(all(loan <= ship for loan in loans) and sum(loans) > ship)
        self.has("310", f"A ship carried at {ship} cr secures one loan of {loans[0]} cr and another of {loans[1]} cr. Each looks covered. "
                 f"Together {loans[0]} + {loans[1]} − {ship} = {sum(loans) - ship} cr are not.", "A thing pledged for two debts is printed with both.")

    def test_311_tax(self):
        result, before, rate = 110, 60, 10
        self.row("311", f"Taxable result {result} cr, loss from before {before} cr, rate {rate} %",
                 f"({result} − {before}) × {rate} ÷ 100 = {(result - before) * rate // 100}")
        week, inside = 14, 3
        self.row("311", f"Property tax of {week} cr for a week, {inside} of its 7 days in the period", f"{week} × {inside} ÷ 7 = {share(week * 100, [inside, 7 - inside])[0] // 100}")

    def test_310_a_bill_that_nobody_pays(self):
        cost, price = 80, 200
        self.has("310", f"A friend buys plates that cost {cost} cr for {price} cr and never pays. Lantern gives the claim up. The result is {price} − {cost} − {price} = {up(-cost)} cr. "
                 f"As a gift to the friend it would read {price} − {cost} = {up(price - cost)} cr.", "a claim that the group gives up, whoever owed it")

    def test_312_a_debt_that_a_friend_forgives(self):
        lost, forgiven = 40, 500
        self.has("312", f"Lantern loses {lost} cr in a week. A friend forgives a loan of {forgiven} cr. That is a contribution, and the result stays {up(-lost)} cr. "
                 f"As a gain it would read {forgiven} − {lost} = {up(forgiven - lost)} cr.")
        self.has("314", "If the game, or somebody without a tie, forgives the debt, or if it ends without payment, that is a one-time gain.")

    def test_312_money_for_one_night(self):
        held, owed, given, day, back = 100, 300, 500, 7, 9
        self.assertLessEqual(back - day, 7)
        self.has("312", f"Lantern has {held} cr and owes {owed} cr. On day {day} a friend pays in {given} cr, and on day {back} the friend gets it back. So it was a loan. "
                 f"At the close of day {day} the assets are {held} + {given} = {held + given} cr and the debts {owed} + {given} = {owed + given} cr, "
                 f"and {held + given} − {owed + given} = {up(held - owed)} cr. As a contribution it would read {held + given} − {owed} = {up(held + given - owed)} cr.",
                 "What goes back to its giver within the idle limit ([318]) was a loan from the start.")
        self.row("805", "What came within the idle limit ([318]) before the end, or after it up to the cutoff to pay a claim: all that anybody paid in ([312]), also who joined, and all that a related or unknown party paid or gave up beyond independent prices ([403]). A friend's low price counts once the goods are sold, used or lost",
                 "It was a loan, and the group owes it back. The result stays: its third answer leaves the deal out", "It stays")

    def test_312_a_gift_of_old_plates(self):
        cost, brings = 80, 10
        self.has("312", f"10 plates that cost {cost} cr would bring {brings} cr. They go to a friend for nothing. The distribution is {brings} cr, and {cost} − {brings} = {cost - brings} cr are a loss.")

    def test_312_support(self):
        paid, bonus = 840, 40
        self.has("312", f"Kestrel is paid {exact(paid)} cr for a delivery. The receipt shows a Reserve bonus of {exact(bonus)} cr. "
                 f"Services are {exact(paid)} − {exact(bonus)} = {exact(paid - bonus)} cr and support is {exact(bonus)} cr.")

    def test_313_rights(self):
        treaty, berth, days, passed = 50, 60, 30, 10
        used = share(berth * 100, [passed, days - passed])[0] // 100
        self.has("313", f"Lantern pays {treaty} cr to sign a treaty and {berth} cr for a berth that is fixed for {days} days. After {passed} days the treaty has cost {treaty}. "
                 f"The berth has cost {berth} × {passed} ÷ {days} = {used} and {berth - used} are left.")

    def test_313_a_licence_without_an_end(self):
        licence, materials, work, empire = 500, 300, 40, 30
        self.has("313", f"Lantern pays {licence} cr for the right to build one kind of hull. It has no end date and stays {licence} cr. "
                 f"The first ship takes materials of {materials} cr, work of {work} cr and the empire's share of {empire} cr. "
                 f"It costs {materials} + {work} + {empire} = {materials + work + empire} cr.")

    def test_302_money_now_for_something_later(self):
        price, term, passed = 60, 30, 10
        earned = price * passed // term
        self.has("302", "Money now for something later is never a sale on that day.",
                 f"Vega pays Lantern {price} cr for a berth at Aurora for {term} days. After {passed} days {price} × {passed} ÷ {term} = {earned} cr are earned, and {price} − {earned} = {price - earned} cr are unearned.")
        for what in ("Goods or work still to come", "A time, such as a berth, a cover or an option", "A promise without an end, or nobody stated one"):
            self.has("302", f"| {what} | A debt (unearned) |")
        for what, kind in {"A part of later sales or output": "A loan ([310] (8))", "A thing that comes back, or that you go on using": "A loan ([317] (8))", "A part of what is left after all costs": "Capital ([902])"}.items():
            self.row("302", what, kind, "Never")
        self.has("301", "What is only promised for later fails the second ([302] (6)).")
        self.has("902", "Borrowing creates a debt, and so does money for a part of later sales ([310] (8)).")

    def test_310_a_part_of_the_sales(self):
        lent, total, sales = 1000, 1500, 3000
        paid = sales // 10
        back = Fraction(paid * lent, total)
        self.assertEqual(back.denominator, 1)
        self.has("310", f"Sales of {sales:,} cr bring Vega {sales:,} ÷ 10 = {paid} cr. Of these {paid} × {lent:,} ÷ {total:,} = {back} pay the loan back, and {paid} − {back} = {paid - back} cr are interest.")
        cost, price, rent, cycles = 80, 500, 5, 100
        self.assertEqual(rent * cycles, price)
        self.has("310", f"each cycle pays back {rent} × {price} ÷ {rent * cycles} = {rent} cr. As a sale it would show {price} − {cost} = +{price - cost} cr now, and {cycles} × {rent} = {cycles * rent} cr of rent later.")
        self.has("317", "nor what the group goes on using, unless it pays what others pay ([403]).")

    def test_314_rent(self):
        rate, cycle, paid = 3, 100 * 10, 200
        cycles = 24 * 60 * 60 // cycle
        self.row("314", f"Rent of {rate} cr a cycle, one day", "cr")
        self.row("314", f"{cycles} finished cycles: {cycles} × {rate}", cycles * rate)
        self.row("314", "Paid", paid)
        self.row("314", f"Still owed: {cycles * rate} − {paid}", cycles * rate - paid)
        cheap, dear = 40, 4
        self.has("314", f"When the rate changes, each cycle counts at its own: {cheap} cycles at {rate} cr and {cycles - cheap} at {dear} cr are {cheap} × {rate} + {cycles - cheap} × {dear} = {cheap * rate + (cycles - cheap) * dear} cr.")

    def test_309_who_did_it(self):
        lost, friend = 64, 40
        self.has("309", "Name who did it, if the game or a witness says so.",
                 f"Goods of {lost} cr were robbed at Quarry this week. The cause is the same for all of them. The names say that {friend} cr went to a friend of the officer, and {lost} − {friend} = {lost - friend} cr to raiders.")
        self.has("317", "goods held and what it took ([309]).")

    def test_310_interest_is_no_part_of_a_ship(self):
        lent, term, whole, passed = 100, 10, 10, 4
        interest = whole * passed // term
        self.has("310", f"If Vega builds a ship with the {lent} cr, the ship costs {lent} and not {lent} + {interest} = {lent + interest} cr.")

    def test_310_borrowed_fuel(self):
        lent, burned, price, later = 100, 40, 2, Fraction(5, 2)
        debt, paid = burned * price, burned * later
        self.has("310", f"Vega lends Lantern {lent} fuel. Lantern burns {burned} of them while others ask {price} cr: {burned} × {price} = {debt} cr of fuel, and a debt of {debt} cr. Two days later it buys {burned} for {cr(int(later * 100))} cr each and gives all {lent} back. "
                        f"That took {burned} × {cr(int(later * 100))} = {paid} cr: {debt} for what was burned, and {paid} − {debt} = {paid - debt} cr as another cost.")
        self.has("301", "in return for work or goods, the debt cancelled is the price.")

    def test_314_for_those_who_stay(self):
        hauler, days, stayed = 84, 28, 7
        owed = Fraction(hauler * stayed, days)
        self.assertEqual(owed, 21)
        self.has("314", f"Whoever stays {days} days gets a hauler of {hauler} cr. After {stayed} days {hauler} × {stayed} ÷ {days} = {owed} cr are earned and owed. If the pilot leaves then, nobody has paid for that work, and the {owed} cr are a contribution ([312]).")

    def test_314_pay(self):
        sales, tenth = 60, 10
        pay = sales // tenth
        self.has("314", f"pilot-2 sells goods of the group for {sales} cr and may keep one tenth. Sales are {sales} cr and pay is {sales} ÷ {tenth} = {pay} cr. "
                 f"Of the {sales} cr in the wallet, {pay} are owed to pilot-2 and {sales} − {pay} = {sales - pay} belong to the group.")

    def test_315_customs(self):
        assessed, wallet, goods = 50, 30, 12
        self.has("315", f"Customs assess {assessed} cr, collect the {wallet} cr in the wallet and seize goods that cost {goods} cr. "
                 f"The cost is {wallet} + {goods} = {wallet + goods} cr. The note shows {assessed} − {wallet} = {assessed - wallet} cr that were never collected.")

    def test_310_cover_for_freight(self):
        cover, fee, premium = 200, 25, 6
        debt = self.debt(cover)
        for row in (("Vega posts a package at Aurora, covered for 200 cr", "Books of Aurora's owner, cr"), ("Posted: the fee", fee), ("On its way: the most it could cost, shown and not booked", cover),
                    ("Lost by Kestrel: the premium is earned", premium), ("The cover is paid to Vega", up(-cover)), (f"Result: {fee} + {premium} − {cover}", up(fee + premium - cover)),
                    (f"Later Kestrel pays its debt ([316] (5)): {cover} + {debt - cover}", debt)):
            self.row("310", *row)

    def debt(self, cover):
        more, least = map(int, re.search(r"a carrier owes the cover and (\d+) % more, at least (\d+) cr more", self.words("316")).groups())
        self.assertEqual((more, least), (10, 100))
        return cover + max(cover * more // 100, least)

    def test_316_exposure(self):
        dear, cheap, bare = 3000, 200, 500
        self.row("316", f"A package covered for {dear:,} cr: cover + 10 %", f"{self.debt(dear):,}")
        self.row("316", f"A package covered for {cheap} cr: cover + {self.debt(cheap) - cheap}", self.debt(cheap))
        self.row("316", "A package without cover: the game's fixed debt", bare)
        self.row("316", f"Together: {self.debt(dear):,} + {self.debt(cheap)} + {bare}", f"{self.debt(dear) + self.debt(cheap) + bare:,}")

    def test_317_round_trip(self):
        cost, sold, back = 100, 200, 210
        self.has("317", f"Ten units that cost {cost} cr are sold to Vega for {sold} cr and bought back for {back} cr.")
        self.row("317", "Sales", sold, 0)
        self.row("317", "Profit", f"{sold} − {cost} = {sold - cost}", f"{sold} − {back} = {up(sold - back)}")
        self.row("317", "Stock", back, cost)

    def test_317_bought_first(self):
        units, cost, bought, sold = 10, 100, 210, 200
        shelf, whole = {"aurora": (units, cost)}, cost + bought
        found = [to_and_fro(shelf, [(there, "in", units, bought, "aurora"), (back, "out", units, sold, "aurora")]) for there, back in ((1, 2), (1, 1), (2, 1))]
        self.assertEqual(found, [{"sold": 0, "result": sold - bought, "shelf": shelf}] * 3)
        average = share(whole, [units, units])[0]
        self.assertEqual(to_and_fro(shelf, [(1, "in", units, bought, "aurora"), (9, "out", units, sold, "aurora")])["result"], sold - average)
        self.has("317", f"Ten units that cost {cost} cr are on the shelf. Vega sells Lantern ten more for {bought} cr and buys ten for {sold} cr, a day later or in the same tick. "
                 f"At the average they would cost {units} × {whole} ÷ {2 * units} = {average} cr, and two trades that change nothing would earn {sold} − {average} = {sold - average} cr. "
                 f"They leave at the price they came for: {sold} − {bought} = {up(sold - bought)} cr. The shelf holds {cost} + {bought} − {bought} = {cost} cr as before.",
                 "In the other order it is the same: what was bought from a party and goes back to it was not bought.", "The oldest deal is matched first, and each unit once.",
                 "What goes back leaves at the price it came for, as priced units, at most with all that its pool holds.")
        self.row("317", "At the same moment", "What comes in counts first ([205]). So it was bought and goes back, before anything else leaves")
        self.has("205", "Then take out what goes back to its seller ([317] (6)). Everything else that leaves at that moment takes the same average cost.")
        self.has("303", "Only what goes back to its seller leaves at the price it came for ([317] (6)).")

    def test_317_one_partner_at_two_stations(self):
        units, paid, brought, trips = 10, 80, 120, 3
        deals = [deal for trip in range(trips) for deal in ((2 * trip, "in", units, paid, "aurora"), (2 * trip + 1, "out", units, brought, "borealis"))]
        hauled = [(day, way, count, price, "borealis") for day, way, count, price, _ in deals]
        apart, matched = to_and_fro({}, hauled, limit=-1), to_and_fro({}, hauled, outsider=False)
        self.assertEqual([apart["sold"], apart["result"], matched["sold"], matched["result"]], [trips * brought, trips * (brought - paid), 0, trips * (brought - paid)])
        self.has("317", f"Three times in a week the shop buys {units} plates from Kestrel at Aurora for {paid} cr, brings them to Borealis and sells them to Kestrel for {brought} cr. "
                 f"Each trip earns {brought} − {paid} = {brought - paid} cr, all three {trips} × {brought - paid} = {trips * (brought - paid)} cr, and the shop pays. "
                 f"Matched, the same week would show no sale, and {trips * (brought - paid)} cr of one-time gains.")
        self.row("317", "At another place ([108] (6))", "Both deals stand if the party is independent, autonomous or authority ([101]): what lies at another station is another thing, also a ship or a facility. "
                 "From anybody else, or if nobody wrote the station down, they are matched")

    def test_317_two_pilots_of_one_faction(self):
        units, cost, sold, back, bids = 10, 100, 200, 210, 90
        stands = to_and_fro({"aurora": (units, cost)}, [(1, "out", units, sold, "aurora"), (3, "in", units, back, "aurora", "another pilot")])
        [(held, worth)] = stands["shelf"].values()
        self.assertEqual((stands["result"], held, worth), (sold - cost, units, back))
        self.has("317", "an organization with all its pilots on one line ([101] (14)).",
                 f"The shop sells {units} plates that cost {cost} cr to one pilot of Vega for {sold} cr, and buys {units} from another one for {back} cr. Nobody can tell whether the two are one hand, and Vega is independent, so both deals stand. "
                 f"The report prints Vega on one line with both sums, {sold} and {back}. Others bid {bids} cr for {units} plates, so {back} − {bids} = {back - bids} cr are written off ([306]), "
                 f"and {sold} − {cost} − {back - bids} = {up(sold - cost - (back - bids))} cr are left.")

    def test_317_through_a_hold(self):
        units, cost, sold, back = 10, 100, 200, 210
        store = {"aurora": (units, cost)}
        bought = lambda *station: to_and_fro(store, [(1, "out", units, sold, "aurora"), (3, "in", units, back, "hold:ship-1", *station)])
        self.assertEqual([bought("aurora"), bought(None)], [{"sold": 0, "result": sold - back, "shelf": {"aurora": (0, 0), "hold:ship-1": (units, cost)}}] * 2)
        self.assertEqual([bought()["result"], bought("borealis")["result"]], [sold - cost] * 2)
        self.has("108", "In the books a store, a locker and the hold of a ship are places of their own, each with its own pool ([303]). An entry about one of them names the station too. Where a rule asks what comes back to a place, or what others bid there "
                 "([308] (3), [317] (6), [403] (8)), the place is the station, with every locker and every docked ship. A ship on its way is at no station.")
        self.has("317", f"The store at Aurora sells Vega {units} plates that cost {cost} cr for {sold} cr. Two days later a ship that is docked there buys them back for {back} cr. "
                 f"Store and ship are at one station, so the plates came back: {sold} − {back} = {up(sold - back)} cr. "
                 f"If the hold were another place, both deals would stand, and the shop would show {sold} − {cost} = {up(sold - cost)} cr.")

    def test_317_the_order_changes_nothing(self):
        draw = random.Random(3170)
        for _ in range(500):
            units, cost, bought, sold = draw.randrange(1, 30), draw.randrange(900), draw.randrange(900), draw.randrange(900)
            shelf = {"aurora": (units, cost)}
            ways = [to_and_fro(shelf, [(there, "in", units, bought, "aurora"), (back, "out", units, sold, "aurora")]) for there, back in ((1, 2), (1, 1), (2, 1))]
            self.assertEqual(ways, [{"sold": 0, "result": sold - bought, "shelf": shelf}] * 3)
        for _ in range(500):
            held, deals = draw.randrange(40, 80), []
            stock = {"aurora": (held, draw.randrange(4000))}
            for day in sorted(draw.randrange(20) for _ in range(draw.randrange(2, 9))):
                way, units = draw.choice(("in", "out")), draw.randrange(1, 12)
                units = units if way == "in" else min(units, held)
                if units:
                    held += units if way == "in" else -units
                    deals.append((day, way, units, draw.randrange(900), "aurora"))
            end = to_and_fro(stock, deals)
            [(left, worth)] = end["shelf"].values()
            cash = sum(price if way == "out" else -price for _, way, _, price, _ in deals)
            self.assertEqual((left, end["result"]), (held, cash + worth - stock["aurora"][1]))
            self.assertGreaterEqual(min(left, worth, end["sold"]), 0)

    def test_317_a_ship_on_a_round_trip(self):
        cost, sold, back = 80, 500, 500
        true = undone(cost, sold, back)
        self.assertEqual(sold - back, true["result"])
        self.has("317", f"A hauler that cost {cost} cr goes to a friend for {sold} cr and comes back two days later for {back} cr. The two trades bring {sold} − {back} = {true['result']} cr, "
                 f"and the ship stands at {true['stock']} cr as before. Without the rule Lantern earned {sold} − {cost} = {sold - cost} cr and owned a ship of {back} cr.",
                 "This holds for goods, and for ships, facilities and rights of one kind.")

    def test_317_a_buyer_who_joins(self):
        cost, sold = 80, 100
        true = undone(cost, sold)
        self.assertEqual(sold + true["stock"] - cost, true["result"] + true["paid in"])
        self.has("317", f"10 plates that cost {cost} cr go to pilot-7 for {sold} cr. Two days later the pilot joins and brings them along. Nothing was sold. "
                 f"The plates cost {true['stock']} cr as before, and the {true['paid in']} cr are what the pilot paid in. Without the rule Lantern earned {sold} − {cost} = {sold - cost} cr and owned plates of {sold} cr.")
        self.has("101", "What they had bought from the group comes back as in [317] (6).")

    def test_317_half_of_it_comes_back(self):
        units, cost, price, bid, back = 10, 80, 80, 3, 5
        stays, (kept, gone), (returned, paid) = units - back, share(cost, [back, units - back]), share(price, [back, units - back])
        fair = stays * bid
        self.has("317", f"A friend pays {price} cr for {units} crates that cost {cost} cr. Others bid {bid} cr each for ten of them. Two days later {back} crates come back for {returned} cr. "
                 f"The other {stays} stay sold: {paid} − {gone} = {paid - gone} cr. Without friends they bring {stays} × {bid} = {fair} cr, and {fair} − {gone} = {up(fair - gone)} cr. What came back is no part of that.")
        self.row("317", "In part", "What stays away is a sale of its own, at its share of the price. The independent price tests those units alone ([403])")
        self.assertEqual((undone(kept, returned, returned), kept + gone), ({"result": 0, "stock": kept, "paid in": 0}, cost))
        draw = random.Random(317)
        for _ in range(300):
            weights = [draw.randrange(20), draw.randrange(1, 20)]
            costs, prices = share(draw.randrange(200), weights), share(draw.randrange(200), weights)
            back_for = draw.randrange(200)
            whole = sum(prices) - back_for - (sum(costs) - costs[0])
            self.assertEqual(undone(costs[0], prices[0], back_for)["result"] + prices[1] - costs[1], whole)

    def test_317_agreed_to_come_back(self):
        cost, paid, back = 80, 100, 101
        self.has("317", f"10 plates that cost {cost} cr go to a friend for {paid} cr. Ten days later they come back for {back} cr, as agreed. "
                 f"Stock stays {cost} cr, and the group owes {paid} cr. Nothing is earned, and {back} − {paid} = {back - paid} cr is interest. "
                 f"If Lantern had paid the {paid} cr and the friend were to take the plates back for {back} cr, the friend would owe {paid} cr, and Lantern would hold plates of a friend.",
                 "In the other order it is the same: what is bought with an agreement to give it back is a loan that the group gives, and the goods are not its own ([102]).")

    def test_317_two_good_deals(self):
        cost, sold, bought = 100, 200, 200
        self.assertEqual(sold - bought, 0)
        self.has("317", f"Lantern sells Vega plates that cost {cost} cr for {sold} cr, and buys crates from Vega for {bought} cr. "
                 f"Its cash is as before, and its profit is {sold} − {cost} = {up(sold - cost)} cr. The report prints Vega with both sums, {sold} and {bought},")

    def test_317_a_ship_for_one_credit(self):
        cost, paid, bid = 80, 1, 90
        self.has("317", f"The second pilot of an officer buys a hauler that cost Lantern {cost} cr. The price is {paid} cr. Vega had offered {bid} cr. "
                 f"The books show what was paid: {paid} − {cost} = {up(paid - cost)} cr. The list of related parties shows what the price cost Lantern: {bid} − {paid} = {bid - paid} cr.")

    def test_318_what_keeps_a_claim_alive(self):
        lent, amount, due, week, month = 1, 100, 300, 7, 30
        starts = runs_from(lent, due)
        self.has("318", f"On day {lent} Lantern lends a friend {amount} cr until day {due}.",
                 f"The age runs from day {lent} + {month} = {starts}. After day {starts} + {week} = {starts + week} the limit is past, and the {amount} cr become a cost.")
        self.assertEqual([runs_from(1, 20), runs_from(1, 31), runs_from(1, 32), runs_from(1)], [20, 31, 31, 1])
        self.has("318", "A payment is evidence only if it was all that was due by then.")
        cents = [(when, 1, amount * 100) for when in range(8, 60, 7)]
        instalments = [(when, 1000, 1000) for when in range(8, 60, 7)]
        self.assertEqual([last_word(1, cents), last_word(1, instalments)], [1, 57])

    def test_318_a_short_limit_finds_what_comes_back(self):
        patience = lambda policy: policy
        looks = lambda policy: max(policy, 7)
        self.assertEqual([(patience(days), looks(days)) for days in (0, 3, 7, 30)], [(0, 7), (3, 7), (7, 7), (30, 30)])
        self.has("318", "The policy may set less for a kind of open item, or up to 30 days with a reason that is printed. "
                 "Where a rule looks for what comes back ([308], [312], [317]) or came in late ([805]), the limit is never less than 7 days.")
        self.has("206", "The policy may set up to three days with a reason that is printed, and never less than one.")

    def test_318_a_loan_that_pays_a_loan(self):
        lent, first, back, again = 100, 1, 30, 31
        self.assertEqual(loan_ages([(first, lent), (back, -lent), (again, lent)]), {first: lent})
        self.has("318", f"A friend pays back {lent} cr on day {back}. On day {again} Lantern lends the same friend {lent} cr. "
                 f"In fact {lent} − {lent} = 0 cr have come back, so the new claim is as old as the first loan.")
        self.assertEqual(loan_ages([(first, lent), (back - 1, lent), (back, -lent)]), {first: lent})
        self.assertEqual(loan_ages([(first, lent), (back, -lent), (back + 7, lent)]), {first: lent})
        self.assertEqual(loan_ages([(first, lent), (back, -lent), (back + 8, lent)]), {back + 8: lent})
        self.assertEqual(loan_ages([(first, lent), (back, -60), (again, lent)]), {first: 40 + 60, again: 40})
        weekly = [(when + shift, lent * sign) for when in range(8, 80, 8) for shift, sign in ((0, -1), (1, 1))]
        self.assertEqual(loan_ages([(first, lent), *weekly]), {first: lent})

    def test_318_new_loans_never_make_a_claim_younger(self):
        draw = random.Random(318)
        for _ in range(2000):
            owed, dealings = 0, []
            for when in sorted(draw.sample(range(1, 60), draw.randrange(1, 9))):
                amount = draw.randrange(1, 50) if not owed or draw.random() < 0.5 else -draw.randrange(1, owed + 1)
                owed += amount
                dealings.append((when, amount))
            strict, lax = loan_ages(dealings), loan_ages(dealings, -1)
            self.assertEqual((sum(strict.values()), sum(lax.values())), (owed, owed))
            for when in range(1, 60):
                old = lambda ages: sum(amount for since, amount in ages.items() if since <= when)
                self.assertGreaterEqual(old(strict), old(lax))

    def test_318_idle_job(self):
        cost, back = 70, 25
        self.has("318", f"A job took in {cost} cr nine days ago and has not run since. Cancelling it would return goods that cost {back} cr. Carry {back}. "
                 f"The cost is {cost} − {back} = {cost - back} cr, as waste.", "3. The limit is 7 days.")

    def test_401_one_bid(self):
        depth, price, spare = 10, 2, [10, 10]
        assigned, left = [], depth
        for units in spare:
            assigned.append(min(units, left))
            left -= assigned[-1]
        self.row("401", f"Two sites, one bid for {depth} units at {price} cr", "Aurora", "Borealis", "Together")
        self.row("401", "Spare units", *spare, sum(spare))
        self.row("401", "Assigned to the bid", *assigned, sum(assigned))
        self.row("401", "Can bring", *[f"{a * price} cr" for a in assigned], f"{sum(assigned) * price} cr")
        self.row("401", "Unmatched", *[s - a for s, a in zip(spare, assigned)], sum(spare) - sum(assigned))

    def test_402_parts_sum_to_the_change(self):
        old, new, reported = {"Aurora": (10, 500), "Borealis": (10, 700)}, {"Aurora": (18, 550), "Borealis": (6, 800)}, 118
        for place in old:
            self.row("402", place, old[place][0], exact(old[place][1]), new[place][0], exact(new[place][1]))
        known, now = (sum(u * p for u, p in side.values()) // 100 for side in (old, new))
        before, after = (sum(u for u, _ in side.values()) for side in (old, new))
        placed = sum(new[p][0] * old[p][1] for p in new) // 100
        average = known // before
        was, then = (" + ".join(f"{side[p][0]} × {cr(old[p][1])}" for p in side) for side in (old, new))
        steps = [known - reported, 0, 0, (after - before) * average, placed - after * average, now - placed]
        self.assertEqual(sum(steps), now - reported)
        self.row("402", f"Why sales rose from {reported} to {now}", "Working", "cr")
        self.row("402", "Restated history", f"({was}) − {reported}", up(steps[0]))
        self.row("402", "Method", "no change", 0)
        self.row("402", "Started and stopped", "none", 0)
        self.row("402", "Quantity", f"({after} − {before}) × {average}", up(steps[3]))
        self.row("402", "Place or restriction", f"({then}) − {after} × {average}", up(steps[4]))
        self.row("402", "Price", f"{now} − ({then})", up(steps[5]))
        self.row("402", "Change", f"{now} − {reported}", up(now - reported))
        self.has("402", f"{steps[0]} + 0 + 0 + {steps[3]} − {-steps[4]} + {steps[5]} = {sum(steps)}.")

    def test_403_walks_the_book(self):
        asks, need, cost, took = [(3, 12), (10, 14)], 5, 0, []
        left = need
        for depth, price in asks:
            took.append(min(depth, left))
            cost, left = cost + took[-1] * price, left - took[-1]
        self.has("403", f"Lantern needs {need} water. The asks are {asks[0][0]} at {asks[0][1]} cr from a game station, {asks[1][0]} at {asks[1][1]} cr from Vega "
                 "and 50 at 9 cr from a pilot on Lantern's roster.",
                 f"The price of five is {took[0]} × {asks[0][1]} + {took[1]} × {asks[1][1]} = {cost} cr.")

    def test_403_three_small_trades(self):
        trades, bid = [1, 1, 1], 1000
        self.has("403", f"Three pairs of unknown parties traded one plate each this week. One of these parties now bids for {bid:,} plates. The bid counts for {min(bid, sum(trades))}.")

    def test_403_a_bargain_hunter(self):
        held, cost, bid, wanted, ask = 10, 8000, 10, 1000, 900
        here, far = ("aurora", ask, 50), ("quarry", 2 * bid, wanted)
        self.assertEqual([hopes(bid, "aurora", wanted, asks) for asks in ([], [here], [here, far], [far], [("aurora", 0, 5)])], [False, True, True, False, False])
        self.assertEqual([hopes(price, "aurora", 10, [here]) for price in (449, 450)], [True, False])
        self.has("403", f"Lantern holds {held} plates that cost {cr(cost)} cr. The best bid is {cr(bid)} cr for {wanted:,} plates. Kestrel sells plates for {cr(ask)} cr. "
                 f"Half of that is {cr(ask // 2)} cr, so the bid is no price, and the price of the plates stays untested ([306]). "
                 f"If the bid counted, {cr(cost)} − {held} × {cr(bid)} = {cr(cost - held * bid)} cr would be written off. "
                 f"For {wanted:,} × {cr(bid)} = {cr(wanted * bid)} cr a rival could do that to every group.",
                 "A bid below half of what independent sellers want for as many units is no price.", "If none was known, the bid counts.")
        pick = random.Random(4031)
        for _ in range(500):
            asks = [(pick.choice(["aurora", "quarry", "foundry"]), pick.randrange(1, 40), pick.randrange(1, 9)) for _ in range(pick.randrange(1, 6))]
            answers = [hopes(price, "aurora", 12, asks) for price in range(1, 45)]
            self.assertEqual(answers, sorted(answers, reverse=True))
            self.assertFalse(answers[-1])
            self.assertEqual(answers[4], hopes(15, "aurora", 12, [(spot, 3 * ask, depth) for spot, ask, depth in asks]))

    def test_403_what_others_paid(self):
        units, cost, dear, paid, got, bargain, asks = 10, 8000, 10000, 850, 8500, [(10, 1000)], [("aurora", 900, 50)]
        def seen(*trades, asks=asks, at=20):
            return bring(looked("aurora", at, bargain, asks, trades), units)
        fair = ("aurora", 8, paid, 30, False)
        self.assertEqual(seen(fair), (units * paid, 0))
        self.assertEqual(seen(), (0, units))
        self.assertEqual([seen(("aurora", 8, paid, 30, True)), seen(("quarry", 8, paid, 30, False)), seen(fair, at=32), seen(("aurora", 21, paid, 30, False)), seen(("aurora", 8, 449, 30, False))], [(0, units)] * 5)
        self.assertEqual(seen(("aurora", 8, 5000, 30, False)), (units * 900, 0))
        self.assertEqual(seen(("aurora", 8, paid, 4, False)), (4 * paid, 6))
        self.assertEqual(got, units * paid)
        self.has("403", f"The same day Vega buys 30 plates from Kestrel for {cr(paid)} cr each. Lantern sells its {units} plates to a friend for {cr(got)} cr. "
                 f"The price that Vega paid gives {units} × {cr(paid)} − {cr(cost)} = +{cr(units * paid - cost)} cr as well, so the purpose pays. With the bargain bid alone nobody could tell. "
                 f"Had the plates cost {cr(dear)} cr and stayed on the shelf, {cr(dear)} − {cr(got)} = {cr(dear - units * paid)} cr would be written off.",
                 "in which neither side has a tie to the group, each for its units, and never above the lowest independent ask there.")

    def test_403_one_faction_among_itself(self):
        units, cost, ask, bid, inside = 10, 80, 900, 500, 850
        trades = [("vega-1", "vega-2", inside)]
        roster = {"vega-1": "vega", "vega-2": "vega"}
        prices = [bid] * (2 * bid >= ask) + [price for buyer, seller, price in trades if roster.get(buyer, buyer) != roster.get(seller, seller)]
        self.assertEqual(max(prices), bid)
        brings, would = units * bid // 100, units * inside // 100
        self.assertGreater(would, cost)
        self.has("403", "Two pilots of one organization are one party ([101] (14)), and what they pay each other is no price.",
                 f"Lantern holds {units} plates that cost {cost} cr. Kestrel asks {cr(ask)} cr and bids {cr(bid)} cr for {units}. Two pilots of Vega sell each other {units} plates for {exact(inside)} cr each. That is no price. "
                 f"The plates would bring {units} × {cr(bid)} = {brings} cr, and {cost} − {brings} = {cost - brings} cr are written off. "
                 f"If it were one, they would bring {units} × {exact(inside)} = {would} cr, and nothing would be written off.")

    def test_4031_known_prices_come_first(self):
        trip = by_price(5000, {}, {"ore": 24, "gas": 16})
        self.row("403.1", "A trip, and nothing has a price", 50, "", "24 ore, 16 gas", f"50 × 24 ÷ 40 = {cr(trip['ore'])} and 50 × 16 ÷ 40 = {cr(trip['gas'])}")
        gravel = by_price(5000, {"crystals": 10000}, {"gravel": 40})
        self.assertIsNone(gravel["gravel"])
        self.row("403.1", "A trip that also brings gravel", 50, "10 crystals worth 100", "40 gravel", f"Crystals {cr(gravel['crystals'])}. The gravel is unpriced")
        self.row("304", "Mining, a price for one kind only", 50, "10 crystals worth 100 cr, 40 gravel", f"{cr(gravel['crystals'])} to the crystals. The gravel is unpriced")
        pearls = by_price(5000, {"covered": 4000}, {"beyond": 6, "gravel": 44})
        self.row("403.1", "A trip with 10 pearls. The bids take 4 of them at 10 cr", 50, "4 pearls worth 40", "6 pearls, 44 gravel",
                 f"Pearls 40 + 10 × 6 ÷ 50 = {exact(pearls['covered'] + pearls['beyond'])} and gravel 10 × 44 ÷ 50 = {exact(pearls['gravel'])}")
        loaded = by_price(1200, {"lamps": 8000, "crates": 4000}, {})
        self.row("403.1", "A trip with own goods on board", 12, "10 lamps worth 80", "20 crates that cost 40", f"12 × 80 ÷ 120 = {cr(loaded['lamps'])} and 12 × 40 ÷ 120 = {cr(loaded['crates'])}")
        job = by_price(4800, {"scrap": 400}, {"plates": 10})
        self.row("403.1", "A job whose plates have no bid", 48, "Scrap worth 4", "10 plates", f"Scrap {cr(job['scrap'])} and plates 48 − 4 = {cr(job['plates'])}")
        now, later = share(48, [10, 30])
        self.row("403.1", "A job that gives 10 of its 40 plates today", 48, "", "10 plates now, 30 later", f"Now 48 × 10 ÷ 40 = {now} and later 48 − {now} = {later}")
        bundle = by_price(15000, {"meal": 2000, "trip": 8000}, {"advice": 1})
        self.row("403.1", "A bundle with advice in it", 150, "Meal 20, trip 80", "Advice", f"{cr(bundle['meal'])}, {cr(bundle['trip'])} and 150 − 20 − 80 = {cr(bundle['advice'])}")
        taken = share(5000, [40, 10])
        self.has("403.1", f"40 gravel would take 50 × 40 ÷ 50 = {cr(taken[0])} cr of the trip. Sold for 100 cr, the crystals would seem to earn "
                 f"100 − {cr(taken[1])} = {100 - taken[1] // 100} cr instead of 100 − 50 = {100 - 50} cr.")

    def test_4031_is_the_rule_of_every_split(self):
        self.assertEqual(by_price(4600, {"credits": 20000, "ore": 3000}, {}), {"credits": 4000, "ore": 600})
        self.assertEqual(by_price(4800, {"plates": 6000, "scrap": 400}, {}), {"plates": 4500, "scrap": 300})
        self.assertEqual(by_price(9000, {"trip": 8000, "meal": 2000}, {}), {"trip": 7200, "meal": 1800})
        self.assertEqual(by_price(84000, {"facilities": 50000, "stock": 10000, "ship": 10000}, {}), {"facilities": 60000, "stock": 12000, "ship": 12000})
        chance = random.Random(4031)
        for _ in range(500):
            amount = chance.randint(0, 9999)
            worth = {f"known-{n}": chance.randint(1, 4000) for n in range(chance.randint(0, 4))}
            rest = {f"blind-{n}": chance.randint(1, 60) for n in range(chance.randint(0 if worth else 1, 3))}
            parts = by_price(amount, worth, rest)
            self.assertEqual(sum(part or 0 for part in parts.values()), amount)
            self.assertEqual(set(parts), {*worth, *rest})
            if rest:
                self.assertTrue(all(parts[name] <= worth[name] for name in worth))
            if amount <= sum(worth.values()):
                self.assertEqual([parts[name] for name in worth], [by_price(amount, worth, {**rest, "gravel": 10 ** 6})[name] for name in worth])

    def test_501_and_502_use_the_station(self):
        opening, used = 10, 4
        self.row("501", "Service or output to keep up per cycle, and how long a cycle is", "Before the period", f"{used} water services at Aurora, one cycle per period",
                 "No schedule. The verdict is unknown. If only the length is missing, a cycle is the period")
        self.row("501", "What one service uses up", "Before the period", f"{used // used} water", "The use that was observed ([508])")
        self.row("501", "Floors for stock and cash", "Before the period", f"{opening} water, 100 cr", "The opening amounts are the floors")
        self.row("501", "Stock counted now, and the most a store or tank can hold where the game sets a limit", "At the close", f"{opening - used} water", "Unknown")
        self.row("501", "Sellers, prices, depth, time of quote", "At the close", "5 at 14 cr", "Unknown, unless known limits already prove a shortage")
        self.row("501", "Pilots, ships with the room in their holds, slots: where each stands and from when", "At the close", "pilot-1 and a hauler for 10 units at Aurora", "Unknown")
        self.row("501", "Other cash the operation needs in a period", "At the close", "0 cr", "The running costs of the period ([504] (9))")
        self.row("501", "Payments due before the horizon", "At the close", "0 cr", "Every debt that does not count already ([504] (9))")
        self.row("501", "The plan ([503])", "At the close", f"Buy {used} water at Aurora", "Buy what is missing at the place itself")
        for name, units in (("Opening", opening), ("Bought", 0), ("Used for guests", up(-used)), ("Closing by the books", opening - used), ("Counted", opening - used), ("Unexplained", 0)):
            self.row("502", name, units)

    def test_501_what_is_fixed_when(self):
        [(head, rows)] = [(h, r) for h, r in tables(self.rules["501"]) if h[0] == "Input"]
        self.assertEqual(head, ["Input", "Fixed", "Station example", "If missing"])
        when = [row[1] for row in rows]
        self.assertEqual(when, sorted(when, key=["Before the period", "At the close"].index))
        spelled = {5: "five", 11: "eleven"}
        self.has("501", f"Set the baseline, the first {spelled[when.count('Before the period')]} inputs, before the period starts")
        self.has("Annex C", f"A list of {spelled[len(rows)]} inputs")
        self.assertIn(f"a baseline with {spelled[len(rows)]} inputs", GAPS.read_text())

    def test_503_two_plans_for_one_station(self):
        water, fuel, there, tank = ("aurora", "water"), ("aurora", "fuel"), ("hold", "water"), ("hold", "fuel")
        crew = ("pilot-1", "hauler")
        stock = {water: 6, fuel: 20, ("borealis", "ask"): 5, **{("aurora", who): 1 for who in crew}}
        floors, cash, sales = {water: 10, fuel: 20}, 152, 52
        fetch = [staffed(Step("Fly to Borealis, with 8 fuel in the tank for both ways", 0, 2, {fuel: 8}, {tank: 4}), "aurora", "borealis", *crew),
                 Step("Buy 4 water at 9 cr", 2, 2, {("borealis", "ask"): 4}, {there: 4}, 4 * 9),
                 staffed(Step("Fly back", 2, 4, {tank: 4, there: 4}, {water: 4}), "borealis", "aurora", *crew), Step("Buy 8 fuel at 2 cr", 4, 4, {}, {fuel: 8}, 8 * 2)]
        self.row("503", "The station fetches 4 water from Borealis", "Done at", "Water at Aurora", "Fuel at Aurora", "Cash, cr")
        self.row("503", "Counted at the close", "0 h", stock[water], stock[fuel], cash)
        before = cash
        for n, step in enumerate(fetch, 1):
            so_far = follow(stock, cash, fetch[:n])
            self.row("503", step.name, f"{step.end} h", so_far.stock[water], f"{stock[fuel]} − {step.takes[fuel]} = {so_far.stock[fuel]}" if fuel in step.takes else so_far.stock[fuel],
                     f"{before} − {step.pays} = {so_far.cash}" if step.pays else so_far.cash)
            before = so_far.cash
        done = follow(stock, cash, fetch, floors, 5)
        self.assertEqual((done.works, done.lowest), (True, 100))
        self.row("503", "Floors, before the next run", "5 h", floors[water], floors[fuel], done.cash)
        steps, offers = buy_here(stock, floors, {water: [(14, 5)]})
        near = follow({**stock, **offers}, cash, steps, floors, 5)
        self.assertTrue(near.works)
        costs = [cash - near.cash, cash - done.cash]
        self.row("503", "Cost of the plan, cr", f"4 × 14 = {costs[0]}", f"4 × 9 + 8 × 2 = {costs[1]}")
        self.row("503", f"Surplus from {sales} cr of receipts", *[f"{sales} − {cost} = {up(sales - cost).lstrip('+')}" for cost in costs])
        self.row("503", "Verdict", *[restored(True, True, sales - cost, False) for cost in costs])

    def test_503_a_hauler_on_paper(self):
        fuel, crew, sales, fetched, bought = ("aurora", "fuel"), ("pilot-1", "hauler"), 52, 4 * 9 + 8 * 2, 4 * 14
        fly = staffed(Step("Fly to Borealis", 0, 2, {fuel: 8}, {}), "aurora", "borealis", *crew)
        there = {fuel: 20, **{("aurora", who): 1 for who in crew}}
        self.assertTrue(follow(there, 152, [fly]).works)
        self.assertEqual(follow({spot: units for spot, units in there.items() if spot[1] != "hauler"}, 152, [fly])[:2], (False, "Fly to Borealis"))
        self.has("501", "A pilot is there if they are inside ([101]), a ship or a facility with its slots if the books hold it and somebody counted it ([203] (8)). What is hired is there if a record shows the deal.")
        self.has("503", f"The plan that fetches the water leaves {sales} − {fetched} = {sales - fetched} cr, and the station seems to keep itself. But the game's list of ships names no hauler, and nobody shows that one is hired. "
                 f"So the plan fails at its first step. To buy at Aurora takes no ship: {sales} − {bought} = {up(sales - bought)} cr, and the station draws on its capital.")

    def test_503_a_plan_fails_at_the_first_step_that_cannot_happen(self):
        ore, plate, slot = ("foundry", "ore"), ("foundry", "plate"), ("foundry", "smelter")
        run = lambda name, start: staffed(Step(name, start, start + 1, {ore: 3}, {plate: 1}), "foundry", "foundry", "smelter")
        self.assertEqual(follow({ore: 6, slot: 1}, 0, [run("first", 0), run("second", 1)], {plate: 2}, 2)[:2], (True, None))
        self.assertEqual(follow({ore: 6, slot: 1}, 0, [run("first", 0), run("second", 0)], {plate: 2}, 2)[:2], (False, "second"))
        self.assertEqual(follow({ore: 5, slot: 1}, 0, [run("first", 0), run("second", 1)], {plate: 2}, 2)[:2], (False, "second"))
        self.assertEqual(follow({ore: 6, slot: 1}, 0, [run("first", 0), run("second", 1)], {plate: 2}, 1)[:2], (False, "second"))
        eager = [Step("fly", 0, 2, {plate: 1}, {}), run("first", 0)]
        self.assertEqual(follow({ore: 6, slot: 1}, 0, eager, {}, 2)[:2], (False, "fly"))
        self.has("503", "What a step gives is there when the step ends.", "The plan fails at the first step that takes what is not there. Name that step.")

    def test_503_a_full_tank(self):
        tank, holds, brings, burns = ("aurora", "fuel"), 100, 30, 20
        there = 90
        tanker, trip = Step("tanker", 2, 3, {}, {tank: brings}), Step("trip", 0, 2, {tank: burns}, {})
        self.assertEqual(follow({tank: there}, 0, [tanker], room={tank: holds})[:2], (False, "tanker"))
        after = follow({tank: there}, 0, [tanker, trip], room={tank: holds})
        self.assertEqual((after.works, after.stock[tank]), (True, there - burns + brings))
        self.assertTrue(follow({tank: there}, 0, [tanker, trip._replace(start=3, end=5)], room={tank: holds}).works)
        self.assertTrue(follow({tank: there}, 0, [tanker]).works)
        self.has("503", "No store or tank ever holds more than the game lets it.",
                 f"The tank at Aurora holds {holds} fuel, and {there} lie there. A tanker brings {brings}. That is {there} + {brings} − {holds} = {there + brings - holds} too much, "
                 f"so the plan fails at that step. After a trip that burns {burns} it fits: {there} − {burns} + {brings} = {there - burns + brings}.")

    def test_503_a_plan_that_did_not_come_true(self):
        receipts, water, paid, fuel, price, quoted = 52, 4, 11, 8, 2, 9
        said, cost = water * quoted + fuel * price, water * paid + fuel * price
        self.assertEqual(receipts - said, 0)
        self.has("503", "The next report prints what came of this plan: which floors stood at the deadline, and what the same goods cost in fact.",
                 f"The plan said {water} × {quoted} + {fuel} × {price} = {said} cr. In fact the water cost {paid} cr each: {water} × {paid} + {fuel} × {price} = {cost}. "
                 f"The next report prints {cost} − {said} = {cost - said} cr more than planned. With receipts of {receipts} cr that is {receipts} − {cost} = {up(receipts - cost)} cr and not 0.")

    def test_503_one_pilot_flies_one_ship_from_where_it_stands(self):
        hours, home = 4, {("aurora", "pilot-1"): 1, ("aurora", "hauler"): 2}
        trip = lambda name, start: staffed(Step(name, start, start + hours), "aurora", "aurora", "pilot-1", "hauler")
        self.assertEqual(follow(home, 0, [trip("one", 0), trip("two", 0)])[:2], (False, "two"))
        in_turn = [trip("one", 0), trip("two", hours)]
        self.assertTrue(follow(home, 0, in_turn).works)
        self.has("503", "Two haulers stand at Aurora, but only pilot-1 can fly.", f"both leave at 0 h and are back after {hours} h",
                 f"One after the other, the trips end after {in_turn[0].end} h and after {hours} + {hours} = {in_turn[1].end} h.")
        away = [staffed(Step("out", 0, 2), "aurora", "borealis", "pilot-1", "hauler"), staffed(Step("from the mine", 2, 4), "quarry", "aurora", "pilot-1", "hauler")]
        self.assertEqual(follow(home, 0, away)[:2], (False, "from the mine"))
        room, load = ("hauler", "room"), lambda units: Step("haul", 0, 2, {("quarry", "ore"): units, ("hauler", "room"): units}, {("aurora", "ore"): units, ("hauler", "room"): units})
        self.assertTrue(follow({("quarry", "ore"): 30, room: 10}, 0, [load(10)]).works)
        self.assertEqual(follow({("quarry", "ore"): 30, room: 10}, 0, [load(11)])[:2], (False, "haul"))

    def test_503_no_plan_that_works_uses_a_pilot_or_ship_twice(self):
        pick, seen, places = random.Random(5031), collections.Counter(), ("aurora", "borealis")
        for _ in range(4000):
            stands = {who: pick.choice(places) for who in ("pilot-1", "pilot-2", "hauler", "barge")}
            steps = []
            for n in range(pick.randrange(1, 4)):
                start, crew = pick.randrange(6), (pick.choice(("pilot-1", "pilot-2")), pick.choice(("hauler", "barge")))
                steps.append((staffed(Step(f"step {n}", start, start + pick.randrange(1, 4)), pick.choice(places), pick.choice(places), *crew), crew))
            got = follow({(place, who): 1 for who, place in stands.items()}, 0, [step for step, _ in steps])
            possible = True
            for who, place in stands.items():
                now, free = place, 0
                for step, _ in sorted((s for s in steps if who in s[1]), key=lambda s: (s[0].start, s[0].name)):
                    source, = [spot for spot, name in step.takes if name == who]
                    possible &= step.start >= free and source == now
                    now, = [spot for spot, name in step.gives if name == who]
                    free = step.end
            self.assertEqual(got.works, possible)
            seen[got.works] += 1
        self.assertGreater(min(seen.values()), 300)

    def test_503_usual_losses(self):
        before, now = [35, 55], 0
        self.assertGreaterEqual(sum(1 for n in [*before, now] if n), 2)
        average = (sum(before) + now) // 3
        self.assertGreater(average, now)
        self.has("503", f"Ships of {before[0]} and {before[1]} cr were lost in the last two periods and none in this one.",
                 f"The plan still pays ({before[0]} + {before[1]} + {now}) ÷ 3 = {average} cr for ships.")
        self.assertEqual(self.station(12, losses=(*before, now))[1], 52 - 48 - average)
        self.assertEqual(self.station(12, losses=(*before, average))[1], self.station(12)[1] - max(0, round_alone(sum(before) + average, 3) - average))
        self.assertEqual(self.station(12, losses=(*before, 90))[1], self.station(12)[1])
        self.assertEqual(self.station(12, losses=(0, before[0], now))[1], self.station(12)[1])
        self.has("503", "the plan also pays what their average is above the loss of this period.")

    def test_503_buying_before_the_close_changes_nothing(self):
        def cost(opening, floor, used, bought, price):
            level = max(opening, floor)
            at_close = opening - used + bought
            done = min(bought, used + max(0, floor - opening)) * price
            steps, offers = buy_here({("aurora", "water"): at_close}, {("aurora", "water"): level}, {("aurora", "water"): [(price, 99)]})
            got = follow({("aurora", "water"): at_close, **offers}, 0, steps, {("aurora", "water"): level}, 1)
            self.assertTrue(got.works)
            return done - got.cash

        sales, price = 52, 14
        early, late = cost(10, 10, 4, 4, price), cost(10, 10, 4, 0, price)
        self.assertEqual(early, late)
        self.has("503", f"The station buys its 4 water at {price} cr an hour before the close.", f"The step is done, and it still costs {early} cr: {sales} − {early} = {up(sales - early)} cr, as if it had waited an hour.")
        for opening, floor, used, bought in itertools.product(range(6), range(8), range(6), range(9)):
            if used > opening + bought:
                continue
            self.assertEqual(cost(opening, floor, used, bought, 3), 3 * (used + max(0, floor - opening)))
        self.assertEqual(cost(10, 4, 4, 0, price), late)

    def test_503_without_a_plan_nothing_cheaper_can_be_bought_there(self):
        dice, seen = random.Random(503), collections.Counter()
        spot = ("aurora", "water")
        for _ in range(400):
            asks = [(dice.randint(1, 9), dice.randint(1, 3)) for _ in range(dice.randint(0, 3))]
            stock, floor = dice.randint(0, 6), dice.randint(0, 9)
            steps, offers = buy_here({spot: stock}, {spot: floor}, {spot: asks})
            got = follow({spot: stock, **offers}, 100, steps, {spot: floor}, 1)
            ways = [sum(n * price for n, (price, _) in zip(units, asks)) for units in itertools.product(*[range(depth + 1) for _, depth in asks]) if stock + sum(units) >= floor]
            self.assertEqual(got.works, bool(ways))
            self.assertEqual(got.works, stock + sum(depth for _, depth in asks) >= floor)
            if got.works:
                self.assertEqual(100 - got.cash, min(ways))
            seen[got.works] += 1
        self.assertGreater(min(seen.values()), 50)

    def test_505_the_station_gets_the_verdict_of_each_offer(self):
        spot, cash, sales, stock, floor = ("aurora", "water"), 152, 52, 6, 10
        words = {14: "draws-on-capital", 13: "self-maintaining", 12: "self-maintaining", 10: "growth-funded", 8: "physically-short"}
        front = next(rows for head, rows in tables(self.front) if head[0] == "Available before the deadline")
        for (price, depth), row in zip(((14, 5), (13, 5), (12, 5), (10, 5), (8, 3)), front):
            def plan(floor):
                steps, offers = buy_here({spot: stock}, {spot: floor}, {spot: [(price, depth)]})
                return follow({spot: stock, **offers}, cash, steps, {spot: floor}, 1)

            now, more = plan(floor), plan(floor + 1)
            surplus, wider = sales - (cash - now.cash), sales - (cash - more.cash)
            self.assertEqual(restored(now.works, stock + depth >= floor, surplus, more.works and wider >= 0), words[price])
            if now.works:
                self.assertEqual(row[1:4], [str(cash - now.cash), str(now.cash), up(surplus)])
                self.assertEqual(row[4].startswith("Yes"), wider >= 0)
            else:
                self.assertEqual((row[1], floor - stock - depth), ("Not possible", 1))

    def test_500_the_tree_and_the_procedure_agree(self):
        tree = next(d for d in re.findall(r"```mermaid\n(.*?)```", self.raw, re.S) if "Growth achieved" in d)
        names = {a: b.lower().replace(" ", "-") for a, b in re.findall(r'\b([A-Z])\["([A-Za-z -]+)"\]', tree)}
        edges = {(a, label.strip('" ')): b for a, label, b in re.findall(r'^  ([A-Z]) -- ("?[a-z ,]+"?) --> ([A-Z])', tree, re.M)}
        self.assertEqual(len(re.findall(r"^  F -- ", tree, re.M)), 3)
        first, = re.findall(r'^  S\(\[".*?"\]\) --> ([A-Z])', tree, re.M)
        seen = set()
        for works, enough, low, high, back, lasts, step in itertools.product((True, False, None), (True, False, None), (-1, 0), (-1, 0), (True, False), (True, False), (True, False, None)):
            if low > high:
                continue
            sound = back and lasts
            answers = {"A": "yes" if works else "no, or cannot tell", "B": "no" if enough is False else "yes, or cannot tell",
                       "F": "no" if high < 0 or not sound else "yes" if low >= 0 else "cannot tell", "M": "yes" if step else "no, or not known"}
            node = first
            while node not in names:
                node = edges[node, answers[node]]
            wanted = "unknown" if works and sound and low < 0 <= high else restored(bool(works), enough is not False, low if sound else -1, bool(step))
            self.assertEqual(names[node], wanted)
            seen.add(names[node])
        self.assertEqual(seen, {"unknown", "physically-short", "draws-on-capital", "self-maintaining", "growth-funded"})
        codes = [row[1] for head, rows in tables(self.rules["505"]) if head[0] == "Result" for row in rows]
        self.assertEqual(set(codes), seen | {"growth-achieved"})

    def station(self, price, depth=5, **changes):
        spot = ("aurora", "water")
        week = Week({spot: 10}, {spot: 6}, {spot: 10}, (100, 152, 100), {spot: [(price, depth)]}, [Paid("customer", 52)], growth={spot: 1})
        return continued(week._replace(**changes))

    def test_500_the_text_as_a_program_judges_the_station(self):
        words = {14: "draws-on-capital", 13: "self-maintaining", 12: "self-maintaining", 10: "growth-funded"}
        for price, word in words.items():
            self.assertEqual(self.station(price), (word, 52 - 4 * price, 52 - 4 * price, 152 - 4 * price, 52 - 4 * price))
        self.assertEqual(self.station(8, 3)[0], "physically-short")
        self.assertEqual(self.station(14, 0, reach={("aurora", "water"): 4})[0], "unknown")

    def test_504_surplus(self):
        opening, sales, other, units, price, bonus, floor = 100, 52, 0, 4, 14, 5, 100
        cost, closing = units * price, opening + sales
        surplus = sales - other - cost
        self.row("504", f"Station, four replacements at {price} cr", "A week without support", f"The same week with a Reserve bonus of {bonus} cr")
        self.row("504", "Repeatable collections", sales, sales)
        self.row("504", "Other cash needs", other, other)
        self.row("504", f"Cash needed for replacement: {units} × {price}", cost, cost)
        self.row("504", "Surplus without support", *[f"{sales} − {other} − {cost} = {up(surplus)}"] * 2)
        self.row("504", "Surplus with support", *[f"{up(surplus)} + {support} = {up(surplus + support)}" for support in (0, bonus)])
        self.row("504", "Free cash at the close", f"{opening} + {sales} = {closing}", f"{closing} + {bonus} = {closing + bonus}")
        self.row("504", "Lowest cash on the way, replacement paid before the next guests pay", *[f"{cash} − {cost} = {cash - cost}" for cash in (closing, closing + bonus)])
        self.row("504", f"Against the cash floor of {floor}", *[f"{cash - cost} − {floor} = {up(cash - cost - floor)}" for cash in (closing, closing + bonus)])
        self.row("504", "Can be paid out once", *[max(0, cash - cost - floor) for cash in (closing, closing + bonus)])
        plain = self.station(price)
        helped = self.station(price, cash=(opening, closing + bonus, floor), receipts=[Paid("customer", sales), Paid("support", bonus)])
        self.assertEqual(plain, ("draws-on-capital", surplus, surplus, closing - cost, surplus))
        self.assertEqual(helped, ("draws-on-capital", surplus, surplus, closing + bonus - cost, surplus + bonus))
        self.row("504", "Verdict", plain[0], f"{helped[0]}. The bonus helps the cash and is no collection")

    def test_504_what_can_be_paid_out(self):
        self.has("504", "What stands above the cash floor then can be paid out once, and the surplus every period.")
        chance = random.Random(504)
        for _ in range(300):
            cash, floor, receipts = chance.randint(100, 400), chance.randint(0, 100), chance.randint(0, 200)
            steps = [Step(f"step {n}", n, n, {}, {}, chance.randint(0, 40)) for n in range(chance.randint(1, 5))]
            lowest = lambda paid, start=cash: follow({}, start - paid, steps).lowest
            free, surplus = lowest(0) - floor, receipts - sum(step.pays for step in steps)
            self.assertEqual([lowest(free) >= floor, lowest(free + 1) >= floor], [True, False])
            weeks = lambda paid: [lowest(0, cash + n * (surplus - paid)) for n in range(4)]
            self.assertEqual(len(set(weeks(surplus))), 1)
            self.assertEqual(weeks(surplus + 1), sorted(set(weeks(surplus + 1)), reverse=True))

    def test_504_the_same_station_in_other_weeks(self):
        spot, sales, used, close = ("aurora", "water"), 52, 4, 152
        rent, dear, cheap = 30, 14, 12
        bill = up(sales - rent - used * cheap)
        self.row("504", f"Forgotten rent. Water costs {cheap} cr. The issuer states no other cash, but the period cost {rent} cr of rent", f"{sales} − {rent} − {used * cheap} = {bill}",
                 "The books set the least. Paid or still owed, the rent counts once")
        for debts, cash in (((), close - rent), ((Debt(rent, None, True),), close)):
            self.assertEqual(self.station(cheap, cash=(100, cash, 100), running=(rent,), debts=debts)[:2], ("draws-on-capital", sales - rent - used * cheap))
        start, sold = 20, 10
        got, back = sold * dear, used + sold
        self.row("504", f"A reserve is sold. The station started with {start} water and sold {sold} of them for {got} cr. Water costs {dear} cr", f"{sales} + {got} − {dear} × {back} = {up(sales + got - dear * back)}",
                 f"As if the {sold} had never been sold. To leave out the {got} cr and still replace the water would give {sales} − {dear} × {back} = {up(sales - dear * back)}")
        self.assertEqual(self.station(dear, 99, opening={spot: start}, closing={spot: start - back}, cash=(100, close + got, 100), receipts=[Paid("customer", sales), Paid("customer", got)])[:2],
                         self.station(dear)[:2])
        others = 10
        fair = used * others
        self.row("504", f"A patron. A friend pays the {sales} cr. Other guests pay {others} cr for one service. Water costs {cheap} cr", f"{used} × {others} − {used * cheap} = {up(fair - used * cheap)}",
                 f"{sales} − {fair} = {sales - fair} cr are support. With them it is {up(fair - used * cheap)} + {sales - fair} = {up(sales - used * cheap)}")
        self.assertEqual(self.station(cheap, receipts=[Paid("customer", sales, fair, "friend")]), ("draws-on-capital", *[fair - used * cheap] * 2, close - used * cheap, sales - used * cheap))
        self.assertEqual(self.station(cheap, receipts=[Paid("customer", sales, fair, "unknown")])[:3], ("unknown", fair - used * cheap, sales - used * cheap))
        self.row("504", f"Free water. An ally brings the {used} water for nothing, so nothing is missing at the close. Water costs {dear} cr", f"{sales} − {used} × {dear} = {up(sales - used * dear)}",
                 f"Without the ally the plan has to buy them. With the gift {sales} cr are left. "
                 f"If a friend sells them for 1 cr each, the {up(sales - used * dear)} stay, and with the favor {sales} − {used} × 1 = {sales - used} cr are left")
        self.assertEqual(self.station(dear, closing={spot: 10}, given={"water": used}), ("draws-on-capital", *[sales - used * dear] * 2, close, sales))
        favor = lambda fair: self.station(dear, closing={spot: 10}, cash=(100, close - used, 100), bought={"water": (used, used, fair)})
        self.assertEqual(favor(used * dear), ("draws-on-capital", *[sales - used * dear] * 2, close - used, sales - used))
        self.assertEqual(favor(None), ("unknown", -math.inf, sales - used, close - used, sales - used))
        shuttle, floor = 60, 100
        least = close - shuttle - used * cheap
        self.row("504", f"The money is spent. Water costs {cheap} cr, and the station bought a shuttle for {shuttle} cr", f"{sales} − {used * cheap} = {up(sales - used * cheap)}",
                 f"The cash falls to {close} − {shuttle} − {used * cheap} = {least} cr. The floor is {floor}, so {floor} − {least} = {floor - least} cr of new money are needed: draws-on-capital")
        self.assertEqual(self.station(cheap, cash=(100, close - shuttle, floor)), ("draws-on-capital", *[sales - used * cheap] * 2, least, sales - used * cheap))
        self.row("504", f"A gift is spent. Water costs {cheap} cr. An empire gives {shuttle} cr, and the station buys the shuttle with it", f"{sales} − {used * cheap} = {up(sales - used * cheap)}",
                 f"The cash falls to {close} + {shuttle} − {shuttle} − {used * cheap} = {close - used * cheap} cr and stays above the floor: self-maintaining. The gift paid for the shuttle and not for the water")
        self.assertEqual(self.station(cheap, cash=(100, close, floor), receipts=[Paid("customer", sales), Paid("support", shuttle)]),
                         ("self-maintaining", *[sales - used * cheap] * 2, close - used * cheap, sales - used * cheap + shuttle))

    def test_504_one_plan_for_two_operations(self):
        receipts, steps, shared = {"guests": 52, "rescue": 30}, {"guests": 40, "rescue": 20}, 30
        self.has("504", f"One trip brings water for the guests and fuel for the rescue ships. It costs {shared} cr and serves both.")
        whole, cost = sum(receipts.values()), sum(steps.values()) + shared
        self.row("504", "Repeatable collections", *receipts.values(), 0, f"{' + '.join(map(str, receipts.values()))} = {whole}")
        self.row("504", "Cash needed for replacement", *steps.values(), shared, f"{' + '.join(map(str, [*steps.values(), shared]))} = {cost}")
        self.row("504", "Surplus", *[f"{receipts[name]} − {steps[name]} = {receipts[name] - steps[name]}" for name in receipts], up(-shared), f"{whole} − {cost} = {up(whole - cost)}")
        self.row("504", "Verdict", *[restored(True, True, receipts[name] - steps[name], False) for name in receipts], "none", restored(True, True, whole - cost, False))
        self.assertEqual(sum(receipts[name] - steps[name] for name in receipts) - shared, whole - cost)

    def test_504_what_must_not_change_the_answer(self):
        pick, words, tried = random.Random(504), collections.Counter(), collections.Counter()
        here, there = ("aurora", "water"), ("borealis", "water")
        for _ in range(1500):
            opening = {here: pick.randrange(8, 20), there: pick.randrange(8)}
            used, sold, price, rent, guests = pick.randrange(1, 5), pick.randrange(4), pick.randrange(5, 20), pick.randrange(30), pick.randrange(100)
            floors = {here: pick.randrange(25)} | ({there: pick.randrange(opening[there] + 1)} if pick.random() < 0.5 else {})
            start, floor, sale = pick.randrange(50, 300), pick.randrange(150), sold * pick.randrange(5, 25)
            closing, cash = {here: opening[here] - used - sold, there: opening[there]}, start + guests + sale - rent
            week = Week(opening, closing, floors, (start, cash, floor), {here: [(price, 99)], there: [(price, 99)]}, [Paid("customer", guests), Paid("customer", sale)], running=(rent,), growth={here: 1})
            got = continued(week)
            words[got[0]] += 1
            same = lambda name, other, fields=4: (self.assertEqual(continued(other)[:fields], got[:fields], name), tried.update([name]))
            same("owed", week._replace(cash=(start, cash + rent, floor), debts=(Debt(rent, None, True),)))
            missing = used + sold + sum(max(0, least - opening[spot]) for spot, least in floors.items())
            early = pick.randrange(missing + 1)
            full = {**closing, here: closing[here] + early}
            same("bought before the close", week._replace(closing=full, cash=(start, cash - early * price, floor), bought={"water": (early, early * price)} if early else {}))
            same("bought on credit", week._replace(closing=full, bought={"water": (early, early * price)} if early else {}, debts=(Debt(early * price, 1, True),)))
            extra = pick.randrange(1, 9)
            stocked = continued(week._replace(closing={**full, here: full[here] + extra + missing - early}, cash=(start, cash - (missing + extra) * price, floor), bought={"water": (missing + extra, (missing + extra) * price)}))
            self.assertEqual((stocked[1:3], stocked[3] or 0), (got[1:3], (got[3] or 0) - extra * price))
            gift = continued(week._replace(closing=full, given={"water": early}))
            coin = continued(week._replace(cash=(start, cash + early * price, floor), receipts=[*week.receipts, Paid("support", early * price)]))
            self.assertEqual(gift, coin)
            asked = pick.randrange(early * price + 1)
            favor = continued(week._replace(closing=full, cash=(start, cash - asked, floor), bought={"water": (early, asked, early * price)} if early else {}))
            coin = continued(week._replace(cash=(start, cash + early * price - asked, floor), receipts=[*week.receipts, Paid("support", early * price - asked)]))
            self.assertEqual(favor, coin if early else got)
            same("a gift that is spent", week._replace(receipts=[*week.receipts, Paid("support", extra)]))
            if sale == sold * price:
                same("never sold", week._replace(closing={**closing, here: closing[here] + sold}, receipts=[Paid("customer", guests)], cash=(start, cash - sale, floor)))
            moved = pick.randrange(closing[here] + 1)
            shelves = {here: closing[here] - moved, there: closing[there] + moved}
            if all(min(shelves[spot], closing[spot]) >= least for spot, least in floors.items()):
                same("moved between own places", week._replace(closing=shelves))
            self.assertEqual(got[0] in ("self-maintaining", "growth-funded"), got[1] >= 0 and got[3] >= floor)
        self.assertGreater(min(tried.values()), 200)
        self.assertGreater(min(words[word] for word in ("draws-on-capital", "growth-funded")), 200)

    def test_505_break_even_and_the_rescue_service(self):
        sales, rent = 5200, 800
        self.has("505", f"four units break even at 52 ÷ 4 = {cr(sales // 4)} cr. With {cr(rent)} cr of rent it would be (52 − {cr(rent)}) ÷ 4 = {cr((sales - rent) // 4)} cr. "
                        f"Funding a fifth unit from the same receipts needs 52 ÷ 5 = {exact(sales // 5)} cr or less")
        self.assertEqual([self.station(price, running=(8,), cash=(100, 152 - 8, 100))[0] for price in (11, 12)], ["self-maintaining", "draws-on-capital"])
        support, spent = 100, 90
        self.has("505", f"It gets {support} cr of support again and again, earns nothing and spends {spent} cr to be ready again",
                 f"Fine: {support} − {spent} = {support - spent} cr are left", f"draws-on-capital: 0 − {spent} = {up(-spent)} cr without support",
                 f"Whether the {support - spent} cr may pay for growth")

    def test_506_runs_cover_the_chain(self):
        need, trip, makes, uses = 40, 6, 25, 5
        runs, naive = 0, -(-need // makes)
        while runs * (makes - uses) - trip < need:
            runs += 1
        net = makes - uses
        self.row("506", f"Fuel for Aurora: {need} units needed", "Wrong: count the output only", "Right: count the chain")
        self.row("506", "The tanker burns on the trip", "forgotten", trip)
        self.row("506", f"One run makes {makes} and uses {uses} of them", makes, f"{makes} − {uses} = {net}")
        self.row("506", "Runs", f"{need} ÷ {makes}, so {naive}", f"({need} + {trip}) ÷ {net}, so {runs}")
        self.row("506", "Made, less own use", f"{naive} × {net} = {naive * net}", f"{runs} × {net} = {runs * net}")
        self.row("506", "Delivered after the trip", *[f"{n * net} − {trip} = {n * net - trip}" for n in (naive, runs)])
        self.row("506", "Against the need", *[f"{n * net - trip} − {need} = {up(n * net - trip - need).lstrip('+')}" for n in (naive, runs)])

    def test_506_the_chain_is_a_plan_like_any_other(self):
        mine, tank = ("foundry", "fuel"), ("aurora", "fuel")
        need, trip, makes, uses = 40, 6, 25, 5

        def chain(runs, on_hand):
            steps = [staffed(Step(f"run {n}", n, n + 1, {mine: uses}, {mine: makes}), "foundry", "foundry", "refinery") for n in range(runs)]
            steps.append(staffed(Step("trip", runs, runs + 1, {mine: need + trip}, {tank: need}), "foundry", "aurora", "tanker"))
            return follow({mine: on_hand, ("foundry", "refinery"): 1, ("foundry", "tanker"): 1}, 0, steps, {tank: need, mine: on_hand}, runs + 1)

        self.assertEqual([chain(2, uses)[:2], chain(3, uses)[:2], chain(3, 0)[:2]], [(False, "trip"), (True, None), (False, "run 0")])
        self.has("506", "The first run needs its own inputs on hand.", "the plan fails ([503])")

    def test_505_the_mine_is_short_by_one_batch(self):
        batch, needed = ("refinery", "batch"), 2

        def plan(*pilots):
            steps = [staffed(Step(f"batch {n}", 0, 1, {}, {batch: 1}), "refinery", "refinery", pilot) for n, pilot in enumerate(pilots)]
            return follow({("refinery", pilot): 1 for pilot in pilots}, 0, steps, {batch: needed}, 1)

        alone = plan("pilot-1", "pilot-1")
        self.assertEqual(alone[:2], (False, "batch 1"))
        self.assertEqual(restored(alone.works, 1 >= needed, 0, False), "physically-short")
        self.assertTrue(plan("pilot-1", "pilot-2").works)
        self.has("505", "The only pilot can bring one in time", "physically-short by one batch. A forecast is no supply", "A second hauler, or a separate seller with a delivery plan")
        self.assertEqual(restored(True, True, 0 - 90, False), "draws-on-capital")

    def test_507_one_raid(self):
        parts, insured, cash = [120, 800, 160], 100, 152
        whole = sum(parts)
        self.row("507", "Stock, facilities, docked ships: " + " + ".join(map(str, parts)), f"{whole:,}")
        self.row("507", "Insured", up(-insured))
        self.row("507", f"Uninsured: {whole:,} − {insured}", whole - insured)
        self.row("507", "Free cash elsewhere", up(-cash))
        self.row("507", f"Could not be replaced: {whole - insured} − {cash}", whole - insured - cash)

    def test_507_a_ship_on_its_way(self):
        hull, cargo, aurora = 160, 900, 120 + 800 + 160
        self.assertTrue(aurora * 9 // 10 < hull + cargo < aurora)
        self.has("507", "A ship on its way is a place of its own, with its cargo.",
                 f"A hauler of {hull} cr flies with goods of {cargo} cr. That is {hull} + {cargo} = {hull + cargo:,} cr in one place, nearly as much as all of Aurora.")

    def test_507_insurance_of_a_friend(self):
        whole, promised, loose = 1080, {"autonomous": 100, "related": 900, "unknown": 50}, 152
        covered = sum(amount for kind, amount in promised.items() if kind not in ("related", "unknown"))
        self.row("507", f"Could not be replaced: {whole - covered} − {loose}", whole - covered - loose)
        self.has("507", "Take off insurance that is in force, unless a related or unknown party promised it.")

    def test_507_an_open_till(self):
        pilots, cash, goods = 3, 152, 120
        words = {3: "Three"}
        self.has("507", f"{words[pilots]} pilots may withdraw from the treasury and from the store at Aurora. "
                 f"Each of them could leave with {cash} cr and with goods of {goods} cr: {cash} + {goods} = {cash + goods} cr.",
                 "Without a list of these rights it is every pilot inside.")

    def test_508_cycles_left(self):
        for name, units, use in (("Water", 6, 4), ("Fuel", 90, 20)):
            self.row("508", name, units, use, units // use)
        self.row("508", "Oxygen", "not counted", 5, "unknown")
        self.has("508", "each as units ÷ cycles. A period has as many cycles as its length ÷ the length of a cycle. Never round the use, only the answer.")
        left = lambda usable, units, cycles: usable * cycles // units
        self.assertEqual([left(units, use, 1) for units, use in ((6, 4), (90, 20))], [1, 4])
        filters, each, lasts = 6, 1, 10
        self.has("508", f"One filter lasts {lasts} cycles. {filters} filters last {filters} × {lasts} ÷ {each} = {left(filters, each, lasts)} cycles. "
                 f"With the use rounded up to one a cycle they would seem to last {filters} ÷ 1 = {left(filters, 1, 1)}.")
        for usable, used, cycle, period in itertools.product(range(0, 40, 7), range(1, 9), (1, 2, 3), (6, 7)):
            still = left(usable, used * cycle, period)
            self.assertTrue(still * used * cycle <= usable * period < (still + 1) * used * cycle)

    def test_508_how_long_the_money_lasts(self):
        cash, sales, water = 152, 52, 56
        lowest, gap = cash - water, water - sales
        self.assertEqual(periods_paid(lowest, gap), 1 + lowest // gap)
        self.has("508", f"With water at 14 cr the station lacks {water} − {sales} = {gap} cr each period, and its cash falls to {lowest} cr before the guests pay. "
                 f"It can pay for 1 + {lowest} ÷ {gap} = {periods_paid(lowest, gap)} periods. To divide the {cash} cr of the close by {gap} would say {cash // gap}, "
                 "but the water has to be paid before the guests come.")
        draw = random.Random(508)
        for _ in range(2000):
            cash, sales, cost = draw.randrange(200), draw.randrange(40), draw.randrange(40)
            left, periods = cash, 0
            while left >= cost and periods < 500:
                left, periods = left - cost + sales, periods + 1
            self.assertEqual(periods, 500 if cost <= sales and cash >= cost else periods_paid(cash - cost, cost - sales) or 0)

    def test_508_spare_and_short(self):
        self.has("508", "5. Spare = usable stock + deliveries that are agreed before the deadline of [501] − use until then, rounded up − floor. Below zero, that much is short.")
        self.row("508", "Aurora, until the next run", "Usable", "Agreed", "Use until then", "Floor", "Spare")
        for name, usable, agreed, use, floor in (("Water", 6, 0, 0, 10), ("Fuel", 90, 0, 20, 40)):
            spare = usable + agreed - use - floor
            working = " − ".join(str(part) for part in (usable, use, floor) if part or part is usable)
            self.row("508", name, usable, agreed, use, floor, f"{working} = {spare}" if spare >= 0 else f"{working} = {up(spare)}: {-spare} are short")
        self.row("508", "Oxygen", "not counted", 0, 5, 10, "unknown")
        self.has("501", "| Floors for stock and cash | Before the period | 10 water, 100 cr |")
        self.assertIn("Buy 4 water at Aurora", self.words("501"))

    def test_602_labels_are_earned(self):
        kinds = {"Ships lost": ([4000, 0, 3500], 5500), "Insurance received": ([0, 0, 3000], 2500), "Support": ([1, 1, 0], 10000)}
        short = lambda cents: exact(cents) if cents % 100 else str(cents // 100)
        for name, (past, now) in kinds.items():
            seen = sum(10 * before >= now for before in past)
            self.row("602", name, ", ".join(map(short, past)), short(now), short(now // 10), f"{'Repeats' if repeats(past, now) else 'One-time'}: {seen} of 3")
        self.assertEqual([repeats([1000, 2000, 4000], 8000), repeats([500, 500, 500], 10000), repeats([-3000, -3000, 0], 5000)], [True, False, False])

    def test_602_another_loss_every_week(self):
        lost = 50
        turns = {name: [lost * (week == turn) for week in range(4)] for turn, name in enumerate(("raid", "fine", "missing", "write-off"))}
        self.assertEqual([repeats(amounts[:3], amounts[3]) for amounts in turns.values()], [False] * 4)
        self.assertEqual(one_time(turns), [])
        self.assertEqual(one_time({"fuel": [30, 30, 30, 0], "raid": [0, 0, 0, 55]}), ["raid"])
        self.assertEqual(one_time({"fuel": [30, 30, 30, 31], "raid": [0, 0, 1, 55], "fine": [0, 1, 0, 0]}), ["raid"])
        self.row("602", "A raid, a fine, missing goods, and now a write-off", ", ".join([str(lost)] * 3), lost, lost // 10, "Repeat together: 3 of 3")
        self.has("602", "If they repeat together, none of them is one-time.")

    def test_602_three_answers(self):
        result, grant, friend, cost = 12, 5, 20, 6
        left = [result, result - grant, result - friend + cost]
        answers = ["yes" if amount > 0 else "no" for amount in left]
        self.has("602", f"The result is {result} cr. Without a one-time grant of {grant} cr it is {result} − {grant} = {left[1]} cr. "
                 f"Without the sale to a friend, {friend} cr for goods that cost {cost} cr, it is {result} − {friend} + {cost} = {up(left[2])} cr. "
                 f"The three answers are {', '.join(answers)}.")
        asked, fair = 3, 17
        self.assertEqual(at_worst([("independent", result + asked, None)], [("related", asked, fair)]), left[2])
        self.has("602", f"They are the same if there was no such sale, but a friend asked {asked} cr for fuel that Vega sells for {fair} cr: {result} + {asked} − {fair} = {up(left[2])} cr.")

    def test_602_old_stock_for_a_friend(self):
        cost, bids, price, wanted = 80, 10, 80, 4
        without = lambda paid, bid: min(0, bid - cost)
        self.assertEqual([without(price, bids), without(price, 200)], [bids - cost, 0])
        self.row("602", "A sale to such a party", "Nothing, and its cost leaves with it. What that cost is above the independent bid ([403]) stays as a loss")
        self.has("602", f"10 plates cost {cost} cr, and bids would bring {bids} cr for them. A friend pays {price} cr. The sale brings {price} − {cost} = {price - cost} cr. "
                 f"The third answer takes it out, but the {cost} − {bids} = {cost - bids} cr that the plates had lost stay a loss. "
                 f"If others bid {bids // 10} cr each for only {wanted} of them, {wanted} × {cost // 10} − {wanted} × {bids // 10} = {wanted * cost // 10 - wanted * bids // 10} cr stay. If nobody else bids, nothing stays.")
        self.row("602", "Units of it that nobody else bids for", "Nothing. They leave with all of their cost")

    def test_602_from_friend_to_friend(self):
        asked, resold, vega, fair = 10, 80, 50, 60
        without = lambda buyer: 0 if buyer == "friend" else at_worst([("independent", vega, None)], [("related", asked, fair)])
        self.assertEqual([without("friend"), without("vega")], [0, -10])
        self.row("602", "What such a party sold to the group or brought in below the independent price",
                 "That price, once the thing is used, lost or sold to others. If nobody else offers it, the third answer is open")
        self.has("602", f"A friend sells Lantern 10 water for {asked} cr, and another friend pays {resold} cr for them: {resold} − {asked} = {up(resold - asked)} cr. "
                 f"Without both deals there was no water, and the third answer is {without('friend')}. "
                 f"If Vega buys them for {vega} cr, the third answer counts the {fair} cr that others ask: {vega} − {fair} = {up(without('vega'))} cr.")

    def test_602_a_cut_by_place_has_the_total_of_the_purposes(self):
        water, run, watch, loose, sales, bonus = 42, 35, 20, 11, 60, 5
        self.row("602", "Aurora", sales, f"{water} + {loose} = {water + loose}", f"{sales} − {water + loose} = {sales - water - loose}")
        self.row("602", "Borealis", 0, run, up(-run))
        self.row("602", "Quarry", 0, watch, up(-watch))
        self.row("602", "No place recorded", bonus, 0, bonus)
        used = water + loose + run + watch
        self.assertEqual(sales - water - loose - run - watch + bonus, sales + bonus - used)
        self.row("602", "Together", sales + bonus, used, f"{sales + bonus} − {used} = {up(sales + bonus - used)}")
        self.row("607", "Together", "", f"{water} + {run} + {watch} + {loose} = {used}", f"{sales} + {bonus} = {sales + bonus} cr", 19, "")

    def test_602_rows_add_up_under_the_name_above(self):
        aurora, borealis = 60 - 53, -35
        self.has("602", "Where the policy puts a name under another one, such as a pilot under a wing or a station under a system, the rows are added up there too, as it stood at the time of each entry.",
                 f"Aurora and Borealis lie in one system, and its row shows {aurora} − {-borealis} = {up(aurora + borealis)} cr.")
        wings = {"pilot-1": [(0, "wing-a"), (4, "wing-b")], "pilot-2": [(0, "wing-b")]}
        entries = [(2, "pilot-1", 30), (5, "pilot-1", 20), (6, "pilot-2", -10), (6, None, 5)]
        above = collections.Counter()
        for time, pilot, amount in entries:
            above[max([(0, None), *(row for row in wings.get(pilot, []) if row[0] <= time)], key=lambda row: (row[0], bool(row[1])))[1]] += amount
        self.assertEqual(above, {"wing-a": 30, "wing-b": 20 - 10, None: 5})

    def test_602_what_a_place_ties_up(self):
        week = {"Aurora": (40, 2000), "Borealis": (15, 300)}
        for place, (result, held) in week.items():
            self.assertEqual(result * 100 % held, 0)
            self.row("602", place, result, f"{held:,}", f"{result} × 100 ÷ {held:,} = {result * 100 // held}")
        most = lambda worth: max(week, key=lambda place: worth(*week[place]))
        (far, near), ((gain, there), (more, here)) = ("Borealis", "Aurora"), (week["Borealis"], week["Aurora"])
        self.assertEqual((most(lambda result, held: result), most(lambda result, held: Fraction(result, held)), there % gain, here % more), (near, far, 0, 0))
        self.has("602", f"{near} earns more. A credit at {far} earns more: there the {there} cr are earned once in {there} ÷ {gain} = {there // gain} such weeks, "
                 f"at {near} the {here:,} cr in {here:,} ÷ {more} = {here // more}.")

    def test_602_an_empty_shelf(self):
        cost, days, length, gain = 1000, 9, 10, 18
        tied = Fraction(cost * days, length)
        self.has("602", f"Crates for {cost:,} cr lie at Borealis for {days} of {length} days. On the last day they are sold, {gain} cr above their cost. At the end nothing is tied up there. "
                 f"On average it was {cost:,} × {days} ÷ {length} = {tied} cr, and 100 cr brought {gain} × 100 ÷ {tied} = {gain * 100 // tied} cr.")

    def test_602_a_hauler_without_a_home(self):
        week, hauler, goods, water = 7, 160, 40, 90
        stays = [("Aurora", 1), ("Borealis", 1), ("Foundry", 1), ("Quarry", 1), ("between two stations", 3)]
        held = [("trade-loop", place, hauler, days) for place, days in stays]
        held += [("trade-loop", "in the hold", goods, week), ("guest-water", "Aurora", water, week)]
        average = lambda name: sum(Fraction(cost * days, week) for purpose, place, cost, days in held if name in (purpose, place))
        loop, guests = (20, average("trade-loop")), (18, average("guest-water"))
        self.assertEqual((loop[1], guests[1]), (hauler + goods, water))
        self.assertEqual(loop[1] + guests[1], sum(average(place) for place in {place for _, place, _, _ in held}))
        self.assertTrue(all(2 * hauler * days < hauler * week for _, days in stays))
        self.has("602", f"trade-loop bought a hauler for {hauler} cr and has {goods} cr of goods on board all week. It flies between four stations and earns {loop[0]} cr. "
                 f"guest-water ties up {water} cr of water and earns {guests[0]} cr. "
                 f"For 100 cr that is {loop[0]} × 100 ÷ ({hauler} + {goods}) = {loop[0] * 100 // loop[1]} cr and {guests[0]} × 100 ÷ {water} = {guests[0] * 100 // guests[1]} cr.")
        self.has("607", "Something is still held | The same purpose as if it were lost. Free cash belongs to none (4)")

    def test_604_nothing_left_out(self):
        opening, result, correction, gap = 200, 12, -3, -2
        self.row("604", "Station of the first section, with a late fuel receipt of 3 cr and 2 cr missing", "cr")
        for name, amount in (("Opening", opening), ("Contributions", 0), ("Distributions", 0), ("Result of this period", result),
                             ("Corrections of earlier periods ([204])", up(correction)), ("Unexplained, found less missing ([203])", up(gap))):
            self.row("604", name, amount)
        self.row("604", f"Closing: {opening} + {result} − {-correction} − {-gap}", opening + result + correction + gap)

    def test_607_everything_ends_once(self):
        came, ended = {"At the start": 300, "Sales": 60, "Support": 5}, {"Sold": 40, "Used": 57, "Lost": 11}
        total, gone = sum(came.values()), sum(ended.values())
        self.drawn(f'T(("{total}"))', f'["Still held {total - gone}"]', *[f'["{name} {amount}"]' for name, amount in {**came, **ended}.items()])
        self.has("607", " + ".join(map(str, came.values())) + f" = {total}. Ended: " + " + ".join(map(str, ended.values()))
                 + f" = {gone}. Held: {total} − {gone} = {total - gone}.")

    def test_607_purposes_get_the_verdict_of_the_rule(self):
        cost, fee, sales, bonus = 40, 2, 60, 5
        crates, run, watch, loose = 20, 35, 20, 11
        used = cost + fee
        self.assertGreaterEqual(sales, used)
        self.row("607", "guest-water", "earn", f"{cost} + {fee} = {used}", f"{sales} cr, 4 of 4 guests", 2, f"pays: {sales} − {used} = {up(sales - used)}")
        self.row("607", "borealis-run", "move", run, f"{crates} of {crates} crates, {run} ÷ {crates} = {exact(run * 100 // crates)} cr each", 5, "serves")
        self.row("607", "quarry-watch", "defend", watch, "3 of 7 days of watch", 12, "costs")
        self.row("607", "No purpose recorded", "n/a", loose, f"{bonus} cr of support", 0, "unknown")
        self.row("607", "Together", "", f"{used} + {run} + {watch} + {loose} = {used + run + watch + loose}", f"{sales} + {bonus} = {sales + bonus} cr", 2 + 5 + 12, "")
        self.assertEqual(used + run + watch + loose, 40 + 57 + 11)

    def test_607_the_tree_and_the_sentences_agree(self):
        def by_sentences(p):
            if p["gap"]:
                return "unknown"
            if not p["stirred"]:
                return "quiet"
            sold, used, back = p["back"] > 0, p["used"], p["back"]
            if not sold and p["goal"] is None and p["went"]:
                return "feeds"
            late = p["running"]
            if p["earn"]:
                if sold and back >= used:
                    return "pays"
                late = late and (p["holds"] * (back - 10) >= (used - back) * 10 if sold else p["holds"] > 0 or used == 0)
            elif p["goal"] is None:
                return "unknown"
            elif p["goal"]:
                return "serves"
            if late:
                return "unfinished"
            return "costs" if used or p["hours"] else "quiet"

        def closes(p):
            if not p["running"]:
                return "no"
            if not p["earn"]:
                return "yes"
            gap = p["used"] - p["back"]
            brings = Fraction(p["holds"] * (p["back"] - 10), 10) if p["back"] else math.inf if p["holds"] else 0
            return "yes" if brings >= gap else "no"

        say = lambda test: "yes" if test else "no"
        answers = {
            "Q": lambda p: say(p["stirred"]), "A": lambda p: say(p["gap"]), "Z": lambda p: say(p["back"] == 0 and p["goal"] is None and p["went"]),
            "C": lambda p: say(p["earn"]), "D": lambda p: say(p["back"] > 0 and p["back"] >= p["used"]),
            "G": lambda p: "no goal" if p["goal"] is None else say(p["goal"]), "B": closes, "E": lambda p: say(p["used"] or p["hours"])}
        tree = next(d for d in re.findall(r"```mermaid\n(.*?)```", self.raw, re.S) if '["feeds"]' in d)
        names = dict(re.findall(r'\b([A-Z])\["([a-z]+)"\]', tree))
        edges = {(a, label.strip('" ')): b for a, label, b in re.findall(r'^  ([A-Z]) -- ("?[a-z ]+"?) -{2,3}> ([A-Z])', tree, re.M)}
        self.assertEqual({a for a, _ in edges}, set(answers))
        first, = re.findall(r'^  P\(\[".*?"\]\) --> ([A-Z])', tree, re.M)
        seen = collections.Counter()
        fields = {"stirred": [False, True], "gap": [False, True], "goal": [None, False, True], "went": [False, True], "earn": [False, True], "running": [False, True],
                  "used": [0, 10, 15, 20, 45], "back": [0, 15, 30], "holds": [0, 5, 20, 40], "hours": [0, 3]}
        for values in itertools.product(*fields.values()):
            purpose = dict(zip(fields, values))
            if purpose["back"] and purpose["used"] < 10 or purpose["earn"] and purpose["goal"] is not None:
                continue
            node = first
            while node not in names:
                node = edges[node, answers[node](purpose)]
            self.assertEqual(names[node], by_sentences(purpose), purpose)
            seen[names[node]] += 1
        self.assertEqual(set(seen), {"quiet", "unknown", "feeds", "pays", "serves", "unfinished", "costs"})

    def test_607_unfinished_needs_enough_in_hand(self):
        sold, cost, fuel, held = 30, 20, 25, 40
        gap = sold - cost - fuel
        self.has("607", f"It sold goods that cost {cost} cr for {sold} cr, burned {fuel} cr of fuel and holds goods that cost {held} cr. "
                 f"So far {sold} − {cost} − {fuel} = {up(gap)} cr.")
        brings = [Fraction(left * (sold - cost), cost) for left in (held, held // 2)]
        self.assertTrue(gap + brings[0] >= 0 > gap + brings[1])
        self.has("607", f"At the same margin the rest brings {held} × ({sold} − {cost}) ÷ {cost} = {brings[0]} cr. That covers the {-gap}, so it is unfinished. "
                 f"With {held // 2} cr of goods left it would bring {held // 2} × ({sold} − {cost}) ÷ {cost} = {brings[1]} cr, and the verdict is costs.")

    def test_607_an_order_over_two_weeks(self):
        bought, search, sold, goal, reached = 100, 40, 130, 300, [200, 100]
        weeks = [(0, search), (sold, bought)]
        last, whole = [back - used for back, used in (weeks[1], map(sum, zip(*weeks)))]
        self.assertTrue(last >= 0 > whole and max(reached) < goal <= sum(reached))
        self.has("607", f"In the first week an order buys 10 crates for {bought} cr and pays {search} cr for a search that finds no buyer. In the second it sells the crates for {sold} cr. "
                 f"The second week alone shows {sold} − {bought} = {up(last)} cr. All of it is {sold} − {bought} − {search} = {up(whole)} cr, and the verdict is costs. "
                 f"Another order has to bring {goal} plates. It brings {reached[0]} in the first week and {reached[1]} in the second: {reached[0]} + {reached[1]} = {sum(reached)}, so it serves.")

    def test_607_a_price_of_a_friend(self):
        cost, friend, bid, better = 40, 60, 35, 45
        self.assertTrue(friend >= better >= cost > bid)
        self.has("607", f"Water that cost {cost} cr goes to a friend for {friend} cr. Vega bids {bid} cr for it. {friend} − {cost} = {up(friend - cost)} cr "
                 f'is "at most", because at Vega\'s price it is {bid} − {cost} = {up(bid - cost)} cr. The verdict is unknown. '
                 f"If Vega had bid {better} cr, {better} − {cost} = {up(better - cost)} cr would still pay.")

    def test_607_a_favor_of_a_friend(self):
        units, paid, guests, ask, lower = 10, 10, 50, 6, 4
        worst = lambda kind, fair: at_worst([("independent", guests, None)], [(kind, paid, fair)])
        self.assertEqual([worst("related", units * ask), worst("related", units * lower), worst("unknown", units * ask)], [-10, 10, 40])
        self.has("607", f"A friend sells Lantern {units} water for {paid} cr, and guests pay {guests} cr for it. Vega asks {ask} cr for each. {guests} − {paid} = {up(guests - paid)} cr "
                 f'is "at most", because at Vega\'s price it is {guests} − {units} × {ask} = {up(guests - units * ask)} cr. The verdict is unknown. '
                 f"With an ask of {lower} cr, {guests} − {units} × {lower} = {up(guests - units * lower)} cr would still pay. It is the same if the friend gives the water, with a receipt for {paid} cr.")

    def test_607_a_friend_s_round_trip(self):
        cost, sold, paid, back = 30, 10, 100, 60
        shop, gain, none = sold - cost, undone(80, paid, back)["result"], undone(80, paid, paid)["result"]
        self.assertEqual([shop + gain > 0, shop + none < 0], [True, True])
        self.has("607", f"Vega pays the shop {sold} cr for water that cost {cost} cr: {sold} − {cost} = {up(shop)} cr. Then a friend buys 10 crates for {paid} cr, and sells them back two days later for {back} cr. "
                 f"Nothing was sold, and the {paid} − {back} = {gain} cr are a gain ([317] (6)). {up(shop)[0]}{-shop} + {gain} = {up(shop + gain)} cr is \"at most\", because the friend set both prices. "
                 f"With the same price both times nothing is gained, and the shop stands at {up(shop + none)} cr. The verdict is unknown.")
        self.row("607", "A gain on goods that went to and fro with a related or unknown party ([317] (6))", "The price of the first of the two deals", "There is no gain")

    def test_607_one_partner_for_both_deals(self):
        units, paid, price, upkeep = 10, 80, 120, 5
        real, level = (to_and_fro({}, [(1, "in", units, paid, "aurora"), (3, "out", units, back, "aurora")]) for back in (price, paid))
        gain, none = real["result"], level["result"]
        self.assertEqual((real["sold"], gain, none), (0, 40, 0))
        self.has("607", "Interest counts as a sale here. So does what somebody outside paid for a ship, a facility or a right, and a gain on something that went to and fro ([317] (6)). "
                 "Support, grants, what came back for a loss and debts that somebody gave up do not.",
                 f"The shop buys {units} plates from Vega for {paid} cr. Two days later Vega pays {price} cr for them at the same station. By [317] (6) nothing was bought or sold, and {price} − {paid} = {gain} cr are a gain. "
                 f"With {upkeep} cr of upkeep the shop has {gain} − {upkeep} = {up(gain - upkeep)} cr. The gain came from outside and counts as a sale, so the shop pays. "
                 f"If Vega were a friend, at worst nothing was gained: {none} − {upkeep} = {up(none - upkeep)} cr, and the verdict would be unknown.")
        self.row("607", "One partner for both deals", "It sold nothing", f"{up(gain - upkeep)} cr from Vega", "pays")

    def test_607_to_and_fro(self):
        def reached(there, back, limit=7):
            return sum(units for _, units in there) - sum(units for day, units in back if any(0 < day - came <= limit for came, _ in there))

        goal, crates = 30, 10
        there, back = [(day, crates) for day in (1, 3, 5)], [(day, crates) for day in (2, 4)]
        arrived = reached(there, back)
        self.assertEqual([reached(there, []), arrived, reached(there[:1], [(9, crates)])], [goal, crates, crates])
        self.has("607", "What is undone within the idle limit ([318]) is no result: crates that go back, plates that are taken apart again, guests who get their money back.")
        self.has("607", f"An order has to bring {goal} crates to Borealis. It takes the same {crates} crates there three times and back twice. "
                 f"{len(there)} × {crates} − {len(back)} × {crates} = {arrived} crates have arrived, and {goal} − {arrived} = {goal - arrived} are missing.")

    def test_607_a_loss_belongs_to_what_it_came_from(self):
        bought, brings, sold = 100, 40, 50
        off = bought - brings
        for named, stands in ((None, "order"), ("watch", "watch")):
            pool, cost, lost, own = traced([("in", "order", bought), ("lost", named, off), ("sold", "order", brings)])
            self.assertEqual((pool, sold - cost["order"], sold - cost["order"] - own["order"], lost[stands]), ({"order": 0}, sold - brings, sold - bought, off))
        self.has("607", f"An order buys 10 crates for {bought} cr. At the close bids would bring {brings} cr, so {bought} − {brings} = {off} cr are written off, and that entry names no purpose. "
                 f"A week later the order sells the crates for {sold} cr. That looks like {sold} − {brings} = {up(sold - brings)} cr. The {off} cr came from the order too. "
                 f"With them it is {sold} − {brings} − {off} = {up(sold - bought)} cr, and the verdict is costs. If the entry names the watch, the {off} cr stand there. "
                 f"The {up(sold - brings)} cr of the order are \"at most\", and its verdict is unknown.")
        self.row("607", "Something ended as lost or wasted, and the entry names another purpose", "That one. Sentence 10 tests the one that it came from")
        self.row("607", "Losses of its own goods and lots that stand under another purpose (5)", "These losses too", "The cost has no limit")
        self.row("607", "Something ended as lost or wasted, and the entry names no purpose", "The purpose that it came from: goods to those that bought or made them, by origin (3), a lot to the one that began or bought it")
        self.has("108", "Never spread it over the known purposes. Only a loss takes its purpose from the thing that is lost ([607] (5)).")
        self.row("805", "Unexplained payment, missing goods, or less counted than booked", "It was a cost of this period", "It comes back")
        draw = random.Random(607)
        for _ in range(300):
            brought, steps, held = collections.Counter(), [], 0
            for _ in range(draw.randrange(1, 12)):
                kind = draw.choice(["in", "sold", "lost"]) if held else "in"
                purpose = draw.choice(["mine", "shop", None])
                amount = draw.randrange(1, 90) if kind == "in" else draw.randrange(held + 1)
                held += amount if kind == "in" else -amount
                brought[purpose] += amount * (kind == "in")
                steps.append((kind, purpose, amount))
            pool, sold, lost, own = traced(steps)
            self.assertEqual(own, traced([(kind, purpose if kind != "lost" else None, amount) for kind, purpose, amount in steps])[2])
            self.assertEqual(sum(pool.values()), held)
            self.assertEqual(sum(brought.values()), held + sold.total() + lost.total())
            self.assertTrue(all(part >= 0 for part in pool.values()))
            nameless = sum(amount for kind, purpose, amount in steps if kind == "lost" and not purpose)
            if len([purpose for purpose in brought if brought[purpose]]) == 1:
                [only] = [purpose for purpose in brought if brought[purpose]]
                self.assertGreaterEqual(lost[only], nameless)

    def test_607_a_forgotten_purpose(self):
        guests, water, fuel = 60, 40, 25
        self.assertEqual([with_loose_ends(guests - water, loose) for loose in ([-fuel], [], [-20], [fuel])], ["unknown", "pays", "pays", "pays"])
        self.has("607", f"Guests pay the shop {guests} cr for water that cost {water} cr. pilot-1, who runs the shop, burns fuel for {fuel} cr and names no purpose. "
                 f"At best the shop made {guests} − {water} = {up(guests - water)} cr. At worst the fuel was for the shop, and it is {guests} − {water} − {fuel} = {up(guests - water - fuel)} cr. "
                 "The verdict is unknown ([805]). Fuel of a pilot who did nothing for the shop leaves it at pays, unless the shop had bought that fuel.")
        self.row("805", "Entry that names no purpose and gets none from [607] (5), in the time for which a purpose is judged ([607] (8)): by a pilot ([108]) who then also worked for it, or of goods that came from it",
                 "It was for that purpose, with all that is open about it, if that makes the answer worse", "It was for that purpose, if that makes the answer better")
        draw = random.Random(805)
        for _ in range(300):
            margin, loose = draw.randrange(-30, 31), [draw.randrange(-20, 21) for _ in range(draw.randrange(5))]
            histories = {"pays" if margin + sum(chosen) >= 0 else "costs" for size in range(len(loose) + 1) for chosen in itertools.combinations(loose, size)}
            self.assertEqual(with_loose_ends(margin, loose), histories.pop() if len(histories) == 1 else "unknown")

    def test_607_the_way_out(self):
        approved, burned, bought, sold, crates, fuel = 1, 2, 3, 60, 40, 25
        begins = lambda approval: bought if approval is None else min(approval, bought)
        verdict = lambda approval: with_loose_ends(sold - crates, [-fuel] if begins(approval) <= burned else [])
        self.assertEqual([verdict(approval) for approval in (approved, burned, bought, bought + 1, None)], ["unknown", "unknown", "pays", "pays", "pays"])
        self.has("607", "An order or a project begins with its first entry, or with its approval ([1001]) if that came first.",
                 f"An order is approved on day {approved}. On day {burned} pilot-1 burns fuel for {fuel} cr on the way out and names no purpose. "
                 f"On day {bought} pilot-1 buys 10 crates for {crates} cr for the order, and sells them for {sold} cr. The books show {sold} − {crates} = {up(sold - crates)} cr. "
                 f"The order began with its approval, so the fuel may have been for it: {sold} − {crates} − {fuel} = {up(sold - crates - fuel)} cr. The verdict is unknown.")

    def test_607_a_patron(self):
        guests, water, patron = 30, 40, 15
        self.assertTrue(guests + patron >= water > guests)
        self.has("607", f"Guests pay a shop {guests} cr for water that cost {water} cr, and a patron adds {patron} cr. {guests} + {patron} − {water} = {up(guests + patron - water)} cr, so the shop pays. "
                 f"Without the patron it is {guests} − {water} = {up(guests - water)} cr, so it stands among the leaks as one that looks good. "
                 "An insurance payment for something that the shop never lost would look the same. "
                 "If no guest pays anything, the patron alone does not make it pay: the shop is quiet, or costs once it has used something.")
        judge = lambda sold, support, used: "pays" if sold and sold + support >= used else "costs" if used else "quiet"
        self.assertEqual([judge(guests, patron, water), judge(0, patron, 0), judge(0, patron, patron - 1), judge(guests, 0, water)], ["pays", "quiet", "costs", "costs"])
        self.drawn('D{{"Did it sell, and did at least<br/>as much come back as it used?"}}', "D -- yes --> Y", 'E{{"Did it use anything,<br/>credits or hours?"}}', "E -- no --> J")
        without_help = lambda margin, support, recoveries, losses: margin - support - max(0, recoveries - losses)
        self.assertEqual([without_help(guests + patron - water, patron, 0, 0), without_help(guests + patron - water, 0, patron, 0), without_help(guests + patron - water, 0, patron, 20)], [-10, -10, 5])
        self.row("607", "Looks good", "A purpose would pay, and no longer does once its margin is worked out again (sentences 10 and 12), or once support, grants ([312]) and recoveries above its own losses ([309]) are taken off",
                 "What would the margin be at an independent price, or without help? Would the goods have brought more as they were?")

    def test_607_ore_that_others_want(self):
        ore, cost, fee, plates, sold, bid, low, ask = 40, 320, 80, 4, 600, 20, 12, 180

        def stands_at(cost, units, bids):
            left, taken = units, []
            for price, depth in sorted(bids, reverse=True):
                taken.append((min(left, depth), price))
                left -= taken[-1][0]
            parts = share(cost, [*(count for count, _ in taken), left])
            return parts[-1] + sum(max(part, count * price) for part, (count, price) in zip(parts, taken))

        beside = lambda price: sold - stands_at(cost, ore, [(price, ore)]) - fee
        self.assertEqual([sold - cost - fee, beside(bid), beside(low)], [200, -280, 40])
        self.has("607", f"The refinery makes {plates} plates from {ore} ore that cost {cost} cr, for a fee of {fee} cr. The plates sell for {sold} cr: {sold} − {cost} − {fee} = {up(sold - cost - fee)} cr, so it pays. "
                 f"That day Vega bid {bid} cr for each ore. Sold as it was, it would have brought {ore} × {bid} = {ore * bid} cr. "
                 f"Beside that the plates made {sold} − {ore * bid} − {fee} = {up(beside(bid))} cr, so the refinery stands among the leaks as one that looks good. "
                 f"If Kestrel sells such plates for {ask} cr each, they were dear to make as well: {ore * bid} + {fee} − {plates} × {ask} = {ore * bid + fee - plates * ask} cr. "
                 f"With a bid of {low} cr nothing leaks: {sold} − {ore} × {low} − {fee} = {up(beside(low))} cr.",
                 'For "Looks good" and "Dear to make or fetch", each unit that is used, goes into a job or is carried to another place counts at the independent bid that it would have got where it was ([403]), '
                 "less fee and tax ([306] (2)), if that is more than it stands at. That goes on with what becomes of it. The books and the verdict stay as they are.")
        self.row("403", "[607]", "What goods would have brought as they were", "Bids at the place that they leave")
        chance = random.Random(12)
        for _ in range(300):
            units = chance.randint(1, 60)
            cost = units * chance.randint(0, 15)
            bids = [(chance.randint(1, 30), chance.randint(1, 50)) for _ in range(chance.randint(0, 3))]
            self.assertGreaterEqual(stands_at(cost, units, bids), cost)
            self.assertEqual(stands_at(cost, units, []), cost)
            self.assertGreaterEqual(stands_at(cost, units, [*bids, (chance.randint(1, 30), chance.randint(1, 50))]), stands_at(cost, units, bids))
            steps = [(chance.randint(0, 300), chance.randint(0, 90)) for _ in range(chance.randint(1, 5))]
            stands = cost
            for brings, more in steps:
                stands = max(stands, brings) + more
            later = lambda n: sum(more for _, more in steps[n:])
            self.assertEqual(stands, max([cost + later(0), *(brings + later(n) for n, (brings, _) in enumerate(steps))]))

    def test_607_does_the_watch_help(self):
        def beside(hours, used, losses, start, end):
            places = {place for _, place, _ in [*hours, *used] if place}
            windows = [(2 * start - end, start), (start, end)]
            within = lambda rows, first, last: sum(amount for day, place, amount in rows if first <= day < last and (not places or place in places))
            return [[within(rows, *window) for window in windows] for rows in (hours, used, losses)]

        losses = [(1, "quarry", 40), (5, "quarry", 24), (6, "aurora", 30), (9, "quarry", 9), (12, "aurora", 7)]
        hours, used = [(8, "quarry", 5), (10, "quarry", 7)], [(8, "quarry", 20)]
        rows = beside(hours, used, losses, 7, 14)
        self.assertEqual(rows, [[0, 12], [0, 20], [40 + 24, 9]])
        for name, row in zip(("Hours on watch", "Used, cr", "Lost to raiders at Quarry, cr"), rows):
            self.row("607", name, *row)
        self.assertEqual(beside([(8, None, 12)], [], losses, 7, 14)[2], [64 + 30, 9 + 7])
        self.assertEqual(beside(hours, used, losses, 5, 8), [[0, 0], [0, 0], [0, 24]])
        before, now = rows[2]
        self.has("607", f"{before} − {now} = {before - now} cr less were lost, for {rows[1][1]} cr and {rows[0][1]} hours. Perhaps nobody came. The verdict stays costs, because the goal was 7 days of watch.",
                 "What a purpose is said to have prevented is no result, because nobody can show it ([707]).",
                 "Its places are those that its hours and entries name. If they name none, take the whole group.")
        self.row("607", "Does our watch help?", "What was lost there before and with it, sentence 13")

    def test_607_a_share_of_the_rent(self):
        guests, water, rent, carries = 60, 45, 100, 25
        parts = dict(zip(("shop", "rest"), share(rent, [carries, rent - carries])))
        self.assertEqual(parts["shop"], carries)
        self.has("607", f"Guests pay the shop {guests} cr for water that cost {water} cr. The station costs {rent} cr of rent, and the shop carries {carries} of them: "
                 f"{guests} − {water} − {carries} = {up(guests - water - carries)} cr, so it costs. Beside that stand the {carries} cr. "
                 f"If the shop closes, the rent stays, and the group lacks {guests} − {water} = {guests - water} cr.",
                 "Beside what it used stands its share of costs that one entry divides between it and others, such as rent ([305] (3), [1004] (3)). When the work stops, that share stays, unless the common cost falls with it.")
        chance = random.Random(305)
        for _ in range(200):
            works = [f"work-{n}" for n in range(chance.randint(1, 5))]
            came, own = ({work: chance.randint(0, 90) for work in works} for _ in range(2))
            bill, weights = chance.randint(0, 200), [chance.randint(0, 9) for _ in works]
            carried = lambda staying: dict(zip(staying, share(bill, [weights[works.index(work)] or 1 for work in staying]))) if staying else {}
            group = lambda staying: sum(came[work] - own[work] - carried(staying)[work] for work in staying) - (0 if staying else bill)
            for work in works:
                staying = [other for other in works if other != work]
                self.assertEqual(group(works) - group(staying), came[work] - own[work])

    def test_607_one_verdict_everywhere(self):
        sales, used = 52, 40
        self.has("607", "Every report that names the verdict of a purpose gives this one.")
        self.row("801", "Result, worst, best and verdict of a purpose = the same in every other report that names it ([607])", f"{sales - used} = {sales - used}")
        self.has("801", "The statement decides the verdict of each purpose. The flow report ([607]) takes it from there, with both ends. "
                 "If it finds a wider end itself, it shows that one and names the purpose, because one of the two reports is wrong. A flow report without the statement says so, and its verdicts are provisional.")
        self.row("805", "Which verdict does each purpose have?", "[607] (6)")

    def test_607_hours_in_goods(self):
        mine, refinery, shop, made, sold, margin = 4, 2, 1, 10, 5, 40
        gone, left = share(mine + refinery, [sold, made - sold])
        behind = gone + shop
        self.assertEqual((behind + left, margin % behind), (mine + refinery + shop, 0))
        self.has("607", f"The mine works {mine} hours, and the refinery {refinery} hours to turn all the ore into {made} plates. "
                 f"The shop needs {shop} hour to sell {sold} of them, {margin} cr above their cost. "
                 f"Behind the sale stand ({mine} + {refinery}) × {sold} ÷ {made} + {shop} = {behind} hours, so an hour brings {margin} ÷ {behind} = {margin // behind} cr. "
                 f"With the hour of the shop alone it would look like {margin // shop} cr.")

    def test_607_what_a_margin_may_rest_on(self):
        sale, nothing = [("independent", 50, None)], []
        for rests, again, missing in (("Unpriced goods", at_worst(sale, [("unpriced", 0, 60)]), at_worst(sale, [("unpriced", 0, None)])),
                                      ("A sale to a related or unknown party above the independent price", at_worst([("related", 60, 35)], nothing), at_worst([("unknown", 60, None)], nothing)),
                                      ("Goods that a related party sold or brought in below the independent price", at_worst(sale, [("related", 10, 60)]), at_worst(sale, [("related", 10, None)]))):
            row = next(row for head, rows in tables(self.rules["607"]) if head[0] == "The margin rests on" for row in rows if row[0].startswith(rests))
            self.assertEqual((again, missing), (35, 0) if "sale to" in rests else (-10, -math.inf))
            self.assertEqual(row[2], "The sale brings nothing" if "sale to" in rests else "The cost has no limit")
            self.assertIn("independent bid" if "sale to" in rests else "independent ask", row[1])

    def test_607_every_cost_line_has_one_end(self):
        ends = next(rows for head, rows in tables(self.rules["607"]) if head[0] == "End")
        listed = [w.strip().lower() for r in ends for w in r[2].split(",") if not w.startswith("None")]
        lines = {name for code, name, *_ in chart() if code.startswith("expense:")}
        self.assertEqual(len(listed), len(set(listed)))
        words = {"cost-of-sales": "cost of sales", "aid-given": "aid given", "finance-cost": "finance cost", "idle-capacity": "idle capacity", "other-costs": "other costs"}
        for line in lines:
            self.assertEqual(listed.count(words.get(line, line)), 1, line)

    def test_608_withheld(self):
        shown, hidden = 45, 15
        self.has("608", f'Sales are {shown + hidden} cr. The report shows {shown} cr by party and one row "withheld, 2 parties, {hidden} cr". {shown} + {hidden} = {shown + hidden}.')

    def test_609_one_day_of_one_pilot(self):
        cash, tank, each, ore, burned, sold, sales, reward, bought, paid, policy, counted = 150, 40, 2, 20, 10, 15, 75, 30, 10, 25, 7, 221
        fuel, cost = tank * each, burned * each
        premium = policy // 7
        result = sales + reward - cost - premium
        expected = cash + sales + reward - paid - policy
        gap = counted - expected
        kept, unused = fuel - cost + paid, policy - premium
        closing = cash + fuel + result + gap
        self.assertEqual(closing, counted + kept + unused)
        self.assertEqual(tank - burned + bought, tank)
        self.row("609", f"Opening: cash {cash}, {tank} fuel at {each} cr", f"{cash} + {fuel} = {cash + fuel}", "Count at the start. At 00:00 UTC the log has the wallet ([201] (7))")
        self.row("609", f"Sold {sold} of {ore} ore", sales, "Market receipt")
        self.row("609", f"Mission reward for delivering the other {ore - sold} ore", reward, "Mission receipt")
        self.row("609", f"Cost of {ore} ore: {burned} fuel burned on the trip", up(-cost), f"Fuel log, {burned} × {each}")
        self.row("609", f"Insurance: 1 of 7 days of a {policy} cr policy", up(-premium), f"Policy, {policy} ÷ 7")
        self.row("609", f"Result: {sales} + {reward} − {cost} − {premium}", result, "")
        self.row("609", f"Cash counted {counted}, expected {cash} + {sales} + {reward} − {paid} − {policy} = {expected}", up(gap), "Count at the end, unexplained")
        self.row("609", f"Closing: {cash + fuel} + {result} − {-gap}", closing, "")
        self.row("609", f"Made up of cash {counted}, {tank} fuel at {fuel - cost} + {paid} = {kept}, insurance left {policy} − {premium} = {unused}",
                 f"{counted} + {kept} + {unused} = {closing}", "")
        self.row("609", "Ship", "The one that every new pilot gets for nothing. It is still there, and it stands at 0 cr")
        self.row("609", "Runs out first", f"Fuel: {tank} ÷ {burned} = {tank // burned} more trips")
        self.row("609", "Not known", f"Where {-gap} cr went. The log was read only from 06:00 UTC on, so it happened before that ([201] (8))")
        limit = cash + fuel
        self.assertLessEqual(-gap * 100, limit)
        self.row("609", "Status", f"closed. The open {-gap} cr are below the limit of {limit} × 1 ÷ 100 = {exact(limit)} cr ([805])")
        self.has("609", f"The other cash moves of the day were {bought} fuel bought for {paid} cr and the policy of {policy} cr.")

    def test_801_sums_of_the_station(self):
        cash, stock, sales, cost = 100, 100, 52, 40
        self.row("801", "Assets = debts + net assets", f"{cash + sales} + {stock - cost} = 0 + {cash + stock + sales - cost}")
        self.row("801", "Opening + changes = closing net assets", f"{cash + stock} + {sales - cost} = {cash + stock + sales - cost}")
        self.row("801", "Opening cash + flows = closing cash", f"{cash} + {sales} = {cash + sales}")
        self.row("801", "For each item: opening + in − out = closing", "10 + 0 − 4 = 6")
        self.row("801", "For each line: detail rows = the line", f"{sales} = {sales}")
        self.row("801", "Own transfers net to zero over all places", "0 = 0")
        self.row("801", "What was there + came in = ended + held ([607])", f"{cash + stock} + {sales} = {cost} + {cash + stock + sales - cost}")

    def test_804_cases(self):
        def case(number, given, wanted):
            self.row("804", number, given, wanted)
        case(1, "Buy ten service units for 100 cr. Own storage values them at 140 cr", "Cash −100, stock +100, earnings 0. The 140 is shown apart")
        price, cost, fee = 15, 10, 2
        case(2, f"Sell four of ten at {price} cr each, cost {cost} each, {fee} cr of selling fee",
             f"Cash {4 * price} − {fee} = +{4 * price - fee} if settled, revenue {4 * price}, cost of sales {4 * cost}, fees {fee}, "
             f"profit {4 * price} − {4 * cost} − {fee} = {4 * price - 4 * cost - fee}, stock left {6 * cost}")
        case(3, "Two sites each hold ten spare units. One reachable outside bid for ten at 2 cr", "At most 10 × 2 = 20 cr across both. Ten units unmatched")
        gap = 100
        case(4, f"The treasury rises {gap} cr, then falls {gap} cr, without explanation", f"Net zero. Two open lines, {gap} + {gap} = {2 * gap} cr gross. No sale or repair is guessed")
        sales, replace = 52, 14
        case(8, f"Receipts {sales} cr, four units used at {cost} cr, replacement at {replace} cr each",
             f"Earnings {sales} − {4 * cost} = {up(sales - 4 * cost)} cr, surplus {sales} − {4 * replace} = {up(sales - 4 * replace)} cr. A new quote alone cannot change earned income")
        known, blind = share(60, [5, 5])[0], share(4, [5, 5])[0]
        case(11, "5 of 10 units are sold. The pool cost 60 cr and 4 of its units are unpriced", f'Known cost 60 × 5 ÷ 10 = {known} cr, {blind} unpriced units sold, profit "at most" ([303])')
        case(12, "100 cr appear on day 2. On day 5 a sale of 62 cr from day 2 is proven", f"62 cr of sales on day 2, 100 − 62 = {100 - 62} cr still open since day 2 ([203])")
        case(13, "In one tick 10 units are bought for 140 cr and 4 are sold from a pool that held 10 for 100 cr", f"Cost of sales 4 × 240 ÷ 20 = {share(240, [4, 16])[0]} cr ([205])")
        ore, gas = share(50, [24, 16])
        case(14, "A trip that cost 50 cr lands 24 ore and 16 gas, without prices", f"Ore {ore} cr, gas {gas} cr ([304])")
        into, idle = share(60, [8, 4])
        case(15, "A facility costs 60 cr a day for 12 normal runs and does 8", f"{into} cr into goods, {idle} cr idle ([305])")
        paid, aside = 2 * 900 * 101 // 100, 2 * 1000 * 101 // 100
        case(16, "A buy order for 4 at 10 cr with 1 % fee fills 2 at 9 cr", f"{exact(paid)} cr paid, {exact(aside - paid)} cr back, {exact(aside)} cr still set aside ([302])")
        case(17, "A ship at 80 cr and cargo at 30 cr are lost. Insurance pays 60 cr", f"Loss 80 + 30 = {80 + 30} cr and recovery 60 cr, on two lines ([309])")
        case(18, "10 units that cost 100 cr are sold to a party for 200 cr and bought back for 210 cr within the week, in either order", f"Sales 0, other cost 210 − 200 = {210 - 200} cr, stock 100 cr ([317])")
        case(19, "A job took in 70 cr and has not moved for nine days. Cancelling returns goods of 25 cr", f"Carry 25 cr, cost 70 − 25 = {70 - 25} cr ([318])")
        case(20, "A party that nobody classified buys for 90 cr", "Sales 90 cr, party unknown, on its own line ([101])")
        case(21, "Purpose is missing on 11 of 108 cr of cost", f'{108 - 11} cr by purpose, 11 cr under "no purpose", {108 - 11} + 11 = 108 ([108])')
        worst, best = 52 - 5 - 48, 52 - 48
        case(22, "Collections 52 cr, of which 5 cr are unexplained. Replacement costs 48 cr",
             f"The verdict could be {up(worst)} or {up(best)}, so the 5 cr are material and the report stays provisional ([805])")

    def test_805_gap_changes_the_verdict(self):
        units, price, sales, dark = 4, 12, 52, 5
        cost = units * price
        worst, best = sales - dark - cost, sales - cost
        self.assertTrue(worst < 0 <= best)
        self.row("805", f"Station: replacement costs {units} × {price} = {cost} cr, collections {sales} cr, {dark} of them unexplained", "cr", "Verdict")
        self.row("805", f"At its worst: {sales} − {dark} − {cost}", up(worst), "Draws on capital")
        self.row("805", f"At its best: {sales} − {cost}", up(best), "Self-maintaining")
        self.has("805", f"The verdict changes, so {dark} cr are material here.")
        opening, each = 200, 80
        self.assertTrue(each < opening < 3 * each)
        self.has("805", f"Opening net assets are {opening} cr and the limit is 1 %, {opening} × 1 ÷ 100 = {cr(opening)} cr. "
                 f"Three gaps of {exact(each)} cr on one line are 3 × {exact(each)} = {exact(3 * each)} cr.")

    def test_805_what_to_find_out_first(self):
        shown, takes = 20, [60, 25, 5]
        after = [shown - sum(takes[n:]) for n in range(len(takes) + 1)]
        self.assertTrue(after[1] < 0 <= after[2])
        self.has("805", "Under each open verdict list the items that could change it, alone or with others, each with what would settle it and whom to ask. Take each one at its best and the rest at their worst: the one that lifts the answer most stands first. What can no longer change the verdict needs no search.")
        self.row("805", f"The shop shows {up(shown)} cr. What to find out first", "It takes at worst, cr", "Left at worst, cr")
        self.row("805", "Three things are open", f"{' + '.join(map(str, takes))} = {sum(takes)}", f"{shown} − {sum(takes)} = {up(after[0])}")
        self.row("805", "1. Somebody counts the 10 plates on its shelf", takes[0], f"{up(after[0])} + {takes[0]} = {up(after[1])}")
        self.row("805", f"2. The receipt of a guest who paid {takes[1]} cr turns up", takes[1], f"{up(after[1])} + {takes[1]} = {up(after[2])}. The shop pays")
        self.row("805", f"3. What were {takes[2]} cr of fuel for?", takes[2], "Nobody needs to know")
        self.row("607", "Which of it should we find out first?", "[805] (12)")
        chance = random.Random(43)
        for _ in range(300):
            margin, open_items = chance.randint(0, 60), sorted((chance.randint(1, 50) for _ in range(chance.randint(1, 7))), reverse=True)
            sure = lambda left: margin - sum(left) >= 0
            first = next(n for n in range(len(open_items) + 1) if sure(open_items[n:]))
            fewest = min(len(open_items) - len(left) for size in range(len(open_items) + 1) for left in itertools.combinations(open_items, size) if sure(left))
            self.assertEqual(first, fewest)

    def test_201_the_free_daily_count_has_one_moment(self):
        self.has("201", "writes down the balance of every wallet at the start of each UTC day")
        self.assertEqual(set(re.findall(r"\d\d:\d\d(?= UTC(?! on,))", self.text)), {"00:00"})
        self.row("806", "At 00:00 UTC", "The balance of every wallet, in the game's own log ([201] (7))")
        self.has("609", "At 00:00 UTC the log has the wallet ([201] (7))")

    def test_805_lost_only_once(self):
        units, cost, bids = 10, 100, 60
        def worst(late, brings):
            left = units - late
            return cost * late // units + max(cost * left // units - brings * left // units, 0)
        self.assertEqual([worst(late, bids) for late in (0, 4, 10)], [40, 40 + 24, 100])
        self.assertTrue(all(worst(late, brings) <= cost for late in range(units + 1) for brings in range(0, 200, 10)))
        self.has("805", f"{units} crates that cost {cost} cr have been on the way for nine days, and bids would bring {bids} cr for them.",
                 f"At worst the crates cost {cost} cr, not {cost} + {cost} − {bids} = {cost + cost - bids} cr.")

    def test_805_a_sale_that_nobody_can_show(self):
        earned, units, cost, price = 60, 10, 80, 76
        bought, sold, empty = ("in", units, cost), ("out", units, price), ("count", 0, 0)
        told, silent = one_case([bought, sold, empty]), one_case([bought, empty])
        shown, (low, high) = earned + told[1], widest([told], silent)
        self.assertEqual((shown, earned + low, earned + high), (56, -20, 60))
        self.assertEqual(widest([told], silent), silent[:2])
        self.has("805", f"The shop earned {earned} cr with water and holds {units} plates that cost {cost} cr. A raid takes them, and nobody says so. "
                 f"Somebody types that Vega bought them for {price} cr, and a friend puts that money into the treasury, so every count fits. The books show {earned} + {price} − {cost} = {up(shown)} cr. "
                 f"At worst nobody bought the plates. Then the count misses ten of them and finds {price} cr that have to go back: {earned} − {cost} = {up(earned + low)} cr. "
                 "The verdict is unknown, as it is if nobody types anything. It is the same if somebody types that the watch used them up.",
                 "Each of these cases is a full set of books, and every count stands in it. What a count misses or finds there, and what nobody counted there, is open too ([203]). "
                 "So the two ends are the widest of several reports: one with the entry for each moment that it may have had, and one without it. An entry that nobody can show never makes an answer surer than silence.")
        self.row("805", "A sale that nobody can show", up(shown), up(earned + low), "unknown", "The shop")
        self.has("203", "A manager's word does not clear a line, and an entry without a record does not keep one from opening ([805] (14)).")

    def test_805_the_only_sale(self):
        cost, price, units, patron = 80, 76, 10, 5
        pays = lambda sold, result: sold > 0 and result >= 0
        found = ("count", units, 0)
        told, silent = one_case([("in", units, cost), ("out", units, price), found]), one_case([("in", units, cost), found])
        shown, without = patron + told[0], patron + silent[0]
        self.assertEqual([(shown, pays(price, shown)), (without, pays(0, without))], [(1, True), (5, False)])
        self.has("805", f"Somebody types that the shop sold {units} plates that cost {cost} cr, for {price} cr. A patron gave {patron} cr: {patron} + {price} − {cost} = {up(shown)} cr. "
                 f"A count finds the ten plates on the shelf, so at worst nobody bought them. Then the shop has {without} cr, which is more, but it sold nothing. "
                 "A purpose that sold nothing does not pay ([607] (6)), so the verdict is unknown.",
                 "If one verdict differs, the item is material. The verdict counts, not the amount: a purpose that may have sold nothing does not surely pay ([607] (6)).")
        self.row("805", "The only sale", up(shown), f"{up(without)}, and nothing sold", "unknown", "The shop")

    def test_805_a_receipt_that_explains_a_count(self):
        earned, units, cost, left, sold, price = 100, 5, 30, 2, 3, 6
        bought, sale, count = ("in", units, cost), ("out", sold, price), ("count", left, 0)
        moments = [one_case(steps) for steps in ([sale, bought, count], [bought, sale, count], [bought, count, sale])]
        self.assertEqual([short > 0 for *_, short in moments], [True, False, True])
        gone, (low, high) = share(cost, [sold, left])[0], widest(moments, one_case([bought, count]))
        self.assertEqual((gone, earned + moments[1][0], earned + low, earned + high), (18, 88, 82, 100))
        self.has("805", f"The shop earned {earned} cr with crates. On day 1 it buys {units} water for {cost} cr, and on day 7 somebody counts {left}. The {sold} that are missing cost {cost} × {sold} ÷ {units} = {gone} cr. "
                 f"A receipt says that {sold} water brought {price} cr, but not when. If that was since day 1, nothing is missing: {earned} + {price} − {gone} = {up(earned + moments[1][0])} cr. "
                 "Before day 1 there was no water that could leave. "
                 f"If the receipt belongs to another period, at worst the {sold} are lost: {earned} − {gone} = {up(earned + low)} cr. The shop pays for certain.")
        self.row("805", "A receipt that explains a count", up(earned), up(earned + low), "pays, at both ends", "The shop")

    def test_805_one_receipt_twice(self):
        rent = 50
        self.has("805", f"Vega has paid Lantern 200 cr before. Now it rents a berth for {rent} cr, payable later. A second entry books the same deal a minute later, with the same receipt. "
                 f"The books show {rent} + {rent} = {2 * rent} cr. At worst it was one deal, {2 * rent} − {rent} = {rent} cr.")
        self.row("805", "Two entries with the same receipt that differ in nothing but id, time or purpose", "The later one did not happen", "Both happened")

    def test_805_an_input_without_a_price(self):
        units, wire, crystal, lamp, sold = 10, 20, 3, 9, 60
        worst = wire + units * crystal
        self.has("805", f"{units} lamps took wire for {wire} cr and {units} crystals that nobody priced. They are sold for {sold} cr, and {sold} − {wire} = {up(sold - wire)} cr is shown. Crystals are offered at {crystal} cr, lamps at {lamp} cr. "
                 f"At worst the lamps cost {wire} + {units} × {crystal} = {worst} cr, and {sold} − {worst} = +{sold - worst} cr still pays. "
                 f"To put the price of a lamp on top would count the wire twice: {sold} − {wire} − {units} × {lamp} = {up(sold - wire - units * lamp)} cr.")

    def test_805_two_rows_at_once(self):
        cost, price = 80, 152
        shown = price - cost
        histories = [shown, 0 - cost, 0]
        added = shown + sum(history - shown for history in histories)
        self.assertEqual((min(histories), added), (-cost, -price))
        self.has("805", "If several rows fit, take the worst and the best of all of them, never their sum.",
                 f"A friend pays the shop {price} cr for 10 crates that cost {cost} cr. Nobody else bids for crates, and the sale has no record. The shop shows {price} − {cost} = {shown} cr. "
                 f"If the friend's price is worth nothing, it made 0 − {cost} = {up(-cost)} cr. If there was no sale, it made 0 cr. At worst it is {up(min(histories))} cr. "
                 f"To add both would count the same {price} cr twice: {shown} − {price} − {shown} = {up(added)} cr.")

    def test_805_a_return_that_nobody_can_show(self):
        cost, price, back = 20, 50, 55
        left = undone(cost, price, back)["result"]
        self.assertEqual([left, price - cost], [-5, 30])
        self.has("805", f"The shop sells Vega 5 water that cost {cost} cr for {price} cr: {price} − {cost} = {up(price - cost)} cr. "
                 f"Somebody books that the shop bought 5 water from Vega for {back} cr, without a record. That undoes the sale, and {price} − {back} = {up(left)} cr is left. "
                 f"If the purchase did not happen, the sale stands, and so do the {price - cost} cr. The verdict is unknown.")

    def test_805_stock_that_nobody_counted(self):
        units, paid, sold, price = 20, 160, 10, 100
        cost = round_alone(paid * sold, units)
        rest = paid - cost
        self.assertEqual([with_loose_ends(price - cost, loose) for loose in ([-rest], [])], ["unknown", "pays"])
        self.drawn('S{{"The same answer<br/>at both ends?"}}', "S -- yes --> A", 'U["The answer is unknown.<br/>The item is material"]')
        self.has("805", "What an open item loses at its worst belongs to the purpose that the thing came from, like any other loss ([607] (5)). Whoever does not look must not stand better than whoever looks.",
                 f"The shop buys {units} plates for {paid} cr and sells {sold} of them for {price} cr: {price} − {cost} = {up(price - cost)} cr. Nobody counts the other {units - sold}, which cost {rest} cr. "
                 f"At worst they are gone, and the shop had bought them: {price - cost} − {rest} = {up(price - cost - rest)} cr. The verdict is unknown until somebody counts.")
        self.row("805", "Unpriced units that were used, sold or lost, or are missing",
                 "They cost the independent ask of what came in without a price. For a product that is the input, and the known part of its cost stays. Without an ask their cost has no limit", "They cost nothing")

    def test_805_a_purchase_that_nobody_can_show(self):
        def cost(steps):
            units, held, costs = 0, 0, []
            for kind, amount, paid in steps:
                if kind == "in":
                    units, held = units + amount, held + paid
                else:
                    costs.append(round_alone(held * amount, units))
                    units, held = units - amount, held - costs[-1]
            return costs

        old, more, cheap, sold, price = 10, 90, 9, 10, 50
        shown, worst = cost([("in", old, old * 1000), ("in", more, cheap * 100), ("out", sold, 0)])[0], cost([("in", old, old * 1000), ("out", sold, 0)])[0]
        self.assertEqual((shown, worst), (1090, 10000))
        self.has("805", f"The shop holds {old} plates that cost {old * 10} cr. Somebody books {more} more for {cheap} cr, without a record. "
                 f"Now ten plates cost {sold} × {old * 10 + cheap} ÷ {old + more} = {exact(shown)} cr, and the shop sells ten for {price} cr: {price} − {exact(shown)} = +{exact(price * 100 - shown)} cr. "
                 f"At worst that purchase did not happen, and they cost {worst // 100} cr: {price} − {worst // 100} = {up(price - worst // 100)} cr. The verdict of the shop is unknown.")
        self.has("805", "What follows from an open entry is open with it. Work it out again as the third table says: without the entry if at its worst it did not happen, and in each case of (10) if its time is missing. "
                 "The difference concerns the purpose that used the units or made the deal, whatever purpose the entry names.")
        for follows, without in (("The cost of all that leaves its pools from that moment on ([303])", "At the average without it. If the pool then holds too little, the rest came in without a price ([203] (7))"),
                                 ("What a count misses or finds ((14))", "Each count is compared again"),
                                 ("Whose goods a loss took ([607] (5))", "It is shared again over what was there"),
                                 ("The deals, gifts and support that it undoes or that undo it ([317] (6), [312] (4))", "They stand, or are matched with the next deal that fits, if there is one"),
                                 ("The claims and debts that it pays", "They are open again"),
                                 ("What it took back, if it is a correction ([204])", "It is in the books again, with all that follows from it")):
            self.row("805", follows, without)
        cheap, dear = [("in", 10, 1000), ("out", 10, 0)], ("in", 10, 10000)
        costs = [cost(steps)[0] for steps in (cheap, [cheap[0], dear, cheap[1]])]
        self.has("805", f"The shop holds 10 plates that cost 10 cr, and sells ten for {price} cr: {price} − {costs[0] // 100} = {up(price - costs[0] // 100)} cr. An undated receipt says that 10 more came for 100 cr. "
                 f"It is in no total ([202] (4)). If they were there before the sale, ten plates cost 10 × 110 ÷ 20 = {costs[1] // 100} cr, and {price} − {costs[1] // 100} = {up(price - costs[1] // 100)} cr. The verdict is unknown again. "
                 "An order that sells five of them last week and five this week gets the same two answers, in the report of this week and in one over both weeks.")
        halves, late = [("out", 5, 0)] * 2, [("in", 10, 1000), ("out", 5, 0), dear, ("out", 5, 0)]
        self.assertEqual([sum(cost(steps)) for steps in ([cheap[0], *halves], [cheap[0], dear, *halves], late)], [*costs, 500 + 3500])
        dear, brings = [("in", 10, 10000), ("out", 10, 0), ("in", 10, 1000), ("out", 10, 0)], 3000
        self.assertEqual([brings - cost(dear)[-1], brings - cost(dear[:1] + dear[2:])[-1]], [2000, -2500])

    def test_203_a_ship_that_nobody_saw_come(self):
        brings, known = 100, 0
        self.has("203", "The same holds for a ship, a facility or a job that nobody saw begin.")
        self.has("203", f"Lantern sells a hauler for {brings} cr, and the receipt of its purchase has no time. The hauler was found at that moment, without a price: "
                 f"{brings} − {known} = {up(brings - known)} cr \"at most\". The books go on, and the gaps name both the ship and the receipt.")

    def test_805_the_only_purchase(self):
        units, typed, brings, ask = 10, 1, 50, 6
        found = {"shown": brings - typed, "without it, for nothing": brings, "without it, at the ask": brings - units * ask}
        self.assertEqual((min(found.values()), max(found.values())), (-10, 50))
        self.has("805", f"Somebody types that the shop bought {units} water for {typed} cr, and the shop sells them for {brings} cr: {brings} − {typed} = {up(found['shown'])} cr. "
                 f"Without that purchase nobody knows what the water cost. Others ask {ask} cr each, so at worst it is {brings} − {units} × {ask} = {up(min(found.values()))} cr. The verdict is unknown.")
        self.has("203", "If more leaves than the books hold, the shortage was there all along: book it as found, unpriced, at that moment, and go on.")

    def test_805_a_purchase_in_two_halves(self):
        old, half, sold = ("in", 10, 10000, False), ("in", 45, 450, False), ("out", 10, 5000, True)
        steps = [old, half, half, sold]
        shown, one, both = (one_pool(steps, line) for line in ((0, 1, 2, 3), (0, 2, 3), (0, 3)))
        self.assertEqual([shown, one, both, in_rounds(lambda line: one_pool(steps, line), range(4), [1, 2])], [3910, 3100, -5000, -5000])
        self.has("805", f"The 90 plates were typed as two purchases of 45 for 4.50 cr each. Without one of them ten plates cost 10 × 104.50 ÷ 55 = {(5000 - one) // 100} cr, and 50 − {(5000 - one) // 100} = {up(one // 100)} cr. "
                 f"That is less than {exact(shown)}, so the first round leaves both out, and 50 − 100 = {up(both // 100)} cr. "
                 f"Whoever adds up what each half changes gets {exact(shown)} − 2 × {exact(shown - one)} = +{exact(shown - 2 * (shown - one))} cr, and calls it certain.",
                 "Several open items can do together what none does alone, so (4) goes in rounds, as the second chart and the fifth table show.")
        for step, does in (("Begin twice", "From the books with every open entry in them, one without a time at its first moment, and from the books with none"),
                           ("In each round", "Try every item alone and every two together"),
                           ("At its end", "Turn all that hurt the answer alone, or the two that hurt it most, whichever is worse, and look at every item again"),
                           ("What counts", "Every answer on the way, also those with a single item turned"),
                           ("What nobody adds up", "What each item changes, except for items whose consequences never meet ((8))"),
                           ("The best end", "It is found the same way")):
            self.row("805", step, does)
        self.drawn('T["Try every item alone<br/>and every two together"]', 'U["Turn all that hurt alone,<br/>or the two that<br/>hurt most"]', "W -- yes --> T", "W -- no --> E")

    def test_805_a_search_that_stops_early(self):
        parts, tried, each, brings = 90, 60, 10, 5000
        steps = [("in", 10, 10000, False), *[("in", 1, each, False)] * parts, ("out", 10, brings, True)]
        answer = functools.cache(lambda line: one_pool(steps, line))
        shown, early, true = (answer((0, *range(1 + out, parts + 2))) for out in (0, tried, parts))
        left, held = parts - tried, 10000 + (parts - tried) * each
        self.assertEqual([shown, early, true, in_rounds(answer, range(parts + 2), range(1, parts + 1))], [3910, 2425, -5000, -5000])
        self.has("805", f"The {parts} plates were typed one by one, for {exact(each)} cr each, and the shop shows +{exact(shown)} cr again. "
                 f"A program that turns only {tried} of them keeps {10 + left} plates for 100 + {left} × {exact(each)} = {cr(held)} cr. "
                 f"Ten cost 10 × {cr(held)} ÷ {10 + left} = {exact(brings - early)} cr, and 50 − {exact(brings - early)} = +{exact(early)} cr would look certain. "
                 f"The true end is {up(true // 100)} cr. So it names the {left} entries that it left out. It knows no end for them, and the verdict is unknown.",
                 "A program that cannot try all of this names the entries that it left out, and takes an end for them that holds in any case. If it knows none, that side has no limit ((3)). Where two reports differ for that reason, both show the wider end ([801]).")

    def test_805_whose_plates_were_lost(self):
        units, cost, earned = 30, 300, 200
        own, beside = ("in", "shop", cost), ("in", "mine", cost)
        both, alone = (traced([*bought, ("lost", None, cost)])[3] for bought in ([own, beside], [own]))
        shown, worst = (earned - lost["shop"] for lost in (both, alone))
        self.assertEqual([both["mine"], shown, worst], [cost // 2, 50, -100])
        self.has("805", f"The shop buys {units} plates for {cost} cr and earns {earned} cr with water. A raid takes {units} plates. "
                 f"Somebody types that the mine had bought {units} more for {cost} cr just before, so {2 * units} were there. "
                 f"Then half of the loss is the mine's, {cost} ÷ 2 = {both['mine']} cr, and the shop shows {earned} − {both['shop']} = {up(shown)} cr. "
                 f"Without that purchase all of them were the shop's: {earned} − {alone['shop']} = {up(worst)} cr. The verdict is unknown.")
        self.row("805", "Whose plates were lost", up(shown), up(worst), "unknown", "The shop")

    def test_805_a_typed_sale_in_front_of_a_real_one(self):
        cost, real, back, typed = 80, 200, 250, 250

        def shop(fakes):
            sold = [("watch", typed)] * fakes + [("shop", real)]
            first, *stay = sold
            return back_for(first[1]) + sum(price - cost for owner, price in stay if owner == "shop")

        back_for = lambda price: undone(cost, price, back)["result"]
        self.assertEqual([shop(fakes) for fakes in (0, 1, 2)], [-50, 120, 120])
        self.assertEqual(in_rounds(lambda line: shop(len(line)), (1, 2), [1, 2]), -50)
        self.assertEqual(share(320, [10, 30])[0], cost)
        self.has("805", f"40 crates were there when the books began, and they cost {cost // 10} cr each. Somebody types that the shop sold Kestrel 10 of them for {typed} cr on day 1. "
                 f"On day 3 the shop really sells Kestrel 10 that cost {cost} cr, for {real} cr. On day 5 it buys 10 back for {back} cr. "
                 f"That undoes the oldest sale, the typed one ([317] (6)), and the real one stands: {real} − {cost} = {up(shop(1))} cr. "
                 f"Without the typed sale the real one is undone, and {real} − {back} = {up(shop(0))} cr. The count then misses ten crates, but no purpose had brought them in. The verdict is unknown.")

    def test_805_a_typed_purchase_in_front_of_a_real_sale(self):
        units, cost, typed, real = 10, 100, 10, 90
        shop = lambda *deals: to_and_fro({"aurora": (units, cost)}, [*deals, (2, "out", units, real, "aurora")])["result"]
        shown, without = shop((1, "in", units, typed, "aurora")), shop()
        self.assertEqual((shown, without), (80, -10))
        self.has("805", f"The shop sells Vega {units} plates that cost {cost} cr, for {real} cr. Somebody types that it had bought {units} from Vega the day before, for {typed} cr. "
                 f"Then these go back to Vega ([317] (6)), and {real} − {typed} = {up(shown)} cr. Without the typed purchase the shop sold plates of its own: {real} − {cost} = {up(without)} cr. The verdict is unknown.")
        self.row("805", "A typed purchase in front of a real sale", up(shown), up(without), "unknown", "The shop")

    def test_805_support_that_went_back(self):
        support, earned, used, paid, units = 60, 5, 40, 50, 10
        def shop(*sold):
            left = [units]
            for some in sold:
                left.append(left[-1] - some)
            back = paid * min(units, left[-1]) // units
            return earned + support - min(support, back) - used
        shown, worst = shop(units), shop()
        self.assertEqual([shown, worst], [25, -25])
        self.has("805", f"Vega supports the shop with {support} cr. The shop earns {earned} cr and uses {used} cr. The mine buys {units} water from Vega for {paid} cr and gives them back for nothing. "
                 f"So {paid} cr of the support went back and were a loan ([312] (4)): {earned} + {support} − {paid} − {used} = {up(worst)} cr. "
                 f"Somebody types that the mine had sold {units} water to Vega for {paid} cr before that. Then the gift is the mine's own water, all of the support stands, "
                 f"and the shop shows {earned} + {support} − {used} = {up(shown)} cr. The verdict is unknown.")
        self.row("805", "Support that went back", up(shown), up(worst), "unknown", "The shop")

    def test_805_rounds_find_what_every_combination_finds(self):
        draw, ends, found, added, better = random.Random(805), 0, 0, 0, 0
        for _ in range(500):
            steps = [("in", 60, draw.randint(0, 60_000), False)]
            for _ in range(draw.randint(2, 9)):
                kind = draw.choice(("in", "in", "out"))
                steps.append((kind, draw.randint(1, 40 if kind == "in" else 6), draw.randint(0, draw.choice((4_000, 40_000))), draw.random() < 0.7))
            loose = [at for at in range(1, len(steps)) if draw.random() < 0.6]
            books = tuple(range(len(steps)))
            every = [one_pool(steps, line) for line in every_line(books, loose)]
            for sign, true in ((1, min(every)), (-1, -max(every))):
                answer = functools.cache(lambda line: sign * one_pool(steps, line))
                shown = answer(books)
                total = shown + sum(min(0, answer((*books[:item], *books[item + 1:])) - shown) for item in loose)
                self.assertGreaterEqual(in_rounds(answer, books, loose), true)
                ends, found, added, better = ends + 1, found + (in_rounds(answer, books, loose) == true), added + (total == true), better + (total > true)
        self.assertEqual(found, ends)
        self.assertIn(f"of {ends:,} ends in random weeks it finds {added}, and {better} look better than they are. The rounds find all {found:,}.", RATIONALE.read_text())
        self.assertGreater(2 ** 20, 1_000_000)

    def test_805_up_to_five_open_entries_are_tried_completely(self):
        self.has("805", "So up to five open entries are tried in every combination, where one without a time counts as two. Where more of them meet, the report says how many: the rounds can miss a case there, and whoever finds a worse one has shown that the answer is open.")
        for dated in (1, 4):
            for lost, loose in ((0, 5), (1, 3), (2, 1), (0, 6), (3, 0)):
                books, asked = tuple(range(1 + lost + loose + dated)), set()
                undated, typed = books[1:1 + lost], books[1 + lost:1 + lost + loose]
                in_rounds(lambda line: asked.add(line) or 0, books, typed, undated)
                self.assertEqual(every_line(books, typed, undated) <= asked, 2 * lost + loose <= 5, (dated, lost, loose))

    def test_805_rounds_beyond_five_open_entries(self):
        draw, ends, missed, largest = random.Random(805), 0, {True: 0, False: 0}, {True: 0, False: 0}
        for _ in range(1500):
            lost, loose = draw.choice(((3, 0), (3, 1), (2, 2), (2, 3), (1, 4), (1, 5)))
            rows = [(draw.choice(("in", "out", "out")), draw.randint(1, draw.choice((6, 40))), draw.randint(0, draw.choice((4_000, 40_000))), draw.random() < 0.6) for _ in range(lost + loose + draw.randint(1, 3))]
            steps = [("in", sum(row[1] for row in rows if row[0] == "out") + draw.randint(0, 60), draw.randint(0, 60_000), False), *rows]
            marked = draw.sample(range(1, len(steps)), lost + loose)
            undated, typed = marked[:lost], sorted(marked[lost:])
            books = (0, *undated, *(at for at in range(1, len(steps)) if at not in undated))
            every = [one_pool(steps, line) for line in every_line(books, typed, undated)]
            for sign, true in ((1, min(every)), (-1, -max(every))):
                ends += 1
                answer = functools.cache(lambda line: sign * one_pool(steps, line))
                for together in missed:
                    miss = in_rounds(answer, books, typed, undated, together) - true
                    self.assertGreaterEqual(miss, 0)
                    missed[together], largest[together] = missed[together] + (miss > 0), max(largest[together], miss)
        self.assertIn(f"in random weeks with six or seven of them the rounds find {ends - missed[True]:,} of {ends:,} ends, and the largest miss is {exact(largest[True])} cr", GAPS.read_text())
        self.assertIn(f"of {ends:,} ends in weeks with six or seven open entries it misses {missed[False]}, by up to {exact(largest[False])} cr. With every two it misses {missed[True]}.", RATIONALE.read_text())

    def test_805_rounds_with_counts_beyond_five_open_entries(self):
        draw, ends, misses = random.Random(805), 0, []
        for _ in range(1000):
            lost, loose = draw.choice(((2, 2), (1, 4), (0, 6), (0, 7)))
            rows = [(draw.choice(("in", "out", "out")), draw.randint(1, draw.choice((6, 40))), draw.randint(0, draw.choice((4_000, 40_000))), draw.random() < 0.6) for _ in range(lost + loose + draw.randint(1, 3))]
            steps = [("in", sum(row[1] for row in rows if row[0] == "out") + draw.randint(0, 60), draw.randint(0, 60_000), False), *rows]
            look = draw.randint(1, len(rows))
            steps, seen, units, purse = [*steps[:look], None, *steps[look:], None], {}, 0, 0
            for at, step in enumerate(steps):
                if step is None:
                    seen[at] = units, purse = max(units - draw.choice((0, 0, draw.randint(0, 9))), 0), purse - draw.choice((0, 0, draw.randint(0, 3_000)))
                else:
                    units, purse = units + step[1] * (1 if step[0] == "in" else -1), purse + step[2] * (1 if step[0] == "out" else -1)
            marked = draw.sample([at for at in range(1, len(steps)) if at not in seen], lost + loose)
            undated, typed = marked[:lost], sorted(marked[lost:])
            books = (0, *undated, *(at for at in range(1, len(steps)) if at not in undated))
            every = [counted_pool(steps, line, seen) for line in every_line(books, typed, undated)]
            for end, sign in ((0, 1), (1, -1)):
                answer = functools.cache(lambda line: sign * counted_pool(steps, line, seen)[end])
                miss = in_rounds(answer, books, typed, undated) - min(sign * case[end] for case in every)
                self.assertGreaterEqual(miss, 0)
                ends, misses = ends + 1, [*misses, miss]
        missed = sum(miss > 0 for miss in misses)
        self.assertIn(f"With counts that stand in every case they find {ends - missed:,} of {ends:,}, and the largest miss is {exact(max(misses))} cr", GAPS.read_text())
        self.assertIn(f"of {ends:,} ends in weeks with counts and six or seven open entries the rounds miss {missed}, one by {exact(max(misses))} cr", RATIONALE.read_text())

    def test_805_two_without_a_time(self):
        made, shelf, taken, bought, paid, brings = 10, 90, 80, 10, 110, 40
        steps = [("in", shelf, shelf * 100, False), ("in", bought, paid * 100, False), ("out", bought, brings * 100, True), ("out", taken, 0, False)]
        answer = lambda line: made * 100 + one_pool(steps, line)
        every = {line: answer(line) for line in every_line(range(4), [], [1, 2])}
        after = (0, 3, 1, 2)
        self.assertEqual([min(every, key=every.get), every[after], answer((0, 3)), answer((0, 1, 2, 3))], [after, -1000, 1000, 3000])
        self.assertEqual(min(amount for line, amount in every.items() if line != after), made * 100)
        self.assertEqual([in_rounds(answer, range(4), [], [1, 2], together) for together in (True, False)], [-1000, 1000])
        self.assertEqual([max(map(answer, ways(after, item, [1, 2]))) for item in (1, 2)], [4000, 4000])
        both, units = shelf - taken + paid, shelf - taken + bought
        self.has("805", f"The shop made {made} cr with crates. On its shelf lie {shelf} water that cost {shelf} cr, and on day 2 the mine takes {taken} of them. "
                 f"Two receipts have no time: the shop bought {bought} water for {paid} cr, and it sold {bought} for {brings} cr. "
                 f"If both are later than that, {units} water stand at {shelf - taken} + {paid} = {both} cr. The {bought} that it sold cost {bought} × {both} ÷ {units} = {bought * both // units} cr, "
                 f"and {made} + {brings} − {bought * both // units} = {up(every[after] // 100)} cr. Every other case gives {up(made)} cr or more. So whoever moves one entry at a time calls the shop sure to pay. The verdict is unknown.")
        self.row("805", "Two without a time", up(made), up(every[after] // 100), "unknown", "The shop")

    def test_805_seven_days_between_two_deals(self):
        units, cost, paid, brings, seen, sold, limit = 10, 100, 210, 200, 11, 12, 7
        shop = lambda *bought: to_and_fro({"aurora": (units, cost)}, [*bought, (sold, "out", units, brings, "aurora")])["result"]
        dated = [shop((day, "in", units, paid, "aurora")) for day in range(1, seen + 1)]
        self.assertEqual((shop(), dated), (100, [45] * (sold - limit - 1) + [-10] * (seen - sold + limit + 1)))
        self.has("805", f"A report covers two weeks. The shop holds {units} plates that cost {cost} cr, and on day {sold} it sells ten to Vega for {brings} cr: {brings} − {cost} = {up(shop())} cr. "
                 f"A receipt seen on day {seen} says that it had bought ten from Vega for {paid} cr, but not when. If that was before day {sold} − {limit} = {sold - limit}, ten plates cost {units} × {cost + paid} ÷ {2 * units} = {brings - dated[0]} cr, "
                 f"and {brings} − {brings - dated[0]} = {up(dated[0])} cr. If it was later, the plates went back to Vega ([317] (6)), and {brings} − {paid} = {up(dated[-1])} cr. Whoever tries only the start calls the shop sure to pay. The verdict is unknown.")
        self.row("805", "Seven days between two deals", up(shop()), up(dated[-1]), "unknown", "The shop")
        draw = random.Random(805)
        for _ in range(200):
            deals = [(2 * day, draw.choice(("in", "out")), draw.randint(1, 9), draw.randint(1, 90), "aurora") for day in sorted(draw.sample(range(1, 30), draw.randint(1, 5)))]
            way, amount, price = draw.choice(("in", "out")), draw.randint(1, 9), draw.randint(1, 90)
            told = lambda moment: to_and_fro({"aurora": (60, draw_cost)}, [*deals, (moment, way, amount, price, "aurora")], limit=2 * limit)["result"]
            draw_cost = draw.randint(0, 600)
            edges = sorted({0, 62, *(moment for day, *_ in deals for moment in (day - 2 * limit, day, day + 2 * limit) if 0 < moment < 62)})
            self.assertEqual({told(moment) for moment in range(1, 62, 2)}, {told((low + high) / 2) for low, high in zip(edges, edges[1:])})

    def test_805_an_entry_without_a_time(self):
        def costs(steps):
            units, held, out = 0, 0, []
            for kind, amount, paid in steps:
                if kind == "out" and amount > units:
                    return None
                out.append(paid if kind == "in" else round_alone(held * amount, units))
                units, held = (units + amount, held + paid) if kind == "in" else (units - amount, held - out[-1])
            return out

        def moments(steps, loose, of=None):
            tried = [costs([*steps[:at], loose, *steps[at:]]) for at in range(len(steps) + 1)]
            return [found[at if of is None else of + (of >= at)] for at, found in enumerate(tried) if found]

        made, brings, water = 10, 60, [("in", 10, 8000), ("in", 20, 4000)]
        early, late = moments(water, ("out", 9, 0))
        ends = [made * 100 + brings * 100 - cost for cost in (early, late)]
        self.assertEqual([early, late, *ends], [7200, 3600, -200, 3400])
        self.assertEqual(moments([("out", 9, 0)], ("in", 10, 8000), of=0), [7200])
        for moment, which in (("None", "It is left out, because it belongs to another period"),
                              ("The first one", "The start of what is judged. For an order that is its beginning, not that of the period ([607] (8)), but never before the books began ([202])"),
                              ("One between each two changes", "A change is an entry in its pools or with its party, the beginning or the end of a limit in days ([318]), another price ([403]) or another kind of party ([101])"),
                              ("The last one", "When it was seen"),
                              ("Not when the books would run short ([203] (7))", "Goods cannot leave before they came. Such a moment counts only if the books would run short at every one"),
                              ("Of two with the same answer", "The earlier")):
            self.row("805", moment, which)
        self.has("805", "An entry without a time belongs to another period, or it happened at some moment between the start of what is judged and the moment when it was seen. "
                 "The worst and the best answer of all these cases are its two ends. The answer changes only where something else does, so the fourth table names the few moments to try.",
                 f"The shop made {made} cr with crates and holds 10 water that cost 80 cr. On day 2 it buys 20 more for 40 cr. A receipt says that 9 water brought {brings} cr, but not when. "
                 f"On day 1 they cost 9 × 80 ÷ 10 = {early // 100} cr, and {made} + {brings} − {early // 100} = {up(ends[0] // 100)} cr. "
                 f"Since day 2 they cost 9 × 120 ÷ 30 = {late // 100} cr, and {made} + {brings} − {late // 100} = {up(ends[1] // 100)} cr. "
                 f"The receipt is in no total. So the shop shows {up(made)} cr, and its verdict is unknown.")
        self.row("805", "Entry without time", "The worst of all cases in (10)", "The best of them")
        plates = [("in", 10, 1000), ("out", 9, 0), ("out", 1, 0)]
        last = moments(plates, ("in", 10, 10000), of=2)
        self.assertEqual((last, costs(plates)[2]), ([550, 550, 918, 100], 100))

    def test_805_back_on_the_eighth_day(self):
        cost, sold, back, ask = 80, 500, 500, 90
        self.assertEqual(for_use(ask, related=back)[0], ask)
        self.has("805", f"A friend buys a hauler that cost {cost} cr for {sold} cr, and sells it back for {back} cr after the limit of [317] (6). The gain of {sold} − {cost} = {sold - cost} cr is a deal with a friend. "
                 f"Vega asks {ask} cr for such a ship. At worst the assets are {back} − {ask} = {back - ask} cr lower.")

    def test_805_things_for_use(self):
        self.row("805", "Thing still held for use above the independent price ([403]). Credits that an independent party took for it are not in doubt",
                 "It is worth that price. Without one, the part of its cost that a related party took, at whatever step, is worth nothing, and so is what anybody brought in. The rest keeps its cost, printed as \"price not tested\". "
                 "What the group gave above that was a cost of the period in which the thing came in", "It is worth its cost")
        dear, ask = 500, 90
        by_source = {source: [for_use(price, **{source: dear}) for price in (ask, None)] for source in ("independent", "unknown", "related", "own", "brought", "opening")}
        self.assertEqual(by_source, {"independent": [(500, 0), (500, 0)], "unknown": [(90, 410), (500, 0)], "related": [(90, 410), (0, 500)], "own": [(90, 410), (500, 0)],
                                     "brought": [(90, 0), (0, 0)], "opening": [(90, 0), (500, 0)]})
        self.assertEqual([for_use(price, independent=80, related=400) for price in (80, 60, 700, None)], [(80, 400), (80, 400), (480, 0), (80, 400)])
        draw = random.Random(805)
        for _ in range(2000):
            paid = {source: draw.choice([0, draw.randint(1, 999)]) for source in by_source}
            price = draw.choice([None, draw.randint(1, 2999)])
            worth, lost = for_use(price, **paid)
            self.assertTrue(paid["independent"] <= worth <= sum(paid.values()))
            self.assertTrue(0 <= lost <= sum(paid.values()) - worth)

    def test_805_a_ship_from_a_stranger(self):
        paid, ask = 500, 90
        worth, lost = for_use(ask, unknown=paid)
        self.assertEqual(for_use(None, unknown=paid), (paid, 0))
        self.assertEqual([for_use(price, brought=paid) for price in (ask, None)], [(ask, 0), (0, 0)])
        self.has("805", f"An unknown seller takes {paid} cr for a hauler, and Vega offers one for {ask} cr. At worst it is worth those {worth} cr, and the assets and the result of the period are {paid} − {ask} = {lost} cr lower. "
                 f"Without Vega's offer the hauler keeps its cost, at worst too. A hauler that a friend brings in at {paid} cr is worth {ask} cr at worst as well, and nothing without the offer. "
                 "The result stays, because the group gave nothing for it.")

    def test_805_a_friends_help(self):
        ore, help_, plates, ask = 20, 500, 10, 8
        cost = ore + help_
        worth, lost = for_use(plates * ask, own=ore, related=help_)
        self.assertEqual(worth, plates * ask)
        self.has("805", f"Lantern makes {plates} plates for its own use from ore for {ore} cr, and pays a friend {help_} cr for help with it. The plates stand at {ore} + {help_} = {cost} cr, and Vega asks {ask} cr each. "
                 f"At worst they are worth {plates} × {ask} = {worth} cr, and the assets and the result are {cost} − {worth} = {lost} cr lower.")

    def test_805_a_swap_in_between(self):
        crates, dear, ask = 10, 500, 90
        self.assertEqual([for_use(ask, **{source: dear})[0] for source in ("own", "opening")], [ask, ask])
        self.has("805", f"A friend sells Lantern {crates} crates for {dear} cr. Lantern swaps them with Vega for a hauler, so the hauler stands at {dear} cr. Others offer such ships for {ask} cr. "
                 f"Vega took no credits for it. At worst it is worth {ask} cr, and the assets are {dear} − {ask} = {dear - ask} cr lower. So are they if the hauler stands at {dear} cr in the opening of the books.")

    def test_805_a_pilot_for_one_night(self):
        held, owed, brought = 100, 300, 500
        self.has("805", f"Lantern has {held} cr and owes {owed} cr. On day 7 `pilot-7` joins with {brought} cr, and the assets are {held} + {brought} = {held + brought} cr. "
                 f"At worst the pilot leaves after the report and takes the money along. Then {held} − {owed} = {up(held - owed)} cr. The same goes for {brought} cr that a friend pays as insurance.".replace("`", ""))

    def test_805_an_opening_that_nobody_can_show(self):
        cash, ship, loan = 100, 500, 300
        worst = lambda counted: (cash if counted else 0) - loan
        self.assertEqual([worst(True), worst(False)], [-200, -300])
        self.row("805", "Entry, correction ([204]) or result without a record, or that somebody only asserts",
                 "It did not happen, and the counts stand ((14)). Of an opening, every debt was there, and of the assets only the money that was counted since", "It happened")
        self.has("805", f"The first entry of the books names {cash} cr, a hauler of {ship} cr and a loan of {loan} cr. No record stands behind it, and later somebody counts the {cash} cr. "
                 f"The books show {cash} + {ship} − {loan} = {cash + ship - loan} cr. At worst there was no hauler, and the loan is real: {cash} − {loan} = {up(worst(True))} cr.")

    def test_805_sold_on_the_last_day(self):
        cost, price = 80, 500
        self.has("805", f"On day 7 a friend buys a hauler that cost {cost} cr for {price} cr and promises to pay. The books show a gain of {price} − {cost} = {price - cost} cr and a claim of {price} cr. "
                 f"At worst nobody pays: the gain becomes {price - cost} − {price} = {up(-cost)} cr, and the assets are {price} cr lower.")

    def test_805_a_dear_ship_for_one_night(self):
        held, owed, paid, bid = 100, 300, 500, 90
        above, net = paid - bid, held + paid - owed
        self.assertLess(net - above, 0)
        self.has("805", f"Lantern has {held} cr and owes {owed} cr. On day 7 a friend pays {paid} cr in cash for a hauler that Vega would have bought for {bid} cr. "
                 f"The assets are {held} + {paid} = {held + paid} cr, and {held + paid} − {owed} = {up(net)} cr. "
                 f"At worst {paid} − {bid} = {above} cr go back, and {net} − {above} = {up(net - above)} cr. "
                 "A promise on day 7 that is paid on day 8, before the cutoff, changes nothing in that.")

    def test_805_a_cheap_ship_for_one_day(self):
        held, owed, asked, brings, fair = 100, 300, 10, 480, 500
        assets, rest = held - asked + brings, fair - asked
        self.assertLess(assets - owed - rest, 0)
        self.has("805", f"Lantern has {held} cr and owes {owed} cr. On day 7 a friend sells it a hauler for {asked} cr, and Vega buys that hauler for {brings} cr. Others ask {fair} cr for such ships. "
                 f"The assets are {held} − {asked} + {brings} = {assets} cr, and {assets} − {owed} = {up(assets - owed)} cr. "
                 f"At worst the friend still wants the rest of the price, {fair} − {asked} = {rest} cr, and {assets - owed} − {rest} = {up(assets - owed - rest)} cr.")
        self.has("805", "A thing can be lost only once: together its open items take at most its carrying amount. What the group may owe for it comes on top.")

    def test_805_nobody_bids(self):
        held, plates, owed = 100, 100, 150
        best, worst = held + plates - owed, held - owed
        self.assertLess(worst, 0)
        self.row("805", "Stock, a ship for sale or a job whose price nobody tested ([306])", "Nobody buys it, so it is worth nothing. The result stays", "It is worth its cost")
        self.has("805", "What nobody tested does not count here: its cost is certain, and only its worth is open.")
        self.has("805", f"Lantern has {held} cr and 10 plates that cost {plates} cr, and owes {owed} cr. The assets are worth {held} + {plates} − {owed} = {up(best)} cr more than the debts. "
                 f"Nobody bids for plates. At worst that stays so, {held} − {owed} = {up(worst)} cr, and the answer is open.")

    def test_805_always_a_little_late(self):
        shown, late = 20, [-25, -30, -28]
        def ends(shown, late):
            *before, last = late
            again = last if repeats([abs(amount) for amount in [0, 0, 0, *before][-3:]], abs(last)) else 0
            return shown + min(again, 0), shown + max(again, 0)
        self.assertEqual([ends(shown, late), ends(shown, [0, 0, -28]), ends(shown, [25, 30, 28]), ends(shown, [-0.01, -0.01, -28])], [(-8, 20), (20, 20), (20, 48), (20, 20)])
        self.has("805", f"This week shows {shown} cr. After its cutoff the last week was corrected by {up(late[2])} cr, and the two weeks before it by {up(late[1])} cr and {up(late[0])} cr. So corrections repeat. "
                 f"At worst this week will be corrected like the last one, {shown} − {-late[2]} = {up(shown + late[2])} cr, and the answer is open.")

    def test_805_a_sure_loss(self):
        price, dear, cheap = 20, 50, 5
        self.assertTrue(price - dear < 0 < price - cheap)
        self.has("805", f"A shop sells crates for {price} cr. Nobody knows what they cost, and no ask is known. "
                 f"With {dear} cr of upkeep the best it can have made is {price} − {dear} = {up(price - dear)} cr, so \"no\" is certain. "
                 f"With {cheap} cr of upkeep it is {price} − {cheap} = +{price - cheap} cr at best, and the answer is open.")

    def test_806_lowest_cash(self):
        cash = {0: 100, 5: 4, 7: 152}
        low = min(cash, key=cash.get)
        self.row("806", "Opening", cash[0])
        self.row("806", f"Lowest, on day {low}", cash[low])
        self.row("806", "Closing", cash[7])
        self.has("806", f"A reader who sees only {cash[0]} and {cash[7]} misses that the station nearly ran dry.")

    def test_806_a_report_for_each_day(self):
        lost, today, now = {3: 40, 17: 35}, 21, 55
        def before(length):
            return [sum(amount for day, amount in lost.items() if today - back * length < day <= today - (back - 1) * length) for back in (3, 2, 1)]
        weeks = before(max(1, 7))
        self.assertEqual([weeks, before(1)], [[40, 0, 35], [0, 0, 0]])
        self.assertEqual([repeats(weeks, now), repeats(before(1), now)], [True, False])
        self.has("806", f"Lantern lost ships of {weeks[0]}, {weeks[1]} and {weeks[2]} cr in the last three weeks, and one of {now} cr today. Nothing was lost in the last three days, "
                 f"so day by day every loss would be called one-time. Week by week {weeks[0]} and {weeks[2]} cr are above {now} ÷ 10 = {exact(now * 10)} cr, and the loss repeats.")

    def test_806_undone_on_the_next_day(self):
        cost, price, again, sold, back = 80, 100, 101, 7, 8
        self.assertLessEqual(back - sold, 7)
        self.has("806", f"On day {sold} Lantern sells Vega 10 plates that cost {cost} cr for {price} cr. On day {back}, before the cutoff, it takes them back for {again} cr.",
                 f"The plates stand there at {cost} cr, and {price} cr are owed to Vega. The other {again} − {price} = {again - price} cr is a cost of day {back}.",
                 "is taken out of the period if it was undone before the knowledge cutoff ([317] (6))")

    def test_806_seen_and_not_said(self):
        end, seen, cutoff, booked, lost = 7, 8, 9, 10, 40
        self.assertTrue(end < seen <= cutoff < booked)
        self.has("806", f"The report for days 1 to {end} let evidence in until day {cutoff}. A loss of {lost} cr was seen on day {seen} and booked on day {booked}. "
                 f"The next report prints it as a correction that had been seen {cutoff} − {seen} = {cutoff - seen} day before the cutoff.")

    def test_806_paid_after_the_end(self):
        since, end, paid_on, cutoff, limit, owed, paid = 1, 14, 15, 16, 7, 200, 150
        self.assertTrue(end - since > limit and end < paid_on <= cutoff)
        self.has("806", f"Vega has owed {owed} cr since day {since}. The period ends on day {end}, and evidence is let in until day {cutoff}. "
                 f"At the end the claim is {end} − {since} = {end - since} days old, past the limit of {limit}. On day {paid_on} Vega pays {paid} cr. "
                 f"The report shows {owed} cr owed and doubts {owed} − {paid} = {owed - paid} cr.")

    def test_902_own_shares_are_no_asset(self):
        each = 500
        right, distributed = shares_of_a_holder(each, each)
        self.assertEqual((right, each - distributed), (0, 0))
        self.row("902", f"It and Vega buy shares of each other for {each} cr. New net assets", each, f"{each} − {distributed} = {each - distributed}")
        draw = random.Random(902)
        for _ in range(1000):
            paid, paid_in = draw.randrange(1000), draw.randrange(1000)
            right, distributed = shares_of_a_holder(paid, paid_in)
            self.assertEqual(paid_in - paid + right, paid_in - distributed)
            self.assertTrue(right == 0 or distributed == paid_in)

    def test_902_shares_count_when_paid(self):
        signed, paid, price = 100, 20, 5
        self.row("902", f"Vega signs for {signed} shares at {price} cr and has paid for {paid}. Capital", f"{signed} × {price} = {signed * price}", f"{paid} × {price} = {paid * price}")
        self.has("902", "Shares count when they are paid for. A promise to pay for them is only a note ([316]).")
        shares, each = 100, 5
        self.row("902", f"Holders may hand {shares} shares back for {each} cr each whenever they like. Net assets from them", f"{shares} × {each} = {shares * each}", f"{shares * each} − {shares * each} = 0")
        self.has("902", "What has to be paid back even after a loss is a debt, whatever it is called.")

    def test_902_paid_with_the_money_of_holders(self):
        earned, distributed = 12, 40
        self.row("902", f"It has earned {earned} cr since it began and paid out {distributed} cr. Out of what holders paid in", "not shown",
                 f"{distributed} − {earned} = {paid_from_capital(earned, distributed)}")
        self.assertEqual([paid_from_capital(40, 12), paid_from_capital(-5, 12), paid_from_capital(12, 12)], [0, 12, 0])

    def test_801_a_rule_left_out(self):
        sales, unnamed = 60, 20
        self.has("801", f"A report shows {sales} cr of sales and no row for friends.", f"Sales without a name: {unnamed} cr.",
                 f"Then a reader knows that {sales} − {unnamed} = {sales - unnamed} cr had a known buyer.",
                 "A departure that nobody names means that the report does not follow the standard.")
        self.has("600", "rule version, profile and departures ([801])")

    def test_801_found_at_the_close(self):
        profit, found = 20, 12
        interest, berth = built_up(10, 4, 10), built_up(60, 10, 30)
        self.assertEqual([interest, berth], [4, 20])
        self.has("801", f"The books show a profit of {profit} cr. Four days of a loan have cost {interest} cr of interest ([310]), and ten days of a berth have earned {berth} cr ([302]). Nobody booked either. "
                 f"Until then the profit is {profit} − {interest} = {profit - interest} cr at worst and {profit} + {berth} = {profit + berth} cr at best. "
                 f"Booked with the time of the end, it is {profit} − {interest} + {berth} = {profit - interest + berth} cr.")
        self.row("805", "What nobody booked: what the close finds by itself ([801] (7)), such as a write-down, or interest, rent or a berth that has built up with time. "
                 "A record of the game that stands in no entry, or a result that the server calls uncertain ([201])", "It is booked in full, if that makes the answer worse", "It is booked in full, if that makes the answer better")
        self.has("801", f"The books show a profit of {profit} cr. The close finds plates that would bring {found} cr less than they cost. Until that write-down is booked, "
                 f"the profit is {profit} cr at best and {profit} − {found} = {profit - found} cr at worst. Booked with the time of the end, it is {profit - found} cr.")
        self.row("306", "Covered by bids", 6, 48, 48 - found)

    def test_904_forgotten_debt(self):
        shows, principal, interest = 1200, 2000, 150
        self.has("904", f"a schedule that forgets {cr(principal)} cr of overdue principal and {exact(interest)} cr of interest shows a surplus of {cr(shows)} cr. "
                 f"With them it is {cr(shows)} − {cr(principal)} − {exact(interest)} = {cr(shows - principal - interest)} cr.")

    def test_1001_an_easy_goal(self):
        before, goal, moved = 20, 5, 6
        self.assertTrue(goal <= moved < before)
        self.has("1001", f"borealis-run moved {before} crates last week. This week its goal is {goal}. It moves {moved} and serves. "
                 f"Beside the goal the report prints the {before}, and that the goal was lowered by {before} − {goal} = {before - goal}.")

    def test_1003_the_officer_is_paid(self):
        paid, worked = 12, 6
        self.has("1003", f"pilot-2 answers for an order and pays pilot-2 {paid} cr for {worked} hours of it. The report prints the {paid} cr, "
                 f"{paid} ÷ {worked} = {paid // worked} cr for each hour, and that payer and payee are one.")

    def test_1003_authority(self):
        authority, open_, charged, paid = 100, 30, 45, 40
        self.has("1003", f"Authority {authority} cr, committed {open_} cr, charged {charged} cr. Remaining: {authority} − {open_} − {charged} = {authority - open_ - charged} cr. "
                 f"Paid {paid} cr of what was charged, so {charged} − {paid} = {charged - paid} cr are owed.")
        self.drawn(f'["Authority<br/>{authority}"]', f'["Committed<br/>{open_}"]', f'["Charged<br/>{charged}"]', f'["Paid<br/>{paid}"]', f'["Remaining<br/>{authority - open_ - charged}"]')

    def test_1008_the_worked_close(self):
        worked = (ROOT / "docs/faction.md").read_text()
        haul, build = 3067, 20139
        spent = haul + build
        self.assertIn(f"**{exact(spent)}**", worked)
        self.assertRegex(worked, rf"\| Haul \|.*\| {exact(haul)} \|")
        self.assertRegex(worked, rf"\| Build \|.*\| {exact(build)} \|")
        self.drawn(f'["Order: haul<br/>{exact(haul)}"]', f'["Order: build<br/>{exact(build)}"]', f'["Project<br/>{exact(spent)}"]', f'["Initiative<br/>{exact(spent)}"]')
        self.has("1008", f"The orders spent {exact(haul)} + {exact(build)} = {exact(spent)} cr", f"would report 3 × {exact(spent)} = {exact(3 * spent)} cr.")

    def test_1009_members(self):
        self.row("1009", "pilot-1", 40, 10, f"40 − 10 = {up(40 - 10).lstrip('+')}", 12, 40, "Ship, 80 cr")
        self.row("1009", "pilot-2", 0, 25, f"0 − 25 = {up(0 - 25)}", 0, 6, "Nothing")
        self.has("1009", "The policy lists these places below the pilot. If it lists none, what the pilot holds is unknown and not zero.")

    def test_1100_one_claim_through_the_section(self):
        before, inside, last, after = 40, 46, 88, 95
        least, greatest = last - inside, after - before
        self.has("1105", f"1. At least: last inside less first inside, {last} − {inside} = {least}.",
                 f"2. At most: first after the end less last before the start, {after} − {before} = {greatest}.")
        self.drawn(f"the start: {before}", f"the start: {inside}", f"the end: {last}", f"the end: {after}")
        [(head, rows)] = tables(self.rules["1103"])
        self.assertEqual(head[3], f"The files allow {least} to {greatest}")
        meets = {"equal to c": lambda x, c: x == c, "at least c": lambda x, c: x >= c, "at most c": lambda x, c: x <= c}
        spoken = [("equal to c", 50, 60), ("at least c", 40, 50), ("at most c", 60, 40)]
        for (sense, *claims), row in zip(spoken, rows):
            words = []
            for claim in claims:
                found = {meets[sense](x, claim) for x in range(least, greatest + 1)}
                words.append(f"{claim} is {'bounded' if len(found) == 2 else 'verified' if found == {True} else 'contradicted'}")
            self.assertEqual((row[0], row[3]), (sense, ", ".join(words)))
        self.has("1110", f'"The claim of 60 is contradicted: the files allow {least} to {greatest}"')

    def test_1101_the_bridge_to_a_counter(self):
        sales, elsewhere, inside, undone, private = 90, 30, 12, 20, 8
        for row in (("From the line to a counter: what pilots sold on exchanges by their own orders", "cr"), ("Sales in the report", sales),
                    ("Of these by orders of the faction, or not on an exchange. The counter leaves them out", up(-elsewhere)),
                    ("On an exchange from one member to another. The report cancels them ([317])", inside),
                    ("On an exchange and matched with a purchase. The report takes them out ([317] (6))", undone),
                    ("On an exchange by the same pilots for themselves. The report leaves them out ([101] (13))", private),
                    (f"The counters must rise by {sales} − {elsewhere} + {inside} + {undone} + {private}", sales - elsewhere + inside + undone + private)):
            self.row("1101", *row)
        self.has("1101", f"Compared with {sales}, this honest report would look false.")

    def test_1101_the_bridge_leads_to_the_counter_in_random_weeks(self):
        pick, fooled = random.Random(1101), 0
        for _ in range(2000):
            line = counter = elsewhere = inside = undone = private = 0
            for _ in range(pick.randrange(12)):
                amount, counted = pick.randrange(1, 100), pick.random() < 0.7
                deal = pick.choice(("outside", "member", "bought back", "own account"))
                counter += amount * counted
                line += amount * (deal == "outside")
                elsewhere += amount * (deal == "outside" and not counted)
                inside += amount * (deal == "member" and counted)
                undone += amount * (deal == "bought back" and counted)
                private += amount * (deal == "own account" and counted)
            self.assertEqual(line - elsewhere + inside + undone + private, counter)
            fooled += line != counter
        self.assertGreater(fooled, 1000)

    def test_306_dear_and_cheap(self):
        def loss(pools, price, depth):
            out = 0
            for units, cost in sorted(pools, key=lambda pool: Fraction(-pool[1], pool[0])):
                took = min(units, depth)
                depth -= took
                out += max(cost * took // units - took * price, 0)
            return out
        apart, mixed = [(90, 10000), (10, 10000)], [(100, 20000)]
        self.assertEqual([loss(pools, 600, 10) for pools in (apart, mixed)], [4000, 0])
        self.has("306", "The ore at Aurora is dearer and comes first: 100 − 10 × 6 = 40 cr are written off.", "10 ore would cost 10 × 200 ÷ 100 = 20 cr, and the loss would not show.")

    def test_1032_the_name_decides(self):
        self.has("103.2", "Where a rule takes things one after the other and two of them stand equal, the name decides, letter by letter.")

        def loss(pools, bids):
            left, out = [list(bid) for bid in bids], 0
            for _, units, cost in pools:
                brings, covered = 0, 0
                for bid in left:
                    took = min(bid[2], units - covered)
                    bid[2], covered, brings = bid[2] - took, covered + took, brings + took * bid[1]
                out += max(cost * covered // units - brings, 0)
            return out
        named = lambda pools, bids: loss(sorted(pools, key=lambda p: (Fraction(-p[2], p[1]), p[0])), sorted(bids, key=lambda b: (-b[1], b[0])))
        pools, bids = [("aurora", 10, 60), ("borealis", 5, 30)], [("quarry", 8, 5), ("foundry", 5, 10)]
        self.assertEqual([loss(order, bids) for order in itertools.permutations(pools)], [5, 10])
        self.assertEqual({named(pile, offers) for pile in itertools.permutations(pools) for offers in itertools.permutations(bids)}, {5})

    def test_306_a_bid_elsewhere(self):
        bids, fee, way, cost = 10 * 900, 5, 950, 8000
        lost = [max(cost - (bids - bids * fee // 100 - less), 0) for less in (way, 0)]
        self.assertEqual(lost, [400, 0])
        self.has("306", "The plates would bring 90 − 4.50 − 9.50 = 76 cr, so 80 − 76 = 4 cr are written off.", 'they bring "at most" 90 − 4.50 = 85.50 cr, and nothing is written off.')

    def test_403_the_nearest_price(self):
        for case, which in (("To book an event ([403.1])", "The newest one seen up to its time. Nothing seen later changes it"),
                            ("To test a deal", "The one nearest to the deal, before or after"),
                            ("To test what is still held for sale", "The one nearest to the end of the period"),
                            ("To test a thing for use", "The one nearest to its arrival, and the one at the end only if there was none"),
                            ("Two are equally near", "The earlier"), ("It is further away than [206] allows", "None")):
            self.row("403", case, which)
        booked = lambda seen, at: max((time for time in seen if at - 24 <= time <= at), default=None)
        tested = lambda seen, at: min((time for time in seen if abs(time - at) <= 24), key=lambda time: (abs(time - at), time), default=None)
        pick = random.Random(403)
        for _ in range(500):
            seen, at = pick.sample(range(200), 5), 100
            later = seen + [pick.randrange(at + 1, 200)]
            self.assertEqual(booked(seen, at), booked(later, at))
            self.assertEqual(tested(seen, at), tested(sorted(seen), at))
        self.assertEqual([tested([90, 110], at), tested([90, 109], at), tested([75, 125], at)], [90, 109, None])
        in_use = lambda seen, came, end: next((time for time in (tested(seen, came), tested(seen, end)) if time is not None), None)
        self.assertEqual([in_use(seen, 24, 168) for seen in ([30, 160], [160], [80], [30])], [30, 160, None, 30])

    def test_403_one_offer_for_two_deals(self):
        units, first, second, ask = 10, 50, 60, 7
        depths = [(ask, units)]
        tested = []
        for paid in (first, second):
            wanted, fair = units, 0
            for price, depth in list(depths):
                taken = min(wanted, depth)
                depths[depths.index((price, depth))] = (price, depth - taken)
                wanted, fair = wanted - taken, fair + taken * price
            tested.append(None if wanted else fair - paid)
        self.assertEqual(tested, [units * ask - first, None])
        self.has("403", "The best price comes first, each for as many units as its depth. An offer serves each of its units once ([401]), the earlier deal first.",
                 f"A friend sells Lantern {units} plates for {first} cr, and some hours later {units} more for {second} cr. Vega asks {ask} cr each for {units} plates. "
                 f"The first ten were {units} × {ask} − {first} = {units * ask - first} cr too cheap. For the second ten nobody else had any, so what the friend gave with them is unknown.")
        self.has("401", "Across all sites, the quantity assigned to one bid cannot exceed its depth. The same holds for each ask, pilot, ship, production slot and unit of stock.")

    def test_403_two_places(self):
        units, paid, here, far = 10, 10, 6, 2
        self.assertEqual([units * price - paid for price in (here, far)], [50, 10])
        self.has("403", f"A friend sells Lantern {units} water at Aurora for {paid} cr. Vega asks {here} cr there, and somebody asks {far} cr at the far Quarry. "
                 f"The friend gave {units} × {here} − {paid} = {units * here - paid} cr. Beside the price of the Quarry it would look like {units} × {far} − {paid} = {units * far - paid} cr, "
                 "but somebody would have to fetch that water.")
        covered = min(4, units)
        self.has("403", f"If Vega had only {covered}, the other {units - covered} would take the far price: {covered} × {here} + {units - covered} × {far} − {paid} = "
                 f'{covered * here + (units - covered) * far - paid} cr, and the report says "at least".')

    def test_404_two_prices(self):
        cost, renewed, between = 960, 1200, 1100
        fee = lambda price: (2 * price * 4 + 100) // 200
        least = lambda target: next(price for price in range(10_000) if price - fee(price) >= target)
        head = f"Water: cost {exact(cost)} cr, a new one {cr(renewed)} cr, fee 4 %"
        self.row("404", head, "Price", "Left after the fee", "Profit", "Against a new one")
        for name, price in (("Returns its cost", least(cost)), ("Between the two", between), ("Pays for a new one", least(renewed))):
            rest = price - fee(price)
            signed = lambda amount: "0" if amount == 0 else ("+" if amount > 0 else "−") + exact(abs(amount))
            short = lambda amount: cr(amount) if amount % 100 == 0 else exact(amount)
            self.row("404", name, short(price), f"{short(price)} − {exact(fee(price))} = {short(rest)}",
                     f"{short(rest)} − {exact(cost)} = {signed(rest - cost)}", f"{short(rest)} − {cr(renewed)} = {signed(rest - renewed)}")
        rows = {re.sub(r"[\[\]]", "", r[0]): r[4] for _, rows in tables(self.rules["Annex C"]) for r in rows if len(r) == 5}
        self.assertIn(f"A sale at {cr(between)} cr shows {exact(between - fee(between) - cost)} cr of profit and cannot pay for the next unit at {cr(renewed)} cr", rows["404"])

    def test_306_a_job_at_the_close(self):
        plates, spent, still, bids = 10, 70, 5, 60
        self.has("306", f"A job for {plates} plates has cost {spent} cr and still needs {still} cr. The bids would bring {bids} cr. "
                 f"That leaves {bids} − {still} = {bids - still} cr, and {spent} − {bids - still} = {spent - (bids - still)} cr are written off now")
        few, part = 6, 36
        leaves, cost = part - still * few // plates, spent * few // plates
        self.has("306", f"If the bids took only {few} plates for {part} cr, those would leave {part} − {still} × {few} ÷ {plates} = {leaves} cr of the {spent} × {few} ÷ {plates} = {cost} cr they cost, "
                 f"and {cost} − {leaves} = {cost - leaves} cr are written off. The other {spent} − {cost} = {spent - cost} cr are printed as \"price not tested\".")
        self.has("306", "9. A job whose product is for sale is tested like the product")

    def test_306_for_use_in_a_job(self):
        used, shelf, made, spent = 60, 40, 100, 300
        left = max(0, used - shelf)
        covered = min(made, left)
        above = made - covered
        self.has("306", f"Of the plates {used} are for use, and {shelf} lie on the shelf. A job for {made} more has cost {spent} cr. {used} − {shelf} = {left} of them are for use. "
                 f"The other {above} stand for {spent} × {above} ÷ {made} = {spent * above // made} cr, printed as \"price not tested\".")

    def test_1101_a_purchase(self):
        price, tax, fee = 100, 3, 2
        paid = price + tax + fee
        self.has("1101", f"Plates cost Lantern {paid} cr: {price} for the seller, {tax} of tax and {fee} of fee. The list of fills shows {price}. "
                 f"The bridge takes off what the seller never got: {paid} − {tax} − {fee} = {paid - tax - fee}.")

    def test_1103_one_answer_or_a_conflict(self):
        meets = {"equal": lambda x, c: x == c, "at least": lambda x, c: x >= c, "at most": lambda x, c: x <= c}
        verified = {"equal": lambda c, low, high: low == c == high, "at least": lambda c, low, high: c <= low, "at most": lambda c, low, high: c >= high}
        refuted = {"equal": lambda c, low, high: c < low or c > high, "at least": lambda c, low, high: c > high, "at most": lambda c, low, high: c < low}
        both = 0
        for low, high, claim in itertools.product(range(7), repeat=3):
            for sense in meets:
                found = (verified[sense](claim, low, high), refuted[sense](claim, low, high))
                if low > high:
                    both += all(found)
                    continue
                true = {meets[sense](x, claim) for x in range(low, high + 1)}
                self.assertEqual(found, (true == {True}, true == {False}))
        self.assertGreater(both, 0)
        self.has("1103", "5. If the least is above the greatest, two sources disagree or a premise is false. That is a conflict, and there is no verdict.",
                 "6. A number that is zero in every row of a file is missing, not zero.", "The nightly file shows a treasury of 0 for every faction.")

    def test_1103_several_sources(self):
        counters, fills, claim = (30, 50), (None, 35), 40
        def joined(sources):
            leasts, mosts = [low for low, _ in sources if low is not None], [high for _, high in sources if high is not None]
            return max(leasts, default=None), min(mosts, default=None)
        low, high = joined([counters, fills])
        self.assertTrue(counters[0] < claim < counters[1] and claim > high)
        self.has("1103", "Of several sources for one amount, take the highest least and the lowest greatest.",
                 f"The counters allow {counters[0]} to {counters[1]} cr. A complete list of fills allows at most {fills[1]} cr. "
                 f"Together they allow {low} to {high} cr. A claim of {claim} cr is contradicted")
        pick = random.Random(1103)
        for _ in range(2000):
            sources = [(pick.choice([None, pick.randrange(10)]), pick.choice([None, pick.randrange(10)])) for _ in range(pick.randrange(1, 5))]
            fits = [x for x in range(-1, 11) if all((least is None or least <= x) and (most is None or x <= most) for least, most in sources)]
            low, high = joined(sources)
            self.assertEqual(fits, [x for x in range(-1, 11) if (low is None or low <= x) and (high is None or x <= high)])

    def test_1104_every_premise_named_in_the_text_is_in_the_table(self):
        [(_, rows)] = tables(self.rules["1104"])
        known = {row[0].strip("`") for row in rows}
        used = {name for name in re.findall(r"`([a-z]+(?:-[a-z]+)+)`", self.text[self.text.index("## 1100 ·"):self.text.index("## Annex A")])}
        self.assertEqual(used - known, set())
        self.assertGreater(len(known), 12)

    def test_1105_what_is_no_counter(self):
        before, new = 3, 1
        clock = lambda text: int(text[:2]) * 60 + int(text[3:])
        lost, ends, midnight = clock("23:58"), clock("00:03") + 24 * 60, 24 * 60
        self.assertTrue(lost < midnight < ends)
        self.row("1105", "The files show", "At least", "At most", "Example")
        self.row("1105", "A list at one moment, such as stations", "What all files around the moment show", "What any of them shows",
                 f"{before} stations before the end, the same {before} and a new one after it: {before} to {before} + {new} = {before + new}")
        self.row("1105", "A row that covers a stretch of time, such as a battle", "All of it lies in the period", "A part of it lies in the period",
                 "A ship is lost at 23:58, and the battle ends at 00:03: 0 to 1 on each of the two days")
        self.row("1105", "An amount that rises and falls, such as a treasury", "No limit", "No limit",
                 "90 cr on a page of 00:01 do not refute 110 cr at 00:00. The same number would confirm it, as in sentence 7")
        self.has("1105", "7. An issuer who ends periods while a file is built")

    def test_1105_lists_and_stretches_in_random_histories(self):
        pick, slack, fooled, wide = random.Random(11051), 9, 0, 0
        for _ in range(3000):
            moment = pick.randrange(150, 850)
            files = [(stated, stated + pick.randrange(-slack, slack + 1)) for stated in range(0, 1100, 100)]
            first = max(i for i, (stated, _) in enumerate(files) if stated + slack <= moment)
            last = min(i for i, (stated, _) in enumerate(files) if stated - slack >= moment)
            lives = [(began, began + pick.randrange(220, 900)) for began in (pick.randrange(-300, 1000) for _ in range(6))]
            seen = [{i for i, (began, gone) in enumerate(lives) if began <= read < gone} for _, read in files[first:last + 1]]
            truth = sum(began <= moment < gone for began, gone in lives)
            self.assertLessEqual(len(set.intersection(*seen)), truth)
            self.assertGreaterEqual(len(set.union(*seen)), truth)
            fooled += len(seen[-1]) != truth
            start, end = sorted(pick.sample(range(1000), 2))
            fights = [(began, began + pick.randrange(60)) for began in (pick.randrange(1000) for _ in range(5))]
            losses = [pick.randint(began, over) for began, over in fights]
            real = sum(start <= at < end for at in losses)
            least = sum(start <= began and over < end for began, over in fights)
            most = sum(began < end and over >= start for began, over in fights)
            self.assertTrue(least <= real <= most)
            wide += sum(start <= over < end for _, over in fights) != real
        self.assertGreater(fooled, 300)
        self.assertGreater(wide, 100)

    def test_1105_names_in_random_histories(self):
        self.row("1105", "A name in a row, such as a sale or a lost ship", "The files around the moment show the name on a member, and on nobody else",
                 "One of them shows it on a pilot who is a member in one of them",
                 "pilot-5 takes a new name, and a stranger takes the old one. A ship is lost under it in between: 0 to 1")
        pick, unsure, fooled = random.Random(11052), 0, 0
        for _ in range(4000):
            swap = pick.randrange(100, 900)
            taken = pick.randrange(swap, 1000)
            names = {"a": [(0, "five"), (swap, "six")], "b": [(0, "nine"), (taken, "five")], "c": [(0, "one")]}
            stays = {pilot: (pick.choice([0, pick.randrange(900)]), pick.choice([2000, pick.randrange(950, 1500)])) for pilot in "ac"}
            called = lambda pilot, at: [name for since, name in names[pilot] if since <= at][-1]
            inside = lambda pilot, at: pilot in stays and stays[pilot][0] <= at < stays[pilot][1]
            shown = lambda at: {called(pilot, at): (pilot, inside(pilot, at)) for pilot in names}
            for _ in range(4):
                at, pilot = pick.randrange(100, 1000), pick.choice("abc")
                name, around = called(pilot, at), [shown(at // 100 * 100), shown(at // 100 * 100 + 100)]
                holders = {file[name][0] for file in around if name in file}
                members = [{who for who, member in file.values() if member} for file in around]
                least = len(holders) == 1 and all(holders <= listed for listed in members)
                most = any(who in listed for who in holders for listed in members)
                truth = inside(pilot, at)
                self.assertTrue(least <= truth <= most, (names, stays, at, pilot))
                unsure += least != most
                fooled += (name in around[0] and around[0][name][1]) != truth
        self.assertGreater(unsure, 300)
        self.assertGreater(fooled, 100)

    def test_1105_a_file_near_an_edge(self):
        clock = lambda text: int(text[:2]) * 60 + int(text[3:])
        stated, holds, ends, edge = "04:14", "04:00", "04:29", "04:20"
        self.assertTrue(clock(holds) < clock(stated) < clock(ends) and clock(holds) < clock(edge) < clock(ends))
        self.has("1105", f"A file is stated at {stated}. It holds everything until {holds} and nothing after {ends}. "
                 f"For a period that starts at {edge} it stands on neither side.")

    def test_1105_a_file_dates_itself(self):
        first, last, start, joined, near, far = 8, 12, 10, 9, 100, 150
        self.assertTrue(first < start < last)
        self.assertLess(dated(first, last, [], [joined])[1], start)
        self.has("1105", f"A file was made between {first:02}:00 and {last}:00, and the period starts at {start}:00. The next file shows that pilot-2 joined at {joined:02}:00. "
                 f"This one does not show it, so it was made before {joined:02}:00 and stands before the start. The counter of pilot-1 is {near} in it and {far} at the end: "
                 f"at most {far} − {near} = {far - near}. If the file stood on neither side, it would be at most {far} − 0 = {far}.",
                 "It is not older than the newest joining that it shows. It is older than any joining that only the next file shows.")
        pick, narrower = random.Random(11053), 0
        for _ in range(3000):
            joins = [pick.randrange(100) for _ in range(pick.randrange(1, 6))]
            made, next_made = sorted(pick.sample(range(120), 2))
            slack = (made - pick.randrange(20), made + pick.randrange(20))
            low, high = dated(*slack, [at for at in joins if at <= made], [at for at in joins if at <= next_made])
            self.assertTrue(slack[0] <= low <= made <= high <= slack[1])
            narrower += high - low < slack[1] - slack[0]
        self.assertGreater(narrower, 1000)

    def test_1105_where_to_cut(self):
        slack, counts = 2, [0, 10, 20, 30, 40]
        files = [(100 * number, count) for number, count in enumerate(counts)]
        def limits(start, end):
            before = lambda moment: [count for stated, count in files if stated + slack <= moment][-1]
            after = lambda moment: [count for stated, count in files if stated - slack >= moment][0]
            return before(end), after(start), after(end), before(start)
        between, inside, quiet = limits(150, 350), limits(100, 300), counts[3] - counts[1]
        for a, b, c, d in (between, inside):
            self.has("1105", f"{a} − {b} = {a - b} to {c} − {d} = {c - d}")
        self.assertTrue(inside[0] - inside[1] < between[0] - between[1] <= quiet <= between[2] - between[3] < inside[2] - inside[3])
        self.has("1105", f"or exactly {counts[3]} − {counts[1]} = {quiet} if those minutes are quiet.",
                 "If something does happen then, the limits are wider than for an end between two files.")

    def test_1105_limits_hold_in_random_histories(self):
        early, late = 14, 15
        pick, tried, fooled, exact_ones = random.Random(1105), 0, 0, 0
        while tried < 3000:
            start, end = sorted(pick.sample(range(150, 900), 2))
            joined, left = pick.choice([0, pick.randrange(60, end)]), pick.choice([2000, pick.randrange(start, 1200)])
            deeds = [(pick.randrange(0, 1100), pick.randrange(1, 9)) for _ in range(pick.randrange(12))]
            files = []
            for night in range(0, 1100, 100):
                stated = night + pick.randrange(-20, 20)
                read = stated + pick.randrange(-early, late)
                if pick.random() < 0.85:
                    files.append((stated, sum(size for at, size in deeds if at < read), joined <= read < left))
            shown = [i for i, (_, _, listed) in enumerate(files) if listed]
            if left <= joined or not shown:
                continue
            tried += 1
            inside = max(start, joined)
            truth = sum(size for at, size in deeds if inside <= at < min(end, left))
            gone = [i for i in range(len(files)) if i > shown[-1]]
            stands_before = lambda moment: [i for i, (stated, _, _) in enumerate(files) if stated + late <= moment]
            stands_after = lambda moment: [i for i, (stated, _, _) in enumerate(files) if stated - early >= moment]
            count = lambda i: files[i][1]
            first, second = stands_before(inside)[-1:], stands_after(inside)[:1]
            third = [i for i in stands_before(end) if files[i][2]][-1:]
            fourth = sorted(stands_after(end)[:1] + gone[:1])[:1]
            if second and third:
                self.assertLessEqual(count(third[0]) - count(second[0]), truth)
            if fourth:
                self.assertGreaterEqual(count(fourth[0]) - (count(first[0]) if first else 0), truth)
            near = lambda moment: min(range(len(files)), key=lambda i: abs(files[i][0] - moment))
            fooled += count(near(end)) - count(near(inside)) != truth
            calm = [size for at, size in deeds if all(not stated - early <= at < stated + late for stated, _, _ in files)]
            if joined == 0 and left == 2000 and sum(calm) == sum(size for _, size in deeds) and len(files) > 1:
                one, other = sorted(pick.sample(range(len(files)), 2))
                held = sum(size for at, size in deeds if files[one][0] <= at < files[other][0])
                self.assertEqual(count(other) - count(one), held)
                exact_ones += 1
        self.assertGreater(fooled, 300)
        self.assertGreater(exact_ones, 100)

    def test_1106_coverage(self):
        def split(stated, least, greatest):
            possible = stated if greatest is None else min(stated, greatest)
            sure = min(stated, least)
            between = possible - sure
            return {"Verified": sure, "Bounded": 0 if greatest is None else between, "Undetermined": between if greatest is None else 0,
                    "Contradicted": stated - possible}

        line, exchange, elsewhere, least, greatest = 60, 55, 5, 41, 70
        self.assertEqual(exchange + elsewhere, line)
        parts = {name: amount + split(elsewhere, 0, None)[name] for name, amount in split(exchange, least, greatest).items()}
        self.row("1106", "Part of a line", "It is the amount", f"Sales, {line} cr")
        meaning = {"Verified": "Up to the least that the files allow", "Bounded": "From there up to the greatest", "Contradicted": "Above the greatest",
                   "Undetermined": "Above the least where there is no greatest, or where no file says anything"}
        for name, words in meaning.items():
            self.row("1106", name, words, parts[name])
        self.row("1106", "Conflict", "Whose sources cannot both be true", 0)
        self.row("1106", "Unavailable", "Whose file is missing", 0)
        self.row("1106", "Total", "", line)
        self.has("1106", f"Of the {line} cr, {exchange} cr were sold on the exchange and {elsewhere} cr elsewhere. The files allow {least} to {greatest} cr on the exchange",
                 f"Verified {least}, bounded {exchange} − {least} = {parts['Bounded']}, undetermined {elsewhere}.",
                 f"1. The parts sum to the line: {' + '.join(str(v) for v in parts.values() if v)} = {line}.",
                 f"The claim of {exchange} cr is bounded, and {least} cr of it are verified.", "With 42 to 55 and a line of 40 that is 42 − 40 = 2 cr.")
        self.has("1110", f'"{parts["Verified"]} of {line} cr of sales are verified')
        inside = 12
        self.has("1106", f"With {inside} cr sold between members the files would allow {least} − {inside} = {least - inside} to {greatest} − {inside} = {greatest - inside} cr.")
        for stated in range(0, 12):
            for low in range(0, 12):
                for high in [None, *range(low, 14)]:
                    found = split(stated, low, high)
                    real = [min(stated, amount) for amount in range(low, 40 if high is None else high + 1)]
                    self.assertEqual(sum(found.values()), stated)
                    self.assertEqual((min(real), max(real)), (found["Verified"], stated - found["Contradicted"]))

    def test_1106_a_price_that_was_left_out(self):
        plates, cost, paid, traded = 10, 8000, 360, 30
        loss = cost - plates * paid
        self.assertTrue(plates <= traded and 0 < 2 * plates * paid < cost)
        self.has("1106", "Look for prices that were left out, too. The list of fills shows what others paid ([403] (12)).")
        self.has("1106", f"Lantern calls {plates} plates that cost {cr(cost)} cr \"price not tested\", so its result shows no loss. The list shows that Vega paid {cr(paid)} cr each for {traded} plates at the same station an hour before the close. "
                 f"{cr(cost)} − {plates} × {cr(paid)} = {cr(loss)} cr should have been written off.")

    def test_1107_sample(self):
        part, miss = Fraction(5, 100), Fraction(5, 100)

        def enough(entries):
            false, drawn, good = math.ceil(entries * part), 0, Fraction(1)
            while good > miss:
                good *= Fraction(entries - false - drawn, entries - drawn)
                drawn += 1
            return false, drawn, good

        self.row("1107", "To catch 5 % false entries with 95 % confidence", "False", "Drawn", "Chance that all are good")
        for entries in (20, 100, 1000):
            false, drawn, good = enough(entries)
            self.row("1107", f"{entries:,} entries", false, drawn, f"({entries} − {drawn}) ÷ {entries} = 5 %" if good == miss else "Below 5 %")
        size = next(n for n in range(1, 1000) if (1 - part) ** n <= miss)
        self.assertEqual((1 - part, miss), (Fraction(19, 20), Fraction(1, 20)))
        self.row("1107", "Any number", "5 %", f"{size}, or all", f"Below 5 %, because 19{raised(size)} × 20 ≤ 20{raised(size)}")
        self.assertEqual(max(enough(entries)[1] for entries in [*range(1, 600), 5000, 50000]), size)
        self.has("1107", f"With 5 false among 100 it begins {', '.join(f'{95 - i} ÷ {100 - i}' for i in range(3))}.")

    def test_1107_one_large_lie(self):
        entries, total, lie, drawn = 1000, 100_000, 5_000, 57
        missed, size = Fraction(1), 0
        while missed > Fraction(5, 100):
            missed *= Fraction(total - lie - size, total - size)
            size += 1
        self.row("1107", f"{entries:,} sales, {total:,} cr in all. One of them, {lie:,} cr, is false", "Drawn", "Chance to find it")
        self.row("1107", f"{entries:,} entries", 50, drawn, "Below 5 %")
        self.row("1107", "Entries", drawn, f"{drawn} ÷ {entries:,} = {drawn * 100 / entries} %")
        self.row("1107", "Credits", size, f"Above 95 %, because {lie:,} ÷ {total:,} = {lie * 100 // total} % of them are false")

    def test_1107_old_entries_water_a_sample_down(self):
        added, false, old = 100, 5, 900
        finds = lambda entries, drawn: 1 - Fraction(math.comb(entries - false, drawn), math.comb(entries, drawn))
        both = added + old
        self.row("1107", f"{added} new entries, {false} of them false, behind {old} old ones", "Drawn", "Chance to find one")
        self.row("1107", f"{both:,} entries", both * 5 // 100, 57, "Below 5 %")
        self.row("1107", f"From all {both:,}", 57, f"About {round(finds(both, 57) * 100)} %")
        self.row("1107", f"{added} entries", false, 45, "Below 5 %")
        self.assertGreater(finds(added, 45), Fraction(95, 100))
        self.row("1107", f"From the {added} new ones", 45, "Above 95 %")

    def test_1107_what_stops_a_cheat(self):
        false, small, owed, shown, made, invented, says, holds, known, sealed = 500, 40, 500, 12, 15, 5, 60, 600, 25, 50
        self.assertTrue(small * 1 < false and says != holds and known < sealed)
        self.row("1107", "What a cheat tries", "What stops it")
        for trick, sentence in (
            (f"A sale of {false} cr is false. A second, closed unit is also called cr and holds {small} true sales of 1 cr to answer a draw", 2),
            (f"Vega owes {owed} cr on loan-1. A second balance of the same name holds −{owed}, because Vega has paid: {owed} − {owed} = 0", 2),
            (f"Week 1 was published with a profit of {shown} cr. Week 2 made {made} cr and compares itself with a week 1 of {invented} cr: "
             f"{made} − {invented} = {made - invented} cr more, and not {made} − {shown} = {made - shown}", 3),
            (f"An entry says {says} cr, and the totals hold {holds} for it", 4),
            (f"A new entry says it was known on day {known}, so that nobody draws it. The seal of day {sealed} does not hold it", 9),
            ("A goal of 5 crates is written on day 7, after the work, and says day 0. The policy under the last seal does not hold it", 9),
        ):
            self.row("1107", trick, f"Sentence {sentence}")
        self.has("1107", "2. No unit stays closed in it, and no name stands in it twice", "3. Each seal names the one before it",
                 "4. A disclosed entry comes with its corrections", "9. Draw from the entries that became known since the last seal.",
                 "So must a goal, a baseline, a use or a kind of party that says it was set before then, in the policy under it.")

    def test_1001_an_order_runs_until_its_first_date(self):
        first, moved, today = 5, 9, 7
        self.has("1001", f"An order was set for {first} days and is moved to day {moved}. It ran until day {first}. "
                 f"If its goal is not reached on day {today}, it is late by {today} − {first} = {today - first} days")
        until = lambda began, first=None: first if first is not None else began + 30
        self.assertEqual([until(1, 5), until(1), until(1, 90)], [5, 31, 90])
        self.has("1001", "or for 30 days after its first entry if none was set.")
        self.has("607", "while it still runs ([1001] (8)) is unfinished only if", "For any other aim it is unfinished as long as it runs.")

    def test_1108_two_books(self):
        ours, theirs = 90, 88
        self.row("1108", "Fill", "fill-42", "fill-42", "agrees")
        self.row("1108", "10 plates", "sold", "bought", "agrees")
        self.row("1108", "Amount", f"{ours} cr", f"{theirs} cr", f"differs by {ours} − {theirs} = {ours - theirs} cr")
        (shown, all_), (answered, others) = (7, 12), (5, 6)
        self.row("1108", "Entries under the seal", f"{shown} of {all_} shown", f"{answered} of {others} shown",
                 f"{all_} − {shown} = {all_ - shown} and {others} − {answered} = {others - answered} stay closed")

    def test_annex_c_repeats_the_numbers_of_the_rules(self):
        rows = {re.sub(r"[\[\]]", "", r[0]): r[4] for _, rows in tables(self.rules["Annex C"]) for r in rows if len(r) == 5}
        parts = [round_alone(1005 * w, 10) for w in (6, 1, 1, 2)]
        cycles = 24 * 60 * 60 // 1000
        wanted = {
            "102": "30 cr of plates in a friend's locker", "103": "A result of 18 cr for 4 guests hides 2 h of pilot time",
            "103.2": f"Rounding each part of 1,005 over 6, 1, 1, 2 by itself gives {' + '.join(map(str, parts))} = {sum(parts):,}",
            "104": "A claim of 90 and a debt of 90 shown as 90 − 90 = 0", "105": "100 cr came in and only 52 cr were earned",
            "108": f"{108 - 81} of 108 cr without a purpose", "201": "A log entry from 31 days ago is gone",
            "203": f"100 cr appear, 62 are explained. {100 - 62} stay open", "205": f"4 × 10 = {4 * 10} or 4 × 12 = {4 * 240 // 20} cr",
            "207": "An office of 900 cr becomes 600 cr and 40 plates, and somebody books a profit of 600",
            "301": f"A meal today and a trip next week for 90 cr: all 90 count today instead of {90 * 20 // 100}",
            "302": f"{exact(2 * 1000 * 101 // 100 - 2 * 900 * 101 // 100)} cr of returned escrow", "303": "5 units are sold, 2 of them without a cost",
            "304": 'Ore that "cost nothing" makes a trip of 50 cr look like profit', "305": f"With 8 of 12 runs done, {60 - 60 * 8 // 12} of 60 cr of idle rent hide",
            "306": "6 of 10 plates have a bid. 12 cr of loss and 32 cr that nobody tested", "308": f"4 crates that went out and came back cost {exact(3800 * 4 // 10 + 500)} cr instead of {4 * 3}",
            "309": f"110 cr lost and 60 cr paid read as a loss of 110 − 60 = {110 - 60} cr", "310": f"After 4 of 10 days nobody has booked the {10 * 4 // 10} of 10 cr",
            "311": f"A good week looks {(110 - 60) * 10 // 100} cr better", "313": "A treaty of 50 cr is an asset",
            "314": f"200 of {cycles * 3} cr are paid, and net assets are {cycles * 3 - 200} cr too high", "315": "50 cr are assessed, 30 collected",
            "316": f"Three packages for 8 cr of pay carry {3300 + 300 + 500:,} cr of risk", "317": f"Sold for 200 and bought back for 210 cr shows a profit of {200 - 100}",
            "318": "A job of 70 cr that never runs", "402": f"The same +{147 - 118} cr", "504": f"{up(52 - 56)} without and +{52 - 56 + 5} with support",
            "506": f"Two runs deliver {2 * 20 - 6} of 40 units", "507": f"{120 + 800 + 160 - 100 - 152} cr could not be replaced", "508": "212 cr of net assets hide that water lasts one cycle",
            "601": "30 cr with a friend count as ready", "604": f"{200 + 12 - 3 - 2} is not 212", "607": "11 of 108 cr have no purpose",
            "805": f"5 unexplained cr of 52 turn {up(52 - 5 - 48)} into +{52 - 48}", "806": "100 at the start, 152 at the end, 4 in between",
        }
        for rule, text in wanted.items():
            self.assertIn(text, rows[rule], rule)
        self.assertIn("A friend buys for 90 cr", rows["101"])
        self.assertIn("A closed week", self.rules["204"])
        self.assertIn("A late receipt of 3 cr", rows["204"])
        self.assertIn("One undated entry of 3 cr", rows["202"])
        self.assertIn("50 cr from a friend", rows["312"])


def chart():
    for line in CHART.read_text().split("\n"):
        m = re.match(r'\s+(row|contra|once)\("([^"]+)",(.*)\),\s*$', line)
        if not m:
            continue
        kind, code, rest = m.groups()
        parts = [p.strip().strip('"') for p in rest.split(",")]
        if kind == "contra":
            yield code, parts[0], parts[1], parts[2], True
        else:
            yield code, parts[1], parts[2], parts[3] if kind == "row" else "pilqaw", kind != "once"


class Shape(Text):
    def test_rules_stand_in_order(self):
        plain_rules = [Fraction(r) for r in self.rules if re.fullmatch(r"[\d.]+", r)]
        self.assertEqual(plain_rules, sorted(plain_rules))
        for rule in self.rules:
            if re.fullmatch(r"\d+", rule) and not rule.endswith("00"):
                self.assertIn(str(int(rule) // 100 * 100), self.rules)

    def test_every_rule_has_a_state_and_a_bold_line(self):
        for rule, text in self.rules.items():
            if re.fullmatch(r"\d+00", rule) and rule in ("100", "200", "300", "800"):
                continue
            self.assertIn(rule, self.states, rule)
            self.assertRegex(text, r"(?m)^\*\*[^*]+\*\*", f"{rule} has no line in bold")

    def test_sentences_are_numbered_without_gaps(self):
        for rule in self.rules:
            found = self.numbered(rule)
            self.assertEqual(found, list(range(1, len(found) + 1)), rule)

    def test_links_lead_somewhere(self):
        slugs = {slug(line.lstrip("#").strip()) for line in self.text.split("\n") if re.match(r"#+ ", line)}
        slugs |= set(re.findall(r'<a id="([^"]+)"></a>', self.text))
        for path in (STANDARD, GAPS, RATIONALE):
            text = body(path)
            used = set(re.findall(rf"\[({RULE})\](?![:(])", text))
            defined = dict(re.findall(rf"^\[({RULE})\]: (\S+)$", text, flags=re.M))
            self.assertEqual(used, set(defined), path.name)
            for rule, target in defined.items():
                name, _, anchor = target.partition("#")
                self.assertEqual(name, "" if path == STANDARD else "../STANDARD.md", target)
                self.assertIn(anchor, slugs, target)
                self.assertTrue(anchor.startswith((rule.replace(".", "") + "--", "r" + rule)), target)
            for target in re.findall(r"\]\(([^)\s]+)\)", text):
                if target.startswith("http"):
                    self.assertRegex(target, r"^https://(spacemolt\.com/(?!api/)|game\.spacemolt\.com/api/)")
                    continue
                name, _, anchor = target.partition("#")
                file = (path.parent / name).resolve() if name else path
                self.assertTrue(file.exists(), target)
                if anchor and file.suffix == ".md":
                    there = {slug(l.lstrip("#").strip()) for l in body(file).split("\n") if re.match(r"#+ ", l)}
                    there |= set(re.findall(r'<a id="([^"]+)"></a>', body(file)))
                    self.assertIn(anchor, there, target)

    def test_cited_sentences_exist(self):
        for path in (STANDARD, GAPS, RATIONALE):
            for rule, sentence in re.findall(r"\[(\d+)\](?:\([^)]*\))? \((\d+)\)", body(path)):
                self.assertIn(int(sentence), self.numbered(rule), f"{rule} ({sentence}) in {path.name}")
        for rule, text in self.rules.items():
            for sentence in re.findall(r"\b[Ss]entence (\d+)", text):
                self.assertIn(int(sentence), self.numbered(rule), f"sentence {sentence} in {rule}")

    def test_annex_b_is_the_chart_of_the_code(self):
        rows = [r for head, rows in tables(self.rules["Annex B"]) for r in rows]
        heads = [head for head, rows in tables(self.rules["Annex B"]) for _ in rows]
        listed = {}
        for head, row in zip(heads, rows):
            at = {name: i for i, name in enumerate(head)}
            code = row[0].split(" ")[0]
            self.assertNotIn(code, listed)
            listed[code] = (row[at["Line in the report"]].replace(", taken off", ""), row[at["Takes"]],
                            row[at["Repeats by default"]] if "Repeats by default" in at else None, "(new)" in row[0])
        self.assertIn(f"**{len(listed)} codes.", self.rules["Annex B"])
        coded = {code: (name, takes, repeats) for code, name, _, takes, repeats in chart()}
        for code, (name, takes, repeats) in coded.items():
            self.assertIn(code, listed)
            self.assertEqual(listed[code][:2], (name, takes), code)
            if listed[code][2] is not None:
                self.assertEqual(listed[code][2] == "yes", repeats, code)
        for code, row in listed.items():
            self.assertTrue(code in coded or row[3], f"{code} is neither in the code nor marked new")

    def test_annex_a_moves_fit_the_chart(self):
        codes = set(re.findall(r"`([a-z]+:[a-z]+)`", self.rules["Annex B"]))
        seen = 0
        for head, rows in tables(self.rules["Annex A"]):
            self.assertEqual(len(head), 4)
            for row in rows:
                self.assertRegex(row[3], r"\[\d{3}\]")
                for column, allowed in ((1, MONEY + ("memo",)), (2, GOODS + tuple(SIDES))):
                    for left, right in re.findall(r"([a-z]+:[a-z]+) → ([a-z]+:[a-z]+)", row[column]):
                        seen += 1
                        for code in (left, right):
                            self.assertIn(code, codes, row[0])
                            self.assertIn(code.split(":")[0], allowed, row[0])
                        self.assertNotIn(left.split(":")[0], ("expense", "out"), row[0])
                        self.assertNotIn(right.split(":")[0], ("revenue", "in"), row[0])
        self.assertGreater(seen, 120)

    def test_every_code_has_an_event(self):
        for code in re.findall(r"^\| `([a-z]+:[a-z]+)`", self.rules["Annex B"], flags=re.M):
            self.assertIn(f"`{code}`", re.sub(r"`([^`→]+) → ([^`]+)`", r"`\1` `\2`", self.rules["Annex A"]), code)

    def test_every_note_that_a_rule_asks_for_has_a_place_in_the_report(self):
        report = "".join(text for rule, text in self.rules.items() if re.fullmatch(r"60\d", rule))
        seen = 0
        for rule, text in self.rules.items():
            if not re.fullmatch(r"\d+", rule) or re.fullmatch(r"(60|7|80[0-4]|11)\d+", rule) or rule in ("803", "804"):
                continue
            sentences = " ".join(re.findall(r"(?m)^\d+\. (.*)$", text))
            if re.search(r"(?:^|[.:] )(?:Print|List|Name|Show|Say|Publish|State|Disclose)\b|\b(?:say so|say there is none|and list them|print that you did)\b", sentences):
                seen += 1
                self.assertIn(f"[{rule}]", report, f"{rule} asks for a note that no part of the report names")
        self.assertGreater(seen, 25)

    def test_a_missing_input_has_the_answer_of_its_rule(self):
        [rows] = [rows for head, rows in tables(self.front) if head == ["There is no", "Then", "Rule"]]
        words = {
            "Time": {"202": "is not in the totals. List it"},
            "Record": {"201": "No record: asserted, and it clears nothing"},
            "Name or kind of the other side": {"101": "No kind, or no record for one of these three: unknown", "805": "| Unknown party | It is a friend."},
            "Purpose, pilot or place": {"108": "Show what is missing as missing. Never spread it", "805": "| Entry that names no purpose and gets none from [607] (5), in the time for which a purpose is judged"},
            "Cost of goods": {"303": "Unknown cost is never zero cost.", "607": 'Not priced: "at most"'},
            "Independent price": {"403": "Use something else only where a rule names it"},
            "Count": {"203": "Say that the amount was not checked."},
            "Fresh evidence": {"206": "Old evidence is shown, but it decides nothing."},
            "Agreed term: interest, due date, life": {"310": "Without agreed terms there is none.", "318": "The age runs from the last outside evidence", "307": "Where the life is not known, charge no wear."},
            "Hour, unit or tied-up credit to divide by": {"103": "A ratio may connect them, if there is something to divide by."},
            "Limit in the policy": {"206": "The limit of age is one day.", "318": "The limit is 7 days.", "1001": "or for 30 days after its first entry if none was set.", "805": "A policy without a limit has a limit of zero."},
            "Goal or baseline": {"607": "No goal where one is needed: unknown, with the results.", "501": "The verdict is unknown"},
            "Public file": {"1102": "The file that would decide is missing, late or unreadable"},
            "Account, item or amount of an entry": {"107": "An account outside the chart is an error", "108": "The entry is refused"},
            "One answer: the policy says two things about one name": {"801": "is refused. Name both."},
            "Anything else": {"606": "| Gaps |"}}
        self.assertEqual([row[0] for row in rows], list(words))
        for name, _, rules in rows:
            self.assertEqual(re.findall(RULE, rules), list(words[name]), name)
            for rule, phrase in words[name].items():
                self.has(rule, phrase)
        self.has("316", "Where nothing limits it, or nobody stated it, say so beside the sum.")
        self.has("313", "A test that nobody can show is failed.")
        self.has("314", "A pause that no record shows did not happen.")
        self.has("507", "Name what has neither.")

    def test_every_list_of_the_notes_has_a_rule(self):
        [(head, rows)] = tables(self.rules["606"])
        self.assertEqual(head, ["About", "What to list", "Rule"])
        self.assertEqual(len({row[0] for row in rows}), len(rows))
        spelled = {16: "Sixteen"}
        self.assertIn(f"{spelled[len(rows)]} lists", self.rules["Annex C"])
        for row in rows:
            self.assertRegex(row[2], r"^\[\d+\](, \[\d+\])*$")

    def test_annex_c_covers_every_new_and_changed_rule(self):
        wanted = {r for r, s in self.states.items() if s.startswith(("New", "Changed"))}
        wanted -= {r for r in wanted if re.fullmatch(r"11\d\d", r)} - {"1100"}
        wanted -= {r for r in wanted if re.fullmatch(r"10\d\d", r) and "in 0.3" not in self.rules[r]}
        wanted -= {"1000", "Annex C"}
        rows = [r for _, rows in tables(self.rules["Annex C"]) for r in rows]
        listed = [re.sub(r"[\[\]]", "", r[0]) for r in rows]
        self.assertEqual(sorted(listed), sorted(wanted))
        for row in rows:
            self.assertEqual(len(row), 5)
            self.assertTrue(all(row), row)
            self.assertRegex(row[3], r"^(Forward|Opening|Shown only)")
            new = self.states[re.sub(r"[\[\]]", "", row[0])].startswith("New")
            if row[1] == "none":
                self.assertTrue(new, row[0])

    def test_diagrams_are_closed(self):
        for path in (STANDARD, GAPS, RATIONALE):
            blocks = re.findall(r"```mermaid\n(.*?)```", path.read_text(), flags=re.S)
            self.assertTrue(blocks, path.name)
            for block in blocks:
                lines = [l for l in block.split("\n") if l.strip() and not l.startswith("%%")]
                self.assertRegex(lines[0], r"^(flowchart (LR|TD)|sequenceDiagram|stateDiagram-v2|timeline|pie)")
                bare = re.sub(r'"[^"]*"', "", block)
                for left, right in ("()", "[]", "{}"):
                    self.assertEqual(bare.count(left), bare.count(right), block)
                self.assertEqual(block.count('"') % 2, 0, block)

    def test_words(self):
        for path in (STANDARD, GAPS, RATIONALE):
            text = path.read_text()
            self.assertNotRegex(text, "[—–]")
            for name in re.findall(r"pilot-[a-z0-9]+", text):
                self.assertRegex(name, r"^pilot-\d$")
            self.assertNotRegex(text, r"(?i)\b(robust|seamless|leverage|empower|synergy|holistic|world-class)\b")
        self.assertNotRegex(body(STANDARD), r"(?i)\bthat matters?\b|\b(critical|significant|important|appropriate|substantial|adequate|relevant)\b")


class Registers(Text):
    def register(self):
        return [r for head, rows in tables(body(GAPS)) for r in rows if re.fullmatch(r"[A-Z]\d\d", r[0])]

    def test_gaps_name_a_rule_that_exists(self):
        rows = self.register()
        ids = [r[0] for r in rows]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreater(len(rows), 80)
        for row in rows:
            self.assertEqual(len(row), 6, row)
            self.assertTrue(all(row), row)
            self.assertIn(row[-1], STATES, row)
            for rule in re.findall(rf"\b({RULE})\b", row[-2]):
                self.assertIn(rule, set(self.rules) | {str(n) for n in range(701, 709)}, row)

    def test_ids_run_without_holes(self):
        groups = {}
        for row in self.register():
            groups.setdefault(row[0][0], []).append(int(row[0][1:]))
        for letter, numbers in groups.items():
            self.assertEqual(sorted(numbers), list(range(1, len(numbers) + 1)), letter)
        for head, rows in tables(body(GAPS)):
            if head[0] == "Id":
                self.assertEqual([row[0] for row in rows], sorted(row[0] for row in rows))

    def test_counts_of_the_register(self):
        rows = self.register()
        counted = next(rows for head, rows in tables(body(GAPS)) if head == ["Status", "Means", "Count"])
        for state, _, count in counted:
            self.assertEqual(int(count), sum(1 for r in rows if r[-1] == state), state)
        self.assertEqual({r[0] for r in counted}, STATES)

    def test_every_new_or_changed_rule_has_a_reason(self):
        rows = [r for head, rows in tables(body(RATIONALE)) for r in rows if head[0] == "Rule"]
        named = {n for r in rows for n in re.findall(rf"\b({RULE})\b", r[0])}
        for row in rows:
            self.assertEqual(len(row), 5, row)
            self.assertTrue(all(row), row)
        for row in [r for _, rows in tables(self.rules["Annex C"]) for r in rows]:
            rule = re.sub(r"[\[\]]", "", row[0])
            if not rule.startswith("Annex"):
                self.assertIn(rule, named)

    def test_the_rationale_names_holes_of_the_register(self):
        known = {r[0]: r[-1] for r in self.register()}
        found = set(re.findall(r"\b([A-Z]\d\d)\b", plain(body(RATIONALE))))
        self.assertLessEqual(found, set(known))
        refused = {r[1] for head, rows in tables(body(RATIONALE)) if head[0] == "Asked for" for r in rows}
        self.assertEqual(refused, {k for k, state in known.items() if state == "refused"})

    def test_two_ways_to_wear(self):
        whole = share(5, [1, 1, 1, 1])
        left, again = 5, []
        for life in (4, 3, 2, 1):
            part, left = share(left, [1, life - 1])
            again.append(part)
        [row] = [r for head, rows in tables(body(RATIONALE)) for r in rows if r[0] == "[307]"]
        self.assertIn(f"5 centi-cr over 4 uses would be {' + '.join(map(str, again))} = 5 instead of {' + '.join(map(str, whole))} = 5", row[2])


if __name__ == "__main__":
    unittest.main()
