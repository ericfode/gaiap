"""Write ten days of the invented faction Lantern: what happened, its policy, what the public saw and where the stories are."""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "book"))

from say import asset, cash, good, into, life, line, till

CR, HOUR, DAY = 100, 3_600_000, 86_400_000
AURORA, BOREALIS, FOUNDRY, QUARRY, TREASURY = ({"place": name} for name in ("aurora", "borealis", "foundry", "quarry", "treasury"))
GUESTS = {1: 12, 2: 12, 3: 12, 4: 14, 5: 10, 6: 12, 7: 12, 8: 12, 9: 10, 10: 14}


def moment(text):
    day, clock = text.split()
    hour, minute = clock.split(":")
    return int(datetime(2026, 12, int(day), int(hour), int(minute), tzinfo=timezone.utc).timestamp()) * 1000


START, END, KNOWN = moment("1 04:13"), moment("11 04:13"), moment("11 12:00")


def words(text):
    return dict(word.split("=", 1) for word in text.split())


class Lantern:
    def __init__(self):
        self.events, self.public, self.changes = [], [], []

    def tell(self, name, when, kind, data, at="", real=None, known=None, corrects=None, evidence=True):
        happened, heard = moment(when), moment(known or when)
        older = next((event for event in self.events if event["id"] == corrects), {"revision": 0})
        self.events.append({
            "format": "gaiap-event/1", "entity": "lantern", "source": "books", "epoch": "s1", "id": name, "kind": kind,
            "effectiveMs": str(happened), "observedMs": str(heard), "admittedMs": str(heard), "revision": older["revision"] + 1, "corrects": corrects,
            "evidence": [f"receipt-{name}"] if evidence else [], "at": words(at), "data": data})
        self.changes += [(happened, spot, amount) for spot, amount in (real or {}).items()]

    def there(self, spot, when):
        return sum(amount for happened, name, amount in self.changes if name == spot and happened <= moment(when))

    def see(self, when, kind, **what):
        self.public.append({"at": datetime.fromtimestamp(moment(when) // 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "kind": kind, **what})

    def fill(self, when, seller, buyer, item, units, price, place, waiting, faction=False):
        self.see(when, "fill", seller=seller, buyer=buyer, item=item, quantity=units, price=price, place=place, waiting=waiting, **({"for": "faction"} if faction else {}))

    def fuel(self, lot, when, units, place, at):
        self.tell(f"{lot}-fuel", when, "use", {"goods": [good("fuel", units)], "from": {"place": place}, "into": [into(lot, "fuel")]}, at, {f"{place} fuel": -units})

    def wear(self, lot, when, ship, trips, at):
        self.tell(f"{lot}-wear", when, "wear", {"units": str(trips), "into": [into(lot, "wear")]}, f"{at} lot={ship}")

    def mine(self, number, day):
        lot, at = f"mine-{number}", "place=quarry purpose=mine-ore actor=pilot-2"
        self.tell(f"{lot}-start", f"{day} 06:00", "begin", {"as": "run"}, f"{at} lot={lot}")
        self.fuel(lot, f"{day} 06:00", 20, "quarry", at)
        self.wear(lot, f"{day} 06:00", "ship:miner-1", 2, at)
        self.tell(f"{lot}-land", f"{day} 13:00", "yield", {"goods": [good("ore", 200)], "to": QUARRY, "final": True}, f"{at} lot={lot}", {"quarry ore": 200})
        self.see(f"{day} 13:00", "mine", by="pilot-2", item="ore", units=200, place="quarry")

    def haul(self, number, day, ship):
        lot, at = f"haul-{number}", "purpose=haul-ore actor=pilot-4"
        self.tell(f"{lot}-start", f"{day} 06:00", "begin", {"as": "run", "goods": [good("ore", 200)], "from": QUARRY}, f"{at} lot={lot}", {"quarry ore": -200})
        self.fuel(lot, f"{day} 06:00", 10, "quarry", at)
        self.wear(lot, f"{day} 06:00", ship, 2, at)
        self.tell(f"{lot}-land", f"{day} 12:00", "yield", {"how": "landed", "goods": [good("ore", 200)], "to": FOUNDRY, "final": True}, f"{at} lot={lot}", {"foundry ore": 200})

    def smelt(self, number, day):
        lot, at = f"plates-{number}", "place=foundry purpose=make-plates actor=pilot-3"
        self.tell(f"{lot}-start", f"{day} 08:00", "begin", {"as": "job", "goods": [good("ore", 200), good("fuel", 10)], "from": FOUNDRY}, f"{at} lot={lot}",
                  {"foundry ore": -200, "foundry fuel": -10})
        self.wear(lot, f"{day} 08:00", "smelter-1", 1, at)
        self.tell(f"{lot}-done", f"{day} 16:00", "yield", {"used": [good("ore", 200), good("fuel", 10)], "goods": [good("plate", 40)], "to": FOUNDRY, "final": True},
                  f"{at} lot={lot}", {"foundry plate": 40})
        self.see(f"{day} 16:00", "craft", by="pilot-3", item="plate", units=40, place="foundry")

    def lamps(self, number, day):
        lot, at = f"lamps-{number}", "place=foundry purpose=lamps actor=pilot-3"
        self.tell(f"{lot}-start", f"{day} 08:00", "begin", {"as": "job", "goods": [good("plate", 10), good("crystal", 10)], "from": FOUNDRY}, f"{at} lot={lot}",
                  {"foundry plate": -10, "foundry crystal": -10})
        self.tell(f"{lot}-glass", f"{day} 08:00", "spend", {"by": [cash(10 * CR)], "into": [into(lot, "supplies")]}, f"{at} party=kestrel", {"treasury": -10 * CR})
        self.tell(f"{lot}-done", f"{day} 14:00", "yield", {"used": [good("plate", 10), good("crystal", 10)], "goods": [good("lamp", 10)], "to": FOUNDRY, "final": True},
                  f"{at} lot={lot}", {"foundry lamp": 10})
        self.see(f"{day} 14:00", "craft", by="pilot-3", item="lamp", units=10, place="foundry")

    def tea(self, number, day):
        lot, at, purse = f"tea-{number}", "purpose=night-route actor=pilot-5", "wallet:pilot-5"
        self.tell(f"{lot}-buy", f"{day} 06:30", "buy", {"goods": [good("tea", 10, 50 * CR)], "by": [cash(place=purse)]}, f"{at} place=aurora party=kestrel",
                  {purse: -50 * CR, "aurora tea": 10})
        self.fill(f"{day} 06:30", "kestrel", "pilot-5", "tea", 10, 5, "aurora", "sell")
        self.tell(f"{lot}-start", f"{day} 07:00", "begin", {"as": "run", "goods": [good("tea", 10)], "from": AURORA}, f"{at} lot={lot}", {"aurora tea": -10})
        self.fuel(lot, f"{day} 07:00", 12, "aurora", at)
        self.wear(lot, f"{day} 07:00", "ship:scout-1", 2, at)
        self.tell(f"{lot}-land", f"{day} 13:00", "yield", {"how": "landed", "goods": [good("tea", 10)], "to": BOREALIS, "final": True}, f"{at} lot={lot}", {"borealis tea": 10})
        self.tell(f"{lot}-sell", f"{day} 14:00", "sell", {"goods": [good("tea", 10, 80 * CR)], "charges": [line("fee", 1 * CR)], "by": [cash(place=purse)]},
                  f"{at} place=borealis party=vega", {purse: 79 * CR, "borealis tea": -10})
        self.fill(f"{day} 14:00", "pilot-5", "vega", "tea", 10, 8, "borealis", "buy")

    def serve(self, day, count):
        at = "place=aurora purpose=guest-water actor=pilot-1"
        self.tell(f"guests-{day}", f"{day} 12:00", "earn", {"services": [line("water", count * 15 * CR)], "by": [cash()]}, f"{at} party=guests", {"treasury": count * 15 * CR})
        self.tell(f"guests-{day}-used", f"{day} 12:00", "use", {"goods": [good("water", count), good("filter", 1)], "from": AURORA, "into": [line("supplies")]}, at,
                  {"aurora water": -count, "aurora filter": -1})
        self.tell(f"guests-{day}-seen", f"{day} 12:00", "achieve", {"results": [{"metric": "guests", "amount": str(count)}]}, at)

    def ship(self, number, depart, arrive, craft, plates, lamps=0):
        lot, at = f"trip-{number}", "purpose=sell-plates actor=pilot-4"
        load = [("plate", plates, 10)] + ([("lamp", lamps, 20)] if lamps else [])
        self.tell(f"{lot}-start", depart, "begin", {"as": "run", "goods": [good(item, units) for item, units, _ in load], "from": FOUNDRY}, f"{at} lot={lot}",
                  {f"foundry {item}": -units for item, units, _ in load})
        self.fuel(lot, depart, 5, "foundry", at)
        self.wear(lot, depart, craft, 1, at)
        if arrive:
            landed = [good(item, units, weight=str(units * price)) for item, units, price in load] if lamps else [good("plate", plates)]
            self.tell(f"{lot}-land", arrive, "yield", {"how": "landed", "goods": landed, "to": BOREALIS, "final": True}, f"{at} lot={lot}",
                      {f"borealis {item}": units for item, units, _ in load})

    def sell(self, name, when, item, units, price, fee, purpose, posted=None):
        at, purse, paid = f"place=borealis purpose={purpose} actor=pilot-4 party=vega", "wallet:pilot-4", posted or (price, fee)
        self.tell(name, when, "sell", {"goods": [good(item, units, units * price * CR)], "charges": [line("fee", fee * CR)], "by": [cash(place=purse)]}, at,
                  {purse: (units * paid[0] - paid[1]) * CR, f"borealis {item}": -units})
        self.fill(when, "pilot-4", "vega", item, units, paid[0], "borealis", "buy")

    def hand_over(self, number, when, amount):
        self.tell(f"till-{number}", when, "move", {"cash": [till(amount, "wallet:pilot-4")], "to": TREASURY}, "actor=pilot-4", {"wallet:pilot-4": -amount, "treasury": amount})

    def shift(self, pilot, day, *hours):
        time = [{"as": activity, "amount": str(count * HOUR), **({"purpose": purpose} if purpose else {})} for activity, count, purpose in hours]
        online = sum(count for _, count, _ in hours)
        spent = [{"unit": "tokens", "amount": str(online * 1200)}, {"unit": "micro_usd", "amount": str(online * 3600)}]
        self.tell(f"{pilot}-day-{day}", f"{day} 23:00", "work", {"time": time, "spent": spent}, f"actor={pilot}")
        jumps = 4 * sum(count for activity, count, _ in hours if activity == "travel")
        self.see(f"{day} 23:00", "fly", by=pilot, jumps=jumps, distance=jumps * 500, seconds=online * 3600, docks=1 + jumps // 8, systems=0)

    def count(self, name, when, places, tills, unknown=()):
        seen = lambda place, spot: None if place in unknown else self.there(spot, when)
        for place, items in places.items():
            self.tell(f"{name}-{place}", when, "count", {"goods": [good(item, seen(place, f"{place} {item}")) for item in items]}, f"place={place} actor=pilot-1")
        aside = {"lot": "reserve:water", "place": "aurora", "amount": str(500 * CR)}
        self.tell(f"{name}-money", when, "count", {"cash": [till(seen(place, place), place) for place in tills] + [aside]}, "actor=pilot-1")


def opening(world):
    world.tell("start", "1 04:13", "open", {
        "balances": [cash(5000 * CR), cash(400 * CR, "borealis-till"), cash(40 * CR, "wallet:pilot-4"), cash(160 * CR, "wallet:pilot-5"),
                     line("receivable", 90 * CR, lot="bill-november", party="vega", dueMs=str(moment("3 12:00"))),
                     line("payable", 60 * CR, lot="freight-november", party="kestrel", dueMs=str(moment("2 12:00"))),
                     line("borrowed", 1000 * CR, lot="loan-1", party="bank", dueMs=str(moment("31 12:00")))],
        "goods": [good("water", 40, 400 * CR, **AURORA), good("filter", 12, 60 * CR, **AURORA), good("fuel", 100, 400 * CR, **AURORA),
                  good("plate", 20, 155 * CR, **BOREALIS), good("relic", 40, 480 * CR, **BOREALIS),
                  good("ore", 200, 170 * CR, **FOUNDRY), good("fuel", 60, 240 * CR, **FOUNDRY),
                  good("fuel", 60, 240 * CR, **QUARRY), good("ammo", 100, 50 * CR, **QUARRY), good("drone", 1, 100 * CR, **QUARRY)],
        "plant": [asset("aurora-hall", 6000 * CR, item="hall", life=life("days", 600), **AURORA),
                  asset("smelter-1", 3000 * CR, item="smelter", life=life("batches", 100), **FOUNDRY),
                  asset("ship:miner-1", 1200 * CR, item="miner", life=life("trips", 120), **QUARRY),
                  asset("ship:hauler-1", 1500 * CR, item="hauler", life=life("trips", 100), **QUARRY),
                  asset("ship:scout-1", 600 * CR, item="scout", life=life("trips", 120), **AURORA)]},
        real={"treasury": 5000 * CR, "borealis-till": 400 * CR, "wallet:pilot-4": 40 * CR, "wallet:pilot-5": 160 * CR,
              "aurora water": 40, "aurora filter": 12, "aurora fuel": 100, "borealis plate": 20, "borealis relic": 40, "foundry ore": 200, "foundry fuel": 60,
              "quarry fuel": 60, "quarry ammo": 100, "quarry drone": 1})
    world.tell("reserve", "1 05:00", "begin", {"as": "reserve", "cash": [till(500 * CR)]}, "lot=reserve:water place=aurora purpose=guest-water actor=pilot-1", {"treasury": -500 * CR})
    world.tell("licence", "1 05:05", "begin", {"as": "right", "cash": [till(90 * CR)], "life": life("days", 30)},
               "lot=licence:borealis place=borealis party=empire purpose=sell-plates actor=pilot-1", {"treasury": -90 * CR})
    world.tell("cover", "1 05:10", "begin", {"as": "prepaid", "cash": [till(70 * CR)], "life": life("days", 7)},
               "lot=cover:hauler-1 party=insurer purpose=fleet actor=pilot-1", {"treasury": -70 * CR})
    world.tell("drone", "1 05:15", "begin", {"as": "plant", "goods": [good("drone", 1)], "from": QUARRY, "life": life("days", 50)},
               "lot=drone-1 place=quarry purpose=quarry-watch actor=pilot-2", {"quarry drone": -1})
    world.tell("crystals", "1 20:00", "gain", {"how": "mined", "goods": [good("crystal", 20, None)], "to": FOUNDRY, "note": "Dug up after the shift. Nobody wrote down fuel or wear"},
               "place=foundry purpose=lamps actor=pilot-3", {"foundry crystal": 20})
    world.see("1 20:00", "mine", by="pilot-3", item="crystal", units=20, place="foundry")


def water(world):
    at = "place=aurora purpose=guest-water actor=pilot-1"
    world.tell("bid", "1 14:00", "begin", {"as": "bid", "cash": [till(600 * CR)], "committed": str(600 * CR), "note": "60 water at 10 cr"}, f"{at} lot=bid-1", {"treasury": -600 * CR})
    for number, when, units, seller in ((1, "1 18:00", 20, "vega"), (2, "2 09:00", 30, "kestrel")):
        world.tell(f"bid-fill-{number}", when, "buy", {"goods": [good("water", units, units * 10 * CR)], "by": [line("escrow")]}, f"{at} lot=bid-1 party={seller}", {"aurora water": units})
        world.fill(when, seller, "pilot-1", "water", units, 10, "aurora", "buy", faction=True)
    world.tell("bid-cancel", "2 20:00", "close", {"cash": [till()]}, f"{at} lot=bid-1", {"treasury": 100 * CR})
    world.tell("water-day-3", "3 08:00", "buy", {"goods": [good("water", 36, 360 * CR)], "by": [cash()]}, f"{at} party=vega", {"treasury": -360 * CR, "aurora water": 36})
    world.fill("3 08:00", "vega", "pilot-1", "water", 36, 10, "aurora", "sell", faction=True)


def late_receipt(world):
    world.tell("freight-day-3", "3 08:30", "spend", {"by": [cash(36 * CR)], "into": [line("stock", item="water")], "note": "Freight for the water of day 3. The receipt turned up on day 6"},
               "place=aurora purpose=guest-water actor=pilot-1 party=kestrel", {"treasury": -36 * CR}, known="6 09:00")
    world.tell("water-day-6", "6 15:00", "buy", {"goods": [good("water", 60, 600 * CR)], "charges": [line("freight", 30 * CR)], "by": [cash()]},
               "place=aurora purpose=guest-water actor=pilot-1 party=vega", {"treasury": -630 * CR, "aurora water": 60})
    world.fill("6 15:00", "vega", "pilot-1", "water", 60, 10, "aurora", "sell", faction=True)


def own_transfer(world):
    world.tell("own-water", "2 17:00", "move", {"goods": [good("water", 30)], "from": AURORA, "to": BOREALIS}, "purpose=borealis-upkeep actor=pilot-5", {"aurora water": -30, "borealis water": 30})
    world.tell("own-money", "2 17:00", "move", {"cash": [till(300 * CR, "borealis-till")], "to": TREASURY}, "purpose=borealis-upkeep actor=pilot-5", {"borealis-till": -300 * CR, "treasury": 300 * CR})


def unknown_money(world):
    world.tell("mystery-1", "2 15:00", "gap", {"how": "found", "cash": [till(90 * CR)]}, "actor=pilot-1", {"treasury": 90 * CR})
    world.tell("mystery-1-solved", "7 14:00", "apply", {"from": [line("receivable", 90 * CR, lot="bill-november")], "to": [line("gap", of="mystery-1", place="treasury")],
                                                        "note": "Vega shows that it paid the bill of November"}, "party=vega actor=pilot-1")
    world.tell("mystery-2", "7 18:00", "gap", {"how": "found", "cash": [till(31 * CR)]}, "actor=pilot-1", {"treasury": 31 * CR})


def fuel_stores(world):
    for place, when, units in (("quarry", "4 09:00", 100), ("foundry", "5 09:00", 40), ("aurora", "7 09:00", 50)):
        world.tell(f"fuel-{place}", when, "buy", {"goods": [good("fuel", units, units * 4 * CR)], "by": [cash()]}, f"place={place} purpose=fuel-stores actor=pilot-1 party=kestrel",
                   {"treasury": -units * 4 * CR, f"{place} fuel": units})
        world.fill(when, "kestrel", "pilot-1", "fuel", units, 4, place, "sell", faction=True)
    world.tell("fuel-quarry-again", "4 09:05", "buy", {"goods": [good("fuel", 100, 400 * CR)], "by": [cash()]}, "place=quarry purpose=fuel-stores actor=pilot-1 party=kestrel", known="4 22:00")
    world.tell("fuel-quarry-void", "4 09:05", "void", {"note": "The same purchase, entered twice"}, "actor=pilot-1", known="5 10:00", corrects="fuel-quarry-again")


def unfinished_job(world):
    at = "place=foundry purpose=new-hauler actor=pilot-3 lot=hull-1"
    world.tell("hull-start", "4 10:00", "begin", {"as": "job", "goods": [good("plate", 30)], "from": FOUNDRY}, at, {"foundry plate": -30})
    world.tell("hull-run", "4 10:00", "use", {"goods": [good("plate", 30)], "from": {"lot": "hull-1"}}, at)
    world.tell("hull-fee", "4 10:00", "spend", {"by": [cash(45 * CR)], "into": [into("hull-1", "fee")], "note": "It waits for an engine that nobody ordered"}, f"{at} party=yard", {"treasury": -45 * CR})


def raid(world):
    world.ship(3, "6 10:00", None, "ship:hauler-1", 20)
    world.tell("raid", "6 13:00", "lose", {"cause": "pirates", "goods": [good("plate", 20, lot="trip-3")], "plant": [asset("ship:hauler-1")]}, "purpose=sell-plates actor=pilot-4")
    world.tell("trip-3-lost", "6 13:00", "close", {"into": [line("loss:pirates")]}, "purpose=sell-plates actor=pilot-4 lot=trip-3")
    world.see("6 13:00", "battle", place="system-5", category="pirate", sides=[{"names": ["Rook"]}, {"names": ["pilot-4"], "faction": "lantern"}], players=["pilot-4"], destroyed=["pilot-4"],
              winner=1, damage={"pilot-4": 90}, seconds=120)
    world.tell("claim", "6 14:00", "begin", {"as": "claim", "claimed": str(1395 * CR), "dueMs": str(moment("9 12:00"))}, "lot=claim-1 party=insurer purpose=sell-plates actor=pilot-1")
    world.tell("claim-cut", "7 11:00", "amend", {"claimed": str(1250 * CR), "note": "The policy covers 1,250 cr"}, "lot=claim-1 party=insurer purpose=sell-plates actor=pilot-1")
    world.tell("cover-end", "6 14:00", "close", {"into": [line("premium")]}, "lot=cover:hauler-1 purpose=fleet actor=pilot-1")
    world.tell("hauler-2", "7 10:00", "buy", {"plant": [asset("ship:hauler-2", 1600 * CR, item="hauler", life=life("trips", 120), **QUARRY)],
                                             "by": [cash(600 * CR), line("payable", 1000 * CR, lot="hauler-2-bill", dueMs=str(moment("12 12:00")))]}, "purpose=fleet actor=pilot-1 party=yard",
               {"treasury": -600 * CR})
    world.tell("hauler-2-fitting", "7 12:00", "spend", {"by": [cash(200 * CR)], "into": [into("ship:hauler-2")]}, "purpose=fleet actor=pilot-1 party=yard", {"treasury": -200 * CR})


def kestrel_hauls(world):
    at = "purpose=haul-ore actor=pilot-1 party=kestrel lot=parcel-1"
    world.tell("parcel-start", "7 08:00", "begin", {"as": "parcel", "goods": [good("ore", 200)], "from": QUARRY, "cash": [till(110 * CR)]}, at, {"quarry ore": -200, "treasury": -110 * CR})
    world.tell("parcel-paid", "7 17:00", "spend", {"by": [line("escrow", 110 * CR)], "into": [into("parcel-1", "freight")]}, at)
    world.tell("parcel-land", "7 17:00", "yield", {"goods": [good("ore", 200)], "to": FOUNDRY, "final": True}, at, {"foundry ore": 200})


def errands(world):
    at, purse = "purpose=errands actor=pilot-5", "wallet:pilot-5"
    for number, day, units, trips, reward, typed in ((1, 2, 10, 2, 90, 90), (2, 4, 5, 1, 45, 54)):
        world.tell(f"errand-{number}-fuel", f"{day} 06:30", "use", {"goods": [good("fuel", units)], "from": AURORA, "into": [line("fuel")]}, at, {"aurora fuel": -units})
        world.tell(f"errand-{number}-wear", f"{day} 06:30", "wear", {"units": str(trips), "into": [line("wear")]}, f"{at} lot=ship:scout-1")
        world.tell(f"errand-{number}", f"{day} 16:00", "earn", {"services": [line("mission", typed * CR)], "by": [cash(place=purse)]}, f"{at} party=empire", {purse: reward * CR})
        world.see(f"{day} 16:00", "mission", by="pilot-5", reward=reward, place="borealis")
    world.tell("errand-2-right", "4 16:00", "earn", {"services": [line("mission", 45 * CR)], "by": [cash(place=purse)], "note": "45, not 54"}, f"{at} party=empire", known="5 11:00", corrects="errand-2")
    world.tell("crates-start", "9 08:00", "begin", {"as": "custody", "goods": [good("medicine", 30)], "exposed": str(300 * CR)}, f"{at} place=aurora party=vega lot=crates-1")
    world.tell("crates-fuel", "9 08:00", "use", {"goods": [good("fuel", 5)], "from": AURORA, "into": [line("fuel")]}, at, {"aurora fuel": -5})
    world.tell("crates-wear", "9 08:00", "wear", {"units": "1", "into": [line("wear")]}, f"{at} lot=ship:scout-1")
    world.tell("crates-end", "9 14:00", "close", {}, f"{at} party=vega lot=crates-1")
    world.tell("crates-paid", "9 14:00", "earn", {"services": [line("freight", 60 * CR)], "by": [cash(place=purse)]}, f"{at} party=vega", {purse: 60 * CR})


def newcomer(world):
    at = "purpose=deep-search actor=pilot-6"
    world.tell("joins-ship", "6 12:00", "gain", {"how": "contributed", "plant": [asset("ship:scout-2", 300 * CR, item="scout", life=life("trips", 100), **AURORA)]}, "party=pilot-6 purpose=fleet actor=pilot-6")
    world.tell("joins-money", "6 12:00", "collect", {"from": [line("contributed", 100 * CR)], "to": [cash()]}, "party=pilot-6 actor=pilot-6", {"treasury": 100 * CR})
    world.see("6 12:00", "join", by="pilot-6", faction="lantern", role="member")
    world.tell("search-start", "7 07:00", "begin", {"as": "run"}, f"{at} place=aurora lot=search-1")
    world.fuel("search-1", "7 07:00", 10, "aurora", at)
    world.wear("search-1", "7 07:00", "ship:scout-2", 2, at)
    world.tell("search-end", "7 13:00", "close", {"into": [line("kind")], "note": "Nothing found"}, f"{at} lot=search-1")


def tank(world):
    at = "place=aurora purpose=aurora-tank actor=pilot-1 lot=building-1"
    world.tell("tank-start", "7 09:00", "begin", {"as": "build", "goods": [good("plate", 10)], "from": FOUNDRY}, at, {"foundry plate": -10})
    world.tell("tank-fee", "7 09:00", "spend", {"by": [cash(40 * CR)], "into": [into("building-1", "fee")]}, f"{at} party=yard", {"treasury": -40 * CR})
    world.tell("tank-done", "8 15:00", "yield", {"used": [good("plate", 10)], "plant": [asset("tank-2", item="tank", **AURORA)], "final": True}, at)


def aurora(world):
    at = "place=aurora purpose=aurora-upkeep actor=pilot-1"
    world.tell("berth-ahead", "3 14:00", "collect", {"from": [line("unearned", 100 * CR, lot="berth-vega")], "to": [cash()]}, f"{at} party=vega", {"treasury": 100 * CR})
    world.tell("berth-done", "7 20:00", "earn", {"services": [line("berth")], "by": [line("unearned", 100 * CR, lot="berth-vega")]}, f"{at} party=vega")
    world.tell("package", "7 16:00", "earn", {"services": [line("water", 60 * CR, purpose="guest-water"), line("repair", 40 * CR), line("berth", 20 * CR)], "by": [cash()],
                                             "note": "One price for a crew of four, split by the posted prices"}, f"{at} party=vega", {"treasury": 120 * CR})
    world.tell("package-used", "7 16:00", "use", {"goods": [good("water", 4)], "from": AURORA, "into": [line("supplies")]}, "place=aurora purpose=guest-water actor=pilot-1", {"aurora water": -4})
    world.tell("package-seen", "7 16:00", "achieve", {"results": [{"metric": "guests", "amount": "4"}]}, "place=aurora purpose=guest-water actor=pilot-1")
    world.tell("aid", "7 21:00", "use", {"goods": [good("water", 4)], "from": AURORA, "into": [line("aid")], "note": "For a stranded guest"},
               "place=aurora purpose=guest-water actor=pilot-1 party=guests", {"aurora water": -4})
    for number, day in ((1, 5), (2, 10)):
        world.tell(f"upkeep-{number}", f"{day} 18:00", "spend", {"by": [line("payable", 60 * CR, lot=f"upkeep-bill-{number}", dueMs=str(moment(f"{day + 2} 12:00")))], "into": [line("upkeep")]}, f"{at} party=yard")
    world.tell("upkeep-1-paid", "6 17:00", "pay", {"from": [cash(60 * CR)], "to": [line("payable", lot="upkeep-bill-1")]}, "party=yard actor=pilot-1", {"treasury": -60 * CR})
    world.tell("bonus", "8 10:00", "collect", {"from": [line("support", 50 * CR)], "to": [cash()], "note": "For keeping the water open"}, f"{at} party=reserve", {"treasury": 50 * CR})
    world.tell("water-contract", "9 10:00", "begin", {"as": "contract", "committed": str(1000 * CR), "dueMs": str(moment("14 12:00")), "note": "100 water at 10 cr"},
               "lot=contract-1 place=aurora party=vega purpose=guest-water actor=pilot-1")


def office(world):
    at = "purpose=office actor=pilot-1"
    world.tell("freight-paid", "2 10:00", "pay", {"from": [cash(60 * CR)], "to": [line("payable", lot="freight-november")]}, "party=kestrel actor=pilot-1", {"treasury": -60 * CR})
    world.tell("loan-paid", "8 11:00", "pay", {"from": [cash(200 * CR)], "to": [line("borrowed", lot="loan-1")]}, "party=bank actor=pilot-1", {"treasury": -200 * CR})
    world.tell("tax", "9 11:00", "spend", {"by": [line("tax", 45 * CR, lot="tax-2026", dueMs=str(moment("15 12:00")))], "into": [line("tax")]}, f"{at} party=empire")
    world.tell("tax-paid", "10 11:00", "pay", {"from": [cash(45 * CR)], "to": [line("tax", lot="tax-2026")]}, "party=empire actor=pilot-1", {"treasury": -45 * CR})
    pilots = [f"pilot-{number}" for number in range(1, 7)]
    world.tell("share", "9 20:00", "spend", {"by": [line("declared", 20 * CR, party=pilot, lot="share-december") for pilot in pilots], "into": [line("distributed")]}, "actor=pilot-1")
    world.tell("share-paid", "10 12:00", "pay", {"from": [cash(120 * CR)], "to": [line("declared", 20 * CR, party=pilot, lot="share-december") for pilot in pilots]}, "actor=pilot-1", {"treasury": -120 * CR})
    world.tell("interest", "10 21:00", "spend", {"by": [line("interest", 15 * CR, lot="loan-1", dueMs=str(moment("31 12:00")))], "into": [line("interest")]}, f"{at} party=bank")
    world.tell("toll", "9 16:00", "spend", {"by": [cash(4 * CR, "borealis-till")], "into": [line("fee:toll")]}, "place=borealis party=empire actor=pilot-4", {"borealis-till": -4 * CR})


def upkeep(world):
    for number, day, units in ((1, 5, 9), (2, 10, 15)):
        world.tell(f"borealis-water-{number}", f"{day} 19:00", "use", {"goods": [good("water", units)], "from": BOREALIS, "into": [line("supplies")]}, "place=borealis purpose=borealis-upkeep actor=pilot-1",
                   {"borealis water": -units})
    for number, day in ((1, 2), (2, 8)):
        world.tell(f"watch-{number}", f"{day} 09:00", "use", {"goods": [good("ammo", 20)], "from": QUARRY, "into": [line("supplies")]}, "place=quarry purpose=quarry-watch actor=pilot-2", {"quarry ammo": -20})
    for day in (5, 10):
        for name, lot, word, at in (("hall", "aurora-hall", "wear", "purpose=aurora-upkeep"), ("licence", "licence:borealis", "fee:licence", "purpose=sell-plates"), ("drone", "drone-1", "wear", "purpose=quarry-watch")):
            world.tell(f"{name}-day-{day}", f"{day} 19:30", "wear", {"units": "5", "into": [line(word)]}, f"{at} actor=pilot-1 lot={lot}")
    world.tell("cover-day-5", "5 19:30", "wear", {"units": "5", "into": [line("premium")]}, "purpose=fleet actor=pilot-1 lot=cover:hauler-1")
    world.tell("scout-repair", "8 14:00", "spend", {"by": [cash(25 * CR)], "into": [line("upkeep")]}, "place=aurora purpose=fleet actor=pilot-5 party=yard", {"treasury": -25 * CR})
    world.tell("relics", "10 20:00", "impair", {"goods": [good("relic", 40, 80 * CR)], "cause": "price", "note": "The only bid is 10 cr, they cost 12"}, "place=borealis actor=pilot-1")


def trips(world):
    world.ship(1, "2 14:00", "2 19:00", "ship:hauler-1", 20)
    world.sell("plates-sold-1", "2 20:00", "plate", 20, 10, 2, "sell-plates")
    world.hand_over(1, "2 21:00", 198 * CR)
    world.ship(2, "4 14:00", "4 19:00", "ship:hauler-1", 20, 10)
    world.sell("plates-sold-2", "4 20:00", "plate", 40, 10, 4, "sell-plates")
    world.sell("lamps-sold-1", "4 20:00", "lamp", 10, 20, 2, "lamps")
    world.hand_over(2, "4 21:00", 594 * CR)
    world.ship(4, "8 16:30", "8 19:00", "ship:hauler-2", 20, 10)
    world.sell("plates-sold-3", "8 20:00", "plate", 20, 12, 3, "sell-plates", posted=(10, 2))
    world.sell("lamps-sold-2", "8 20:00", "lamp", 10, 20, 2, "lamps")
    world.hand_over(3, "8 21:00", 396 * CR)
    world.ship(5, "10 08:00", "10 11:00", "ship:hauler-2", 30)
    at = "place=borealis purpose=sell-plates actor=pilot-4"
    world.tell("ask", "10 12:00", "begin", {"as": "ask", "goods": [good("plate", 30)], "from": BOREALIS, "note": "30 plates at 10 cr"}, f"{at} lot=ask-1", {"borealis plate": -30})
    world.tell("plates-sold-4", "10 17:00", "sell", {"goods": [good("plate", 20, 200 * CR)], "from": {"lot": "ask-1"}, "charges": [line("fee", 2 * CR)], "by": [cash(place="wallet:pilot-4")]},
               f"{at} lot=ask-1 party=vega", {"wallet:pilot-4": 198 * CR})
    world.fill("10 17:00", "pilot-4", "vega", "plate", 20, 10, "borealis", "sell")
    world.tell("ask-cancel", "10 18:00", "close", {"to": BOREALIS}, f"{at} lot=ask-1", {"borealis plate": 10})
    world.hand_over(4, "10 18:30", 198 * CR)
    for number, when, sold in ((1, "2 20:00", {"plates-sold": 20}), (2, "4 20:00", {"plates-sold": 40, "lamps-sold": 10}), (3, "8 20:00", {"plates-sold": 20, "lamps-sold": 10}), (4, "10 17:00", {"plates-sold": 20})):
        purpose = {"plates-sold": "sell-plates", "lamps-sold": "lamps"}
        world.tell(f"sold-{number}", when, "achieve", {"results": [{"metric": metric, "amount": str(units), "purpose": purpose[metric]} for metric, units in sold.items()]}, "place=borealis actor=pilot-4")


def results(world):
    for number, day in ((1, 5), (2, 10)):
        rows = [("open-days", 5, "aurora-upkeep"), ("open-days", 5, "borealis-upkeep"), ("days-watched", 5, "quarry-watch"), ("reports", 1, "office")]
        rows += [("tanks", 1, "aurora-tank"), ("ships-ready", 4, "fleet")] if day == 10 else []
        world.tell(f"results-{number}", f"{day} 22:00", "achieve", {"results": [{"metric": metric, "amount": str(amount), "purpose": purpose} for metric, amount, purpose in rows]}, "actor=pilot-1")


def counts(world, day):
    places = {"aurora": ["water", "filter", "fuel"], "borealis": ["water", "plate", "relic"], "foundry": ["ore", "plate", "fuel"], "quarry": ["ore", "fuel", "ammo"]}
    tills = ["treasury", "borealis-till", "wallet:pilot-4", "wallet:pilot-5"]
    world.count(f"count-{day}", f"{day} {20 if day == 5 else 22}:00", places, tills, unknown={"quarry"} if day == 5 else {"wallet:pilot-4"})


def shifts(world):
    guest, search = "guest-water", "deep-search"
    for day in range(1, 11):
        world.shift("pilot-1", day, ("work", 5, guest), ("work", 1, "office"), ("wait", 1, guest), ("idle", 1, None))
        world.shift("pilot-2", day, *([("travel", 2, "mine-ore"), ("work", 5, "mine-ore")] if day % 2 else [("work", 6, "quarry-watch"), ("wait", 1, "quarry-watch")]), ("idle", 1, None))
        making = {2: "lamps", 4: "new-hauler", 6: "lamps", 7: "aurora-tank", 10: "make-plates"}.get(day, "make-plates")
        world.shift("pilot-3", day, ("work", 6, making), ("wait", 1, making), ("idle", 1, None))
        flights = {2: [("travel", 5, "haul-ore"), ("travel", 3, "sell-plates")], 4: [("travel", 5, "haul-ore"), ("travel", 3, "sell-plates")], 6: [("travel", 3, "sell-plates"), ("wait", 3, "sell-plates")],
                   8: [("travel", 5, "haul-ore"), ("travel", 2, "sell-plates")], 10: [("travel", 3, "sell-plates"), ("work", 3, "sell-plates")]}
        world.shift("pilot-4", day, *flights.get(day, [("travel", 2, "haul-ore"), ("wait", 4, "haul-ore")]), ("idle", 1, None))
        errand = {2: ("travel", 6, "errands"), 4: ("travel", 4, "errands"), 9: ("travel", 6, "errands")}.get(day, ("wait", 5, "errands"))
        world.shift("pilot-5", day, ("travel", 6, "night-route") if day in (1, 3, 5, 7) else errand, ("work", 1, "night-route" if day in (1, 3, 5, 7) else "errands"), ("idle", 1, None))
        if day >= 6:
            world.shift("pilot-6", day, *([("travel", 2, search), ("idle", 6, search)] if day == 7 else [("work", 1, search), ("idle", 5 if day == 6 else 7, search)]))


def told():
    world = Lantern()
    for story in (opening, water, late_receipt, own_transfer, unknown_money, fuel_stores, unfinished_job, raid, kestrel_hauls, errands, newcomer, tank, aurora, office, upkeep, trips, results, shifts):
        story(world)
    for number, day in enumerate((1, 3, 5, 7, 9), 1):
        world.mine(number, day)
        world.serve(day, GUESTS[day])
        world.serve(day + 1, GUESTS[day + 1])
    for number, day, ship in ((1, 2, "ship:hauler-1"), (2, 4, "ship:hauler-1"), (3, 8, "ship:hauler-2")):
        world.haul(number, day, ship)
    for number, day in enumerate((1, 3, 5, 8, 9), 1):
        world.smelt(number, day)
    for number, day in enumerate((2, 6), 1):
        world.lamps(number, day)
    for number, day in enumerate((1, 3, 5, 7), 1):
        world.tea(number, day)
    counts(world, 5)
    counts(world, 10)
    world.events.sort(key=lambda event: (int(event["admittedMs"]), int(event["effectiveMs"])))
    world.public.sort(key=lambda row: row["at"])
    twice = next(at for at, event in enumerate(world.events) if event["id"] == "guests-7")
    world.events.insert(twice + 1, world.events[twice])
    return world


def purpose(name, title, aim, parent=None, level="standing", goals=(), begins=START, ceiling=None, closes=None):
    revisions = [{"revision": 1, "effectiveMs": str(begins), "admittedMs": str(begins), "status": "active", "officer": "pilot-1", "authority": f"vote-{name}", "ceiling": ceiling and str(ceiling)}]
    if closes:
        revisions.append({**revisions[0], "revision": 2, "effectiveMs": str(closes), "admittedMs": str(closes), "status": "closed", "authority": f"vote-{name}-end"})
    return {"id": name, "parent": parent, "title": title, "level": level, "aim": aim, "goals": [{"metric": metric, "amount": str(amount)} for metric, amount in goals], "revisions": revisions}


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
PLACES = [("aurora", "station"), ("borealis", "station"), ("foundry", "refinery"), ("quarry", "mine"), ("treasury", "account"), ("borealis-till", "account"), ("wallet:pilot-4", "account"), ("wallet:pilot-5", "account")]
PARTIES = [("vega", "independent"), ("kestrel", "independent"), ("guests", "independent"), ("bank", "independent"), ("yard", "autonomous"), ("insurer", "autonomous"), ("reserve", "autonomous"), ("empire", "authority")]
USES = [("water", "supply"), ("filter", "supply"), ("fuel", "supply"), ("ammo", "supply"), ("ore", "supply"), ("crystal", "supply"), ("plate", "sale"), ("lamp", "sale"), ("tea", "sale"), ("relic", "sale")]
SEEN = [1, 2, 4, 6, 8, 10]
QUOTES = [("water", "aurora", "ask", 10, 60), ("water", "aurora", "ask", 11, 200), ("fuel", "aurora", "ask", 4, 500), ("tea", "aurora", "ask", 5, 40), ("fuel", "quarry", "ask", 4, 200),
          ("ore", "quarry", "ask", 2, 400), ("plate", "foundry", "bid", 9, 40), ("crystal", "borealis", "ask", 15, 30), ("plate", "borealis", "bid", 10, 60), ("plate", "borealis", "ask", 11, 40),
          ("lamp", "borealis", "bid", 20, 10), ("lamp", "borealis", "ask", 23, 12), ("tea", "borealis", "bid", 8, 20), ("relic", "borealis", "bid", 10, 60)]
BASELINE = {
    "purpose": "guest-water", "place": "aurora", "declaredMs": str(START), "cycleMs": str(DAY), "cycles": "1", "service": {"metric": "guests", "amount": "12"},
    "needs": [{"item": "water", "units": "12"}, {"item": "filter", "units": "1"}],
    "floors": {"goods": [{"item": "water", "place": "aurora", "units": "24"}, {"item": "filter", "place": "aurora", "units": "2"}], "cash": [{"place": "treasury", "amount": str(500 * CR)}]},
    "capacity": [{"what": "tank", "units": "14"}], "otherCash": "0", "duePayments": "0", "growth": {"metric": "guests", "amount": "2"}}


def policy(period, prior=None):
    span = lambda row: {"fromMs": str(row[0]), "toMs": str(row[1]), "knownByMs": str(row[2])}
    return {
        "format": "gaiap-policy/1", "entity": "lantern", "period": span(period), "prior": prior and span(prior), "pools": "place", "materiality": str(50 * CR), "purposes": PURPOSES,
        "places": [{"id": name, "parent": None, "kind": kind} for name, kind in PLACES],
        "parties": [{"id": f"pilot-{number}", "kind": "member"} for number in range(1, 7)] + [{"id": name, "kind": kind} for name, kind in PARTIES],
        "uses": [{"item": item, "place": None, "designation": what} for item, what in USES],
        "quotes": [{"item": item, "place": place, "side": side, "price": str(price * CR), "depth": str(depth), "atMs": str(moment(f"{day} 20:00"))} for day in SEEN for item, place, side, price, depth in QUOTES],
        "baseline": BASELINE,
        "public": {"subjects": [{"id": "faction:lantern", "actor": None, "place": None}] + [{"id": f"player:pilot-{number}", "actor": f"pilot-{number}", "place": None} for number in range(1, 7)]}}


def lines(rows):
    return "".join(json.dumps(row) + "\n" for row in rows)


def files():
    world = told()
    day_three = (moment("3 04:13"), moment("4 04:13"))
    return {
        "events.ndjson": lines(world.events), "policy.json": json.dumps(policy((START, END, KNOWN)), indent=1) + "\n",
        "day-3.policy.json": json.dumps(policy((*day_three, KNOWN), (*day_three, moment("4 05:00"))), indent=1) + "\n",
        "public/activity.ndjson": lines(world.public)}


if __name__ == "__main__":
    (HERE / "public").mkdir(exist_ok=True)
    for name, text in files().items():
        (HERE / name).write_text(text)
