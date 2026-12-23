"""Plant one mistake at a time in gaiap close and see tests/close.py fail: tc check --only close_mutants --with [--only PATTERN] [--part K/N]"""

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
    ("frame", "the first moment of the period belongs to it", "if time <= period.from {", "if time < period.from {"),
    ("frame", "what came after the cutoff counts", "if past(entry.admitted, period.known) || past(", "if past("),
    ("frame", "what happened after the period counts", " || past(entry.effective, period.to) {", " {"),
    ("frame", "what nobody admitted counts", "(Some(time), Some(_)) =>", "(Some(time), _) =>"),
    ("frame", "members are not close to the faction", '["self", "member", "related"]', '["self", "related", "related"]'),
    ("frame", "a wallet has no keeper", "self.kinds.get_key_value(name).map(|own| *own.0)", "self.kinds.get_key_value(place).map(|own| *own.0)"),
    ("frame", "separate books may mix", "if book(j.element(m.from)) == book(j.element(m.to)) { continue; }", "if book(j.element(m.from)) == book(j.element(m.from)) { continue; }"),
    ("trail", "the oldest of two equal entries is dropped first", "(entry.0, u32::MAX - entry.1)", "(entry.0, entry.1)"),
    ("trail", "entries that cancel out are named", "if size == 0 { return; }", ""),
    ("frame", "entries of one moment stand by name, not by when they were booked", "[entry.effective, entry.admitted]", "[entry.effective, None]"),
    ("view", "credits moved between our tills are received and paid", "if gives && takes { return Ok(()); }", ""),
    ("view", "an explained gap stays in the cash flow", "if m.clears.is_none() { return Ok(None); }", "if m.clears.is_none() || m.amount > 0 { return Ok(None); }"),
    ("view", "explaining an old gap takes back a flow of this period", "stage(entry, &self.period) != Stage::During || ", ""),
    ("view", "an explained gap is forgotten, not moved", "if !gives && !takes { self.flows.push(Flow { amount, other: if gap.inward { from } else { to }, ..undo }); }", ""),
    ("lines", "moves inside a line are in and out", "now.during(at) && of[m.from as usize].0 != of[m.to as usize].0", "now.during(at)"),
    ("lines", "old moves are in and out of this period", "now.during(at) && of[", "of["),
    ("lines", "rows that came and went crowd out the others", "f.rows.min(lasting)", "f.rows"),
    ("lines", "losses are called costs of running", '"casualties" | "shrinkage" => "loss"', '"casualties" => "loss"'),
    ("lines", "what does not repeat is said to repeat", "J::Bool(line.class.repeats)", "J::Bool(true)"),
    ("lines", "the gaps found and missing are swapped", '("in", gross[0]), ("out", gross[1])', '("in", gross[1]), ("out", gross[0])'),
    ("cash", "restricted credits are free", 'if f.class(cell).line == "cash" { out.free', "if f.own(cell) { out.free"),
    ("cash", "the lowest purse is taken in the middle of a moment", "if time != last && sum < low.0", "if sum < low.0"),
    ("cash", "the lowest purse forgets the opening", "if sum < low.0 { (sum, last) } else { low }", "(sum, last)"),
    ("cash", "a flow that comes back is a new one", "if flow.inward { self.into += flow.amount; } else { self.out += flow.amount; }",
     "if flow.inward == (flow.amount > 0) { self.into += flow.amount.abs(); } else { self.out += flow.amount.abs(); }"),
    ("equity", "corrections hide in the opening", "opening: net.opening - corrections", "opening: net.opening"),
    ("equity", "corrections are told without the last statement", "past.then.period.to == now.period.from", "past.then.period.to <= now.period.from"),
    ("equity", "gaps are paid in", '(Element::Equity, "opening") => "brought-in"', '(Element::Equity, "opening" | "unidentified") => "brought-in"'),
    ("equity", "all of the result repeats", "if class.repeats { out.repeatable += gained; }", "if class.repeats || true { out.repeatable += gained; }"),
    ("goods", "goods carried to another place are sold there", "if takes && same { cost.moved -= amount; }", "if false { cost.moved -= amount; }"),
    ("goods", "carried goods vanish on the way", "self.piles[to].moved += amount;", ""),
    ("goods", "found goods make the others cheaper", 'Element::In if CHART[class].code != "in:found" => came', "Element::In => came"),
    ("goods", "goods without a price have one", "Element::Held => self.unpriced += closing,", "Element::Held => {}"),
    ("goods", "fitted modules carry the cost of the stock", '(line == "in-service", [item', "(false, [item"),
    ("goods", "goods that cost nothing have an unknown cost", "if units > 0 && cost >= 0", "if units > 0 && cost > 0"),
    ("goods", "units without a cost make the others cheaper", "if priced { known } else { -known }", "if priced { known } else { 0 }"),
    ("gaps", "an explained gap stays open", "name.and_then(|name| explained.get(&name)).copied().unwrap_or(0)", "name.and_then(|name| explained.get(&name)).copied().unwrap_or(0) * 0"),
    ("gaps", "a found good is worth less than its part", "(whole + units - 1) / units", "whole / units"),
    ("gaps", "the cost of missing goods is missing credits", '!matches!(f.class(other).line, "stock" | "plant" | "work-in-progress")', '!matches!(f.class(other).line, "plant" | "work-in-progress")'),
    ("trust", "gaps of earlier periods count again", ".filter(|gap| now.during(gap.at))", ""),
    ("trust", "found and missing cancel out", "out.gaps += worth;", "out.gaps += if gap.found { worth } else { -worth };"),
    ("trust", "the share is rounded down", "Some((part + moved - 1) / moved)", "Some(part / moved)"),
    ("trust", "the share looks only at what was received", "let moved = out.received + out.paid;", "let moved = out.received;"),
    ("trust", "gaps are fine if nothing else moved", "if moved > 0 { Some((part + moved - 1) / moved) } else { None }", "if moved > 0 { Some((part + moved - 1) / moved) } else { Some(0) }"),
    ("trust", "books above the limit are sound", "share <= self.limit", "share <= 2 * self.limit"),
    ("trust", "a failing check changes nothing", "failing.is_empty() && ", ""),
    ("trust", "goods without a cost are not told", "out.unknown += 1;", ""),
    ("trust", "what was not counted counts", "if spot.sure() { sum.counted += spot.cost; }", "sum.counted += spot.cost;"),
    ("counts", "an old count is good enough", "time.saturating_add(f.p.limits.fresh)", "time.saturating_add(f.p.limits.idle)"),
    ("counts", "a ship is another one at each place", "if self.things.contains(shelf.lot) { Shelf { place: \"\", ..shelf } } else { shelf }", "shelf"),
    ("counts", "a gap from before the last count is still a difference", "time.is_some() && time == spot.times.last().copied()", "time.is_some()"),
    ("counts", "the last count is not the one that counts", "if spot.times.last() <= own.times.last() { spot.counted", "if spot.counted.is_none() { spot.counted"),
    ("counts", "goods set aside need a count of their own", 'matches!(f.class(*cell).code, "asset:cash" | "held:free")', 'matches!(f.class(*cell).code, "asset:cash" | "held:free" | "held:reserved")'),
    ("claims", "the newest debt is paid first", "out.since = Some(out.since.unwrap_or(*time).min(*time));", "out.since = Some(out.since.unwrap_or(*time).max(*time));"),
    ("claims", "an old debt is late before its day", "due.map_or(age > f.p.limits.idle, |due| due < now.period.to)", "age > f.p.limits.idle"),
    ("claims", "a debt is late on its day", "|due| due < now.period.to)", "|due| due <= now.period.to)"),
    ("claims", "who was paid too much still owes nothing", "OURS => THEIRS, THEIRS => OURS, _ => normal", "_ => normal"),
    ("claims", "a pledge can be late", "if late && WAITS.contains(&out.kind)", "if late"),
    ("claims", "a debt of one day is older than a day", "position(|step| age <= step.1", "position(|step| age < step.1"),
    ("claims", "a pledge is a promise", 'Some(if pledged { "pledged-by-us" } else { "at-risk" })', 'Some("at-risk")'),
    ("jobs", "goods of others are not in the hold", ' || class.code == "held:custody" { add(&mut self.inside', " { add(&mut self.inside"),
    ("jobs", "a silent job goes on running", "last.saturating_add(f.p.limits.idle) < f.p.period.to", "last.saturating_add(9 * f.p.limits.idle) < f.p.period.to"),
    ("jobs", "a lost answer is only an old one", 'if self.kind == "unresolved" { "unresolved" } else if idle', "if idle"),
    ("jobs", "a hall that is being built costs nothing", ' || account.starts_with("asset:plant:building")', ""),
    ("jobs", "the ship of a trip is not named", "if let Some(cell) = busy { self.with = f.at(cell).lot; }", ""),
    ("jobs", "a job began when it was last heard of", "if delta > 0 && kind(f, cell).is_some() { started = Some(*job); }", "started = Some(*job);"),
    ("hours", "a new ship was ours the whole period", "entry.effective.unwrap_or(now.period.to).max(now.period.from)", "now.period.from"),
    ("hours", "a sold ship is still ours", "self.here = delta > 0;", "self.here = true;"),
    ("hours", "machines that nobody flies are ships", "ships.retain(|_, own| kinds.contains(own.kind));", ""),
    ("hours", "hours may grow beyond all numbers", "self.owned.checked_add(time)", "Some(self.owned + time)"),
    ("hours", "a ship without a pilot is silent from the start", "own.last = entry.effective;", "own.last = own.last.or(entry.effective);"),
    ("tree", "a place that the policy does not list is lost", "others.extend(listed.iter().filter_map(|own| own.1));", ""),
    ("cuts", "a cost stays at the lowest level", "for sum in &direct { sums.push(tree.rolled(sum)?); }", "for sum in &direct { sums.push(sum.clone()); }"),
    ("cuts", "promises do not use up a ceiling", " - self.sum(Sum::Committed, at);", ";"),
    ("cuts", "a ceiling is for one period", "ceiling - self.sum(Sum::CostToDate, at)", "ceiling - self.sum(Sum::Cost, at)"),
    ("cuts", "a rule is in force before anybody knew it", "f.p.in_force(node.name, f.p.period.to, f.p.period.known) else", "f.p.in_force(node.name, f.p.period.to, u64::MAX) else"),
    ("outcomes", "a project starts again every period", 'matches!(f.p.purposes[at].level.as_str(), "project" | "order")', 'matches!(f.p.purposes[at].level.as_str(), "order")'),
    ("outcomes", "a goal without a record is missed", '(_, None) => "unknown"', '(_, None) => "short"'),
    ("outcomes", "more than the goal is less than nothing missing", "(goal - achieved).max(0)", "goal - achieved"),
    ("members", "what a member took out is paid in", "TAKEN_OUT | FOR_WORK => turnover", "FOR_WORK => turnover"),
    ("members", "what we owe a member is what it owes us", "OWED => -now.closing(cell)", "OWED => now.closing(cell)"),
    ("members", "waiting is working", '"working" | "travelling") { own.worked', '"working" | "travelling" | "waiting") { own.worked'),
    ("shares", "a close party is an insider", '"self" | "member") { issue.outside', '"self" | "member" | "related") { issue.outside'),
    ("shares", "shares handed on are new shares", "else { &mut issue.transferred }", "else { &mut issue.issued }"),
    ("shares", "a bond is a share", 'own.0.0.starts_with("share:") && ', ""),
    ("shares", "credits set aside are received", "if f.own(other) { sums[2] += delta; } else if delta > 0", "if delta > 0"),
    ("questions", "small questions come first", "(Reverse(own.worth), own.kind", "(own.worth, own.kind"),
    ("questions", "the count is asked about, not the time before it", "filter(|count| Some(*count) < time)", "filter(|count| Some(*count) <= time)"),
    ("questions", "nobody asks the keeper first", "keeper.into_iter().chain(others.into_iter().map(|own| own.1))", "others.into_iter().map(|own| own.1).chain(keeper)"),
    ("questions", "whoever moved goods after the gap is asked", "time > row.since && time <= row.seen", "time > row.since"),
    ("questions", "a ship that was sold is looked for", "if !own.here || !silent", "if !silent"),
    ("questions", "a paused goal is asked for", '|rule| rule.status == "active")', "|_| true)"),
    ("questions", "a debt is late since it began", "since: own.due.or(own.since)", "since: own.since"),
    ("questions", "nobody plans, and everything lacks a purpose", "now.during(*at) && !f.p.purposes.is_empty()", "now.during(*at)"),
    ("questions", "an entry without a time is worth its largest unit", 'filter(|m| f.unit(m.from as usize) == "cr").map', "filter(|m| m.amount > 0).map"),
    ("notes", "half is more than half", "if 2 * *amount > buyers", "if 2 * *amount >= buyers"),
    ("notes", "late records are not told", "now.stage(at) == Stage::Hidden && happened(at)", "false && happened(at)"),
    ("notes", "every late record is a correction", "now.stage(at) == Stage::Before && !past.then.visible(at)", "now.stage(at) == Stage::Before"),
    ("rows", "the merged row forgets one row", "rest.iter().filter_map(|row| row.get(key))", "rest.iter().skip(1).filter_map(|row| row.get(key))"),
    ("rows", "the lightest rows are shown", "(Reverse(rows[*at].0), *at)", "(rows[*at].0, *at)"),
    ("statement", "the checks read only the rows that are shown", "page(&f.unmerged(), ", "page(f, "),
    ("statement", "the prior period may reach into this one", "if !same && last.to > now.from", "if !same && last.to > now.to"),
    ("issued", "a statement of another epoch is the last one", ' || word(last, "epoch") != f.j.epoch', ""),
    ("issued", "a line that is gone was never told", 'for (own, amount) in told { check.same(&own.join(":"), amount, 0); }', ""),
    ("audit", "a changed status is not noticed", "J::Bool(holds && says == [status; 3])", "J::Bool(holds)"),
    ("audit", "a printed failure is not noticed", 'holds = holds && row.at("holds")?.flag()?;', 'holds = holds && (row.at("holds")?.flag()? || true);'),
    ("audit", "a share may be larger than it is", 'check.same("share", share, (part + moved - 1) / moved)', 'check.most("share", (part + moved - 1) / moved, share)'),
    ("audit", "a missing row of the trial balance is not noticed", 'for (own, [_, last]) in sums { check.same(&own.join(":"), 0, last); }', ""),
    ("audit", "an amount may be written in two ways", "amount.to_string() == text && ", ""),
    ("audit", "an amount may be larger than any journal", " && amount.unsigned_abs() < LARGEST", ""),
)


