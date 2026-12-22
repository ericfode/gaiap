"""Plant one mistake at a time in gaiap flows, four side by side, and see the tests in flow.py catch each: flow_mutants.py [K/N or words of a name]"""

import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

SHELL = """#![dialect(Rust)]

fn main() {
    let args: Vec<String> = std::env::args().skip(2).collect();
    match flow::cli(&args) {
        Ok(text) => print!("{text}"),
        Err(told) => {
            eprintln!("{told}");
            std::process::exit(1);
        }
    }
}
"""
CRATES = {"posting": [], "views": ["posting"], "tally": ["posting", "views"], "wire": [], "ledger": ["wire", "posting"], "flow": ["wire", "ledger", "tally"], "shell": ["flow"]}
MUTANTS = (
    ("tax is a use like any other", "roles", '"expense:tax" | "expense:penalty" => End::Taxed,', ""),
    ("a gap is a loss", "roles", '"out:missing" | "equity:unidentified" => End::Unexplained,', '"out:missing" | "equity:unidentified" => End::Lost,'),
    ("what is wasted is used", "roles", '"expense:idle" | "expense:waste" => End::Wasted,', ""),
    ("a building is equipment while it is built", "scope", 'else if self.text(cell.account).starts_with("asset:plant:building") { Spot::Job }', ""),
    ("goods are used before they arrive in the same entry", "engine", "if shops.contains(&lots(m.from)) { 2 } else { 0 }", "2"),
    ("a product takes part in its own making", "engine", "if shops.contains(&lots(m.from)) { 2 } else { 0 }", "0"),
    ("parts wait until the product is there", "engine", "if *feeds { return 1; }", "if *feeds { return 2; }"),
    ("a reserve is a shelf of its own", "scope", 'self.class(at).code == "held:reserved" && ', "at == u32::MAX && "),
    ("one pool of cost is one for each place", "scope", "if self.policy.pools == Pools::Entity { NONE } else { place }", "place"),
    ("a hole is never filled", "pots", "sum(&more).min(self.hole as u128) as u64", "sum(&more).min(0) as u64"),
    ("what was not there leaves no hole", "pots", "self.hole = grown(self.hole, amount)?;", "self.hole = grown(self.hole, amount / u64::MAX)?;"),
    ("a job has no claim on what it brought", "labels", "else if !job.is_none() && label.owner == job { 1 }", "else if job.is_none() && label.owner == job { 1 }"),
    ("a trip has no claim on its cargo", "labels", "self.batches[label.batch as usize].lot == lot { 0 }", "self.batches[label.batch as usize].lot == lot { 2 }"),
    ("who carries goods never owns them", "labels", "None | Some(End::Lost | End::Wasted | End::Returned) => turn.job.is_none(),", "None | Some(End::Lost | End::Wasted | End::Returned) => true,"),
    ("what is missing goes to who counted it", "labels", "Some(end) => end == End::Unexplained,", "Some(_) => false,"),
    ("what was there counts as new", "labels", "if self.scope.inside(step.rank) { self.origins[at as usize].added.add(step.rank, amount as i128); }", "self.origins[at as usize].added.add(step.rank, amount as i128);"),
    ("goods handed over before the period count", "labels", "if old.owner != new.owner && step.from != NO && self.scope.inside(rank) {", "if old.owner != new.owner && step.from != NO {"),
    ("what happened before the period is booked in it", "labels", "if self.scope.inside(rank) { self.books.entry(line).or_default().add(rank, size); }", "self.books.entry(line).or_default().add(rank, size);"),
    ("the first trip gets the whole price", "labels", "for (at, amount) in share(size, &sold)? {", "for (at, amount) in share(size, &sold[..1])? {"),
    ("a sale that came back still brought its price", "labels", "price.signum() * amount as i128", "amount as i128"),
    ("goods that came back stay sold", "labels", "self.batches[old.batch as usize].fate(was).add(kind, -size);", ""),
    ("a trip takes from itself", "labels", "if lifts && !lot.is_none() { return; }", ""),
    ("a trip hides what it lost", "labels", "if matches!(end, End::Lost | End::Wasted) && kind == Kind::Money && !lot.is_none() {", "if matches!(end, End::Wasted) && kind == Kind::Money && !lot.is_none() {"),
    ("a gap from before the period opens again", "labels", "Gap::Late => return Ok(())", "Gap::Late => (true, size)"),
    ("an explained gap stays open", "labels", "Gap::Back(missing) => (missing, -size)", "Gap::Back(missing) => (missing, 0)"),
    ("what a trip brought still lies where it took it", "labels", "self.lay(turn.lot, turn.gets, turn.lands)", "self.lay(turn.lot, turn.gets, turn.takes)"),
    ("a trip takes goods where it brings them", "labels", '("stock", turn.takes)', '("stock", turn.lands)'),
    ("goods are handed over where they go", "labels", "item: turn.gives, place: turn.takes", "item: turn.gives, place: turn.lands"),
    ("a new delivery does not wake a shelf", "labels", "if step.to != NO && step.fresh { self.shelves[step.to as usize].last = step.rank; }", ""),
    ("a loss counts as use", "labels", " || turn.end.is_some_and(End::loses) { return; }", " { return; }"),
    ("a bill is goods that were bought", "labels", 'Spot::Stock | Spot::Plant | Spot::Right) { "bought" } else { "paid" }', 'Spot::Stock | Spot::Plant | Spot::Right) { "bought" } else { "bought" }'),
    ("a correction changes nothing", "scope", "if chain.len() == 1 { continue; }", "if !chain.is_empty() { continue; }"),
    ("what was learned too late is used", "scope", " || entry.admitted.is_some_and(|time| time > period.known)", ""),
    ("the first moment belongs to the period", "scope", "one.0 <= policy.period.from", "one.0 < policy.period.from"),
    ("an entry without a time is dropped in silence", "scope", "if loose.contains(&first) { undated.push(root.id); continue; }", "if loose.contains(&first) { continue; }"),
    ("a trip forgets its ship", "scope", 'if mark && word == "busy" && opens { ship = lot; }', ""),
    ("a trip ends as soon as it begins", "scope", "if opens { None } else { Some(time) }", "Some(time)"),
    ("a line does not ask its trip for a purpose", "scope", "if named.is_none() { self.works.get(&self.lot(entry, m)).map(|work| work.job).unwrap_or(NONE) } else { named }", "named"),
    ("a refund is income", "went", "if back { -size } else { size }", "size"),
    ("credits between two places have left", "went", "if pays == gets { return Ok(()); }", ""),
    ("the hours of a trip name the trip", "went", "scope.works.get(&named).map(|work| work.ship).unwrap_or(named)", "named"),
    ("a ship works while it is idle", "went", "if sign > 0 && !rests && !ship.is_none()", "if sign > 0 && !ship.is_none()"),
    ("what is only told is reached", "went", '"outcome:claimed" => true', '"outcome:claimed" => false'),
    ("a payout needs a purpose", "went", '"unexplained", "distributed", "contributed"].contains(&name)', '"unexplained", "contributed"].contains(&name)'),
    ("a part that came back is no move", "open", 'if sign < 0 && code != "memo:due" { row.moved = time; }', ""),
    ("a new claim is as old as the last one", "open", "if rested && row.live() {", "if rested && row.live() && row.since == time {"),
    ("every open order is a lost answer", "open", 'self.marks > 0 && ["unresolved", "uncertain"].contains(&self.kind)', "self.marks > 0"),
    ("the shelves share one cost by number", "table", "let mut weights: Vec<u64> = shelves.iter().map(|row| (row.units - row.unpriced).max(0) as u64).collect();", "let mut weights: Vec<u64> = shelves.iter().map(|_| 1).collect();"),
    ("units without a price share the cost", "table", "(row.units - row.unpriced).max(0) as u64", "row.units.max(0) as u64"),
    ("a module is a ship of its own", "table", 'else { (key.lot, "", NONE) }', "else { (key.lot, key.item, NONE) }"),
    ("a ship keeps a trip that has ended", "table", "if work.ended.is_none() { row.0 = row.0.max(Some((work.first, *lot))); }", "row.0 = row.0.max(Some((work.first, *lot)));"),
    ("what is found makes up for what is missing", "table", "else { out.goods_found += sum.amount; }", "else { out.goods_missing -= sum.amount; }"),
    ("waste is a cost and no loss", "table", "Element::Expense if end(class) == End::Lost || end(class) == End::Wasted =>", "Element::Expense if end(class) == End::Lost =>"),
    ("trips from before the period are listed", "table", "row.1.ended.is_none_or(|time| time > from)", "row.1.ended.is_none_or(|time| time > from || from > 0)"),
    ("a trip earns what it lost", "table", "batch.received - batch.sold.cost - batch.used.cost - batch.lost.cost", "batch.received - batch.sold.cost - batch.used.cost"),
    ("the smallest holder owns the shelf", "table", "let best = rows.values().max()?;", "let best = rows.values().min()?;"),
    ("goods without a cost earn", "verdict", 'if whole.unpriced && result >= 0 { return ("unknown", "It sold goods, and nobody knows what they had cost"); }', ""),
    ("a job does not answer for those below it", "verdict", "next.extend(id.and_then(|id| under.get(id)).into_iter().flatten().map(|id| Some(*id)));", ""),
    ("a closed order is unfinished", "verdict", "let ends = !closed && ", "let ends = "),
    ("one goal of two is enough", "verdict", "goals.clone().all(", "goals.clone().any("),
    ("a goal that nobody measured is missed", "verdict", "goals.clone().any(|row| row.told && ", "goals.clone().any(|row| "),
    ("a claim is a measurement", "went", "if claimed { row.claimed += sign * m.amount as i128; }", "if claimed { (row.claimed, row.told) = (row.claimed + sign * m.amount as i128, true); }"),
    ("nobody measured it, so it is zero", "report", "if row.told { big(row.achieved) } else { J::Null }", "big(row.achieved)"),
    ("a job that is to earn needs its goals", "verdict", 'job.aim != "earn" && goals.count() > 0', "goals.count() > 0"),
    ("who gives less than it used feeds", "verdict", "if whole.given > 0 && whole.given >= whole.used {", "if whole.given > 0 {"),
    ("a ship on a trip rests", "findings", "if works && ship.trip.is_none() && ", "if works && "),
    ("a hall that never flew is an idle ship", "findings", 'kinds.contains(ship.kind.as_str()) || ship.id.starts_with("ship:")', "true"),
    ("goods of a running trip lie still", "findings", "if waits || row.units <= 0", "if row.units <= 0"),
    ("what is to be kept lies still", "findings", "let spare = row.units - keep as i128;", "let spare = row.units - keep as i128 / i128::MAX;"),
    ("a claim is late before it is due", "findings", "row.due <= self.now as i128", "row.due > 0"),
    ("one short trip makes the next one late", "findings", "const FEW: usize = 3;", "const FEW: usize = 1;"),
    ("an accident makes a route lose", "findings", "row.1 += lot.result + lot.lost.iter().map(|line| line.amount).sum::<i128>();", "row.1 += lot.result;"),
    ("a trip that sells nothing loses", "findings", "if received <= 0 || result >= 0 { continue; }", "if result >= 0 { continue; }"),
    ("a ceiling holds only for the job itself", "findings", "next = purpose.parent.as_deref().and_then(|id| policy.purpose(id));", "next = None;"),
    ("credits set aside are not charged", "findings", '"asset:restricted" | "asset:advance" => true,', '"asset:restricted" | "asset:advance" => false,'),
    ("a ceiling is passed again each day", "findings", "row.1.or(Some(scope.time(rank)))", "Some(scope.time(rank))"),
    ("a price of last week counts", "findings", " && offer.at.abs_diff(deal.time) <= policy.limits.fresh", ""),
    ("a deal happens where the credits are", "findings", "if sells { m.from } else { m.to }", "if sells { m.to } else { m.from }"),
    ("one bid buys from everybody", "findings", "(open, offer.left) = (open - units, offer.left - units as u64);", "open -= units;"),
    ("a price elsewhere counts here", "findings", "offer.item == deal.item && offer.station == place", "offer.item == deal.item"),
    ("a counter is no part of its station", "findings", 'if row.kind == "station" { return at; }', "if row.id == place { return at; }"),
    ("a tenth of idle time is worth a question", "findings", "const QUARTER: i128 = 4;", "const QUARTER: i128 = 10;"),
    ("lost goods without a price were used", "findings", "End::Sold | End::Used | End::MadeInto)) {", "End::Sold | End::Used | End::MadeInto | End::Lost)) {"),
    ("a trail keeps what came back", "trace", "if within && leaves.is_some_and(|end| wants(end, old)) { mine.0 -= amount as i128; }", ""),
    ("a trail does not see the hole that it fills", "trace", "self.end(Way { end: End::Overdrawn, ..labels.way(step.to, labels.label(*colour).owner) }, step.rank, size);", ""),
    ("a trail tells what happened before the period", "trace", "for (at, turned) in labels.tape.iter().enumerate().filter(|row| facts.scope.inside(row.1.step.rank)) {", "for (at, turned) in labels.tape.iter().enumerate() {"),
    ("a sale brought the price of all goods in the entry", "trace", " && scope.item(side.0) == way.item", ""),
    ("a short list keeps the smallest", "report", "std::cmp::Reverse(size(&rows[*at]).map(|amount| amount.abs()))", "size(&rows[*at]).map(|amount| amount.abs())"),
    ("the rest is the sum of what is shown", "report", "order.iter().skip(most).filter_map", "order.iter().take(most).filter_map"),
    ("the smallest entries are named", "refs", "if self.kept[at].1 < self.kept[least].1 { least = at; }", "if self.kept[at].1 > self.kept[least].1 { least = at; }"),
    ("an entry counts once for each move", "refs", "if self.count == 0 || self.last != rank {", "if self.count == 0 || self.last <= rank {"),
)


