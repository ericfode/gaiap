"""Plant one mistake at a time in gaiap close and see it caught: python3 tests/close_mutants.py --build COMMAND --run COMMAND [--folder DIR] [--only WORDS]"""

import argparse
import json
import pathlib
import shlex
import shutil
import subprocess
import sys

from close import CASES, ROOT, find, holds, policy_of, told

HAND = "a number worked out by hand"
MUTANTS = (
    ("a contra account with the wrong sign", "lines", "if f.class(*cell).contra { sum += view.closing(*cell); }", "if f.class(*cell).contra { sum -= view.closing(*cell); }",
     "losses", "contra-reduces-its-line"),
    ("a cell dropped from the detail", "lines", "if live { cells.push(*cell); }", "if live && cell % 3 != 0 { cells.push(*cell); }", "station", "position-equals-detail"),
    ("a cell dropped from its line", "lines", "if !elements.contains(&class.element) { continue; }", "if !elements.contains(&class.element) || cell == 1 { continue; }", "station", "lines-equal-trial"),
    ("a move counted twice", "view", "view.credits[from] += amount;\n                        view.debits[to] += amount;",
     "view.credits[from] += 2 * amount;\n                        view.debits[to] += 2 * amount;", "station", "every-move-counted-once"),
    ("an entry nobody knew yet", "frame", "if past(e.admitted, p.known) || past(e.effective, p.to) { return Stage::Hidden; }", "if past(e.effective, p.to) { return Stage::Hidden; }",
     "late-receipt", "every-move-counted-once"),
    ("the opening moment counted in the period", "frame", "if t <= p.from { Stage::Before }", "if t < p.from { Stage::Before }", "station", "every-move-counted-once"),
    ("cash between own places called a receipt", "view", "bump(&mut self.moved, to, amount);",
     "self.book(f, at, Leg { own: to, other: from, signed: amount, undo: false, basis: m.basis });", "promises", "own-transfers-cancel"),
    ("unexplained cash called earnings", "equity", "(Element::Equity, _) => Some(7),", "(Element::Equity, _) => Some(RESULT),", "late-receipt", "result-explains-net-assets"),
    ("receipts and payments nobody can explain netted", "notes", "sums[if f.open(first.from as usize) { 0 } else { 1 }];\n            let amount = m.amount as i128;",
     "sums[0];\n            let amount = if f.open(first.from as usize) { m.amount as i128 } else { -(m.amount as i128) };", "rise-and-fall", "open-items-equal-unidentified"),
    ("a cost sent to no purpose", "cuts", "for at in all {", "for at in all.iter().take(1) {", "faction", "parts-add-up-to-their-parents"),
    ("a friend counted among the independent", "frame", "self.parties.get(self.text(id)).copied().unwrap_or(UNKNOWN) }",
     "self.parties.get(self.text(id)).copied().map(|kind| if kind == RELATED { \"independent\" } else { kind }).unwrap_or(UNKNOWN) }", "friends", "payers-equal-detail"),
    ("doubts judged one by one only", "doubts", "while at < rest.len() && verdict.turned(total.low(), total.high()) {", "while at > rest.len() && verdict.turned(total.low(), total.high()) {",
     "strangers", "doubts-explain-verdicts"),
    ("an amount equal to the limit called large", "doubts", "Some(a) => a > limit, None => true", "Some(a) => a >= limit, None => true", "rise-and-fall", "doubts-explain-verdicts"),
    ("a stale price used", "values", "if self.stale { 0 } else { self.quote.depth.unwrap_or(0) as i128 }", "self.quote.depth.unwrap_or(0) as i128", "losses", "prices-face-the-stock"),
    ("a transfer of shares called an issue", "holders", "{ issues[i].transferred += amount; }", "{ issues[i].issued += amount; }", "capital", "registers-agree"),
    ("the prior report read with later knowledge", "statement", "let mut then = View::new(f, last)?;", "let mut then = View::new(f, Period { from: last.from, to: last.to, known: now.known })?;",
     "better-week", HAND),
    ("goods held for others called returned twice", "goods", "(\"returned\", big(view.credits[cell]))", "(\"returned\", big(2 * view.credits[cell]))", "freight", "custody-rolls-forward"),
    ("goods moved between own places called used", "goods", "self.piles[a].roll(blank(f, from)).moved -= amount;", "", "faction", "own-transfers-cancel"),
    ("a sale counted again when its buyer is corrected", "public", "tell(Sales, -delta);", "tell(Sales, (-delta).max(0));", "friends", "public-totals-equal-lines"),
    ("goods bought back missing on the counter", "public", "told(Returned, net(Role::Goods).map(|rest| (-rest).max(0)).sum());", "", "public-bridge", HAND),
    ("a ship that was seized called destroyed", "public", "(\"seizure\", Fate::Taken)", "(\"seizure\", Fate::Wrecked)", "public-bridge", HAND),
    ("a hall counted as a ship", "public", "if !wreck.ship {", "if !wreck.ship && wreck.units == 0 {", "public-bridge", HAND),
    ("a resting order counted as a trade", "public", "told(Resting, (trade && rests) as i128);", "", "public-bridge", HAND),
    ("a counter shown though something was never recorded", "public", "let sure = subject.known && open.is_empty();", "let sure = subject.known;", "public-bridge", "public-totals-equal-lines"),
    ("a row of the bridge that nobody adds", "public", "amount += part;", "amount += if stated { 0 } else { part };", "public-bridge", "public-totals-equal-lines"),
    ("a guest's payment taken for a mission", "public", "Some(word) if COUNTED.contains(&word) => Named, _ => Others", "Some(_) => Named", "public-bridge", HAND),
    ("a deal read without its correction", "view", "f.links(at).into_iter().filter(|x| self.visible(*x)).collect()", "vec![at]", "friends", HAND),
    ("the largest entries left out of the list", "frame", "[(\"count\", big(self.total())), (\"entries\", J::Arr(ids))]", "[(\"count\", big(self.total() + 1)), (\"entries\", J::Arr(ids))]",
     "station", "listed-entries-match-counts"),
    ("a count taken from the books", "counts", "row.last = Some(Count { time: now.time, seen,", "row.last = Some(Count { time: now.time, seen: after,", "stocktake", HAND),
    ("one earlier time taken for a habit", "habit", ".count() > 1", ".count() > 0", "habits", HAND),
    ("a cent that makes support repeat", "habit", "this == 0 || **amount * 10 >= this", "this == 0 || **amount > 0", "habits", HAND),
    ("a word that covers all stock for use", "supply", "(self.units - self.used.max(0)).max(0)", "(self.units - self.units.max(self.used)).max(0)", "stock-for-use", HAND),
    ("use of long ago that covers stock", "supply", "pub const SPANS: i128 = 3;", "pub const SPANS: i128 = 4;", "stock-for-use", HAND),
    ("goods that came back still counted as sent", "supply", "for (cell, other, amount) in [(m.from as usize, m.to as usize, m.amount as i128), (m.to as usize, m.from as usize, -(m.amount as i128))] {",
     "for (cell, other, amount) in [(m.from as usize, m.to as usize, m.amount as i128)] {", "stock-for-use", HAND),
    ("a purchase on credit left out of what a party sold", "both", " || f.class(cell).element == Element::Liability", "", "both-ways", HAND),
    ("what was seen after the period taken as new", "notes", "Some(time) if time <= cutoff => time", "Some(time) if time <= p.then.period.to => time", "seen-and-not-said", HAND),
    ("an identified receipt that keeps its old basis", "lines", "line.amount.shift(f, at, r.basis, m.basis, natural(line.class.element, signed));", "", "late-receipt", HAND),
    ("a payment taken off the newest part", "open", "match parts.iter().next()", "match parts.iter().next_back()", "long-loans", HAND),
    ("a far date that keeps a loan young", "open", "Some(due) => due.min(from + FAR), None => from };", "Some(due) => due, None => from };", "long-loans", HAND),
    ("a cent a week taken as evidence", "open", "if !raised && !(paid && short) {", "if !raised {", "long-loans", HAND),
    ("lending more taken as evidence", "open", "if !raised && !(paid && short) {", "if !(paid && short) {", "long-loans", HAND),
    ("a friend believed where nobody else bids", "friends", "self.above.max(self.paid - self.independent).min(self.paid).max(0)",
     "if self.priced == 0 { 0 } else { self.above.max(self.paid - self.independent).min(self.paid).max(0) }", "independent-price", HAND),
    ("small gaps never added up", "doubts", "if above(sums.get(&name).copied().unwrap_or(Some(0))) { doubt.over.push(name); }", "if above(Some(0)) { doubt.over.push(name); }", "small-gaps", HAND),
    ("one bid that buys everything", "offers", "let part = level.left.min(rest);", "let part = rest;", "independent-price", HAND),
    ("one ask that backs every purchase", "offers", "level.left -= part;", "", "favors", HAND),
    ("a price of last month taken for today's", "offers", "if at.abs_diff(time) > self.fresh { return Vec::new(); }", "", "favors", HAND),
    ("a friend's low price lost on the way into a product", "inputs", "push(Gone { at, cell: to, units, inputs: bag });", "push(Gone { at, cell: to, units, inputs: Bag::new() });", "favors", HAND),
    ("goods from a friend without a price called fairly bought", "favors", "spread(&mut gifts, bill, bill.item, bill.units - bill.priced);", "", "favors", HAND),
    ("what a friend gave below the price left in the answer without friends", "board", "sums.total() - view.aided - view.favors", "sums.total() - view.aided", "favors", HAND),
    ("a debt paid after the end called something else", "notes", " || f.cash(from) && b.line == \"borrowings\"", "", "after-the-end", HAND),
    ("goods bought back after the end called something else", "notes", " || a.code == \"in:bought\" && known(from, sold)", "", "after-the-end", HAND),
    ("a product priced on top of its input", "doubts", "for (name, units) in &doubt.inputs { cost = plus(cost, dearest(worths, name, *units)); }", "cost = dearest(worths, &doubt.item, doubt.amount);",
     "independent-price", HAND),
    ("a sale undone after the end called done", "trips", "here, done: inside, units,", "here, done: true, units,", "turned-round", HAND),
    ("an order that has begun called quiet", "board", "&& (!part.active || f.p.purposes[i].level == \"standing\")", "", "quiet-and-unsaid", HAND),
    ("hours alone called quiet", "board", "!part.used && !part.busy &&", "!part.used &&", "quiet-and-unsaid", HAND),
    ("a promise without a stated exposure forgotten", "notes", "if matches!(o.kind, PAY | DELIVER | EXPOSED) { told.insert(key(o), true); }", "told.insert(key(o), true);", "quiet-and-unsaid", HAND),
    ("a new name that makes a loan young", "open", "self.settle(other, part.amount, own, part.seen.max(told));", "self.settle(other, part.amount, key, seen);", "long-loans", HAND))


