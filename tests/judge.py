"""Compare the compiled verdicts with a search over all small histories, and check that proofs refuse planted bugs."""

from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations, product
import json
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
WORD, LIMIT = 2**64, 2**120
ONLY, EVERY, ROSTER = 1, 2, 4
TRUSTS = [[bool(code & flag) for flag in (ONLY, EVERY, ROSTER)] for code in range(8)]
SURE = TRUSTS[7]
HORIZON, CAP = 7, 28
WINDOW = range(-20, 21)


def holds(ends, amount):
    return (ends[0] is None or ends[0] <= amount) and (ends[1] is None or amount <= ends[1])


def in_period(period, booked):
    return period[0] < booked <= period[1]


def near(at, slack):
    return range(max(0, at - slack), at + slack + 1)


def every_moment(looks):
    for moments in product(*(range(sure, last + 1) for sure, last, _, _ in looks)):
        yield tuple((at, count, since) for at, (_, _, count, since) in zip(moments, looks))


def clocks(evidence):
    after, until, slack = evidence[1]
    stretched = any(sure < last for _, row in evidence[3] for sure, last, _, _ in row)
    return after, until, 1 if slack == 0 and until <= after + 2 and stretched else slack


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
            return "joined-after-the-roster"
        return "counter-fell" if self.moment(states, at, [(at, None, since)]) else "joined-but-not-shown-earlier"

    def steps(self, looks):
        tracks = [self.start, *({} for _ in looks)]
        for at in range(self.horizon + 1):
            yield at, tracks
            waits = [self.moment(states, at, []) if at < last else {} for states, (_, last, _, _) in zip(tracks, [*looks, (at, at + 1, None, None)])]
            takes = [self.moment(states, at, [(at, count, since)]) if sure <= at <= last else {}
                     for states, (sure, last, count, since) in zip(tracks, looks)]
            tracks = [{key: one.get(key, 0) | other.get(key, 0) for key in {**one, **other}} for one, other in zip(waits, [{}, *takes])]
        yield self.horizon + 1, tracks

    def looks(self, looks):
        *_, (_, tracks) = self.steps(looks)
        return self.end(tracks[-1])

    def wrong_look(self, looks):
        steps = list(self.steps(looks))
        place = max(place for _, tracks in steps for place, states in enumerate(tracks) if states)
        if place == len(looks):
            return None
        sure, last, _, since = looks[place]
        if since is not None and last < since:
            return "joined-after-the-roster", range(sure, last + 1)
        fell = any(self.moment(tracks[place], at, [(at, None, since)]) for at, tracks in steps if sure <= at <= last)
        return "counter-fell" if fell else "joined-but-not-shown-earlier", range(sure, last + 1)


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


def claimed(evidence):
    _, period, trust, rows, lists = evidence
    shown = max((count for _, row in rows for _, _, count, _ in row if count is not None), default=0)
    found, total = search(clocks(evidence), HORIZON, shown, CAP), 1
    for mask in [found.looks(row) for _, row in rows] + [found.row([])] * (not trust[2]):
        total = added(total, found.amounts(mask, code_of(trust)), found.lane)
    for _, one, posts in lists:
        total &= on_list(period, code_of(one[:2]), posts, found.lane)
    return found, total


def blamed(evidence):
    for who, row in evidence[3]:
        if wrong := claimed(evidence)[0].wrong_look(row):
            return [[wrong[0], ["reading", who, at]] for at in wrong[1]]
    for size, (name, _, _) in enumerate(evidence[4], 1):
        if not claimed([*evidence[:4], evidence[4][:size]])[1]:
            return [["sources-disagree", ["list", name]]]
    return [["sources-disagree", ["whole"]]]


def totals(amounts, claim):
    kind, within, before, _ = claim
    within = (0, 0) if kind is None else within
    return {total for total in WINDOW if holds(before, total) and any(holds(within, total - one) for one in members_of(amounts))}


