"""Hold a program's arithmetic against Python integers, and check that proofs refuse planted bugs. Runs on the proven program and on GAIAP."""

from fractions import Fraction
import hashlib
from itertools import accumulate
import json
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
PROGRAM = None if sys.argv[1:2] == ["--planted"] else Path(sys.argv.pop(1)).resolve()
PROVEN = PROGRAM is None or PROGRAM.name == "proven"
WORD, SIGNED, BITS = (2**64, 2**127, 64) if PROVEN else (2**63, 2**63, 59)
WIDE = 2**128
EDGES = [0, 1, 2, 3, 2**31, 2**32 - 1, 2**32, 2**53 + 1, *([2**62, 2**63 - 1, 2**63, WORD - 2, WORD - 1] if PROVEN else [2**58])]
FINE, WHOLE, GRID, SLACK, SCALE = 3_600_000, 10**15, 10**9, 10**9, 10**18
WORDS = ("runs down", "slows", "stands", "lifted", "pushed", "turns")


def nearest(value):
    return (value + Fraction(1, 2)).__floor__()


def release(cost, stock, out):
    if stock == 0 or out > stock:
        return None
    return nearest(Fraction(cost * out, stock))


def scale(cost, stock, more):
    if stock == 0:
        return None
    part = nearest(Fraction(cost * more, stock))
    return part if part < WORD else None


def split(total, weights):
    whole = sum(weights)
    if whole == 0:
        return None
    ends = [0] + [nearest(Fraction(total * seen, whole)) for seen in accumulate(weights)]
    return [after - before for before, after in zip(ends, ends[1:])]


def clear(items, asked):
    ends = [0] + [min(asked, seen) for seen in accumulate(items)]
    return [[after - before for before, after in zip(ends, ends[1:])], asked - ends[-1]]


def gap(books, count):
    return [max(count - books, 0), max(books - count, 0)]


def sides(moves, count):
    into, out = [0] * count, [0] * count
    for amount, start, end in moves:
        if max(start, end) >= count:
            return None
        out[start] += amount
        into[end] += amount
    return into, out


def balances(moves, cells):
    both = sides(moves, len(cells))
    if both is None:
        return None
    closing = [opening + into - out for opening, into, out in zip(cells, *both)]
    return closing if all(-SIGNED <= amount < SIGNED for amount in closing) else None


def period(moves, since, until, cells):
    if since > until:
        return None
    opening = balances([rest for at, *rest in moves if at <= since], cells)
    closing = balances([rest for at, *rest in moves if at <= until], cells)
    if opening is None or closing is None:
        return None
    return [opening, *sides([rest for at, *rest in moves if since < at <= until], len(cells)), closing]


def gather(amounts, lines, count):
    if len(amounts) != len(lines) or any(line >= count for line in lines) or sum(map(abs, amounts)) >= SIGNED:
        return None
    return [sum(amount for amount, at in zip(amounts, lines) if at == line) for line in range(count)]


def rollup(direct, parents):
    if len(direct) != len(parents) or any(up > node for node, up in enumerate(parents)) or sum(map(abs, direct)) >= SIGNED:
        return None
    totals = [0] * len(direct)
    for node, amount in enumerate(direct):
        line = [node]
        while parents[line[-1]] != line[-1]:
            line.append(parents[line[-1]])
        for above in line:
            totals[above] += amount
    return totals


