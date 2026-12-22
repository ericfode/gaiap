"""Check the form of the standard: size, links, sums, numbers of rules, chart, events, pictures and plain words."""

from fractions import Fraction
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
STANDARD, WHY, MODEL = ROOT / "STANDARD.md", ROOT / "docs/why.md", ROOT / "MODEL.md"
PARTS = {"front": 600, "The manager's page": 2500, "Keeping the books": 3500, "The formal statement": 1200, "Running a faction by it": 1000, "Annex": 3200}
RULE = r"\d{3,4}(?:\.\d)?"
NUMBER = r"[+−]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?%?"
TERM = r"\(*[+−]?\(*(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?%?\)*"
SUM = re.compile(rf"{TERM}(?:(?: [+−×÷] | of ){TERM})+(?: = {TERM}(?: [+−×÷] {TERM})*)+")


def slug(title):
    return "".join(c for c in title.lower().replace("`", "") if c.isalnum() or c in " -_").replace(" ", "-")


def prose(text):
    return re.sub(r"```.*?```", "", text, flags=re.S)


def cells(line):
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def tables(text):
    blocks = re.findall(r"(?:^\|.*\n)+", prose(text) + "\n", re.M)
    return [[cells(line) for line in block.splitlines()] for block in blocks]


def parts(text):
    found = {"front": ""}
    name = "front"
    for piece in re.split(r"(?m)^(?=## )", text):
        title = re.match(r"## (.*)", piece)
        if title:
            name = next((part for part in PARTS if title[1].startswith(part)), name)
        found[name] = found.get(name, "") + piece
    return found


def words(text):
    return sum(any(c.isalnum() for c in word) for word in text.split())


def oversized(text):
    found = {name: words(piece) for name, piece in parts(text).items()}
    wrong = [f"{name}: {size} words, {PARTS[name]} allowed" for name, size in found.items() if size > PARTS[name]]
    return wrong + [f"{name} is missing" for name in PARTS if not found.get(name)]


def long_winded(text):
    blocks = [block for block in re.split(r"\n\s*\n|\n(?=\d+\. )", prose(text)) if not block.lstrip().startswith(("|", "#"))]
    return [f"{words(block)} words: {block[:50]}" for block in blocks if words(block) > 90] + re.findall(r".{0,30}[—–].{0,30}", text)


def value(side):
    side = side.replace(" of ", " × ")
    side = re.sub(r"(\d[\d,]*(?:\.\d+)?)(%?)", lambda n: f"Fraction('{n[1].replace(',', '')}')" + ("/100" if n[2] else ""), side)
    side = side.replace("−", "-").replace("×", "*").replace("÷", "/")
    if re.search(r"[^\d'.()+*/\- Fraction]", side):
        raise ValueError(side)
    return eval(side, {"Fraction": Fraction, "__builtins__": {}})


def places(side):
    last = re.search(r"\.(\d+)%?\)?$", side)
    return (len(last[1]) if last else 0) + 2 * side.endswith("%")


def wrong_sums(text):
    wrong = []
    for found in SUM.findall(prose(text)):
        first, *others = found.split(" = ")
        for other in others:
            if abs(value(first) - value(other)) > Fraction(1, 2 * 10 ** places(other)):
                wrong.append(found)
    return wrong


def amount(cell):
    kept = cell.replace("*", "").split(" = ")[-1]
    return value(kept) if re.fullmatch(NUMBER, kept) else None


def wrong_totals(text):
    wrong = []
    for head, _, *rows in tables(text):
        for column in range(1, len(head)):
            running, seen = Fraction(0), 0
            for row in rows:
                here = amount(row[column]) if column < len(row) else None
                if here is None:
                    continue
                if row[column].startswith("**") and seen:
                    if here != running:
                        wrong.append(f"{head[column]}, {row[0]}: {row[column]} is not {float(running)}")
                    running, seen = here, 1
                else:
                    running, seen = running + here, seen + 1
    return wrong


def uneven(text):
    return [" | ".join(row)[:80] for table in tables(text) for row in table if len(row) != len(table[0])]


def defined(text):
    return re.findall(rf"(?m)^(?:\| )?\*\*({RULE})(?: · |\*\*)", prose(text))


def named(text):
    body = re.sub(r"\]\([^)]*\)", "]", prose(text))
    found = [number for group in re.findall(rf"\(((?:{RULE}|, | to | and )+)\)", body) for number in re.findall(RULE, group)]
    for head, _, *rows in tables(body):
        for title in ("Rule", "Rules", "More", "Read", "Looks at"):
            if title in head and head.index(title) != 0 or title in ("Rule", "Rules") and head[0] == title:
                found += [number for row in rows for number in re.findall(rf"(?<![\d.,]){RULE}(?![\d,])", row[head.index(title)])]
    return set(found)


def misnumbered(text, *others):
    numbers = defined(text)
    known = set(numbers) | {str(hundred) for hundred in range(100, 1200, 100)}
    twice = [f"{number} is defined twice" for number in sorted(set(numbers)) if numbers.count(number) > 1]
    return twice + [f"{number} is nowhere defined" for page in (text, *others) for number in sorted(named(page) - known)]