def verdict(found, claim):
    _, _, before, says = claim
    agree = {holds(says, total) for total in found}
    if len(agree) < 2:
        return "verified" if agree == {True} else "contradicted"
    return "undetermined" if all(total in found for total in WINDOW if holds(before, total)) else "bounded"


def plain(says):
    return [None, None, [0, None], says]


def some_ends(draw):
    low, high = sorted(draw.choices(range(-4, 8), k=2))
    return draw.choice([[low, high], [low, high], [low, low], [low, None], [None, high], [None, None]])


def some_life(draw):
    stay, count, life = None, 0, []
    for at in range(HORIZON + 1):
        stay = draw.choice([stay, stay, stay, stay, None, at])
        count += draw.choice([0, 0, 0, 1, 2]) if count < 3 else 0
        life.append((at, count, stay))
    return life


def some_looks(draw, life, stretched=1.0, mistakes=0.0):
    looks, first = [], draw.randrange(4)
    while first <= HORIZON:
        last = min(HORIZON, first + draw.choice([0, 1, 1, 2, 3])) if draw.random() < stretched else first
        _, count, stay = life[draw.randrange(first, last + 1)]
        looks.append([first, last, count if draw.random() < 0.7 else None, stay])
        first = last + (draw.choice([2, 2, 3, 4]) if stretched else draw.choice([1, 1, 2, 3]))
    if draw.random() < mistakes:
        draw.choice(looks)[draw.choice([2, 3])] = draw.choice([None, 0, 1, 2, 5])
    return looks


def some_evidence(draw):
    after = draw.randrange(4)
    until = after + draw.choice([0, 1, 1, 2, 2, 3])
    slack = draw.randrange(max(1, min(3, HORIZON - until)))
    whos = sorted(draw.sample(range(9), draw.choice([0, 1, 1, 2])))
    names = sorted(draw.sample(range(2, 9), draw.choice([0, 0, 1, 2])))
    rows = [[who, some_looks(draw, some_life(draw), draw.choice([0.0, 1.0]), 0.1)] for who in whos]
    lists = [[name, [draw.random() < 0.4, draw.random() < 0.4, False],
              [[draw.randrange(9), draw.randrange(HORIZON), draw.randrange(4)] for _ in range(draw.randrange(4))]] for name in names]
    return [1, [after, until, slack], [draw.random() < 0.6 for _ in range(3)], rows, lists]


def some_claim(draw):
    return draw.choice([plain(some_ends(draw)), [None, None, some_ends(draw), some_ends(draw)],
                        [draw.randrange(7), some_ends(draw), some_ends(draw), some_ends(draw)],
                        [draw.randrange(7), [None, None], [None, None], some_ends(draw)]])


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


def given(folder, calls, program=("gaiap",)):
    path = folder / "calls.ndjson"
    path.write_text("".join(json.dumps(call, separators=(",", ":")) + "\n" for call in calls))
    fine, told, wrong = run(folder, *program, "judge", str(path))
    if not fine:
        raise AssertionError(wrong)
    return [json.loads(line) for line in told.splitlines()]


def answers(calls):
    return given(PLACE, calls, PROGRAM)


def ends(amounts, cap):
    low, high = (amounts & -amounts).bit_length() - 1, amounts.bit_length() - 1
    if amounts != (1 << high + 1) - (1 << low):
        raise AssertionError(f"The search leaves a gap in {amounts:b}")
    return [low, None if high == cap else high]


def bounds(answer):
    return answer[1:3] if answer[0] not in ("conflict", "refused") else None


@lru_cache(None)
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


