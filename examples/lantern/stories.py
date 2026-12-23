"""The ten stories hidden in Lantern, every closing amount worked out by hand from the events, and the guide that shows them."""

import json
import re
from datetime import datetime, timezone

FUEL, FILTER, AMMO, WATER, WATER_WITH_FREIGHT = 400, 500, 50, 1000, 1050
MINED = 20 * FUEL
HAULED, CARRIED = MINED + 10 * FUEL, MINED + 11000
SMELTED, SMELTED_DEAR = HAULED + 10 * FUEL, CARRIED + 10 * FUEL
TRIP = 6 * FUEL
LAMPS = SMELTED // 4 + 1000 + TRIP // 3
TEA = 5000 + 12 * FUEL
LAST_POOL = SMELTED_DEAR // 2 + SMELTED

GUEST_WATER = 24 * WATER + 100 * WATER_WITH_FREIGHT
PLATES_SOLD = (SMELTED // 2 + TRIP) + 2 * ((SMELTED // 2 + TRIP + SMELTED // 2 + 2 * TRIP // 3) // 2) + (SMELTED_DEAR // 2 + 2 * TRIP // 3)
LAST_TRIP = LAST_POOL // 2 + TRIP
SOLD_FROM_THE_ASK = (2 * LAST_TRIP * 20 + 30) // (2 * 30)

TREASURY = (500000 - 9000 - 50000 - 7000 - 60000 + 10000 + 30000 - 36000 - 3600 - 63000 + 180000 + 9000 + 3100 - 76000 - 4500 - 80000 - 11000 + 10000
            - 4000 + 10000 + 12000 - 6000 + 5000 - 6000 - 20000 - 4500 - 12000 - 2500 - 2000 + 19800 + 59400 + 39600 + 19800)
PILOT_4 = 4000 + 19800 + 39600 + 19800 + 23700 + 19800 + 19800 - 138600
PILOT_5 = 16000 + 4 * (8000 - 100 - 5000) + 9000 + 4500 + 6000
SOLD_IN_EIGHT_DAYS = 3 * 8000 + 20000 + 40000 + 24000 + 2 * 20000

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
    "asset:stock place=borealis item=relic": 48000 - 8000,
    "asset:stock place=foundry item=plate": LAST_POOL // 2,
    "asset:stock place=foundry item=fuel": (60 + 40 - 5 * 10 - 5 * 6) * FUEL,
    "asset:stock place=quarry item=ore": MINED // 2,
    "asset:stock place=quarry item=ore lot=offer-ore": MINED // 2,
    "asset:stock place=quarry item=fuel": (60 + 100 - 5 * 20 - 3 * 10) * FUEL,
    "asset:stock place=quarry item=ammo": 60 * AMMO,
    "asset:plant:building place=foundry lot=hull-1": 3 * SMELTED // 4,
    "asset:plant:building:fee place=foundry lot=hull-1": 4500,
    "asset:plant place=aurora item=hall lot=aurora-hall": 600000,
    "asset:plant place=aurora item=tank lot=tank-2": SMELTED // 4 + 4000,
    "asset:plant place=aurora item=scout lot=ship:scout-1": 60000,
    "asset:plant place=aurora item=scanner lot=ship:scout-1": 5000,
    "asset:plant place=aurora item=scout lot=ship:scout-2": 30000,
    "asset:plant place=foundry item=smelter lot=smelter-1": 300000,
    "asset:plant place=quarry item=miner lot=ship:miner-1": 120000,
    "asset:plant place=quarry item=hauler lot=ship:hauler-2": 160000 + 20000,
    "asset:plant place=quarry item=drone lot=drone-1": 10000,
    "liability:borrowed lot=loan-1 party=bank": -(100000 - 20000),
    "liability:interest lot=loan-1 party=bank": -1500,
    "liability:payable lot=hauler-2-bill party=yard": -100000,
    "liability:payable lot=upkeep-bill-2 party=yard": -6000,
    "equity:opening": -1917400,
    "equity:contributed party=pilot-6": -(30000 + 10000),
    **{f"equity:distributed party=pilot-{number}": 2000 for number in range(1, 7)},
    "equity:unidentified:found place=treasury": -3100,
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
    "expense:fee:licence place=borealis lot=licence:borealis purpose=sell-plates actor=pilot-1": 10 * 300,
    "expense:fee:toll place=borealis actor=pilot-4 party=empire": 400,
    "expense:supplies place=aurora item=water purpose=guest-water actor=pilot-1": GUEST_WATER,
    "expense:supplies place=aurora item=filter purpose=guest-water actor=pilot-1": 10 * FILTER,
    "expense:supplies place=borealis item=water purpose=borealis-upkeep actor=pilot-1": 24 * WATER,
    "expense:supplies place=quarry item=ammo purpose=quarry-watch actor=pilot-2": 40 * AMMO,
    "expense:aid place=aurora item=water purpose=guest-water actor=pilot-1 party=guests": 4 * WATER_WITH_FREIGHT,
    "expense:upkeep place=aurora purpose=aurora-upkeep actor=pilot-1 party=yard": 2 * 6000,
    "expense:upkeep place=aurora purpose=fleet actor=pilot-5 party=yard": 2500,
    "expense:fuel item=fuel purpose=errands actor=pilot-5": (10 + 5 + 5) * FUEL,
    "expense:fuel lot=search-1 purpose=deep-search actor=pilot-6": 10 * FUEL,
    "expense:premium lot=cover:hauler-1 purpose=fleet actor=pilot-1": 7000,
    "expense:loss:pirates place=quarry item=hauler lot=ship:hauler-1 purpose=sell-plates actor=pilot-4": 150000,
    "expense:loss:pirates item=plate lot=trip-3 purpose=sell-plates actor=pilot-4": SMELTED // 2,
    "expense:loss:pirates lot=trip-3 purpose=sell-plates actor=pilot-4": TRIP,
    "expense:impairment:price place=borealis item=relic actor=pilot-1": 8000,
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
    "foundry": {"plate": 200 - 20 - 30 - 10 - 20 - 90, "fuel": 100 - 80},
    "quarry": {"ore": 5 * 200 - 4 * 200, "fuel": 160 - 130, "ammo": 100 - 40},
}

