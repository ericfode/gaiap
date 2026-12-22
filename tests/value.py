"""Work out by hand, and by a second method, what goods take and what they bring, and compare."""

import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLATES = ROOT / "examples/plates"
WEEK = json.loads((PLATES / "week-1.policy.json").read_text())
END, HOUR, DAY = int(WEEK["period"]["toMs"]), 3_600_000, 86_400_000
PACE = 750

LANTERN = """
ask 1000 fuel 5.00; ask 400 ore 2.00; ask 200 plate 6.00; sold 500 ore 2.00; sold 300 plate 7.00; bid 100 plate@aurora 12.00
mine: 4 fuel > 20 ore, hauler 4h; make: 2 ore > 1 plate, fee 1.00; carry: 10 plate + 4 fuel > 10 plate@aurora, hauler 4h
"""

ANSWERS = [
    ("one plate at Aurora", LANTERN, "1 plate@aurora", {
        "gets": "5.00 = 1 carry 5.00", "full": "10.00 = 1 carry 10.00", "outside": "8.00 = 1 carry 8.00", "brings": "12.00 = 1 bid 12.00"}),
    ("more than the bid, the sales and the plates for sale", LANTERN, "300 plate@aurora", {
        "gets": "1500.00 = 300 carry 1500.00", "full": "3100.00 = 300 carry 3100.00", "outside": "1600.00 = 200 carry 1600.00, short 100",
        "brings": "2660.00 = 100 bid 1200.00 + 100 sold 960.00 + 100 gets 500.00"}),
    ("mining is dearer than buying once each hour counts", LANTERN, "500 ore", {
        "gets": "500.00 = 500 mine 500.00", "full": "1050.00 = 400 ask 800.00 + 100 mine 250.00", "outside": "800.00 = 400 ask 800.00, short 100",
        "brings": "800.00 = 500 sold 800.00"}),
    ("a depth ends in the middle", "ask 10 ore 1.00; ask 20 ore 2.00", "15 ore", {"gets": "20.00 = 10 ask 10.00 + 5 ask 10.00"}),
    ("everything on offer is not enough", "ask 10 ore 1.00; ask 20 ore 2.00", "40 ore", {"gets": "50.00 = 10 ask 10.00 + 20 ask 40.00, short 10"}),
    ("nobody offers it", "ask 10 ore 1.00", "5 plate", {"gets": "nobody, short 5", "brings": "nobody, short 5"}),
    ("nobody offers a part", "ask 10 ore 1.00; make: 2 ore + 1 coal > 1 plate", "5 plate", {"gets": "nobody, short 5"}),
    ("a way has a limit in units, and ends within a trip", "ask 99 fuel 5.00; ask 99 ore 2.00; mine: 1 fuel > 4 ore, most 6", "10 ore", {
        "gets": "15.50 = 4 ask 8.00 + 6 mine 7.50"}),
    ("a depth that nobody wrote down counts as one", "ask ? ore 1.00; ask 9 ore 3.00; bid ? ore 8.00", "3 ore", {
        "gets": "7.00 = 1 ask 1.00 + 2 ask 6.00", "brings": "12.00 = 1 bid 8.00 + 2 gets 4.00"}),
    ("little cheap fuel goes where it saves most",
     "ask 100 fuel 5.00; ask 900 fuel 15.00; ask 900 ore 2.00; mine: 4 fuel > 20 ore; make: 2 ore > 1 plate, fee 1.00; carry: 10 plate + 4 fuel > 10 plate@aurora",
     "200 plate@aurora", {"gets": "1300.00 = 200 carry 1300.00"}),
    ("fuel that fetches fuel", "ask 10 fuel 5.00; drill: 1 fuel > 10 gas; refine: 2 gas > 1 fuel, fee 1.60", "100 fuel", {"gets": "200.00 = 100 refine 200.00"}),
    ("a loop that feeds itself, and nobody sells any of it", "drill: 1 fuel > 10 gas; refine: 2 gas > 1 fuel, fee 1.60", "100 fuel", {"gets": "200.00 = 100 refine 200.00"}),
    ("what such a loop feeds", "drill: 1 fuel > 10 gas; refine: 2 gas > 1 fuel, fee 1.60; mine: 4 fuel > 20 ore; make: 2 ore > 1 plate, fee 1.00", "10 plate", {"gets": "18.00 = 10 make 18.00"}),
    ("a loop that eats more than it gives", "drill: 6 fuel > 10 gas; refine: 2 gas > 1 fuel", "100 fuel", {"gets": "nobody, short 100"}),
    ("a loop that costs nothing", "ask 10 fuel 5.00; drill: 1 fuel > 10 gas; refine: 2 gas > 1 fuel", "100 fuel", {"gets": "0.00 = 100 refine 0.00"}),
    ("a loop that goes round and brings nothing", "ask 9 ore 3.00; pack: 1 ore > 1 crate; open: 1 crate > 1 ore", "12 crate", {"gets": "27.00 = 9 pack 27.00, short 3"}),
    ("a loop that brings little more than it takes", "ask 1 fuel 50.00; drill: 999 fuel > 1000 gas; refine: 1 gas > 1 fuel, fee 0.01", "5 fuel", {"gets": "50.00 = 5 refine 50.00"}),
    ("two ways with the same load, and too little to carry", "ask 213 ore@aurora 8.75; slow: 19 ore@aurora > 19 ore, fee 4.01; fast: 32 ore@aurora > 32 ore", "289 ore", {
        "gets": "1863.75 = 213 fast 1863.75, short 76"}),
    ("rounded up once, at the end", "gather: > 3 ore, fee 10.00", "100 ore", {"gets": "333.34 = 100 gather 333.34"}),
    ("rounded down once for each block", "bid 7 ore 0.03; sold 9 ore 0.02", "16 ore", {"brings": "0.35 = 7 bid 0.21 + 9 sold 0.14"}),
    ("what outsiders paid stands before a lower bid", "sold 4 ore 20.00; bid 3 ore 12.00; bid 5 ore 17.00", "10 ore", {
        "brings": "161.00 = 5 bid 85.00 + 4 sold 64.00 + 1 bid 12.00"}),
    ("the rest brings no more than the block before", "bid 3 ore 12.00; sold 4 ore 10.00; ask 99 ore 9.00", "10 ore", {
        "brings": "92.00 = 3 bid 36.00 + 4 sold 32.00 + 3 gets 24.00"}),
    ("the rest brings what it takes to get it", "bid 3 ore 12.00; sold 4 ore 10.00; ask 99 ore 2.00", "10 ore", {
        "brings": "74.00 = 3 bid 36.00 + 4 sold 32.00 + 3 gets 6.00"}),
    ("only the newest fresh offer counts", "ask 9 ore 1.00 25h ago; ask 9 ore 2.00 3h ago; ask 5 ore 3.00 1h ago; ask 5 ore 4.00 1h ago; ask 9 ore 0.50 -1h ago", "9 ore", {
        "gets": "31.00 = 5 ask 15.00 + 4 ask 16.00"}),
    ("an offer as old as the limit still counts", "ask 9 ore 1.00 24h ago; ask 9 coal 1.00 25h ago", "9 ore", {"gets": "9.00 = 9 ask 9.00"}),
    ("an empty shelf hides what stood there before", "ask 9 ore 1.00 2h ago; ask 0 ore 1.00 1h ago", "9 ore", {"gets": "nobody, short 9"}),
    ("plates go where they bring most", LANTERN, "250 plate", {
        "brings": "1400.00 = 250 sold 1400.00", "best": "2040.00 = 50 sold@foundry 280.00 + 100 bid@aurora 1200.00 + 100 sold@aurora 960.00, the way 400.00"}),
    ("ore that no way carries off", LANTERN, "200 ore", {"best": "320.00 = 200 sold@foundry 320.00"}),
    ("hardly a buyer where it was made", "ask 99 fuel 5.00; bid 5 crate 0.10; bid 60 crate@aurora 12.00; carry: 10 crate + 4 fuel > 10 crate@aurora", "100 crate", {
        "brings": "0.50 = 5 bid 0.50, short 95", "best": "600.50 = 5 bid@foundry 0.50 + 60 bid@aurora 720.00, the way 120.00, short 35"}),
    ("a way that takes more than the buyer pays", "ask 99 fuel 5.00; bid 60 crate@aurora 1.00; carry: 10 crate + 4 fuel > 10 crate@aurora", "100 crate", {"best": "nobody, short 100"}),
    ("the cheap way is soon full", "bid 90 crate@aurora 9.00; quick: 10 crate > 10 crate@aurora, fee 10.00, most 20; slow: 10 crate > 10 crate@aurora, fee 40.00", "50 crate", {
        "best": "310.00 = 50 bid@aurora 450.00, the way 140.00"}),
    ("one way after the other", "bid 5 crate@treasury 9.00; first: 1 crate > 1 crate@aurora, fee 1.00; then: 1 crate@aurora > 1 crate@treasury, fee 2.00", "5 crate", {
        "best": "30.00 = 5 bid@treasury 45.00, the way 15.00"}),
    ("fuel that burns on its own way", "ask 500 fuel 5.00; bid 100 fuel@aurora 9.00; carry: 11 fuel > 10 fuel@aurora", "55 fuel", {
        "brings": "275.00 = 55 gets 275.00", "best": "450.00 = 50 bid@aurora 450.00"}),
    ("what is left brings nothing, for it takes nothing", "bid 4 ore@aurora 3.00; gather: > 1 ore; haul: 1 ore > 1 ore@aurora, fee 1.00", "10 ore", {
        "brings": "0.00 = 10 gets 0.00", "best": "8.00 = 6 gets@foundry 0.00 + 4 bid@aurora 12.00, the way 4.00"}),
]