def exact(row):
    return [[at, at, count, since] for at, count, since in row]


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
                calls.append([[1, period, TRUSTS[0], [[7, exact(row)]], []]])
                expected.append(known[mask] or [["conflict", reason, ["reading", 7, row[-1][0]]]] * 8)
            for call, answer, right in zip(calls, answers(calls), expected, strict=True):
                if [bounds(one) or one for one in answer] != right:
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
            for row, answer in zip(rows, answers([[1, period, TRUSTS[0], [[7, exact(row)]], []]] for row in rows), strict=True):
                for code, given in enumerate(map(bounds, answer)):
                    found = reached[row, code] if (row, code) in reached else set()
                    more = range(9) if found and not code & ROSTER else [0]
                    found = {one + other for one in found for other in more}
                    judged = {amount for amount in range(9) if given and holds(given, amount)}
                    self.assertLessEqual({total for total in found if total < 9}, judged, (period, row, code))
                    self.assertEqual(found & {0, 1}, judged & {0, 1}, (period, row, code))


class Verdicts(unittest.TestCase):
    def judged(self, evidence, claim, found, answer):
        with self.subTest(evidence=evidence, claim=claim):
            if not found:
                self.assertEqual(answer[0], "conflict")
                self.assertIn(answer[1:], blamed(evidence))
                return
            self.assertEqual(answer[0], verdict(found, claim))
            self.assertEqual({total for total in WINDOW if holds(bounds(answer), total)}, found)
            self.assertTrue(all(end is None or end in WINDOW[1:-1] for end in answer[1:]))
            for example, agrees in ((answer[3], True), (answer[4], False)):
                fitting = {total for total in found if holds(claim[3], total) == agrees}
                self.assertTrue(example in fitting if fitting else example is None)

    def test_every_claim_on_a_small_range(self):
        small = [[low, high] for low, high in product((None, -1, 0, 1, 2), repeat=2) if None in (low, high) or low <= high]
        nobody = [1, [0, 1, 0], [False, False, True], [], []]
        claims = [[1, within, before, says] for within, before, says in product(small, repeat=3)]
        for claim, answer in zip(claims, answers([nobody, claim] for claim in claims), strict=True):
            self.judged(nobody, claim, totals(1, claim), answer)

    def test_every_list_of_two_entries(self):
        entries = [[3, at, amount] for at, amount in product(range(4), range(3))]
        lists = [list(posts) for size in range(3) for posts in product(entries, repeat=size)]
        lane = (1 << CAP + 1) - 1
        for period in [(0, 2, 0), (1, 3, 1), (1, 1, 0)]:
            cases = [([1, period, TRUSTS[0], [], [[2, TRUSTS[code], posts]]], plain([number % 5, number % 5]))
                     for number, posts in enumerate(lists) for code in range(4)]
            for (evidence, claim), answer in zip(cases, answers(cases), strict=True):
                _, trust, posts = evidence[4][0]
                anybody = lane if period[0] < period[1] else 1
                self.judged(evidence, claim, totals(on_list(period, code_of(trust), posts, lane) & anybody, claim), answer)

    def test_random_evidence(self):
        draw = random.Random("evidence")
        cases = [[some_evidence(draw), some_claim(draw)] for _ in range(8000)]
        seen = Counter()
        for (evidence, claim), answer in zip(cases, answers(cases), strict=True):
            self.judged(evidence, claim, totals(claimed(evidence)[1], claim), answer)
            seen[answer[0]] += 1
        self.assertEqual(len(seen), 5)
        self.assertGreater(min(seen.values()), 300)

    def test_what_really_happened(self):
        draw, cases = random.Random("lives"), []
        for _ in range(4000):
            lives = [some_life(draw) for _ in range(draw.randrange(1, 4))]
            pilots = [[who, some_looks(draw, life)] for who, life in enumerate(lives)]
            complete = all(stay in (None, *(since for _, _, _, since in looks)) for life, (_, looks) in zip(lives, pilots) for _, _, stay in life)
            deals = [[who, at, count - before] for who, life in enumerate(lives)
                     for (at, count, stay), (_, before, _) in zip(life, [(0, 0, None), *life]) if stay is not None]
            after = draw.randrange(5)
            period = [after, draw.randrange(after, HORIZON + 1), 0]
            lists = [[2, [draw.random() < 0.5, draw.random() < 0.5, False], deals]] if draw.random() < 0.3 else []
            truth = sum(amount for _, at, amount in deals if in_period(period, at))
            cases.append(([[1, period, [True, True, complete], pilots, lists], plain([truth, truth])], truth))
        seen = Counter()
        for (_, truth), answer in zip(cases, answers(call for call, _ in cases), strict=True):
            self.assertIn(answer[0], ("verified", "bounded", "undetermined"))
            self.assertTrue(holds(bounds(answer), truth))
            seen[answer[0]] += 1
        self.assertGreater(min(seen.values()), 200)

    def test_files_that_no_rule_can_read(self):
        first, second, zero = [8, 10, 100, 0], [12, 14, 150, 0], plain([0, 0])
        rows = [([[3, [first, second]], [1, [first]]], "out-of-order", ["pilot", 1]),
                ([[3, [first, second]], [3, [first]]], "out-of-order", ["pilot", 3]),
                ([[3, [second, first]]], "out-of-order", ["reading", 3, 8]),
                ([[3, [[8, 11, 100, 0], second]]], "out-of-order", ["reading", 3, 12]),
                ([[3, [[11, 11, 100, 0], second]]], "out-of-order", ["reading", 3, 12]),
                ([[3, [first, [11, 11, 150, 0]]]], "out-of-order", ["reading", 3, 11]),
                ([[3, [[8, 8, 100, 0]] * 2]], "out-of-order", ["reading", 3, 8]),
                ([[3, [[8, 7, 100, 0]]]], "out-of-order", ["reading", 3, 8]),
                ([[WORD - 1, [first]]], "too-large", ["pilot", WORD - 1])]
        cases = [([1, [10, 20, 0], SURE, pilots, []], zero, ["refused", flaw, spot]) for pilots, flaw, spot in rows]
        cases += [([1, [10, 20, 0], SURE, [], [[2, SURE, []]] * 2], zero, ["refused", "out-of-order", ["list", 2]]),
                  ([1, [10, 20, 0], SURE, [], [[1, SURE, []]]], zero, ["refused", "out-of-order", ["list", 1]]),
                  ([1, [10, 20, 0], TRUSTS[0], [], [[2, TRUSTS[3], [[1, 12, 5]]]]], [1, [LIMIT, LIMIT], [None, None], [0, 0]],
                   ["refused", "too-large", ["whole"]]),
                  ([1, [10, 20, 0], SURE, [[3, [first, [20, 22, 150, 0]]]], []], zero, ["bounded", 0, 50, 0, 50]),
                  ([1, [8, 20, 0], SURE, [[3, [[8, 8, 100, 0], [9, 9, 150, 0]]]], []], zero, ["contradicted", 50, None, None, 50])]
        self.assertEqual(answers(case[:2] for case in cases), [told for *_, told in cases])


