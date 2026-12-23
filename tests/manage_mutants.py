"""Plant one mistake at a time in a copy of crates/manage and see which test refuses it."""

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLASSES = ("Plates", "Small", "Aboard", "Pages", "Large", "Factions")
MUTANTS = (
    ("a store is a station of its own", "dock", 'const INSIDE: [&str; 2] = ["ship", "storage"];', 'const INSIDE: [&str; 2] = ["ship", "hold"];'),
    ("a ship that lies nowhere sells nowhere", "dock", "policy.places.iter().filter(inside).map", "policy.places.iter().filter(inside).filter(|row| row.parent.is_some()).map"),
    ("a deal aboard counts where the ship lies now", "dock", "if passes && !here.is_none()", "if sale && !here.is_none()"),
    ("a move inside one station stays a move", "dock", "if step[0] != step[1] { moves.push", "if step[0] != step[1] || path.len() == 4 { moves.push"),
    ("goods aboard are sold where they were loaded", "dock", "(m.from, sale), (m.to, sale)", "(m.from, false), (m.to, false)"),
    ("goods aboard grow where the ship lies now", "dock", "self.loaded.get(&good).or(self.homes.get(&good.0))", "self.homes.get(&good.0).or(self.loaded.get(&good))"),
    ("what was always aboard was loaded at the last station", "dock", "rows.iter().rev()", "rows.iter()"),
    ("a count loads the goods that it finds", "dock", 'code != "in:found" { dock.load', 'code != "in:bid" { dock.load'),
    ("a late receipt is the last load", "dock", "if trips.is_some() { rows.sort_by_key", "if trips.is_none() { rows.sort_by_key"),
    ("what came to light later was known all the time", "dock", "policy.period.known)? { continue; }", "u64::MAX)? { continue; }"),
    ("a store travels like a ship", "dock", '.filter(|row| row.kind == "ship")', ".filter(|row| INSIDE.contains(&row.kind.as_str()))"),
    ("a refund is still spent", "facts", ".or_default() -= sum.amount;", ".or_default() -= 0 * sum.amount;"),
    ("what the owners take is spent by a job", "facts", ' && origin.what != "distributed"', ""),
    ("rest is work", "facts", 'const WORK: [&str; 3] = ["time:work", "time:travel", "time:wait"];', 'const WORK: [&str; 4] = ["time:work", "time:travel", "time:wait", "time:idle"];'),
    ("hours without a ship are not asked for", "facts", "None => job.adrift += row.ms", "None => job.adrift += 0"),
    ("an old ship that joins a job is handed over like goods", "facts", "filter(|row| row.units != 0 && !notes.equipment(&row.seen))", "filter(|row| row.units != 0)"),
    ("a step stands where the trip began", "facts", "let fits = one || ", "let fits = one && "),
    ("a craft aboard is no part of the trip", "facts", "for part in std::iter::once(&lot).chain(works) {", "for part in std::iter::once(&lot).chain(&works[..0]) {"),
    ("what a trip made itself is spent once more", "facts", "!(stock && made(row))", "!(stock && !made(row))"),
    ("a trip is as long as it is under way", "facts", "ms: if flown > 0 { flown } else { whole }", "ms: whole"),
    ("a goal that nobody recorded was reached by nothing", "facts", "filter(|own| own.told)", "filter(|own| own.told || !own.told)"),
    ("goods set aside are free", "facts", '"held:reserved" => shelf.aside += size(amount),', '"held:reserved" => shelf.aside += 0,'),
    ("credits that the books began with came from nowhere", "facts", "credits.opening + brought", "credits.opening + 0 * brought"),
    ("a gap in a claim is a gap in the purse", "facts", "+ brought, unexplained, end:", "+ brought, unexplained: { let _: i128 = unexplained; books.trust.credits[0] - books.trust.credits[1] }, end:"),
    ("goods that others carry are free", "facts", '"held:transit" | "held:away" => ', '"held:transit" => '),
    ("a ship that is gone stands idle", "facts", "owned: size(own.owned), ..Ship::default()", "owned: size(own.owned), here: true, ..Ship::default()"),
    ("a price is what we paid for all of it", "facts", 'if class.line == "stock" && class.element == Element::Asset { if let Some(spot)', 'if class.line == "stock" && class.element == Element::Asset && amount < 0 { if let Some(spot)'),
    ("the week before is all that came before", "facts", "earned(from)? - earned(since)?", "earned(from)? - 0 * earned(since)?"),
    ("half a week before is a week", "facts", "time <= since)", "time <= from)"),
    ("a gap of last week that is given up is forgotten", "facts", " + table.gaps.older_explained", ""),
    ("a hand-over counts at its cost", "worth", "bought.amount as i128), (", "part(sum.cost, sum.units, sum.units - bought.short)?), ("),
    ("a hand-over counts at what it brings, if somebody sells it", "worth", "let bought = prices.outside(&spot.0, &spot.1, sum.units)?;", "let bought = prices.brings(&spot.0, &spot.1, sum.units)?;"),
    ("one offer serves two units", "worth", "if rest == 0 || bought.chain.is_empty()", "if rest == 0 || rest > 0"),
    ("the price of what we made names no source", "worth", "steps.into_iter().map(|step| step.source));", "steps.into_iter().skip(1).map(|step| step.source));"),
    ("a way gives more than it can", "worth", "way.most.map(|most| most.saturating_sub(used))", "way.most.map(|most| most.saturating_sub(0 * used))"),
    ("what we can get ourselves is worth more than a buyer pays", "worth", "(made.amount as u128).min(most) as i128", "made.amount as i128"),
    ("a part without a price is told as all of it", "worth", "let blind = Lump { units: made.short, ", "let blind = Lump { units: sum.units.min(made.short * sum.units), "),
    ("goods without a price are worth nothing", "worth", "if sum.short == shelf.units && shelf.units > 0 { None }", "if sum.short > shelf.units { None }"),
    ("a guess at what it takes is a buyer", "worth", '.filter(|step| step.source != "gets")', '.filter(|step| step.source != "none")'),
    ("the giver gains and nobody pays", "jobs", "work.result -= gain;", "work.result -= 0 * gain;"),
    ("the usual hour leaves out the hand-overs", "jobs", "zip(parts(work.result, &ms)?)", "zip(parts(work.facts.books, &ms)?)"),
    ("each kind of ship in a job earned the same", "jobs", "let ms: Vec<u64> = work.ships.values().map(|row| row.1).collect();", "let ms: Vec<u64> = work.ships.values().map(|_| 1).collect();"),
    ("a ship works as long as the laziest one", "jobs", "each: worked[worked.len() / 2]", "each: worked[0]"),
    ("a job that builds has no costs", "jobs", 'if work.aim == "build" {', 'if work.aim == "built" {'),
    ("a goal is missed because nobody recorded it", "jobs", "goal.reached.is_some_and(|reached| reached < goal.goal.unwrap_or(0) as i128)", "goal.reached.unwrap_or(0) < goal.goal.unwrap_or(0) as i128"),
    ("a guard that costs something loses", "jobs", "result if result <= 0 && serves => ", "result if result == 0 && serves => "),
    ("a plan has no share of quantity", "jobs", "scaled(plan.amount, done - by.amount, by.amount)", "scaled(plan.amount, done, by.amount)"),
    ("every trip pays the same for what it took", "jobs", "let mut units: Vec<u64> = took.iter().map(|row| row.map_or(0, |row| row.1.units)).collect();", "let mut units: Vec<u64> = took.iter().map(|row| row.map_or(0, |_| 1)).collect();"),
    ("an average trip is the sum of all", "page", '("each", maybe(per(step.amount, many, 1)))', '("each", maybe(per(step.amount, 1, 1)))'),
    ("what lies apart from the trips is not told", "page", "big(work.result - work.flights", "big(work.facts.books - work.flights"),
    ("a list shows the smallest", "shape", "b.weight.abs().cmp(&a.weight.abs())", "a.weight.abs().cmp(&b.weight.abs())"),
    ("the rest is not summed", "shape", "left.iter().map(|row| row.sums[at].1).sum()", "left.iter().take(1).map(|row| row.sums[at].1).sum()"),
    ("a ship on a trip stands idle", "idle", "ship.here && ship.worked == 0 && !ship.busy", "ship.here && ship.worked == 0"),
    ("supplies lie still", "idle", "shelf.still && !supply(&spot.0, &spot.1)", "shelf.still"),
    ("what must be kept lies still", "facts", "shelf.away + self.keep(spot)", "shelf.away + 0 * self.keep(spot)"),
    ("an idle ship would have worked day and night", "idle", "ship.owned.min(jobs.kind(&ship.kind).map_or(0, |own| own.each))", "ship.owned"),
    ("nobody carries what lies still", "idle", 'filter(|row| row.source != "gets")', 'filter(|row| row.source != "gets" && row.place == spot.1)'),
    ("the way to a buyer costs nothing", "idle", "sum(&sales) - sum(&best.chain)", "sum(&sales)"),
    ("goods in use lie still", "facts", "{ own.left = true; }", "{ own.left = false; }"),
    ("goods that just came lie still", "facts", "there > own.came", "there > 0 * own.came"),
    ("an order takes goods away", "facts", '"held:transit", "held:away"]))', '"held:transit", "held:away", "held:reserved"]))'),
    ("goods that are set aside are used", "facts", "if inside && to.as_ref() != Some(&from) && (to.is_some()", "if inside && (to.is_some()"),
    ("goods that are lost are used", "facts", '!["out:lost", "out:missing"]', '!["out:missing"]'),
    ("a bid of an hour ago does not fill", "idle", "to - open.last > limits.fresh", "to - open.last > 0"),
    ("a job is late as soon as it is long", "idle", "(2 * ms).min(limits.idle)", "(*ms).min(limits.idle)"),
    ("a job that others need is stopped", "levers", 'work.gave.iter().all(|row| row.source == "outside")', 'work.gave.iter().all(|row| row.source != "none")'),
    ("a job that serves is stopped", "levers", "&& !SERVING.contains(&work.aim.as_str()) && work.result + work.lost < 0", "&& work.result + work.lost < 0"),
    ("bad luck stops a job", "levers", "work.result + work.lost < 0 && ", "work.result < 0 && "),
    ("who stops a job saves what others paid for", "levers", 'line("unsold", -unsold)', 'line("unsold", 0)'),
    ("a loss adds what it was in the whole period", "levers", "fn pace(&self, amount: i128) -> i128 { scaled(amount, self.turn as i128, self.whole as i128) }", "fn pace(&self, amount: i128) -> i128 { amount }"),
    ("plates that are needed are not made", "levers", "if buys.short + sells.short > 0 { continue; }", "if buys.short + sells.short > row.units { continue; }"),
    ("what sells elsewhere brings what it brings here", "levers", "self.prices.best(&row.item, &row.place, stays)?", "self.prices.brings(&row.item, &row.place, stays)?"),
    ("ore that nobody bought back is saved", "levers", "let mut proof = if sold > cost {", "let mut proof = if sold > 0 {"),
    ("a ship is bought for a single sale", "levers", "if fits < it.units && it.again {", "if fits < it.units {"),
    ("a new ship is paid back at once", "levers", "tenths(once * 10_000 / lever.adds())", "tenths(once / lever.adds())"),
    ("a bid without a price is not told", "levers", "if known.short > 0 || known.amount >= row.price {", "if known.short == 0 && known.amount >= row.price {"),
    ("a bid that is too low here cannot pay by another way", "levers", "if known.short > 0 || known.amount >= row.price {", "if known.short > 0 {"),
    ("every good that somebody wants is ours", "levers", "into_iter().filter(ours).map(", "into_iter().filter(|bid| ours(bid) || !ours(bid)).map("),
    ("what we buy lacks no price", "levers", ") && !own(&self.prices.gets(item", ") && own(&self.prices.gets(item"),
    ("a purchase that a trip of ours would have saved is not asked for", "levers", " || dear == Some(spot)", ""),
    ("goods that we make are not ours", "levers", "crafts.iter().any(|row| row.item == bid.item)", "crafts.iter().take(0).any(|row| row.item == bid.item)"),
    ("a bid that the wheel names gets no answer", "levers", ' || named("bid", &bid.item, &bid.place)', ""),
    ("a price that several bids lack weighs as much as one of them", "ask", "waits.iter().map(|wait| wait.0).sum::<i128>()", "waits[0].0"),
    ("one ship does the work of all", "levers", "scaled(ms as i128, self.whole as i128, each as i128 * self.turn as i128).max(1) as u64", "scaled(ms as i128, self.whole as i128, each as i128 * self.turn as i128).min(1) as u64"),
    ("ships that a stop sets free stay away", "levers", "chain(self.stops.iter().map(|job| (crew(job, kind), job.clone()))).collect()", "chain(self.stops.iter().take(0).map(|job| (crew(job, kind), job.clone()))).collect()"),
    ("ships move from the job that is best", "levers", ".min_by_key(|work| (work.above(), work.id.clone()))", ".max_by_key(|work| (work.above(), work.id.clone()))"),
    ("a ship that moves loses nothing", "levers", '..line("job", -earned)', '..line("job", 0)'),
    ("an accident moves with the ships", "levers", "let earned = part(work.result + work.lost);", "let earned = part(work.result);"),
    ("a ship leaves a job that others need", "levers", "&& spared(work) && !self.stops", "&& !self.stops"),
    ("a ship that moves had more hours than it had", "levers", "let gone = ms.min(self.pace(work.ms as i128) as u64);", "let gone = ms;"),
    ("what a moved ship no longer brings is free", "levers", "first += sum.amount as i128;", "first += 0 * sum.amount as i128;"),
    ("what a moved ship no longer brings takes no offer", "levers", "uses.extend(self.drains(&chain(&sum.chain)));", "uses.extend(self.drains(&chain(&sum.chain[..0])));"),
    ("a moved ship still spends what it did there", "levers", "-part((work.spent - work.kept()).max(0))", "-part(0 * work.spent)"),
    ("goods for a new sale cost nothing at first", "levers", "if bought == 0 { lever.first += costs; }", "if bought != 0 { lever.first += costs; }"),
    ("what we bought cost nothing", "levers", 'let saved = Proof { what: "bought".to_string(), item: item.clone(), place: place.clone(), units: count, amount: cost, ', 'let saved = Proof { what: "bought".to_string(), item: item.clone(), place: place.clone(), units: count, amount: 2 * cost, '),
    ("old stock is sold every week", "levers", 'Lever { kind: "sell", ', 'Lever { kind: "sell", again: true, '),
    ("only the first of two equal bids counts", "levers", "row.0.saturating_add(bid.depth.unwrap_or(1))", "if row.0 > 0 { row.0 } else { bid.depth.unwrap_or(1) }"),
    ("two recipes for one good are one craft", "levers", ".chain(row.recipe.as_deref())", ""),
    ("a stop is named twice", "levers", 'if !lever.after.contains(&format!("stop {job}")) {', 'if !job.is_empty() {'),
    ("a claim without a day has one", "ask", 'if dated { ", due on" } else { " since" }', '", due on"'),
    ("what we claimed is owed to us", "levers", 'if open.kind == "claimed" {', 'if open.kind == "claim" {'),
    ("what a party owes on one bill is only the last of it", "facts", "(row.amount + own.late, ", "(own.late, "),
    ("a claim comes again", "levers", "says, job: open.job.clone(), place: open.place.clone(), units: 1, once: Some(0),", "says, job: open.job.clone(), place: open.place.clone(), units: 1, again: true, once: Some(0),"),
    ("the plan buys ships", "plan", "if row.buys() == 0 && ready {", "if ready {"),
    ("the plan uses a bid twice", "plan", "*free -= count;", "*free -= count / u64::MAX;"),
    ("the plan moves ships before it stops their job", "plan", "if row.buys() == 0 && ready {", "if row.buys() == 0 {"),
    ("the plan stops a job only when that is its turn", "plan", "after.contains(&rows[**other].name)", "after.contains(&rows[**other].says)"),
    ("the plan takes the levers as they come", "plan", "if gain(&found) > gain(&plan) {", "if plan.is_empty() && gain(&found) > 0 {"),
    ("the plan does not ask what a credit brings", "plan", "by(&|row| row.first.max(1))", "by(&|_| 1)"),
    ("nobody tries again from the best plan", "plan", "next = led(&best);", "next = led(&best[..0]);"),
    ("two levers do not know that they want the same", "plan", "filter(|(key, row)| row.0 > room.get(*key).copied().unwrap_or(0) as u128)", "filter(|(key, row)| row.0 > room.get(*key).copied().unwrap_or(0) as u128 * 4)"),
    ("two levers name the ore and not the bid", "plan", '["bid", "ships", "way", "craft", "ask"]', '["ask", "ships", "way", "craft", "bid"]'),
    ("a bid counts though the goods for it lie there", "levers", "let taken = depth.min(*free);", "let taken = 0 * depth.min(*free);"),
    ("the lowest bid is served first", "levers", "Reverse(bid.price)", "bid.price"),
    ("a small lever is a lever", "levers", "let worth = lever.adds() > self.facts.policy.materiality as i128;", "let worth = lever.adds() > 0;"),
    ("a gap came in from outside", "money", ' || unit == "cr" && word == "unexplained"', ""),
    ("the reserve is free", "facts", "self.credits.end - self.aside - self.policy.reserve as i128", "self.credits.end - self.aside"),
    ("goods that pass at two places cost what the last cost", "money", "row.units + lump.units, cost: row.cost + lump.cost", "row.units + lump.units, cost: lump.cost"),
    ("a price that nobody knows is not asked for", "ask", 'ask("no-price", format!("Nobody wrote down a {what}', 'if cost < 0 { continue; } ask("no-prices", format!("Nobody wrote down a {what}'),
    ("a hand-over without a price is not asked for", "ask", "for (spot, (lump, all)) in &jobs.blind {", "for (spot, (lump, all)) in jobs.blind.iter().take(0) {"),
    ("the text names the wrong price", "brief", '["cost"] => "cost, because', '["cost"] | ["brings"] | ["gets"] => "cost, because'),
    ("a craft that pays elsewhere is a loss", "brief", "row.loses && *adds >= 0 && ", "row.loses && *adds > i128::MAX - 1 && "),
    ("questions come as they were found", "ask", "b.worth.cmp(&a.worth)", "a.worth.cmp(&b.worth)"),
    ("a wheel on loans turns", "growth", '("turns", _) => "Yes."', '("turns" | "pushed", _) => "Yes."'),
    ("what costs nothing is told as 0.00", "growth", "let price = |amount: i128| if amount == 0", "let price = |amount: i128| if amount < 0"),
    ("an open bid is a purchase that was too dear", "growth", 'word(hold, "side") == "bid"', 'word(hold, "side") == "none"'),
    ("a reserve that is not full is credits that are saved", "growth", "credits(-lacks)", "credits(lacks)"),
    ("the stock to keep is not told beside the reserve", "growth", "if refill > 0 {", "if refill > price {"),
    ("goods that never came are named by the first entry that took some", "facts", "seen.entries.iter().rev().find(", "seen.entries.iter().find("),
    ("a bill for a ship that is gone brings it back", "facts", "filter(|row| row.units > 0 && ", "filter(|row| "),
    ("two ships that were put in are one", "growth", "(_, ship) if count(ship) == 1 => one(ship)", "(_, ship) if count(ship) > 0 => one(ship)"),
    ("ships that were put in are goods", "growth", "credits(ships), credits(goods))", "credits(goods), credits(ships))"),
    ("gaps are read from the oldest turn", "growth", "enumerate().rev().find(", "enumerate().find("),
    ("the page is as long as it wants", "brief", "if page.lines.len() <= LINES || most == 1", "if most <= 5"),
    ("nobody hears of the rest of a list", "brief", "if others > 0 { self.say(more(others, what)); }", "if others > 99 { self.say(more(others, what)); }"),
    ("a goal beyond the first few is not told", "brief", "others.push(format!(", "drop(format!("),
    ("a ship is named once for each of its parts", "ask", "if !out.contains(&name) { out.push(name); }", "out.push(name);"),
    ("a claim on nobody has no name", "words", 'if party.is_empty() { "somebody".to_string() }', 'if party.is_empty() { String::new() }'),
    ("two batteries are batterys", "words", 'format!("{}ies", &word[..word.len() - 1])', 'format!("{word}s")'),
    ("a raid is a pace", "facts", "if lost { own.lost += amount; }", "if lost { own.lost += 0 * amount; }"),
    ("what was there at the start came this week", "facts", 'if inside && seen.text(entry.kind) != "open"', 'if inside && seen.text(entry.kind) != ""'),
    ("what was sold is missed", "facts", '["out:used", "out:spent"]', '["out:used", "out:spent", "out:sold"]'),
    ("a shelf that is filled as fast as it empties runs out", "idle", " * SMALL >= need.used as u128", " * SMALL >= 0 * need.used as u128"),
    ("nobody says that the stock to keep is not there", "idle", "if left >= keep && ends", "if left >= 0 * keep && ends"),
    ("the shelf that lasts longest stands first", "idle", "(row.0, row.1)", "(row.0, -row.1)"),
    ("the stock to keep in a store is not in the station", "dock", "home(&mut row.place); *keep", "*keep"),
    ("a way out of a store leads nowhere", "dock", "{ home(&mut goods.place); }", "{ let _ = goods; }"),
    ("more units than planned are fewer", "brief", "(part > 0) == (row.plan > 0)", "(part > 0) != (row.plan > 0)"),
    ("a plan that nobody began is not told", "brief", "|| planned(work).is_some()", "|| planned(work).is_some() && work.active()"),
    ("goods that cost nothing are not there", "ask", "if row.worth == Some(0) {", "if row.worth == None {"),
    ("what nobody counted is told as only 0.00", "brief", 'if row.counted == 0 { "none".to_string() }', 'if row.counted < 0 { "none".to_string() }'),
    ("a turn of 210 minutes is 4 hours", "brief", 'A turn is {}.", exact(', 'A turn is {}.", long('),
    ("a line runs over the edge", "brief", ">= WIDTH { self.lines.push", ">= WIDTH + 20 { self.lines.push"),
    ("a loss is what was earned", "brief", 'result if result < 0 => format!("{} lost {time}.", size(result))', 'result if result < 0 => format!("{} earned {time}.", size(result))'),
)
run = lambda folder, *words: subprocess.run(words, cwd=folder, text=True, capture_output=True)


