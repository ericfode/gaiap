"""Compare the compiled verdicts with a search over all small histories, and check that proofs refuse planted bugs."""

from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations, product
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
WORD, LIMIT = 2**64, 2**120
ONLY, EVERY, ROSTER = 1, 2, 4
TRUSTS = [[bool(code & flag) for flag in (ONLY, EVERY, ROSTER)] for code in range(8)]
HORIZON, CAP = 7, 28
WINDOW = range(-20, 21)
POSSIBLE = {
    "profit": (None, None), "cash": (0, None), "debt": (0, None), "custody": (0, None), "gaps": (0, None),
    "control": (0, 1), "unexplained": (0, None),
}


def holds(ends, amount):
    return (ends[0] is None or ends[0] <= amount) and (ends[1] is None or amount <= ends[1])


def in_period(period, booked):
    return period[0] < booked <= period[1]


def near(at, slack):
    return range(max(0, at - slack), at + slack + 1)


def fair(code, counted, claimed):
    return (counted <= claimed or not code & ONLY) and (claimed <= counted or not code & EVERY)


def code_of(trust):
    return sum(flag for flag, on in zip((ONLY, EVERY, ROSTER), trust) if on)


def either(masks):
    total = 0
    for mask in masks:
        total |= mask
    return total


def members_of(mask):
    return [amount for amount in range(mask.bit_length()) if mask >> amount & 1]


class Search:
    def __init__(self, period, horizon, shown, cap):
        self.horizon, self.shown, self.cap = horizon, shown, cap
        self.width = 2 * cap + 1
        self.lane = (1 << cap + 1) - 1
        self.unlisted = self.packed(self.lane, [code for code in range(8) if not code & ROSTER])
        self.allowed = [[self.packed(self.lane, [code for code in range(8) if fair(code, counted, claimed)])
                         for claimed in range(cap + 1)] for counted in range(cap + 1)]
        self.sides = [sorted({in_period(period, booked) for booked in near(at, period[2])}) for at in range(horizon + 1)]
        self.start = {(None, True, 0): self.packed(1, range(8))}
        self.met = {}

    def packed(self, amounts, codes):
        return sum(amounts << self.width * code for code in codes)

    def amounts(self, mask, code):
        return mask >> self.width * code & self.lane

    def claimed(self, mask, counted):
        if (mask, counted) not in self.met:
            self.met[mask, counted] = either(mask << claimed & fits for claimed, fits in enumerate(self.allowed[counted]))
        return self.met[mask, counted]

    def acted(self, counts, at, member):
        for inside in self.sides[at]:
            later = defaultdict(int)
            for count, mask in counts.items():
                for counted in range(self.cap + 1):
                    later[min(count + counted, self.shown + 1)] |= self.claimed(mask, counted) if inside and member else mask
            counts = later
        return counts

    def moment(self, states, at, sights):
        stays = defaultdict(lambda: defaultdict(int))
        for (since, seen, count), mask in states.items():
            for now in {None, at, since}:
                if all(now == told for _, _, told in sights):
                    left = mask if now == since or seen else mask & self.unlisted
                    stays[now, bool(sights) or (seen if now == since else now is None)][count] |= left
        return {(since, seen, count): mask for (since, seen), counts in stays.items()
                for count, mask in self.acted(counts, at, since is not None).items()
                if mask and all(told in (None, count) for _, told, _ in sights)}

    def end(self, states):
        return either(mask if seen else mask & self.unlisted for (_, seen, _), mask in states.items())

    def row(self, sights):
        states = self.start
        for at in range(self.horizon + 1):
            states = self.moment(states, at, [sight for sight in sights if sight[0] == at])
        return self.end(states)

    def every_row(self, most, states=None, at=0, row=()):
        states = states or self.start
        if at > self.horizon:
            yield row, self.end(states), None
            return
        yield from self.every_row(most, self.moment(states, at, []), at + 1, row)
        if len(row) < most:
            for sight in sights_at(at, self.shown):
                later = self.moment(states, at, [sight])
                if later:
                    yield from self.every_row(most, later, at + 1, (*row, sight))
                else:
                    yield (*row, sight), 0, self.reason(states, sight)

    def reason(self, states, sight):
        at, _, since = sight
        if since is not None and at < since:
            return ["joined-after-the-roster", at]
        return ["counter-fell" if self.moment(states, at, [(at, None, since)]) else "joined-but-not-shown-earlier", at]


@lru_cache(None)
def search(period, horizon, shown, cap):
    return Search(period, horizon, shown, cap)


