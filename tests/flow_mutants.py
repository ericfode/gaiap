"""Plant one mistake at a time in gaiap flows, four side by side, and see the tests in flow.py catch each: flow_mutants.py [K/N or words of names, with | between them]"""

import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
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
    ("what is wasted is used", "roles", '"expense:waste" => End::Wasted,', ""),
    ("a building is equipment while it is built", "scope", 'else if self.text(cell.account).starts_with("asset:plant:building") { Spot::Job }', ""),
    ("goods leave a shelf before others come in", "tick", "self.coming[step.from as usize] > 0)", "false)"),
    ("a product takes part in its own making", "tick", "            Role::Made if self.parts[step.rank] > 0 => When::BeforeItsParts,\n", ""),
    ("a craft waits for the parts of every other", "tick", "self.parts[step.rank] > 0", "self.parts.iter().any(|left| *left > 0)"),
    ("what is found comes in like a purchase", "tick", "            Role::Found => When::Found,\n", ""),
    ("a count does not come last", "tick", "            Role::Missing => When::Missing,\n", ""),
    ("goods are overdrawn before what was found is there", "tick", "    Found,\n    Overdrawn,\n", "    Overdrawn,\n    Found,\n"),
    ("each shelf of a chain is overdrawn", "tick", "(false, true) => When::InEmptyCircle", "(false, true) => When::Overdrawn"),
    ("a circle begins where nothing is", "tick", "(true, true) => When::InCircle", "(true, true) => When::InEmptyCircle"),
    ("an explanation comes before its count", "tick", "    Missing,\n    InEmptyCircle,\n", "    InEmptyCircle,\n    Missing,\n"),
    ("a product comes before the parts in a circle", "tick", "    InCircle,\n    BeforeItsParts,\n", "    BeforeItsParts,\n    InCircle,\n"),
    ("the last in the file takes first", "tick", "for at in (0..self.waiting.len()).rev()", "for at in 0..self.waiting.len()"),
    ("a line waits though there is just enough", "tick", ">= step.amount", "> step.amount"),
    ("each entry is a tick of its own", "engine", "take_while(|rank| scope.time(*rank) == scope.time(first))", "take(1)"),
    ("sales of one tick share their prices", "labels", "self.sales.remove(&rank).unwrap_or_default()", "std::mem::take(&mut self.sales).into_values().flatten().collect::<Vec<_>>()"),
    ("an entry counts once for each move", "refs", ".filter(|row| row.0 == rank)", ".filter(|row| row.0 == rank && row.1 == 0)"),
    ("a claim on a ship is as old as its trip", "open", ' && !word.starts_with("busy")', ""),
    ("what came back is still a start", "trace", "trail.starts.into_iter().filter(|row| row.1 != 0)", "trail.starts.into_iter()"),
    ("a goal of nothing is reached without a record", "verdict", "all(|row| row.told && ", "all(|row| "),
    ("what was brought is of the step that the program took last", "labels", "batch.rank = batch.rank.max(step.rank);", "batch.rank = step.rank;"),
    ("goods that landed before the period are a deal", "findings", " && scope.inside(batch.rank)", ""),
    ("an explanation and a new gap that go the same way are one", "scope", "position(|m| m.clears.is_none() && ", "position(|m| "),
    ("every finding asks the same", "findings", "ASKS.iter().find(|row| row.0 == kind)", "ASKS.iter().next()"),
    ("a right is part of the ship", "table", "if right || key.lot.is_none() {", "if key.lot.is_none() {"),
    ("pilots who waited for nothing are asked about", "findings", "if sum.amount <= 0 || ", "if "),
    ("who was paid is not named", "scope", "or(pick(self.cell(m.to).at))", "or(pick(self.cell(m.from).at))"),
    ("a hole that was filled before the period is an end in it", "trace", "if within && wants(End::Overdrawn, new)", "if wants(End::Overdrawn, new)"),
    ("whom it is owed to is not named", "scope", "or(pick(self.cell(m.from).at))", "or(pick(self.cell(m.to).at))"),
    ("a receipt for older goods explains nothing", "went", "if paid == 1 && !scope.inside(root)", "if !scope.inside(root)"),
    ("goods on offer are never still", "findings", " && (open.work() || open.doubt())", ""),
    ("a correction that stands first in the file is an entry of its own", "scope", "order.sort_by_key(|at| journal.entries[*at].revision);", ""),
    ("goods that are lost beside a sale bring a price", "labels", "if end == End::Sold && kind == Kind::Goods {", "if kind == Kind::Goods {"),
    ("goods that come back beside a sale cost a price", "labels", "if was == End::Sold && kind == Kind::Goods {", "if kind == Kind::Goods {"),
    ("a line of the books opens a trip", "scope", "if !(mark && WORKS.contains(&word)) && !gathers { continue; }", "if !WORKS.contains(&word) && !gathers { continue; }"),
    ("what is bought beside a sale is sold", "findings", 'scope.class(to).code != "out:sold" || ', ""),
    ("the trip that began first uses up the offer", "findings", "out.sort_by_key(|deal| (deal.rank, deal.item, deal.bid, scope.text(deal.job), scope.text(deal.place), deal.units, deal.amount));", ""),
    ("a job that only misses credits has no row", "table", "named.extend(labels.holes.keys().map(|hole| hole.job));", ""),
    ("a craft that says what it makes is no craft", "open", ' && !word.starts_with("product")', ""),
    ("a shelf is there before it is", "scope", "scope.cells().filter(|at| scope.spot(*at) == Spot::Stock)", "(0..journal.cells.len() as u32).filter(|at| scope.spot(*at) == Spot::Stock)"),
    ("credits are set aside before they are", "findings", "scope.cells().filter(", "(0..scope.journal.cells.len() as u32).filter("),
    ("a ship keeps a name that was corrected", "went", "if !names.contains(&item) { names.push(item); }", "names.insert(0, item);"),
    ("a ship is called after what is gone", "table", ".find(|name| here.contains(&(*lot, *name)))", ".find(|_| true)"),
    ("a ship stands where it was first", "table", "if stands > *best { *best = stands; }", "if stands < *best { *best = stands; }"),
    ("jobs hand on in the order of the file", "table", "seen: load.refs.seen(self.scope) }).collect();\n        out.sort();", "seen: load.refs.seen(self.scope) }).collect();"),
    ("hours stand in the order of the file", "table", "        }\n        out.sort();\n        Ok(out)", "        }\n        Ok(out)"),
    ("trips stand in the order of the file", "table", "out.sort_by(|a, b| a.id.cmp(&b.id));", ""),
    ("shelves stand in the order of the file", "table", "piles.sort_by_key(|row| (row.0.0, self.scope.text(row.0.1), self.scope.text(row.0.2)));", ""),
    ("the lines of a job stand in the order of the chart", "table", "for lines in [&mut job.received, &mut job.costs, &mut job.lost] { lines.sort(); }", ""),
    ("a trip shows what it received and gave back", "table", ".take_while(|row| row.0.lot == id).filter(|row| row.1.amount != 0)", ".take_while(|row| row.0.lot == id)"),
    ("the lines of a trip stand in the order of the file", "table", "for lines in [&mut lot.received, &mut lot.costs, &mut lot.lost] { lines.sort(); }", ""),
    ("what a trip took stands in the order of the file", "table", "lot.took.sort();", ""),
    ("what a trip gave stands in the order of the file", "table", "lot.gave.sort();", ""),
    ("ends stand in the order of the file", "report", "for rows in ends.values_mut() { by_name(facts, rows); }", ""),
    ("the ends of a trail stand in the order of the file", "trace", "by_name(facts, &mut ends);", ""),
    ("a reserve is a shelf of its own", "scope", 'self.class(at).code == "held:reserved" && ', "at == u32::MAX && "),
    ("a hole is never filled", "pots", "sum(&more).min(self.hole as u128) as u64", "sum(&more).min(0) as u64"),
    ("what was not there leaves no hole", "pots", "self.hole = grown(self.hole, amount)?;", "self.hole = grown(self.hole, amount / u64::MAX)?;"),
    ("a job has no claim on what it brought", "labels", "else if !job.is_none() && label.owner == job { 1 }", "else if job.is_none() && label.owner == job { 1 }"),
    ("a trip has no claim on its cargo", "labels", "self.batches[label.batch as usize].lot == lot { 0 }", "self.batches[label.batch as usize].lot == lot { 2 }"),
    ("who carries goods never owns them", "labels", "None | Some(End::Lost | End::Wasted | End::Returned) => turn.job.is_none(),", "None | Some(End::Lost | End::Wasted | End::Returned) => true,"),
    ("what is missing goes to who counted it", "labels", "Some(end) => end == End::Unexplained,", "Some(_) => false,"),
    ("what was there counts as new", "labels", "if self.scope.inside(step.rank) { self.origins[at as usize].added.add(step.rank, amount as i128); }", "self.origins[at as usize].added.add(step.rank, amount as i128);"),
    ("goods handed over before the period count", "labels", "if old.owner != new.owner && self.scope.inside(rank) {", "if old.owner != new.owner {"),
    ("what happened before the period is booked in it", "labels", "if self.scope.inside(rank) { self.books.entry(line).or_default().add(rank, size); }", "self.books.entry(line).or_default().add(rank, size);"),
    ("the first trip gets the whole price", "labels", "for (at, amount) in share(size, &sold)? {", "for (at, amount) in share(size, &sold[..1])? {"),
    ("a sale that came back still brought its price", "labels", "price.signum() * amount as i128", "amount as i128"),
    ("goods that came back stay sold", "labels", "self.batches[old.batch as usize].fate(was).add(kind, -size);", ""),
    ("a trip takes from itself", "labels", "if lifts { return; }", ""),
    ("a trip hides what it lost", "labels", "if matches!(end, End::Lost | End::Wasted) && kind == Kind::Money {", "if matches!(end, End::Wasted) && kind == Kind::Money {"),
    ("a gap from before the period is explained in it", "labels", ".filter(|at| scope.inside(*at)) else {", " else {"),
    ("an old gap that is explained is not told", "labels", "self.older += if gap.missing { -size } else { size };", "self.older += 0;"),
    ("an explained gap stays open", "labels", "if gap.back { -size } else { size }", "if gap.back { 0 } else { size }"),
    ("an explanation closes a gap where it stands itself", "labels", "(scope.entry(at), if gap.missing", "(scope.entry(rank), if gap.missing"),
    ("goods that were found are credits", "labels", "kind != Kind::Money || matches!(scope.spot(known), Spot::Stock | Spot::Job | Spot::Plant)", "kind != Kind::Money"),
    ("nobody knows how explained goods came", "labels", "let (from, to) = self.scope.real(step.rank, step.index);", "let (from, to) = (self.moved(step).from, self.moved(step).to);"),
    ("everything that is missing lies in one pot", "engine", "gap.root.and_then(|root| self.gaps.get(&root))", "gap.root.and_then(|_| self.gaps.values().next())"),
    ("what was found and is gone was used", "engine", 'if element == Element::In { base("out:missing") } else { scope.journal.classes[cell as usize] }', "scope.journal.classes[cell as usize]"),
    ("a gap that a correction turned around is still the old one", "scope", "if lost != missing { gap = ", "if true { gap = "),
    ("an entry has a gap for each line", "scope", "root: self.first(rank, m.from, m.to).or(Some((rank, index)))", "root: Some((rank, index))"),
    ("what was found is what was missing", "scope", "self.first(*rank, old.from, old.to).or_else(|| self.first(*rank, old.to, old.from))", "self.first(*rank, old.to, old.from).or_else(|| self.first(*rank, old.from, old.to))"),
    ("a gap that was corrected cannot be explained", "scope", "self.ranks.get(&stem(self.journal, entry).id)", "self.ranks.get(&entry.id)"),
    ("a correction leaves an explanation as it was", "scope", "!opened.is_none() || row.2 == turn {", "row.1 != opened || row.2 == turn {"),
    ("a correction takes back what it says itself", "scope", " || row.2 == turn { continue; }", " { continue; }"),
    ("credits that are added to a purse wake it", "open", 'if sign < 0 && code != "memo:due" {', 'if code != "memo:due" {'),
    ("a refund to a job that is still open is income", "went", " || scope.spot(far) == Spot::Job", ""),
    ("what buyers paid is an offer", "findings", '.filter(|quote| quote.side != "sold")', ""),
    ("hours that were taken back are still told", "table", ".filter(|row| *row.1 != 0)", ""),
    ("explained credits still went nobody knows where", "went", "gap.missing, -size); }", "gap.missing, 0); }"),
    ("an explanation says nothing about the credits", "went", "let (mut from, mut to) = scope.real(rank, index);", "let (mut from, mut to) = (m.from, m.to);"),
    ("explained credits went twice", "went", "if paid == 1 && !scope.inside(root) { (from, to) = (m.from, m.to); }", ""),
    ("what a trip brought still lies where it took it", "labels", "self.lay(turn.lot, turn.gets, turn.lands)", "self.lay(turn.lot, turn.gets, turn.takes)"),
    ("a trip takes goods where it brings them", "labels", '("stock", turn.takes)', '("stock", turn.lands)'),
    ("goods are handed over where they go", "labels", "item: turn.gives, place: turn.takes", "item: turn.gives, place: turn.lands"),
    ("a new delivery does not wake a shelf", "labels", "if step.fresh { self.last[step.to as usize] = step.rank; }", ""),
    ("a loss counts as use", "went", " && !end(scope.class(cell)).loses()", ""),
    ("goods set aside are used", "went", "if shelf(from) == shelf(to) { return; }", ""),
    ("goods that came back were used for good", "went", "(None, Some(at)) if gone(from) => (at, -(m.amount as i128)),", ""),
    ("a bill is goods that were bought", "labels", 'Spot::Stock | Spot::Plant | Spot::Right) { "bought" } else { "paid" }', 'Spot::Stock | Spot::Plant | Spot::Right) { "bought" } else { "bought" }'),
    ("a correction changes nothing", "scope", "if chain.len() == 1 { continue; }", "if !chain.is_empty() { continue; }"),
    ("what was learned too late is used", "scope", " || entry.admitted.is_some_and(|time| time > period.known)", ""),
    ("the first moment belongs to the period", "scope", "one.0 <= policy.period.from", "one.0 < policy.period.from"),
    ("an entry without a time is dropped in silence", "scope", "if loose.contains(&first) { undated.push(root.id); continue; }", "if loose.contains(&first) { continue; }"),
    ("a trip forgets its ship", "scope", 'if mark && word == "busy" && sign > 0 { ship = lot; }', ""),
    ("a trip ends as soon as it begins", "scope", "if marks > 0 { None } else { Some(time) }", "Some(time)"),
    ("a name that ends in /r is a number of a correction", "scope", "!cut.1.is_empty() && ", ""),
    ("entries from before the period are in it", "report", "scope.len() - scope.start", "scope.len()"),
    ("a trip is open when the last mark in the file opens it", "scope", "if marks > 0 { None }", "if sign > 0 { None }"),
    ("a line does not ask its trip for a purpose", "scope", "if named.is_none() { self.works.get(&self.lot(entry, m)).map(|work| work.job).unwrap_or(NONE) } else { named }", "named"),
    ("a refund is income", "went", "if back { -size } else { size }", "size"),
    ("credits between two places have left", "went", "if touches(from) == touches(to) { return; }", "if touches(from) + touches(to) == 0 { return; }"),
    ("the hours of a trip name the trip", "went", "scope.works.get(&named).map(|work| work.ship).unwrap_or(named)", "named"),
    ("a ship works when an hour of work is taken back", "went", "if sign > 0 && !rests && !ship.is_none()", "if !rests && !ship.is_none()"),
    ("a ship works while it is idle", "went", "if sign > 0 && !rests && !ship.is_none()", "if sign > 0 && !ship.is_none()"),
    ("a payout needs a purpose", "went", " && scope.class(cell).element != Element::Equity;", ";"),
    ("a part that came back is no move", "open", 'if sign < 0 && code != "memo:due" { row.moved = time; }', ""),
    ("a new claim is as old as the last one", "open", "if rested {", "if rested && row.since == time {"),
    ("what was paid long ago stands behind a new claim", "open", ", row.refs) = (time, time, scope.job(entry, m), NONE, Refs::default());", ") = (time, time, scope.job(entry, m), NONE);"),
    ("every open order is a lost answer", "open", 'self.marks > 0 && ["unresolved", "uncertain"].contains(&self.kind)', "self.marks > 0"),
    ("a module is a ship of its own", "table", 'else { (key.lot, "", NONE) }', "else { (key.lot, key.item, NONE) }"),
    ("a ship keeps a trip that has ended", "table", "if work.ended.is_none() { row.0 = row.0.max(Some((work.first, *lot))); }", "row.0 = row.0.max(Some((work.first, *lot)));"),
    ("goods that were found are missing", "table", "(true, false) => &mut out.goods_found", "(true, false) => &mut out.goods_missing"),
    ("goods set aside cost what the shelf cost", "table", "piles.entry((key.item, key.place, key.lot))", "piles.entry((key.item, key.place, if cost { NONE } else { key.lot }))"),
    ("waste is a cost and no loss", "table", "Element::Expense if end(class) == End::Lost || end(class) == End::Wasted =>", "Element::Expense if end(class) == End::Lost =>"),
    ("trips from before the period are listed", "table", "row.1.ended.is_none_or(|time| time > from)", "row.1.ended.is_none_or(|time| time > from || from > 0)"),
    ("a trip earns what it lost", "table", "batch.received - batch.sold.cost - batch.used.cost - batch.lost.cost", "batch.received - batch.sold.cost - batch.used.cost"),
    ("the smallest holder owns the shelf", "table", "let best = rows.values().max()", "let best = rows.values().min()"),
    ("who gave back all still used most", "table", "filter(|best| **best > N::default())", "filter(|best| **best >= N::default())"),
    ("each shelf of a place tells its use again", "table", "first && (row.0.0, row.0.1) == (item, place)", "(row.0.0, row.0.1) == (item, place)"),
    ("nobody knows what free goods had cost", "table", "if pile.cost == 0 && pile.unpriced >= pile.units { None }", "if pile.cost == 0 { None }"),
    ("goods of unknown cost were free", "table", "if pile.cost == 0 && pile.unpriced >= pile.units { None } else { Some(pile.cost) }", "Some(pile.cost)"),
    ("a cost without goods is not told", "table", "piles.into_iter().map(|", "piles.into_iter().filter(|row| row.1.units > 0).map(|"),
    ("all things without a name are one", "table", "if right || key.lot.is_none() { (key.lot, kind, key.place) }", "if right { (key.lot, kind, key.place) }"),
    ("a right is no asset", "table", "if cost { pot.total > 0 && (right || key.spot == Spot::Plant) }", "if cost { pot.total > 0 && key.spot == Spot::Plant }"),
    ("a new cost of a ship is a visit to it", "table", "if !cost || !best.0 {", "{"),
    ("offline hours are hours of work", "table", 'hour.state != "idle" && hour.state != "offline"', 'hour.state != "idle"'),
    ("a ship that is gone rests", "findings", " && ship.units > 0", ""),
    ("goods without a cost earn", "verdict", 'if whole.unpriced && result >= 0 { return ("unknown", "It sold goods, and nobody knows what they had cost"); }', ""),
    ("a job does not answer for those below it", "verdict", "next.extend(id.and_then(|id| under.get(id)).into_iter().flatten().map(|id| Some(*id)));", ""),
    ("a closed order is unfinished", "verdict", "let ends = !closed && ", "let ends = "),
    ("one goal of two is enough", "verdict", "goals.clone().all(", "goals.clone().any("),
    ("a goal that nobody measured is missed", "verdict", "goals.clone().any(|row| row.told && ", "goals.clone().any(|row| "),
    ("nobody measured it, so it is zero", "report", "if row.told { big(row.achieved) } else { J::Null }", "big(row.achieved)"),
    ("a job that is to earn needs its goals", "verdict", 'job.aim != "earn" && goals.count() > 0', "goals.count() > 0"),
    ("who gives less than it used feeds", "verdict", "if whole.given > 0 && whole.given >= whole.used {", "if whole.given > 0 {"),
    ("who gave free goods did nothing", "verdict", "{ out.given += row.cost; out.busy = true; }", "{ out.given += row.cost; }"),
    ("a ship on a trip rests", "findings", "ship.units > 0 && ship.trip.is_none() && ", "ship.units > 0 && "),
    ("a hall that never flew is an idle ship", "findings", 'kinds.contains(ship.kind.as_str()) || ship.id.starts_with("ship:")', "true"),
    ("goods of a running trip lie still", "findings", "if waits || self.now", "if self.now"),
    ("what is to be kept lies still", "findings", "let spare = row.units - keep as i128;", "let spare = row.units - keep as i128 / i128::MAX;"),
    ("a claim is late before it is due", "findings", "row.due <= self.now as i128", "row.due > 0"),
    ("one short trip makes the next one late", "findings", "const FEW: usize = 3;", "const FEW: usize = 1;"),
    ("an accident makes a route lose", "findings", "-lot.result - lot.lost.iter().map(|line| line.amount).sum::<i128>()", "-lot.result"),
    ("a trip that sells nothing loses", "findings", "if received <= 0 || loss <= 0 { continue; }", "if loss <= 0 { continue; }"),
    ("a ceiling holds only for the job itself", "findings", "next = purpose.parent.as_deref().and_then(|id| policy.purpose(id));", "next = None;"),
    ("credits set aside are not charged", "findings", '"asset:restricted" | "asset:advance" => true,', '"asset:restricted" | "asset:advance" => false,'),
    ("a ceiling is passed again each day", "findings", "row.1.or(Some(scope.time(rank)))", "Some(scope.time(rank))"),
    ("a price of last week counts", "findings", ".filter(|look| look.0.abs_diff(deal.time) <= policy.limits.fresh)", ""),
    ("the first look at a market is the nearest", "findings", ".min_by_key(|look| look.0.abs_diff(deal.time))", ".next()"),
    ("a sale leaves the bid open that it filled", "findings", "if gain >= 0 { *look = left; }", "if gain > 0 { *look = left; }"),
    ("a sale at a better price fills the bids too", "findings", "if gain >= 0 { *look = left; }", "*look = left;"),
    ("credits without goods are a sale", "findings", "sale.units > 0 && sale.amount > 0", "sale.amount > 0"),
    ("a deal happens where the credits are", "findings", "scope.place(entry, from)", "scope.place(entry, to)"),
    ("an explained sale has no place", "findings", "scope.real(rank, index);\n                let (item", "(m.from, m.to);\n                let (item"),
    ("an explanation passes no ceiling", "findings", "scope.real(rank, index);\n                let change", "(m.from, m.to);\n                let change"),
    ("missing goods without a cost raise no question", "findings", "row.1.part.cost > 0 || row.1.part.units > 0", "row.1.part.cost > 0"),
    ("the first job missed it all", "findings", "facts.most(&jobs)", "jobs.keys().next().and_then(|job| facts.named(*job))"),
    ("nobody says from which ship it is missing", "findings", "seen(sizes.iter().filter(|row| !row.0.lot.is_none()).map(|row| (scope.text(row.0.lot), row.1)))", "Seen::default()"),
    ("the first gaps are named, not the largest", "findings", "(scope.id(row.0.at), row.1)", "(scope.id(row.0.at), 0)"),
    ("the first idle ships are named, not the dearest", "findings", "(ship.id.as_str(), ship.cost)", "(ship.id.as_str(), 0)"),
    ("the first late trips are named, not those that hold most", "findings", "(row.0.id.as_str(), row.0.holds)", "(row.0.id.as_str(), 0)"),
    ("the first trips of a route are named, not those that lost most", "findings", "(trip.0.id.as_str(), trip.2)", "(trip.0.id.as_str(), 0)"),
    ("one bid buys from everybody", "findings", "if gain >= 0 { *look = left; }", ""),
    ("a price elsewhere counts here", "findings", "station(policy, &quote.place))", '"aurora")'),
    ("a counter is no part of its station", "findings", 'if row.kind == "station" { return at; }', "if row.id == place { return at; }"),
    ("a tenth of idle time is worth a question", "findings", "const QUARTER: i128 = 4;", "const QUARTER: i128 = 10;"),
    ("lost goods without a price were used", "findings", "End::Sold | End::Used | End::MadeInto)) {", "End::Sold | End::Used | End::MadeInto | End::Lost)) {"),
    ("a fee that came back needs a purpose", "findings", "facts.went.aimless.iter().filter(|row| row.1.amount > 0)", "facts.went.aimless.iter()"),
    ("a trip that ended when the period began is told again", "table", "is_none_or(|time| time > from)", "is_none_or(|time| time >= from)"),
    ("trips are late since the first of them", "findings", "rows.iter().map(|row| row.0.begun).max()", "rows.iter().map(|row| row.0.begun).min()"),
    ("ships rest since the first of them", "findings", "ships.iter().map(|ship| ship.since).max()", "ships.iter().map(|ship| ship.since).min()"),
    ("a route loses since its last trip", "findings", "trips.iter().map(|trip| trip.0.begun).min()", "trips.iter().map(|trip| trip.0.begun).max()"),
    ("a trail back from a hole finds nobody", "trace", "if within && wants(End::Overdrawn, new) { size += filled as i128; }", ""),
    ("a trail forgets the entry that took goods back", "trace", "if from > 0 && facts.tanks.end(step.from).is_some() {", "if from < 0 {"),
    ("a trail counts what its entry took from a buyer", "trace", "if from > 0 && facts.tanks.end(step.from).is_some() { self.ends.entry(labels.way(step.from, labels.label(*old).owner)).or_default().refs.note(step.rank, from as u64); }",
        "if (from > 0 || step.rank == rank) && facts.tanks.end(step.from).is_some() { self.ends.entry(labels.way(step.from, labels.label(*old).owner)).or_default().refs.note(step.rank, *amount); }"),
    ("a trail forgets the entry that reached the end", "trace", "if facts.tanks.end(step.to).is_some() {", "if false {"),
    ("a cost without goods is a deal", "findings", "batch.out.units > 0 && ", ""),
    ("a correction takes from a line that goes elsewhere", "scope", "pairs.entry((m.from.min(m.to), m.from.max(m.to)))", "pairs.entry((m.from.max(m.to), m.from.max(m.to)))"),
    ("entries count in the order of the file", "scope", "timed.sort();", ""),
    ("a job that only has hours has no row", "table", "named.extend(self.went.hours.keys().map(|hour| hour.job));", ""),
    ("the last hour is not in the period", "scope", "time > period.to", "time >= period.to"),
    ("what was known at the last moment is not known", "scope", "time > period.known", "time >= period.known"),
    ("the first hour is in the period", "scope", "one.0 <= policy.period.from", "one.0 < policy.period.from"),
    ("a trip keeps the ship that it gave back", "scope", 'if mark && word == "busy" && sign > 0 { ship = lot; }', 'if mark && word == "busy" { ship = lot; }'),
    ("a loss does not say of which kind", "findings", 'format!("{name}: {}", line.what)', "line.what.to_string()"),
    ("goods that came back are still lost", "findings", "facts.labels.books.iter().filter(|row| row.1.amount > 0)", "facts.labels.books.iter()"),
    ("a trip that broke even loses", "findings", "if received <= 0 || loss <= 0 { continue; }", "if received <= 0 || loss < 0 { continue; }"),
    ("a trip that stayed in one place has a route", "findings", "lot.route.len() > 1", "lot.route.len() > 0"),
    ("a trip that ended with the last period brings a deal", "findings", "time > scope.policy.period.from)) else", "time >= scope.policy.period.from)) else"),
    ("goods of unknown cost broke even", "verdict", "if whole.unpriced && result >= 0 {", "if whole.unpriced && result > 0 {"),
    ("a line names nine", "refs", "const SHOWN: usize = 8;", "const SHOWN: usize = 9;"),
    ("one entry behind two ships counts twice", "refs", "let at = *places.entry(name).or_insert(names.len());", "let at = names.len();"),
    ("credits left through a gap that is not in the books", "scope", "filter(|gap| gap.root.is_some())", "filter(|_| true)"),
    ("an entry without a time is in the books too", "scope", "undated.push(root.id); continue; }", "undated.push(root.id); }"),
    ("a name with a digit in it is a repeat", "scope", "cut.1.bytes().all(", "cut.1.bytes().any("),
    ("credits of a model are credits of the fleet", "went", 'if !["tokens", "micro_usd"].contains(&scope.text(unit)) { return; }', ""),
    ("a short list of questions keeps units before credits", "report", '|row| if row.unit == "cr" { row.amount } else { None }, finding', '|row| if row.unit != "cr" { row.amount } else { None }, finding'),
    ("an entry gives to itself", "trace", '("from", side(scope.cell(m.from))), ("to", side(scope.cell(m.to)))', '("from", side(scope.cell(m.to))), ("to", side(scope.cell(m.to)))'),
    ("a receipt is not named", "trace", '("evidence", evidence(facts, at.0))', '("evidence", J::Arr(Vec::new()))'),
    ("a step does not say for whom", "trace", '("job", word(&facts.named(*job)))', '("job", J::Null)'),
    ("moves that go the same way are lines of their own", "trace", "let place = *places.entry(told).or_insert(out.len());", "let place = out.len();"),
    ("a line counts only the moves that carried something", "trace", "row.2 + turned.step.amount as i128", "row.2 + carried.get(&at).map(|_| turned.step.amount as i128).unwrap_or(0)"),
    ("a trail counts sales that carried nothing of it", "trace", "if size > 0 { self.ahead.insert(at, size); }", "self.ahead.insert(at, size);"),
    ("a trail keeps what came back", "trace", "if within && leaves.is_some_and(|end| wants(end, old)) { mine.0 -= amount as i128; }", ""),
    ("a trail does not see the hole that it fills", "trace", "self.end(Way { end: End::Overdrawn, ..labels.way(step.to, labels.label(*colour).owner) }, step.rank, size);", ""),
    ("a trail tells what happened before the period", "trace", "for (at, turned) in labels.tape.iter().enumerate().filter(|row| facts.scope.inside(row.1.step.rank)) {", "for (at, turned) in labels.tape.iter().enumerate() {"),
    ("a sale brought the price of all goods in the entry", "trace", ".filter(|side| scope.item(side.0) == way.item)", ""),
    ("a sale is as large as its last move", "trace", "{ of += amount; }", "{ of = amount; }"),
    ("what a buyer gave back is still sold", "trace", "{ of += amount; }", "{ of += amount.max(0); }"),
    ("a short list keeps the smallest", "report", "std::cmp::Reverse(size(&rows[*at]).map(|amount| amount.abs()))", "size(&rows[*at]).map(|amount| amount.abs())"),
    ("a short list keeps a small gain before a large loss", "report", ".map(|amount| amount.abs())", ""),
    ("a short list of what jobs handed on goes by units", "report", 'list(&table.handed, most, "cr", |row| Some(row.cost), handed)', 'list(&table.handed, most, "cr", |row| Some(row.units), handed)'),
    ("the rest is the sum of what is shown", "report", "order.iter().skip(most).filter_map", "order.iter().take(most).filter_map"),
    ("the smallest entries are named", "refs", "sizes.sort_by_key(|row| Reverse(row.1));", "sizes.sort_by_key(|row| row.1);"),
    ("an entry that moved nothing is named", "refs", "if amount == 0 { return; }", ""),
    ("what turned up again left once more", "table", "if out == (sum.amount > 0) { (pool, name) }", "if out { (pool, name) }"),
    ("what was found has no name", "labels", "{ scope.item(gap.m.to) } else", "{ scope.item(gap.m.from) } else"),
    ("a hole that one entry fills is not told", "labels", "self.lack(step, true, label.owner, *amount);", ""),
    ("goods set aside for nobody have a shelf of their own", "scope", ".filter(|row| !row.2.is_none()).collect();", ".collect();"),
    ("a cost called busy is the ship of a trip", "scope", 'if mark && word == "busy" && sign > 0', 'if word == "busy" && sign > 0'),
    ("a ship booked without its good has no kind", "went", "if lot.is_none() || item.is_empty() { return; }", "if lot.is_none() { return; }"),
    ("goods that were missing and became credits came from nowhere", "went", "if paid == 1 && !scope.inside(root)", "if !scope.inside(root)"),
    ("a lost answer without a number holds all loose goods", "findings", ".filter(|stock| stock.lot.is_some())", ""),
    ("a settled answer is still lost", "open", 'self.marks > 0 && ["unresolved", "uncertain"]', '["unresolved", "uncertain"]'),
    ("a job that earns is unfinished until it reaches its goal", "verdict", "if aimed && missed && ends", "if missed && ends"),
    ("a sale for nothing is nothing", "verdict", "!job.got.is_empty() || !job.sold.is_empty()", "!job.got.is_empty()"),
    ("a line waits for what a count will find", "tick", "if to != NO && role != Role::Found { self.coming", "if to != NO { self.coming"),
    ("a record that brings goods back comes after all others", "tick", ".filter(|gap| !gap.back)", ""),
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
        sys.exit(f"It does not build: {(done.stdout + done.stderr)[-900:]}")
    import flow
    flow.PROGRAM = str(folder / "build" / "inside" / "gaiap")
    tests = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(case) for case in (flow.Rules, flow.Verdicts, flow.Findings, flow.Trails, flow.Words))
    result = unittest.TextTestRunner(stream=io.StringIO(), failfast=True).run(tests)
    if not result.wasSuccessful():
        return (result.failures + result.errors)[0][0].id().split(".")[-1]
    for seed in range(40):
        try:
            wrong = flow.drawn(seed)[1]
        except Exception as told:
            wrong = repr(told)
        if wrong:
            return f"random book {seed}"
    return None