def stretches(horizon, most, first=0):
    yield ()
    if most:
        for sure, stop in combinations(range(first, horizon + 2), 2):
            for rest in stretches(horizon, most - 1, stop):
                yield (sure, stop - 1), *rest


def touching(looks):
    return any(two[0] == one[1] + 1 and (one[0] < one[1] or two[0] < two[1]) for one, two in zip(looks, looks[1:]))


class Stretches(unittest.TestCase):
    def test_every_pair_of_stretches(self):
        seen = Counter()
        for period in [(0, 2, 0), (1, 3, 1), (0, 3, 0), (3, 4, 0), (2, 2, 0)]:
            rows = [tuple((sure, last, *fact) for (sure, last), fact in zip(spans, facts)) for spans in stretches(5, 2)
                    for facts in product(*(product((None, 0, 1, 2), (None, *range(last + 2))) for _, last in spans))]
            known = {}
            for row, answer in zip(rows, answers([[1, period, TRUSTS[0], [[7, row]], []]] for row in rows), strict=True):
                clock = clocks([1, period, None, [[7, row]]])
                if clock not in known:
                    here = Search(clock, 5, 2, 5)
                    known[clock] = here, here.row([]), {sights: mask for sights, mask, _ in here.every_row(2)}
                here, stranger, masks = known[clock]
                mask = either(masks.get(sights, 0) for sights in every_moment(row))
                for code, found in enumerate(answer):
                    amounts = here.amounts(mask, code) if code & ROSTER else added(
                        here.amounts(stranger, code), here.amounts(mask, code), here.lane)
                    kind = "refused" if touching(row) else "exact" if amounts else "conflict"
                    if (bounds(found) or found[0]) != (ends(amounts, 5) if kind == "exact" else kind):
                        self.fail(f"{row} in {period} under {TRUSTS[code]} is {kind} and gives {found}")
                    seen[kind, clock == period] += 1
        self.assertEqual(len(seen), 6)
        self.assertGreater(min(seen.values()), 20000)


