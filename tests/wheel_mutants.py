"""Plant one mistake at a time in gaiap wheel and see a test refuse it, and a proof too if it is in the laws: tc check --only wheel_mutants --with K/N"""

from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MUTANTS = (
    ("the opening is a week of its own", "flows", "let here = if *at <= start { None } else { turn(*at) };", "let here = turn(*at).or(Some(0));"),
    ("a turn ends before its last moment", "flows", "*from < at && at <= *to", "*from <= at && at < *to"),
    ("credits in an order are free", "flows", "\"asset:restricted\" { self.aside += sign; }", "\"asset:restricted\" { self.aside += 0 * sign; }"),
    ("there is no oldest turn", "flows", ".max(1).min(MOST)", ".max(1)"),
    ("a gap that was explained is still a gap", "flows", "past.flows[old].gaps -= m.amount as i128;", "let _ = &past.flows[old];"),
    ("a licence is equipment", "flows", "\"asset:lent\" | \"asset:right\" => Side::Claim,", "\"asset:lent\" => Side::Claim,\n        \"asset:right\" => Side::Gear,"),
    ("a loan is a debt like any other", "flows", "\"liability:borrowed\" | \"equity:contributed\" => Side::Outside", "\"equity:contributed\" => Side::Outside"),
    ("a ship on a long trip rests", "flows", "self.flows[self.begun].busy.extend(", "BTreeSet::new().extend("),
    ("a corrected price is a sale", "flows", "if sign > 0 || !self.deed.apart && added.amount >= x {", "if sign > 0 {"),
    ("a contributed ship counts twice", "flows", "\"in:given\" if !valued => Change::Given,", "\"in:given\" => Change::Given,"),
    ("goods given for a ship are lost", "flows", "_ if swap && !deed.ship.is_empty() => flow.thing(Change::Built, deed.ship, spot, x),", ""),
    ("a ship bought during the turn rests", "flows", "*begin <= flow.from", "*begin <= flow.to"),
    ("a lost ship rests", "flows", "self.ended.get(lot).is_none_or(|end| *end > flow.to)", "self.ended.len() < usize::MAX"),
    ("what was there does not count for the average cost", "flows", "pools.entry(spot).or_insert(*held)", "pools.entry(spot).or_default()"),
    ("a building that is given up was free", "flows", "matches!(b, Side::Cost | Side::Harm) {", "matches!(b, Side::Gap) {"),
    ("a toll is a fee", "flows", "(_, \"fee\") => if detail == \"toll\" { \"toll\" } else { \"fee\" },", "(_, \"fee\") => \"fee\","),
    ("goods at a building site are lost", "flows", "_ if site => flow.thing(Change::Built, to.lot, spot, x),", ""),
    ("goods for the owners are a cost", "flows", "\"out:given\" if deed.shared => flow.thing(Change::Shared, ship, spot, x),", ""),
    ("goods for the owners make the others cheaper", "flows", "|| shared(j, m) { continue; }", "{ continue; }"),
    ("parts of a scrapped ship were made", "flows", "_ if apart => Change::Apart,", ""),
    ("old stock is worth what it cost", "worth", "if leaves { if let Some(deal) = self.brought(spot, brought)?", "if !leaves && leaves { if let Some(deal) = self.brought(spot, brought)?"),
    ("a lost ship is worth what it cost", "worth", "if matches!(kind, Change::Lost | Change::Shared) { self.replaced(spot, !lot.is_empty(), units.abs())? }", "if kind == Change::Lost { Worth { again: part(self.work.pools[&spot].amount, self.work.pools[&spot].units, units.abs()), old: 0 } }"),
    ("goods in a fire are only less stock", "worth", "Change::Lost => self.lost += worth.all(),", "Change::Lost => if thing.1.is_empty() { self.stock -= worth.all() } else { self.lost += worth.all() },"),
    ("what nobody gives again is lost for nothing", "worth", "got as i128 + part(cost.amount.max(0), cost.units, short as i128), old: 0", "got as i128, old: 0"),
    ("lost goods count at the cheapest place", "worth", "(anywhere || place == spot.1)", "(anywhere || !place.is_empty())"),
    ("a ship is as dear as the dearest yard", "worth", "&& there.amount < got", "&& there.amount > got"),
    ("a price that nobody knew does not matter", "worth", "if known.is_none() { *missing", "if known.is_none() && all < 0 { *missing"),
    ("quotes come before what we paid ourselves", "views", "if own.is_empty() { vec![self.quoted(side, spot)?] } else { own }", "match self.quoted(side, spot) { Some(row) => vec![row], None if own.is_empty() => return None, None => own }"),
    ("a lower bid is a lower price", "views", "{ then.min(now) }", "{ then }"),
    ("a dearer offer is a higher price", "views", "{ then.max(now) }", "{ then }"),
    ("a bid takes any number of units", "views", "quote.depth.unwrap_or(1)", "quote.depth.unwrap_or(1).max(PLENTY)"),
    ("every deal of a turn has the mean price", "flows", "if !rows.iter().all(Deal::real)", "if rows.len() > 1 || !rows.iter().all(Deal::real)"),
    ("the worst deal is compared first", "flows", "if side == \"bid\" { rows.reverse(); }", "if side == \"ask\" { rows.reverse(); }"),
    ("a corrected price is a deal of its own", "flows", "if !rows.iter().all(Deal::real) { return vec![all]; }", ""),
    ("a far quote counts beside what we paid that week", "views", "if near.is_empty() && !now {", "if near.is_empty() {"),
    ("what we paid does not count beside an offer", "views", "(now || near.is_empty())", "near.is_empty()"),
    ("the last purchase is forgotten", "views", "(now || near.is_empty())", "now"),
    ("our own trips and jobs give nothing again", "views", "own(policy, past, &asks, &runs)", "own(policy, past, &asks, &Runs::new())"),
    ("only the last trip counts", "views", "(run.lot, run.gives) = (lot, run.gives + units * FINE);", "*run = Run { lot, gives: units * FINE, ..Run::default() };"),
    ("what was looted can be looted again", "views", "took(run) || !given(*spot)", "took(run) || !given(*spot) || run.gives > 0"),
    ("goods that came back were made twice", "views", "map_or(\"\", |need| need.1)", "map_or(\"\", |_| \"\")"),
    ("the fee of a job is no part of what it makes", "views", "batch.fees.max(0)", "batch.fees.min(0)"),
    ("each cargo of a trip pays for the others", "views", "sum(&outs, need.0) > 0", "sum(&outs, need.0) < 0"),
    ("a better trip is a better price", "views", "last.quotes.clone(), ways)", "last.quotes.clone(), last.ways.clone())"),
    ("a quote of tomorrow is known today", "views", "quote.at <= at && at - quote.at <= policy.limits.fresh", "quote.at.abs_diff(at) <= policy.limits.fresh.max(604_800_000)"),
    ("every missing price hides the verdict", "turns", "unpriced > 0 && turn.left > 0 && more.total > least && (more.steady as i128 - least).abs() <= unpriced", "unpriced > 0"),
    ("a missing price never hides the verdict", "turns", "(more.steady as i128 - least).abs() <= unpriced", "unpriced < 0"),
    ("goods from the shelf are paid twice", "turns", "Put { shelf: cover, ..row }", "Put { shelf: 0 * cover, ..row }"),
    ("a sold ship pays for nothing", "turns", "let sold = flow.once", "let sold = 0 * flow.once"),
    ("a ship sold above its cost pays only its cost", "flows", "account == \"revenue:gain\" && !c.at.lot.is_none()", "account.is_empty()"),
    ("a sold ship pays for goods", "turns", "if row.lot.is_empty() { 0 } else { more(row) }", "more(row)"),
    ("replacing a ship is growth", "turns", "part.replaces = cover;", "part.replaces = 0 * cover;"),
    ("what was paid out is still saved", "turns", "(rest - out.max(0)).max(0)", "rest"),
    ("what others paid need not be earned back", "turns", "(rest - out.max(0)).max(0) } else { rest }", "(rest - out.max(0)).max(0) } else { 0 }"),
    ("a ship that works at once is paid", "turns", "savings >= 0 && savings + turn.left.max(0) as i128 >= early", "savings >= 0"),
    ("half an idle addition is an idle one", "turns", "2 * part(false) > ready", "2 * part(false) >= ready.max(1)"),
    ("a site counts only its last part", "turns", ".chain(old).map(", ".chain(old.take(0)).map("),
    ("a loss slows every hour", "turns", "(before.left as i128 + before.lines.lost)", "(before.left as i128)"),
    ("a week of losses has a pace below zero", "turns", "(before.left as i128 + before.lines.lost).max(0)", "(before.left as i128 + before.lines.lost)"),
    ("a payback is shown for what nobody saw at work", "turns", "ready > 0 && 2 * part(true) >= ready", "ready > 0"),
    ("what guests pay for shows nothing", "turns", "is_some_and(|place| flow.serves(*place))", "is_none()"),
    ("guests at any place show it", "flows", "line.place == place && deal.amount > 0", "deal.amount > 0"),
    ("a prize is no push", "turns", "(\"once\", once)", "(\"once\", 0 * once)"),
    ("a loss that did not come again is growth", "turns", "cr(parts.hours + parts.usage - losses - service)?", "cr(parts.hours + parts.usage - service)?"),
    ("a ship that only takes the place of a lost one is growth", "turns", "rest.clamp(0, due + part)", "rest.clamp(0, 0 * (due + part))"),
    ("everything that rises makes up for a lost ship", "turns", "let again = flown.clamp(0, hours);", "let again = hours;"),
    ("the hours of an addition make up for a lost ship", "turns", ".max(0) * more / price).sum()", ".max(0) * more * 0 / price).sum()"),
    ("what a new ship brings a week later is growth", "turns", "due: (due + part - back).min(part)", "due: 0 * (due + part - back).min(part)"),
    ("what never came back is missed for ever", "turns", "due: (due + part - back).min(part)", "due: due + part - back"),
    ("whoever stays on the ground was shot down", "turns", "grounded(old, flow).min(-flown).max(0)", "(-flown).max(0)"),
    ("a lost ship is missed although nothing less is left over", "turns", "(-rest * gone / -flown).clamp(0, took * gone / before.hours as i128)", "took * gone / before.hours as i128"),
    ("a lost ship had brought all that is missing", "turns", ".clamp(0, took * gone / before.hours as i128)", ".max(0)"),
    ("rent is paid by the hour", "turns", "before.lines.lost + before.lines.paid)", "before.lines.lost)"),
    ("a service that stopped is growth", "turns", "cr(parts.hours + parts.usage - losses - service)?", "cr(parts.hours + parts.usage - losses)?"),
    ("stolen money is no leak", "turns", "(\"losses\", lines.lost + cash)", "(\"losses\", lines.lost + 0 * cash)"),
    ("a gap within the limit is too much", "turns", "flow.gaps * WHOLE as i128 <= flow.turnover", "flow.gaps * WHOLE as i128 * 2 <= flow.turnover"),
    ("the reserve may be spent", "holds", "credits - (policy.reserve as i128) < first", "credits < first"),
    ("two ways to one place have no common limit", "holds", "(&other.gives.item, &other.gives.place) == (&way.gives.item, &way.gives.place)", "other.id == way.id"),
    ("a way has no most", "holds", "most(way).is_none_or(|most| done(way) < most)", "most(way).is_none_or(|most| done(way) < most + 1)"),
    ("the highest price is the best offer", "holds", "let adds = (each - gets.unwrap_or(0)) * units;", "let adds = each - gets.unwrap_or(0);"),
    ("what lies there already is still missing", "holds", "(depth - taken, bid.price", "(depth, bid.price"),
    ("goods to keep serve a bid", "holds", "-= goods.units as i128", "-= 0 * goods.units as i128"),
    ("an open bid looks like what we paid", "holds", "by: \"goods\", side: \"bid\"", "by: \"goods\", side: \"ask\""),
    ("an idle ship is not seen", "holds", "works(past, policy, **lot, flow) == Some(false)", "works(past, policy, **lot, flow) == None"),
    ("an offer that costs more than it brings counts", "holds", "adds <= least ||", "adds == 0 ||"),
    ("a loop is as good as before", "loops", "ratio(&past.flows[now - 1], item)", "ratio(flow, item)"),
    ("fuel for the ore costs no fuel", "loops", "* FINE + others(past, flow, item, batch, &mut known);", "* FINE + 0 * others(past, flow, item, batch, &mut known);"),
    ("the plan of the whole period holds in every turn", "aims", "amount * (flow.to - flow.from) as i128 / (policy.period.to - policy.period.from).max(1) as i128", "amount * (flow.to - flow.from).min(1) as i128"),
    ("a service that did all it promised has stopped", "aims", "reached(now) < reached(before) && reached(now) < scaled(policy, now, goal.amount as i128)", "reached(now) < reached(before)"),
    ("the reserve is saved for the target", "page", "past.aside - policy.reserve as i128 - fill", "past.aside - fill"),
    ("what the reserve lacks is forgotten", "page", "(target.price as i128 - saved).max(0)", "(target.price as i128 - saved.max(0)).max(0)"),
    ("a new ship in the last turn has shown what it brings", "page", "first + 1 < turns.len() && lot.price > lot.replaces", "lot.price > lot.replaces"),
    ("a long list is cut without a word", "page", "if others.is_empty()", "if !others.is_empty()"),
    ("the smallest rows of a long list are shown", "page", "b.0.abs().cmp(&a.0.abs())", "a.0.abs().cmp(&b.0.abs())"),
    ("a loss is a gain", "laws", "sum.stock as i128 - sum.lost as i128", "sum.stock as i128 + sum.lost as i128"),
    ("what does not repeat is forgotten", "laws", "left(sum) + sum.once as i128 + sum.outside as i128", "left(sum) + sum.outside as i128"),
    ("savings pay before the turn", "laws", "let own = part(put, left);", "let own = part(put, savings);"),
    ("hours count at the new pace", "laws", "* (works as i128 - worked as i128) / worked as i128", "* (works as i128 - worked as i128) / works.max(1) as i128"),
    ("a difference as large as materiality counts", "laws", "left <= before + least", "left < before + least"),
    ("an idle addition turns the wheel", "laws", "facts.growth as i128 <= least || !facts.works", "facts.growth as i128 <= least"),
    ("nothing left over is a slow wheel", "laws", "} else if left <= 0 {", "} else if left < 0 {"),
    ("a payback is rounded down", "laws", "+ (each as u128 - 1)) / each", ") / each"),
)


