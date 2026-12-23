"""Plant one mistake at a time in the books and see tests/book.py fail: tc check --only book_mutants --with [--only PATTERN] [--part K/N]"""

import argparse
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
NOT_NOTICED, REFUSED = "is not noticed", "is refused by the compiler"
MISTAKES = (
    ("book/words", "a purchase comes after the sale of the same moment", 'kind("buy", 1,', 'kind("buy", 6,'),
    ("book/words", "a gap is told after the count", 'kind("gap", 8,', 'kind("gap", 9,'),
    ("book/words", "what a trip burns is spent like the parts of a job", 'shell_of("run", "held:transit", "out:used"', 'shell_of("run", "held:transit", "out:spent"'),
    ("book/words", "what a carrier brings was mined", '"asset:wip", "landed")', '"asset:wip", "mined")'),
    ("book/words", "insurance joins the cost of goods, and freight does not", '["fee", "tax", "freight"]', '["fee", "tax", "premium"]'),
    ("book/words", "an unknown cost word is a new account", 'require(table == Table::Income, "")', 'require(table != Table::Money, "")'),
    ("book/event", "one name may tell two stories", "let same = parse(lines[*first])?.same(&row);", "let same = parse(lines[*first])?.same(&row) || first >= &0;"),
    ("book/event", "a void can be voided", 'require(KINDS[old.kind].name != "void", "")', 'require(KINDS[old.kind].name != "voided", "")'),
    ("book/event", "a correction may change the kind", "(void || old.kind == e.kind)", "(void || old.kind < KINDS.len())"),
    ("book/event", "a correction may be older than its event", " && old.admitted <= e.admitted", ""),
    ("book/event", "two corrections of one event are fine", 'require(revised.insert(e.corrects), "")', 'require(revised.insert(e.corrects) || !void, "")'),
    ("book/event", "an event may enter the books before it happens", " && effective <= admitted", ""),
    ("book/event", "a place with a typing error is a new shelf", "sym.is_none() || known.is_empty() || known.contains(&sym)", "sym.is_none() || known.is_empty() || !known.contains(&NONE)"),
    ("book/event", "a till that nobody could count is empty", "Some(value) if value.is_null() => None,", "Some(value) if value.is_null() => Some(0),"),
    ("book/event", "a count may leave out what it saw", 'if looked { row.at("amount")?; }', ""),
    ("book/event", "an empty list says something", 'require(!rows.is_empty(), "")', 'require(rows.len() < usize::MAX, "")'),
    ("book/event", "a word is taken with its first letters", "desk.measure(row, \"metric\", &unit,", "desk.measure(row, \"metric\", &unit[..8],"),
    ("book/check", "loot may have a price", 'require(how == "contributed" || ', 'require(how != "mined" || '),
    ("book/check", "a payment may end in a till", "require(cash(j, &d.by) && !cash(j, &d.back),", "require(cash(j, &d.by),"),
    ("book/check", "a rent joins the cost of goods", "d.charges.iter().all(|line| lands(j, line))", "d.charges.iter().any(|line| lands(j, line)) || d.charges.len() < 2"),
    ("book/check", "giving up may name a part", "require(!e.forgets(j) || bare,", "require(!e.forgets(j) || bare || !bare,"),
    ("book/check", "numbers may be larger than the books can add", "require(stated(d) <= MOST,", "require(stated(d) <= 9 * MOST,"),
    ("book/check", "an event may say nothing", '["void", "begin", "close", "yield"].contains(&kind) || says(d)', '["void", "begin", "close", "yield"].contains(&kind) || says(d) || e.revision > 0'),
    ("book/books", "sums may pass the largest number", "unsigned_abs() > MOST;", "unsigned_abs() > 9 * MOST;"),
    ("book/books", "the average forgets one unit", "release(self.has(cell), all, units)", "release(self.has(cell), all + 1, units)"),
    ("book/books", "units without a cost make the others cheaper", "self.has(pool.units).saturating_sub(self.has(pool.blank))).sum();", "self.has(pool.units)).sum();"),
    ("book/books", "found goods have no cost", "self.gap(pool.cost, worth.unwrap_or(0), true)?;", ""),
    ("book/books", "found goods that nobody knows are free", "if worth.is_none() { units } else { 0 }", "0"),
    ("book/books", "found goods look only at their own shelf", "for pools in [&[*pool][..], &shelves[..]]", "for pools in [&[*pool][..], &[*pool][..]]"),
    ("book/books", "missing goods leave their cost behind", "self.gap(pool.cost, load.cost, false)?;", ""),
    ("book/books", "found and missing stand on one line", "if found { FOUND } else { MISSING }", "if found { MISSING } else { MISSING }"),
    ("book/books", "a lot that began is still there when its event is taken back", "None => self.lots.remove(&id)", "None => self.lots.get(&id).copied()"),
    ("book/books", "nobody remembers which balance was read", "self.note(self.fact(cell));", ""),
    ("book/books", "nobody remembers which lot was read", "        self.note(Fact::Lot(id));\n        self.lots.get(&id)", "        self.lots.get(&id)"),
    ("book/books", "nobody remembers who asked for unanswered commands", "self.note(Fact::Aside(place, unit));", ""),
    ("book/books", "nobody remembers where the worth of goods came from", "{ self.note(Fact::Item(key)); }", "{ self.note(Fact::Lot(key)); }"),
    ("book/books", "goods set aside are no news", "Fact::Aside(at.place, unit) }]", "Fact::Lot(at.lot) }]"),
    ("book/books", "what is carried loses its cost", "self.step(load.cost, from.cost, to.cost, Basis::Allocated);", ""),
    ("book/books", "a move may stay where it is", 'require(from.units != to.units, "A move needs two different holdings")?;', ""),
    ("book/books", "the ship itself is one of its goods", 'require(!self.hull(id, item), "")', 'require(!self.hull(id, item) || !id.is_none(), "")'),
    ("book/books", "goods may come from the lot or from the shelf", 'require(said || !inside, "")', 'require(said || !inside || inside, "")'),
    ("book/books", "a fitted module stays stock", 'if lot.shell == PLANT { "asset:plant" } else', 'if lot.shell == CUSTODY { "asset:plant" } else'),
    ("book/books", "goods of others are ours", "require(lot.shell != CUSTODY, \"\")", "require(lot.shell <= PLANT + 9, \"\")"),
    ("book/money", "a share goes to those who said how much", "if taker.0.is_some() { 0 } else if open == 1 { 1 }", "if open == 1 { 1 }"),
    ("book/money", "less may be paid than was bought", "known < total && open > 0", "known < total"),
    ("book/money", "goods of two kinds are shared by units", "open.windows(2).all(|pair| pair[0].item == pair[1].item)", "open.windows(2).all(|pair| pair[0].asset == pair[1].asset)"),
    ("book/money", "a paid bill is only agreed", "if paid && basis == Basis::Agreed { b.basis } else { basis }", "basis"),
    ("book/money", "a debt is as sure as cash", "let agreed = b.basis == Basis::Observed && CLAIMS", "let agreed = b.basis == Basis::Asserted && CLAIMS"),
    ("book/money", "a debt may settle itself", 'require(twice.is_none(), "")', 'require(twice.is_none() || all > 0, "")'),
    ("book/money", "a promise stays after it was paid", 'lower(b, "memo:committed", all)?;', ""),
    ("book/money", "a claim stays after it was paid", 'lower(b, "memo:claimed", back)?;', 'let none: u64 = back;\n    lower(b, "memo:claimed", none.min(0))?;'),
    ("book/money", "a licence is used up at once", "release(b.has(cell), span, gone)", "release(b.has(cell), span, span)"),
    ("book/money", "a till passes with the time of a licence", "SHELLS[lot.shell].cost == b.code(cell)", "lot.shell > PLANT"),
    ("book/money", "a day of a licence is paid twice", "b.put(id, Lot { since: b.now, ..lot });", ""),
    ("book/money", "a settled debt still falls due", 'if b.code(cell) == "memo:due" { b.set(cell, 0)?; }', ""),
    ("book/money", "given goods are used goods", '"expense:aid" | "expense:labor" => "out:given",', '"expense:labor" => "out:given",'),
    ("book/money", "nobody can tell goods for members from goods for strangers", '"equity:distributed" => "out:given:distributed",', '"equity:distributed" => "out:given",'),
    ("book/money", "a cost can lie on an empty shelf", 'require(b.has(pool.units) > 0, "")', 'require(b.has(pool.units) < u64::MAX, "")'),
    ("book/money", "the cost of a trip loses its names", 'if word.is_none() || lot.shell >= PLANT { base.to_string() }', 'if word.is_none() || lot.shell < PLANT { base.to_string() }'),
    ("book/trade", "old goods without a cost were free", "if g.amount.is_none() { units } else { 0 }", "0"),
    ("book/trade", "loot has an unknown cost", "if g.blank { units } else { 0 }", "if g.amount.is_none() { units } else { 0 }"),
    ("book/trade", "fees are shared by units and not by price", "split(extra, &prices).map_or_else(|| share(&takers(&d.things, &[], true), Some(extra)), Ok)?", "share(&takers(&d.things, &[], true), Some(extra))?"),
    ("book/trade", "what came back is paid twice", "total(&d.back).unwrap_or(0) + extra);", "extra);"),
    ("book/trade", "a swap hides that nobody knew the cost", "doubt = worst(doubt, (load.blank, load.units));", ""),
    ("book/trade", "a part of a unit without a cost is no unit", ".div_ceil(doubt.1 as u128) as u64", " as u64 / doubt.1"),
    ("book/trade", "the last doubt counts, not the worst", "> one.0 as u128 * other.1 as u128", "> 0"),
    ("book/trade", "a sale to a member is a sale", 'require(!b.group.contains(&b.at.party), "")', 'require(b.group.len() > 0, "")'),
    ("book/trade", "the gain on a ship is a sale of goods", '"revenue:gain"', '"revenue:goods"'),
    ("book/trade", "a promise stays after the sale", 'lower(b, "memo:promised", gross)?;', ""),
    ("book/trade", "what members bring in is a gift", 'if how == "contributed" { "given" }', 'if how == "contributed" { "mined" }'),
    ("book/trade", "more goods of others may leave than came", "require(comes || b.has(here) >= units,", "require(comes || b.has(here) <= units,"),
    ("book/making", "the ship of a trip is free", "busy(b, d.with, at, true)?;", ""),
    ("book/making", "a ship is busy after its trip", "if !lot.with.is_none() { busy(b, lot.with, lot.at, false)?; }", ""),
    ("book/making", "a new plan adds to the old one", "for cell in b.of(id, PRODUCT) { b.set(cell, 0)?; }", ""),
    ("book/making", "what was made is still to be made", "b.set(mark, b.has(mark).saturating_sub(units))?;", ""),
    ("book/making", "the first part takes the whole cost", "release(all, come + left, come).unwrap_or(all)", "all"),
    ("book/making", "a machine begins with credits", " && d.cash.is_empty();", ";"),
    ("book/making", "a cost that nobody collected can be taken out", "let parts = share(&takers, Some(now))?;", "let parts = share(&takers, Some(now)).unwrap_or_else(|_| vec![0; takers.len()]);"),
    ("book/making", "a job hides that nobody knew the cost of a part", "            taint(b, id, (load.blank, load.units))?;\n", ""),
    ("book/making", "a ship taken apart hides that nobody knew the cost of its scanner", "b.out(&pool, load, out, at)?;\n        taint(b, id, (load.blank, load.units))?;", "b.out(&pool, load, out, at)?;"),
    ("book/making", "a trip hides that nobody knew the cost of its fuel", "taint(b, line.to, (load.blank, load.units))?;", ""),
    ("book/making", "a job hides it from the next job", "taint(b, line.to, doubt)?;", "taint(b, line.to, (0, doubt.1))?;"),
    ("book/making", "a ship that a member takes is used up", "apart(b, id, out, at)?;", "apart(b, id, \"out:used\", if out.is_empty() { at } else { b.at })?;"),
    ("book/making", "a lot may end with goods inside", "if let Some(pool) = left.first() {", "if let Some(pool) = left.get(9) {"),
    ("book/making", "a lot may end with a cost inside", 'if let Some(cell) = b.of(id, "asset:").first() {', 'if let Some(cell) = b.of(id, "asset:").get(9) {'),
    ("book/making", "a promise lives longer than its contract", '&& b.account(cell) != BUSY { b.set(cell, 0)?; }', '&& b.account(cell) == BUSY { b.set(cell, 0)?; }'),
    ("book/making", "a refund may name another amount", "line.amount.is_none_or(|amount| amount == b.has(cell))", "line.amount.is_none_or(|amount| amount <= b.has(cell))"),
    ("book/making", "a recipe is forgotten", 'if lot.recipe.is_none() { PRODUCT.to_string() }', 'if !lot.recipe.is_none() { PRODUCT.to_string() }'),
    ("book/assets", "a ship is sold without its modules", "        out.push((pool, load));", "        if out.is_empty() { out.push((pool, load)); }"),
    ("book/assets", "a ship that is here can be bought again", 'require(!b.lot(id).is_some_and(|lot| lot.open), "").map_err(|_| format!("{} is here already"', 'require(!b.lot(id).is_some_and(|lot| lot.open && lot.missing), "").map_err(|_| format!("{} is here already"'),
    ("book/assets", "a ship leaves its cost where it was", "b.carry(&from, &to, b.has(from.units))?;", "if b.has(from.units) < 1 { b.carry(&from, &to, b.has(from.units))?; }"),
    ("book/assets", "a ship that comes back has no cost", 'for cell in b.of(id, MISSING) {', 'for cell in b.of(id, "equity:nothing") {'),
    ("book/assets", "a loss has no place", "place: own.place.or(pool.at.place), ..own", "place: own.place, ..own"),
    ("book/assets", "more is written down than it cost", 'require(amount <= b.has(from), "")', 'require(amount <= b.has(from) + amount, "")'),
    ("book/assets", "lost goods of others are our loss", "if !g.asset && b.guest(hold) {", "if !g.asset && b.guest(hold) && g.weight.is_some() {"),
    ("book/facts", "a count does not settle an open command", "if hold.lot.is_none() { answered(b, hold.place, None, seen)?; }", ""),
    ("book/facts", "the newest command comes back first", "    open.sort();", "    open.sort();\n    open.reverse();"),
    ("book/facts", "what could not be counted was counted", "return b.set(unknown, b.has(unknown) + 1)", "return b.set(counted, b.has(counted) + 1)"),
    ("book/facts", "nobody asks which ship the hours belong to", 'require(known, "")', 'require(known || !known, "")'),
    ("book/facts", "goods can be posted", "require(!kinds.contains(&Element::Held),", "require(!kinds.contains(&Element::Time),"),
    ("book/facts", "credits can turn into hours", "require(kinds[0] == kinds[1],", "require(kinds[0] == kinds[1] || kinds.len() == 2,"),
    ("book/facts", "what was given up is still missing", "b.step(b.has(cell), cell, to, b.basis);\n        }\n        if let", "b.step(b.has(cell) / 2, cell, to, b.basis);\n        }\n        if let"),
    ("book/facts", "a ship that was given up can still turn up", "b.put(hold.lot, Lot { missing: false, ..lot });", ""),
    ("book/facts", "a ship is given up as if it were goods", "if !whole { b.loose(hold.lot, item)?; }", ""),
    ("book/facts", "goods that were given up are still missing", "[(b.cr, item), (unit, NONE), (blank, NONE)]", "[(b.cr, item)]"),
    ("book/facts", "a ship is given up with one of its modules", "b.lot(hold.lot).filter(|_| whole)", "b.lot(hold.lot)"),
    ("book/facts", "a gap may be larger than what was there", "require(b.has(pool.units) >= units,", "require(b.has(pool.units) <= units,"),
    ("book/fold", "the order of the lines matters", "events[*i].revision, books.text(events[*i].id).to_string())", "events[*i].revision, String::new())"),
    ("book/fold", "a late event changes nothing after it", "let since = new.iter().map(|i| events[*i].effective).min()", "let since = new.iter().map(|i| events[*i].effective).max()"),
    ("book/fold", "what never happened stays in the books", ".chain(news.gone.into_iter().map(|chain| (chain, Vec::new())))", ""),
    ("book/fold", "a corrected event stays as it was", "if act.event == self.chains[act.chain].event {", "if self.looks(act.chain) == looks {"),
    ("book/fold", "a moment stands though a late event changed what it read", "if was.acts.iter().any(|act| act.reads(stale)) { return false; }", ""),
    ("book/fold", "an event stands though a late event changed what it read", "repeats && !act.reads(&news.stale)", "repeats"),
    ("book/fold", "an event that had to wait goes first the next time", "|act| repeats && ", "|act| (repeats || !repeats) && "),
    ("book/fold", "an order that was a command changes nothing", "news.stale.extend(self.books.turned(turn.id));", "news.stale.insert(Fact::Lot(turn.id));"),
    ("book/fold", "a till that is short now was not short before", "stands &= was.acts.iter()", "stands |= was.acts.iter()"),
    ("book/fold", "a gap stays when a late receipt fills the till", "                    act.facts.extend(self.books.noted());\n", ""),
    ("book/fold", "nobody hears of a gap that a late event changed", "evened.extend(act.steps.split_off(act.own));", "act.steps.truncate(act.own);"),
    ("book/fold", "what does not fit any more still counts", "            self.books.undo(&act.steps, &act.turns);\n            was = Some(act);", "            was = Some(act);"),
    ("book/fold", "nobody waits for goods of the same moment", "let strict = !ready.is_empty();", "let strict = ready.len() > 99;"),
    ("book/fold", "nobody waits for a lot of the same moment", "Wait::Lot(id) => changed(id),", "Wait::Lot(id) => id.is_none(),"),
    ("book/fold", "a till may stay below zero", "self.even(&mut acts)?;", ""),
    ("book/fold", "an estimate looks like a count", "e.deed.basis.unwrap_or(if", "e.deed.basis.filter(|said| *said != Basis::Estimated).unwrap_or(if"),
    ("book/fold", "an amount without a receipt was seen", "if e.evidence.is_empty() { Basis::Asserted } else { Basis::Observed }", "if e.evidence.is_empty() { Basis::Observed } else { Basis::Observed }"),
    ("book/issue", "the newest gap closes first", "let at = open.partition_point(|old| old.since <= e.effective);", "let at = 0;"),
    ("book/issue", "a cause closes a gap that came later", " && old.since <= e.effective", ""),
    ("book/issue", "an entry closes its own gap", " && old.entry != id", ""),
    ("book/issue", "a changed gap closes another one first", "for own in [true, false]", "for own in [false, true]"),
    ("book/issue", "a gap can close twice", "old.left -= part;", ""),
    ("book/issue", "a correction shows the first receipt", "let evidence = if self.fresh {", "let evidence = if self.fresh || !before.is_empty() {"),
    ("book/issue", "a correction names every late event", "before.len().saturating_sub(PROOFS)", "before.len().saturating_sub(9 * PROOFS)"),
    ("book/issue", "a correction names what came after it", "late.partition_point(|row| row.0 <= e.effective)", "late.len()"),
    ("book/issue", "nothing new is a new entry", "if news.is_empty() { return Ok(()); }", ""),
    ("book/lib", "another prior journal is as good", 'require(same, "")', 'require(same || !same, "")'),
    ("book/lib", "an entry that is gone was never there", 'require(now.entries.len() >= prior.entries.len(), "")', 'require(now.entries.len() + 9 >= prior.entries.len(), "")'),
    ("book/lib", "the policy of another faction will do", "require(entity == policy.entity,", "require(entity.len() + 99 > policy.entity.len(),"),
    ("ledger/policy", "nobody says which part of the policy is wrong", 'read(row.at(key)?).map_err(|why| format!("{key}: {why}"))', "read(row.at(key)?)"),
    ("ledger/policy", "a wrong row of the policy has no name", 'format!("{key} {}{name}: {why}", at + 1)', 'format!("{key}: {why}")'),
    ("ledger/policy", "a way takes the time of a ship that nobody names", "out.ship.is_some() == (out.hours > 0)", "out.ship.is_none() || out.hours > 0"),
    ("ledger/policy", "a way uses up what it brings", 'require(out.needs.iter().all(|need| spot(need) != spot(&out.gives)), "")', 'require(out.needs.iter().any(|need| spot(need) != spot(&out.gives)), "")'),
    ("ledger/policy", "what outsiders paid needs no units", "out.depth.is_some_and(|units| units > 0)", "out.depth != Some(0)"),
    ("ledger/policy", "a place with a typing error has a price", "self.places.is_empty() || self.places.iter().any(|p| p.id == *place)", "!place.is_empty()"),
)