BUGS = [
    ("slots", "Period-touch", "end + slack <= after + 1", "end + slack <= after", "a gap that ends where the period starts is counted"),
    ("slots", "Period-touch", "until + slack < first", "until + slack <= first", "the last moment that the slack allows is lost"),
    ("slots", "Period-miss", "first <= after + slack", "first < after + slack", "work before the period is surely inside it"),
    ("slots", "Period-miss", "end + slack <= until + 1", "end + slack <= until + 2", "work after the period is surely inside it"),
    ("slots", "Period-inside", "first_of(self.touch(from, at + 1), self.stayed(was, first, joined))", "self.touch(from, at + 1)",
     "the stay before a new one is forgotten"),
    ("slots", "Period-outside", "if joined <= first {\n                    self.miss", "if joined < first {\n                    self.miss",
     "a stay that starts at a build is never surely a stay"),
    ("slots", "Period-row", "rise: Some(count - base)", "rise: Some(if from == 0 { 0 } else { count - base })",
     "a missing build before the period is ignored"),
    ("slots", "Period-row", "        out.push(Slot { who, from, rise: None, inside, outside });\n", "", "a missing build after the period is ignored"),
    ("slots", "Period-row", "            outside = first_of(outside, self.outside(first, sight));\n",
     "            if sight.count.is_some() {\n                outside = first_of(outside, self.outside(first, sight));\n            }\n",
     "a build without a count is ignored"),
    ("slots", "Period-slots", "if !trust.roster_complete {", "if false {", "pilots missing from the rosters are ignored"),
    ("slots", "flaw", "if count < base", "if count <= base", "a counter that stands still is called fallen"),
    ("slots", "flaw", " && !same(was, sight.since)", "", "a member since before the last build is a conflict"),
    ("reach", "Trust-least", "if self.only_this { rise } else { 0 }", "rise", "a counter that counts more than this still proves a least amount"),
    ("reach", "Trust-most", "if self.all_of_this { slot.rise } else { None }", "slot.rise", "a counter that counts less than this still proves a most"),
    ("reach", "Trust-floor", "sum += self.least(slot) as u128;", "sum = self.least(slot) as u128;", "only the last gap counts"),
    ("reach", "Trust-ceiling", "Some(most) => sum += most as u128", "Some(most) => sum = most as u128", "only the last gap can count"),
    ("posts", "Period-covers", "self.after < at", "self.after <= at", "a deal at the edge counts in two periods"),
    ("posts", "Period-covers", "at <= self.until", "at < self.until", "a deal at the edge counts in no period"),
    ("range", "Range-judge", "return Verdict::Verified;", "return Verdict::Contradicted;", "a claim that always holds is contradicted"),
    ("range", "Range-judge", "return Verdict::Contradicted;", "return Verdict::Verified;", "a claim that never holds is verified"),
    ("range", "Range-judge", "if let Some(_) = before.differing(self)", "if let None = before.differing(self)", "bounded and undetermined are exchanged"),
    ("range", "Range-differing", "if high < edge { high } else { edge - 1 }", "if high < edge { high } else { edge }", "the amount below a bound is the bound"),
    ("range", "Range-differing", "return Some(if edge < low { low } else { edge + 1 }),", "return Some(if edge < low { low } else { edge }),",
     "the amount above a bound is the bound"),
    ("range", "Range-agreeing", "if low <= high { Some(low) }", "if low < high { Some(low) }", "a range of one amount agrees with nothing"),
    ("range", "Range-plus", "joined(self.high, other.high)", "joined(self.high, other.low)", "the highest sum takes the lowest private part"),
    ("range", "Range-meet", "between(highest(self.low, other.low)", "between(lowest(self.low, other.low)", "two sources give the wider range"),
    ("judge", "Files-judge", "Found { verdict, range, agrees, differs }", "Found { verdict, range, agrees: differs, differs: agrees }",
     "the two histories are exchanged"),
    ("judge", "Files-judge", "if trouble.flaw.is_conflict() { Outcome::Clash(trouble) } else { Outcome::Refused(trouble) }",
     "Outcome::Refused(trouble)", "a conflict looks like a bad file"),
    ("judge", "Files-judge", "        let within = claim.within();\n",
     "        let within = claim.within();\n        if let None = claim.private {\n"
     "            return Outcome::Refused(Trouble { spot: Spot::Whole, flaw: Flaw::TooLarge });\n        }\n",
     "good files are refused as too large"),
    ("judge", "Files-range", "if list.metric <= last {", "if list.metric <= last || list.posts.is_empty() {",
     "a list without entries is out of order"),
    ("judge", "Files-range", "        if let Some(trouble) = unsorted(&self.pilots) {\n            return Err(trouble);\n        }\n", "",
     "files out of order are judged"),
    ("judge", "Trust-range", "self.ceiling(highs)", "self.ceiling(lows)", "the most is the one for the moments that allow the least"),
    ("dates", "Period-date", "until < two + slack { last }", "until + 1 < two + slack { last }", "a file that may be from after the period is dated inside it"),
    ("dates", "Period-date", "if after + slack <= one &&", "if after + slack < one &&", "a file that opens the period hides what follows"),
    ("dates", "Period-date", "(after + 2 - slack) as u64", "(after + 1 - slack) as u64", "a file is dated too early to hold work of the period"),
    ("dates", "Files-period", "until as u128 <= after as u128 + 2", "until as u128 <= after as u128 + 1", "two histories disagree about a period of two moments"),
    ("looks", "Look-mark", "if since <= self.sure { self.sure } else if since <= self.last { since }", "if since <= self.last { since }",
     "a file is dated before its stretch"),
    ("looks", "Look-before_join", "{ since - 1 }", "{ since }", "a pilot is away on the day of joining"),
    ("looks", "Look-begins", "Some(since) => self.mark(since)", "Some(_) => self.sure", "a file is dated before a pilot in it joined"),
    ("looks", "Look-ends", "if same(self.since, later) { self.last } else { Look { sure: self.begins(), ..self }.before_join(later) }", "self.last",
     "a file is dated after a pilot joined whom it does not show"),
    ("looks", "Look-gap", "=> 2, _ => 1", "=> 1, _ => 1", "two files leave no moment between them"),
    ("looks", "Looks-touching", "|| look.last < look.sure", "", "a file is made after the last moment that it can be from"),
    ("looks", "unsorted", "least = who as u128 + 1;", "least = who as u128;", "a pilot comes twice"),
]


