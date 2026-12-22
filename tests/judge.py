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
            return "joined-after-the-roster"
        return "counter-fell" if self.moment(states, at, [(at, None, since)]) else "joined-but-not-shown-earlier"

    def first_wrong(self, sights):
        states = self.start
        for at in range(self.horizon + 1):
            here = [sight for sight in sights if sight[0] == at]
            if not self.moment(states, at, here):
                return self.reason(states, *here), at
            states = self.moment(states, at, here)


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


def blamed(evidence):
    _, period, trust, rows, lists = evidence
    shown = max((count for _, sights in rows for _, count, _ in sights if count is not None), default=0)
    for who, sights in rows:
        if wrong := search(tuple(period), HORIZON, shown, CAP).first_wrong(sights):
            return [wrong[0], ["reading", who, wrong[1]]]
    for size, (name, _, _) in enumerate(lists, 1):
        if not claimed_under([*evidence[:4], lists[:size]])(trust, [one for _, one, _ in lists[:size]]):
            return ["sources-disagree", ["list", name]]
    return ["sources-disagree", ["whole"]]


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


def given(folder, calls, program=("gaiap",)):
    path = folder / "calls.ndjson"
    path.write_text("".join(json.dumps(call, separators=(",", ":")) + "\n" for call in calls))
    fine, told, wrong = run(folder, *program, "judge", str(path))
    if not fine:
        raise AssertionError(wrong)
    return [json.loads(line) for line in told.splitlines()]


def answers(calls):
    return given(PLACE, calls, PROGRAM)


def whos(evidence):
    listed = [who for who, _ in evidence[3]]
    return [*listed, max(listed, default=-1) + 1]


def ends(amounts, cap):
    low, high = (amounts & -amounts).bit_length() - 1, amounts.bit_length() - 1
    if amounts != (1 << high + 1) - (1 << low):
        raise AssertionError(f"The search leaves a gap in {amounts:b}")
    return [low, None if high == cap else high]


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


def fitting(sights, complete):
    listed = {None, *(since for _, _, since in sights)}
    counts = [count for _, count, _ in sights if count is not None]
    return [stay for stay in every_stay(HORIZON) if counts == sorted(counts) and all(stay[at] == since for at, _, since in sights)
            and (not complete or listed.issuperset(stay))]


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
                expected.append(known[mask] or [[reason, ["reading", 7, row[-1][0]]]] * 8)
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
            self.assertEqual([answer["support"], answer["flaw"], answer["spot"]], ["disputed", *blamed(evidence)])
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
                if ruled["verdict"] == "undetermined":
                    self.assertEqual(left, trusts)
                for place, one in enumerate(left):
                    for flag in range(3):
                        if one[flag] and ruled["verdict"] != "undetermined":
                            fewer = [[*row] for row in left]
                            fewer[place][flag] = False
                            self.assertNotEqual(outcome(fewer), outcome(trusts))
                seen[judged["verdict"]] += 1
        self.assertEqual(len(seen), 5)
        self.assertGreater(min(seen.values()), 300)

    def test_files_that_no_rule_can_read(self):
        whole, sure = [10, 20, 0], [True, True, True]
        sights = [[8, 100, 0], [22, 150, 0]]
        large = [["part", "cash", [LIMIT, LIMIT], [None, None], [0, 0]], [[2, [True, True, False], [[1, 12, 5]]]]]
        cases = [
            ([1, whole, sure, [[3, sights], [1, sights]], []], ["plain", [0, 0]], "out-of-order", ["pilot", 1]),
            ([1, whole, sure, [[3, sights], [3, sights]], []], ["plain", [0, 0]], "out-of-order", ["pilot", 3]),
            ([1, whole, sure, [[3, sights[::-1]]], []], ["plain", [0, 0]], "out-of-order", ["reading", 3, 8]),
            ([1, whole, sure, [[3, sights[:1] * 2]], []], ["plain", [0, 0]], "out-of-order", ["reading", 3, 8]),
            ([1, whole, sure, [[WORD - 1, sights]], []], ["plain", [0, 0]], "too-large", ["pilot", WORD - 1]),
            ([1, whole, sure, [], [[2, sure, []], [2, sure, []]]], ["plain", [0, 0]], "out-of-order", ["list", 2]),
            ([1, whole, sure, [], [[1, sure, []]]], ["plain", [0, 0]], "out-of-order", ["list", 1]),
            ([1, whole, TRUSTS[0], [], large[1]], large[0], "too-large", ["whole"]),
        ]
        for (evidence, claim, flaw, spot), answer in zip(cases, answers(["rule", *case[:2], [], 0] for case in cases), strict=True):
            with self.subTest(evidence=evidence, claim=claim):
                self.assertEqual([answer[key] for key in ("verdict", "flaw", "spot", "rests", "support")], [None, flaw, spot, [], "missing"])

    def test_names_are_told_apart(self):
        names = answers([["names"]])[0]
        self.assertEqual(names["verdicts"], ["verified", "contradicted", "bounded", "undetermined", "conflict"])
        self.assertEqual(names["presences"], ["always", "sometimes", "never"])
        self.assertEqual([kind for kind, _, _ in names["kinds"]], list(POSSIBLE))
        words = [name for name, _ in names["premises"]] + names["flaws"]
        for group in (words, [meaning for _, meaning in names["premises"]], [fact for _, *facts in names["kinds"] for fact in facts]):
            self.assertEqual(len(group), len(set(group)))
        self.assertEqual((len(names["premises"]), len(names["flaws"])), (13, 6))
        self.assertTrue(all(re.fullmatch("[a-z]+(-[a-z]+)+", word) for word in words))


