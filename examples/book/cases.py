"""One small story for each rule of the books that surprises, with the balances worked out by hand."""

from say import asset, cash, good, into, line, till

CASES = []
AURORA, BOREALIS, FOUNDRY, QUARRY = ({"place": name} for name in ("aurora", "borealis", "foundry", "quarry"))
HOUR, DAY = 3_600_000, 86_400_000
VEGA = {**AURORA, "party": "vega"}


def case(rule, file, story, shows, cells, *events, then=None):
    CASES.append({"rule": rule, "file": file, "story": story, "shows": shows, "cells": cells, "events": list(events), "then": then or {}})


def start(amount=100_00, goods=(), plant=(), **own):
    return ("open", {**({"balances": [cash(amount)]} if amount else {}), **({"goods": list(goods)} if goods else {}), **({"plant": list(plant)} if plant else {}), **own}, {}, {"t": 0})


case("101", "101-leaver", "`pilot-3` leaves with a ship that cost 80 cr and with 12 cr", "Shared out 80 + 12 = 92 cr. No cost, no loss",
     {"equity:opening": -180_00, "asset:cash": 88_00, "equity:distributed": 92_00, "item:scout held:service": 0, "item:scout out:given:distributed": 1},
     start(plant=[asset("ship-3", 80_00, item="scout", **AURORA)]),
     ("close", {"into": [line("distributed")]}, {"lot": "ship-3", "party": "pilot-3"}),
     ("spend", {"by": [cash(12_00)], "into": [line("distributed")]}, {"party": "pilot-3"}))

case("102", "102-lent-cargo", "A mission lends 30 medicine and pays 80 cr. 10 are lost on the way and cost 25 cr", "Never stock. 80 − 25 = 55 cr earned",
     {"equity:opening": -100_00, "asset:cash": 155_00, "revenue:service:mission": -80_00, "expense:penalty": 25_00, "item:medicine held:custody": 0, "item:medicine custody:owner": 0},
     start(),
     ("begin", {"as": "custody", "goods": [good("medicine", 30)]}, {**AURORA, "lot": "crates-1", "party": "empire"}),
     ("lose", {"cause": "raid", "goods": [good("medicine", 10, lot="crates-1")]}, {}),
     ("close", {}, {"lot": "crates-1"}),
     ("earn", {"services": [line("mission", 80_00)], "by": [cash()]}, {"party": "empire"}),
     ("spend", {"by": [cash(25_00)], "into": [line("penalty")]}, {"party": "empire"}))

case("103", "103-rounding", "10.05 cr are shared over the weights 6, 1, 1 and 2", "6.03 + 1.01 + 1.00 + 2.01 = 10.05",
     {"equity:opening": -100_00, "asset:cash": 89_95, "expense:upkeep purpose=sell-plates": 6_03, "expense:upkeep purpose=bring-ore": 1_01, "expense:upkeep purpose=smelt": 1_00, "expense:upkeep purpose=guest-water": 2_01},
     start(),
     ("spend", {"by": [cash(10_05)], "into": [line("upkeep", purpose=name, weight=part) for name, part in (("sell-plates", "6"), ("bring-ore", "1"), ("smelt", "1"), ("guest-water", "2"))]}))

case("103", "103-two-units", "Two units cost 0.05 cr and leave one after the other", "0.03 leave first, then 0.02",
     {"equity:opening": -5, "expense:supplies purpose=guest-water": 3, "expense:supplies purpose=search": 2},
     start(0, [good("water", 2, 5, **AURORA)]),
     ("use", {"goods": [good("water", 1)], "into": [line("supplies")]}, {**AURORA, "purpose": "guest-water"}),
     ("use", {"goods": [good("water", 1)], "into": [line("supplies")]}, {**AURORA, "purpose": "search"}))