OPENINGS = [
    ("Vega's bid", "", 750, ["100 of 100 plate@aurora: 700.00 for 500.00 more, 5.00 each, 12.50 an hour, 200.00 above, ends bid"]),
    ("an hour of a hauler usually brings more", "", 2000, ["100 of 100 plate@aurora: 500.00 for 700.00 more, 7.00 each, 8.75 an hour, -900.00 above, ends bid"]),
    ("a bid at what it takes", "bid 100 plate@aurora 5.00", 750, []),
    ("a bid that nobody can serve", "bid 0 plate@aurora 12.00; bid 100 water@aurora 50.00", 750, []),
    ("a bid where the good lies, after a better one", "bid 100 ore 2.50", 750, [
        "100 of 100 plate@aurora: 700.00 for 500.00 more, 5.00 each, 12.50 an hour, 200.00 above, ends bid",
        "100 of 100 ore@foundry: 200.00 for 50.00 more, 0.50 each, no hours, 50.00 above, ends bid"]),
    ("a smelter that makes 30 plates a turn", "make: 2 ore > 1 plate, fee 1.00, most 30; ask 0 plate 6.00; bid 100 plate@aurora 11.00", 750, [
        "30 of 100 plate@aurora: 210.00 for 120.00 more, 4.00 each, 10.00 an hour, 30.00 above, ends most of make"]),
    ("ore for 25 plates", "ask 50 ore 2.00; mine: 1 water > 1 ore; ask 0 plate 6.00; bid 100 plate@aurora 11.00", 750, [
        "25 of 100 plate@aurora: 175.00 for 100.00 more, 4.00 each, 10.00 an hour, 25.00 above, ends ore at foundry"]),
    ("more than the treasury holds", "ask 9000 plate 6.00; make: 1 water > 1 plate; bid 300 plate@aurora 12.00", 750, [
        "300 of 300 plate@aurora: 2400.00 for 1200.00 more, 4.00 each, 10.00 an hour, 300.00 above, ends credits"]),
]