def stretches(horizon, most, first=0):
    yield ()
    if most:
        for sure, last in combinations(range(first, horizon + 2), 2):
            for rest in stretches(horizon, most - 1, last + 1):
                yield (sure, last - 1), *rest


def every_moment(looks):
    for moments in product(*(range(sure, last + 1) for sure, last, _, _ in looks)):
        yield tuple((at, count, since) for at, (_, _, count, since) in zip(moments, looks))


def some_looks(draw, life):
    looks, first = [], draw.randrange(4)
    while first <= HORIZON:
        last = min(HORIZON, first + draw.choice([0, 1, 1, 2, 3]))
        _, count, stay = life[draw.randrange(first, last + 1)]
        looks.append([first, last, count if draw.random() < 0.7 else None, stay])
        first = last + draw.choice([2, 2, 3, 4])
    return looks


class Stretches(unittest.TestCase):
    def test_every_pair_of_stretches(self):
        seen = Counter()
        for period in [(0, 2, 0), (1, 3, 0), (1, 3, 1), (3, 4, 0), (2, 2, 0)]:
            here = Search(period, 5, 2, 5)
            stranger, masks = here.row([]), {row: mask for row, mask, _ in here.every_row(2)}
            rows = [tuple((sure, last, *fact) for (sure, last), fact in zip(spans, facts)) for spans in stretches(5, 2)
                    for facts in product(*(product((None, 0, 1, 2), (None, *range(last + 2))) for _, last in spans))]
            read = answers(["read", 1, period, TRUSTS[0], [[7, row]]] for row in rows)
            for row, evidence, answer in zip(rows, read, answers(["ranges", evidence] for evidence in read), strict=True):
                mask = either(masks.get(exact, 0) for exact in every_moment(row))
                for code, found in enumerate(answer):
                    amounts = here.amounts(mask, code) if code & ROSTER else added(
                        here.amounts(stranger, code), here.amounts(mask, code), here.lane)
                    kind = "conflict" if not amounts else "exact" if evidence[1] == list(period) else "careful"
                    if (kind == "conflict") != isinstance(found[0], str) or kind == "exact" and found != ends(amounts, 5) or (
                            kind == "careful" and not all(holds(found, amount) for amount in members_of(amounts))):
                        self.fail(f"{row} in {period} under {TRUSTS[code]} is {kind} and gives {found}")
                    seen[kind] += 1
        self.assertGreater(min(seen.values()), 20000)

    def test_pilots_in_one_file(self):
        draw, cases = random.Random("files"), []
        for _ in range(1500):
            lives, files, first = [some_life(draw) for _ in range(draw.randrange(2, 4))], [], draw.randrange(4)
            while first <= HORIZON:
                last = min(HORIZON, first + draw.randrange(4))
                made = draw.randrange(first, last + 1)
                shown = [life[made][1:] for life in lives]
                files.append((max(first, *(since or 0 for _, since in shown)), last, shown))
                first = last + draw.choice([2, 2, 3, 4])
            after = draw.randrange(5)
            cases.append(([after, draw.randrange(after, HORIZON + 1), 0], [True, True, draw.random() < 0.6], files))
        read = answers(["read", 1, period, trust, [[who, [[sure, last, *shown[who]] for sure, last, shown in files]] for who in range(len(files[0][2]))]]
                       for period, trust, files in cases)
        moments = [list(product(*(range(sure, last + 1) for sure, last, _ in files))) for _, _, files in cases]
        exact = iter(answers(["ranges", [1, period, trust, [[who, [[at, *shown[who]] for at, (_, _, shown) in zip(times, files)]] for who in range(len(files[0][2]))], []]]
                             for (period, trust, files), every in zip(cases, moments) for times in every))
        seen = Counter()
        for (period, trust, files), every, evidence, answer in zip(cases, moments, read, answers(["ranges", evidence] for evidence in read), strict=True):
            ranges = [next(exact)[code_of(trust)] for _ in every]
            low, high = zip(*(one for one in ranges if not isinstance(one[0], str)))
            forced, found = [min(low), None if None in high else max(high)], answer[code_of(trust)]
            with self.subTest(period=period, files=files):
                self.assertTrue(found == forced if evidence[1] == period else found[0] <= forced[0] and (found[1] is None or None not in high and forced[1] <= found[1]))
            seen[evidence[1] == period, found == forced] += 1
        self.assertGreater(seen[True, True], 300)
        self.assertGreater(seen[False, True], 300)

    def test_who_was_a_member(self):
        draw = random.Random("rolls")
        cases = []
        for _ in range(4000):
            looks = some_looks(draw, some_life(draw))
            if draw.random() < 0.3:
                draw.choice(looks)[3] = draw.choice([None, *range(HORIZON + 2)])
            cases.append((draw.random() < 0.6, [[sure, last, None, since] for sure, last, _, since in looks]))
        rolls = answers(["rosters", [0, HORIZON, 0], complete, [[7, looks]]] for complete, looks in cases)
        moments = [[7, at, 1] for at in range(HORIZON + 1)]
        fits, seen = lru_cache(None)(fitting), Counter()
        for (complete, looks), answer in zip(cases, answers(["members", evidence, moments] for evidence in rolls), strict=True):
            stays = {stay for exact in every_moment(looks) for stay in fits(exact, complete)}
            with self.subTest(complete=complete, looks=looks):
                if not stays:
                    self.assertIn(answer["flaw"], ("joined-after-the-roster", "joined-but-not-shown-earlier"))
                    seen["conflict"] += 1
                    continue
                known = [{stay[at] is not None for stay in stays} for _, at, _ in moments]
                self.assertEqual(answer, ["sometimes" if len(one) > 1 else "always" if True in one else "never" for one in known])
                seen.update(answer)
        self.assertGreater(min(seen.values()), 300)

    def test_what_really_happened(self):
        draw = random.Random("lives")
        cases = []
        for _ in range(4000):
            lives = [some_life(draw) for _ in range(draw.randrange(1, 4))]
            pilots = [[who, some_looks(draw, life)] for who, life in enumerate(lives)]
            complete = all(stay in (None, *(since for _, _, _, since in looks)) for life, (_, looks) in zip(lives, pilots) for _, _, stay in life)
            deals = [[who, at, count - before] for who, life in enumerate(lives)
                     for (at, count, stay), (_, before, _) in zip(life, [(0, 0, None), *life]) if stay is not None]
            after = draw.randrange(5)
            period = [after, draw.randrange(after, HORIZON + 1), 0]
            lists = [[2, [draw.random() < 0.5 for _ in range(2)] + [False], deals]] if draw.random() < 0.3 else []
            cases.append((lives, pilots, complete, period, lists, sum(amount for _, at, amount in deals if in_period(period, at))))
        read = answers(["read", 1, period, [True, True, complete], pilots] for _, pilots, complete, period, _, _ in cases)
        said = answers(["judge", [*evidence[:4], lists], ["plain", [truth, truth]], [], 0] for evidence, (*_, lists, truth) in zip(read, cases))
        rolls = answers(["rosters", period, complete, pilots] for _, pilots, complete, period, _, _ in cases)
        moments = [[[who, at, 1] for who in range(len(case[0])) for at in range(HORIZON + 1)] for case in cases]
        there = answers(["members", evidence, posts] for evidence, posts in zip(rolls, moments))
        seen = Counter()
        for (lives, *_, truth), answer, posts, present in zip(cases, said, moments, there, strict=True):
            self.assertIn(answer["verdict"], ("verified", "bounded", "undetermined"))
            self.assertTrue(holds(answer["range"], truth))
            seen[answer["verdict"]] += 1
            for (who, at, _), told in zip(posts, present, strict=True):
                self.assertNotEqual(told, "never" if lives[who][at][2] is not None else "always")
        self.assertGreater(min(seen.values()), 200)

    def test_files_that_no_rule_can_read(self):
        whole, sure = [10, 20, 0], [True, True, True]
        one = [[8, 10, 100, 0], [12, 14, 150, 0]]
        cases = [
            (whole, [[3, one], [1, one]], ["out-of-order", ["pilot", 1]]),
            (whole, [[3, one], [3, one]], ["out-of-order", ["pilot", 3]]),
            (whole, [[3, one[::-1]]], ["out-of-order", ["reading", 3, 8]]),
            (whole, [[3, [[8, 11, 100, 0], one[1]]]], ["out-of-order", ["reading", 3, 12]]),
            (whole, [[3, [[8, 7, 100, 0]]]], ["out-of-order", ["reading", 3, 8]]),
            ([10, 20, WORD - 5], [[3, [[6, 11, 100, 0]]]], ["too-large", ["whole"]]),
            ([10, 20, WORD - 7], [[3, [[6, 11, 100, 0]]]], None),
            (whole, [[3, one]], None),
        ]
        for (period, pilots, wrong), read, roll in zip(
                cases, answers(["read", 1, period, sure, pilots] for period, pilots, _ in cases),
                answers(["rosters", period, True, pilots] for period, pilots, _ in cases), strict=True):
            with self.subTest(period=period, pilots=pilots):
                told = [[answer["flaw"], answer["spot"]] if isinstance(answer, dict) else None for answer in (read, roll)]
                self.assertEqual(told, [wrong, None if wrong == ["too-large", ["whole"]] else wrong])


