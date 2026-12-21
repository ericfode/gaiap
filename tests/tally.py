"""Compare the proven arithmetic with Python integers, and check that proofs refuse planted bugs."""

import json
from fractions import Fraction
from itertools import accumulate
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
WORD = 2**64
SIGNED = 2**127
EDGES = [0, 1, 2, 3, 2**31, 2**32 - 1, 2**32, 2**53 + 1, 2**62, 2**63 - 1, 2**63, WORD - 2, WORD - 1]


def nearest(value):
    return (value + Fraction(1, 2)).__floor__()


def release(cost, stock, out):
    if stock == 0 or out > stock:
        return None
    return nearest(Fraction(cost * out, stock))


def split(total, weights):
    whole = sum(weights)
    if whole == 0:
        return None
    ends = [0] + [nearest(Fraction(total * seen, whole)) for seen in accumulate(weights)]
    return [after - before for before, after in zip(ends, ends[1:])]


def fill(amount, items):
    ends = [0] + [min(amount, seen) for seen in accumulate(items)]
    return [[after - before for before, after in zip(ends, ends[1:])], amount - ends[-1]]


def clear(items, asked):
    return fill(asked, items)


def cover(depth, wants):
    return fill(depth, wants)


def lower(cost, net):
    return [min(cost, net), max(cost - net, 0)]


def gap(books, count):
    return [max(count - books, 0), max(books - count, 0)]


def wear(cost, salvage, life, used):
    if life == 0 or salvage > cost:
        return None
    return nearest(Fraction((cost - salvage) * min(used, life), life))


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


KNOWN = {call.__name__: call for call in
         (release, split, clear, cover, lower, gap, wear, balances, period, gather, rollup)}

WORKED = [
    (["release", 5, 2, 1], 3),
    (["release", 2, 1, 1], 2),
    (["release", 1005, 10, 6], 603),
    (["release", 7, 0, 0], None),
    (["release", 7, 3, 4], None),
    (["release", WORD - 1, WORD - 1, WORD - 2], WORD - 2),
    (["split", 1005, [6, 1, 1, 2]], [603, 101, 100, 201]),
    (["split", 48, [60, 4]], [45, 3]),
    (["split", 0, [3, 4]], [0, 0]),
    (["split", 9, [0, 0]], None),
    (["split", 9, []], None),
    (["split", WORD - 1, [WORD - 1, WORD - 1]], [2**63, 2**63 - 1]),
    (["clear", [5, 3, 9], 7], [[5, 2, 0], 0]),
    (["clear", [5, 3], 20], [[5, 3], 12]),
    (["cover", 10, [10, 10]], [[10, 0], 0]),
    (["cover", 10, [4, 4]], [[4, 4], 2]),
    (["lower", 48, 36], [36, 12]),
    (["lower", 36, 48], [36, 0]),
    (["gap", 100, 200], [100, 0]),
    (["gap", 200, 100], [0, 100]),
    (["wear", 6000, 0, 30, 10], 2000),
    (["wear", 100, 10, 3, 2], 60),
    (["wear", 100, 10, 3, 9], 90),
    (["wear", 100, 101, 3, 1], None),
    (["wear", 100, 10, 0, 0], None),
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
]


def word(draw):
    pick = draw.random()
    if pick < 0.3:
        return draw.choice(EDGES)
    if pick < 0.6:
        return draw.randrange(20)
    return draw.getrandbits(draw.randint(1, 64))


def signed(draw):
    if draw.random() < 0.1:
        return draw.choice([-SIGNED, 1 - SIGNED, SIGNED - 1, SIGNED - 2])
    return draw.choice([-1, 1]) * draw.getrandbits(draw.randint(1, 100))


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


def wearing(draw):
    cost, life = word(draw), word(draw)
    return cost, min(word(draw), cost) if draw.random() < 0.8 else word(draw), life, near_edge(draw, life) if draw.random() < 0.3 else word(draw)