case("105", "105-hundred-credits", "100 cr reach the treasury from five sources", "Earned 52, support 5, borrowed 20, own 15, unexplained 100 − 52 − 5 − 20 − 15 = 8",
     {"equity:opening": -15_00, "asset:cash": 100_00, "revenue:service:guest": -52_00, "revenue:support": -5_00, "liability:borrowed": -20_00, "equity:unidentified:found": -8_00},
     ("open", {"balances": [cash(15_00, "wallet:pilot-1")]}, {}, {"t": 0}),
     ("earn", {"services": [line("guest")], "by": [cash(52_00)]}, {**AURORA, "party": "guests"}),
     ("collect", {"from": [line("support")], "to": [cash(5_00)]}, {"party": "bank"}),
     ("collect", {"from": [line("borrowed", lot="loan-1")], "to": [cash(20_00)]}, {"party": "vega"}),
     ("move", {"cash": [till(15_00, "wallet:pilot-1")], "to": {"place": "treasury"}}),
     ("count", {"cash": [till(100_00)]}))

case("108", "108-hours", "`pilot-1` flies `hauler-1` for 4 hours of work and 2 of travel, then waits 1 hour without a ship", "4 + 2 = 6 hours of the hauler",
     {"equity:opening": -700_00, "asset:plant": 700_00, "ms time:work lot=hauler-1": 4 * HOUR, "ms time:travel lot=hauler-1": 2 * HOUR, "ms time:wait": HOUR, "ms time:available": -7 * HOUR},
     start(0, plant=[asset("hauler-1", 700_00, item="hauler", **FOUNDRY)]),
     ("work", {"time": [line("work", 4 * HOUR, lot="hauler-1"), line("travel", 2 * HOUR, lot="hauler-1"), line("wait", HOUR)]}, {"actor": "pilot-1", "purpose": "sell-plates"}))

case("201", "201-no-answer", "Three orders of 10 cr get no answer. A record shows that the first one bought 5 ore. A count then finds 80 cr", "10 for ore, 10 come back, 10 are missing: 100 − 10 − 10 = 80",
     {"equity:opening": -100_00, "asset:cash": 80_00, "asset:stock": 10_00, "equity:unidentified:missing": 10_00, "count memo:open:unresolved": 0},
     start(),
     *(("begin", {"as": "unresolved", "cash": [till(10_00)]}, {**AURORA, "lot": f"order-{number}"}, {"id": f"order-{number}"}) for number in (1, 2, 3)),
     ("count", {"cash": [till(80_00)]}, {}, {"t": 2 * DAY}),
     ("void", {}, {}, {"corrects": "order-1", "revision": 2}),
     ("buy", {"goods": [good("ore", 5)], "by": [cash(10_00)]}, {**AURORA, "party": "vega"}, {"t": 20_000, "known": 3 * DAY}),
     then={2 * DAY: {"equity:opening": -100_00, "asset:cash": 80_00, "equity:unidentified:missing": 20_00, "count memo:open:unresolved": 0}})

case("203", "203-late-receipt", "A count finds 90 cr where the books say 100. Later a receipt turns up for a fee of 10 cr before the count", "The gap closes by itself: 100 − 10 = 90",
     {"equity:opening": -100_00, "asset:cash": 90_00, "expense:fee": 10_00},
     start(), ("count", {"cash": [till(90_00)]}, {}, {"t": 4 * DAY}),
     ("spend", {"by": [cash(10_00)], "into": [line("fee")]}, AURORA, {"t": 2 * DAY, "known": 5 * DAY}),
     then={4 * DAY: {"equity:opening": -100_00, "asset:cash": 90_00, "equity:unidentified:missing": 10_00}})

case("203", "203-up-and-down", "A count finds 100 cr too much, the next one 100 cr too little", "Two open lines: 100 + 100 = 200 cr",
     {"equity:opening": -100_00, "asset:cash": 100_00, "equity:unidentified:found": -100_00, "equity:unidentified:missing": 100_00},
     start(), ("count", {"cash": [till(200_00)]}), ("count", {"cash": [till(100_00)]}))

case("203", "203-shortage", "The books hold 3 ore that cost 3 cr, and 5 are sold for 10 cr", "2 ore are found at the same cost. Profit 10 − 5 = 5",
     {"equity:opening": -3_00, "asset:cash": 10_00, "revenue:goods": -10_00, "expense:goods": 5_00, "equity:unidentified:found": -2_00, "item:ore in:found": -2},
     start(0, [good("ore", 3, 3_00, **AURORA)]), ("sell", {"goods": [good("ore", 5, 10_00)], "by": [cash()]}, VEGA))

