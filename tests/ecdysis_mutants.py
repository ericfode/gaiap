"""Plant one mistake at a time in gaiap import and see a test refuse it: tc check --only ecdysis_mutants --with K/N"""

from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MUTANTS = (
    ("a repair is a fee", "accounts.txt", "expense:hull_repair cause found spend:upkeep:repair", "expense:hull_repair cause found spend:fee:repair"),
    ("a ship that was not sold to us is an event nobody knows", "accounts.txt", " spacemolt_ship/buy_listed_ship found ship", " spacemolt_ship/buy_listed_ship found buy:ship"),
    ("the last line of the table that fits wins", "accounts.rt", "self.rules.iter().position(|", "self.rules.iter().rposition(|"),
    ("a load of two goods gives each all of the trip", "trips.rt", "way.fuel += up(trip.fuel * units, all);", "way.fuel += trip.fuel;"),
    ("what a wreck gave can be fetched again", "trips.rt", "|| from.is_none() && !self.trips.dug.contains(&unit) ", ""),
    ("what was still aboard hides the goods of a trip", "story.rt", " else if from.1 != here { *from = (from.1, here); }", ""),
    ("a guard with rounds aboard is on one trip for ever", "trips.rt", "else if again || aboard.is_empty()", "else if aboard.is_empty()"),
    ("a load from two places is a way from the last", "trips.rt", "if !whole || now.place.is_none()", "if now.place.is_none()"),
    ("one unit of fuel was for sale", "policy.rt", "up(*worth, *units), *units)); }", "up(*worth, *units), 1)); }"),
    ("nobody says which plant works", "craft.rt", "if self.lots.contains_key(&plant) { more.push(", "if !self.lots.contains_key(&plant) && false { more.push("),
    ("jobs go on in a station that fell", "ships.rt", "self.jobs.iter().filter(|row| row.1.base == place)", "self.jobs.iter().filter(|row| row.1.base == station)"),
    ("half a cent is dropped", "read.rt", "if digit(part, places) >= 5 { value += 1; }", ""),
    ("an id is written as it comes", "read.rt", "if valid(name) { return name.to_string(); }", "return name.to_string();"),
    ("rows that are missing are no error", "read.rt", "if count != held {", "if count < held {"),
    ("a file that is cut short is read", "read.rt", "if last != \"end\" {", "if last == \"none\" {"),
    ("a part of an answer that failed counts", "told.rt", "if matches!(one.get(\"success\"), Some(J::Bool(false))) { continue; }", ""),
    ("a bid pays its tax when it is placed", "told.rt", "tax + (held - units * price).max(0)", "tax"),
    ("an answer that says no counts", "told.rt", "if done { part(\"details\") } else { J::Null }", "part(\"details\")"),
    ("goods that only the question names are nameless", "told.rt", "fields.insert(0, (\"item_id\".to_string(), item.clone()));", "let _ = item;"),
    ("a message explains only its own moment", "claim.rt", "from: now - TICK, until: now + TICK,", "from: now, until: now,"),
    ("two buyers of one price are one", "claim.rt", "self.numbers.entry((party, unit, word))", "self.numbers.entry((NONE, unit, word))"),
    ("tax is shared by heads", "claim.rt", "fill.worth.max(0) as u64", "fill.worth.min(1) as u64"),
    ("parts that do not add up are booked", "claim.rt", "(over < 0 || worth == 0 || word == SELL)", "worth == 0"),
    ("a late answer happened when it came", "claim.rt", "found.iter().copied().min().unwrap_or(NOWHERE).min(claim.teller);", "claim.teller;"),
    ("a late answer looks past the next change of the wallet", "claim.rt", "if at > claim.teller && self.flows[at].iter().any(|flow| flow.enters(spot, unit) || flow.leaves(spot, unit)) { break; }", ""),
    ("a late answer explains what was lost before its command", "claim.rt", "for at in all.partition_point(|fact| fact.at < claim.from)..all.len() {", "for at in 0..all.len() {"),
    ("a late answer looks further than ecdysis did", "claim.rt", "if settled.is_empty() { i64::MAX } else { now }", "i64::MAX"),
    ("a late answer that no reading shows is a question", "claim.rt", "if at == NOWHERE && !claim.late && watched(names, *spot) { return false; }", "if at == NOWHERE && watched(names, *spot) { return false; }"),
    ("what ecdysis settled counts beside the answer", "claim.rt", "if !late.iter().any(|flow| flow.unit == cr && flow.amount != 0) { late.extend(settled); }", "late.extend(settled);"),
    ("what another pilot paid explains a sum", "claim.rt", "if !flow.loose() && all[at].pilot != all[claim.teller].pilot { continue; }", ""),
    ("what is known is explained before what is not", "claim.rt", "self.flows[at].sort_by_key(|flow| !flow.loose());", ""),
    ("fuel beside a late refuel is found", "claim.rt", "if flows.iter().all(|flow| flow.from.kind == Kind::Cash) {", "if flows.is_empty() {"),
    ("a move that turns out to be a purchase leaves nothing behind", "claim.rt", "for flow in taken.iter().filter(|flow| flow.word == GUESSED) {", "for flow in taken.iter().filter(|flow| flow.amount < 0) {"),
    ("what a late answer names beyond the reading is lost", "claim.rt", "self.flows[home].push(if *amount > 0 { Flow::went(*unit, left, *spot, MISSING) } else { Flow::came(*unit, left, *spot, FOUND) });", "let _ = left;"),
    ("a gap beside a late answer is as large as the answer", "claim.rt", "let left = amount.abs() - self.take(claim, home, *spot, *unit, *amount);", "let left = amount.abs() + 0 * self.take(claim, home, *spot, *unit, *amount);"),
    ("goods that no reading shows yet are counted at once", "claim.rt", "!flow.settled && unseen.contains(", "flow.settled && unseen.contains("),
    ("a move answers a message", "claim.rt", "(own.word, own.from.kind, own.to.kind) == (flow.word, flow.from.kind, flow.to.kind)", "own.word == flow.word"),
    ("a gift from a stranger is one of ours that waited", "pass.rt", "giver.is_none() && self.text(*row.0).starts_with(\"gift:\")", "self.text(*row.0).starts_with(\"gift:\")"),
    ("what an hour spent goes with the ship that was lost in it", "day.rt", "(\"spent\", std::mem::take(&mut spent))", "(\"spent\", if *left >= from + HOUR - 1 { std::mem::take(&mut spent) } else { Vec::new() })"),
    ("an old building stands nowhere", "day.rt", "strip_prefix(\"asset:ppe:facilities\")", "strip_prefix(\"asset:ppe:nowhere\")"),
    ("fuel for another ship of ours is gone", "claim.rt", "if gives && flow.unit == fuel &&", "if gives && flow.unit == NONE &&"),
    ("fuel from our own pilot is a gift", "claim.rt", "..Flow::moved(fuel, units(&field(one, \"fuel\")), self.spot(Kind::Between, String::new()), tank) });", "..Flow::came(fuel, units(&field(one, \"fuel\")), tank, \"gain:given\") });"),
    ("a fare that only the answer names is a gift", "claim.rt", "told.details.get(\"passenger_arrivals\")", "told.details.get(\"\")"),
    ("the tag of our own faction is a stranger", "claim.rt", "let name = tag(name);", ""),
    ("the tag of our faction has one case", "claim.rt", "for name in [entity.to_lowercase(), entity.to_uppercase(), entity.to_string()]", "for name in [entity.to_string()]"),
    ("the first half of a trade that fits is joined", "cross.rt", "for sure in [true, false] {", "for sure in [false] {"),
    ("a seller gets more than the buyer paid", "cross.rt", "gives.cash <= gets.cash && ", ""),
    ("the fee of a trade between our pilots is lost", "cross.rt", "Flow::went(give.unit, left,", "Flow::went(give.unit, 0,"),
    ("the name of the faction is a stranger", "cross.rt", "if named == faction { treasury } else { named }", "named"),
    ("halves days apart are one trade", "cross.rt", "].at <= HOUR)", "].at <= 100 * HOUR)"),
    ("a correction is a fact of its own", "fact.rt", "again: tail.starts_with('v'),", "again: tail == \"v\","),
    ("the answer behind a reading comes after it", "fact.rt", ".at.min(seen - 1); }", ".at.max(seen - 1); }"),
    ("an estimate of ecdysis is money", "fact.rt", "if NO_BOOKS.contains(&word(row, \"basis\")) { return; }", ""),
    ("our own offers are prices", "day.rt", "if self.own(one) { continue; }", "if self.own(one) && units(one) < 0 { continue; }"),
    ("a hole between two files is no error", "day.rt", "if last.1 != start {", "if last.1 > start {"),
    ("an older file may come last", "day.rt", "if last.2 >= snapshot {", "if last.2 == i64::MAX {"),
    ("who comes later was there at the start", "day.rt", "if fact.at > since { fresh", "if fact.at < 0 { fresh"),
    ("a shelf that ecdysis reads for the first time was empty", "day.rt", "if *amount > then {", "if *amount < then {"),
    ("rent is asked again in every file", "day.rt", "if all[at] != old[at] { self.ask(what, base, cr, all[at] - old[at]); }", "if all[at] != 0 { self.ask(what, base, cr, all[at]); }"),
    ("a fight that goes on has ended", "day.rt", "if word(row, \"status\") != \"ended\" { return; }", ""),
    ("hours of an earlier file count again", "day.rt", "(all[at] - old[at]).max(0));", "all[at].max(old[at]));"),
    ("a lost command is never answered", "day.rt", " else if !self.told.did.is_empty() { self.asked", " else if self.now.at < 0 { self.asked"),
    ("what was on its way before the books is no question", "day.rt", "if amount > 0 { self.ask(if", "if amount < 0 { self.ask(if"),
    ("lent goods that were gone before the books are no question", "day.rt", "if left > 0 { self.ask(LENT", "if left < 0 { self.ask(LENT"),
    ("the treasury holds what came after it was read", "day.rt", "fact.at > treasury", "fact.at < 0"),
    ("goods of others are ours at the start", "day.rt", "self.guests_at_start(&mut sums);", "sums.retain(|spot, _| spot.0.kind != Kind::Guest);"),
    ("a reading counts goods of others as ours", "day.rt", "(amount - self.lodged(spot.name, unit)).max(0);", "amount;"),
    ("a reading shows again what a message told", "day.rt", "self.absorb();", ""),
    ("one price is shared by units", "deal.rt", "(if known { worth } else { amount })", "(if known { amount } else { amount })"),
    ("a sale without goods is no question", "deal.rt", "self.ask(UNNAMED, self.now.place, cr, sum(&got, |_| true));", "let _ = UNNAMED;"),
    ("a sale to our own pilot is a sale", "deal.rt", "if party.is_none() && !named.is_none() { self.ask(HALF", "if deal == usize::MAX { self.ask(HALF"),
    ("goods sold at another station were sold here", "deal.rt", "self.now.place = self.venue(&flows, here);", ""),
    ("the listing fee is part of the bid", "deal.rt", "(told.total(\"listing_fee\") - ", "(0 * told.total(\"listing_fee\") - "),
    ("every purchase on a bid takes its whole tax", "deal.rt", "let left = tax - (gone * tax / price).min(tax);", "let left = 0 * gone * price;"),
    ("a bid is filled before its tax is known", "deal.rt", "let levy = if done { tax.min(rest - price) } else { rest - price };", "let levy = tax.min(rest - price);"),
    ("an offer that is filled at once is all listed", "deal.rt", "let price = (worth - there).clamp(0, rest);", "let price = rest + 0 * (worth - there);"),
    ("an offer that is changed gives its goods back", "deal.rt", "let seen = sum(&carve(&mut self.flows, flow.amount, |one| one.leaves(lot, flow.unit) && one.word == MISSING), |_| true);", "let seen = 0;"),
    ("a bid that vanishes leaves its tax", "deal.rt", "if flow.word == BUY || flow.word == MISSING {", "if flow.word == BUY {"),
    ("the fee of a job is forgotten", "craft.rt", "takes: takes.clone(), fees });", "takes: takes.clone(), fees: 0 * fees });"),
    ("a job ends with its first part", "craft.rt", "if left > 0 { return; }", ""),
    ("a refund gives back everything", "craft.rt", "self.wasted(unit, amount - want, spot);", ""),
    ("credits that a plant gives back are found", "craft.rt", "if flow.unit == cr { \"collect:recovery:job\" } else { FOUND }", "FOUND"),
    ("one job takes the refund of another", "craft.rt", "back.sort_by_key(|flow| flow.job.is_none());", ""),
    ("the faction gets the refund of its pilot", "craft.rt", "self.spot(Kind::Cash, &format!(\"wallet:{}\", self.text(self.now.actor).to_string()))", "self.spot(Kind::Cash, \"treasury\")"),
    ("a job that nobody saw begin is no question", "craft.rt", "self.ask(UNKNOWN, flow.to.name, flow.unit, flow.amount);", "let _ = (UNKNOWN, flow);"),
    ("what a list tells of a job after a message comes twice", "craft.rt", "self.listed_again(&mut got);", ""),
    ("a cancel that names no job we know ends another", "craft.rt", "!back.is_empty() && back.iter()", "back.iter()"),
    ("what a job wastes belongs to who cancels it", "craft.rt", "self.now.purpose = job.purpose.or(here.purpose);", ""),
    ("fuel made from cells is bought", "craft.rt", "refuels && (burns", "refuels && flow.amount < 0 && (burns"),
    ("goods in the way of a cancelled ship come back", "craft.rt", "self.wasted(unit, amount - shown - back, spot);", ""),
    ("an older message takes what a later one explains", "pass.rt", "!flow.sure && flow.early == [false; 2]", "flow.early == [false; 2]"),
    ("what a message told comes again with the reading", "pass.rt", "if flow.early[1] { self.early(flow.to, flow.unit, flow.amount); }", ""),
    ("the reserve pays what a stranger gives", "pass.rt", "row.0 == word && deal == 0", "row.0 == word"),
    ("a parcel for nobody is aid", "pass.rt", "let new = if to.is_none() {", "let new = if to.is_none() && flow.amount < 0 {"),
    ("lent goods that are gone are no question", "pass.rt", "if flow.word == \"lose:forfeit\" { self.ask(LENT, flow.from.name, flow.unit, part); }", ""),
    ("a building that was bought was built", "pass.rt", "if !known && goods.is_empty() {", "if !known && goods.len() == usize::MAX {"),
    ("one loss heard twice is two losses", "ships.rt", "if same {", "if same && signs.is_empty() {"),
    ("a cover outlives its ship", "ships.rt", "self.uncover(ship, self.now.at);\n        self.fold(pilot);", "self.fold(pilot);"),
    ("a cover costs the job that lost the ship", "ships.rt", "self.now.purpose = paid.purpose;", ""),
    ("a cover never ends", "ships.rt", "row.1.1.at + COVERED <= until", "row.1.1.at < 0"),
    ("any payment after a loss is a grant", "ships.rt", "if after != FLOOR ||", "if"),
    ("the modules of a scrapped ship are scrap", "ships.rt", "self.strip(lot, self.now.actor, Some(modules));", "let _ = modules;"),
    ("a ship we flew is a new ship", "ships.rt", "self.parked(item).unwrap_or(", "self.parked(item).filter(|lot| lot.is_none()).unwrap_or("),
    ("all that is aboard a new ship is a gift", "ships.rt", "flow.unit == fuel && flow.word == FOUND", "flow.word == FOUND"),
    ("a drone is lost as often as it is told", "ships.rt", "if !self.ships.gone.insert(id) ||", "if !self.ships.gone.insert(id) && self.now.at < 0 ||"),
    ("what vanishes after a lost command is missing", "story.rt", "let missing = self.unanswered(missing);", ""),
    ("what was set aside stays aside", "story.rt", "let found = self.answered(found);", ""),
    ("goods that nobody saw come are used at once", "story.rt", "Now { at: now.at - 1, ..now }", "Now { at: now.at, ..now }"),
    ("an offer that vanished is still open", "story.rt", "self.enter(back);", "let _ = back;"),
    ("a trip ends only where it began", "trips.rt", "trip.from.is_none() || trip.from == now.place", "trip.from == now.place"),
    ("a trip goes on under the next order", "trips.rt", "let left = !now.purpose.is_none() && old != now.purpose || kind == \"released\";", "let left = kind == \"released\";"),
    ("a trip that served others pays for the goods", "trips.rt", "trip.from = NONE;", "trip.last += 0;"),
    ("the cost of a trip is shared by kinds", "trips.rt", "(\"weight\", txt(one.units))", "(\"weight\", txt(1))"),
    ("goods that stay aboard pay for the trip", "trips.rt", "if from.is_none() || from != but {", "if from.is_none() || !but.is_none() {"),
    ("a bid has no depth", "worth.rt", "let part = left.min(depth);", "let part = left.max(depth.min(0));"),
    ("what others paid counts in full", "worth.rt", "self.worth * 8 / (self.units * 10)", "self.worth / self.units"),
    ("goods beyond the depth bring the last step", "worth.rt", "ask.unwrap_or(last).min(last)", "ask.unwrap_or(last).max(last)"),
    ("an order stands without its parent", "policy.rt", "wanted.insert(above.parent.clone());", ""),
    ("the plan counts one pilot", "policy.rt", "whole(order, \"budget_pilots\") * ran", "whole(order, \"budget_pilots\").min(1) * ran"),
    ("the plan counts what an earlier file held", "policy.rt", ".unwrap_or(end).max(start);", ".unwrap_or(end);"),
    ("the station of an order is space", "policy.rt", "self.bases.insert(place);", ""),
    ("a way needs no fuel", "policy.rt", "if way.fuel > 0 {", "if way.fuel < 0 {"),
    ("our own policy is not read", "lib.rt", "keys.extend(own);", ""),
    ("the questions come by name", "lib.rt", "rows.sort_by_key(|row| -row.0);", ""),
)