def sample():
    draw = random.Random("sample")
    calls = []
    for _ in range(4000):
        files, period = some_evidence(draw), some_evidence(draw)[1]
        pilots = [[who, some_looks(draw, some_life(draw))] for who in sorted(draw.choices(range(9), k=2))]
        if draw.random() < 0.1:
            draw.choice(pilots)[1][-1][:2] = draw.choices(range(HORIZON), k=2)
        calls += [[files, some_claim(draw)], [[1, period, SURE, pilots, []], some_claim(draw)]]
    return calls


def refusals(folder, text):
    found = defaultdict(set)
    for error in re.split(r"^(?=error: )", text, flags=re.M)[1:]:
        if open_goals := re.match(r"error: `([\w-]+)` has goals", error):
            found[open_goals[1]] |= set(re.findall(r"^    goal ([\w-]+), line", error, re.M))
        for file, line in re.findall(r"^ +--> \S*/proofs/(\w+)\.antt:(\d+)", error, re.M):
            above = (folder / f"crates/judge/proofs/{file}.antt").read_text().splitlines()[:int(line)]
            answer = next(row[1] for text in reversed(above) if (row := re.match(r"pub ([\w-]+-(?:returns|loop|call)[\w-]*) ", text)))
            function, goal = re.match(r"(.*?)-((?:returns|loop|call).*)", answer).groups()
            found[function].add(goal)
    return found


