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


def purpose(name, title, aim, parent=None, level="standing", goals=(), begins=START, ceiling=None, closes=None):
    first = {"revision": 1, "effectiveMs": str(begins), "admittedMs": str(begins), "status": "active", "officer": "pilot-1", "authority": f"vote-{name}", "ceiling": ceiling and str(ceiling)}
    last = {**first, "revision": 2, "effectiveMs": str(closes), "admittedMs": str(closes), "status": "closed", "authority": f"vote-{name}-end"}
    return {"id": name, "parent": parent, "title": title, "level": level, "aim": aim,
            "goals": [{"metric": metric, "amount": str(amount)} for metric, amount in goals], "revisions": [first, last] if closes else [first]}


PURPOSES = [
    purpose("aurora", "Keep Aurora open", "earn", level="initiative"),
    purpose("guest-water", "Water for guests", "earn", "aurora", goals=[("guests", 120)]),
    purpose("aurora-upkeep", "Hall and berths of Aurora", "support", "aurora", goals=[("open-days", 10)]),
    purpose("aurora-tank", "A second water tank", "build", "aurora", "project", [("tanks", 1)], ceiling=150 * CR),
    purpose("borealis-upkeep", "Keep Borealis open", "support", goals=[("open-days", 10)]),
    purpose("plates", "Plates from our own ore", "earn", level="initiative"),
    purpose("mine-ore", "Mine ore at Quarry", "make", "plates"),
    purpose("haul-ore", "Haul ore to Foundry", "move", "plates"),
    purpose("make-plates", "Smelt plates", "make", "plates"),
    purpose("sell-plates", "Bring plates to Borealis and sell them", "earn", "plates", goals=[("plates-sold", 100)]),
    purpose("lamps", "Lamps with crystal light", "earn", level="order", goals=[("lamps-sold", 20)]),
    purpose("night-route", "Tea to Borealis by night", "earn", closes=moment("9 12:00")),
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
        ("plate", "sale"), ("lamp", "sale"), ("tea", "sale"), ("relic", "sale")]

SEEN = sorted([(moment(f"{day} 20:00"), "") for day in (1, 2, 4, 6, 8, 10)] + [(moment(f"{day} 19:00"), "borealis") for day in (4, 8)])
QUOTES = [
    ("water", "aurora", "ask", 10, 60), ("water", "aurora", "ask", 11, 200), ("fuel", "aurora", "ask", 4, 500), ("tea", "aurora", "ask", 5, 40),
    ("fuel", "quarry", "ask", 4, 200), ("ore", "quarry", "ask", 2, 400), ("plate", "foundry", "bid", 9, 40),
    ("crystal", "borealis", "ask", 15, 30), ("plate", "borealis", "bid", 10, 60), ("plate", "borealis", "ask", 11, 40), ("lamp", "borealis", "bid", 20, 10),
    ("lamp", "borealis", "ask", 23, 30), ("tea", "borealis", "bid", 8, 20), ("relic", "borealis", "bid", 10, 60)]

BASELINE = {
    "purpose": "guest-water", "place": "aurora", "declaredMs": str(START), "cycleMs": str(DAY), "cycles": "1",
    "service": {"metric": "guests", "amount": "12"},
    "needs": [{"item": "water", "units": "12"}, {"item": "filter", "units": "1"}],
    "floors": {"goods": [{"item": "water", "place": "aurora", "units": "24"}, {"item": "filter", "place": "aurora", "units": "2"}],
               "cash": [{"place": "treasury", "amount": str(500 * CR)}]},
    "capacity": [{"what": "tank", "units": "14"}], "otherCash": "0", "duePayments": "0",
    "growth": {"metric": "guests", "amount": "2"}}


def policy(span, known, prior=None):
    dates = lambda ends, cutoff: {"fromMs": str(ends[0]), "toMs": str(ends[1]), "knownByMs": str(cutoff)}
    members = [f"pilot-{number}" for number in range(1, 7)]
    return {
        "format": "gaiap-policy/1", "entity": "lantern", "period": dates(span, known), "prior": prior and dates(span, prior), "pools": "place", "materiality": str(50 * CR),
        "purposes": PURPOSES,
        "places": [{"id": name, "parent": None, "kind": kind} for name, kind in PLACES],
        "parties": [{"id": name, "kind": "member"} for name in members] + [{"id": name, "kind": kind} for name, kind in PARTIES],
        "uses": [{"item": item, "place": None, "designation": what} for item, what in USES],
        "quotes": [{"item": item, "place": place, "side": side, "price": str(price * CR), "depth": str(depth), "atMs": str(time)}
                   for time, station in SEEN for item, place, side, price, depth in QUOTES if station in ("", place)],
        "baseline": BASELINE,
        "public": {"subjects": [{"id": "faction:lantern", "actor": None, "place": None}] + [{"id": f"player:{name}", "actor": name, "place": None} for name in members]}}


def ruled(document):
    shown = lambda value: json.dumps(value, ensure_ascii=False)
    rows = lambda value: "[\n" + ",\n".join(f"  {shown(row)}" for row in value) + "\n ]" if isinstance(value, list) and value else shown(value)
    return "{\n" + ",\n".join(f" {shown(key)}: {rows(value)}" for key, value in document.items()) + "\n}\n"


def files():
    return {"policy.json": ruled(policy((START, END), KNOWN)), "day-3.policy.json": ruled(policy(DAY_THREE, KNOWN, DAY_THREE_KNOWN))}