class Members(unittest.TestCase):
    def test_who_was_a_member(self):
        draw = random.Random("members")
        cases = []
        for _ in range(4000):
            _, period, trust, rows, _ = some_evidence(draw)
            posts = [[draw.choice([draw.randrange(9), *(who for who, _ in rows)]), draw.randrange(HORIZON + 1), draw.randrange(1, 5)] for _ in range(5)]
            cases.append(([1, period, trust, rows, []], posts, draw.random() < 0.5))
        said = answers(call for evidence, posts, complete in cases for call in (
            ["members", evidence, posts], ["by_members", evidence, posts, complete], ["roster_premises", evidence],
            ["judge", evidence, ["plain", [0, 0]], [], 0]))
        later, seen, refused = [], Counter(), 0
        for number, (evidence, posts, complete) in enumerate(cases):
            present, lists, rests, judged = said[4 * number:4 * number + 4]
            _, period, trust, rows, _ = evidence
            self.assertEqual(rests, ["files-authentic", "joined-dates-true"] * bool(rows) + ["roster-complete"] * trust[2])
            stays = {who: fitting(dict(rows).get(who, []), trust[2]) for who in (*(who for who, _ in rows), *(who for who, _, _ in posts))}
            with self.subTest(evidence=evidence, posts=posts):
                if not all(stays.values()):
                    refused += 1
                    self.assertEqual(present, {key: judged[key] for key in ("flaw", "spot")})
                    self.assertEqual(lists, present)
                    continue
                known = [{stay[at] is not None for stay in stays[who]} for who, at, _ in posts]
                self.assertEqual(present, ["sometimes" if len(one) > 1 else "always" if True in one else "never" for one in known])
                seen.update(present)
                self.assertEqual(lists, [
                    [1, [True, False, False], [post for post, one in zip(posts, known) if one == {True}]],
                    [2, [False, complete, False], [post for post, one in zip(posts, known) if True in one]]])
                sums = [[sum(amount for one, at, amount in posts if one == who and in_period(period, at) and stay[at] is not None)
                         for stay in fits] for who, fits in stays.items()]
                later.append(([0, period, TRUSTS[0], [], lists], [sum(map(min, sums)), sum(map(max, sums)) if complete else None]))
        for (evidence, ends), answer in zip(later, answers(["judge", evidence, ["plain", [0, 0]], [], 0] for evidence, _ in later), strict=True):
            empty = evidence[1][0] == evidence[1][1]
            self.assertEqual(answer["range"], [0, 0] if empty else ends, evidence)
        self.assertGreater(refused, 100)
        self.assertGreater(min(seen[name] for name in ("always", "sometimes", "never")), 1000)

    def test_a_counter_read_without_a_roster(self):
        draw, cases = random.Random("blank"), []
        while len(cases) < 3000:
            life, complete, start = some_life(draw), draw.random() < 0.6, draw.randrange(5)
            sights = [[at, *life[at][1:]] for at in sorted(draw.sample(range(HORIZON + 1), draw.randrange(1, 5)))]
            blank = draw.randrange(len(sights))
            dates = {since for turn, (_, _, since) in enumerate(sights) if turn != blank}
            if not complete or dates.issuperset(stay for _, _, stay in life if stay is not None):
                cases.append(([start, draw.randrange(start, HORIZON + 1), 0], [True, True, complete], sights, blank, dates))

        def evidence(period, trust, sights, blank, fact):
            return [1, period, trust, [[7, [*sights[:blank], *fact, *sights[blank + 1:]]]], []]

        told = answers(["members", evidence(*case[:4], []), [[7, case[2][case[3]][0], 1]]] for case in cases)
        tried = [[since for since in (None, *range(sights[blank][0] + 1)) if since is None or not trust[2] or since in dates]
                 for _, trust, sights, blank, dates in cases]
        found = iter(answers(["ranges", evidence(*case[:4], [[*case[2][case[3]][:2], since]])] for case, facts in zip(cases, tried) for since in facts))
        seen = Counter()
        for (period, trust, sights, blank, _), facts, (answer,) in zip(cases, tried, told, strict=True):
            fits = [since for since in facts if not isinstance(next(found)[code_of(trust)][0], str)]
            with self.subTest(period=period, trust=trust, sights=sights, blank=blank):
                self.assertEqual(answer == "sometimes", len(fits) > 1)
                if answer != "sometimes":
                    self.assertEqual(fits, [sights[blank + 1][2] if answer == "always" else None])
            seen[answer] += 1
        self.assertGreater(min(seen.values()), 200)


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
                     if first[at][1] != second[at][1] or len({first[at][0], second[at][0]} - {None}) > 1]
            here = search((2, 4, 1), HORIZON, 4, 5)
            both = here.row(one + other)
            with self.subTest(one=one, other=other):
                if wrong:
                    clashes += 1
                    self.assertEqual(answer, {"flaw": "sources-disagree", "spot": ["reading", 7, wrong[0]]})
                    self.assertEqual(both, 0)
                else:
                    self.assertEqual([at for at, _, _ in answer], sorted(first.keys() | second.keys()))
                    self.assertEqual(here.row(answer), both)
        self.assertTrue(200 < clashes < 2000, clashes)