WEEKS = {
    1: ({"plate@aurora": "5.00 10.00 12.00", "plate@foundry": "3.00 5.00 5.60", "ore@foundry": "1.00 2.00 1.60", "fuel@foundry": "5.00 5.00 5.00", "hauler@foundry": "700.00 700.00 700.00"},
        "100 plate: 200 ore 320.00, fees 100.00, cost 300.00, brings 560.00, adds 140.00, raises 13333, saves 300.00, best 1000.00 adds 580.00"),
    2: ({"plate@aurora": "5.00 10.00 9.60"}, "200 plate: 400 ore 640.00, fees 200.00, cost 800.00, brings 1120.00, adds 280.00, raises 13333, saves 400.00, best 1520.00 adds 680.00"),
    3: ({"plate@aurora": "5.00 10.00 9.60"}, "200 plate: 400 ore 640.00, fees 200.00, cost 600.00, brings 1120.00, adds 280.00, raises 13333, saves 600.00, best 1520.00 adds 680.00"),
    4: ({"plate@aurora": "5.00 10.00 9.60"}, "200 plate: 400 ore 640.00, fees 200.00, cost 600.00, brings 1120.00, adds 280.00, raises 13333, saves 600.00, best 1520.00 adds 680.00"),
}

MISTAKES = [
    ("prices", "quote.at <= end && ", "", "an offer of tomorrow counts"),
    ("prices", "end - quote.at <= policy.limits.fresh", "end - quote.at < policy.limits.fresh", "an offer as old as the limit is left out"),
    ("prices", "end - quote.at <= policy.limits.fresh", "true", "an old offer counts"),
    ("prices", "&& last.get(&(quote.item.as_str(), quote.place.as_str())) == Some(&quote.at)", "", "an older offer of the same place counts"),
    ("prices", ".filter(|way| carries(way))", "", "what we make counts as bought outside"),
    ("prices", "(whole - policy.haircut as u128)", "whole", "the haircut is forgotten"),
    ("prices", "(b.up * a.down).cmp(&(a.up * b.down))", "(a.up * b.down).cmp(&(b.up * a.down))", "the lowest bid is taken first"),
    ("prices", "got.amount.min(most)", "got.amount", "the rest brings more than the block before"),
    ("prices", " || policy.inside(party)", "", "a deal inside the group sets a price"),
    ("prices", " || entry.effective <= Some(policy.period.from)", "", "a sale of an earlier period counts"),
    ("prices", "if goods { row.1 -= sign * m.amount as i128; }", "if goods { row.1 += 1; }", "a sale of many units weighs like one"),
    ("prices", "if up { amount.div_ceil(units) } else { amount / units }", "amount / units", "the price of one is rounded for us"),
    ("market", "most: Some(ask.depth.unwrap_or(1))", "most: ask.depth", "an unknown depth has no end"),
    ("market", "fees.checked_add(way.hours.checked_mul(*hourly)?)", "fees.checked_add(way.hours.checked_mul(*hourly)? / 2)", "half of the hours count"),
    ("market", "costs, most: way.most }", "costs, most: None }", "the limit of a way is forgotten"),
    ("market", "if starts { self.add(source, origin); }", "if starts || true { self.add(source, origin); }", "a way counts although a part is missing"),
    ("market", "prices[*good] == UNKNOWN && picks[*good] != NOBODY", "false", "a loop that feeds itself has no price"),
    ("market", "self.exact(&moved, costs, up, prices, picks);", "", "a slow loop is not solved"),
    ("market", "let rest = whole(1).minus(row.remove(&good).unwrap_or(NONE));", "let rest = whole(1).minus(row.remove(&good).map_or(NONE, |_| NONE));", "a loop goes round only once"),
    ("market", "if !inside.contains(&good) { inside.push(good); }", "", "scarce goods keep their first price"),
    ("prices", "amount: part[0]", "amount: part[0] + part[1]", "the hours of a ship are printed as credits"),
    ("market", "(parts + WHOLE - 1 - SLACK) / WHOLE", "parts / WHOLE", "the units of a chain are rounded down"),
    ("search", "let Some(most) = market.sources[*source].most else { continue; };", "let Some(most) = market.sources[*source].most.filter(|most| *most > 9) else { continue; };", "small limits are not seen"),
    ("best", "most: Some(units) }, Origin::Pile", "most: None }, Origin::Pile", "more is sold than there is"),
    ("best", "way.gives.item == item && carries(way)", "way.gives.item == item", "new goods are sold with the old ones"),
    ("best", "if there != place { buyers.extend", "if true { buyers.extend", "buyers at home pay twice"),
    ("best", "costs: way.fees * FINE", "costs: 0", "the fees of the way are forgotten"),
    ("best", "let earned = amount + best.chain.iter().map(|row| row.amount).sum::<u64>();", "let earned = amount;", "the way is taken off twice"),
    ("best", "best.short = left - idle;", "best.short = 0;", "units that nobody wants are not told"),
    ("crafts", "amount > 0 && entry.effective > Some(period.from)", "amount > 0", "a job of an earlier period counts"),
    ("crafts", "(work.done, work.job) = (amount > 0 &&", "(work.done, work.job) = (", "a job counts before it is done"),
    ("crafts", ".map(|parts| parts + row.fees)", "", "the fees are forgotten"),
    ("crafts", "+= shares[at] as i128; }", "+= shares.iter().sum::<u64>() as i128; }", "each product carries all the parts"),
    ("crafts", "self.outside(item, place, units)?", "self.gets(item, place, units)?", "our own way counts as buying"),
    ("crafts", "into(&|part| part.best)", "into(&|part| part.brings)", "the parts stay where they are"),
    ("openings", "None => opening(&mut gets, bid, usual, cash)?", "None => None", "an opening below the usual pace is hidden"),
    ("openings", "proof.runs.last().copied().unwrap_or(0).div_ceil(WHOLE)", "(proof.runs.last().copied().unwrap_or(0) / WHOLE)", "part of a unit counts as served"),
    ("openings", "if first as i128 > cash", "if first as i128 > cash * 1000", "missing credits are not told"),
    ("openings", "usual.get(ship).copied().unwrap_or(0) as u128 * *hours as u128", "0 * usual.get(ship).copied().unwrap_or(0) as u128 * *hours as u128", "the usual pace is not taken off"),
    ("openings", "bid.price as u128 * units as u128", "bid.price as u128 * left as u128", "units that nobody serves are paid"),
    ("lib", "if it.steps.is_empty() { J::Null } else { count(it.amount) }", "count(it.amount)", "an unknown price is printed as zero"),
]