def sights_at(at, shown):
    return list(product((at,), (None, *range(shown + 1)), (None, *range(at + 2))))


def added(one, other, lane):
    return either(other << amount for amount in members_of(one)) & lane


def on_list(period, code, posts, lane):
    counted = [amount for _, at, amount in posts if amount and in_period(period, at)] + [0] * (period[0] < period[1])
    total = 1
    for amount in counted:
        total = either(total << claimed for claimed in range(lane.bit_length()) if fair(code, amount, claimed)) & lane
    return total


def claimed_under(evidence):
    _, period, _, rows, lists = evidence
    shown = max((count for _, sights in rows for _, count, _ in sights if count is not None), default=0)
    found = search(tuple(period), HORIZON, shown, CAP)
    masks, stranger = [found.row(sights) for _, sights in rows], found.row([])

    def amounts(trust, trusts):
        total, code = 1, code_of(trust)
        for mask in masks + [stranger] * (not trust[2]):
            total = added(total, found.amounts(mask, code), found.lane)
        for (_, _, posts), one in zip(lists, trusts, strict=True):
            total &= on_list(period, code_of(one[:2]), posts, found.lane)
        return total
    return amounts


def flipped(end):
    return None if end is None else -end


def meaning(claim):
    name, *rest = claim
    if name == "plain":
        return None, (0, None), rest[0]
    if name == "hidden":
        return (rest[0], (None, None)), POSSIBLE[rest[0]], rest[1]
    if name == "net":
        return ("profit", (flipped(rest[0][1]), flipped(rest[0][0]))), (None, None), rest[1]
    if name == "part":
        return (rest[0], rest[1]), rest[2], rest[3]
    return None, rest[0], rest[1]


def totals(amounts, claim):
    private, before, _ = meaning(claim)
    within = private[1] if private else (0, 0)
    return {total for total in WINDOW if holds(before, total) and any(holds(within, total - one) for one in members_of(amounts))}


def verdict(found, claim):
    _, before, says = meaning(claim)
    agree = {holds(says, total) for total in found}
    if len(agree) < 2:
        return {(): "conflict", (True,): "verified", (False,): "contradicted"}[tuple(agree)]
    return "undetermined" if all(total in found for total in WINDOW if holds(before, total)) else "bounded"


def premises(evidence, claim, name):
    _, _, trust, rows, lists = evidence
    private, before, _ = meaning(claim)
    any_amount = before[1] is None and (before[0] is None if private else (before[0] or 0) <= 0)
    used = {
        "files-authentic": rows or lists,
        "counter-only-grows": rows,
        "joined-dates-true": rows,
        "short-lag": rows,
        "counter-counts-only-this": rows and trust[0],
        "counter-counts-all-of-this": rows and trust[1],
        "roster-complete": trust[2],
        "list-dated-right": lists,
        "sources-tell-the-same": lists,
        "list-names-only-ours": any(one[0] for _, one, _ in lists),
        "list-complete": any(one[1] for _, one, _ in lists),
        "private-part-within": private and tuple(private[1]) != (None, None),
        "amount-possible": not any_amount,
    }
    return [] if name == "undetermined" else [premise for premise, needed in used.items() if needed]


def faults(evidence, claim, seats, story, agrees):
    metric, period, trust, rows, lists = evidence
    private, before, says = meaning(claim)
    stays, acts, secret = dict(seats), story["acts"], story["secret"]
    own = [act for act in acts if act[0] == metric]

    def since(who, at):
        return stays[who][at] if who in stays else None

    def by_list(name):
        return [act for act in acts if act[0] == name]

    claimed = sum(act[5] for act in own if in_period(period, act[3]) and since(act[1], act[2]) is not None)
    moved = 0 if secret is None else secret[3] if secret[2] else -secret[3]
    checks = {
        "each roster shows what it showed": all(
            since(who, at) == told and count in (None, sum(act[4] for act in own if act[1] == who and act[2] <= at))
            for who, sights in rows for at, count, told in sights),
        "each stay has one start": not rows or all(
            start is None or start <= at and all(stay[then] == start for then in range(start, at))
            for stay in stays.values() for at, start in enumerate(stay)),
        "the clocks are close": not rows or all(abs(act[2] - act[3]) <= period[2] for act in acts),
        "the counter keeps its premises": not rows or all(fair(code_of(trust), act[4], act[5]) for act in own),
        "each stay is listed": not trust[2] or all(
            start is None or any(who == name and start == told for name, sights in rows for _, _, told in sights)
            for who, stay in stays.items() for start in stay),
        "each list shows what it showed": all(
            [[act[1], act[2], act[4]] for act in by_list(name) if act[4]] == [post for post in posts if post[2]]
            for name, _, posts in lists),
        "each list is dated right": all(act[2] == act[3] for name, _, _ in lists for act in by_list(name) if act[4]),
        "each list keeps its premises": all(
            fair(code_of(one[:2]), act[4], act[5]) for name, one, _ in lists for act in by_list(name)),
        "all sources tell one amount": all(
            sum(act[5] for act in by_list(name) if in_period(period, act[3])) == claimed for name, _, _ in lists),
        "the amount is the one told": story["amount"] == claimed + moved,
        "the private part is where it may be": holds(private[1] if private else (0, 0), moved),
        "the private part has its kind": secret is None or secret[0] == private[0] and secret[3] > 0,
        "the amount was possible": holds(before, story["amount"]),
        "the claim is met or missed as told": holds(says, story["amount"]) == agrees,
    }
    return [name for name, kept in checks.items() if not kept]