def workshop(folder):
    for part in ("toolchain", "schema", "tests", *(f"crates/{crate}" for crate in CRATES if crate != "shell")):
        shutil.copytree(ROOT / part, folder / part, ignore=shutil.ignore_patterns("__pycache__"))
    (folder / "crates/shell/src").mkdir(parents=True)
    (folder / "crates/shell/src/main.rt").write_text(SHELL)
    rows = [f'[crate.{crate}]\npath = "crates/{crate}"\ndeps = {json.dumps(["core", "std", *deps])}\n' for crate, deps in CRATES.items()]
    (folder / "crates.toml").write_text("\n".join(rows) + "binary = true\n")
    subprocess.run(["git", "init", "--quiet", folder], check=True)


def caught(folder):
    done = subprocess.run(["tc", "build"], cwd=folder, capture_output=True, text=True)
    if done.returncode:
        return None, f"NOT BUILT {(done.stdout + done.stderr)[-900:]}"
    import flow
    flow.PROGRAM = str(folder / "build" / "inside" / "gaiap")
    tests = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(case) for case in (flow.Rules, flow.Verdicts, flow.Findings, flow.Trails, flow.Words))
    result = unittest.TextTestRunner(stream=io.StringIO(), failfast=True).run(tests)
    if not result.wasSuccessful():
        return (result.failures + result.errors)[0][0].id().split(".")[-1], None
    for seed in range(40):
        try:
            wrong = flow.drawn(seed)[1]
        except AssertionError as told:
            wrong = str(told)
        if wrong:
            return f"random book {seed}", None
    return None, None


def plant(rows):
    told = []
    with tempfile.TemporaryDirectory() as home:
        folder = Path(home) / "copy"
        workshop(folder)
        for name, module, old, new in rows:
            path = folder / "crates" / "flow" / "src" / f"{module}.rt"
            text = path.read_text()
            if text.count(old) != 1:
                told.append((name, None, f"{module}.rt holds it {text.count(old)} times"))
                continue
            path.write_text(text.replace(old, new))
            told.append((name, *caught(folder)))
            path.write_text(text)
    return told


def main():
    word = sys.argv[1] if len(sys.argv) > 1 else "1/1"
    part, _, parts = word.partition("/")
    rows = MUTANTS[int(part) - 1::int(parts)] if parts.isdigit() else [row for row in MUTANTS if word in row[0]]
    with ProcessPoolExecutor(4) as pool:
        told = sorted(row for rows in pool.map(plant, [rows[at::4] for at in range(4) if rows[at::4]]) for row in rows)
    for name, by, wrong in told:
        print(f"caught: {name}, by {by}" if by else f"MISSED: {name}. {wrong or ''}")
    if any(by is None for _, by, _ in told) or not told:
        sys.exit("Some mistakes were not caught")


if __name__ == "__main__":
    main()