SLIPS = [
    ("plan-accept", "spent >= (amount + 1).checked_mul", "spent > (amount + 1).checked_mul", "a plan that costs a hundredth more passes"),
    ("plan-accept", "bound(sources, &proof.scarce, 0, target, given + 1)? == 0", "bound(sources, &proof.scarce, 0, target, given + 1)? == 1", "units are called short without a proof"),
    ("plan-accept", "    if !covers(&made, &used) {\n        return None;\n    }\n", "", "goods are used that nobody brings"),
    ("plan-balance", "gives > most as u128 * WHOLE", "gives > most as u128 * WHOLE + 1", "more is taken than the limit"),
    ("plan-balance", "made = raise(made, source.good, gives)?;", "made = raise(made, source.good, gives + 1)?;", "goods appear"),
    ("plan-covers", "saturating_sub(SLACK)", "saturating_sub(SLACK + 1)", "too much may be missing"),
    ("plan-bound", "        if rent > 0 {\n", "        if rent > 0 && source.most.is_some() {\n", "a source without a limit that beats the prices is ignored"),
    ("plan-bound", "rent.div_ceil(source.gives as u128)", "(rent / source.gives as u128)", "the rent of a limit is rounded for us"),
    ("plan-bound", ".saturating_sub(rents))", ".saturating_sub(rents / 2))", "half of the rents are forgotten"),
    ("plan-outlay", "checked_mul(need.units as u128)", "checked_mul(1)", "a way seems to need one of each part"),
    ("shares-share", "known[i].checked_add(shares[i])?", "known[i]", "the rest of an amount is lost"),
]


def cents(text):
    whole, part = text.split(".")
    return int(whole + part)


def credits(amount):
    return "null" if amount is None else f"{'-' * (int(amount) < 0)}{abs(int(amount)) // 100}.{abs(int(amount)) % 100:02d}"


def good(text):
    units, name = text.split()
    item, _, place = name.partition("@")
    return {"item": item, "place": place or "foundry", "units": units}


def spot(row):
    return row["item"], row["place"]


def quote(text):
    side, depth, name, price, *ago = text.split()
    row = good(f"{depth} {name}")
    at = END - int(ago[0][:-1]) * HOUR if ago else END
    return {"item": row["item"], "place": row["place"], "side": side, "price": str(cents(price)), "depth": None if depth == "?" else depth, "atMs": str(at)}


def way(text):
    name, needs, gives, more = re.fullmatch(r"(\w+): (.*?) ?> ([^,]+)(.*)", text).groups()
    row = {"id": name, "gives": good(gives), "needs": [good(part) for part in needs.split(" + ") if part], "fees": "0", "ship": None, "hoursMs": "0", "most": None}
    for word, value in (part.split() for part in more.split(", ")[1:]):
        row.update({"fee": lambda: {"fees": str(cents(value))}, "most": lambda: {"most": value}}.get(word, lambda: {"ship": word, "hoursMs": str(int(value[:-1]) * HOUR)})())
    return row


def policy(text, changes="", base=WEEK):
    split = lambda text: [line for line in re.split(r"[;\n]\s*", text) if line]
    about = lambda line: line.split(": ")[0] if ": " in line else (line.split()[0], line.split()[2])
    lines = [line for line in split(text) if about(line) not in map(about, split(changes))] + split(changes)
    return {**base, "quotes": [quote(line) for line in lines if ": " not in line], "ways": [way(line) for line in lines if ": " in line]}


def told(row):
    steps = " + ".join(f"{step['units']} {step['source']}{'@' + step['place'] if 'place' in step else ''} {credits(step['amount'])}" for step in row.get("steps") or row.get("sales", []))
    way = sum(int(use["amount"]) for use in row["chain"]) if "sales" in row else 0
    return ("nobody" if row["amount"] is None else f"{credits(row['amount'])} = {steps}") + f", the way {credits(way)}" * (way > 0) + (f", short {row['short']}" if row["short"] != "0" else "")


def offered(row):
    pace = f"{credits(row['perHour'])} an hour" if row["perHour"] else "no hours"
    return (f"{row['units']} of {row['left']} {row['item']}@{row['place']}: {credits(row['first'])} for {credits(row['gain'])} more, {credits(row['each'])} each, "
            f"{pace}, {credits(row['above'])} above, ends {row['ends']}")


def crafted(row):
    parts = ", ".join(f"{part['units']} {part['item']} {credits(part['brings'])}" for part in row["parts"])
    return (f"{row['units']} {row['item']}: {parts}, fees {credits(row['fees'])}, cost {credits(row['cost'])}, brings {credits(row['brings'])}, adds {credits(row['adds'])}, "
            f"raises {row['raises'] or 'null'}, saves {credits(row['saves'])}, best {credits(row['best']['amount'])} adds {credits(row['best']['adds'])}" + ", at a loss" * row["loses"])


def fresh(rules, side):
    old = int(rules["limits"]["freshMs"]) if "limits" in rules else DAY
    rows = [row for row in rules["quotes"] if row["side"] == side and 0 <= END - int(row["atMs"]) <= old]
    newest = {place: max(int(row["atMs"]) for row in rows if spot(row) == place) for place in {spot(row) for row in rows}}
    return [(spot(row), int(row["price"]), 1 if row["depth"] is None else int(row["depth"])) for row in rows if int(row["atMs"]) == newest[spot(row)]]


def sources(rules, usual=0, only=lambda way: True):
    return [{"gives": (place, 1), "needs": [], "costs": Fraction(price), "most": depth} for place, price, depth in fresh(rules, "ask")] + [
        {"gives": (spot(way["gives"]), int(way["gives"]["units"])), "needs": [(spot(need), int(need["units"])) for need in way["needs"]],
         "costs": int(way["fees"]) + Fraction(int(way["hoursMs"]) * (usual if way["ship"] == "hauler" else 0), HOUR), "most": way["most"] and int(way["most"])}
        for way in rules["ways"] if only(way)]