case("203", "203-lost-ship", "The list of the game does not show `hauler-2`. Later a notice says that raiders took it before", "First missing, then a loss of 70 cr on its own day. Nothing is open",
     {"equity:opening": -140_00, "asset:plant": 70_00, "expense:loss:raid": 70_00},
     start(0, plant=[asset(f"hauler-{number}", 70_00, item="hauler", **AURORA) for number in (1, 2)]),
     ("count", {"goods": [good("hauler", seen, lot=f"hauler-{number}", **AURORA) for number, seen in ((1, 1), (2, 0))]}, {}, {"t": 3 * DAY}),
     ("lose", {"cause": "raid", "plant": [asset("hauler-2")]}, AURORA, {"t": 2 * DAY, "known": 4 * DAY}),
     then={3 * DAY: {"equity:opening": -140_00, "asset:plant": 70_00, "equity:unidentified:missing": 70_00}})

case("203", "203-given-up", "2 of 5 ore are missing. Lantern gives up the search, and then finds the receipt of the pilot who used one", "Shrinkage 2 at first. In the end 1 used, 1 given up",
     {"equity:opening": -5_00, "asset:stock": 3_00, "expense:supplies": 1_00, "expense:shrinkage": 1_00, "item:ore out:missing": 0, "item:ore out:lost": 1},
     start(0, [good("ore", 5, 5_00, **AURORA)]),
     ("count", {"goods": [good("ore", 3)]}, AURORA, {"t": 2 * DAY}),
     ("gap", {"how": "given-up", "goods": [good("ore", None)]}, AURORA, {"t": 3 * DAY}),
     ("use", {"goods": [good("ore", 1)], "into": [line("supplies")]}, AURORA, {"t": DAY, "known": 4 * DAY}),
     then={3 * DAY: {"equity:opening": -5_00, "asset:stock": 3_00, "expense:shrinkage": 2_00}})

case("204", "204-two-mistakes", "A fee was booked with 3 cr and was 2. Another fee of 3 cr was never paid", "The first keeps 3 − 1 = 2. The second comes back",
     {"equity:opening": -100_00, "asset:cash": 98_00, "expense:fee": 2_00},
     start(),
     ("spend", {"by": [cash(3_00)], "into": [line("fee")]}, {"purpose": "sell-plates"}, {"id": "fee-1"}), ("spend", {"by": [cash(3_00)], "into": [line("fee")]}, {"purpose": "smelt"}, {"id": "fee-2"}),
     ("spend", {"by": [cash(2_00)], "into": [line("fee")]}, {"purpose": "sell-plates"}, {"corrects": "fee-1", "revision": 2}), ("void", {}, {}, {"corrects": "fee-2", "revision": 2}))

case("205", "205-one-tick", "The shelf holds 10 units for 100 cr. In one tick 10 more cost 140 cr, and 4 are sold for 80", "All of them cost 240 ÷ 20 = 12. Profit 80 − 48 = 32",
     {"equity:opening": -300_00, "asset:cash": 140_00, "asset:stock": 192_00, "revenue:goods": -80_00, "expense:goods": 48_00},
     start(200_00, [good("water", 10, 100_00, **AURORA)]),
     ("sell", {"goods": [good("water", 4, 80_00)], "by": [cash()]}, VEGA, {"t": DAY}),
     ("buy", {"goods": [good("water", 10)], "by": [cash(140_00)]}, {**AURORA, "party": "kestrel"}, {"t": DAY}))

case("301", "301-bundle", "Vega pays 90 cr for 2 plates and a repair. Alone they would bring 80 and 20 cr", "90 × 80 ÷ 100 = 72 for the plates, 18 for the repair",
     {"equity:opening": -6_00, "asset:cash": 90_00, "revenue:goods": -72_00, "revenue:service:repair": -18_00, "expense:goods": 6_00},
     start(0, [good("plate", 2, 6_00, **AURORA)]),
     ("sell", {"goods": [good("plate", 2, weight="8000")], "services": [line("repair", weight="2000")], "by": [cash(90_00)]}, VEGA))