def some_ends(draw):
    low, high = sorted(draw.choices(range(-4, 8), k=2))
    return draw.choice([[low, high], [low, high], [low, low], [low, None], [None, high], [None, None]])


def some_trust(draw, odds):
    return [draw.random() < odds for _ in range(3)]


def some_life(draw):
    stay, count, life = None, 0, []
    for at in range(HORIZON + 1):
        stay = draw.choice([stay, stay, stay, stay, None, at])
        count += draw.choice([0, 0, 0, 1, 2]) if count < 3 else 0
        life.append((at, count, stay))
    return life


def some_sights(draw, life, mistakes=0.1):
    sights = [[at, count if draw.random() < 0.7 else None, stay] for at, count, stay in life if draw.random() < 0.45]
    if sights and draw.random() < mistakes:
        draw.choice(sights)[draw.choice([1, 2])] = draw.choice([None, 0, 1, 2])
    return sights


def some_evidence(draw):
    after = draw.randrange(4)
    until = after + draw.choice([0, 1, 1, 2, 2])
    slack = draw.randrange(min(3, HORIZON - until))
    whos = sorted(draw.sample(range(9), draw.choice([0, 1, 1, 2])))
    names = sorted(draw.sample(range(2, 9), draw.choice([0, 0, 1, 2])))
    rows = [[who, some_sights(draw, some_life(draw))] for who in whos]
    lists = [[name, some_trust(draw, 0.4)[:2] + [False],
              [[draw.randrange(9), draw.randrange(HORIZON), draw.randrange(4)] for _ in range(draw.randrange(4))]] for name in names]
    return [1, [after, until, slack], some_trust(draw, 0.6), rows, lists]


def some_claim(draw):
    kind = draw.choice(list(POSSIBLE))
    return draw.choice([
        ["plain", some_ends(draw)], ["plain", some_ends(draw)], ["hidden", kind, some_ends(draw)], ["net", some_ends(draw), some_ends(draw)],
        ["part", kind, some_ends(draw), some_ends(draw), some_ends(draw)], ["whole", some_ends(draw), some_ends(draw)]])


SHELL = """#![dialect(Rust)]

fn main() {
    let args: Vec<String> = std::env::args().skip(2).collect();
    match probe::cli(&args) {
        Ok(text) => print!("{text}"),
        Err(told) => {
            eprintln!("{told}");
            std::process::exit(1);
        }
    }
}
"""
CRATES = [
    ("judge", "crates/judge", ["core", "std"]), ("wire", "crates/wire", ["core", "std"]),
    ("probe", "crates/judge/probe", ["core", "std", "judge", "wire"]), ("shell", "crates/shell", ["core", "std", "probe"]),
]


def workshop(home, name):
    folder = Path(home) / name
    for part in ("crates/judge", "crates/wire", "toolchain"):
        shutil.copytree(ROOT / part, folder / part)
    (folder / "crates/shell/src").mkdir(parents=True)
    (folder / "crates/shell/src/main.rt").write_text(SHELL)
    rows = [f'[crate.{crate}]\npath = "{path}"\ndeps = {json.dumps(deps)}\n' for crate, path, deps in CRATES]
    (folder / "crates.toml").write_text("\n".join(rows) + "binary = true\n")
    subprocess.run(["git", "init", "--quiet", folder], check=True)
    return folder