def plant(rows):
    missed = 0
    with tempfile.TemporaryDirectory() as home:
        folder = Path(home) / "copy"
        workshop(folder)
        if by := caught(folder):
            sys.exit(f"{by} fails without a mistake")
        for name, module, old, new in rows:
            path = folder / "crates" / "flow" / "src" / f"{module}.rt"
            text = path.read_text()
            if text.count(old) != 1:
                sys.exit(f"{module}.rt holds {text.count(old)} times: {old}")
            path.write_text(text.replace(old, new))
            by = caught(folder)
            path.write_text(text)
            print(f"caught: {name}, by {by}" if by else f"MISSED: {name}", flush=True)
            missed += by is None
    return missed


def main():
    word = sys.argv[1] if len(sys.argv) > 1 else "1/1"
    part, _, parts = word.partition("/")
    rows = MUTANTS[int(part) - 1::int(parts)] if parts.isdigit() else [row for row in MUTANTS if any(part in row[0] for part in word.split("|"))]
    with ProcessPoolExecutor(4, get_context("fork")) as pool:
        missed = sum(pool.map(plant, [rows[at::4] for at in range(4) if rows[at::4]]))
    if missed or not rows:
        sys.exit(f"{missed} of {len(rows)} mistakes were not caught")


if __name__ == "__main__":
    main()
