"""What Lantern decided before the ten days: its purposes, places, parties, prices seen and the service it promises to keep up."""

import json
from datetime import datetime, timedelta, timezone

CR, HOUR, DAY = 100, 3_600_000, 86_400_000
EVE = datetime(2026, 11, 30, tzinfo=timezone.utc)


def moment(text):
    day, clock = text.split()
    hour, minute = clock.split(":")
    return int((EVE + timedelta(days=int(day), hours=int(hour), minutes=int(minute))).timestamp()) * 1000


START, END, KNOWN = moment("1 04:13"), moment("11 04:13"), moment("11 12:00")
DAY_THREE, DAY_THREE_KNOWN = (moment("3 04:13"), moment("4 04:13")), moment("4 05:00")


def purpose(name, title, aim, parent=None, level="standing", goals=(), plan=(), begins=START, ceiling=None, closes=None):
    first = {"revision": 1, "effectiveMs": str(begins), "admittedMs": str(begins), "status": "active", "officer": "pilot-1", "authority": f"vote-{name}", "ceiling": ceiling and str(ceiling)}
    last = {**first, "revision": 2, "effectiveMs": str(closes), "admittedMs": str(closes), "status": "closed", "authority": f"vote-{name}-end"}
    return {"id": name, "parent": parent, "title": title, "level": level, "aim": aim,
            "goals": [{"metric": metric, "amount": str(amount)} for metric, amount in goals], "plan": [{"measure": measure, "amount": str(amount)} for measure, amount in plan],
            "revisions": [first, last] if closes else [first]}


PURPOSES = [
    purpose("aurora", "Keep Aurora open", "earn", level="initiative"),
    purpose("guest-water", "Water for guests", "earn", "aurora", goals=[("guests", 120)], plan=[("metric:guests", 120), ("received", 1800 * CR), ("result", 500 * CR)]),
    purpose("aurora-upkeep", "Hall and berths of Aurora", "support", "aurora", goals=[("open-days", 10)]),
    purpose("aurora-tank", "A second water tank", "build", "aurora", "project", [("tanks", 1)], ceiling=150 * CR),
    purpose("borealis-upkeep", "Keep Borealis open", "support", goals=[("open-days", 10)]),
    purpose("plates", "Plates from our own ore", "earn", level="initiative"),
    purpose("mine-ore", "Mine ore at Quarry", "make", "plates", plan=[("units:ore", 1000), ("hours", 40)]),
    purpose("haul-ore", "Haul ore to Foundry", "move", "plates"),
    purpose("make-plates", "Smelt plates", "make", "plates"),
    purpose("sell-plates", "Bring plates to Borealis and sell them", "earn", "plates", goals=[("plates-sold", 100)],
            plan=[("units:plate", 100), ("received", 1000 * CR), ("result", 440 * CR)]),
    purpose("lamps", "Lamps with crystal light", "earn", level="order", goals=[("lamps-sold", 20)]),
    purpose("night-route", "Tea to Borealis by night", "earn", plan=[("units:tea", 40), ("received", 320 * CR), ("result", 116 * CR)], closes=moment("9 12:00")),
    purpose("errands", "Missions and freight for others", "earn"),
    purpose("quarry-watch", "Guard Quarry", "defend", goals=[("days-watched", 10)]),
    purpose("fuel-stores", "Keep the fuel stores full", "support"),
    purpose("fleet", "Keep four ships ready", "support", goals=[("ships-ready", 4)]),
    purpose("new-hauler", "Build a hauler ourselves", "build", level="project", goals=[("ships", 1)], begins=moment("4 08:00"), ceiling=40 * CR),
    purpose("deep-search", "Search the deep field for ore", "explore", level="project", goals=[("sites", 1)], begins=moment("6 12:00"), ceiling=300 * CR),
    purpose("office", "Money, tax and reports", "support", goals=[("reports", 2)]),
]

PLACES = [("aurora", "station"), ("borealis", "station"), ("foundry", "refinery"), ("quarry", "mine"),
          ("treasury", "account"), ("borealis-till", "account"), ("wallet:pilot-4", "account"), ("wallet:pilot-5", "account")]
PARTIES = [("vega", "independent"), ("kestrel", "independent"), ("guests", "independent"), ("bank", "independent"),
           ("yard", "autonomous"), ("insurer", "autonomous"), ("reserve", "autonomous"), ("empire", "authority")]
USES = [("water", "supply"), ("filter", "supply"), ("fuel", "supply"), ("ammo", "supply"), ("ore", "supply"), ("crystal", "supply"),
        ("scanner", "supply"), ("plate", "sale"), ("lamp", "sale"), ("tea", "sale"), ("relic", "sale")]