case("302", "302-buy-order", "An order for 5 ore sets 40 cr aside. 3 come for 24 cr, then it is cancelled", "100 − 24 = 76 cr are free again",
     {"equity:opening": -100_00, "asset:cash": 76_00, "asset:stock": 24_00},
     start(),
     ("begin", {"as": "bid", "cash": [till(40_00)]}, {**FOUNDRY, "lot": "bid-1", "purpose": "sell-plates"}),
     ("buy", {"goods": [good("ore", 3)], "by": [line("escrow", 24_00, lot="bid-1")]}, {**FOUNDRY, "party": "vega"}),
     ("close", {"cash": [till()]}, {"lot": "bid-1"}))

case("302", "302-paid-ahead", "A guest pays 60 cr for a berth of 3 days. One day is over", "60 ÷ 3 = 20 cr earned. The rest is a debt",
     {"equity:opening": -100_00, "asset:cash": 160_00, "liability:unearned": -40_00, "revenue:service:berth": -20_00},
     start(),
     ("collect", {"from": [line("unearned", lot="berth-1")], "to": [cash(60_00)]}, VEGA),
     ("earn", {"services": [line("berth", 20_00)], "by": [line("unearned", lot="berth-1")]}, VEGA))

case("303", "303-landed-cost", "10 ore for 30 cr, a fee of 1 and a tax of 2", "30 + 1 + 2 = 33 cr of stock. No cost yet",
     {"equity:opening": -100_00, "asset:cash": 67_00, "asset:stock": 33_00},
     start(), ("buy", {"goods": [good("ore", 10)], "charges": [line("fee", 1_00), line("tax", 2_00)], "by": [cash(33_00)]}, {**FOUNDRY, "party": "vega"}))

case("303", "303-swap", "2 plates that cost 6 cr and 4 cr on top go to Vega for 5 lamps", "The lamps cost 6 + 4 = 10. A swap earns nothing",
     {"equity:opening": -106_00, "asset:cash": 96_00, "asset:stock item=lamp": 10_00},
     start(goods=[good("plate", 2, 6_00, **AURORA)]),
     ("buy", {"goods": [good("lamp", 5)], "give": [good("plate", 2)], "by": [cash(4_00)]}, VEGA))

case("303", "303-old-stock", "Nobody knows what 10 lamps and 10 relics cost. The lamps would bring 8 cr each. 5 of each are sold for 100 cr", "Cost of the lamps 5 × 8 = 40. The relics are unpriced, so the profit is 200 − 40 = 160 at most",
     {"equity:opening": -80_00, "asset:cash": 200_00, "asset:stock item=lamp": 40_00, "revenue:goods": -200_00, "expense:goods": 40_00, "unpriced:relic out:sold": 5, "unpriced:relic held:free": 5},
     ("open", {"goods": [good("lamp", 10, 80_00)], "basis": "estimated", "note": "The best bid of the day, less a fifth"}, AURORA, {"t": 0}),
     ("open", {"goods": [good("relic", 10)]}, AURORA, {"t": 0}),
     ("sell", {"goods": [good("lamp", 5, 100_00), good("relic", 5, 100_00)], "by": [cash()]}, VEGA))

case("304", "304-mining", "A trip burns 12 cr of fuel. 20 ore land first, 10 are still on board. They bring 20 gas with them", "12 × 20 ÷ 40 = 6 for the first 20. 10 + 10 of the rest get 3 each",
     {"equity:opening": -12_00, "asset:stock item=ore": 9_00, "asset:stock item=gas": 3_00},
     start(0, [good("fuel", 4, 12_00, **QUARRY)]),
     ("begin", {"as": "run"}, {**QUARRY, "lot": "trip-1", "purpose": "bring-ore"}),
     ("use", {"goods": [good("fuel", 4)], "into": [into("trip-1", "fuel")]}, QUARRY),
     ("yield", {"goods": [good("ore", 20)], "to": FOUNDRY, "left": "20"}, {"lot": "trip-1"}),
     ("yield", {"goods": [good("ore", 10), good("gas", 10)], "to": FOUNDRY, "final": True}, {"lot": "trip-1"}))

case("304", "304-by-worth", "A trip for 12 cr brings 20 gravel that bring 1 cr each and 2 pearls that bring 20 cr each", "By worth and not by units: 12 × 20 ÷ 60 = 4 and 8",
     {"equity:opening": -100_00, "asset:cash": 88_00, "asset:stock item=gravel": 4_00, "asset:stock item=pearl": 8_00},
     start(),
     ("begin", {"as": "run"}, {**QUARRY, "lot": "trip-1", "purpose": "bring-ore"}),
     ("spend", {"by": [cash(12_00)], "into": [into("trip-1", "fee:toll")]}),
     ("yield", {"goods": [good("gravel", 20, weight="2000"), good("pearl", 2, weight="4000")], "to": FOUNDRY, "final": True}, {"lot": "trip-1"}))