def run(folder, *command):
    done = subprocess.run(command, cwd=folder, capture_output=True, text=True)
    return done.returncode == 0, done.stdout, done.stderr


def answers(calls):
    calls = list(calls)
    path = PLACE / "calls.ndjson"
    path.write_text("".join(json.dumps(call, separators=(",", ":")) + "\n" for call in calls))
    fine, told, wrong = run(PLACE, *PROGRAM, "judge", str(path))
    if not fine:
        raise AssertionError(wrong)
    return [json.loads(line) for line in told.splitlines()]


def whos(evidence):
    listed = [who for who, _ in evidence[3]]
    return [*listed, max(listed, default=-1) + 1]


def ends(amounts, cap):
    low, high = (amounts & -amounts).bit_length() - 1, amounts.bit_length() - 1
    if amounts != (1 << high + 1) - (1 << low):
        raise AssertionError(f"The search leaves a gap in {amounts:b}")
    return [low, None if high == cap else high]


def every_stay(horizon):
    stays = [()]
    for at in range(horizon + 1):
        stays = [(*stay, now) for stay in stays for now in dict.fromkeys((None, at, *stay[-1:]))]
    return stays


def every_history(horizon, slack):
    cells = [(at, booked) for at in range(horizon + 1) for booked in near(at, slack)]
    for stay in every_stay(horizon):
        for size in range(3):
            for places in combinations(cells, size):
                for amounts in product([(0, 1), (1, 0), (1, 1)], repeat=size):
                    yield stay, [(*place, *amount) for place, amount in zip(places, amounts)]


def every_look(horizon, stay, acts):
    counts = [sum(counted for then, _, counted, _ in acts if then <= at) for at in range(horizon + 1)]
    for asked in product((None, "stay", "count"), repeat=horizon + 1):
        yield tuple((at, counts[at] if ask == "count" else None, stay[at]) for at, ask in enumerate(asked) if ask)


class Counters(unittest.TestCase):
    def test_every_row_of_three_rosters(self):
        full = [(after, until, slack) for after in range(4) for until in range(after + 1, 4) for slack in range(4 - until)]
        for period in [*full, (2, 2, 1), (3, 1, 0)]:
            here = Search(period, 4, 2, 5)
            stranger, known, calls, expected = here.row([]), {}, [], []
            for row, mask, reason in here.every_row(3):
                if mask not in known:
                    known[mask] = [ends(here.amounts(mask, code) if code & ROSTER else added(
                        here.amounts(stranger, code), here.amounts(mask, code), here.lane), 5) for code in range(8)] if mask else None
                calls.append(["ranges", [1, period, TRUSTS[0], [[7, row]], []]])
                expected.append(known[mask] or [reason] * 8)
            for call, answer, right in zip(calls, answers(calls), expected, strict=True):
                if answer != right:
                    self.fail(f"{call} gives {answer} and not {right}")

    def test_every_history_written_out(self):
        for horizon, period in [(2, (0, 1, 1)), (2, (0, 2, 0)), (2, (1, 2, 0)), (3, (1, 2, 0)), (3, (0, 2, 0))]:
            reached = defaultdict(set)
            for stay, acts in every_history(horizon, period[2]):
                total = sum(claimed for at, booked, _, claimed in acts if in_period(period, booked) and stay[at] is not None)
                codes = [code for code in range(4) if all(fair(code, counted, claimed) for _, _, counted, claimed in acts)]
                for row in every_look(horizon, stay, acts):
                    listed = {None, *(since for _, _, since in row)}
                    for code in codes:
                        reached[row, code].add(total)
                        if listed.issuperset(stay):
                            reached[row, code | ROSTER].add(total)
            days = [[None, *sights_at(at, 1)] for at in range(horizon + 1)]
            rows = [tuple(filter(None, row)) for row in product(*days)]
            for row, answer in zip(rows, answers(["ranges", [1, period, TRUSTS[0], [[7, row]], []]] for row in rows), strict=True):
                for code, given in enumerate(answer):
                    found = reached[row, code] if (row, code) in reached else set()
                    more = range(9) if found and not code & ROSTER else [0]
                    found = {one + other for one in found for other in more}
                    judged = {amount for amount in range(9) if isinstance(given[0], int) and holds(given, amount)}
                    self.assertLessEqual({total for total in found if total < 9}, judged, (period, row, code))
                    self.assertEqual(found & {0, 1}, judged & {0, 1}, (period, row, code))