def rounds(bugs):
    turns = []
    for bug in bugs:
        free = next((turn for turn in turns if all(bug[:2] != other[:2] for other in turn)), None)
        turns.append([bug]) if free is None else free.append(bug)
    return turns


def planted(only):
    failed = 0
    bugs = [bug for bug in BUGS if f"{bug[0]}-{bug[1]}".startswith(only)]
    with tempfile.TemporaryDirectory() as home:
        folder = workshop(home, "judge-planted")
        source = folder / "crates/judge/src"
        clean = {path: path.read_text() for path in source.glob("*.rt")}

        def plant(bugs):
            for path, text in clean.items():
                path.write_text(text)
            for module, function, right, wrong, _ in bugs:
                text = (source / f"{module}.rt").read_text()
                if text.count(right) != 1:
                    sys.exit(f"{module}-{function} does not hold {right!r} once")
                (source / f"{module}.rt").write_text(text.replace(right, wrong))

        def told():
            fine, _, wrong = run(folder, "tc", "build")
            return given(folder, sample()) if fine else sys.exit(wrong)

        fine, *text = run(folder, "tc", "trial", "judge")
        if not fine:
            sys.exit("The crate is not proven as it stands\n" + "".join(text))
        right = told()
        for turn in rounds(bugs):
            plant(turn)
            _, *text = run(folder, "tc", "trial", "judge")
            found = refusals(folder, "".join(text))
            for bug in turn:
                name = f"{bug[0]}-impl-{bug[1]}" if "-" in bug[1] else f"{bug[0]}-{bug[1]}"
                goals = found.pop(name, set())
                plant([bug])
                changed = sum(one != other for one, other in zip(right, told(), strict=True))
                good = goals and changed
                failed += not good
                print(f"{'refused' if goals else 'NOT REFUSED'}, changes {changed} answers  {name}: {bug[4]}  [{', '.join(sorted(goals))}]", flush=True)
            if found:
                failed += 1
                print(f"Also refused: {dict(found)}")
    print(f"{len(bugs)} bugs planted, {failed} not refused or not seen")
    return failed


if __name__ == "__main__":
    if sys.argv[1:2] == ["--planted"]:
        sys.exit(bool(planted("".join(sys.argv[2:]).removeprefix("--only="))))
    with tempfile.TemporaryDirectory() as home:
        if Path(*sys.argv[1:2]).is_file():
            PLACE, PROGRAM = Path(home), [str(Path(sys.argv.pop(1)).resolve())]
        else:
            PLACE, PROGRAM = workshop(home, "judge-probe"), ["gaiap"]
            fine, told, wrong = run(PLACE, "tc", "build")
            if not fine:
                sys.exit(told + wrong)
        unittest.main()