def leaving(draw):
    stock = word(draw)
    return word(draw), stock, draw.choice([min(word(draw), stock), near_edge(draw, stock)])


def sharing(draw):
    weights = words(draw)
    return near_edge(draw, sum(weights)) if draw.random() < 0.3 else word(draw), weights


def asking(draw):
    items = words(draw)
    return items, near_edge(draw, sum(items)) if draw.random() < 0.4 else word(draw)


DRAWN = {
    "release": leaving,
    "split": sharing,
    "clear": asking,
    "cover": lambda draw: tuple(reversed(asking(draw))),
    "lower": lambda draw: (word(draw), word(draw)),
    "gap": lambda draw: (word(draw), word(draw)),
    "wear": wearing,
    "balances": booked,
    "period": dated,
    "gather": lined,
    "rollup": rooted,
}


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
        self.assertEqual({call[0] for call, _ in rows}, set(KNOWN))
        for (call, told), answer in zip(rows, answers([call for call, _ in rows]), strict=True):
            with self.subTest(call=call):
                self.assertEqual(told, KNOWN[call[0]](*call[1:]))
                self.assertEqual(answer, told)


class Arithmetic(unittest.TestCase):
    def test_worked_examples(self):
        for (call, expected), answer in zip(WORKED, answers([call for call, _ in WORKED]), strict=True):
            with self.subTest(call=call):
                self.assertEqual(answer, expected)
                self.assertEqual(KNOWN[call[0]](*call[1:]), expected)

    def test_random_and_extreme_inputs(self):
        for name, drawn in DRAWN.items():
            with self.subTest(name=name):
                draw = random.Random(name)
                calls = [[name, *drawn(draw)] for _ in range(4000)]
                refused = 0
                for call, answer in zip(calls, answers(calls), strict=True):
                    refused += answer is None
                    self.assertEqual(answer, KNOWN[name](*call[1:]), call)
                self.assertLess(refused, 3000)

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
    ("tally", "queues", "fill", "        left -= part;\n", "", "the same depth serves every use"),
    ("tally", "queues", "fill", "if item < left { item } else { left }", "item", "more is given than is left"),
    ("tally", "queues", "fill", "if item < left { item } else { left }", "left", "the first in line gets everything"),
    ("tally", "queues", "fill", "parts.push(part);", "if part > 0 {\n            parts.push(part);\n        }", "an unserved use is left out"),
    ("tally", "queues", "clear", "fill(asked, open)", "(fill(asked, open).0, 0)", "what could not be cleared is hidden"),
    ("tally", "queues", "cover", "fill(depth, wants)", "(fill(depth, wants).0, 0)", "spare depth is hidden"),
    ("tally", "limits", "lower", "net < cost", "cost < net", "the higher amount is carried"),
    ("tally", "limits", "lower", "(net, cost - net)", "(net, cost)", "the whole cost is written off"),
    ("tally", "limits", "lower", "(cost, 0)", "(net, 0)", "a gain is booked before a sale"),
    ("tally", "limits", "gap", "books < count", "count < books", "found and missing are exchanged"),
    ("tally", "limits", "gap", "(0, books - count)", "(0, 0)", "missing goods are not shown"),
    ("tally", "limits", "wear", "cost < salvage", "cost == salvage", "salvage may exceed cost"),
    ("tally", "limits", "wear", "release(cost - salvage,", "release(cost,", "salvage is worn off as well"),
    ("tally", "limits", "wear", "if used < life { used } else { life }", "used", "use past the end of life is refused"),
    ("tally", "limits", "wear", "if used < life { used } else { life }", "life", "the whole life is charged at once"),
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
    if sys.argv[1] == "--planted":
        only = sys.argv.pop(2).removeprefix("--only=") if sys.argv[2].startswith("--only=") else ""
        sys.exit(bool(planted(sys.argv[2:], only)))
    PROGRAM = Path(sys.argv.pop(1)).resolve()
    unittest.main()