case("304", "304-loot", "5 scrap from a wreck and a gift of 2 lamps are sold for 30 cr", "They cost nothing. Profit 30 − 0 = 30, and no doubt about it",
     {"asset:cash": 30_00, "revenue:goods": -30_00, "unpriced:scrap out:sold": 0},
     ("gain", {"how": "looted", "goods": [good("scrap", 5)]}, AURORA), ("gain", {"how": "given", "goods": [good("lamp", 2)]}, {**AURORA, "party": "vega"}),
     ("sell", {"goods": [good("scrap", 5, 10_00), good("lamp", 2, 20_00)], "by": [cash()]}, VEGA))

case("305", "305-waste", "A smelter makes 8 plates from ore for 48 cr and spoils ore for 6 cr", "Plates 48 − 6 = 42, waste 6",
     {"equity:opening": -48_00, "asset:stock": 42_00, "expense:waste": 6_00},
     start(0, [good("ore", 16, 48_00, **FOUNDRY)]),
     ("begin", {"as": "job", "goods": [good("ore", 16)]}, {**FOUNDRY, "lot": "smelt-1", "purpose": "smelt"}),
     ("yield", {"used": [good("ore", 16)], "goods": [good("plate", 8)], "into": [line("waste", 6_00)], "final": True}, {**FOUNDRY, "lot": "smelt-1", "purpose": "smelt"}))

case("305", "305-unpriced-input", "10 crystals, of which 3 have no cost, and 10 plates, of which 1 has none, become 20 lamps in two halves", "The lamps cost 7 + 18 = 25. The worst part counts: 20 × 3 ÷ 10 = 6 of them are unpriced",
     {"equity:opening": -25_00, "asset:stock": 25_00, "unpriced:lamp held:free": 6},
     start(0, [good("crystal", 7, 7_00, **FOUNDRY), good("plate", 9, 18_00, **FOUNDRY)]),
     ("open", {"goods": [good("crystal", 3), good("plate", 1)]}, FOUNDRY, {"t": 0}),
     ("begin", {"as": "job", "goods": [good("crystal", 10), good("plate", 10)]}, {**FOUNDRY, "lot": "lamps-1", "purpose": "smelt"}),
     ("yield", {"used": [good("crystal", 10), good("plate", 10)], "goods": [good("lamp", 10)], "left": "10"}, {**FOUNDRY, "lot": "lamps-1"}),
     ("yield", {"goods": [good("lamp", 10)], "final": True}, {**FOUNDRY, "lot": "lamps-1"}))

case("305", "305-cancelled", "A job took 10 ore for 10 cr and a fee of 2 cr. It has used 4 ore when it is cancelled", "6 ore for 6 cr come back. Waste 4 + 2 = 6",
     {"equity:opening": -110_00, "asset:cash": 98_00, "asset:stock": 6_00, "expense:waste": 6_00},
     start(goods=[good("ore", 10, 10_00, **FOUNDRY)]),
     ("begin", {"as": "job", "goods": [good("ore", 10)]}, {**FOUNDRY, "lot": "smelt-1", "purpose": "smelt"}),
     ("spend", {"by": [cash(2_00)], "into": [into("smelt-1", "fee")]}),
     ("use", {"goods": [good("ore", 4)], "from": {"lot": "smelt-1"}}, {**FOUNDRY, "lot": "smelt-1"}),
     ("close", {"to": FOUNDRY, "into": [line("waste")]}, {**FOUNDRY, "lot": "smelt-1", "purpose": "smelt"}))

