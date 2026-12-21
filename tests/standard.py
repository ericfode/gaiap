"""Check the standard: every number in its examples, its links, its chart, its diagrams and its registers."""

from fractions import Fraction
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


def cr(cents):
    sign = "−" if cents < 0 else ""
    whole, rest = divmod(abs(cents), 100)
    return f"{sign}{whole:,}" + (f".{rest:02d}" if rest else "")


def exact(cents):
    return f"{cents // 100:,}.{cents % 100:02d}"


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

    def numbered(self, rule):
        return [int(n) for n in re.findall(r"^(\d+)\. ", self.rules[rule], flags=re.M)]

    def has(self, rule, *fragments):
        text = plain(self.rules[rule]) if rule in self.rules else plain(rule)
        for fragment in fragments:
            self.assertIn(fragment, text, f"{rule}: {fragment}")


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

    def test_opening_and_activity_give_closing(self):
        rows = next(rows for head, rows in tables(self.text) if head[1:] == ["Opening", "Activity", "Closing"])
        for row in rows:
            self.assertEqual(number(row[1]) + number(row[2]), number(row[3]), row)

    def test_the_first_decision(self):
        cash, stock, used, sales = 15200, 6, 4, 5200
        for price, spare in ((14, "Even four use 4"), (13, "stand still"), (12, "Retain 4"), (10, "retain 2")):
            cost = used * price * 100
            row = f"| Five at {price} cr | {cr(cost)} | {cr(cash - cost)} | "
            self.assertIn(row, self.text)
            self.assertIn(spare, self.text)
        surplus = sales - used * 1400
        self.assertIn(f"12 cr profit + 40 cr historical cost − 56 cr replacement = {cr(surplus)} cr", plain(self.text))
        self.assertIn(f"{cr(cash - 5600)} + {cr(stock * 1000 + 5600)} = 212", self.text)