class Verdicts(unittest.TestCase):
    def judged(self, name, evidence, claim, found, answer):
        private, before, _ = meaning(claim)
        self.assertEqual(answer["verdict"], verdict(found, claim))
        if not found:
            self.assertEqual(answer["support"], "disputed")
            return
        ends = answer["range"]
        self.assertEqual({total for total in WINDOW if holds(ends, total)}, found)
        self.assertTrue(all(end is None or end in WINDOW[1:-1] for end in ends))
        self.assertEqual(answer["support"], ends)
        for story, agrees, verdicts in (("agrees", True, "contradicted"), ("differs", False, "verified")):
            self.assertEqual(answer[story] is None, answer["verdict"] == verdicts)
            if answer[story]:
                self.assertEqual(faults(evidence, claim, answer["seats"], answer[story], agrees), [])

    def test_every_claim_on_a_small_range(self):
        small = [[low, high] for low, high in product((None, -1, 0, 1, 2), repeat=2) if None in (low, high) or low <= high]
        nobody = [1, [0, 1, 0], [False, False, True], [], []]
        claims = [["part", "cash", within, before, says] for within, before, says in product(small, repeat=3)]
        for claim, answer in zip(claims, answers(["judge", nobody, claim, [0], 1] for claim in claims), strict=True):
            with self.subTest(claim=claim):
                self.judged("judge", nobody, claim, totals(1, claim), answer)

    def test_every_list_of_two_entries(self):
        entries = [[who, at, amount] for who, at, amount in product((3,), range(4), range(3))]
        lists = [list(posts) for size in range(3) for posts in product(entries, repeat=size)]
        for period in [(0, 2, 0), (1, 3, 1), (1, 1, 0)]:
            cases = [([1, period, TRUSTS[0], [], [[2, TRUSTS[code], posts]]], ["plain", says])
                     for number, posts in enumerate(lists) for code in range(4) for says in [[number % 5, number % 5]]]
            for (evidence, claim), answer in zip(cases, answers(["judge", *case, [0], 5] for case in cases), strict=True):
                _, trust, posts = evidence[4][0]
                lane = (1 << CAP + 1) - 1
                anybody = lane if period[0] < period[1] else 1
                with self.subTest(evidence=evidence, claim=claim):
                    self.judged("judge", evidence, claim, totals(on_list(period, code_of(trust), posts, lane) & anybody, claim), answer)

    def test_random_evidence(self):
        draw = random.Random("evidence")
        cases = [(some_evidence(draw), some_claim(draw)) for _ in range(6000)]
        given = answers([name, evidence, claim, whos(evidence), HORIZON + 1] for evidence, claim in cases for name in ("judge", "rule"))
        seen = Counter()
        for number, (evidence, claim) in enumerate(cases):
            judged, ruled = given[2 * number:2 * number + 2]
            with self.subTest(evidence=evidence, claim=claim):
                under = claimed_under(evidence)

                def outcome(trusts):
                    found = totals(under(trusts[0], trusts[1:]), claim)
                    name = verdict(found, claim)
                    return name, found if name == "bounded" else None

                trusts = [evidence[2], *(one for _, one, _ in evidence[4])]
                found = totals(under(trusts[0], trusts[1:]), claim)
                self.judged("judge", evidence, claim, found, judged)
                self.assertEqual(judged["trust"], trusts)
                self.assertEqual(judged["rests"], [])
                left = ruled["trust"]
                eased = [*evidence[:2], left[0], evidence[3], [[name, one, posts] for (name, _, posts), one in zip(evidence[4], left[1:])]]
                self.assertTrue(all(was or not now for one, other in zip(trusts, left, strict=True) for was, now in zip(one, other)))
                self.judged("rule", eased, claim, totals(under(left[0], left[1:]), claim), ruled)
                self.assertEqual(outcome(left), outcome(trusts))
                self.assertEqual(ruled["rests"], premises(eased, claim, ruled["verdict"]))
                for place, one in enumerate(left):
                    for flag in range(3):
                        if one[flag]:
                            fewer = [[*row] for row in left]
                            fewer[place][flag] = False
                            self.assertNotEqual(outcome(fewer), outcome(trusts))
                seen[judged["verdict"]] += 1
        print(seen)


SHARES = ("verified", "contradicted", "bounded", "undetermined", "conflict", "unavailable")