def dead_links(path, text):
    wrong = []
    for target in re.findall(r"\]\((?!https?:)([^)]*)\)", prose(text)):
        file, _, anchor = target.partition("#")
        there = (path.parent / file).resolve() if file else path
        if not there.exists():
            wrong.append(target)
        elif anchor and there.suffix == ".md":
            page = text if there == path else there.read_text()
            if anchor not in [slug(title) for title in re.findall(r"(?m)^#+ (.*)$", prose(page))]:
                wrong.append(target)
    return wrong


def chart_differs(text, source):
    annex = text.split("## Annex B")[1].split("## Annex C")[0]
    shown = re.findall(r"(?m)\| `([a-z]+:[a-z]+)` \| [^|]+(?= \|)", annex)
    known = re.findall(r'(?:row|contra|once)\("([a-z]+:[a-z]+)"', source)
    return sorted(set(shown) ^ set(known)) + sorted({code for code in shown if shown.count(code) > 1})


def unknown_events(text, source):
    annex = text.split("## Annex A")[1].split("## Annex B")[0]
    known = {"give", *re.findall(r'(?:kind|about|shell_of)\("([a-z]+)"', source)}
    return sorted({word for _, _, *rows in tables(annex) for row in rows for word in re.findall(r"`([a-z]+)`", row[1])} - known)


def broken_pictures(text):
    wrong = []
    for block in re.findall(r"```mermaid\n(.*?)```", text, re.S):
        lines = block.splitlines()
        if not re.match(r"flowchart (LR|TD)$", lines[0]) or block.count('"') % 2:
            wrong.append(lines[0])
        for opening, closing in ("[]", "()", "{}"):
            bare = re.sub(r'"[^"]*"', "", block)
            if bare.count(opening) != bare.count(closing):
                wrong.append(f"{lines[1].strip()}: {opening} without {closing}")
    return wrong


TEXT = STANDARD.read_text()
CHART, WORDS = [(ROOT / "crates" / source).read_text() for source in ("ledger/src/chart.rt", "book/src/words.rt")]


class Form(unittest.TestCase):
    def test_size(self):
        self.assertEqual(oversized(TEXT), [])
        for page, most in ((STANDARD, 12_000), (WHY, 1_500), (MODEL, 700)):
            self.assertLessEqual(len(page.read_text().split()), most, page.name)

    def test_plain_words(self):
        for page in (STANDARD, WHY, MODEL):
            self.assertEqual(long_winded(page.read_text()), [], page.name)

    def test_sums(self):
        for page in (STANDARD, WHY, MODEL):
            self.assertEqual(wrong_sums(page.read_text()) + wrong_totals(page.read_text()) + uneven(page.read_text()), [], page.name)
        self.assertGreater(len(SUM.findall(prose(TEXT))), 20)

    def test_numbers_of_rules(self):
        self.assertEqual(misnumbered(TEXT, WHY.read_text(), MODEL.read_text()), [])

    def test_links(self):
        for page in (STANDARD, WHY, MODEL):
            self.assertEqual(dead_links(page, page.read_text()), [], page.name)

    def test_chart_and_events(self):
        self.assertEqual(chart_differs(TEXT, CHART) + unknown_events(TEXT, WORDS), [])

    def test_pictures(self):
        self.assertEqual(broken_pictures(TEXT), [])


class Planted(unittest.TestCase):
    def broken(self, old, new):
        self.assertIn(old, TEXT)
        return TEXT.replace(old, new, 1)

    def test_a_wrong_sum(self):
        self.assertTrue(wrong_sums(self.broken("(200 + 400) ÷ 80 = 7.50", "(200 + 400) ÷ 80 = 7.60")))

    def test_a_wrong_total(self):
        self.assertTrue(wrong_totals(self.broken("| Smelter | 2,000 | 2,000 |", "| Smelter | 2,000 | 2,100 |")))

    def test_a_missing_cell(self):
        self.assertTrue(uneven(self.broken("| Cost of sales | −500 |", "| Cost of sales |")))

    def test_a_number_without_a_rule(self):
        self.assertTrue(misnumbered(self.broken("(602)", "(699)")))

    def test_a_number_used_twice(self):
        self.assertTrue(misnumbered(self.broken("**806**", "**803**")))

    def test_a_dead_link(self):
        self.assertTrue(dead_links(STANDARD, self.broken("(#annex-a--finder)", "(#annex-a--finders)")))
        self.assertTrue(dead_links(STANDARD, self.broken("(docs/why.md)", "(docs/whys.md)")))

    def test_an_account_that_is_not_in_the_chart(self):
        self.assertTrue(chart_differs(self.broken("`asset:lent`", "`asset:lend`"), CHART))

    def test_an_event_that_nobody_can_write(self):
        self.assertIn("borrow", unknown_events(self.broken("| `impair` |", "| `borrow` |"), WORDS))

    def test_a_part_that_grows(self):
        self.assertTrue(oversized(self.broken("## Running a faction by it\n", "## Running a faction by it\n" + "word " * 1000)))

    def test_a_paragraph_and_a_long_dash(self):
        self.assertTrue(long_winded(TEXT + "\n\n" + "word " * 101))
        self.assertTrue(long_winded(TEXT + "\nA dash \u2014 here"))

    def test_a_broken_picture(self):
        self.assertTrue(broken_pictures(self.broken('J["Journal<br/>every move, once"]', 'J["Journal<br/>every move, once"')))


if __name__ == "__main__":
    unittest.main()