def arrange(folder):
    if folder.exists():
        shutil.rmtree(folder)
    shutil.copytree(ROOT, folder, ignore=shutil.ignore_patterns(".git", "__pycache__", "build"))
    subprocess.run(["git", "init", "-q", folder], check=True)


def statements(run, folder, example):
    for path, expect in told(False):
        if path.parent.name == example:
            inside = folder / path.parent.relative_to(ROOT)
            done = subprocess.run([*run, "close", inside / expect["journal"], inside / policy_of(path).name], capture_output=True, text=True, cwd=folder)
            assert done.returncode == 0, done.stderr
            yield json.loads(done.stdout), expect["values"]


def caught(run, folder, example, by):
    for doc, values in statements(run, folder, example):
        if by == HAND and any(find(doc, key) != value for key, value in values.items()):
            return True
        if by != HAND and not holds(doc)[by] and doc["status"] is None:
            return True
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", required=True)
    parser.add_argument("--run", required=True)
    parser.add_argument("--folder", type=pathlib.Path, default=ROOT / "build" / "close-mutants")
    parser.add_argument("--only", default="")
    args = parser.parse_args()
    folder, run = args.folder.resolve(), shlex.split(args.run)
    arrange(folder)
    build = lambda: subprocess.run(shlex.split(args.build), cwd=folder, capture_output=True, text=True)
    done = build()
    assert done.returncode == 0, done.stderr
    missed = []
    for name, module, old, new, example, by in MUTANTS:
        if args.only not in name:
            continue
        path = folder / "crates" / "close" / "src" / f"{module}.rt"
        text = path.read_text()
        assert text.count(old) == 1, f"{name}: {module}.rt holds the text {text.count(old)} times"
        path.write_text(text.replace(old, new))
        done = build()
        assert done.returncode == 0, f"{name}: {(done.stdout + done.stderr)[-1500:]}"
        found = caught(run, folder, example, by)
        print(f"{'caught' if found else 'MISSED'}: {name}, by {by} in {example}", flush=True)
        path.write_text(text)
        missed += [] if found else [name]
    done = build()
    assert done.returncode == 0, done.stderr
    clean = [name for name, _, _, _, example, by in MUTANTS if args.only in name and caught(run, folder, example, by)]
    assert not clean, f"caught without a mistake: {clean}"
    sys.exit(f"{len(missed)} mistakes were missed" if missed else 0)


if __name__ == "__main__":
    main()