case("306", "306-write-down", "10 old plates cost 30 cr and will only bring 10. A relic cost 2 cr and will bring nothing. Then 5 plates are sold for 8 cr", "Written down 30 − 10 = 20 and 2 − 0 = 2. Profit 8 − 5 = 3",
     {"equity:opening": -32_00, "asset:cash": 8_00, "asset:stock": 5_00, "expense:impairment:old": 22_00, "revenue:goods": -8_00, "expense:goods": 5_00},
     start(0, [good("plate", 10, 30_00, **AURORA), good("relic", 1, 2_00, **AURORA)]),
     ("impair", {"cause": "old", "goods": [good("plate", 10, 20_00), good("relic", 1, 2_00)]}, AURORA),
     ("sell", {"goods": [good("plate", 5, 8_00)], "by": [cash()]}, VEGA))

case("307", "307-built", "A yard builds a hauler from plates for 40 cr and takes 10 cr", "40 + 10 = 50 cr. No cost before it is sold, lost or written down",
     {"equity:opening": -140_00, "asset:cash": 90_00, "asset:plant": 50_00, "item:hauler held:service": 1},
     start(goods=[good("plate", 10, 40_00, **FOUNDRY)]),
     ("begin", {"as": "build", "goods": [good("plate", 10)], "makes": [good("hauler", 1)]}, {**FOUNDRY, "lot": "hull-1", "purpose": "fleet"}),
     ("spend", {"by": [cash(10_00)], "into": [into("hull-1", "labor")]}, {"party": "yard"}),
     ("yield", {"used": [good("plate", 10)], "plant": [asset("hauler-1", item="hauler")], "final": True}, {**FOUNDRY, "lot": "hull-1"}))

case("307", "307-modules", "Two scanners of 5 cr are fitted to a hauler of 70 cr. One is taken out. The ship is sold for 80 cr", "The ship cost 70 + 5 = 75. Gain 80 − 75 = 5. One scanner is back on the shelf",
     {"equity:opening": -80_00, "asset:cash": 80_00, "asset:stock": 5_00, "revenue:gain": -5_00, "item:scanner held:free": 1, "item:scanner out:sold": 1, "item:hauler out:sold": 1},
     start(0, [good("scanner", 2, 10_00, **AURORA)], [asset("hauler-1", 70_00, item="hauler", **AURORA)]),
     ("move", {"goods": [good("scanner", 2)], "from": AURORA, "to": {"lot": "hauler-1"}}), ("move", {"goods": [good("scanner", 1)], "from": {"lot": "hauler-1"}, "to": AURORA}),
     ("sell", {"plant": [asset("hauler-1", 80_00)], "by": [cash()]}, VEGA))

case("307", "307-scrapped", "A smelter of 40 cr is taken apart. It gives 5 plates that will bring 25 cr", "The plates cost 25, the rest is a loss: 40 − 25 = 15",
     {"equity:opening": -40_00, "asset:stock": 25_00, "expense:impairment:disposal": 15_00, "item:smelter out:spent": 1, "item:plate in:salvaged": -5},
     start(0, plant=[asset("smelter-1", 40_00, item="smelter", **FOUNDRY)]),
     ("yield", {"goods": [good("plate", 5)], "into": [line("disposal", 15_00)], "to": FOUNDRY, "final": True}, {**FOUNDRY, "lot": "smelter-1"}))

case("308", "308-own-trip", "A hauler takes 10 plates for 30 cr to Aurora and burns 10 cr of fuel. 4 are sold for 40 cr", "(30 + 10) ÷ 10 = 4 cr each. Profit 40 − 16 = 24",
     {"equity:opening": -110_00, "asset:cash": 40_00, "asset:stock": 24_00, "asset:plant": 70_00, "revenue:goods": -40_00, "expense:goods": 16_00},
     start(0, [good("plate", 10, 30_00, **FOUNDRY), good("fuel", 2, 10_00, **FOUNDRY)], [asset("hauler-1", 70_00, item="hauler", **FOUNDRY)]),
     ("begin", {"as": "run", "with": "hauler-1", "goods": [good("plate", 10)]}, {**FOUNDRY, "lot": "trip-1", "purpose": "sell-plates"}),
     ("use", {"goods": [good("fuel", 2)], "into": [into("trip-1", "fuel")]}, FOUNDRY),
     ("yield", {"how": "landed", "goods": [good("plate", 10)], "to": AURORA, "final": True}, {"lot": "trip-1"}),
     ("sell", {"goods": [good("plate", 4, 40_00)], "by": [cash()]}, VEGA))