PAGE = ROOT / "docs/proofs/judge.md"
FLAGS = {"counter-counts-only-this": 0, "counter-counts-all-of-this": 1, "roster-complete": 2, "list-names-only-ours": 0, "list-complete": 1}


def cell(text):
    return text.replace("`", "").strip()


def amounts_of(text):
    fixed = {"anything": (None, None), "nothing": None, "none": None}
    low, high = r"(?:at least )?(-?\d+)", r"(-?\d+)"
    if text in fixed:
        return fixed[text]
    if found := re.fullmatch(rf"at most {high}", text):
        return None, int(found[1])
    if found := re.fullmatch(rf"{high} to {high}", text):
        return int(found[1]), int(found[2])
    found = int(re.fullmatch(low, text)[1])
    return found, None if text.startswith("at least") else found


def readings(text):
    found = [re.fullmatch(r"(\d+) at (\d+)(?: (away)| joined (\d+))?", part) for part in text.split(", ")]
    return [[int(one[2]), int(one[1]), None if one[3] else int(one[4] or 0)] for one in found]


def looks_of(text):
    found = [re.fullmatch(r"(\d+) at (\d+) to (\d+)(?: (away)| joined (\d+))?", part) for part in text.split(", ")]
    return [[int(one[2]), int(one[3]), int(one[1]), None if one[4] else int(one[5] or 0)] for one in found]