def refused(folder, program, before, name, module, old, new):
    path = folder / "crates" / "manage" / "src" / f"{module}.rt"
    text = path.read_text()
    if text.count(old) != 1:
        sys.exit(f"{name}: {module}.rt holds {text.count(old)} times: {old}")
    path.write_text(text.replace(old, new))
    built = run(folder, "tc", "build")
    path.write_text(text)
    if built.returncode:
        print(f"{name}: {(built.stdout + built.stderr)[-900:]}")
        return ""
    return ", ".join(sorted(set(re.findall(r"^(?:FAIL|ERROR): (\w+)", run(folder, *before, sys.executable, "-B", "tests/manage.py", program, "-f", *CLASSES).stderr, re.M))))


def main():
    asks = argparse.ArgumentParser(description=__doc__)
    for name, usual, says in (("part", "1/1", "K/N: every Nth mistake, from the Kth on"), ("only", "", "words of the names, with | between them"), ("folder", None, "where the copy goes"),
                              ("program", "build/inside/gaiap", "what tc build makes"), ("run", "", "a command to run the tests in")):
        asks.add_argument(f"--{name}", default=usual, help=says)
    told = asks.parse_args()
    first, parts = map(int, told.part.split("/"))
    rows, missed = [row for row in MUTANTS if any(word in row[0] for word in told.only.split("|"))][first - 1::parts], 0
    with tempfile.TemporaryDirectory(dir=told.folder) as home:
        folder = Path(told.folder or home) / f"planted-{first}"
        shutil.rmtree(folder, ignore_errors=True)
        shutil.copytree(ROOT, folder, ignore=shutil.ignore_patterns(".git", "__pycache__", "build", "docs"))
        run(folder, "git", "init", "-q")
        plant = lambda row: refused(folder, told.program.format(part=first), told.run.split(), *row)
        if by := plant(("nothing", "lib", "const ROWS: usize = 25;", "const ROWS: usize = 25;")):
            sys.exit(f"The tests fail without a mistake: {by}")
        for row in rows:
            by = plant(row)
            missed += not by
            print(f"caught  {row[0]}: {by}" if by else f"MISSED  {row[0]}", flush=True)
        shutil.rmtree(folder)
    sys.exit(f"{missed} of {len(rows)} mistakes were not caught" if missed or not rows else 0)


if __name__ == "__main__":
    main()