case("308", "308-carrier", "Kestrel carries 10 plates for 30 cr and takes 8 cr of freight. 2 plates are lost, and Kestrel owes 12 cr for them", "Lost 30 × 2 ÷ 10 = 6. The other 8 cost 24 + 8 = 32. Recovered 12",
     {"equity:opening": -130_00, "asset:cash": 92_00, "asset:receivable": 12_00, "asset:stock": 32_00, "expense:loss:carrier": 6_00, "revenue:recovery": -12_00},
     start(goods=[good("plate", 10, 30_00, **FOUNDRY)]),
     ("begin", {"as": "parcel", "goods": [good("plate", 10)]}, {**FOUNDRY, "lot": "parcel-1", "party": "kestrel"}),
     ("spend", {"by": [cash(8_00)], "into": [into("parcel-1", "freight")]}, {"party": "kestrel"}),
     ("lose", {"cause": "carrier", "goods": [good("plate", 2)], "from": {"lot": "parcel-1"}}),
     ("apply", {"from": [line("recovery", 12_00)], "to": [line("receivable", lot="claim-1")]}, {"party": "kestrel"}),
     ("yield", {"how": "landed", "goods": [good("plate", 8)], "to": AURORA, "final": True}, {"lot": "parcel-1"}))

case("309", "309-raid", "Raiders take a hauler of 70 cr with 10 plates for 30 cr on board. The insurance cost 6 cr. Lantern asks it for 60 and gets 50 so far", "Lost 70 + 30 = 100, insurance 6, recovered 50. A note says that 60 − 50 = 10 are still claimed",
     {"equity:opening": -200_00, "asset:cash": 144_00, "expense:loss:raid item=hauler": 70_00, "expense:loss:raid item=plate": 30_00, "expense:premium": 6_00, "revenue:recovery": -50_00, "cr memo:claimed": 10_00},
     start(goods=[good("plate", 10, 30_00, **FOUNDRY)], plant=[asset("hauler-1", 70_00, item="hauler", **FOUNDRY)]),
     ("begin", {"as": "prepaid", "cash": [till(6_00)], "dueMs": str(30 * DAY)}, {"lot": "cover-1", "party": "insurer"}),
     ("begin", {"as": "run", "with": "hauler-1", "goods": [good("plate", 10)]}, {**FOUNDRY, "lot": "trip-1", "purpose": "sell-plates"}),
     ("lose", {"cause": "raid", "goods": [good("plate", 10, lot="trip-1")], "plant": [asset("hauler-1")]}, {"purpose": "sell-plates"}),
     ("close", {}, {"lot": "trip-1"}), ("close", {"into": [line("premium")]}, {"lot": "cover-1"}),
     ("begin", {"as": "claim", "claimed": "6000"}, {"lot": "claim-1", "party": "insurer"}),
     ("collect", {"from": [line("recovery")], "to": [cash(50_00)]}, {"lot": "claim-1", "party": "insurer"}))

case("310", "310-loan", "Lantern borrows 70 cr, pays 3 of interest and 20 back", "Only the 3 cr are a cost. Still owed 70 − 20 = 50",
     {"equity:opening": -100_00, "asset:cash": 147_00, "liability:borrowed": -50_00, "expense:interest": 3_00},
     start(),
     ("collect", {"from": [line("borrowed", lot="loan-1", dueMs=str(90 * DAY))], "to": [cash(70_00)]}, {"party": "bank"}),
     ("spend", {"by": [cash(3_00)], "into": [line("interest", lot="loan-1")]}, {"party": "bank"}),
     ("pay", {"from": [cash(20_00)], "to": [line("borrowed", lot="loan-1")]}, {"party": "bank"}))

case("313", "313-permit", "A permit costs 10 cr for 10 days. It becomes a cost evenly, on day 3 and at its end", "10 × 3 ÷ 10 = 3, then 7",
     {"equity:opening": -100_00, "asset:cash": 90_00, "expense:fee": 10_00},
     start(),
     ("begin", {"as": "right", "cash": [till(10_00)], "dueMs": str(11 * DAY)}, {"lot": "permit-1", "party": "empire"}, {"t": DAY}),
     *(("spend", {"by": [line("right", lot="permit-1")], "into": [line("fee")]}, {"party": "empire"}, {"t": day * DAY}) for day in (4, 12)),
     then={4 * DAY: {"equity:opening": -100_00, "asset:cash": 90_00, "asset:right": 7_00, "expense:fee": 3_00}})