def up(whole, parts):
    return -(-whole // parts)


def plus(goods, good, more):
    return {**goods, good: goods.get(good, 0) + more}


def accept(sources, goods, target, units, runs, prices, scarce):
    runs, prices, scarce = ([int(one) for one in row] for row in (runs, prices, scarce))
    if len(runs) != len(sources):
        return None
    price = lambda row, good: row[good] if good < len(row) else 0
    spent, made, used = 0, {}, {}
    for (good, gives, costs, most, needs), run in zip(sources, runs):
        if most is not None and gives * run > most * WHOLE:
            return None
        spent, made = spent + costs * run, plus(made, good, gives * run)
        for need, wanted in needs:
            used = plus(used, need, wanted * run)
    given = min(max(made.get(target, 0) + SLACK - used.get(target, 0), 0) // WHOLE, units)
    used = plus(used, target, given * WHOLE)
    if any(wanted - SLACK > made.get(good, 0) for good, wanted in used.items()):
        return None

    def bound(row, grid, wanted):
        rents = 0
        for good, gives, costs, most, needs in sources:
            rent = max(price(row, good) * gives - costs * grid - sum(price(row, need) * units for need, units in needs), 0)
            if rent and most is None:
                return None
            rents += up(rent, gives) * most if rent else 0
        return max(price(row, target) * wanted - rents, 0)

    if given < units and not bound(scarce, 0, given + 1):
        return None
    least = bound(prices, GRID, given)
    if least is None:
        return None
    amount = up(least, FINE * GRID)
    return None if amount >= WORD or spent >= (amount + 1) * FINE * WHOLE else [amount, given]


def closes(received, paid, stock, lost, once, outside, put, out, credits, claims, debts, goods, back):
    return received - paid + stock - lost + once + outside == put + out + credits + claims + debts + goods - back


def share(put, left, savings):
    own = min(put, max(left, 0))
    saved = min(put - own, max(savings, 0))
    return [own, saved, put - own - saved]


def more(before, same, left, earned, worked, works):
    hours = int(Fraction(earned * (works - worked), worked)) if worked else 0
    return [hours, same - before - hours, left - same]


def verdict(known, left, before, growth, least, works, paid):
    if not known:
        return "unknown"
    steps = [left <= 0, left + least < before, left <= before + least, growth <= least or not works, not paid, True]
    return WORDS[steps.index(True)]


def payback(put, each):
    return up(put * 10_000, each) if each > 0 else None


def sha256(text):
    return hashlib.sha256(text.encode()).hexdigest()


def joined(left, right):
    sums = [int(a) + int(b) for a, b in zip(left[1:], right[1:])]
    if max(sums) >= WIDE:
        raise OverflowError
    packed = b"".join(bytes.fromhex(node[0]) + b"".join(int(one).to_bytes(16, "big") for one in node[1:]) for node in (left, right))
    return [hashlib.sha256(b"\x01" + packed).hexdigest(), *map(str, sums)]


def half(count):
    return 2 ** ((count - 1).bit_length() - 1)


def refusing(call):
    def tried(*args):
        try:
            return call(*args)
        except (OverflowError, LookupError):
            return None
    tried.__name__ = call.__name__
    return tried


@refusing
def root(leaves):
    if len(leaves) < 2:
        return leaves[0]
    size = half(len(leaves))
    return joined(root(leaves[:size]) or [][0], root(leaves[size:]) or [][0])


@refusing
def rebuild(count, opened, shut):
    opened, shut, before, seen = list(opened), list(shut), [], [0] * 5

    def read(start, size):
        nonlocal seen
        near = bool(opened) and opened[0][0] < start + size
        if near and size > 1:
            return joined(read(start, half(size)), read(start + half(size), size - half(size)))
        if near and opened[0][0] != start:
            raise LookupError
        node = opened.pop(0)[1] if near else shut.pop(0)
        if near:
            before.append(list(map(str, seen)))
        seen = [one + int(more) for one, more in zip(seen, node[1:])]
        if max(seen) >= WIDE:
            raise OverflowError
        return node

    whole = read(0, count) if count else [][0]
    return None if opened or shut else [whole, before]


@refusing
def grow(old, count, nodes):
    nodes = list(nodes)

    def read(old, count):
        if old == count:
            return [nodes.pop(0)] * 2
        size = half(count)
        if old <= size:
            before, after = read(old, size)
            return [before, joined(after, nodes.pop(0))]
        left = nodes.pop(0)
        return [joined(left, node) for node in read(old - size, count - size)]

    both = read(old, count) if 0 < old <= count else None
    return None if nodes else both


def sample(count, part, whole, miss, of):
    bad, taken, missed = up(count * part, whole), 0, SCALE
    while missed * of > miss * SCALE:
        missed, taken = up(missed * (count - taken - bad), count - taken), taken + 1
    return taken


def draw(seal, beacon, count, size):
    chosen = []
    for top in range(count - size, count) if size <= count else ():
        pick = int.from_bytes(hashlib.sha256(b"\x08" + bytes.fromhex(seal + beacon) + top.to_bytes(8, "big")).digest()[:16], "big") % (top + 1)
        chosen.append(top if pick in chosen else pick)
    return chosen if size <= count else None


SUMS = (release, scale, split, clear, gap, balances, period, gather, rollup)
KNOWN = {call.__name__: call for call in (*SUMS, accept, closes, share, more, verdict, payback, sha256, root, rebuild, grow, sample, draw)}

WORKED = [
    (["release", 5, 2, 1], 3),
    (["release", 2, 1, 1], 2),
    (["release", 1005, 10, 6], 603),
    (["release", 7, 0, 0], None),
    (["release", 7, 3, 4], None),
    (["release", WORD - 1, WORD - 1, WORD - 2], WORD - 2),
    (["scale", 5, 2, 3], 8),
    (["scale", 3000, 10, 25], 7500),
    (["scale", 7, 0, 3], None),
    (["scale", WORD - 1, 1, 2], None),
    (["scale", WORD - 1, 2, 2], WORD - 1),
    (["split", 1005, [6, 1, 1, 2]], [603, 101, 100, 201]),
    (["split", 48, [60, 4]], [45, 3]),
    (["split", 0, [3, 4]], [0, 0]),
    (["split", 9, [0, 0]], None),
    (["split", 9, []], None),
    (["split", WORD - 1, [WORD - 1, WORD - 1]], [2**63, 2**63 - 1]),
    (["clear", [5, 3, 9], 7], [[5, 2, 0], 0]),
    (["clear", [5, 3], 20], [[5, 3], 12]),
    (["gap", 100, 200], [100, 0]),
    (["gap", 200, 100], [0, 100]),
    (["balances", [[10, 0, 1], [4, 1, 2]], [100, 0, 0]], [90, 6, 4]),
    (["balances", [[10, 0, 3]], [100, 0, 0]], None),
    (["balances", [[1, 0, 1]], [0, SIGNED - 1]], None),
    (["balances", [[1, 0, 1]], [-SIGNED, 0]], None),
    (["balances", [[1, 0, 1], [1, 1, 0]], [-SIGNED, SIGNED - 1]], [-SIGNED, SIGNED - 1]),
    (["period", [[5, 10, 0, 1], [6, 4, 1, 2], [8, 1, 1, 2], [9, 1, 2, 0]], 5, 8, [100, 0, 0]],
     [[90, 10, 0], [0, 0, 5], [0, 5, 0], [90, 5, 5]]),
    (["period", [], 5, 4, [1]], None),
    (["period", [[9, 1, 0, 7]], 5, 8, [1]], [[1], [0], [0], [1]]),
    (["gather", [5, -3, 8], [0, 1, 0], 2], [13, -3]),
    (["gather", [5, -3, 8], [0, 1, 2], 2], None),
    (["gather", [5, -3], [0, 1, 0], 2], None),
    (["gather", [SIGNED - 1, 1], [0, 1], 2], None),
    (["rollup", [0, 0, 15000, 8206], [0, 0, 1, 1]], [23206, 23206, 15000, 8206]),
    (["rollup", [5, -2, 7, 1], [0, 0, 2, 2]], [3, -2, 8, 1]),
    (["rollup", [1, 1], [1, 1]], None),
    (["rollup", [1, 1], [0]], None),
    (["rollup", [SIGNED - 1, -1], [0, 0]], None),
    (["rollup", [], []], []),
    (["accept", [[0, 1, 900 * FINE, 10, []], [1, 1, 100 * FINE, None, [[0, 2]]]], 2, 1, 3, ["6000000000000000", "3000000000000000"],
      [str(900 * FINE * GRID), str(1900 * FINE * GRID)], []], [5700, 3]),
    (["closes", 100, 60, 10, 5, 0, 0, 20, 5, 20, 0, 0, 0, 0], True),
    (["closes", 100, 60, 10, 5, 1, 0, 20, 5, 20, 0, 0, 0, 0], False),
    (["share", 100, 60, 30], [60, 30, 10]),
    (["share", 100, -5, 200], [0, 100, 0]),
    (["more", 100, 130, 150, 100, 10, 12], [20, 10, 20]),
    (["more", 0, 0, 0, -7, 2, 1], [3, -3, 0]),
    (["verdict", True, 101, 90, 11, 10, True, True], "turns"),
    (["verdict", True, 100, 90, 11, 10, True, True], "stands"),
    (["verdict", True, 0, 90, 11, 10, True, True], "runs down"),
    (["payback", 100, 30], 33334),
    (["payback", 100, 0], None),
    (["sha256", "abc"], "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"),
    (["root", []], None),
    (["sample", 20, 1, 20, 1, 20], 19),
]


def word(draw):
    pick = draw.random()
    if pick < 0.3:
        return draw.choice(EDGES)
    if pick < 0.6:
        return draw.randrange(20)
    return draw.getrandbits(draw.randint(1, BITS))


def signed(draw):
    if PROVEN and draw.random() < 0.1:
        return draw.choice([-SIGNED, 1 - SIGNED, SIGNED - 1, SIGNED - 2])
    return draw.choice([-1, 1]) * draw.getrandbits(draw.randint(1, 100 if PROVEN else BITS))


def words(draw):
    return [0 if draw.random() < 0.2 else word(draw) for _ in range(draw.randrange(9))]


def booked(draw):
    count = draw.randint(1, 6)
    stray = draw.random() < 0.1
    end = lambda: draw.randrange(count + 1) if stray else draw.randrange(count)
    return [[word(draw), end(), end()] for _ in range(draw.randrange(12))], [signed(draw) for _ in range(count)]


def dated(draw):
    moves, cells = booked(draw)
    return [[draw.randrange(12), *move] for move in moves], draw.randrange(12), draw.randrange(12), cells


def lined(draw):
    count = draw.randint(0, 5)
    amounts = [signed(draw) for _ in range(draw.randrange(10))]
    limit = count + 1 if draw.random() < 0.1 else max(count, 1)
    return amounts, [draw.randrange(limit) for _ in amounts], count


def rooted(draw):
    direct = [signed(draw) for _ in range(draw.randrange(12))]
    late = draw.random() < 0.1
    return direct, [draw.randint(0, node + late) for node in range(len(direct))]


def near_edge(draw, limit):
    return max(0, min(WORD - 1, limit + draw.randint(-2, 2)))


def leaving(draw):
    stock = word(draw)
    return word(draw), stock, draw.choice([min(word(draw), stock), near_edge(draw, stock)])


def sharing(draw):
    weights = words(draw)
    return near_edge(draw, sum(weights)) if draw.random() < 0.3 else word(draw), weights


def asking(draw):
    items = words(draw)
    return items, near_edge(draw, sum(items)) if draw.random() < 0.4 else word(draw)


def small(draw):
    return draw.choice([-1, 1]) * draw.getrandbits(draw.choice([2, 8, 30, 57]))


def chained(draw):
    links, sources, runs, prices = draw.randint(1, 4), [], [], []
    units = draw.randint(0, 60)
    for good in range(links):
        needs = [[good - 1, draw.randint(1, 6)]] if good else []
        sources.append([good, draw.randint(1, 5), draw.randrange(5000) * FINE, None, needs])
    if draw.random() < 0.5:
        sources[draw.randrange(links)][3] = draw.randint(0, 400)
    wanted = units
    for good, gives, costs, most, needs in reversed(sources):
        wanted = wanted if most is None else min(wanted, most // gives * gives)
        runs.insert(0, up(wanted * WHOLE, gives))
        wanted = up(runs[0] * needs[0][1], WHOLE) if needs else 0
    for good, gives, costs, most, needs in sources:
        prices.append((costs * GRID + (needs[0][1] * prices[-1] if needs else 0)) // gives)
    if draw.random() < 0.5:
        row = draw.choice([runs, prices])
        at = draw.randrange(links)
        row[at] = max(row[at] + draw.choice([-1, 1]) * draw.choice([1, 10**8, 10**9, 10**10, WHOLE]), 0)
    return sources, links, links - 1, units, list(map(str, runs)), list(map(str, prices)), [str(draw.randrange(4)) for _ in range(links)]


def turned(draw):
    row = [small(draw) for _ in range(13)]
    row[8] = row[0] - row[1] + row[2] - row[3] + row[4] + row[5] - row[6] - row[7] - row[9] - row[10] - row[11] + row[12] + (draw.random() < 0.3)
    return row


def judged(draw):
    left, least = small(draw), draw.randrange(20)
    close = lambda value: value + draw.randint(-2, 2) if draw.random() < 0.5 else small(draw)
    return draw.random() < 0.9, left, close(left + draw.choice([-least, least])), close(least), least, draw.random() < 0.8, draw.random() < 0.6


def leaf(draw):
    return [draw.randbytes(32).hex(), *(str(draw.choice([0, 1, draw.getrandbits(40), draw.getrandbits(draw.choice([100, 100, 100, 100, 100, 127])), 0])) for _ in range(5))]


def leaves(draw, most=20):
    return [leaf(draw) for _ in range(draw.randint(1, most))]


def opened(draw):
    tree = leaves(draw)
    wanted = [at for at in range(len(tree)) if draw.random() < draw.choice([0, 0.2, 0.7])]

    def gaps(start, size):
        inside = [at for at in wanted if start <= at < start + size]
        if not inside:
            return [root(tree[start:start + size])]
        return [] if size == 1 else gaps(start, half(size)) + gaps(start + half(size), size - half(size))

    parts, shut, count = [[at, tree[at]] for at in wanted], [node or leaf(draw) for node in gaps(0, len(tree))], len(tree)
    slip = draw.random()
    if slip < 0.1 and shut:
        shut.pop(draw.randrange(len(shut)))
    elif slip < 0.2:
        count += draw.choice([-1, 1])
    elif slip < 0.3 and parts:
        parts[-1][0] += 1
    return count, parts, shut


def longer(draw):
    tree = leaves(draw)
    old = draw.randint(1, len(tree))

    def ends(old, tree):
        if old == len(tree):
            return [root(tree)]
        size = half(len(tree))
        return ends(old, tree[:size]) + [root(tree[size:])] if old <= size else [root(tree[:size])] + ends(old - size, tree[size:])

    nodes = [node or leaf(draw) for node in ends(old, tree)]
    return old + (draw.random() < 0.1), len(tree), nodes[draw.random() < 0.1:]


def sampled(draw):
    whole, of = draw.randint(2, 400), draw.randint(2, 200)
    return draw.randint(1, 3000), draw.randint(1, whole - 1), whole, draw.randint(1, of - 1), of


def numbered(draw):
    count = draw.choice([draw.randint(0, 40), draw.getrandbits(60)])
    return draw.randbytes(32).hex(), draw.randbytes(32).hex(), count, min(draw.randint(0, 30), count + 1)


DRAWN = {
    "release": leaving,
    "scale": lambda draw: (word(draw), word(draw), word(draw)),
    "split": sharing,
    "clear": asking,
    "gap": lambda draw: (word(draw), word(draw)),
    "balances": booked,
    "period": dated,
    "gather": lined,
    "rollup": rooted,
    "accept": chained,
    "closes": turned,
    "share": lambda draw: (abs(small(draw)), small(draw), small(draw)),
    "more": lambda draw: (small(draw), small(draw), small(draw), small(draw) >> 28, draw.randrange(2000), draw.randrange(2000)),
    "verdict": judged,
    "payback": lambda draw: (draw.getrandbits(48), small(draw)),
    "sha256": lambda draw: ("lantern " * draw.randrange(20) + "x" * draw.randrange(70),),
    "root": lambda draw: (leaves(draw),),
    "rebuild": opened,
    "grow": longer,
    "sample": sampled,
    "draw": numbered,
}
if not PROVEN:
    del DRAWN["period"]


def answers(calls):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "calls.json"
        path.write_text(json.dumps(calls))
        run = subprocess.run([PROGRAM, "tally", path], capture_output=True, text=True)
    if run.returncode:
        raise AssertionError(run.stderr)
    return json.loads(run.stdout)


def promised():
    clauses, theorems = set(), set()
    for crate in ("tally", "posting", "views"):
        for source in (ROOT / "crates" / crate / "src").glob("*.rt"):
            for found in re.finditer(r"^pub fn (\w+)\((.*?)^\{$", source.read_text(), re.M | re.S):
                clauses |= {f"{found[1]}.{clause}" for clause in re.findall(r"^    ensures (\w+) ", found[2], re.M)}
        for source in (ROOT / "crates" / crate / "specs/Theorems").glob("*.antt"):
            theorems |= {f"{source.stem}.{name}" for name in re.findall(r"^pub ([\w-]+) :", source.read_text(), re.M)}
    return clauses, theorems


class Page(unittest.TestCase):
    text = (ROOT / "docs/proofs/tally.md").read_text()

    def test_every_proof_named_exists_and_every_clause_is_told(self):
        named = set(re.findall(r"`(\w+\.[\w-]+)`", self.text))
        clauses, theorems = promised()
        self.assertEqual(named - clauses - theorems, set())
        self.assertEqual(clauses - named, set())

    def test_every_link_lands(self):
        headings = {re.sub(r"[^\w\s-]", "", title.lower()).replace(" ", "-") for title in re.findall(r"^#+ (.+)$", self.text, re.M)}
        links = re.findall(r"\]\(([^)#]*)(?:#([^)]*))?\)", self.text)
        self.assertGreater(len(links), 10)
        for file, anchor in links:
            with self.subTest(file=file, anchor=anchor):
                self.assertTrue((ROOT / "docs/proofs" / file).exists())
                self.assertTrue(file or anchor in headings)

    def test_every_number_shown_is_right(self):
        rows = [(json.loads(call), json.loads(told)) for call, told in re.findall(r"\| `(\[\".*?\])` \| `(.*?)` \|", self.text)]
        self.assertEqual({call[0] for call, _ in rows}, {call.__name__ for call in SUMS})
        rows = [row for row in rows if row[0][0] in DRAWN]
        for (call, told), answer in zip(rows, answers([call for call, _ in rows]), strict=True):
            with self.subTest(call=call):
                self.assertEqual(told, KNOWN[call[0]](*call[1:]))
                self.assertEqual(answer, told)


class Arithmetic(unittest.TestCase):
    def test_worked_examples(self):
        fits = lambda value: all(map(fits, value)) if isinstance(value, list) else not isinstance(value, int) or -SIGNED < value < WORD - 1
        worked = [(call, told) for call, told in WORKED if PROVEN or call[0] in DRAWN and fits(call)]
        for (call, expected), answer in zip(worked, answers([call for call, _ in worked]), strict=True):
            with self.subTest(call=call):
                self.assertEqual(answer, expected)
                self.assertEqual(KNOWN[call[0]](*call[1:]), expected)

    def test_random_and_extreme_inputs(self):
        for name, drawn in DRAWN.items():
            with self.subTest(name=name):
                draw = random.Random(name)
                calls = [[name, *drawn(draw)] for _ in range(4000 if drawn not in (leaves, opened, longer, sampled, numbered) else 600)]
                refused = 0
                for call, answer in zip(calls, answers(calls), strict=True):
                    refused += answer is None
                    self.assertEqual(answer, KNOWN[name](*call[1:]), call)
                self.assertLess(refused, len(calls) * 3 // 4)

    def test_a_pool_that_empties_gives_back_its_cost(self):
        draw = random.Random("pool")
        calls, pools = [], []
        for _ in range(300):
            cost, stock = word(draw), draw.randint(1, WORD - 1)
            whole, taken = cost, []
            while stock:
                out = stock if draw.random() < 0.2 else draw.randint(0, stock)
                taken.append(len(calls))
                calls.append(["release", cost, stock, out])
                cost, stock = cost - release(cost, stock, out), stock - out
            pools.append((whole, taken))
        given = answers(calls)
        for whole, taken in pools:
            self.assertEqual(sum(given[at] for at in taken), whole)


BUGS = [
    ("tally", "shares", "release", "stock == 0 || out > stock", "out > stock", "an empty pool is divided"),
    ("tally", "shares", "release", "stock == 0 || out > stock", "stock == 0", "more leaves than is held"),
    ("tally", "shares", "release", "stock == 0 || out > stock", "stock == 0 || out >= stock", "the last units cannot leave"),
    ("tally", "shares", "release", "whole / 2 + out as u128", "out as u128", "the share is rounded down"),
    ("tally", "shares", "release", "whole / 2 + out as u128", "whole - 1 + out as u128", "the share is rounded up"),
    ("tally", "shares", "release", "out as u128 * cost as u128", "(out * cost) as u128", "the product is taken in 64 bits"),
    ("tally", "shares", "release", "out as u128 * cost as u128", "(stock - out) as u128 * cost as u128", "the cost that stays is released"),
    ("tally", "shares", "scale", "if stock == 0", "if cost == 0", "an empty pool sets a price"),
    ("tally", "shares", "scale", "whole / 2 + more as u128", "more as u128", "the cost is rounded down"),
    ("tally", "shares", "scale", "    if part > u64::MAX as u128 {\n        return None;\n    }\n", "", "a cost too large is cut"),
    ("tally", "shares", "split", "let mut rest = all / 2;", "let mut rest = 0u128;", "running totals are rounded down"),
    ("tally", "shares", "split", "        rest = left;\n", "", "the remainder is forgotten"),
    ("tally", "shares", "split", "    if all == 0 {\n        return None;\n    }\n", "", "weights of zero are divided"),
    ("tally", "shares", "split", "        return None;\n    }\n    let mut parts", "        return Some(Vec::new());\n    }\n    let mut parts", "a refused split looks like an empty one"),
    ("tally", "shares", "split", "parts.push(part);", "if part > 0 {\n            parts.push(part);\n        }", "a part of zero is left out"),
    ("tally", "shares", "split", "all += weight as u128;", "all = weight as u128;", "only the last weight counts as the whole"),
    ("tally", "shares", "portion", "owed % all)", "0)", "the remainder of a division is dropped"),
    ("tally", "shares", "portion", "all <= u64::MAX as u128", "all <= u128::MAX / 2", "a wide product overflows"),
    ("tally", "shares", "portion", "if left >= all", "if left > all", "a full unit stays in the remainder"),
    ("tally", "shares", "portion", "parts += times;", "parts += 1;", "a doubled step counts once"),
    ("tally", "queues", "clear", "        left -= part;\n", "", "the same credits clear every amount"),
    ("tally", "queues", "clear", "if one < left { one } else { left }", "one", "more is cleared than was asked"),
    ("tally", "queues", "clear", "if one < left { one } else { left }", "left", "the first in line gets everything"),
    ("tally", "queues", "clear", "parts.push(part);", "if part > 0 {\n            parts.push(part);\n        }", "an amount that stays open is left out"),
    ("tally", "queues", "clear", "(parts, left)", "(parts, 0)", "what could not be cleared is hidden"),
    ("tally", "gaps", "gap", "books < count", "count < books", "found and missing are exchanged"),
    ("tally", "gaps", "gap", "(0, books - count)", "(0, 0)", "missing goods are not shown"),
    ("posting", "books", "turnover", "from >= count || to >= count", "to >= count", "a move leaves an unknown cell"),
    ("posting", "books", "turnover", "            return None;\n", "            continue;\n", "a move of an unknown cell is skipped"),
    ("posting", "books", "turnover", "        out[from] += m.amount as u128;\n", "", "money enters and leaves nowhere"),
    ("posting", "books", "turnover", "out[from] += m.amount as u128", "out[to] += m.amount as u128", "the wrong cell pays"),
    ("posting", "books", "turnover", "into[to] += m.amount as u128", "into[to] = m.amount as u128", "only the last move counts"),
    ("posting", "books", "settled", "into < out", "out < into", "a loss is added"),
    ("posting", "books", "settled", "opening.checked_add_unsigned(into - out)", "Some(opening.saturating_add_unsigned(into - out))", "an amount too large is cut to the limit"),
    ("posting", "books", "settle", "settled(opening[i], into[i], out[i])", "settled(0, into[i], out[i])", "the opening balance is forgotten"),
    ("posting", "books", "settle", "settled(opening[i], into[i], out[i])", "settled(opening[i], out[i], into[i])", "in and out are exchanged"),
    ("posting", "books", "balances", "settle(cells, &into, &out)", "settle(cells, &into, &into)", "what leaves is taken from what enters"),
    ("posting", "books", "period", "    if until < since {\n        return None;\n    }\n", "", "a period ends before it starts"),
    ("posting", "books", "period", "m.at <= since", "m.at < since", "a move at the start is counted in the period"),
    ("posting", "books", "period", "m.at <= until", "m.at < until", "a move at the end is lost"),
    ("posting", "books", "period", "else if m.at <= until", "else", "a move after the end is counted"),
    ("posting", "books", "period", "settle(&opening, &into, &out)", "settle(cells, &into, &out)", "the closing ignores what came before"),
    ("posting", "books", "period", "Some(Period { opening, into, out, closing })", "Some(Period { opening, into: out, out: into, closing })", "in and out are exchanged in the report"),
    ("views", "lines", "gather", "    if lines.len() != amounts.len() {\n        return None;\n    }\n", "", "an amount without a line is read"),
    ("views", "lines", "gather", "            return None;\n        }\n        totals", "            continue;\n        }\n        totals", "an amount on an unknown line is dropped"),
    ("views", "lines", "gather", "totals[line] += amounts[i]", "totals[line] = amounts[i]", "only the last amount of a line counts"),
    ("views", "lines", "gather", " || weight >= 1 << 127", "", "a line total overflows"),
    ("views", "trees", "rollup", "parents[i] as usize > i || ", "", "a parent after its child is accepted"),
    ("views", "trees", "rollup", " || weight >= 1 << 127", "", "an inclusive total overflows"),
    ("views", "trees", "rollup", "Some(raised(direct, parents))", "Some(raised(direct, parents)).filter(|_| direct.len() > 0)", "an empty tree is refused"),
    ("views", "trees", "raised", "if up < node", "if up <= node", "a root is counted twice"),
    ("views", "trees", "raised", "totals[up] += totals[node]", "totals[up] += direct[node]", "only direct amounts reach the parent"),
    ("views", "trees", "raised", "totals[up] += totals[node]", "totals[up] = totals[node]", "the last child replaces the others"),
    ("value", "plan", "accept", "spent >= (amount + 1).checked_mul", "spent > (amount + 1).checked_mul", "a plan that costs a hundredth more passes"),
    ("value", "plan", "accept", "bound(sources, &proof.scarce, 0, target, given + 1)? == 0", "bound(sources, &proof.scarce, 0, target, given + 1)? == 1", "units are called short without a proof"),
    ("value", "plan", "accept", "    if !covers(&made, &used) {\n        return None;\n    }\n", "", "goods are used that nobody brings"),
    ("value", "plan", "balance", "gives > most as u128 * WHOLE", "gives > most as u128 * WHOLE + 1", "more is taken than the limit"),
    ("value", "plan", "balance", "made = raise(made, source.good, gives)?;", "made = raise(made, source.good, gives + 1)?;", "goods appear"),
    ("value", "plan", "covers", "saturating_sub(SLACK)", "saturating_sub(SLACK + 1)", "too much may be missing"),
    ("value", "plan", "bound", "        if rent > 0 {\n", "        if rent > 0 && source.most.is_some() {\n", "a source without a limit that beats the prices is ignored"),
    ("value", "plan", "bound", "rent.div_ceil(source.gives as u128)", "(rent / source.gives as u128)", "the rent of a limit is rounded for us"),
    ("value", "plan", "bound", ".saturating_sub(rents))", ".saturating_sub(rents / 2))", "half of the rents are forgotten"),
    ("value", "plan", "outlay", "checked_mul(need.units as u128)", "checked_mul(1)", "a way seems to need one of each part"),
    ("wheel", "laws", "left", "sum.stock as i128 - sum.lost as i128", "sum.stock as i128 + sum.lost as i128", "a loss is a gain"),
    ("wheel", "laws", "closes", "left(sum) + sum.once as i128 + sum.outside as i128", "left(sum) + sum.outside as i128", "what does not repeat is forgotten"),
    ("wheel", "laws", "share", "let own = part(put, left);", "let own = part(put, savings);", "savings pay before the turn"),
    ("wheel", "laws", "split", "* (works as i128 - worked as i128) / worked as i128", "* (works as i128 - worked as i128) / works.max(1) as i128", "hours count at the new pace"),
    ("wheel", "laws", "verdict", "left <= before + least", "left < before + least", "a difference as large as materiality counts"),
    ("wheel", "laws", "verdict", "facts.growth as i128 <= least || !facts.works", "facts.growth as i128 <= least", "an idle addition turns the wheel"),
    ("wheel", "laws", "verdict", "} else if left <= 0 {", "} else if left < 0 {", "nothing left over is a slow wheel"),
    ("wheel", "laws", "payback", "+ (each as u128 - 1)) / each", ") / each", "a payback is rounded down"),
]


def run(folder, *command):
    done = subprocess.run(command, cwd=folder, capture_output=True, text=True)
    return done.returncode == 0, done.stdout + done.stderr


def refusals(folder, crate, function, text):
    names = re.findall(r"^\s*goal ([\w-]+), line", text, re.M)
    for file, line in re.findall(rf"crates/{crate}/proofs/(\w+)\.antt:(\d+)", text):
        above = (folder / "crates" / crate / "proofs" / f"{file}.antt").read_text().splitlines()[:int(line)]
        names += [found[1] for row in reversed(above) if (found := re.match(r"(?:pub )?(?!from |use |mod )([\w-]+)", row))][:1]
    return sorted({re.sub(r"^.*clause-", "", name.removeprefix(f"{function}-")) for name in names})


def plant(folder, crate, module, name, right, wrong):
    source = folder / "crates" / crate / "src" / f"{module}.rt"
    text = source.read_text()
    start = text.index("\n{\n", re.search(rf"^(?:pub )?fn {name}\(", text, re.M).start())
    end = text.index("\n}\n", start)
    body = text[start:end]
    if body.count(right) != 1:
        sys.exit(f"{module}-{name} does not hold {right!r} once")
    source.write_text(text[:start] + body.replace(right, wrong) + text[end:])
    return lambda: source.write_text(text)


def planted(tool, only):
    failed = 0
    with tempfile.TemporaryDirectory() as home:
        folder = Path(home) / "planted"
        shutil.copytree(ROOT, folder, ignore=shutil.ignore_patterns(".git"))
        subprocess.run(["git", "init", "--quiet", folder], check=True)
        chosen = [bug for bug in BUGS if f"{bug[1]}-{bug[2]}".startswith(only)]
        for crate, module, name in sorted({bug[:3] for bug in chosen}):
            proven, text = run(folder, *tool, "trial", crate, "--only", f"{module}-{name}")
            if not proven:
                sys.exit(f"{module}-{name} is not proven as it stands\n{text}")
        for crate, module, name, right, wrong, told in chosen:
            function = f"{module}-{name}"
            restore = plant(folder, crate, module, name, right, wrong)
            links, built = run(folder, *tool, "build", "--output", str(Path(home) / "program"))
            proven, tried = run(folder, *tool, "trial", crate, "--only", function)
            restore()
            goals = refusals(folder, crate, function, tried)
            good = links and not proven and goals
            failed += not good
            print(f"{'refused' if good else 'NOT REFUSED'}  {function}: {told}  [{', '.join(goals)}]", flush=True)
            if not good:
                print(built + tried)
    print(f"{len(chosen)} bugs planted, {failed} not refused")
    return failed


if __name__ == "__main__":
    if PROGRAM is None:
        only = sys.argv.pop(2).removeprefix("--only=") if sys.argv[2].startswith("--only=") else ""
        sys.exit(bool(planted(sys.argv[2:], only)))
    unittest.main()