def tried(copy):
    built = subprocess.run(["tc", "build"], cwd=copy, capture_output=True, text=True)
    if built.returncode:
        return REFUSED, built.stdout + built.stderr
    done = subprocess.run([sys.executable, "-B", copy / "tests/book.py", copy / "build/inside/gaiap", "--failfast"], cwd=copy, capture_output=True, text=True)
    found = re.search(r"^(?:FAIL|ERROR): (\w+)", done.stderr, re.M)
    return found[1] if found else done.stderr[-500:] if done.returncode else NOT_NOTICED, done.stderr


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", default="", help="plant only the mistakes that this pattern finds")
    parser.add_argument("--part", default="1/1", help="K/N plants every Nth mistake from the Kth")
    args = parser.parse_args()
    part, parts = map(int, args.part.split("/"))
    rows, missed = [row for row in MISTAKES if re.search(args.only, f"{row[0]}: {row[1]}")][part - 1::parts], []
    with tempfile.TemporaryDirectory() as home:
        copy = Path(home) / "gaiap"
        shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns("build", ".git", "__pycache__"))
        subprocess.run(["git", "init", "--quiet", copy], check=True)
        clean, told = tried(copy)
        if clean != NOT_NOTICED:
            sys.exit(f"The tests fail without a mistake: {clean}\n{told}")
        for module, name, right, wrong in rows:
            crate, stem = module.split("/")
            file = copy / "crates" / crate / "src" / f"{stem}.rt"
            text = file.read_text()
            if text.count(right) != 1:
                sys.exit(f"{module} holds {right!r} {text.count(right)} times")
            file.write_text(text.replace(right, wrong))
            found, told = tried(copy)
            file.write_text(text)
            print(f"{module}: {name}: {found}", flush=True)
            if found in (NOT_NOTICED, REFUSED):
                missed.append(f"{module}: {name}: {found}\n{told[:1500]}")
    print(f"{len(rows)} mistakes planted, {len(missed)} not found", *missed, sep="\n")
    sys.exit(bool(missed))


if __name__ == "__main__":
    main()
