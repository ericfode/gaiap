"""Invent a busy morning of a small fleet: the story that ecdysis would write down, and the sums that its books must show."""

import json
import random
from collections import Counter

PILOTS, BASES, ITEMS = ("pilot-1", "pilot-2", "pilot-3"), ("aurora", "borealis"), ("ore", "steel", "water")
PRICES = {"ore": 200, "steel": 3000, "water": 1000, "fuel": 200}
CAUSES = {
    "create_buy_order": ("expense:market_purchase", "expense:market_purchase", "revenue:purchase_volume", "nobody"),
    "create_sell_order": ("revenue:market_sale", "expense:exchange_or_service_fee", "expense:cogs_volume", "expense:cogs_volume"),
    "cancel_order": ("revenue:market_sale", "revenue:market_sale", "expense:cogs_volume", "expense:cogs_volume"),
    "buy": ("nobody", "expense:market_purchase", "revenue:purchase_volume", "nobody"),
    "sell": ("revenue:market_sale", "nobody", "nobody", "expense:cogs_volume"),
    "read": ("nobody", "nobody", "nobody", "nobody"),
}


class Morning:
    def __init__(self, seed, hours=3):
        self.dice, self.second, self.lines, self.want, self.apart = random.Random(seed), 0, [f"cut {1 + seed % (hours - 1)} {hours}"], Counter(), []
        self.have, self.base, self.offers, self.tax = Counter(), {pilot: self.dice.choice(BASES) for pilot in PILOTS}, {}, seed % 3
        self.asked, self.aside, self.shown = {}, {}, Counter()
        self.old("treasury", "cr", 1_000_000)
        for pilot in PILOTS:
            self.old(f"wallet:{pilot}", "cr", self.dice.randrange(100_000, 900_000))
            self.old(f"tank:{pilot}", "fuel", self.dice.randrange(20, 90))
            for item in ITEMS:
                self.old(f"hold:{pilot}", item, self.dice.randrange(0, 60))
        for base in BASES:
            for item in ITEMS:
                self.old(f"shelf:{base}", item, self.dice.randrange(1, 200))
        deeds = (self.buy, self.sell, self.carry, self.fly, self.mine, self.earn, self.surprise, self.craft, self.offer, self.offer, self.filled, self.filled, self.withdrawn, self.trade, self.gift, self.silence,
                 self.sink, self.bank, self.burn, self.hear, self.look)
        while self.second < hours * 3600 - 1500:
            self.second += self.dice.randrange(21, 160)
            self.second += 60 * (self.second % 3600 > 3540)
            self.dice.choice(deeds)(self.dice.choice(PILOTS))
        for pilot in PILOTS:
            self.look(pilot)
            for hour in range(hours):
                active = self.dice.randrange(1, 3600)
                self.lines.append(f"hour {hour} {pilot} trade 3600 {active}")
                self.want["work", "", "work"] += active * 1000
                self.want["work", "", "offline"] += 3_600_000 - active * 1000

    def old(self, place, unit, amount):
        if amount:
            self.have[place, unit] += amount
            self.lines.append(f"had {amount} {unit} {place}")

    def fact(self, pilot, did, details=None, second=None, extra=""):
        if "/" in did:
            self.asked.pop(pilot, None)
        self.lines.append(f"{second or self.second} {pilot} {did} @{self.base[pilot]} {extra} {json.dumps(details or {})}")

    def post(self, amount, unit, source, target, note=""):
        if amount:
            self.lines.append(f"  {amount} {unit} {source} > {target}{note}")
        for place, sign in ((source, -1), (target, 1)):
            if place.split(":")[0] in ("wallet", "treasury", "hold", "tank", "locker", "shelf"):
                self.have[place, unit] += sign * amount

    def count(self, kind, word, unit, amount):
        self.want[kind, word, unit] += amount

    def some(self, place, most=40):
        held = [(item, self.have[place, item]) for item in ITEMS if self.have[place, item] > 0]
        if not held:
            return None, 0
        item, there = self.dice.choice(held)
        return item, self.dice.randrange(1, min(there, most) + 1)

    def price(self, item):
        return PRICES[item] * self.dice.randrange(80, 121) // 100

    def buy(self, pilot):
        item, units = self.dice.choice((*ITEMS, "fuel")), self.dice.randrange(1, 30)
        each, tax = self.price(item), self.dice.choice((0, 0, 7))
        fills = [{"quantity": units, "price_each": each / 100, "counterparty": "vega"}] if self.dice.random() < 0.5 else []
        if item == "fuel":
            self.fact(pilot, "spacemolt/refuel", {"fuel": units})
            self.post(units * each, "cr", f"wallet:{pilot}", "expense:fuel_purchase")
            self.post(units, "fuel", "revenue:purchase_volume", f"tank:{pilot}")
        else:
            self.fact(pilot, "spacemolt/buy", {"item_id": item, "quantity": units, "fills": fills})
            self.post(units * each + tax, "cr", f"wallet:{pilot}", "expense:market_purchase")
            self.post(units, item, "revenue:purchase_volume", f"hold:{pilot}")
        self.bought(item, units, units * each + (tax if item != "fuel" else 0))

    def sell(self, pilot):
        item, units = self.some(f"hold:{pilot}")
        if not item:
            return
        each = self.price(item)
        fee = units * each // 50
        self.fact(pilot, "spacemolt/sell", {"item_id": item, "quantity_sold": units, "total_earned": units * each / 100})
        self.lines.append(f"  legs cr wallet:{pilot} {units * each - fee} revenue:market_sale {-units * each} expense:exchange_or_service_fee {fee}")
        self.have[f"wallet:{pilot}", "cr"] += units * each - fee
        self.post(units, item, f"hold:{pilot}", "expense:cogs_volume")
        self.sold(item, units, units * each, fee)

    def sold(self, item, units, gross, fee):
        self.count("sell", "", "cr", gross)
        self.count("sell", "", item, units)
        self.count("spend", "fee", "cr", fee)

    def carry(self, pilot):
        shelf = self.dice.choice((f"shelf:{self.base[pilot]}", f"locker:{pilot}"))
        source, target = self.dice.choice(((f"hold:{pilot}", shelf), (shelf, f"hold:{pilot}")))
        if "locker" in source + target and self.base[pilot] != "aurora":
            return
        item, units = self.some(source)
        if item:
            self.fact(pilot, "spacemolt_storage/deposit" if source.startswith("hold") else "spacemolt_storage/withdraw")
            self.post(units, item, source, target)
            self.count("move", "", item, units)

    def fly(self, pilot):
        fuel = min(self.have[f"tank:{pilot}", "fuel"], self.dice.randrange(1, 9))
        if fuel:
            self.base[pilot] = self.dice.choice((*BASES, "-"))
            self.fact(pilot, "spacemolt/travel")
            self.post(fuel, "fuel", f"tank:{pilot}", "expense:fuel_burn")
            self.count("use", "fuel", "fuel", fuel)

    def mine(self, pilot):
        did, word, cause = self.dice.choice((("spacemolt/mine", "mined", "extraction_volume"), ("spacemolt_salvage/loot", "looted", "combat_salvage"), ("spacemolt/complete_mission", "given", "mission_reward")))
        units = self.dice.randrange(1, 25)
        self.fact(pilot, did)
        self.post(units, "ore", f"revenue:{cause}", f"hold:{pilot}")
        self.count("gain", word, "ore", units)

    def earn(self, pilot):
        did, word, cause = self.dice.choice((("spacemolt/attack", "bounty", "mission_or_bounty"), ("spacemolt_shipping/deliver", "freight", "mission_or_bounty"), ("spacemolt/unload_passenger", "fare", "passenger_fare")))
        amount = self.dice.randrange(100, 9000)
        self.fact(pilot, did)
        self.post(amount, "cr", f"revenue:{cause}", f"wallet:{pilot}")
        self.count("earn", word, "cr", amount)

    def surprise(self, pilot):
        place, unit = self.dice.choice(((f"wallet:{pilot}", "cr"), (f"hold:{pilot}", "ore"), (f"hold:{pilot}", "steel")))
        amount, there = self.dice.randrange(1, 9), self.have[place, unit]
        self.fact(pilot, "read")
        if self.dice.random() < 0.5 and there > 9:
            self.post(amount, unit, place, "nobody")
            return self.vanish(pilot, place, unit, amount)
        self.post(amount, unit, "nobody", place)
        for lot in [lot for lot in self.aside if lot[1].endswith(pilot) and lot[2] == unit]:
            back = min(amount, self.aside[lot])
            self.aside[lot] -= back
            amount -= back
            self.count("move", "", unit, back)
        self.count("gap", "found", unit, amount)

    def vanish(self, pilot, place, unit, amount):
        lot = (self.asked.get(pilot), place, unit)
        if lot[0] is None or any(other[:2] == lot[:2] for other in self.aside):
            return self.count("gap", "missing", unit, amount)
        self.aside[lot] = amount
        self.count("begin", "unresolved", unit, amount)

    def craft(self, pilot):
        steel, fee = self.have[f"hold:{pilot}", "ore"] // 2, self.dice.randrange(0, 500)
        steel = min(steel, self.dice.randrange(1, 9))
        if steel < 1:
            return
        self.fact(pilot, "spacemolt/craft", {"labor": fee / 100, "outputs": [{"item_id": "steel", "quantity": steel}], "consumed": [{"item_id": "ore", "quantity": 2 * steel}], "recipe_id": "make-steel"})
        if fee:
            self.post(fee, "cr", f"wallet:{pilot}", f"expense:facility_labor:{self.base[pilot]}")
        self.post(steel, "steel", "revenue:crafting_output", f"hold:{pilot}")
        self.post(2 * steel, "ore", f"hold:{pilot}", "expense:craft_input")
        self.count("begin", "job", "ore", 2 * steel)
        self.count("begin", "job", "cr", fee)
        self.count("spend", "fee", "cr", fee)
        self.count("yield", "", "steel", steel)

    def offer(self, pilot):
        if len(self.offered(pilot)) > 1 or self.base[pilot] != "aurora":
            return
        name, item, units = f"order-{self.second}", *self.some(f"hold:{pilot}")
        if self.dice.random() < 0.4 and item:
            done = self.dice.choice((0, 0, self.dice.randrange(0, units + 1)))
            self.fact(pilot, "spacemolt_market/create_sell_order", {"item_id": item, "order_id": name, "quantity": units, "price_each": 9, "quantity_filled": done, "quantity_listed": units - done})
            self.post(units, item, f"hold:{pilot}", "expense:cogs_volume")
            self.post(done * 900, "cr", "revenue:market_sale", f"wallet:{pilot}")
            self.count("move", "", item, units - done)
            self.sold(item, done, done * 900, 0)
            self.wait(name, pilot, "asks", item, units - done, self.price(item), 0)
            return self.show(pilot, "create_sell_order")
        item, units, each = self.dice.choice(ITEMS), self.dice.randrange(1, 30), self.dice.randrange(5, 90) * 20
        tax, fee, done = each // 20 * self.tax, self.dice.randrange(0, 90), self.dice.choice((0, 0, self.dice.randrange(0, units + 1)))
        fills = [{"quantity": done, "price_each": each / 100, "counterparty": "vega"}] if done else []
        self.fact(pilot, "spacemolt_market/create_buy_order", {"item_id": item, "order_id": name, "quantity": units, "price_each": each / 100, "listing_fee": fee / 100, "quantity_filled": done,
                                                              "quantity_listed": units - done, "remaining_escrowed": (units - done) * (each + tax) / 100, "fills": fills})
        self.post(units * (each + tax) + fee, "cr", f"wallet:{pilot}", "expense:market_purchase")
        self.wait(name, pilot, "bids", item, units - done, each, tax)
        self.show(pilot, "create_buy_order")
        self.post(done, item, "revenue:purchase_volume", f"hold:{pilot}")
        self.count("spend", "fee:listing", "cr", fee)
        self.count("move", "", "cr", (units - done) * (each + tax))
        self.bought(item, done, done * (each + tax))

    def offered(self, pilot):
        return [name for name, offer in self.offers.items() if offer[0] == pilot]

    def wait(self, name, *offer):
        self.offers.pop(name, None)
        if offer[3]:
            self.offers[name] = offer

    def show(self, pilot, did, chance=0.6):
        waits = Counter()
        for own, side, item, units, each, _ in self.offers.values():
            if own == pilot:
                waits["cr" if side == "bids" else item] += units * (each if side == "bids" else 1)
        for unit in ("cr", *ITEMS) if self.dice.random() < chance else ():
            place, more = f"bids:{pilot}" if unit == "cr" else f"stock:market_escrow:{pilot}:aurora", waits[unit] - self.shown[pilot, unit]
            cause = CAUSES[did][2 * (unit != "cr") + (more < 0)]
            self.post(abs(more), unit, *((cause, place) if more > 0 else (place, cause)))
            self.shown[pilot, unit] = waits[unit]

    def look(self, pilot):
        self.fact(pilot, "read")
        self.show(pilot, "read", 1)

    def bought(self, item, units, worth):
        self.count("buy", "", "cr", worth)
        self.count("buy", "", item, units)

    def fill(self, name, part, party, second=None):
        pilot, side, item, units, each, tax = self.offers[name]
        self.wait(name, pilot, side, item, units - part, each, tax)
        self.fact(pilot, "observed", second=second)
        self.lines.append("  hears exchange_fill " + json.dumps({"side": "buy" if side == "bids" else "sell", "baseId": "aurora", "itemId": item, "orderId": name, "quantity": part, "priceEach": each / 100,
                                                                 "counterpartyPilotId": party}))
        self.show(pilot, "buy" if side == "bids" else "sell")
        if side == "bids":
            self.post(part, item, "revenue:purchase_volume", f"stock:pilot_storage:{pilot}:aurora")
            self.have[f"locker:{pilot}", item] += part

    def filled(self, pilot):
        if not self.offered(pilot):
            return
        name = self.dice.choice(self.offered(pilot))
        _, side, item, units, each, tax = self.offers[name]
        part = self.dice.randrange(1, units + 1)
        self.fill(name, part, "kestrel")
        if side == "bids":
            return self.bought(item, part, part * (each + tax))
        self.post(part * each, "cr", "revenue:market_sale", f"wallet:{pilot}")
        self.sold(item, part, part * each, 0)

    def withdrawn(self, pilot):
        if not self.offered(pilot) or self.base[pilot] != "aurora":
            return
        name = self.dice.choice(self.offered(pilot))
        _, side, item, units, each, tax = self.offers.pop(name)
        self.fact(pilot, "spacemolt_market/cancel_order", {"order_id": name})
        if side == "asks":
            self.post(units, item, "expense:cogs_volume", f"hold:{pilot}")
            self.count("move", "", item, units)
        else:
            self.post(units * (each + tax), "cr", "revenue:market_sale", f"wallet:{pilot}")
            self.count("move", "", "cr", units * (each + tax))
        self.show(pilot, "cancel_order")

    def trade(self, pilot):
        names = [name for name, offer in self.offers.items() if offer[1] == "bids" and offer[0] != pilot and self.have[f"hold:{pilot}", offer[2]] > 0]
        if not names or self.base[pilot] != "aurora":
            return
        other, _, item, units, each, tax = self.offers[names[0]]
        part = min(units, self.have[f"hold:{pilot}", item])
        fee = part * each // 50
        self.fact(pilot, "spacemolt/sell", {"item_id": item, "quantity_sold": part, "fills": [{"quantity": part, "price_each": each / 100, "counterparty": other}]})
        self.lines.append(f"  legs cr wallet:{pilot} {part * each - fee} revenue:market_sale {-part * each} expense:exchange_or_service_fee {fee}")
        self.have[f"wallet:{pilot}", "cr"] += part * each - fee
        self.post(part, item, f"hold:{pilot}", "expense:cogs_volume")
        self.fill(names[0], part, pilot, self.second + 5)
        self.count("move", "", item, part)
        self.count("move", "", "cr", part * each)
        self.count("spend", "fee", "cr", fee)
        self.count("spend", "fee:market", "cr", part * tax)

    def gift(self, pilot):
        other, (item, units) = self.dice.choice([one for one in PILOTS if one != pilot]), self.some(f"hold:{pilot}")
        if not item or self.base[pilot] == "-":
            return
        self.fact(pilot, "spacemolt_storage/deposit")
        self.lines.append(f'  args {{"target":"{other}"}}')
        self.post(units, item, f"hold:{pilot}", f"stock:gift_transit:{self.base[pilot]}")
        self.lines.append(f"{self.second + 5} {other} observed @{self.base[pilot]}")
        self.post(units, item, f"stock:gift_transit:{self.base[pilot]}", f"stock:pilot_storage:{other}:{self.base[pilot]}")
        if self.base[pilot] == "aurora":
            self.have[f"locker:{other}", item] += units
        self.count("move", "", item, units)

    def silence(self, pilot):
        amount, units, first = self.dice.randrange(100, 9000), self.dice.randrange(1, 9), self.second
        if self.base[pilot] == "-":
            return
        self.fact(pilot, "lost", extra=f"req=r{first} spacemolt/buy")
        self.fact(pilot, "read", second=first + 5)
        self.post(amount, "cr", f"wallet:{pilot}", "nobody")
        seen = sum(line[0].isdigit() for line in self.lines)
        self.second += 10 if self.dice.random() < 0.7 else 3600
        if self.second > 10_000 or self.dice.random() < 0.3:
            self.second, self.asked[pilot] = first + 10, first
            return self.vanish(pilot, f"wallet:{pilot}", "cr", amount)
        self.asked.pop(pilot, None)
        self.fact(pilot, "late", extra=f"req=r{first} spacemolt/buy")
        self.post(units, "water", "revenue:purchase_volume", f"hold:{pilot}")
        self.lines.append(f"  in postgres:N|suspense:postgres:{seen}:0")
        self.post(amount, "cr", "nobody", "expense:market_purchase", f" ~postgres:{seen}:0")
        self.apart.append((first + 5, self.second, amount))
        self.count("buy", "", "cr", amount)
        self.count("buy", "", "water", units)

    def sink(self, pilot):
        if self.dice.random() < 0.6:
            return
        self.fact(pilot, "ship_lost")
        for place, items in ((f"tank:{pilot}", ("fuel",)), (f"hold:{pilot}", ITEMS)):
            for item in items:
                if self.have[place, item] > 0:
                    self.count("lose", "casualty", item, self.have[place, item])
                    self.post(self.have[place, item], item, place, "expense:casualty_or_disposal")

    def bank(self, pilot):
        amount = self.dice.randrange(1, 5000)
        if self.dice.random() < 0.5:
            self.fact(pilot, "spacemolt_storage/deposit")
            self.post(amount, "cr", f"wallet:{pilot}", "asset:transfer_control_out:treasury")
        else:
            self.fact(pilot, "spacemolt_storage/withdraw")
            self.post(amount, "cr", "asset:transfer_control_in:treasury", f"wallet:{pilot}")
        self.count("move", "", "cr", amount)

    def burn(self, pilot):
        item, units = self.some(f"hold:{pilot}", 5)
        if item:
            did, cause, kind, word = self.dice.choice((("spacemolt/repair", "hull_repair", "use", "upkeep:repair"), ("spacemolt/jettison", "casualty_or_disposal", "lose", "jettison"),
                                                       ("spacemolt/use_item", "consumables", "use", "supplies")))
            self.fact(pilot, did)
            self.post(units, item, f"hold:{pilot}", f"expense:{cause}")
            self.count(kind, word, item, units)

    def hear(self, pilot):
        bounty, help_ = self.dice.randrange(1, 90), self.dice.randrange(1, 9)
        self.fact(pilot, "observed")
        self.lines.append("  hears pirate_destroyed " + json.dumps({"creditsEarned": bounty, "reserveBonus": help_}))
        self.fact(pilot, "read", second=self.second + 7)
        self.post(100 * (bounty + help_), "cr", "nobody", f"wallet:{pilot}")
        self.count("earn", "bounty", "cr", 100 * bounty)
        self.count("collect", "support", "cr", 100 * help_)

    def left(self):
        sums = Counter()
        for (_, _, unit), amount in self.aside.items():
            sums["lost", unit if unit == "cr" else f"item:{unit}"] += amount
        for pilot, _, _, units, _, tax in self.offers.values():
            sums[f"bids:{pilot}", "cr"] += units * tax
        return {key: amount for key, amount in sums.items() if amount}


def counted(events):
    sums = Counter()
    for event in events:
        kind, data = event["kind"], event["data"]
        if kind in ("open", "close", "count"):
            continue
        word = data.get("cause") or data.get("how") or data.get("as") or next((data[key][0].get("as", "") for key in ("into", "services", "from") if key in data and isinstance(data[key], list)), "")
        if kind == "begin" and word in ("bid", "ask"):
            kind, word = "move", ""
        cash = data.get("by", []) + data.get("cash", []) + (data["to"] if kind == "collect" else [])
        for row in data.get("goods", []) + cash:
            sums[kind, word, row.get("item", "cr")] += int(row.get("units") or row["amount"])
        for row in data.get("time", []):
            sums[kind, "", row["as"]] += int(row["amount"])
    return Counter({key: amount for key, amount in sums.items() if amount})