def least(sources, target, units):
    goods = sorted({good for source in sources for good in [source["gives"][0], *[need[0] for need in source["needs"]]]} | {target})
    count, much = len(sources) + 1, Fraction(10) ** 40
    rows, limits = [], []
    for good in goods:
        taken = [sum(units for need, units in source["needs"] if need == good) - (source["gives"][1] if source["gives"][0] == good else 0) for source in sources]
        rows.append([Fraction(units) for units in [*taken, good == target]])
        limits.append(Fraction(0))
    for at, source in enumerate(sources):
        if source["most"] is not None:
            rows.append([Fraction(source["gives"][1] * (at == other)) for other in range(count)])
            limits.append(Fraction(source["most"]))
    rows.append([Fraction(at == count - 1) for at in range(count)])
    limits.append(Fraction(units))
    gain = [-Fraction(source["costs"]) for source in sources] + [much]
    free, bases = list(range(count)), list(range(count, count + len(rows)))
    while entering := [at for at in range(count) if gain[at] > 0]:
        enter = min(entering, key=lambda at: free[at])
        _, _, leave = min((limits[at] / row[enter], bases[at], at) for at, row in enumerate(rows) if row[enter] > 0)
        pivot = rows[leave][enter]
        rows[leave] = [value / pivot for value in rows[leave]]
        rows[leave][enter] = 1 / pivot
        limits[leave] /= pivot
        for at, row in enumerate(rows):
            if at != leave and row[enter]:
                rows[at] = [value - row[enter] * new for value, new in zip(row, rows[leave])]
                rows[at][enter] = -row[enter] / pivot
                limits[at] -= row[enter] * limits[leave]
        rate = gain[enter]
        gain = [value - rate * new for value, new in zip(gain, rows[leave])]
        gain[enter] = -rate / pivot
        free[enter], bases[leave] = bases[leave], free[enter]
    runs = [next((limits[at] for at, name in enumerate(bases) if name == one), Fraction(0)) for one in range(count)]
    return runs.pop(), sum(run * source["costs"] for run, source in zip(runs, sources)), runs


def answer(sources, target, units):
    given, cost, _ = least(sources, target, units)
    if given.denominator != 1:
        given, cost, _ = least(sources, target, given.__floor__())
    return int(given), cost


def buyers(rules, item):
    blocks = {}
    for (name, place), price, depth in fresh(rules, "bid"):
        if name == item and depth:
            blocks.setdefault(place, []).append((Fraction(price), depth))
    paid = [(place, price * depth, depth) for (name, place), price, depth in fresh(rules, "sold") if name == item]
    for place in {row[0] for row in paid}:
        amount, depth = (sum(row[at] for row in paid if row[0] == place) for at in (1, 2))
        blocks.setdefault(place, []).append((Fraction(amount, depth) * 4 / 5, depth))
    return {place: sorted(rows, reverse=True) for place, rows in blocks.items()}


def brought(rules, target, units):
    rest, steps, last = units, [], None
    for price, depth in buyers(rules, target[0]).get(target[1], []):
        steps, rest, last = [*steps, (min(depth, rest), (price * min(depth, rest)).__floor__())], rest - min(depth, rest), price
    given, cost = answer(sources(rules), target, rest) if rest else (0, Fraction(0))
    return [step for step in [*steps, (given, cost.__ceil__() if last is None else min(cost.__ceil__(), (last * given).__floor__()))] if step[0]]


def carried(rules, target, units):
    (item, place), end, home = target, ("sold", ""), brought(rules, target, units)
    own = lambda spot: ("pile", spot[1]) if spot[0] == item else spot
    ways = [way for way in rules["ways"] if way["gives"]["item"] == item and carries(way)]
    given = sources(rules) + [{**way, "gives": (own(way["gives"][0]), way["gives"][1]), "needs": [(own(need), count) for need, count in way["needs"]]} for way in sources({**rules, "quotes": [], "ways": ways})]
    given += [{"gives": (own(target), 1), "needs": [], "costs": 0, "most": units}, {"gives": (end, 1), "needs": [], "costs": 0, "most": None}]
    elsewhere = [(there, depth, Fraction((price * min(depth, units)).__floor__(), min(depth, units))) for there, rows in buyers(rules, item).items() if there != place for price, depth in rows]
    given += [{"gives": (end, 1), "needs": [(own((item, there)), 1)], "costs": -price, "most": depth} for there, depth, price in [(place, count, Fraction(amount, count)) for count, amount in home] + elsewhere]
    return max(sum(step[1] for step in home), -least(given, end, units)[1].__ceil__())


def carries(way):
    return any(need["item"] == way["gives"]["item"] for need in way["needs"])


def second(rules, target, units):
    found = {name: answer(given, target, units) for name, given in (("gets", sources(rules)), ("full", sources(rules, PACE)), ("outside", sources(rules, 0, carries)))}
    home = brought(rules, target, units)
    return {**{name: (given, cost.__ceil__()) for name, (given, cost) in found.items()}, "brings": (sum(step[0] for step in home), sum(step[1] for step in home))}


def invented(draw, tag, large):
    number = lambda small, big: draw.choice([draw.randint(1, small), draw.randint(1, big)])
    limit, size, asks = *((1_000_000, 5000) if large else (400, 37)), draw.choice([[0, 1, 1, 2, 3], [0, 1, 1, 2, 3], [0, 0, 0, 1]])
    goods = [(f"good-{tag}-{n}", place) for n in range(draw.randint(2, 8 if large else 4)) for place in draw.choice([["foundry"], ["foundry", "aurora"]])]
    quotes, ways = [], []
    for item, place in goods:
        for side, chances in (("ask", asks), ("bid", [0, 0, 1, 2]), ("sold", [0, 0, 1])):
            for _ in range(draw.choice(chances)):
                depth = draw.choice([number(30, limit)] * 4 + ([1] if side == "sold" else [0, None]))
                quotes.append({"item": item, "place": place, "side": side, "price": str(number(20, 3000)), "depth": None if depth is None else str(depth),
                               "atMs": str(END - draw.choice([0, 0, 0, HOUR, DAY, DAY + 1, -1]))})
    for n in range(draw.randint(1, 20 if large else 7)):
        gives, *needs = draw.sample(goods, draw.randint(1, min(4, len(goods))))
        others = [spot for spot in goods if spot[0] == gives[0] and spot != gives and spot not in needs]
        units, ship = number(3, size), draw.choice([None, "hauler", "miner"])
        row = lambda good, units: {"item": good[0], "place": good[1], "units": str(units)}
        ways.append({"id": f"way-{tag}-{n}", "gives": row(gives, units), "needs": [row(need, number(3, size)) for need in needs[:3]] + [row(other, units) for other in others if draw.random() < 0.7],
                     "fees": str(draw.choice([0, draw.randint(0, 500)])), "ship": ship, "hoursMs": str(draw.randint(1, 10 * HOUR) if ship else 0),
                     "most": draw.choice([None, None, str(number(40, limit))])})
    return goods, {**WEEK, "quotes": quotes, "ways": ways}