def run(folder, *words):
    return subprocess.run(words, cwd=folder, text=True, capture_output=True)


def refused(folder, words, module, old, new):
    path = folder / f"crates/intake/src/{module}"
    text = path.read_text()
    if text.count(old) != 1:
        sys.exit(f"{words}: {old} is not there once")
    path.write_text(text.replace(old, new))
    built = run(folder, "tc", "build")
    if built.returncode:
        sys.exit(f"{words}: {built.stderr}")
    tested = run(folder, sys.executable, "-B", "tests/ecdysis.py", "build/inside/gaiap", "0-6")
    path.write_text(text)
    return tested.returncode != 0, "; ".join(sorted({case or name for name, case in re.findall(r"^(?:FAIL|ERROR): (\w+).*?(?:case='([^']+)'|$)", tested.stderr, re.M)}))


if __name__ == "__main__":
    part, parts = map(int, (sys.argv[1] if sys.argv[1:] else "1/1").split("/"))
    with tempfile.TemporaryDirectory() as home:
        folder = Path(home) / "gaiap"
        for name in ("crates", "docs", "examples", "tests", "toolchain"):
            shutil.copytree(ROOT / name, folder / name, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(ROOT / "crates.toml", folder)
        run(folder, "git", "init", "-q")
        seen = [refused(folder, "nothing", "lib.rt", "mod accounts;", "mod accounts;")[0]]
        for mutant in MUTANTS[part - 1::parts]:
            fine, cases = refused(folder, *mutant)
            seen.append(not fine)
            print("ok  " if fine else "FAIL", f"{mutant[0]}: {cases}", flush=True)
    sys.exit(any(seen))