run = lambda folder, *words: subprocess.run(words, cwd=folder, text=True, capture_output=True)


def tried(folder, words, module, old, new):
    path = folder / f"crates/wheel/src/{module}.rt"
    text = path.read_text()
    path.write_text(text.replace(old, new))
    built = run(folder, "tc", "build")
    assert not built.returncode, f"{words}: {built.stderr}"
    tested = run(folder, sys.executable, "-B", "tests/wheel.py", "build/inside/gaiap")
    proven = module == "laws" and run(folder, "tc", "trial", "wheel", "--only", "laws-").returncode == 0
    path.write_text(text)
    return tested.returncode == 0, proven, ", ".join(sorted({case or "a random week" for case, _ in re.findall(r"case='([^']+)'|(seed)=", tested.stderr)} or re.findall(r"^(?:FAIL|ERROR): (\w+)", tested.stderr, re.M)))


if __name__ == "__main__":
    part, parts = map(int, (sys.argv[1] if sys.argv[1:] else "1/1").split("/"))
    lost = [words for words, module, old, _ in MUTANTS if (ROOT / f"crates/wheel/src/{module}.rt").read_text().count(old) != 1]
    assert not lost, f"The code has no single place for {lost}"
    with tempfile.TemporaryDirectory() as home:
        folder = Path(home) / "gaiap"
        for name in ("crates", "toolchain", "tests", "examples", "docs"):
            shutil.copytree(ROOT / name, folder / name, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(ROOT / "crates.toml", folder)
        run(folder, "git", "init", "-q")
        assert tried(folder, "nothing", "laws", "pub enum Verdict", "pub enum Verdict")[:2] == (True, True), "The program as it is does not pass its own tests and proofs"
        seen = []
        for mutant in MUTANTS[part - 1::parts]:
            passed, proven, cases = tried(folder, *mutant)
            seen.append(passed or proven)
            print("FAIL" if seen[-1] else "ok  ", f"{mutant[0]}: {cases}", flush=True)
    sys.exit(any(seen))
