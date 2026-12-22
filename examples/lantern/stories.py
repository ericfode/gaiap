"""The ten stories hidden in Lantern, every closing amount worked out by hand from the events, and the guide that shows them."""

import json
import re
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent

FUEL, FILTER, AMMO, WATER, WATER_WITH_FREIGHT = 400, 500, 50, 1000, 1050
MINER, OLD_HAULER, NEW_HAULER, SCOUT, NEW_SCOUT, SMELTER, HALL, DRONE = 1000, 1500, 1500, 500, 300, 3000, 1000, 200
MINED = 20 * FUEL + 2 * MINER
HAULED = MINED + 10 * FUEL + 2 * OLD_HAULER
CARRIED = MINED + 11000
SMELTED, SMELTED_MIXED = HAULED + 10 * FUEL + SMELTER, (CARRIED + HAULED) // 2 + 10 * FUEL + SMELTER
TRIP = 5 * FUEL + OLD_HAULER
LAMPS = SMELTED // 4 + 1000 + TRIP // 2
TEA = 5000 + 12 * FUEL + 2 * SCOUT
LAST_POOL = SMELTED_MIXED // 2 + SMELTED_MIXED

WATER_POOL_AT_BOREALIS = 30 * WATER
GUEST_WATER = 24 * WATER + 100 * WATER_WITH_FREIGHT
PLATES_SOLD = 15500 + (15500 + SMELTED // 2 + TRIP // 2) + (SMELTED_MIXED // 2 + TRIP // 2)
LAST_TRIP = LAST_POOL // 2 + TRIP
SOLD_FROM_THE_ASK = (2 * LAST_TRIP * 20 + 30) // (2 * 30)
RAIDED_SHIP = 150000 - 7 * OLD_HAULER

TREASURY = (500000 - 50000 - 9000 - 7000 - 50000 + 180000 - 36000 - 3600 - 63000 + 30000 + 9000 + 3100 - 76000 - 4500 - 80000 - 11000 + 10000
            - 4000 + 10000 + 12000 - 6000 + 5000 - 6000 - 20000 - 4500 - 12000 - 2500 - 2000 + 19800 + 59400 + 39600 + 19800)
PILOT_4 = 4000 + 19800 + 39600 + 19800 + 23700 + 19800 + 19800 - 138600
PILOT_5 = 16000 + 4 * (8000 - 100 - 5000) + 9000 + 4500 + 6000

CLOSING = {
    "asset:cash place=treasury": TREASURY,
    "asset:cash place=borealis-till": 40000 - 30000 - 400,
    "asset:cash place=wallet:pilot-4": PILOT_4,
    "asset:cash place=wallet:pilot-5": PILOT_5,
    "asset:restricted place=aurora lot=reserve:water": 50000,
    "asset:right lot=licence:borealis party=empire": 9000 - 10 * 300,
    "asset:stock place=aurora item=water": 28 * WATER_WITH_FREIGHT,
    "asset:stock place=aurora item=filter": 2 * FILTER,
    "asset:stock place=aurora item=fuel": (100 + 50 - 4 * 12 - 20 - 10) * FUEL,
    "asset:stock place=borealis item=water": 6 * WATER,
    "asset:stock place=borealis item=plate": LAST_TRIP - SOLD_FROM_THE_ASK,
    "asset:stock place=borealis item=relic": 48000,
    "asset:stock place=foundry item=plate": LAST_POOL // 2,
    "asset:stock place=foundry item=fuel": (60 + 40 - 5 * 10 - 5 * 5) * FUEL,
    "asset:stock place=quarry item=ore": MINED,
    "asset:stock place=quarry item=fuel": (60 + 100 - 5 * 20 - 3 * 10) * FUEL,
    "asset:stock place=quarry item=ammo": 60 * AMMO,
    "asset:writedown place=borealis item=relic": -8000,
    "asset:wip place=foundry lot=hull-1": 3 * SMELTED // 4,
    "asset:wip:fee place=foundry lot=hull-1": 4500,
    "asset:plant place=aurora item=hall lot=aurora-hall": 600000,
    "asset:plant place=aurora item=tank lot=tank-2": SMELTED // 4 + 4000,
    "asset:plant place=aurora item=scout lot=ship:scout-1": 60000,
    "asset:plant place=aurora item=scout lot=ship:scout-2": 30000,
    "asset:plant place=foundry item=smelter lot=smelter-1": 300000,
    "asset:plant place=quarry item=miner lot=ship:miner-1": 120000,
    "asset:plant place=quarry item=hauler lot=ship:hauler-2": 160000 + 20000,
    "asset:plant place=quarry item=drone lot=drone-1": 10000,
    "asset:wear place=aurora item=hall lot=aurora-hall": -10 * HALL,
    "asset:wear place=aurora item=scout lot=ship:scout-1": -(4 * 2 + 2 + 1 + 1) * SCOUT,
    "asset:wear place=aurora item=scout lot=ship:scout-2": -2 * NEW_SCOUT,
    "asset:wear place=foundry item=smelter lot=smelter-1": -5 * SMELTER,
    "asset:wear place=quarry item=miner lot=ship:miner-1": -5 * 2 * MINER,
    "asset:wear place=quarry item=hauler lot=ship:hauler-2": -(2 + 1 + 1) * NEW_HAULER,
    "asset:wear place=quarry item=drone lot=drone-1": -10 * DRONE,
    "liability:borrowed lot=loan-1 party=bank": -(100000 - 20000),
    "liability:interest lot=loan-1 party=bank": -1500,
    "liability:payable lot=hauler-2-bill party=yard": -100000,
    "liability:payable lot=upkeep-bill-2 party=yard": -6000,
    "equity:opening": -1922500,
    "equity:contributed party=pilot-6": -(30000 + 10000 - 2000),
    **{f"equity:distributed party=pilot-{number}": 2000 for number in range(1, 6)},
    "equity:unidentified place=treasury": -3100,
    "revenue:service:water place=aurora purpose=guest-water actor=pilot-1 party=guests": -120 * 1500,
    "revenue:service:water place=aurora purpose=guest-water actor=pilot-1 party=vega": -6000,
    "revenue:service:repair place=aurora purpose=aurora-upkeep actor=pilot-1 party=vega": -4000,
    "revenue:service:berth place=aurora purpose=aurora-upkeep actor=pilot-1 party=vega": -(2000 + 10000),
    "revenue:support place=aurora purpose=aurora-upkeep actor=pilot-1 party=reserve": -5000,
    "revenue:service:mission purpose=errands actor=pilot-5 party=empire": -(9000 + 4500),
    "revenue:service:freight purpose=errands actor=pilot-5 party=vega": -6000,
    "revenue:goods place=borealis item=plate purpose=sell-plates actor=pilot-4 party=vega": -(20000 + 40000 + 24000),
    "revenue:goods place=borealis item=plate lot=ask-1 purpose=sell-plates actor=pilot-4 party=vega": -20000,
    "revenue:goods place=borealis item=lamp purpose=lamps actor=pilot-4 party=vega": -2 * 20000,
    "revenue:goods place=borealis item=tea purpose=night-route actor=pilot-5 party=vega": -4 * 8000,
    "expense:goods place=borealis item=plate purpose=sell-plates actor=pilot-4 party=vega": PLATES_SOLD,
    "expense:goods place=borealis item=plate lot=ask-1 purpose=sell-plates actor=pilot-4 party=vega": SOLD_FROM_THE_ASK,
    "expense:goods place=borealis item=lamp purpose=lamps actor=pilot-4 party=vega": 2 * LAMPS,
    "expense:goods place=borealis item=tea purpose=night-route actor=pilot-5 party=vega": 4 * TEA,
    "expense:fee place=borealis purpose=sell-plates actor=pilot-4 party=vega": 200 + 400 + 300,
    "expense:fee place=borealis lot=ask-1 purpose=sell-plates actor=pilot-4 party=vega": 200,
    "expense:fee place=borealis purpose=lamps actor=pilot-4 party=vega": 2 * 200,
    "expense:fee place=borealis purpose=night-route actor=pilot-5 party=vega": 4 * 100,
    "expense:fee:licence place=borealis lot=licence:borealis purpose=sell-plates actor=pilot-1 party=empire": 10 * 300,
    "expense:fee:toll place=borealis actor=pilot-4 party=empire": 400,
    "expense:supplies place=aurora item=water purpose=guest-water actor=pilot-1": GUEST_WATER,
    "expense:supplies place=aurora item=filter purpose=guest-water actor=pilot-1": 10 * FILTER,
    "expense:supplies place=borealis item=water purpose=borealis-upkeep actor=pilot-1": 24 * WATER,
    "expense:supplies place=quarry item=ammo purpose=quarry-watch actor=pilot-2": 40 * AMMO,
    "expense:aid place=aurora item=water purpose=guest-water actor=pilot-1 party=guests": 4 * WATER_WITH_FREIGHT,
    "expense:upkeep place=aurora purpose=aurora-upkeep actor=pilot-1 party=yard": 2 * 6000,
    "expense:upkeep place=aurora purpose=fleet actor=pilot-5 party=yard": 2500,
    "expense:fuel item=fuel purpose=errands actor=pilot-5": (10 + 5 + 5) * FUEL,
    "expense:fuel place=aurora lot=search-1 purpose=deep-search actor=pilot-6": 10 * FUEL,
    "expense:wear place=aurora lot=search-1 purpose=deep-search actor=pilot-6": 2 * NEW_SCOUT,
    "expense:wear place=aurora lot=ship:scout-1 purpose=errands actor=pilot-5": (2 + 1 + 1) * SCOUT,
    "expense:wear place=aurora lot=aurora-hall purpose=aurora-upkeep actor=pilot-1": 10 * HALL,
    "expense:wear place=quarry lot=drone-1 purpose=quarry-watch actor=pilot-1": 10 * DRONE,
    "expense:premium lot=cover:hauler-1 purpose=fleet actor=pilot-1 party=insurer": 7000,
    "expense:loss:pirates place=quarry item=hauler lot=ship:hauler-1 purpose=sell-plates actor=pilot-4": RAIDED_SHIP,
    "expense:loss:pirates item=plate lot=trip-3 purpose=sell-plates actor=pilot-4": SMELTED // 2,
    "expense:loss:pirates lot=trip-3 purpose=sell-plates actor=pilot-4": TRIP,
    "expense:impairment:price place=borealis item=relic": 8000,
    "expense:interest purpose=office party=bank": 1500,
    "expense:tax purpose=office actor=pilot-1 party=empire": 4500,
    "memo:claimed lot=claim-1 purpose=sell-plates party=insurer": 125000,
    "memo:committed lot=contract-1 purpose=guest-water party=vega": 100 * WATER,
    "memo:counted place=treasury": TREASURY,
    "memo:counted place=borealis-till": 9600,
    "memo:counted place=wallet:pilot-4": 4000,
    "memo:counted place=wallet:pilot-5": PILOT_5,
    "memo:counted place=aurora lot=reserve:water": 50000,
}

HELD = {
    "aurora": {"water": 40 + 50 - 24 - 30 + 36 + 60 - 100 - 4, "filter": 12 - 10, "fuel": 150 - 78},
    "borealis": {"water": 30 - 24, "plate": 20 + 90 - 100, "relic": 40},
    "foundry": {"plate": 200 - 20 - 30 - 10 - 20 - 90, "fuel": 100 - 75},
    "quarry": {"ore": 5 * 200 - 4 * 200, "fuel": 160 - 130, "ammo": 100 - 40},
}

VERDICTS = {
    "aurora": "pays", "guest-water": "pays", "errands": "pays",
    "aurora-tank": "serves", "aurora-upkeep": "serves", "borealis-upkeep": "serves", "fleet": "serves", "office": "serves", "quarry-watch": "serves",
    "mine-ore": "feeds", "make-plates": "feeds", "fuel-stores": "feeds",
    "plates": "costs", "sell-plates": "costs", "night-route": "costs",
    "new-hauler": "unfinished", "deep-search": "unfinished", "lamps": "unknown", "haul-ore": "unknown", "unassigned": "unknown",
}

DAY_THREE = {
    "cash": (508600, 505000), "stock": (253400, 256400), "receivables": (9000, 0), "unidentified": (9000, 0), "supplies": (12000 + 500, 12000 + 600 + 500),
    "result": (18000 + 8000 - 12500 - TEA - 100, 18000 + 8000 - 13100 - TEA - 100),
}


def money(amount):
    return f"{'−' if amount < 0 else ''}{abs(amount) // 100:,}.{abs(amount) % 100:02d}"


def results():
    found = {}
    for cell, amount in CLOSING.items():
        if cell.startswith(("revenue:", "expense:")):
            name = re.search(r"purpose=(\S+)", cell)
            name = name[1] if name else "unassigned"
            found[name] = found.get(name, 0) - amount
    return found


def closing(*heads, side=1):
    return side * sum(amount for cell, amount in CLOSING.items() if cell.split(" ")[0].startswith(heads))


RESULT = results()
NET = sum(RESULT.values())
CRYSTALS_AT_THE_ASK, LAMPS_AT_THE_ASK = 20 * 1500, 20 * 2300
LOSS = RAIDED_SHIP + SMELTED // 2 + TRIP

STORIES = [
    {
        "title": "A route burns more than it brings home",
        "tale": "Pilot-5 carries tea to Borealis by night. It costs 50 and sells for 80, but each trip burns 48 of fuel.",
        "events": ["tea-1-*", "tea-2-*", "tea-3-*", "tea-4-*"],
        "close": f"`night-route` does not pay: 4 × (80 − 50 − 48 − 10 − 1) = {money(RESULT['night-route'])}",
        "flows": f"`costs`. Leak `route-loss` {money(-RESULT['night-route'])}, fuel {money(48 * FUEL)}",
        "leaks": [{"kind": "route-loss", "amount": -RESULT["night-route"], "purpose": "night-route"}],
    },
    {
        "title": "A job never finishes",
        "tale": "Thirty plates wait for an engine that nobody ordered.",
        "events": ["hull-start", "hull-run", "hull-fee"],
        "close": f"Work in progress 180 + 45 = {money(closing('asset:wip'))}, lot `hull-1`, open since 4 December",
        "flows": f"`new-hauler` is `unfinished`, 0 of 1. Leaks `unfinished-job` {money(closing('asset:wip'))} and `over-budget` {money(4500 - 4000)}: 45 spent, 40 allowed",
        "leaks": [{"kind": "unfinished-job", "amount": closing("asset:wip"), "lot": "hull-1"}, {"kind": "over-budget", "amount": 500}],
    },
    {
        "title": "A loss, and a claim that is still open",
        "tale": "Pirates take a hauler with 20 plates. The claim of 1,250.00 was due on 9 December and is not paid.",
        "events": ["trip-3-start", "trip-3-fuel", "trip-3-wear", "raid", "trip-3-lost", "claim", "claim-cut", "cover-end"],
        "close": f"Casualties 1,395 + 120 + 35 = {money(LOSS)}. No recovery. Open claim {money(125000)}, only a note. With it the result would be {money(NET + 125000)}",
        "flows": f"Leaks `loss` {money(RAIDED_SHIP)}, {money(SMELTED // 2)} and {money(TRIP)}, recovered 0, and `old-claim` {money(125000)}. `sell-plates` waits for `claim-1`",
        "leaks": [{"kind": "old-claim", "amount": 125000, "lot": "claim-1"}, {"kind": "loss", "amount": RAIDED_SHIP, "lot": "ship:hauler-1"}, {"kind": "loss", "amount": SMELTED // 2, "lot": "trip-3"}, {"kind": "loss", "amount": TRIP}],
    },
    {
        "title": "Two receipts nobody can explain, and one is explained later",
        "tale": "On day 7 Vega shows that the first was its bill of November. The second stays a riddle.",
        "events": ["mystery-1", "mystery-1-solved", "mystery-2"],
        "close": f"The {money(9000)} are no income: the claim on Vega is gone. {money(3100)} stay on their own line in net assets. With `day-3.policy.json`: claim and unexplained money {money(9000)} each then, both {money(0)} now",
        "flows": f"Leak `unexplained` {money(3100)}. The first one leaves no trace among the leaks",
        "leaks": [{"kind": "unexplained", "amount": 3100}],
    },
    {
        "title": "A move between own stations",
        "tale": "Aurora sends water to Borealis, and Borealis sends money home.",
        "events": ["own-water", "own-money"],
        "close": "No sale, no cost, no change in net assets. 30 water leave Aurora at 10.00 and arrive at 10.00",
        "flows": f"Two arrows between own places: {money(30 * WATER)} of water and {money(30000)} of cash",
        "leaks": [],
    },
    {
        "title": "A late receipt changes day three",
        "tale": "The freight for the water of day 3 turns up on day 6.",
        "events": ["freight-day-3", "guests-3-used", "guests-4-used", "guests-5-used", "count-5-money"],
        "close": f"With `day-3.policy.json`: result {money(DAY_THREE['result'][0])} then and {money(DAY_THREE['result'][1])} now, cash {money(DAY_THREE['cash'][0])} then and {money(DAY_THREE['cash'][1])} now",
        "flows": "Water costs 10.50 instead of 10.00 from that day on. Four entries get a correction, and nothing is erased",
        "leaks": [],
    },
    {
        "title": "An idle pilot",
        "tale": "Pilot-6 joins on day 6 and mostly waits for orders.",
        "events": ["joins-ship", "joins-money", "pilot-6-day-6", "pilot-6-day-7", "pilot-6-day-8", "pilot-6-day-9", "pilot-6-day-10"],
        "close": "Hours of `pilot-6`: 32 of 38 idle",
        "flows": "Leak `idle-time` 32 h",
        "leaks": [{"kind": "idle-time", "amount": 32 * 3_600_000}],
    },
    {
        "title": "Stock that never moves",
        "tale": "Forty relics lie at Borealis. They cost 12.00 each, and the only bid is 10.00.",
        "events": ["start", "relics"],
        "close": f"Stock 480 − 80 = {money(40000)}, impairment {money(8000)}",
        "flows": f"Leaks `still-stock` {money(40000)} and `loss` {money(8000)}, cause `price`",
        "leaks": [{"kind": "still-stock", "amount": 40000, "item": "relic"}, {"kind": "loss", "amount": 8000, "item": "relic"}],
    },
    {
        "title": "Profit that rests on an input without a cost",
        "tale": "Nobody wrote down what the crystals in the lamps cost.",
        "events": ["crystals", "lamps-1-*", "lamps-2-*", "lamps-sold-1", "lamps-sold-2"],
        "close": f"`lamps` pays {money(RESULT['lamps'])}, but not firmly: lamps bought at the ask of 23 would leave 221 − 20 × 23 = {money(RESULT['lamps'] - LAMPS_AT_THE_ASK)}",
        "flows": f"`unknown`. Leak `unpriced-input`: crystals at the ask of 15 would leave 221 − 20 × 15 = {money(RESULT['lamps'] - CRYSTALS_AT_THE_ASK)}",
        "leaks": [{"kind": "unpriced-input", "amount": RESULT["lamps"], "purpose": "lamps"}],
    },
    {
        "title": "A sale that a public record contradicts",
        "tale": "The books say 20 plates at 12.00. The posted fill says 20 at 10.00.",
        "events": ["plates-sold-3"],
        "close": f"Exchange sales {money(176000)}, of which `pilot-4` {money(144000)}. That pilot's wallet was not counted: {money(PILOT_4)} by the books",
        "flows": "Nothing. Only the public files show it: they allow at most 1,720.00",
        "leaks": [],
    },
]

TRAPS = [
    ("`guests-7` stands in the file twice", "It counts once"),
    ("`fuel-quarry-again`, `fuel-quarry-void`", "The same fuel entered twice, then taken back"),
    ("`errand-2`, `errand-2-right`", "Typed 54, corrected to 45"),
    ("`count-5-quarry`", "Nobody could count: unknown, never zero"),
    ("`count-5-money`", "36.00 short on day 5. The late receipt of story 6 explains it, and the books close the gap themselves"),
    ("`water-day-6`", "Freight inside the price: 60 water cost 600 + 30, so 10.50 each"),
    ("`trip-2-land`, `trip-4-land`", "One trip, two goods. The bids seen on landing share the 35.00: 20 × 10 against 10 × 20, so 17.50 each"),
    ("`parcel-1`", "Kestrel carries 200 ore for 110.00. It costs 1.05 each instead of 0.85. The next haul joins the pool before the job ends: (210 + 170) ÷ 400 = 0.95 each, so 80 plates cost 6.50 instead of 6.00"),
    ("`bid-1`, `ask-1`", "Orders that fill in part. The rest comes back"),
    ("`package`", "One price for three services, shared by the posted prices"),
    ("`berth-ahead`, `berth-done`", "Paid on day 3, earned on day 7"),
    ("`crates-1`", "Thirty medicine of Vega on board. They are never stock of Lantern"),
    ("`contract-1`", "A promise to buy 100 water: a commitment of 1,000.00, no debt"),
    ("`reserve:water`", "500.00 set aside. It is counted, so nobody calls it forgotten"),
    ("`share`, `share-paid`", "120.00 for the members. No cost. Pilot-6 had paid in 100.00 less than a week before, so these 20.00 are a loan that goes back, and 100 − 20 = 80 stay paid in"),
    ("`toll`", "4.00 without a purpose. The flows ask what it was for. Pilot-4 paid it and also hauled ore, so they cannot say what came of `haul-ore`"),
]

WORKINGS = [
    ("guest-water", "1,860 − 1,290 − 50 − 42", "124 guests, water, filters, water given away"),
    ("errands", "195 − 80 − 20", "Two missions and a freight, fuel, wear"),
    ("lamps", "400 − 175 − 4", "At most: the crystals have no cost"),
    ("aurora-upkeep", "160 + 50 − 100 − 120", "Berths and repair, support, wear, two bills"),
    ("quarry-watch", "−20 − 20", "Ammunition, wear of the drone"),
    ("deep-search", "−40 − 6", "One trip that found nothing"),
    ("office", "−45 − 15", "Tax, interest"),
    ("fleet", "−70 − 25", "Insurance, a repair"),
    ("night-route", "4 × (80 − 50 − 48 − 10 − 1)", "Tea, fuel, wear, fee"),
    ("borealis-upkeep", "−24 × 10", "Water for the crew"),
    ("sell-plates", "1,040 − 748.33 − 11 − 30 − 1,550", "100 plates, their cost, fees, licence, the raid"),
    ("unassigned", "−4 − 80", "The toll, the relics"),
]

LINES = [
    ("Cash", 560000, closing("asset:cash"), "Four tills"),
    ("Set aside", 0, closing("asset:restricted"), "`reserve:water`"),
    ("Claims", 9000, 0, "Vega's bill of November"),
    ("Stock", 229500, closing("asset:stock", "asset:writedown"), ""),
    ("Work in progress", 0, closing("asset:wip"), "`hull-1`"),
    ("Ships, stations, machines", 1230000, closing("asset:plant", "asset:wear"), "One hauler lost, one bought, one tank built"),
    ("Rights", 0, closing("asset:right"), "Licence with 20 days left"),
    ("Debts", -106000, closing("liability:"), "Loan 800, yard 1,060, interest 15"),
]


def names(events, pattern):
    return [name for name in dict.fromkeys(event["id"] for event in events) if re.fullmatch(pattern.replace("*", ".+"), name)]


def expected():
    held = {f"{place} {item}": str(units) for place, items in HELD.items() for item, units in items.items()}
    leaks = [{"story": number, **{key: str(value) for key, value in leak.items()}} for number, story in enumerate(STORIES, 1) for leak in story["leaks"]]
    leaks.append({"story": None, "kind": "no-purpose", "amount": "400"})
    return {"closing": {f"cr {cell}": str(amount) for cell, amount in CLOSING.items()}, "held": held, "results": {name: str(amount) for name, amount in RESULT.items()},
            "net": str(NET), "verdicts": VERDICTS, "leaks": leaks, "dayThree": {line: {"then": str(then), "now": str(now)} for line, (then, now) in DAY_THREE.items()}}


def table(head, rows, right=()):
    ruler = ["---:" if at in right else "---" for at in range(len(head))]
    return ["| " + " | ".join(str(cell) for cell in row) + " |" for row in (head, ruler, *rows)]


def clock(ms):
    return datetime.fromtimestamp(int(ms) // 1000, timezone.utc).strftime("%Y-%m-%d %H:%M")


def calendar(events):
    begins = {event["at"]["lot"]: event for event in events if event["kind"] == "begin"}
    ends = {event["at"]["lot"]: event for event in events if event["kind"] == "close" or event["data"].get("final")}
    last = "2026-12-11 04:13"
    bar = lambda name, start, end, tag="": f"  {name} :{tag}{start}, {end}"
    rows = lambda *lots: [bar(lot, clock(begins[lot]["effectiveMs"]), clock(ends[lot]["effectiveMs"])) for lot in lots]
    at = {event["id"]: clock(event["effectiveMs"]) for event in events}
    learned = {event["id"]: clock(event["admittedMs"]) for event in events}
    return ["```mermaid", "---", "displayMode: compact", "---", "gantt", "  dateFormat YYYY-MM-DD HH:mm", "  axisFormat %e Dec", "  tickInterval 1day",
            "  section Mine", *rows(*(f"mine-{n}" for n in range(1, 6))),
            "  section Haul ore", *rows("haul-1", "haul-2", "parcel-1", "haul-3"),
            "  section Smelt", *rows(*(f"plates-{n}" for n in range(1, 6))),
            "  section Sell", *rows("trip-1", "trip-2"), bar("trip-3", at["trip-3-start"], at["raid"], "crit, "), *rows("trip-4", "trip-5"),
            "  section Tea (1)", *(bar(f"tea-{n}", at[f"tea-{n}-start"], at[f"tea-{n}-land"], "crit, ") for n in range(1, 5)),
            "  section Hull (2)", bar("waits for an engine", at["hull-start"], last, "crit, "),
            "  section Claim (3)", bar("claim-1", at["claim"], last, "crit, "),
            "  section Riddles (4)", bar("mystery-1", at["mystery-1"], learned["mystery-1-solved"], "active, "), bar("mystery-2", at["mystery-2"], last, "crit, "),
            "  section Receipt (6)", bar("missing freight bill", at["freight-day-3"], learned["freight-day-3"], "active, "),
            "  section Pilot-6 (7)", bar("mostly idle", at["joins-ship"], last, "crit, "),
            "  section Relics (8)", bar("never move", at["start"], last, "crit, "), "```"]


def shown(claim, key):
    amount = claim[key]
    cents = claim["metric"] in ("exchange_credits_earned", "sales", "other_income", "cash") or claim["metric"].startswith("bought")
    return "" if amount is None else money(int(amount)) if cents else f"{int(amount) // 3600} h" if claim["metric"] == "time_played" else f"{int(amount):,}"


CLAIMS = {
    "exchange-sales": "Sold on exchanges by its pilots", "all-sales": "All goods sold", "other-income": "Missions", "ore-mined": "Mined", "items-crafted": "Made by hand",
    "missions": "Missions done", "ships-lost": "Ships lost", "ships-lost-in-battles": "Ships lost in battles", "bought-from-kestrel": "Bought from Kestrel",
    "seconds-online": "Hours online", "members-at-the-end": "Members at the end", "stations-at-the-end": "Stations at the end", "cash-at-the-end": "Cash at the end",
}


def seen():
    for claim in json.loads((HERE / "public/claims.json").read_text())["claims"]:
        low, high = shown(claim, "low"), shown(claim, "high")
        room = low if low == high else f"{low} to {high}" if high else f"{low} or more"
        bold = "**" if claim["verdict"] == "contradicted" else ""
        yield [f"{bold}{cell}{bold}" for cell in (CLAIMS[claim["id"]], shown(claim, "amount"), room, claim["verdict"])]


def guide(events):
    count = len({event["id"] for event in events})
    stories = [(number, f"**{story['title']}.** {story['tale']}", "<br/>".join(f"`{name}`" for name in story["events"]), story["close"], story["flows"]) for number, story in enumerate(STORIES, 1)]
    purposes = [(f"`{name}`" if name != "unassigned" else "None named", f"{working} = {money(RESULT[name])}", what, f"`{VERDICTS[name]}`") for name, working, what in WORKINGS]
    lines = [(name, money(start), money(end), what) for name, start, end, what in LINES]
    lines.append(("**Net assets**", f"**{money(1922500)}**", f"**{money(sum(end for _, _, end, _ in LINES))}**", ""))
    return "\n".join([
        "# Ten days of Lantern", "",
        f"An invented faction, told in {count} events. Ten stories are hidden in them. This page says where they are and what each report has to show. Every amount is in credits and was worked out by hand.", "",
        "```sh",
        "gaiap book examples/lantern/events.ndjson examples/lantern/policy.json > journal.ndjson",
        "gaiap close journal.ndjson examples/lantern/policy.json",
        "gaiap flows journal.ndjson examples/lantern/policy.json",
        "gaiap close journal.ndjson examples/lantern/day-3.policy.json", "```", "",
        "## Who does what", "", "```mermaid", "flowchart LR",
        '  subgraph L["Lantern"]', '    Q["Quarry<br/>mine"] -- "ore" --> F["Foundry<br/>refinery"] -- "plates, lamps" --> B["Borealis<br/>station"]',
        '    A["Aurora<br/>station"] -- "tea, water" --> B', "  end",
        '  V(["Vega"]) -- "water" --> A', '  K(["Kestrel"]) -- "water, tea, fuel" --> A', '  A -- "water service, 15 each" --> G(["Guests"])',
        '  B -- "plates 10, lamps 20, tea 8" --> W(["Vega"])', "```", "",
        "## Ten days", "", *calendar(events), "", "The numbers in brackets are the stories below.", "",
        "## The ten stories", "", *table(("#", "Story", "Events", "`close` shows", "`flows` shows"), stories, (0,)), "",
        "## Where a plate gets its cost", "", "```mermaid", "flowchart LR",
        f'  M["Mine 200 ore<br/>20 fuel × 4 + 2 trips × 10<br/>= {money(MINED)}"] -- "0.50 each" --> H["Haul<br/>100 + 10 fuel × 4 + 2 × 15<br/>= {money(HAULED)}"]',
        f'  H -- "0.85 each" --> S["Smelt 40 plates<br/>170 + 10 fuel × 4 + 30<br/>= {money(SMELTED)}"]',
        f'  S -- "6.00 each" --> T["Ship 20 of them<br/>120 + 5 fuel × 4 + 15<br/>= {money(SMELTED // 2 + TRIP)}"]',
        '  T -- "7.75 each" --> P["Sell for 10.00"]', "```", "",
        "## What came of each purpose", "", *table(("Purpose", "Result", "What the numbers are", "Verdict of `flows`"), purposes, (1,)), "",
        f"Together {money(NET)}. `mine-ore`, `make-plates` and `fuel-stores` pass all their cost on: `feeds`. `haul-ore` does so too, unless the toll of pilot-4 was for it. Those 4.00 did not go on with the ore: `unknown`. `aurora-tank` built its tank: `serves`. `new-hauler` is `unfinished`.", "",
        "## What is there", "", *table(("Line", "1 December", "11 December", "What it is"), lines, (1, 2)), "",
        f"19,225 + 380 brought by pilot-6 − 100 shared out + 31 unexplained − 1,196.33 = {money(1922500 + 38000 - 10000 + 3100 + NET)}.", "",
        "## What an outsider can check", "", "```mermaid", "flowchart LR",
        '  S["plates-sold-3<br/>20 plates go to Vega"] --> B["Books<br/>20 × 12 = 240"] & P["Posted fill<br/>20 × 10 = 200"]',
        '  B --> X["Statement<br/>sold on exchanges 1,760.00"]', '  P --> C["Counters of the pilots<br/>rose by 1,720.00"]', '  X & C --> N{{"contradicted"}}', "```", "",
        *table(("The books say", "Amount", "The public files allow", "Verdict"), seen(), (1, 2)), "",
        "The rules are in [Public data](../../docs/public-data.md). `public/` holds the files, `public/claims.json` the assumptions behind each verdict. This galaxy has nothing to do with the one in `examples/public`, only the names are the same.", "",
        "## Small traps", "", *table(("Where", "What is right"), TRAPS), "",
        "## Change the world", "", "```mermaid", "flowchart LR",
        '  W["world.py<br/>what happened"] & P["plan.py<br/>purposes, prices"] & S["stories.py<br/>amounts by hand"] & O["public/world.json,<br/>claims.json"] --> R{{"python3<br/>world.py"}}',
        '  R --> E["events, policies,<br/>public files, this page"] --> T{{"python3 tests/book.py<br/>PROGRAM Lantern"}}', "```", "",
        "The test compares the program with the amounts in `stories.py`. After a change, work them out again by hand first.", ""])


def files(events):
    return {"expected.json": json.dumps(expected(), indent=1, ensure_ascii=False) + "\n", "README.md": guide(events)}