SEEN = sorted([(moment(f"{day} 20:00"), "") for day in (1, 2, 4, 6, 8, 10)] + [(moment(f"{day} 19:00"), "borealis") for day in (4, 8)])
QUOTES = [
    ("water", "aurora", "ask", 10, 60), ("water", "aurora", "ask", 11, 200), ("fuel", "aurora", "ask", 4, 500), ("tea", "aurora", "ask", 5, 40),
    ("fuel", "quarry", "ask", 4, 200), ("ore", "quarry", "ask", 2, 400), ("plate", "foundry", "bid", 9, 40),
    ("crystal", "borealis", "ask", 15, 30), ("plate", "borealis", "bid", 10, 60), ("plate", "borealis", "ask", 11, 40), ("lamp", "borealis", "bid", 20, 10),
    ("lamp", "borealis", "ask", 23, 30), ("tea", "borealis", "bid", 8, 20), ("relic", "borealis", "bid", 10, 60)]

SOLD = [("3 20:00", "plate", 10, 20), ("3 20:00", "tea", 8, 20), ("10 20:00", "plate", 10, 80), ("10 20:00", "tea", 8, 20), ("10 20:00", "lamp", 20, 20)]
WAYS = [
    ("mine-ore", ("ore", "quarry", 200), [("fuel", "quarry", 20)], 0, "miner", 7),
    ("haul-ore", ("ore", "foundry", 200), [("ore", "quarry", 200), ("fuel", "quarry", 10)], 0, "hauler", 6),
    ("smelt-plates", ("plate", "foundry", 40), [("ore", "foundry", 200), ("fuel", "foundry", 10)], 0, None, 0),
    ("make-lamps", ("lamp", "foundry", 10), [("plate", "foundry", 10), ("crystal", "foundry", 10)], 10, None, 0),
    ("carry-plates", ("plate", "borealis", 30), [("plate", "foundry", 30), ("fuel", "foundry", 6)], 0, "hauler", 5),
    ("carry-lamps", ("lamp", "borealis", 30), [("lamp", "foundry", 30), ("fuel", "foundry", 6)], 0, "hauler", 5),
    ("carry-tea", ("tea", "borealis", 10), [("tea", "aurora", 10), ("fuel", "aurora", 12)], 0, "scout", 6)]
KEEP = [("water", "aurora", 24), ("filter", "aurora", 2)]


def policy(span, known, prior=None):
    dates = lambda ends, cutoff: {"fromMs": str(ends[0]), "toMs": str(ends[1]), "knownByMs": str(cutoff)}
    members = [f"pilot-{number}" for number in range(1, 7)]
    spot = lambda item, place, units: {"item": item, "place": place, "units": str(units)}
    seen = [(time, item, place, side, price, depth) for time, station in SEEN for item, place, side, price, depth in QUOTES if station in ("", place)]
    seen += [(moment(when), item, "borealis", "sold", price, depth) for when, item, price, depth in SOLD]
    return {
        "format": "gaiap-policy/1", "entity": "lantern", "period": dates(span, known), "prior": prior and dates(span, prior), "pools": "place", "materiality": str(50 * CR),
        "purposes": PURPOSES,
        "places": [{"id": name, "parent": None, "kind": kind} for name, kind in PLACES],
        "parties": [{"id": name, "kind": "member"} for name in members] + [{"id": name, "kind": kind} for name, kind in PARTIES],
        "uses": [{"item": item, "place": None, "designation": what} for item, what in USES],
        "quotes": [{"item": item, "place": place, "side": side, "price": str(price * CR), "depth": str(depth), "atMs": str(time)} for time, item, place, side, price, depth in seen],
        "ways": [{"id": name, "gives": spot(*gives), "needs": [spot(*need) for need in needs], "fees": str(fees * CR), "ship": ship, "hoursMs": str(hours * HOUR), "most": None}
                 for name, gives, needs, fees, ship, hours in WAYS],
        "keep": [spot(*row) for row in KEEP], "reserve": str(500 * CR), "turnMs": str(2 * DAY), "target": {"title": "A second smelter", "price": str(3000 * CR)},
        "public": {"subjects": [{"id": "faction:lantern", "actor": None, "place": None}] + [{"id": f"player:{name}", "actor": name, "place": None} for name in members]}}


def ruled(document):
    shown = lambda value: json.dumps(value, ensure_ascii=False)
    rows = lambda value: "[\n" + ",\n".join(f"  {shown(row)}" for row in value) + "\n ]" if isinstance(value, list) and value else shown(value)
    return "{\n" + ",\n".join(f" {shown(key)}: {rows(value)}" for key, value in document.items()) + "\n}\n"


def files():
    return {"policy.json": ruled(policy((START, END), KNOWN)), "day-3.policy.json": ruled(policy(DAY_THREE, KNOWN, DAY_THREE_KNOWN))}