case("314", "314-rent", "A rent of 7 cr for the week is owed on day 7 and paid on day 9", "A cost of day 7. Nothing is owed after day 9",
     {"equity:opening": -100_00, "asset:cash": 93_00, "expense:upkeep": 7_00, "clock memo:due": 0},
     start(),
     ("spend", {"by": [line("payable", 7_00, lot="rent-1", dueMs=str(9 * DAY))], "into": [line("upkeep")]}, {**AURORA, "party": "yard"}, {"t": 7 * DAY}),
     ("pay", {"from": [cash(7_00)], "to": [line("payable", lot="rent-1")]}, {"party": "yard"}, {"t": 9 * DAY}),
     then={7 * DAY: {"equity:opening": -100_00, "asset:cash": 100_00, "liability:payable": -7_00, "expense:upkeep": 7_00, "clock memo:due": 9 * DAY}})

case("316", "316-promise", "Lantern promises to buy water for 100 cr, and later for only 60. It carries a package, and losing that would cost 300 cr", "No debt. Two notes: 60 promised, 300 at risk",
     {"equity:opening": -100_00, "asset:cash": 100_00, "cr memo:committed": 60_00, "cr memo:exposed": 300_00},
     start(),
     ("begin", {"as": "contract", "committed": "10000"}, {**AURORA, "lot": "contract-1", "party": "kestrel"}),
     ("begin", {"as": "custody", "goods": [good("package", 1)], "exposed": "30000"}, {**AURORA, "lot": "package-1", "party": "kestrel"}),
     ("amend", {"committed": "6000"}, {"lot": "contract-1"}))

case("317", "317-own-hands", "`pilot-1` hands 5 plates for 15 cr to `pilot-2`, who gives 20 cr back", "No sale and no profit. 20 cr and 5 plates change their place",
     {"equity:opening": -35_00, "asset:cash place=wallet:pilot-1": 20_00, "asset:cash place=wallet:pilot-2": 0, "asset:stock place=hold:pilot-2": 15_00},
     ("open", {"balances": [cash(20_00, "wallet:pilot-2")], "goods": [good("plate", 5, 15_00, place="hold:pilot-1")]}, {}, {"t": 0}),
     ("move", {"goods": [good("plate", 5)], "from": {"place": "hold:pilot-1"}, "to": {"place": "hold:pilot-2"}}),
     ("move", {"cash": [till(20_00, "wallet:pilot-2")], "to": {"place": "wallet:pilot-1"}}))

case("902", "902-shares", "Vega pays 50 cr for 100 shares of Lantern. Later 20 cr are declared for the holders", "Paid in, never earned. A debt of 20 from the day it is declared",
     {"equity:opening": -100_00, "asset:cash": 150_00, "equity:contributed": -50_00, "equity:distributed": 20_00, "liability:declared": -20_00, "share:lantern holder:register party=vega": 100, "share:lantern holder:outstanding": -100},
     start(),
     ("collect", {"from": [line("contributed", 50_00)], "to": [cash()]}, {"party": "vega"}),
     ("post", {"moves": [{"unit": "share:lantern", "amount": "100", "from": {"account": "holder:outstanding"}, "to": {"account": "holder:register", "party": "vega"}}]}, {"lot": "lantern"}),
     ("apply", {"from": [line("declared", 20_00, lot="payout-1")], "to": [line("distributed")]}, {"party": "vega"}))

case("1001", "1001-goal", "`guest-water` wants guests. 4 come and drink water for 4 cr", "4 guests reached, at a cost of 4 cr. A goal earns nothing",
     {"equity:opening": -10_00, "asset:stock": 6_00, "expense:supplies purpose=guest-water": 4_00, "metric:guests outcome:achieved purpose=guest-water": 4},
     start(0, [good("water", 10, 10_00, **AURORA)]),
     ("use", {"goods": [good("water", 4)], "into": [line("supplies")]}, {**AURORA, "purpose": "guest-water"}),
     ("achieve", {"results": [{"metric": "guests", "amount": "4"}]}, {**AURORA, "purpose": "guest-water"}))