class Rules(Text):
    def test_103_rounding(self):
        parts = share(1005, [6, 1, 1, 2])
        self.has("103.2", "| Part | " + " | ".join(str(p) for p in parts) + " | 1,005 |")
        first, second = share(5, [1, 1])
        self.has("103.2", f"The first to leave takes {first} and the second takes {second}.")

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
            units, cost, unpriced = draw.randrange(1, 500), draw.randrange(0, 10**6), 0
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
        sale, bonus, loan, own, unknown = 52, 5, 20, 15, 8
        self.has("105", f"Income with support: {sale} + {bonus} = {sale + bonus}")
        self.has("105", f"100 − {own} = {sale + bonus + loan + unknown}")

    def test_205_one_tick(self):
        units, cost = 10 + 10, 10000 + 14000
        gone, left = share(cost, [4, units - 4])
        self.has("205", f"= {cr(cost // units)} each", f"4 × 12 = {cr(gone)}", f"240 − 48 = {cr(left)}")

    def test_207_swap(self):
        left = 90000 - 60000
        self.has("207", f"= {cr(left)} cr, or 300 ÷ 40 = {exact(left // 40)} cr each")

    def test_301_bundle(self):
        trip, meal = share(9000, [80, 20])
        self.has("301", f"= {cr(trip)} | On arrival", f"= {cr(meal)} | When served", f"revenue {cr(meal)}, unearned {cr(trip)}")

    def test_302_escrow(self):
        aside, paid, two = 4 * 1000 * 101 // 100, 2 * 900 * 101 // 100, 2 * 1000 * 101 // 100
        self.has("302", f"= {exact(aside)}", f"= {exact(paid)}", f"= {exact(two - paid)}", f"| Still set aside for two | {exact(aside - two)} |")
        self.assertEqual(paid + (two - paid) + (aside - two), aside)

    def test_303_pool_with_unpriced_units(self):
        gone, left = share(6000, [5, 5])
        blind, rest = share(4, [5, 5])
        self.has("303", f"| 5 sold | −5 | −{cr(gone)} | −{blind} |", f"| Left | 5 | {cr(left)} | {rest} |")
        self.has("303", f"= {cr(4000 + 1000)} cr, or 50 ÷ 8 = {exact(5000 // 8)} cr each")

    def test_304_trips(self):
        ore, gas = share(5000, [24, 16])
        pay, found = share(4600, [200, 30])
        self.has("304", f"50 × 24 ÷ 40 = {cr(ore)} and 50 × 16 ÷ 40 = {cr(gas)}", f"46 × 200 ÷ 230 = {cr(pay)} and 46 × 30 ÷ 230 = {cr(found)}")

    def test_305_jobs(self):
        plates, scrap = share(4800, [60, 4])
        into, idle = share(6000, [8, 12 - 8])
        self.has("305", f"48 × 60 ÷ 64 = {cr(plates)} and 48 × 4 ÷ 64 = {cr(scrap)}", f"60 × 8 ÷ 12 = {cr(into)}. Idle 60 − 40 = {cr(idle)}")
        self.has("305", f"(33 − 30) × 2 = {(33 - 30) * 2}")

    def test_305_products_are_as_unknown_as_their_worst_input(self):
        unpriced, ore, plates = 10, 30, 10
        self.has("305", f"10 × 10 ÷ 30, so {-(-plates * unpriced // ore)} are unpriced")

    def test_306_write_down(self):
        covered, open_part = share(8000, [6, 4])
        off = covered - 3600
        self.has("306", f"| Covered by bids | 6 | {cr(covered)} | 36 |", f"| No bid | 4 | {cr(open_part)} | not tested |")
        self.has("306", f"Write off 48 − 36 = {cr(off)}. Carry 80 − 12 = {cr(8000 - off)}")

    def test_307_plant(self):
        plant, stock, ship = share(84000, [500, 100, 100])
        self.has("307", f"840 × 5 ÷ 7 = {cr(plant)}, then {cr(stock)} and {cr(ship)}", f"Gain 840 − 700 − 40 = {840 - 700 - 40}")

    def test_308_freight(self):
        price, cost, freight = 90, 60, 8
        self.has("308", f"{price} − {cost} − {freight} = {price - cost - freight}", f"{cost} + {freight} = {cost + freight} cr")

    def test_309_loss_and_recovery_stay_apart(self):
        lost, back = 8000 + 3000, share(3000, [4, 6])[0]
        self.has("309", f"| Loss: 80 + 30 | {cr(lost)} |", f"| {cr(back)} |", f"| Recoveries: 60 + 12 | {cr(6000 + back)} |")

    def test_311_tax(self):
        self.has("311", f"(110 − 60) × 10 ÷ 100 = {(110 - 60) * 10 // 100}", f"14 × 3 ÷ 7 = {share(1400, [3, 4])[0] // 100}")

    def test_313_and_310_run_with_time(self):
        self.has("313", f"60 × 10 ÷ 30 = {cr(share(6000, [10, 20])[0])}")
        self.has("310", f"10 × 4 ÷ 10 = {cr(share(1000, [4, 6])[0])}")

    def test_314_and_316(self):
        self.has("314", f"| 86 finished cycles: 86 × 3 | {86 * 3} |", f"| Still owed: 258 − 200 | {86 * 3 - 200} |")
        owed = [100 * 110 // 100, 200 * 110 // 100, 500]
        self.has("316", *[f"| {o} |" for o in owed], f"| {sum(owed)} |")

    def test_317_round_trip(self):
        self.has("317", f"| Sales | 200 | 0 |", f"200 − 210 = {cr(20000 - 21000)}", "| Stock | 210 | 100 |")

    def test_318_idle_job(self):
        self.has("318", f"70 − 25 = {70 - 25} cr")

    def test_402_parts_sum_to_the_change(self):
        old = {"Aurora": (10, 500), "Borealis": (10, 700)}
        new = {"Aurora": (18, 550), "Borealis": (6, 800)}
        reported = 11800
        known = sum(u * p for u, p in old.values())
        now = sum(u * p for u, p in new.values())
        before, after = sum(u for u, _ in old.values()), sum(u for u, _ in new.values())
        at_old_place = sum(new[place][0] * old[place][1] for place in new)
        at_old_average = known * after // before
        steps = [known - reported, 0, 0, at_old_average - known, at_old_place - at_old_average, now - at_old_place]
        self.assertEqual(sum(steps), now - reported)
        signs = ["+2", "0", "0", "+24", "−12", "+15"]
        self.assertEqual([number(s) * 100 for s in signs], steps)
        for name, sign in zip(("Restated history", "Method", "Started and stopped", "Quantity", "Place or restriction", "Price"), signs):
            self.assertRegex(plain(self.rules["402"]), rf"\| {name} \| [^|]+ \| {re.escape(sign)} \|")

    def test_403_walks_the_book(self):
        asks, need, cost = [(3, 12), (10, 14)], 5, 0
        for depth, price in asks:
            took = min(depth, need)
            cost, need = cost + took * price, need - took
        self.has("403", f"3 × 12 + 2 × 14 = {cost} cr")

    def test_504_surplus(self):
        self.has("504", f"52 − 0 − 56 | {cr(5200 - 5600)} |", f"| {cr(5200 - 5600 + 500)} |", f"152 − 56 | {152 - 56} |")

    def test_506_runs_cover_the_chain(self):
        need, trip, makes, uses = 40, 6, 25, 5
        runs = 0
        while runs * (makes - uses) - trip < need:
            runs += 1
        naive = -(-need // makes)
        self.has("506", f"so {naive} |", f"so {runs} |")
        self.has("506", f"34 − 40 = {cr((naive * (makes - uses) - trip - need) * 100)}", f"54 − 40 = {runs * (makes - uses) - trip - need}")

    def test_507_and_508(self):
        gone = 120 + 800 + 160
        self.has("507", f"| {gone:,} |", f"| {gone - 100 - 152} |")
        self.has("508", f"| Water | 6 | 4 | {6 // 4} |", f"| Fuel | 90 | 20 | {90 // 20} |")

    def test_602_labels_are_earned(self):
        for head, rows in tables(self.rules["602"]):
            for row in rows:
                nonzero = sum(1 for n in row[1].split(", ") if n != "0")
                self.assertTrue(row[3].startswith("Repeats" if nonzero >= 2 else "One-time"), row)
                self.assertIn(f"{nonzero} of 3", row[3])

    def test_607_everything_ends_once(self):
        came = 300 + 60 + 5
        ended = {"Sold": 40, "Used": 57, "Lost": 11}
        flat = self.raw
        for name, amount in ended.items():
            self.assertIn(f'"{name} {amount}"', flat)
        self.assertIn(f'"Still held {came - sum(ended.values())}"', flat)
        purposes = next(rows for head, rows in tables(self.rules["607"]) if head[0] == "Purpose")
        used = [value(re.split("=", r[2])[-1]) for r in purposes[:-1]]
        self.assertEqual(sum(used), sum(ended.values()))

    def test_607_purposes_get_the_verdict_of_the_rule(self):
        purposes = next(rows for head, rows in tables(self.rules["607"]) if head[0] == "Purpose")
        for name, aim, used, back, _, verdict in purposes[:-1]:
            spent = value(used.split("=")[-1])
            result = re.search(r"(\d+) of (\d+)", back)
            if aim == "earn":
                word = "pays" if Fraction(back.split(" cr")[0]) >= spent else "costs"
            elif result:
                word = "serves" if int(result.group(1)) >= int(result.group(2)) else "costs"
            else:
                word = "unknown"
            self.assertEqual(verdict.split(":")[0], word, name)

    def test_607_unfinished_needs_enough_in_hand(self):
        sold, cost, fuel, held = 30, 20, 25, 40
        gap = sold - cost - fuel
        for left, word in ((held, "unfinished"), (held // 2, "costs")):
            brings = Fraction(left * (sold - cost), cost)
            self.assertEqual("unfinished" if gap + brings >= 0 else "costs", word)
            self.has("607", f"{left} × (30 − 20) ÷ 20 = {brings} cr")
        self.has("607", f"30 − 20 − 25 = {cr(gap * 100)} cr")

    def test_607_every_cost_line_has_one_end(self):
        ends = next(rows for head, rows in tables(self.rules["607"]) if head[0] == "End")
        listed = [w.strip().lower() for r in ends for w in re.split(r",|\bor\b", r[2]) if not w.startswith("None")]
        lines = {name for code, name, *_ in chart() if code.startswith("expense:")}
        self.assertEqual(len(listed), len(set(listed)))
        for line in lines:
            words = {"cost-of-sales": "cost of sales", "aid-given": "aid given", "finance-cost": "finance cost",
                     "idle-capacity": "idle capacity", "other-costs": "other costs"}.get(line, line)
            self.assertEqual(listed.count(words), 1, line)

    def test_609_one_day_of_one_pilot(self):
        cash, tank, fuel = 15000, 40, 8000
        burned, fuel = share(fuel, [10, 30])
        fuel += 2500
        result = 7500 + 3000 - burned - share(700, [1, 6])[0]
        expected = cash + 7500 + 3000 - 2500 - 700
        gap = 22100 - expected
        closing = 15000 + 8000 + result + gap
        self.assertEqual(closing, 22100 + fuel + share(700, [1, 6])[1])
        self.has("609", f"| {cr(result)} | |", f"= {cr(expected)} | {cr(gap)} |", f"| Closing: 230 + 84 − 2 | {cr(closing)} | |")
        self.assertLessEqual(-gap, 23000 // 100)

    def test_805_gap_changes_the_verdict(self):
        worst, best = 52 - 5 - 48, 52 - 48
        self.assertTrue(worst < 0 <= best)
        self.has("805", f"| {cr(worst * 100)} | Draws on capital |", f"| +{best} | Self-maintaining |")
        limit = 20000 // 100
        self.assertTrue(80 < limit < 3 * 80)

    def test_1105_edges(self):
        before, inside, last, after = 40, 46, 88, 95
        self.has("1105", f"= {last - inside}.", f"= {after - before}.")
        least, greatest = last - inside, after - before
        [(head, rows)] = tables(self.rules["1103"])
        self.assertEqual(head[3], f"The files allow {least} to {greatest}")
        meets = {"equal to c": lambda x, c: x == c, "at least c": lambda x, c: x >= c, "at most c": lambda x, c: x <= c}
        for row in rows:
            for says, verdict in re.findall(r"(\d+) is (\w+)", row[3]):
                found = {meets[row[0]](x, int(says)) for x in range(least, greatest + 1)}
                word = "bounded" if len(found) == 2 else "verified" if found == {True} else "contradicted"
                self.assertEqual(verdict, word, row)

    def test_1107_sample(self):
        size = 1
        while not 19**size * 20 <= 20**size:
            size += 1
        self.has("1107", f"{size} entries are enough", f"{size - 1} are not")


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
            self.assertEqual(numbers, list(range(1, len(numbers) + 1)), letter)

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
        [row] = [r for r in self.register() if r[1] == "Wear in book"]
        self.assertIn(" + ".join(map(str, whole)) + " = 5", row[2])
        self.assertIn(" + ".join(map(str, again)) + " = 5", row[3])


if __name__ == "__main__":
    unittest.main()