def covered(line, items):
    sign = -1 if line < 0 else 1
    sizes = [stated * sign for stated, _ in items]
    if min(sizes, default=0) < 0 or sum(sizes) > abs(line):
        return None
    shares = dict.fromkeys((*SHARES, "leftOut"), 0)
    shares["undetermined"] = abs(line) - sum(sizes)
    for size, (_, support) in zip(sizes, items):
        if isinstance(support, str):
            shares["conflict" if support == "disputed" else "unavailable"] += size
            continue
        real = [max(0, amount * sign) for amount in WINDOW if holds(support, amount)]
        least, most = min(real), max(real)
        endless = support[sign == 1] is None
        shares["verified"] += min(size, least)
        shares["contradicted"] += size - min(size, most)
        shares["undetermined" if endless else "bounded"] += min(size, most) - min(size, least)
        shares["leftOut"] += max(0, least - size)
    return shares


class Sums(unittest.TestCase):
    def test_shares_of_a_line(self):
        draw = random.Random("cover")
        calls = []
        for _ in range(20000):
            items = [[draw.randrange(-2, 9), draw.choice([some_ends(draw), some_ends(draw), some_ends(draw), "disputed", "missing"])]
                     for _ in range(draw.randrange(4))]
            line = sum(stated for stated, _ in items) + draw.randrange(-1, 4)
            if draw.random() < 0.4:
                line, items = -line, [[-stated, support] for stated, support in items]
            calls.append(["cover", line, items])
        refused = 0
        for call, answer in zip(calls, answers(calls), strict=True):
            right = covered(*call[1:])
            refused += right is None
            self.assertEqual(answer, right, call)
            if right:
                self.assertEqual(sum(answer[share] for share in SHARES), abs(call[1]))
        self.assertTrue(4000 < refused < 12000, refused)

    def test_a_known_price(self):
        small = [[low, high] for low, high in product((None, *range(-3, 13)), repeat=2) if None in (low, high) or low <= high]
        cases = list(product(small, range(5)))
        for (given, price), answer in zip(cases, answers(["per", *case] for case in cases), strict=True):
            counts = {count for count in range(40) if holds(given, count * price)}
            self.assertEqual(set() if answer is None else {count for count in range(40) if holds(answer, count)}, counts, (given, price))
        for (given, price), answer in zip(cases, answers(["times", *case] for case in cases), strict=True):
            self.assertEqual(answer, [None if end is None else end * price for end in given], (given, price))

    def test_a_posted_sale(self):
        draw = random.Random("sale")
        cases = [(quantity, price, total) for quantity, price in product(range(4), repeat=2) for total in (None, *range(10))]
        cases += [(draw.randrange(WORD), draw.randrange(2 ** draw.randrange(1, 64)), None) for _ in range(500)]
        cases += [(WORD - 1, 1, WORD - 1), (WORD - 1, 1, WORD - 2), (2**32, 2**32, None), (2**32, 2**32, 0), (2**32, 2**32 - 1, None)]
        for (quantity, price, total), answer in zip(cases, answers(["sale", *case] for case in cases), strict=True):
            amount = quantity * price
            wrong = "sources-disagree" if total not in (None, amount) else "too-large" if amount >= WORD else None
            self.assertEqual(answer, wrong or [7, 9, amount], (quantity, price, total))

    def test_two_sources_of_one_counter(self):
        draw = random.Random("merge")
        pairs = []
        for _ in range(4000):
            life = some_life(draw)
            pairs.append((some_sights(draw, life, 0.2), some_sights(draw, life, 0.2)))
        clashes = 0
        for (one, other), answer in zip(pairs, answers(["merged", 7, *pair] for pair in pairs), strict=True):
            first, second = ({at: (count, since) for at, count, since in sights} for sights in (one, other))
            wrong = [at for at in sorted(first.keys() & second.keys())
                     if first[at][1] != second[at][1] or None not in (first[at][0], second[at][0]) != first[at][0] != second[at][0]]
            here = search((2, 4, 1), HORIZON, 4, 5)
            both = here.row(one + other)
            with self.subTest(one=one, other=other):
                if wrong:
                    clashes += 1
                    self.assertEqual(answer, {"flaw": "sources-disagree", "who": 7, "at": wrong[0]})
                    self.assertEqual(both, 0)
                else:
                    self.assertEqual([at for at, _, _ in answer], sorted(first.keys() | second.keys()))
                    self.assertEqual(here.row(answer), both)
        self.assertTrue(200 < clashes < 2000, clashes)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as home:
        PLACE, PROGRAM = workshop(home, "judge-probe"), ["gaiap"]
        fine, told, wrong = run(PLACE, "tc", "build")
        if not fine:
            sys.exit(told + wrong)
        unittest.main()