def entries(text):
    return [[1, int(at), int(amount)] for amount, at in (part.split(" at ") for part in text.split(", "))]


def spans(text):
    return re.findall("`([^`]+)`", text)


def granted(names):
    flags = [False, False, False]
    for name in names:
        flags[FLAGS[name]] = True
    return flags


def offered():
    found = {}
    for path in (ROOT / "crates/judge/src").glob("*.rt"):
        owner = ""
        for line in re.findall(r"^(?:impl .*|(?:    )?pub fn (?:(?!\{$|    \{$).*\n)*)", path.read_text(), re.M):
            if line.startswith("impl"):
                owner = line.split()[1] + "::"
                continue
            name, words = re.search(r"fn (\w+)\((.*?)\)(?: ->|\n)", line).groups()
            found[(owner if line.startswith(" ") else "") + name] = re.findall(r"(\w+):", words), "requires" in line
    return found


class Page(unittest.TestCase):
    text = PAGE.read_text() if PAGE.exists() else ""

    def rows(self, *head):
        for block in re.findall(r"(?:^\|.*\n)+", self.text, re.M):
            first, _, *rest = [[part.strip() for part in line.strip("|\n").split("|")] for line in block.splitlines()]
            if tuple(map(cell, first)) == head:
                return rest
        raise AssertionError(f"The page has no table {head}")

    def check(self, cases):
        given = answers(["judge", evidence, claim, [], 0] for evidence, claim, _, _ in cases)
        for (evidence, claim, name, allowed), answer in zip(cases, given, strict=True):
            with self.subTest(evidence=evidence, claim=claim):
                self.assertEqual(answer["verdict"], cell(name))
                self.assertEqual(answer.get("range"), None if amounts_of(allowed) is None else list(amounts_of(allowed)))
        return given

    def test_counters(self):
        whole = [True, True, True]
        cases = [([1, [10, 20, int(slack)], whole, [[1, readings(cell(row))]], []], ["plain", amounts_of(says)], name, allowed)
                 for row, slack, says, name, allowed, _ in self.rows("Readings", "Slack", "Says", "Verdict", "The files allow", "Why")]
        cases += [([1, [10, 20, 0], whole, [[who, readings(row)] for who, row in enumerate(spans(rows))], []], ["plain", amounts_of(says)], name, allowed)
                  for rows, says, name, allowed in self.rows("Pilots", "Says", "Verdict", "The files allow")]
        cases += [([1, [10, 20, 0], [name not in spans(missing) for name in list(FLAGS)[:3]], [[1, readings("100 at 10, 150 at 20")]], []],
                   ["plain", [50, 50]], name, allowed)
                  for missing, name, allowed in self.rows("Not granted", "Verdict", "The files allow")]
        self.assertGreater(len(cases), 20)
        self.check(cases)

    def test_lists_and_derived_amounts(self):
        bare, period = [False, False, False], [10, 20, 0]
        cases = [([1, period, bare, [], [[2, granted(spans(names)), entries(cell(shown))]]], ["plain", amounts_of(says)], name, allowed)
                 for shown, names, says, name, allowed in self.rows("The list shows", "Granted", "Says", "Verdict", "The files allow")]
        cases += [([1, period, [True, True, True], [[1, readings(cell(row))]], [[2, [False, True, False], entries(cell(shown))]]],
                   ["plain", amounts_of(says)], name, allowed)
                  for row, shown, says, name, allowed in self.rows("Counter", "A list that is complete", "Says", "Verdict", "The files allow")]
        cases += [([1, period, bare, [], [[2, [True, True, False], [[1, 12, int(income)]]]]], ["net", amounts_of(costs), amounts_of(says)], name, allowed)
                  for income, costs, says, name, allowed in self.rows("Public income", "Private costs", "Says", "Verdict", "The files allow")]
        cases += [([1, period, bare, [], [[name, trust, [[1, 20, int(amount)]]] for name, trust, amount in (
                       (2, [True, False, False], treasury), (3, [False, True, False], wealth)) if amount]], ["plain", amounts_of(says)], verdict, allowed)
                  for treasury, wealth, says, verdict, allowed in self.rows(
                      "Treasury", "Wealth less goods, facilities and ships", "All cash", "Verdict", "The files allow")]
        self.assertGreater(len(cases), 14)
        self.check(cases)
        priced = [("times", *row[:3]) for row in self.rows("Quantity", "Price", "Value", "Proof")]
        priced += [("per", *row[:3]) for row in self.rows("Value", "Price", "Whole units", "Proof")]
        for (call, one, price, other), answer in zip(priced, answers([call, amounts_of(one), int(price)] for call, one, price, _ in priced), strict=True):
            self.assertEqual(answer, None if amounts_of(other) is None else list(amounts_of(other)))

    def test_members(self):
        moments, deals, shown = [5, 15, 22], [], {True: [], False: []}
        for who, *rosters, at_five, at_fifteen, at_last, deal in self.rows("Pilot", "Roster at 8", "Roster at 22", "At 5", "At 15", "At 22", "A deal at 15"):
            complete = "without" not in who
            number = int(re.search(r"pilot-(\d)", who)[1])
            sights = [[at, None, None if told == "away" else int(told.removeprefix("joined "))] for at, told in zip((8, 22), rosters)]
            shown[complete].append((number, sights, [cell(told) for told in (at_five, at_fifteen, at_last)]))
            if complete:
                deals.append([number, 15, int(deal)])
        for complete, rows in shown.items():
            evidence = [1, [10, 20, 0], [False, False, complete], [[number, sights] for number, sights, _ in shown[True]], []]
            for (number, _, told), answer in zip(rows, answers(["members", evidence, [[number, at, 1] for at in moments]] for number, _, _ in rows), strict=True):
                self.assertEqual(answer, told)
            lists = answers([["by_members", evidence, deals, True]])[0]
            found = answers([["judge", [0, [10, 20, 0], [False, False, False], [], lists], ["plain", [0, 0]], [], 0]])[0]["range"]
            low, high, _ = next(row[1:] for row in self.rows("Rosters", "Members dealt at least", "At most", "Proof") if row[0] == ("complete" if complete else "not complete"))
            self.assertEqual(found, [int(low), int(high)])

    def test_files_made_at_an_unknown_moment(self):
        period, whole = [10, 20, 0], [True, True, True]
        rows = self.rows("Files", "Says", "Verdict", "The files allow", "Why")
        pilots = [looks_of(cell(row[0])) for row in rows]
        read = answers(["read", 1, period, whole, [[1, looks]]] for looks in pilots)
        self.check([(evidence, ["plain", amounts_of(says)], name, allowed) for evidence, (_, says, name, allowed, _) in zip(read, rows, strict=True)])
        for looks, evidence, (*_, allowed, why) in zip(pilots, read, rows, strict=True):
            with self.subTest(looks=looks):
                exact = answers(["ranges", [1, period, whole, [[1, [list(sight) for sight in moments]]], []]] for moments in every_moment(looks))
                low, high = zip(*(answer[code_of(whole)] for answer in exact if not isinstance(answer[code_of(whole)][0], str)))
                forced = re.search(r"the files allow (.+)\.", why)
                self.assertEqual((min(low), max(high)), amounts_of(forced[1] if forced else allowed))
                if "for the moments" in why:
                    self.assertEqual([at for at, _, _ in evidence[3][0][1]], [int(at) for at in re.findall(r"\d+", why.split("for the moments")[1])])
        for _, first, second, *told in self.rows("Pilot", "Roster at 8 to 10", "Roster at 22 to 24", "At 8", "At 9", "At 15", "At 24"):
            looks = [[*stretch, None, None if shown == "away" else int(shown.removeprefix("joined "))]
                     for stretch, shown in zip(((8, 10), (22, 24)), (first, second))]
            evidence = answers([["rosters", period, True, [[1, looks]]]])[0]
            self.assertEqual(answers([["members", evidence, [[1, at, 1] for at in (8, 9, 15, 24)]]])[0], [cell(one) for one in told])

    def test_claims_that_no_file_settles(self):
        def secret(text):
            return None if text == "nothing private" else text.rsplit(" ", 1)

        rows = self.rows("Claim", "Kind", "The files show", "Says", "It holds with", "It fails with")
        self.assertEqual([cell(kind) for _, kind, *_ in rows], list(POSSIBLE))
        calls = [["rule", [1, [10, 20, 0], [False, False, False], [], [[2, [True, True, False], [[1, 12, int(shown)]]]] if shown else []],
                  ["hidden", cell(kind), amounts_of(says)], [], 0] for _, kind, shown, says, _, _ in rows]
        for (_, kind, shown, says, first, second), answer in zip(rows, answers(calls), strict=True):
            with self.subTest(kind=kind):
                self.assertEqual((answer["verdict"], answer["rests"]), ("undetermined", []))
                self.assertEqual(answer["agrees"]["amount"], int(says))
                self.assertNotEqual(answer["differs"]["amount"], int(says))
                for story, told in (("agrees", first), ("differs", second)):
                    found = answer[story]["secret"]
                    self.assertEqual(found and [found[1], str(found[3])], secret(told))

    def test_shares_of_a_line(self):
        head = ("Line of 100", "The files allow", "verified", "bounded", "undetermined", "contradicted")
        *parts, rest, total = self.rows(*head)
        items = [[int(stated), amounts_of(allowed)] for stated, allowed, *_ in parts]
        answer = answers([["cover", 100, items]])[0]
        self.assertEqual([str(answer[name]) for name in head[2:]], total[2:])
        for part in parts:
            alone = answers([["cover", int(part[0]), [[int(part[0]), amounts_of(part[1])]]]])[0]
            self.assertEqual([str(alone[name]) for name in head[2:]], part[2:])
        self.assertEqual(rest[2:], ["0", "0", str(100 - sum(stated for stated, _ in items)), "0"])

    def test_every_name_is_the_printed_one(self):
        names = answers([["names"]])[0]
        self.assertEqual([cell(row[0]) for row in self.rows("Verdict", "Among the histories that show exactly these files, the claim")], names["verdicts"])
        self.assertEqual([[cell(name), told] for name, told, _ in self.rows("Name", "It says", "Needed for")], names["premises"])
        self.assertEqual([cell(row[0]) for row in self.rows("Printed", "It says", "Then")], names["flaws"])
        self.assertEqual([cell(row[0]) for row in self.rows("Answer", "When", "Proven")], ["always", "never", "sometimes"])
        known = {name for name, _ in names["premises"]} | set(names["flaws"]) | {"pilot-1", "pilot-2", "pilot-3"}
        self.assertEqual(set(re.findall("`([a-z]+(?:-[a-z0-9]+)+)`", self.text)) - known, set())

    def test_every_proof_named_exists(self):
        theorems = set(re.findall(r"`([A-Z]\w+)\.([\w-]+)`", self.text))
        self.assertGreater(len(theorems), 30)
        for module, theorem in theorems:
            with self.subTest(theorem=f"{module}.{theorem}"):
                self.assertRegex((ROOT / f"crates/judge/specs/Theorems/{module}.antt").read_text(), rf"(?m)^pub {re.escape(theorem)} :")
        source = "\n".join(path.read_text() for path in (ROOT / "crates/judge/src").glob("*.rt"))
        for function, clause in set(re.findall(r"`([a-z]\w*)\.([a-z]\w*)`", self.text)):
            with self.subTest(clause=f"{function}.{clause}"):
                contracts = re.findall(rf"pub fn {function}\(.*\n((?:(?!\s*\{{\n).*\n)*)", source)
                self.assertTrue(any(re.search(rf"ensures {clause} \{{", contract) for contract in contracts))

    def test_every_function_named_is_offered(self):
        functions = offered()
        self.assertEqual([name for name, (_, asks) in functions.items() if asks], [])
        for call, _ in self.rows("Call", "Answer"):
            name, words = re.fullmatch(r"`([\w:]+)\((.*)\)`", call).groups()
            self.assertEqual(functions[name][0], [word for word in words.split(", ") if word], name)

    def test_every_link_lands(self):
        headings = {re.sub(r"[^\w\s-]", "", title.lower()).replace(" ", "-") for title in re.findall(r"^#+ (.+)$", self.text, re.M)}
        links = re.findall(r"\]\(([^)#]*)(?:#([^)]*))?\)", self.text)
        self.assertGreater(len(links), 5)
        for file, anchor in links:
            with self.subTest(file=file, anchor=anchor):
                self.assertTrue((ROOT / "docs/proofs" / file).exists())
                self.assertTrue(file or anchor in headings)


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
    ("reach", "fill", "Some(_) => if claimed <= rise { claimed } else { rise }", "Some(_) => rise", "a history that is printed breaks its own premise"),
    ("posts", "Period-covers", "self.after < at", "self.after <= at", "a deal at the edge counts in two periods"),
    ("posts", "Period-covers", "at <= self.until", "at < self.until", "a deal at the edge counts in no period"),
    ("seats", "Period-seated", "if joined <= at {", "if joined < at {", "a member is missing on the first day"),
    ("range", "Range-judge", "return Verdict::Verified;", "return Verdict::Contradicted;", "a claim that always holds is contradicted"),
    ("range", "Range-judge", "return Verdict::Contradicted;", "return Verdict::Verified;", "a claim that never holds is verified"),
    ("range", "Range-judge", "if let Some(_) = before.differing(self)", "if let None = before.differing(self)", "bounded and undetermined are exchanged"),
    ("range", "Range-differing", "if high < edge { high } else { edge - 1 }", "if high < edge { high } else { edge }", "the amount below a bound is the bound"),
    ("range", "Range-differing", "return Some(if edge < low { low } else { edge + 1 }),", "return Some(if edge < low { low } else { edge }),",
     "the amount above a bound is the bound"),
    ("range", "Range-agreeing", "if low <= high { Some(low) }", "if low < high { Some(low) }", "a range of one amount agrees with nothing"),
    ("range", "Range-plus", "joined(self.high, other.high)", "joined(self.high, other.low)", "the highest sum takes the lowest private part"),
    ("range", "Range-meet", "between(highest(self.low, other.low)", "between(lowest(self.low, other.low)", "two sources give the wider range"),
    ("evidence", "Evidence-judge", "Found { verdict, range, agrees, differs }", "Found { verdict, range, agrees: differs, differs: agrees }",
     "the two histories are exchanged"),
    ("evidence", "Evidence-judge", "if trouble.flaw.is_conflict() { Outcome::Clash(trouble) } else { Outcome::Refused(trouble) }",
     "Outcome::Refused(trouble)", "a conflict looks like a bad file"),
    ("evidence", "Evidence-judge", "        let within = claim.within();\n",
     "        let within = claim.within();\n        if within.holds(0) {\n"
     "            return Outcome::Refused(Trouble { spot: Spot::Whole, flaw: Flaw::TooLarge });\n        }\n",
     "good files are refused as too large"),
    ("evidence", "Evidence-range", "if list.metric <= last {", "if list.metric <= last || list.posts.is_empty() {",
     "a list without entries is out of order"),
    ("evidence", "Claim-secret", "adds: 0 < amount", "adds: amount < 0", "income and cost are exchanged"),
    ("claims", "Range-negated", "low: flipped(self.high), high: flipped(self.low)", "low: flipped(self.low), high: flipped(self.high)",
     "the least cost gives the least profit"),
    ("lean", "Evidence-ease", "if !first.alike(&self.judge(claim))", "if first.alike(&self.judge(claim))", "a premise that is needed is dropped"),
    ("lean", "Outcome-alike", "(!one.verdict.same(Verdict::Bounded) || one.range.same(other.range))", "true", "a bound widens unseen"),
    ("premises", "Evidence-premises", "        keep(&mut out, lists, Premise::SameAmount);\n", "", "a premise in use is not printed"),
    ("premises", "Evidence-roster_premises",
     "Premise::JoinedDates);\n        keep(&mut out, self.trust.roster_complete, Premise::RosterComplete);\n", "Premise::JoinedDates);\n",
     "an answer about members hides that the rosters are complete"),
    ("premises", "Evidence-rests", "Verdict::Undetermined => Vec::new()", "Verdict::Bounded => Vec::new()", "a bound rests on nothing"),
    ("coverage", "Cover-split", "contradicted: size - possible", "contradicted: 0", "a share that never holds is dropped"),
    ("coverage", "Cover-add_up", "        cover.undetermined += left;\n", "", "the part of a line that no claim covers is dropped"),
    ("coverage", "Cover-add_up", "0 < sized(!down, item.stated) || left < size", "left < size", "a part against the line is taken as nothing"),
    ("looks", "astride", "<= edge as u128 + slack + 1", "<= edge as u128 + slack", "an act that moves before its file crosses the edge unseen"),
    ("looks", "astride", "(edge as u128) < look.last as u128 + slack", "(edge as u128) + 1 < look.last as u128 + slack",
     "an act at the end of a stretch crosses the edge unseen"),
    ("looks", "larger", "if one <= other { other } else { one }", "other", "only the last stretch widens the slack"),
    ("looks", "Look-mark", "if since <= self.sure { self.sure } else if since <= self.last { since }", "if since <= self.last { since }",
     "a file is dated before its stretch"),
    ("looks", "Look-sight", "None => self.sure,", "None => self.last,", "a pilot who joins in the stretch was away until its end"),
    ("looks", "Look-reach", "self.last as u128 - self.sure as u128 + 1", "self.last as u128 - self.sure as u128", "the slack is too small by one"),
    ("looks", "Look-before_join", "{ since - 1 }", "{ since }", "a pilot is away on the day of joining"),
    ("looks", "Look-rolled", "if complete || at <= self.sure {", "if complete || at <= self.last {",
     "a pilot is surely away at the end of a stretch although rosters are missing"),
    ("looks", "Looks-touching", "look.last as u128 + 2", "look.last as u128 + 1", "two files leave no moment between them"),
    ("looks", "unsorted", "least = who as u128 + 1;", "least = who as u128;", "a pilot comes twice"),
    ("looks", "Evidence-read", "period.slack as u128 + most", "if most > 0 { most } else { period.slack as u128 }", "the slack of the books is forgotten"),
    ("members", "unseen", "None if complete", "None if !complete", "a pilot on no roster is no member although rosters are missing"),
    ("members", "Sight-presence", "since <= at", "since < at", "a pilot is no member on the day of joining"),
    ("members", "attending", "if at <= sight.at {", "if at < sight.at {", "a roster says nothing of its own moment"),
    ("members", "Evidence-by_members", "Presence::Sometimes => maybe.push(post)", "Presence::Sometimes => surely.push(post)",
     "an entry by a pilot who may have left is surely ours"),
    ("merge", "Sight-fused", " || !agree(self.count, other.count)", "", "two counts for one moment pass"),
    ("merge", "merged", "if x.at < y.at {", "if x.at <= y.at {", "one moment stands in the row twice"),
    ("products", "fewest", "((low as u128 - 1) / price as u128 + 1) as i128", "(low as u128 / price as u128) as i128", "the least quantity is rounded down"),
    ("products", "Range-times", "let low = match self.low { None => None,", "if price == 0 {\n            return None;\n        }\n        let low = match self.low { None => None,",
     "a price of nothing has no value"),
    ("products", "Post-sale", "if total as u128 != amount {", "if (total as u128) < amount {", "a total above quantity times price passes"),
]