def together(markets):
    return {**WEEK, **{part: [row for _, rules in markets for row in rules[part]] for part in ("quotes", "ways")}}


class Case(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.folder = Path(folder.name)
        cls.journal = cls.book(PLATES / "events.ndjson")

    @classmethod
    def book(cls, events):
        done = subprocess.run([PROGRAM, "book", events, PLATES / "week-4.policy.json"], capture_output=True, text=True, check=True)
        path = cls.folder / f"{Path(events).stem}.journal"
        path.write_text(done.stdout)
        return path

    def value(self, rules, *words, journal=None, fails=False):
        path = self.folder / "policy.json"
        path.write_text(json.dumps(rules))
        done = subprocess.run([PROGRAM, "value", journal or self.journal, path, *words], capture_output=True, text=True)
        self.assertEqual(done.returncode != 0, fails, done.stderr)
        return done.stderr if fails else json.loads(done.stdout)


class Shared(Case):
    def test_the_four_weeks_have_the_prices_and_crafts_worked_out_by_hand(self):
        for week, (prices, craft) in WEEKS.items():
            with self.subTest(week=week):
                page = self.value(json.loads((PLATES / f"week-{week}.policy.json").read_text()), f"hauler={PACE}")
                seen = {f"{row['item']}@{row['place']}": " ".join(credits(row[name]["amount"]) for name in ("gets", "full", "brings")) for row in page["prices"]}
                self.assertEqual({name: seen[name] for name in prices}, prices)
                self.assertEqual([crafted(row) for row in page["crafts"]], [craft])
                self.assertEqual([offered(row) for row in page["openings"]], OPENINGS[0][3] if week == 1 else [])

    def test_the_page_of_formats_shows_what_the_program_prints(self):
        shown = json.loads(re.search(r"## gaiap-value/1\n.*?```json\n(.*?)```", (ROOT / "docs/formats.md").read_text(), re.S)[1])
        page = self.value(WEEK, f"hauler={PACE}")
        page["prices"] = [row for row in page["prices"] if spot(row) == ("plate", "aurora")]
        part = lambda one, other: {key: part(one[key], other[key]) for key in one} if isinstance(one, dict) else [part(*pair) for pair in zip(one, other, strict=True)] if isinstance(one, list) else other
        self.assertEqual(shown, part(shown, page))

    def test_a_chain_is_told_in_plain_steps_that_add_up(self):
        [row] = self.value(WEEK, f"hauler={PACE}", "plate@aurora=100")["prices"]
        chain = lambda name: [(step["source"], step["units"], step["item"], credits(step["amount"]), int(step["hoursMs"]) / HOUR) for step in row[name]["chain"]]
        self.assertEqual(chain("gets"), [("ask", "80", "fuel", "400.00", 0), ("mine-ore", "200", "ore", "0.00", 40), ("make-plate", "100", "plate", "100.00", 0), ("carry-plates", "100", "plate", "0.00", 40)])
        self.assertEqual(chain("full"), [("ask", "40", "fuel", "200.00", 0), ("ask", "200", "ore", "400.00", 0), ("make-plate", "100", "plate", "100.00", 0), ("carry-plates", "100", "plate", "0.00", 40)])


class Worked(Case):
    def test_every_answer_was_worked_out_by_hand(self):
        for name, market, asked, answers in ANSWERS:
            with self.subTest(name):
                units, place = asked.split()
                words = [f"hauler={PACE}"] * ("hauler" in market) + [f"{place if '@' in place else place + '@foundry'}={units}"]
                [row] = self.value(policy(market), *words)["prices"]
                self.assertEqual({key: told(row[key]) for key in answers}, answers)

    def test_every_opening_was_worked_out_by_hand(self):
        for name, changes, usual, openings in OPENINGS:
            with self.subTest(name):
                self.assertEqual([offered(row) for row in self.value(policy(LANTERN, changes), f"hauler={usual}")["openings"]], openings)

    def test_our_own_sales_to_outsiders_are_a_price_and_those_inside_the_group_are_not(self):
        week = json.loads((PLATES / "week-2.policy.json").read_text())
        paid = {"item": "plate", "place": "aurora", "side": "sold", "price": "300", "depth": "200", "atMs": week["period"]["toMs"]}
        friends = [{**party, "kind": "member"} if party["id"] == "vega" else party for party in week["parties"]]
        for rules, answer in ((week, "2420.00 = 200 sold 1920.00 + 100 gets 500.00"), ({**week, "quotes": [*week["quotes"], paid]}, "1800.00 = 300 sold 1800.00"),
                              ({**week, "parties": friends}, "1500.00 = 300 gets 1500.00")):
            self.assertEqual(told(self.value(rules, "plate@aurora=300")["prices"][0]["brings"]), answer)

    def test_crafting_can_lose_and_what_nobody_prices_stays_unknown(self):
        row = lambda market: [crafted(row) for row in self.value(policy(market))["crafts"]]
        market, told = "ask 200 plate 6.00; sold 300 plate 7.00; sold 500 ore 3.00", "100 plate: 200 ore 480.00, fees 100.00, cost 300.00, brings 560.00, adds -20.00, raises 9655, saves 300.00"
        self.assertEqual(row(market), [f"{told}, best 560.00 adds -20.00, at a loss"])
        self.assertEqual(row(market + "; haul: 20 plate > 20 plate@aurora, fee 5.00"), [f"{told}, best 935.00 adds 355.00, at a loss"])
        self.assertEqual(row(market + "; haul: 20 ore > 20 ore@aurora, fee 10.00; bid 200 ore@aurora 5.00"), [f"{told}, best 560.00 adds -440.00, at a loss"])
        self.assertEqual(row("sold 300 plate 7.00"), ["100 plate: 200 ore null, fees 100.00, cost 300.00, brings 560.00, adds null, raises null, saves null, best 560.00 adds null"])

    def test_a_job_with_two_products_shares_its_parts_and_fees_by_cost_and_an_open_one_waits(self):
        start = (PLATES / "events.ndjson").read_text().splitlines()[0]
        spent = {"by": [{"as": "cash", "place": "treasury", "amount": "3000"}], "into": [{"to": "melt-1", "as": "fee"}]}
        goods = lambda **units: [{"item": item, "units": str(count)} for item, count in units.items()]
        begin = lambda coal, **makes: {"as": "job", "goods": goods(coal=coal), "from": {"place": "foundry"}, "makes": goods(**makes), "recipe": "steel-from-coal", "with": "smelter-1"}
        story = [("coal", "buy", {"party": "kestrel"}, {"goods": [{"item": "coal", "units": "35", "amount": "7000"}], "by": [{"as": "cash", "place": "treasury"}]}),
                 ("melt-1-start", "begin", {"lot": "melt-1"}, begin(30, steel=10, slag=20)), ("melt-2-start", "begin", {"lot": "melt-2"}, begin(5, steel=2)),
                 ("fee-typed-wrong", "spend", {"party": "yard"}, {**spent, "by": [{**spent["by"][0], "amount": "9000"}]}), ("fee", "spend", {"party": "yard"}, spent),
                 ("melt-1-done", "yield", {"lot": "melt-1"}, {"used": goods(coal=30), "goods": goods(steel=10, slag=20), "to": {"place": "foundry"}, "final": True}),
                 ("melt-2-part", "yield", {"lot": "melt-2"}, {"used": goods(coal=2), "goods": goods(steel=1), "to": {"place": "foundry"}, "left": "1"})]
        lines = [start]
        for hour, (name, kind, at, data) in enumerate(story, 1):
            when = str(int(WEEK["period"]["fromMs"]) + (4 if name == "fee" else hour) * HOUR)
            lines.append(json.dumps({**json.loads(start), "id": name, "kind": kind, "effectiveMs": when, "observedMs": when, "admittedMs": str(int(when) + (HOUR * (name == "fee"))), "evidence": [f"receipt-{name}"],
                                     "revision": 2 if name == "fee" else 1, "corrects": "fee-typed-wrong" if name == "fee" else None, "at": {"place": "foundry", "purpose": "smelt", "actor": "pilot-5", **at}, "data": data}))
        path = self.folder / "melt.ndjson"
        path.write_text("\n".join(lines) + "\n")
        page = self.value(policy("sold 100 steel 10.00; sold 100 slag 1.00; sold 100 coal 1.50; ask 99 steel 4.00"), journal=self.book(path))
        self.assertEqual([crafted(row) for row in page["crafts"]], [
            "20 slag: 20 coal 24.00, fees 20.00, cost 60.00, brings 16.00, adds -28.00, raises 3636, saves null, best 16.00 adds -28.00, at a loss",
            "10 steel: 10 coal 12.00, fees 10.00, cost 30.00, brings 80.00, adds 58.00, raises 36363, saves 10.00, best 80.00 adds 58.00"])

    def test_what_the_rules_cannot_handle_is_an_error_with_a_name(self):
        for market, words, message in (("ask 9 ore 1.00", ["hauler=fast"], "hauler=fast: a whole number belongs after ="), ("ask 9 ore 1.00", ["hauler"], "Usage: gaiap value"),
                                       ("ask 9 ore 1.00", ["hauler=750"], "hauler: no way of the policy uses this ship"),
                                       ("ask 9 ore 100000000000000.00", [], "ore at foundry: the price is too large"), ("mine: > 1 ore, fee 100000000000000.00", [], "mine: the costs are too large"),
                                       ("ask 100000000 ore 10000000000.00", ["ore@foundry=100000000"], "100000000 ore at foundry: no proof for the price")):
            with self.subTest(message):
                self.assertIn(message, self.value(policy(market), *words, fails=True))


class Twice(Case):
    def draw(self, name, small, large):
        draw = random.Random(name)
        return draw, [invented(draw, tag, tag >= small) for tag in range(small + large)]

    def adds_up(self, row, units):
        sum_of = lambda rows, key: sum(int(step[key]) for step in rows)
        for name in ("gets", "full", "outside", "brings"):
            answer, steps, chain = row[name], row[name]["steps"], row[name].get("chain", [])
            amount = int(answer["amount"] or 0)
            self.assertEqual((sum_of(steps, "units"), sum_of(steps, "amount")), (units - int(answer["short"]), amount))
            self.assertEqual(answer["amount"] is None, not steps)
            for step in steps:
                each = Fraction(int(step["amount"]), int(step["units"]))
                self.assertEqual(int(step["each"]), each.__floor__() if name == "brings" else each.__ceil__())
            if name != "brings":
                self.assertTrue(sum_of(chain, "amount") <= amount if name == "full" else sum_of(chain, "amount") == amount)
        best, here = row["best"], row["brings"]
        self.assertEqual(sum_of(best["sales"], "amount") - sum_of(best["chain"], "amount"), int(best["amount"] or 0))
        self.assertGreaterEqual((int(best["amount"] or 0), -int(best["short"])), (int(here["amount"] or 0), -int(here["short"])))

    def test_random_markets_agree_with_the_second_method(self):
        draw, markets = self.draw("answers", 120, 25)
        asked = [(rules, place, draw.choice([1, draw.randint(1, 50), draw.randint(1, 2000)])) for goods, rules in markets for place in draw.sample(goods, 2)]
        page = self.value(together(markets), f"hauler={PACE}", *[f"{item}@{place}={units}" for _, (item, place), units in asked])
        seen = {name: set() for name in ("gets", "full", "outside", "brings", "best")}
        for (rules, target, units), row in zip(asked, page["prices"], strict=True):
            self.adds_up(row, units)
            for name, (given, cost) in second(rules, target, units).items():
                with self.subTest(name=name, target=target, units=units):
                    self.assertEqual((units - int(row[name]["short"]), int(row[name]["amount"] or 0)), (given, cost))
                seen[name].add("all" if given == units else "some" if given else "none")
            with self.subTest(name="best", target=target, units=units):
                self.assertEqual(int(row["best"]["amount"] or 0), carried(rules, target, units))
            seen["best"].add("here" if row["best"]["amount"] == row["brings"]["amount"] else "with a way" if any(int(use["amount"]) for use in row["best"]["chain"]) else "for nothing")
        self.assertEqual(set(map(len, seen.values())), {3})

    def test_random_openings_take_every_unit_that_brings_more_than_it_takes(self):
        _, markets = self.draw("openings", 60, 10)
        rows = {}
        for row in self.value(together(markets), f"hauler={PACE}")["openings"]:
            rows.setdefault((spot(row), int(row["price"]), int(row["left"])), []).append(row)
        kinds = set()
        for _, rules in markets:
            for target, price, depth in fresh(rules, "bid"):
                leave = {"gives": (target, 1), "needs": [], "costs": Fraction(price), "most": None}
                for pace, word in ((PACE, "above"), (0, "gain")):
                    given = sources(rules, pace)
                    served = (depth - least([*given, leave], target, depth)[2][-1]).__floor__() if depth else 0
                    if served:
                        break
                best = price * served - answer(given, target, served)[1] if served else 0
                row = rows.get((target, price, depth), [None]).pop()
                with self.subTest(target=target, price=price, depth=depth):
                    self.assertLessEqual(abs(best - (int(row[word]) if row else 0)), 1 + len(row["chain"] if row else []))
                    if row:
                        hours = sum(map(int, row["hoursMs"].values()))
                        self.assertEqual(int(row["gain"]), price * int(row["units"]) - int(row["first"]))
                        self.assertEqual((int(row["each"]), row["perHour"] and int(row["perHour"])), (int(row["gain"]) // int(row["units"]), int(row["gain"]) * HOUR // hours if hours else None))
                        self.assertEqual(int(row["above"]), int(row["gain"]) - (Fraction(int(row["hoursMs"].get("hauler", 0)) * PACE, HOUR)).__ceil__())
                kinds.add((word, bool(row)))
        self.assertEqual(kinds, {("above", True), ("gain", True), ("gain", False)})
        self.assertFalse(any(rows.values()))

    def test_an_offer_or_way_that_is_cheaper_deeper_or_new_never_raises_a_price(self):
        draw, markets = self.draw("better", 120, 20)
        asked = [f"{item}@{place}={draw.randint(1, 500)}" for goods, _ in markets for item, place in goods]
        before = self.value(together(markets), f"hauler={PACE}", *asked)["prices"]
        for tag, (goods, rules) in enumerate(markets):
            for kind, row in [("quotes", row) for row in rules["quotes"] if row["side"] == "ask"] + [("ways", row) for row in rules["ways"]]:
                price, depth = ("price", "depth") if kind == "quotes" else ("fees", "most")
                row.update(draw.choice([{}, {price: str(int(row[price]) // 2)}, {depth: row[depth] and str(int(row[depth]) * 2)}]))
            gives, need = draw.sample(goods, 2)
            rules["ways"].append({**way("new: 3 ore > 2 ore, fee 0.05"), "id": f"new-{tag}", "gives": {**good("2 x"), "item": gives[0], "place": gives[1]}, "needs": [{**good("3 x"), "item": need[0], "place": need[1]}]})
        after, fell = self.value(together(markets), f"hauler={PACE}", *asked)["prices"], 0
        for old, new in zip(before, after, strict=True):
            for name in ("gets", "full"):
                (less, was), (now, costs) = ((int(row[name]["short"]), int(row[name]["amount"] or 0)) for row in (old, new))
                self.assertTrue(now < less or now == less and costs <= was, (name, old, new))
                fell += (now, costs) != (less, was)
        self.assertGreater(fell, 200)

    def test_the_same_policy_gives_the_same_bytes_and_the_order_of_its_rows_no_other_amount(self):
        draw, markets = self.draw("order", 60, 5)
        rules = together(markets)
        page = self.value(rules, f"hauler={PACE}")
        self.assertEqual(json.dumps(page), json.dumps(self.value(rules, f"hauler={PACE}")))
        self.assertEqual([spot(row) for row in page["prices"]], sorted(spot(row) for row in page["prices"]))
        mixed = self.value({**rules, **{part: draw.sample(rules[part], len(rules[part])) for part in ("quotes", "ways")}}, f"hauler={PACE}")
        amounts = lambda page: [(spot(row), row[name]["amount"], row[name]["short"]) for row in page["prices"] for name in ("gets", "full", "brings")]
        self.assertEqual(amounts(mixed), amounts(page))


def planted(tool):
    missed = []
    with tempfile.TemporaryDirectory() as home:
        copy = Path(home) / "gaiap"
        shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(".git", "build"))
        subprocess.run(["git", "init", "--quiet", copy], check=True)
        run = lambda *words: subprocess.run(words, cwd=copy, capture_output=True, text=True).returncode == 0
        tests, proofs = (lambda: run(sys.executable, "-B", "tests/value.py", "build/inside/gaiap", "-f")), (lambda *only: run(*tool, "trial", "value", *only))
        if not (run(*tool, "build") and tests() and proofs()):
            sys.exit("The tests and the proofs do not pass as they stand")
        for place, right, wrong, says in [*SLIPS, *MISTAKES]:
            path = copy / "crates/value/src" / f"{place.split('-')[0]}.rt"
            text = path.read_text()
            if text.count(right) != 1:
                sys.exit(f"{place} does not hold {right!r} once")
            path.write_text(text.replace(right, wrong))
            caught = run(*tool, "build") and not (proofs("--only", place) if "-" in place else tests())
            path.write_text(text)
            missed += [] if caught else [says]
            print("caught" if caught else "NOT CAUGHT", f"{place}: {says}", flush=True)
    print(f"{len(SLIPS) + len(MISTAKES)} mistakes planted, {len(missed)} not caught")
    return len(missed)


if __name__ == "__main__":
    if sys.argv[1] == "--planted":
        sys.exit(planted(sys.argv[2:]) > 0)
    PROGRAM = Path(sys.argv.pop(1)).resolve()
    unittest.main()