def chosen():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", default="", help="plant only the mistakes that this pattern finds")
    parser.add_argument("--part", default="1/1", help="K/N plants every Nth mistake from the Kth")
    parser.add_argument("--seeds", default="0-120", help="random journals for each mistake")
    args = parser.parse_args()
    part, parts = map(int, args.part.split("/"))
    return [row for row in MISTAKES if re.search(args.only, f"{row[0]}: {row[1]}")][part - 1::parts], args.seeds


def tried(copy, seeds):
    built = subprocess.run(["tc", "build"], cwd=copy, capture_output=True, text=True)
    if built.returncode:
        return REFUSED, built.stdout + built.stderr
    program = copy / "build" / "inside" / "gaiap"
    done = subprocess.run([sys.executable, "-B", copy / "tests" / "close.py", program, seeds, "--failfast"], cwd=copy, capture_output=True, text=True)
    found = re.search(r"^(?:FAIL|ERROR): (\w+)", done.stderr, re.M)
    return found[1] if found else done.stderr[-500:] if done.returncode else NOT_NOTICED, done.stderr


def main():
    rows, seeds = chosen()
    missed = []
    with tempfile.TemporaryDirectory() as home:
        copy = Path(home) / "gaiap"
        shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns("build", ".git", "__pycache__"))
        subprocess.run(["git", "init", "--quiet", copy], check=True)
        clean, wrong = tried(copy, seeds)
        if clean != NOT_NOTICED:
            sys.exit(f"The tests fail without a mistake: {clean}\n{wrong}")
        for module, name, right, wrong in rows:
            file = copy / "crates" / "close" / "src" / f"{module}.rt"
            text = file.read_text()
            if text.count(right) != 1:
                sys.exit(f"{module} holds {right!r} {text.count(right)} times")
            file.write_text(text.replace(right, wrong))
            found, told = tried(copy, seeds)
            file.write_text(text)
            print(f"{module}: {name}: {found}", flush=True)
            if found in (NOT_NOTICED, REFUSED):
                missed.append(f"{module}: {name}: {found}\n{told[:1500]}")
    print(f"{len(rows)} mistakes planted, {len(missed)} not found", *missed, sep="\n")
    sys.exit(bool(missed))


if __name__ == "__main__":
    main()