DAY_THREE = {
    "cash": (508600, 505000), "stock": (233900, 236900), "receivables": (9000, 0), "unidentified": (9000, 0), "supplies": (12000 + 500, 12000 + 600 + 500),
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


def closing(*heads):
    return sum(amount for cell, amount in CLOSING.items() if cell.split(" ")[0].startswith(heads))


RESULT, HULL, LOSS = results(), closing("asset:plant:building"), 150000 + SMELTED // 2 + TRIP
NET = sum(RESULT.values())

STORIES = [
    ("A route burns more than it brings home", "Pilot-5 carries tea to Borealis by night. It costs 50 and sells for 80. The plan forgot the fuel.", ["tea-1-*", "tea-2-*", "tea-3-*", "tea-4-*"],
     f"`night-route`: 4 × (80 − 50 − 48 − 1) = {money(RESULT['night-route'])}. The plan said 4 × (80 − 50 − 1) = 116.00"),
    ("A ship is never finished", "Thirty plates wait for an engine that nobody ordered.", ["hull-start", "hull-run", "hull-fee"],
     f"120 + 45 = {money(HULL)} in `hull-1`, a building site that is open since 4 December. Allowed were 40.00 in credits"),
    ("A loss, and a claim that is still open", "Pirates take a hauler with 20 plates. The claim of 1,250.00 was due on 9 December and is not paid.",
     ["trip-3-start", "trip-3-fuel", "raid", "trip-3-lost", "claim", "claim-cut", "cover-end"],
     f"1,500 + 80 + 24 = {money(LOSS)} lost, nothing recovered. The claim is a note. With it the result would be {money(NET + 125000)}"),
    ("Two receipts nobody can explain, and one is explained later", "On day 7 Vega shows that the first was its bill of November. The second stays a riddle.",
     ["mystery-1", "mystery-1-void", "mystery-1-solved", "mystery-2"],
     f"The {money(9000)} are no income: the claim on Vega is gone. {money(3100)} stay unexplained. With `day-3.policy.json`: claim and gap {money(9000)} each then, both {money(0)} now"),
    ("A move between own stations", "Aurora sends water to Borealis, and Borealis sends money home.", ["own-water", "own-money"],
     f"No sale, no cost. 30 water leave Aurora at 10.00 and arrive at 10.00: 30 × 10 = {money(30 * WATER)}"),
    ("A late receipt changes day three", "The freight for the water of day 3 turns up on day 6.", ["freight-day-3", "guests-3-used", "guests-4-used", "guests-5-used", "count-5-money"],
     f"Water costs 10.50 instead of 10.00 from that day on. With `day-3.policy.json`: result {money(DAY_THREE['result'][0])} then and {money(DAY_THREE['result'][1])} now"),
    ("An idle pilot", "Pilot-6 joins on day 6 with an own ship and mostly waits for orders.", ["joins-ship", "joins-money", "pilot-6-day-*"], "`ship:scout-2`: 32 of 38 hours idle"),
    ("Stock that never moves", "Forty relics lie at Borealis. Nobody knows their cost, so they opened at an estimate of 12.00 each. The only bid is 10.00.", ["start-relics", "relics"],
     f"480 − 80 = {money(40000)}, written down once"),
    ("Profit that rests on an input without a cost", "Nobody wrote down what the crystals in the lamps cost.", ["crystals", "lamps-1-*", "lamps-2-*", "lamps-sold-1", "lamps-sold-2"],
     f"`lamps` brings {money(RESULT['lamps'])}, but 20 lamps are unpriced. With crystals at the ask of 15 it would be 280 − 20 × 15 = {money(RESULT['lamps'] - 30000)}"),
    ("A sale that a public record contradicts", "The books say 20 plates at 12.00. Vega paid only 10.00 for each.", ["plates-sold-3"],
     f"From day 2 to day 10 the pilots sold for {money(SOLD_IN_EIGHT_DAYS)}. Their public counters rose by {money(SOLD_IN_EIGHT_DAYS - 4000)}. The wallet of pilot-4 was not counted: {money(PILOT_4)} by the books"),
]

TRAPS = [
    ("`guests-7` stands in the file twice", "It counts once"),
    ("`fuel-quarry-again`, `fuel-quarry-void`", "The same fuel entered twice, then taken back"),
    ("`errand-2`, `errand-2-right`", "Typed 54, corrected to 45"),
    ("`count-5-quarry`", "Nobody could count: unknown, never zero"),
    ("`count-5-money`", "36.00 short on day 5. The late receipt of story 6 explains it, and the gap closes by itself"),
    ("`water-day-6`", "Freight inside the price: 60 water cost 600 + 30, so 10.50 each"),
    ("`trip-2-land`, `trip-4-land`", "One trip, two goods. They share the 24.00 by units: 16 for 20 plates, 8 for 10 lamps"),
    ("`parcel-1`, `plates-4`", "Kestrel carries 200 ore for 110.00. It costs 0.95 each instead of 0.60. The smelter sets it aside before the next haul lands, so 40 plates cost 190 + 40 = 230.00 and the next 40 cost 160.00"),
    ("`bid-1`, `ask-1`", "Orders that fill in part. The rest comes back"),
    ("`order-ammo`, `count-10-money`", "No answer came: 20.00 stay aside. The count of day 10 finds the credits, so they come back"),
    ("`offer-ore`", "No answer came, and nobody has counted since: 100 ore are still `unresolved`"),
    ("`scanner`", "A module moves from the shelf into `ship:scout-1` at its cost of 50.00. The first item of a lot is the ship, the others are fitted"),
    ("`package`", "One price for three services, shared by the posted prices"),
    ("`berth-ahead`, `berth-done`", "Paid on day 3, earned on day 7"),
    ("`crates-1`", "Thirty medicine of Vega on board. They are never stock of Lantern"),
    ("`contract-1`", "A promise to buy 100 water: a commitment of 1,000.00, no debt"),
    ("`reserve:water`", "500.00 set aside, and counted"),
    ("`share`, `share-paid`", "120.00 for the members. No cost"),
    ("`toll`", "4.00 without a purpose. Somebody has to say what it was for"),
]

WORKINGS = [
    ("guest-water", "1,860 − 1,290 − 50 − 42", "124 guests, water, filters, water given away"),
    ("lamps", "400 − 116 − 4", "At most: the crystals have no cost"),
    ("errands", "195 − 80", "Two missions and a freight, fuel"),
    ("aurora-upkeep", "160 + 50 − 120", "Berths and repair, support, two bills"),
    ("quarry-watch", "−40 × 0.5", "Ammunition"),
    ("deep-search", "−10 × 4", "One trip that found nothing"),
    ("office", "−45 − 15", "Tax, interest"),
    ("night-route", "4 × (80 − 50 − 48 − 1)", "Tea, fuel, fee"),
    ("fleet", "−70 − 25", "Insurance, a repair"),
    ("borealis-upkeep", "−24 × 10", "Water for the crew"),
    ("sell-plates", "1,040 − 542.67 − 11 − 30 − 1,604", "100 plates, their cost, fees, licence, the raid"),
    ("unassigned", "−4 − 80", "The toll, the relics"),
]

LINES = [
    ("Cash", 551000, closing("asset:cash"), "Four tills"),
    ("Set aside", 0, closing("asset:restricted"), "`reserve:water`"),
    ("Claims", 9000, 0, "Vega's bill of November"),
    ("Stock", 224400, closing("asset:stock"), "With 40.00 of ore that nobody answered for"),
    ("Ships, stations, machines", 1230000, closing("asset:plant"), "One hauler lost, one bought, one tank built, `hull-1` begun"),
    ("Rights", 9000, closing("asset:right"), "A licence for 30 days, 10 are over"),
    ("Debts", -106000, closing("liability:"), "Loan 800, yard 1,060, interest 15"),
]


def names(events, pattern):
    return [name for name in dict.fromkeys(event["id"] for event in events) if re.fullmatch(pattern.replace("*", ".+"), name)]


def expected():
    return {"closing": {f"cr {cell}": str(amount) for cell, amount in CLOSING.items()}, "held": {f"{place} {item}": str(units) for place, items in HELD.items() for item, units in items.items()},
            "results": {name: str(amount) for name, amount in RESULT.items()}, "net": str(NET), "dayThree": {line: {"then": str(then), "now": str(now)} for line, (then, now) in DAY_THREE.items()}}


def table(head, rows, right=()):
    ruler = ["---:" if at in right else "---" for at in range(len(head))]
    return ["| " + " | ".join(str(cell) for cell in row) + " |" for row in (head, ruler, *rows)]


def calendar(events):
    clock = lambda ms: datetime.fromtimestamp(int(ms) // 1000, timezone.utc).strftime("%Y-%m-%d %H:%M")
    begins = {event["at"]["lot"]: clock(event["effectiveMs"]) for event in events if event["kind"] == "begin"}
    ends = {event["at"]["lot"]: clock(event["effectiveMs"]) for event in events if event["kind"] == "close" or event["data"].get("final")}
    at, learned = ({event["id"]: clock(event[key]) for event in events} for key in ("effectiveMs", "admittedMs"))
    bar = lambda name, start, end="2026-12-11 04:13", tag="crit, ": f"  {name} :{tag}{start}, {end}"
    rows = lambda *lots: [bar(lot, begins[lot], ends[lot], "") for lot in lots]
    return ["```mermaid", "---", "displayMode: compact", "---", "gantt", "  dateFormat YYYY-MM-DD HH:mm", "  axisFormat %e Dec", "  tickInterval 1day",
            "  section Mine", *rows(*(f"mine-{n}" for n in range(1, 6))),
            "  section Haul ore", *rows("haul-1", "haul-2", "parcel-1", "haul-3"),
            "  section Smelt", *rows(*(f"plates-{n}" for n in range(1, 6))),
            "  section Sell", *rows("trip-1", "trip-2"), bar("trip-3", at["trip-3-start"], at["raid"]), *rows("trip-4", "trip-5"),
            "  section Tea (1)", *(bar(f"tea-{n}", at[f"tea-{n}-start"], at[f"tea-{n}-land"]) for n in range(1, 5)),
            "  section Hull (2)", bar("waits for an engine", at["hull-start"]),
            "  section Claim (3)", bar("claim-1", at["claim"]),
            "  section Riddles (4)", bar("mystery-1", at["mystery-1"], learned["mystery-1-solved"], "active, "), bar("mystery-2", at["mystery-2"]),
            "  section Receipt (6)", bar("missing freight bill", at["freight-day-3"], learned["freight-day-3"], "active, "),
            "  section Pilot-6 (7)", bar("mostly idle", at["joins-ship"]),
            "  section Relics (8)", bar("never move", at["start-relics"]),
            "  section No answer", bar("order-ammo", at["order-ammo"], at["count-10-money"], "active, "), bar("offer-ore", at["offer-ore"]), "```"]


def guide(events, ways):
    stories = [(number, f"**{title}.** {tale}", "<br/>".join(f"`{name}`" for name in told), shows) for number, (title, tale, told, shows) in enumerate(STORIES, 1)]
    purposes = [(f"`{name}`" if name != "unassigned" else "None named", f"{working} = {money(RESULT[name])}", what) for name, working, what in WORKINGS]
    lines = [(name, money(start), money(end), what) for name, start, end, what in LINES]
    lines.append(("**Net assets**", f"**{money(1917400)}**", f"**{money(sum(end for _, _, end, _ in LINES))}**", ""))
    each = lambda goods: f"{goods[2]} {goods[0]} at {goods[1]}"
    routes = [(f"`{name}`", each(gives), ", ".join(map(each, needs)), fees or "", f"{hours} h of a {ship}" if ship else "") for name, gives, needs, fees, ship, hours in ways]
    return "\n".join([
        "# Ten days of Lantern", "",
        f"An invented faction, told in {len({event['id'] for event in events})} events. Ten stories are hidden in them. Every amount is in credits and was worked out by hand.", "",
        "```sh", "gaiap book examples/lantern/events.ndjson examples/lantern/policy.json > journal.ndjson", "gaiap report journal.ndjson examples/lantern/policy.json --brief",
        "gaiap close journal.ndjson examples/lantern/day-3.policy.json", "```", "",
        "## Who does what", "", "```mermaid", "flowchart LR",
        '  subgraph L["Lantern"]', '    Q["Quarry<br/>ship:miner-1"] -- "ore, ship:hauler-1" --> F["Foundry<br/>smelter-1"] -- "plates, lamps<br/>ship:hauler-1, then -2" --> B["Borealis"]',
        '    A["Aurora"] -- "tea, ship:scout-1" --> B', "  end",
        '  V(["Vega"]) -- "water" --> A', '  K(["Kestrel"]) -- "water, tea, fuel" --> A', '  A -- "water service, 15 each" --> G(["Guests"])',
        '  B -- "plates 10, lamps 20, tea 8" --> W(["Vega"])', "```", "",
        "Hours belong to a ship. Pilots 1 and 3 work without one.", "",
        "## Ten days", "", *calendar(events), "", "The numbers in brackets are the stories below.", "",
        "## The ten stories", "", *table(("#", "Story", "Events", "In the books"), stories, (0,)), "",
        "## Where a plate gets its cost", "", "```mermaid", "flowchart LR",
        f'  M["Mine 200 ore<br/>20 fuel × 4<br/>= {money(MINED)}"] -- "0.40 each" --> H["Haul<br/>80 + 10 fuel × 4<br/>= {money(HAULED)}"]',
        f'  H -- "0.60 each" --> S["Smelt 40 plates<br/>120 + 10 fuel × 4<br/>= {money(SMELTED)}"]',
        f'  S -- "4.00 each" --> T["Ship 20 of them<br/>80 + 6 fuel × 4<br/>= {money(SMELTED // 2 + TRIP)}"]',
        '  T -- "5.20 each" --> P["Sell for 10.00"]', "```", "", "Ships and machines keep their cost, so none of it is in a plate.", "",
        "## What came of each purpose", "", *table(("Purpose", "Result", "What the numbers are"), purposes, (1,)), "",
        f"Together {money(NET)}. The other purposes pass all their cost on to goods, a tank or a hull.", "",
        "## What is there", "", *table(("Line", "1 December", "11 December", "What it is"), lines, (1, 2)), "",
        f"19,174 + 400 brought by pilot-6 − 120 shared out + 31 unexplained − 799.67 = {money(1917400 + 40000 - 12000 + 3100 + NET)}.", "",
        "## How Lantern can get its goods", "", "The `ways` of the policy, one run each. The policy also has plans for four purposes and what outsiders paid (`sold`).", "",
        *table(("Way", "Gives", "Needs", "Fee", "Takes"), routes, (3,)), "",
        "## What an outsider can check", "", "```mermaid", "flowchart LR",
        '  S["plates-sold-3<br/>20 plates go to Vega"] --> B["Books<br/>20 × 12 = 240"] & P["What Vega paid<br/>20 × 10 = 200"]',
        f'  B --> X["Sales of the pilots<br/>{money(SOLD_IN_EIGHT_DAYS)}"]', f'  P --> C["Their public counters<br/>rose by {money(SOLD_IN_EIGHT_DAYS - 4000)}"]',
        '  X & C --> N{{"40.00 too much<br/>in the books"}}', "```", "",
        "`gaiap verify` finds it. [Public data](../../docs/public-data.md) shows how, with the public files of these days.", "",
        "## Small traps", "", *table(("Where", "What is right"), TRAPS), "",
        "## Change the world", "", "```mermaid", "flowchart LR",
        '  W["world.py<br/>what happened"] & P["plan.py<br/>purposes, prices, ways"] & S["stories.py<br/>amounts by hand"] --> R{{"python3<br/>world.py"}}',
        '  R --> E["events, policies,<br/>this page"] --> T{{"toolchain/tc check<br/>--only book"}}', "```", "",
        "The test compares the program with the amounts in `stories.py`. After a change, work them out again by hand first.", ""])


def files(events, ways):
    return {"expected.json": json.dumps(expected(), indent=1, ensure_ascii=False) + "\n", "README.md": guide(events, ways)}
