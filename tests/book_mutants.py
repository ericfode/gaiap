"""Plant one mistake at a time in gaiap book and see a test fail: python3 tests/book_mutants.py --build COMMAND --program FILE [--run COMMAND] [--folder DIR] [--only WORDS] [--part K/N]"""

import argparse
import pathlib
import re
import shlex
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
TESTS = "Kinds MinimumCases Back Prices Unknown Time Refused Examples Lantern Random".split()
MUTANTS = (
    ("a debt below zero goes unnoticed", "books", "Element::Liability => self.has(cell),", "Element::Liability => 0,"),
    ("a lot forgets its purpose", "books", "purpose: at.purpose.or(own.purpose), party", "purpose: at.purpose, party"),
    ("a circle claims to be exact", "books", "if self.looped && basis == Basis::Allocated", "if self.looped && basis == Basis::Agreed"),
    ("an explanation opens a gap of its own", "books", "{ gap.or(self.id) } else { NONE }", "{ self.id } else { NONE }"),
    ("a lot outlives the event that a correction took back", "books", "Old::Lot(id, None) => { self.lots.remove(id); }", "Old::Lot(_, None) => {}"),
    ("terms survive a replay", "books", "Old::Lot(id, Some(lot)) => { self.lots.insert(*id, lot.clone()); }", "Old::Lot(_, Some(_)) => {}"),
    ("goods that came back count twice in a replay", "books", "Old::Gone(deal, Some(before)) => { self.gone.insert(*deal, *before); }", "Old::Gone(_, Some(_)) => {}"),
    ("a sale outlives the event that a correction took back", "books", "Old::Gone(deal, None) => { self.forget(*deal); }", "Old::Gone(_, None) => {}"),
    ("a sale of the same moment comes back", "books", "since..Deal { when: When { time: now, name: 0 }, ..since }", "since..Deal { when: When { time: now + 1, name: 0 }, ..since }"),
    ("the newest sale comes back first", "books", "self.gone.range(since..Deal { when: When { time: now, name: 0 }, ..since })", "self.gone.range(since..Deal { when: When { time: now, name: 0 }, ..since }).rev()"),
    ("strangers sell back what others bought", "books", "!party.is_none() && self.j.text(party) != \"unknown\"", "!party.is_none()"),
    ("nobody in particular sells back", "books", "Some(when) if self.named(party) => when.time", "Some(when) => when.time"),
    ("a sale that came back in part keeps its whole price", "books", "price: self.price - now.price, ..*self }", "price: self.price, ..*self }"),
    ("the pool of all places never shrinks", "books", "*pool += delta;", "*pool += delta.max(0);"),
    ("the pool of all places is the shelf at hand", "books", "if self.scope == Pools::Place { return", "if self.scope == Pools::Place || c.at.lot.is_none() { return"),
    ("a closed lot goes on", "books", "if lot.open { Ok(lot.clone()) }", "if lot.open || lot.shell < 99 { Ok(lot.clone()) }"),
    ("units without a price leave first", "books", "blank: share(self.has(pool.blank), all, units), cost: share(self.has(pool.cost)", "blank: self.has(pool.blank).min(units), cost: share(self.has(pool.cost)"),
    ("a write-down stays when the goods go", "books", "written: share(self.owes(pool.written), all, units),", "written: 0,"),
    ("an explanation takes more than was missing", "books", "require(units <= all, \"\")", "require(units <= all || units > 0, \"\")"),
    ("found goods look priced", "books", "for cell in [pool.units, pool.blank] {", "for cell in [pool.units] {"),
    ("goods lose their write-down on the way", "books", "let alike = self.code(from.written) == self.code(to.written);", "let alike = self.code(from.written) != self.code(to.written);"),
    ("a fitted module joins the pool of all places", "books", "if self.scope == Pools::Entity && !fitted { NONE }", "if self.scope == Pools::Entity { NONE }"),
    ("goods of others are forgotten in a closed lot", "books", " || self.code(cell) == \"held:custody\"", ""),
    ("costs are rounded down", "books", "{ release(amount, all, part).unwrap_or(0) }", "{ if all == 0 { 0 } else { (amount as u128 * part.min(all) as u128 / all as u128) as u64 } }"),
    ("a later event explains an earlier gap", "books", "late || seen(self.id) == seen(gap)", "late || seen(self.id) >= seen(gap)"),
    ("an event from before the gap is told to wait", "books", "require(seen(self.id) >= seen(gap), \"\")", "require(seen(self.id) <= seen(gap) || late, \"\")"),
    ("two gaps are joined at the earlier one", "books", "if seen(gaps[0]) > seen(gaps[1]) {", "if gaps[1].is_none() || !gaps[0].is_none() && seen(gaps[0]) < seen(gaps[1]) {"),
    ("the newest departure is matched first", "books", "..since }).next().map(|(trip, left)|", "..since }).next_back().map(|(trip, left)|"),
    ("a week has one moment less", "books", "now.saturating_sub(self.idle)", "now.saturating_sub(self.idle - 1)"),
    ("the price of dearer goods is called freight", "books", "over.min(share(load.moved + fare, load.units, back))", "over"),
    ("the trip home is not counted as paid", "books", "let over = share(cost + fare, load.units, back)", "let over = share(cost, load.units, back)"),
    ("goods may come back twice", "books", "if some == left { self.trips.remove(&trip); } else { self.trips.insert(trip, (left - some, cost - part)); }", ""),
    ("the cost of a trip counts as price once the goods move on", "books", "self.book(load.cost, load.moved, load.moved, from.cost", "self.book(load.cost, load.moved, 0, from.cost"),
    ("of two events of one moment the first line comes first", "lib", "    named.sort();\n", ""),
    ("sales of one moment come back as they were booked", "books", "let deal = Deal { sold, party, item, when, ", "let deal = Deal { sold, party, item, when: When { name: 0, ..when }, "),
    ("departures of one moment come back as they were booked", "books", "let trip = Trip { place: from.rests, unit, when, ", "let trip = Trip { place: from.rests, unit, when: When { name: 0, ..when }, "),
    ("a replay remembers a departure that was used", "books", "Old::Trip(trip, Some(before)) => { self.trips.insert(*trip, *before); }", "Old::Trip(_, Some(_)) => {}"),
    ("a replay sees a departure twice", "books", "Old::Trip(trip, None) => { self.trips.remove(trip); }", "Old::Trip(_, None) => {}"),
    ("a replay counts a fare twice", "books", "Old::Moved(cell, before) => { self.moved.insert(*cell, *before); }", "Old::Moved(_, _) => {}"),
    ("freight that joined goods on the shelf counts as price", "money", "        b.moving = true;\n", ""),
    ("a policy cannot say how long goods may be away", "lib", "Some(time) if !time.is_null() => natural(time), _ => Ok(usual)", "_ => Ok(usual)"),
    ("a number too large is kept", "books", "if now > MOST { self.full = Some(cell); }", "if now > 4 * MOST { self.full = Some(cell); }"),
    ("old wear is forgotten when the books open", "trade", "b.step(p.wear, wear, opening, b.basis, NONE);", ""),
    ("a barter that brings more cash than its cost shows no sale", "trade", "excess = less.saturating_sub(more);", "excess = less.saturating_sub(more).min(1);"),
    ("a ship taken for goods of unknown cost looks priced", "trade", "if trade.doubt.0 > 0 || parts[at].blank > 0 {", "if parts[at].blank > 0 {"),
    ("a ship that took nothing of the price looks priced", "trade", "if trade.doubt.0 > 0 || parts[at].blank > 0 {", "if trade.doubt.0 > 0 {"),
    ("the best known of the goods given away counts", "trade", "if load.blank as u128 * trade.doubt.1 as u128 > trade.doubt.0 as u128 * load.units as u128 {",
     "if load.blank > 0 && (trade.doubt.0 == 0 || trade.doubt.0 as u128 * load.units as u128 > load.blank as u128 * trade.doubt.1 as u128) {"),
    ("found goods are bought after they were found", "trade", "b.explains([g.of, NONE], false)?;", ""),
    ("a gift of the game is called a gain", "trade", "let free = |line: &Line| trade.income.is_some() && ", "let free = |line: &Line| trade.income.is_none() && "),
    ("a filled order stays promised", "trade", "lower(b, \"memo:committed\", paid)?;", ""),
    ("more comes back than was lost", "trade", "require(open == units, \"\").map_err(|_| format!(\"Only {open} of", "require(open == units || open < units, \"\").map_err(|_| format!(\"Only {open} of"),
    ("goods bought from another cancel the sale", "folk", "require(deal.party == party || friends, \"\")", "require(deal.party == party || friends || !friends, \"\")"),
    ("one friend is enough for a go-between", "folk", "b.folk.related.contains(&deal.party) && b.folk.related.contains(&party)", "b.folk.related.contains(&deal.party) || b.folk.related.contains(&party)"),
    ("a go-between is a stranger", "folk", "require(deal.party == party || friends, \"\")", "require(deal.party == party || friends && !friends, \"\")"),
    ("a cheaper return leaves the whole sale cancelled", "trade", "b.step(gone.price - paid, gain, gone.income, b.basis, NONE);", ""),
    ("a round trip that nobody named comes back as new goods", "trade", "b.recent(party, g.item, rest)", "b.recent(NONE, g.item, rest)"),
    ("the charges of what came back are lost", "trade", "undo(b, &pool, g, &back, paid + extra)", "undo(b, &pool, g, &back, paid)"),
    ("a swap takes back an old sale", "trade", "if swapped || !gap.is_none() || ", "if !gap.is_none() || "),
    ("a purchase that explains a gap takes back an old sale", "trade", "if swapped || !gap.is_none() || ", "if swapped || "),
    ("a purchase at an unknown price takes back an old sale", "trade", " || g.price == Price::Unknown { return Ok((back, gap)); }", " { return Ok((back, gap)); }"),
    ("the rest of a purchase names the sale that came back", "trade", "if named.is_empty() { g.of } else { NONE }", "g.of"),
    ("a job forgets what it will give", "making", "if !e.deed.makes.is_empty() { plan(b, &e.deed.makes)?; }", ""),
    ("goods that came are still to come", "making", "if b.j.cells[cell as usize].unit == g.unit { b.set(cell, b.has(cell) - b.has(cell).min(g.units.unwrap_or(0)))?; }", ""),
    ("a new plan adds to the old one", "making", "awaited(b, b.at.lot).into_iter().map(|cell| (cell, 0))", "awaited(b, b.at.lot).into_iter().map(|cell| (cell, b.has(cell)))"),
    ("a trip says what it makes", "making", "require(lot.shell == JOB, ", "require(lot.shell < PLANT, "),
    ("a ship stays busy after its trip", "making", "if !lot.with.is_none() { mark(b, BUSY, Dims { lot: lot.with, ..lot.at }, false)?; }", ""),
    ("a ship that nobody has flies", "making", "require(known, \"\")", "require(known || !known, \"\")"),
    ("an order has a ship", "making", "require(shell < PARCEL, ", "require(shell < PLANT, "),
    ("a job forgets its recipe", "making", "format!(\"{PRODUCT}:{}\", b.j.text(lot.recipe))", "PRODUCT.to_string()"),
    ("a recipe gives nothing", "making", "require(e.deed.recipe.is_none() || !e.deed.makes.is_empty(), \"Say in makes what this recipe gives\")?;", ""),
    ("terms for a debt that is not there", "making", "require(!parties.is_empty(), \"\").map_err(|_| format!(\"{} is no open claim or debt\", b.j.text(id)))?;", "if parties.is_empty() { return Ok(Dims { lot: id, ..NOWHERE }); }"),
    ("one of two lenders is picked", "making", "require(parties.len() == 1, \"\")", "require(parties.len() > 0, \"\")"),
    ("what others pledged looks like our own risk", "making", "if ours { \"memo:claimed\" } else { \"memo:exposed\" }", "if ours { \"memo:exposed\" } else { \"memo:exposed\" }"),
    ("a new list keeps the old pledges", "making", "b.pledges(at.lot, at.party).into_iter().map(|cell| (cell, 0)).collect()", "Vec::new()"),
    ("others pledge our ship", "making", "require(!known || !ours, \"\")", "require(true, \"\")"),
    ("we pledge what nobody has", "making", "require(known || ours, \"\")", "require(true, \"\")"),
    ("one name is a claim and a debt", "making", "require(sides.iter().all(|side| *side == ours), \"\")", "require(true, \"\")"),
    ("a paid debt keeps its pledge", "money", "for cell in b.pledges(lot, party) { b.set(cell, 0)?; }", ""),
    ("one lender who is paid frees what the other holds", "books", "self.has(*c) > 0 && self.j.cells[*c as usize].at.party == party", "self.has(*c) > 0 && (party.is_none() || !party.is_none())"),
    ("a lost ship stays pledged", "plant", "if account == BUSY || account.contains(PLEDGE)", "if account == BUSY"),
    ("an account gets a name that nobody can read back", "books", "require(account.len() <= LONGEST && ", "require(account.len() <= 2 * LONGEST && "),
    ("a unit gets a name that nobody can read back", "books", "self.j.text(unit).len() <= LONGEST", "self.j.text(unit).len() <= 2 * LONGEST"),
    ("the money of a transfer follows the goods", "trade", "line.onward.or(d.to)", "d.to"),
    ("money moves to where it is", "trade", "require(from != to, \"A move needs two different holdings\")?;", ""),
    ("a friend gives support", "folk", "self.inside.contains(&party) || self.related.contains(&party)", "self.inside.contains(&party)"),
    ("a member gives support", "folk", "self.inside.contains(&party) || self.related.contains(&party)", "self.related.contains(&party)"),
    ("a bonus from a friend is income", "folk", ".chain(&d.services)", ""),
    ("nobody asks who gets a payment", "folk", ".chain(&d.back)", ""),
    ("a cost becomes aid for a friend", "folk", ".chain(&d.into)", ""),
    ("a charge becomes aid for a friend", "folk", ".chain(&d.charges)", ""),
    ("a grant from a friend is income", "folk", "\"revenue:support\" | \"revenue:grant\" if circle", "\"revenue:support\" if circle"),
    ("a stranger gives support", "folk", "(silent || self.circle(party) || self.outside.contains(&party))", "(silent || !silent)"),
    ("a book without a list knows nobody", "folk", "(silent || self.circle(party)", "((silent && !silent) || self.circle(party)"),
    ("support from nobody in particular", "folk", "!party.is_none() && j.text(party) != \"unknown\" && (silent", "(silent"),
    ("aid to a friend is a cost", "folk", "\"expense:aid\" if circle", "\"expense:aid\" if circle && !known"),
    ("an outsider contributes", "folk", "\"equity:contributed\" if outside", "\"equity:contributed\" if outside && !known"),
    ("an outsider gets a distribution", "folk", "\"equity:distributed\" if outside", "\"equity:distributed\" if outside && !known"),
    ("nobody in particular gets a distribution", "folk", "\"equity:distributed\" if !known", "\"equity:distributed\" if !known && known"),
    ("goods from an outsider are a contribution", "folk", "if kind == \"gain\" && b.j.text(d.word) == \"contributed\" { given(b, \"equity:contributed\", b.at.party)?; }\n", "\n"),
    ("a free entry gives without asking who", "folk", "for (account, own) in d.raws.iter().flat_map(|raw| [raw.from, raw.to]) { given(b, b.j.text(account), b.fill(own).party)?; }", ""),
    ("the party of the lot does not count", "folk", "given(b, b.j.text(line.account), b.fill(line.own).party)?;", "given(b, b.j.text(line.account), line.own.party.or(e.at.party))?;"),
    ("a new tie judges what is booked already", "fold", "if !e.told { folk::fair(b, e)?; }", "folk::fair(b, e)?;"),
    ("ties are never asked", "fold", "if !e.told { folk::fair(b, e)?; }", ""),
    ("the party of the event may be an own pilot", "folk", ".chain([b.at.party])", ""),
    ("the party of a line may be an own pilot", "folk", "d.by.iter().map(|line| line.own.party).chain([b.at.party])", "[b.at.party]"),
    ("work gets another purpose behind the back of the reader", "check", "raw.from.0 == raw.to.0 && purpose(raw.from.1) != purpose(raw.to.1)", "raw.from.0 == raw.to.0 && raw.from.1.purpose == raw.to.1.purpose"),
    ("a loan ends before its terms are known", "order", "if falls { tie.draws.push(Well::Terms(lot)); }", ""),
    ("a loan waits for its terms", "order", "else if self.vessel(e.at.lot) { tie.needs(e.at.lot); }", "else { tie.needs(e.at.lot); }"),
    ("a lost ship stays busy", "plant", "if account == BUSY || account.contains(PLEDGE)", "if account.contains(PLEDGE)"),
    ("a trip does not wait for its ship", "order", "        tie.needs(d.with);\n", ""),
    ("a loss comes back as a sale", "plant", "b.leave(false, g.item, NONE, ", "b.leave(true, g.item, NONE, "),
    ("goods bought back without a price look priced", "trade", "b.step(gone.blank, gone.void, pool.blank, Basis::Allocated, NONE);", ""),
    ("charges ignore what each thing took of the price", "trade", "if let (true, Some(shares)) = (known, split(extra, &paid))", "if let (false, Some(shares)) = (known || extra > 0, split(extra, &paid))"),
    ("charges follow the known prices though one is not known", "trade", "let known = lines.iter().all(|line| line.price != Price::Unknown);", "let known = !lines.is_empty();"),
    ("explained goods stay unpriced", "trade", "b.step((units - blank).min(b.has(to.blank)), to.blank, empty, b.basis, g.of);", ""),
    ("a delivery stays promised", "trade", "lower(b, \"memo:promised\", gross)?;", ""),
    ("goods of others go the wrong way", "trade", "if leaving { (mine, owner) } else { (owner, mine) }", "if leaving { (owner, mine) } else { (mine, owner) }"),
    ("an unclear source is guessed", "trade", "require(!vague, \"\")", "require(!vague || vague, \"\")"),
    ("sold goods are found again", "trade", "require(lost.iter().all(|deal| !deal.sold), \"\")", "require(lost.iter().all(|deal| !deal.sold || deal.sold), \"\")"),
    ("a shared price is called observed", "trade", "let basis = if shared { Basis::Allocated }", "let basis = if shared && asks.is_empty() { Basis::Allocated }"),
    ("a right counts as open work", "making", "if shell < PLANT { mark(", "if shell < 99 { mark("),
    ("a promise that shrinks grows", "books", "else { self.note(has - now, cell, contra); }", "else { self.note(has - now, contra, cell); }"),
    ("the first use takes all units without a price", "making", "let blank = share(unknown, left, units[i]);", "let blank = unknown.min(units[i]);"),
    ("an amount for what a job builds is overlooked", "making", "require(lot.shell == PLANT || !priced, ", "require(lot.shell == PLANT || !priced || priced, "),
    ("own goods on board take part with nothing", "making", "taker.cost = Some(b.value(&aboard, g.units.unwrap_or(0)));", "taker.cost = Some(b.value(&aboard, 0));"),
    ("what is still to come takes no part", "making", "all - kept(all, scale)", "all - kept(all, scale).min(0)"),
    ("a trip that cost nothing brings priced goods", "making", "let blank = if fed { unsure(g, parts[i].blank, doubt) } else { units };", "let blank = unsure(g, parts[i].blank, doubt);"),
    ("a ship from a trip that cost nothing looks priced", "making", "if !fed || doubt.0 > 0 || part.blank > 0 {", "if doubt.0 > 0 || part.blank > 0 {"),
    ("a ship built of goods of unknown cost looks priced", "making", "if !fed || doubt.0 > 0 || part.blank > 0 {", "if !fed || part.blank > 0 {"),
    ("doubt is rounded down", "making", " + doubt.1 as u128 - 1)", ")"),
    ("the first plates use up all the ore", "making", "let kept = kept(rest, scale);", "let kept = kept(rest, scale).min(0);"),
    ("the best known input decides", "making", "if all > 0 && blank as u128 * most.1 as u128 > most.0 as u128 * all as u128 {", "if all > 0 && blank > 0 && (most.0 == 0 || most.0 as u128 * all as u128 > blank as u128 * most.1 as u128) {"),
    ("a due date outlives its lot", "making", "b.code(cell).starts_with(\"memo:\") && b.code(cell) != \"memo:contra\"", "b.code(cell).starts_with(\"memo:\") && ![\"memo:contra\", \"memo:due\"].contains(&b.code(cell))"),
    ("spoiled input is called used", "making", "let aim = aim(b, line, NONE)?; (aim.1, aim.2) }", "let aim = aim(b, line, NONE)?; (\"out:used\", aim.2) }"),
    ("an amended life changes nothing", "making", "        last(b, id, life)?;\n        let old", "        let old"),
    ("a paid claim stays claimed", "money", "lower(b, \"memo:claimed\", earned)?;", ""),
    ("a fee is given up like missing money", "money", "b.code(to.cell) == \"expense:shrinkage\")?;", "b.code(to.cell).starts_with(\"expense:\"))?;"),
    ("everything may come back from a payment", "money", "require(returned < total, ", "require(returned <= total, "),
    ("a debt is called observed", "money", "let agreed = CLAIMS.contains(&b.code(cell)) && basis == Basis::Observed;", "let agreed = CLAIMS.contains(&b.code(cell)) && basis == Basis::Agreed;"),
    ("the stronger of two bases wins", "money", "from.basis.max(to.basis)", "from.basis.min(to.basis)"),
    ("more is explained than was missing", "money", "let open = b.lost(from.gap, from.cell);\n        return require(open >= amount, \"\")", "let open = b.lost(from.gap, from.cell);\n        return require(open >= amount || amount > 0, \"\")"),
    ("more is explained than was found", "money", "let open = b.found(to.gap, to.cell);\n        return require(open >= amount, \"\")", "let open = b.found(to.gap, to.cell);\n        return require(open >= amount || amount > 0, \"\")"),
    ("an allowance falls below zero", "money", "contra && b.owes(to.cell) < amount;", "contra && b.owes(to.cell) == 0;"),
    ("goods paid as wages are called used", "money", "\"expense:aid\" | \"expense:labor\" | \"equity:distributed\"", "\"expense:aid\" | \"equity:distributed\""),
    ("waste is called used", "money", "\"expense:waste\" | \"expense:loss\" => \"out:lost\"", "\"expense:loss\" => \"out:lost\""),
    ("all cost is drawn as one kind", "money", "pots.iter().map(|pot| b.has(*pot)).collect();\n        for", "pots.iter().map(|pot| if *pot == pots[0] { b.has(*pot) } else { 0 }).collect();\n        for"),
    ("freight joins goods that are gone", "money", "require(b.stock(&pool) > 0, \"\")", "require(b.stock(&pool) < u64::MAX, \"\")"),
    ("the later of two due dates counts", "money", "if old == 0 || time < old {", "if old == 0 || time > old {"),
    ("a paid debt stays due", "money", "if mine.iter().any(|c| CLAIMS.contains(&b.code(*c)) && b.balance(*c) != 0) { continue; }", "if !mine.is_empty() { continue; }"),
    ("a debt paid in part is no longer due", "money", "if mine.iter().any(|c| CLAIMS.contains(&b.code(*c)) && b.balance(*c) != 0) { continue; }", ""),
    ("an asset has two lives at once", "plant", "if !old.is_none() && old != unit {", "if !old.is_none() && old != unit && unit.is_none() {"),
    ("a loss on a sold ship is hidden", "plant", "b.step(net - paid, cost, loss, basis, NONE);", ""),
    ("a ship leaves its wear behind", "plant", "if let Some(cost) = same { b.step(b.owes(wear)", "if let (Some(cost), true) = (same, id.is_none()) { b.step(b.owes(wear)"),
    ("a moved ship leaves its wear", "plant", "[\"asset:plant\", \"asset:wear\", \"held:service\"]", "[\"asset:plant\", \"held:service\"]"),
    ("each wear rounds on its own", "plant", "let from = if same { old }", "let from = if same && old.used == 0 { old }"),
    ("use beyond the life costs more", "plant", "let used = e.deed.units.unwrap_or(0).min(b.has(left));", "let used = e.deed.units.unwrap_or(0);"),
    ("the last value is worn away too", "plant", "from.base.saturating_sub(from.residual)", "from.base"),
    ("a claim is given up twice", "plant", "fits(whole(b.balance(end) + b.balance(allowance)), line.price.known())?;", "fits(whole(b.balance(end)), line.price.known())?;"),
    ("a job is written down below zero", "plant", "            fits(held.iter().sum(), amount)?;\n", ""),
    ("shrinkage is called a loss", "plant", "if b.late { \"expense:shrinkage\"", "if b.late && cause.is_empty() { \"expense:shrinkage\""),
    ("goods are stolen after they were missed", "plant", "b.late = cause == \"shrinkage\";", "b.late = !cause.is_empty();"),
    ("an improvement changes no later wear", "plant", "let same = old.base == net + old.charged && ", "let same = old.span > 0 && "),
    ("a changed last value changes no later wear", "plant", "old.residual == lot.residual && ", ""),
    ("a changed life changes no later wear", "plant", " && old.span == b.has(left) + old.used;", ";"),
    ("a count above the books finds nothing", "facts", "if units > has { b.find(&pool, units - has)?; }", ""),
    ("a count that agrees leaves no mark", "facts", "b.note(1, contra, counted);", ""),
    ("a second count adds to the first", "facts", "let has = b.has(seen);", "let has = b.has(seen).min(0);"),
    ("nobody could count, forever", "facts", "b.note(b.has(unknown), unknown, contra);", ""),
    ("a raw move explains an earlier gap", "facts", "[\"expense:shrinkage\", \"out:lost\"].contains(&b.code(to))", "!raw.of.is_none()"),
    ("a raw move takes what is not there", "facts", "require(!held || b.balance(cell) >= 0, \"\")", "require(!held || b.balance(cell) >= -9, \"\")"),
    ("a raw move explains more than is open", "facts", "require(raw.of.is_none() || open >= raw.amount, \"\")", "require(raw.of.is_none() || open >= raw.amount || open < raw.amount, \"\")"),
    ("missing goods leave their cost on the shelf", "facts", "b.step(load.cost - load.written, pool.cost, cost, Basis::Unexplained, NONE);", ""),
    ("a till falls below zero when cash is missing", "facts", "b.watched.insert(cell);", ""),
    ("a count comes before the rest of its moment", "order", "\"count\" => 2,", "\"count\" => 0,"),
    ("a write-down comes before the purchase of its moment", "order", "\"impair\" => if e.deed.plant.is_empty() { 1 } else { 0 },", "\"impair\" => 0,"),
    ("an explanation comes before its gap", "order", "tie.explains(line.of);", ""),
    ("a trip is shared out before its last cost", "order", "if kind == \"wear\" || kind == \"yield\" { tie.draws.push(Well::Cost(e.at.lot)); }", ""),
    ("cost arrives after the lot was emptied", "order", "tie.needs(line.to);\n            tie.feeds.push(Well::Cost(line.to));", "tie.needs(line.to);"),
    ("goods leave before the goods of the same moment come", "order", "self.feeds.push(Well::Goods(key, item));", ""),
    ("a lot ends before its last use", "order", "self.feeds.push(Well::Life(lot));", ""),
    ("new terms come after their use", "order", "if kind == \"amend\" { tie.amends(e.at.lot); }", ""),
    ("goods of a closed lot come home too late", "order", "if kind == \"close\" { tie.feeds.push(", "if kind == \"closed\" { tie.feeds.push("),
    ("raw goods come too late", "order", "if kind == \"post\" { self.raws(&mut tie, e); }", ""),
    ("a circle does not wait for goods that are short", "order", ".find(|i| !stuck.contains(i))", ".find(|i| stuck.len() < 9999 || !stuck.contains(i))"),
    ("a circle takes all its events at once", "order", "let chosen = if free.is_empty() {", "let chosen = if free.len() < 99 {"),
    ("the newest gap is explained first", "issue", "for piece in pieces.iter_mut() {", "for piece in pieces.iter_mut().rev() {"),
    ("a changed place is corrected at the new place only", "issue", "let moved = !chain.booked.is_empty() && chain.at != at;", "let moved = chain.booked.is_empty() && chain.at != at;"),
    ("a gap that grows clears itself", "issue", "else if crossed(&less, &more) {", "else if less.is_empty() && crossed(&less, &more) {"),
    ("a correction names no cause", "issue", "if !out.contains(cause) { out.push(*cause); }", "if out.contains(cause) { out.push(*cause); }"),
    ("late news leaves its own moment as it was", "fold", "effective.unwrap_or(0) < since { break; }", "effective.unwrap_or(0) <= since { break; }"),
    ("what was short is not tried again", "fold", "left.len() == before { return Ok(()); }", "left.len() <= before { return Ok(()); }"),
    ("an event that never fits is forgotten", "fold", "for (chain, why) in &self.held {", "for (chain, why) in self.held.iter().skip(99) {"),
    ("a till may stay a little below zero", "fold", "if self.books.overdrawn(cell) == 0 { continue; }", "if self.books.overdrawn(cell) < 9 { continue; }"),
    ("the first who drew answers for an empty till", "fold", "(first..self.applied.len()).rev().find(", "(first..self.applied.len()).find("),
    ("an entry without a time changes the books", "fold", "self.books.undo(&last.steps, &last.saved);\n            self.issue", "self.issue"),
    ("an event taken back keeps its entry", "fold", "for chain in gone {", "for chain in gone.into_iter().skip(1) {"),
    ("a changed past is accepted", "lib", "let same = at < prior.entries.len() && ledger::write::row(prior, &prior.entries[at]).render() == row;", "let same = at < prior.entries.len();"),
    ("a lost end of the prior journal is accepted", "lib", "require(now.entries.len() >= prior.entries.len(), \"\")", "require(now.entries.len() + 9 >= prior.entries.len(), \"\")"),
    ("the prior journal of another faction is accepted", "lib", "prior.entity == now.entity && ", ""),
    ("money without a time explains a gap", "check", "require(e.effective.is_some() || !goods && !rest,", "require(e.effective.is_some() || !goods,"),
    ("a gift has a price", "check", "require(how != \"given\" || unknown,", "require(how != \"given\" || unknown || !unknown,"),
    ("a total of nothing is a price", "check", "require(d.total != Some(0), ", "require(d.total != Some(0) || d.total == Some(0), "),
    ("a correction moves its event in time", "event", "require(old.effective == e.effective, \"\")", "require(old.effective == e.effective || e.revision > 1, \"\")"),
    ("a goal without a receipt is reached", "event", "if proven { \"outcome:achieved\" }", "if proven || !proven { \"outcome:achieved\" }"),
    ("a corrected gap cannot be explained", "event", "for of in d.by.iter_mut().chain(&mut d.back).map(|l| &mut l.of) { *of = roots.get(of).copied().unwrap_or(*of); }", ""),
    ("a place that nobody listed is accepted", "shape", "places.is_empty() || places.contains(&dims.place)", "places.is_empty() || !places.is_empty()"),
    ("goods share by a weight that somebody thought up", "shape", "require(row.get(\"weight\").is_none(), ", "require(row.get(\"weight\").is_none() || row.get(\"weight\").is_some(), "),
    ("an old price counts", "price", "now - offer.time <= self.fresh", "now - offer.time <= self.fresh.max(now)"),
    ("a price that was seen later counts", "price", ".filter(|time| *time <= now)", ".filter(|time| *time <= now.max(*time))"),
    ("a price of a place outlives the next look", "price", "Some(offer.time) == last && ", "last.is_some() && offer.time <= now && "),
    ("nothing is a price", "price", " && offer.price > 0", ""),
    ("a price reaches all units", "price", "let some = offer.depth.min(units - seen);", "let some = if offer.depth == 0 { 0 } else { units - seen };"),
    ("the lowest bid and the highest ask come first", "price", "if bid { u64::MAX - offer.price } else { offer.price }", "if bid { offer.price } else { u64::MAX - offer.price }"),
    ("the highest ask comes first", "price", "if bid { u64::MAX - offer.price } else { offer.price }", "u64::MAX - offer.price"),
    ("what is bought is shared by bids", "price", "self.walk(item, bid, ", "self.walk(item, bid || !bid, "),
    ("one kind of goods needs a price", "price", "if let (false, Some(now)) = (alike, now) {", "if let (true, Some(now)) = (alike || !alike, now) {"),
    ("units beyond the depth look priced", "price", "taker.bare(*worth))", "taker.bare(*worth).min(0))"),
    ("an asset that takes nothing looks priced", "price", "if self.solid && worth == 0 { self.units }", "if self.solid && worth == u64::MAX { self.units }"),
    ("own goods on board are called unpriced", "price", "if self.solid || self.cost.is_some() { 0 }", "if self.solid { 0 }"),
    ("goods and assets share with what is still to come", "price", "require([0, open.len()].contains(&solid), ", "require([0, open.len()].contains(&solid) || solid > 0, "),
    ("assets count by the piece beside what is still to come", "price", "t.weight.unwrap_or(t.units)).sum()", "t.weight.unwrap_or(t.units).min(t.units)).sum()"),
    ("an event without a time knows the prices", "books", "self.prices.fair(takers, amount, bid, self.times.get(&self.id).map(|when| when.time))", "self.prices.fair(takers, amount, bid, self.times.get(&self.id).map(|when| when.time).or(Some(9)))"),
    ("a fee is called a service", "words", "(\"fee\", \"expense:fee\")", "(\"fee\", \"expense:other\")"),
    ("goods from a shipment count as made", "words", "cost: \"asset:wip\", made: \"landed\" }", "cost: \"asset:wip\", made: \"made\" }"))