def sample():
    draw = random.Random("sample")
    calls = []
    for _ in range(3000):
        evidence, life = some_evidence(draw), some_life(draw)
        calls.append([draw.choice(["judge", "rule"]), evidence, some_claim(draw), whos(evidence), HORIZON + 1])
        calls.append(["merged", 7, some_sights(draw, life, 0.2), some_sights(draw, life, 0.2)])
        posts = [[draw.randrange(9), draw.randrange(HORIZON + 1), 1] for _ in range(4)]
        calls += [["members", evidence, posts], ["by_members", evidence, posts, True], ["roster_premises", evidence]]
        items = [[draw.randrange(-2, 9), draw.choice([some_ends(draw), "disputed", "missing"])] for _ in range(draw.randrange(3))]
        calls.append(["cover", sum(stated for stated, _ in items) + draw.randrange(3), items])
        calls += [["per", some_ends(draw), draw.randrange(4)], ["times", some_ends(draw), draw.randrange(4)]]
        calls.append(["sale", draw.randrange(3), draw.randrange(3), draw.choice([None, 0, 1, 2, 4])])
        pilots = [[who, some_looks(draw, some_life(draw))] for who in sorted(draw.choices(range(9), k=2))]
        if draw.random() < 0.1:
            draw.choice(pilots)[1][-1][:2] = sorted(draw.choices(range(HORIZON), k=2))
        calls += [["read", *evidence[:3], pilots], ["rosters", evidence[1], draw.random() < 0.5, pilots]]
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