def arrange(folder):
    if folder.exists():
        shutil.rmtree(folder)
    shutil.copytree(ROOT, folder, ignore=shutil.ignore_patterns(".git", "__pycache__", "build"))
    subprocess.run(["git", "init", "-q", folder], check=True)


def failure(run, program, folder):
    done = subprocess.run([*run, "python3", "-B", str(folder / "tests/book.py"), program, "-f", *TESTS], capture_output=True, text=True, cwd=folder)
    found = re.search(r"^(?:FAIL|ERROR): (\w+)", done.stderr, re.M)
    assert found or "\nOK" in done.stderr, done.stderr[-1500:]
    return found[1] if found else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", required=True)
    parser.add_argument("--program", required=True)
    parser.add_argument("--run", default="")
    parser.add_argument("--folder", type=pathlib.Path, default=ROOT / "build" / "book-mutants")
    parser.add_argument("--only", default="")
    parser.add_argument("--part", default="1/1")
    args = parser.parse_args()
    folder, run = args.folder.resolve(), shlex.split(args.run)
    part, parts = map(int, args.part.split("/"))
    arrange(folder)
    build = lambda: subprocess.run(shlex.split(args.build), cwd=folder, capture_output=True, text=True)
    missed = []
    for name, module, old, new in MUTANTS[part - 1::parts]:
        if args.only not in name:
            continue
        path = folder / "crates" / "book" / "src" / f"{module}.rt"
        text = path.read_text()
        assert text.count(old) == 1, f"{name}: {module}.rt holds the text {text.count(old)} times"
        path.write_text(text.replace(old, new))
        done = build()
        found = failure(run, args.program, folder) if done.returncode == 0 else None
        says = f"caught: {name}, by {found}" if found else f"MISSED: {name}" if done.returncode == 0 else f"NOT BUILT: {name}: {(done.stdout + done.stderr)[-600:]}"
        print(says, flush=True)
        path.write_text(text)
        missed += [] if found else [name]
    done = build()
    assert done.returncode == 0, done.stderr
    assert failure(run, args.program, folder) is None, "a test fails without a mistake"
    sys.exit(f"{len(missed)} mistakes were not caught" if missed else 0)


if __name__ == "__main__":
    main()
