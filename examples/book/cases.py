"""The worked examples of the standard as events, with every balance worked out by hand from the rule."""

from say import asset, cash, good, into, life, line, till

CASES = []
AURORA, FOUNDRY, QUARRY, HOLD = {"place": "aurora"}, {"place": "foundry"}, {"place": "quarry"}, {"place": "hold:pilot-1"}


def case(rule, file, story, shows, cells, *events, then=None):
    CASES.append({"rule": rule, "file": file, "story": story, "shows": shows, "cells": cells, "events": list(events), "then": then or {}})


def start(amount=100_00, goods=(), plant=()):
    return ("open", {"balances": [cash(amount)], **({"goods": list(goods)} if goods else {}), **({"plant": list(plant)} if plant else {})}, {}, {"t": 0})


case("101", "101-leaver", "`pilot-3` leaves with a ship carried at 80 cr and 12 cr of cash", "Distribution 80 + 12 = 92 cr, result 0",
     {"cr equity:opening": -180_00, "cr asset:cash place=treasury": 88_00, "cr equity:distributed party=pilot-3": 92_00},
     start(100_00, plant=[asset("ship-3", 80_00, item="scout", **AURORA)]),
     ("close", {"into": [line("distributed")]}, {"lot": "ship-3", "party": "pilot-3"}),
     ("pay", {"from": [cash()], "to": [line("distributed", 12_00)]}, {"party": "pilot-3"}))

case("101", "101-the-end", "Lantern ends with 90 cr and a workshop carried at 40 cr. The station takes the workshop, three members share the cash", "Loss 40, distributed 3 × 30 = 90, left 130 − 40 − 90 = 0",
     {"cr equity:opening": -130_00, "cr expense:loss:given-up place=aurora item=workshop lot=workshop-1": 40_00,
      "cr equity:distributed party=pilot-1": 30_00, "cr equity:distributed party=pilot-2": 30_00, "cr equity:distributed party=pilot-3": 30_00},
     start(90_00, plant=[asset("workshop-1", 40_00, item="workshop", **AURORA)]),
     ("lose", {"cause": "given-up", "plant": [asset("workshop-1")]}, AURORA),
     ("pay", {"from": [cash()], "to": [line("distributed", 30_00, party=f"pilot-{n}") for n in (1, 2, 3)]}))

case("102", "102-locker", "20 plates that cost 30 cr lie in the locker of `pilot-5`, who is outside", "Stock 30 cr: 0 free, 30 with others",
     {"cr equity:opening": -130_00, "cr asset:cash place=treasury": 100_00, "cr asset:stock place=borealis item=plate lot=locker-5": 30_00,
      "item:plate in:opening place=borealis": -20, "item:plate held:away place=borealis lot=locker-5 party=pilot-5": 20},
     start(goods=[good("plate", 20, 30_00, place="borealis")]),
     ("begin", {"as": "parcel", "goods": [good("plate", 20)], "from": {"place": "borealis"}}, {"place": "borealis", "lot": "locker-5", "party": "pilot-5"}))

case("103.1", "103-recipe", "Three ore at 30 cr and fuel for 6 cr become one plate", "3 ore made into something, 1 plate made, cost 30 + 6 = 36 cr",
     {"cr equity:opening": -136_00, "cr asset:cash place=treasury": 100_00, "cr asset:stock place=foundry item=plate": 36_00,
      "item:ore in:opening place=foundry": -3, "item:ore out:spent place=foundry lot=job-1": 3,
      "item:plate in:made place=foundry lot=job-1": -1, "item:plate held:free place=foundry": 1},
     start(goods=[good("ore", 3, 30_00, **FOUNDRY), good("fuel", 2, 6_00, **FOUNDRY)]),
     ("begin", {"as": "job", "goods": [good("ore", 3), good("fuel", 2)], "from": FOUNDRY}, {**FOUNDRY, "lot": "job-1"}),
     ("yield", {"used": [good("ore", 3), good("fuel", 2)], "goods": [good("plate", 1)], "final": True}, {"lot": "job-1"}))

case("103.2", "103-rounding", "10.05 cr are shared over the weights 6, 1, 1 and 2", "6.03, 1.01, 1.00 and 2.01 cr. Together 10.05",
     {"cr equity:opening": -100_00, "cr asset:cash place=treasury": 89_95, "cr expense:upkeep purpose=trade": 6_03,
      "cr expense:upkeep purpose=mining": 1_01, "cr expense:upkeep purpose=refining": 1_00, "cr expense:upkeep purpose=haul": 2_01},
     start(), ("spend", {"by": [cash(10_05)], "into": [
         line("upkeep", purpose="trade", weight="6"), line("upkeep", purpose="mining", weight="1"),
         line("upkeep", purpose="refining", weight="1"), line("upkeep", purpose="haul", weight="2")]}))

case("103.2", "103-two-units", "Two units cost 5 centi-cr and leave one after the other", "3 leave first, then 2",
     {"cr equity:opening": -100_05, "cr asset:cash place=treasury": 100_00, "cr expense:supplies place=aurora item=water purpose=guest-water": 3,
      "cr expense:supplies place=aurora item=water purpose=haul": 2},
     start(goods=[good("water", 2, 5, **AURORA)]),
     ("use", {"goods": [good("water", 1)], "into": [line("supplies")]}, {**AURORA, "purpose": "guest-water"}),
     ("use", {"goods": [good("water", 1)], "into": [line("supplies")]}, {**AURORA, "purpose": "haul"}))

case("103.2", "103-kinds-of-cost", "A trip costs 3 centi-cr of fuel and 3 of fees. Half of the ore it brings has landed", "It takes 6 ÷ 2 = 3 centi-cr: 2 of the fees, which come first by name, and 1 of the fuel",
     {"cr equity:opening": -100_03, "cr asset:cash place=treasury": 99_97, "cr asset:stock place=foundry item=ore": 3,
      "cr asset:wip:fee place=quarry lot=trip-1": 1, "cr asset:wip:fuel place=quarry lot=trip-1": 2},
     start(goods=[good("fuel", 1, 3, **QUARRY)]),
     ("begin", {"as": "run"}, {**QUARRY, "lot": "trip-1", "purpose": "mining"}),
     ("use", {"goods": [good("fuel", 1)], "from": QUARRY, "into": [into("trip-1", "fuel")]}),
     ("spend", {"by": [cash(3)], "into": [into("trip-1", "fee")]}),
     ("yield", {"goods": [good("ore", 1)], "to": FOUNDRY, "left": "1"}, {"lot": "trip-1"}))

case("105", "105-hundred-credits", "100 cr reach the treasury from five sources", "Revenue 52, support 5, debt 20, own transfer 15, unexplained 8",
     {"cr equity:opening": -15_00, "cr asset:cash place=treasury": 100_00, "cr revenue:service:guest place=aurora purpose=guest-water party=guests": -52_00,
      "cr revenue:support party=reserve": -5_00, "cr liability:borrowed lot=loan-1 party=vega": -20_00, "cr equity:unidentified place=treasury": -8_00},
     ("open", {"balances": [cash(15_00, "wallet:pilot-1")]}, {}, {"t": 0}),
     ("earn", {"services": [line("guest")], "by": [cash(52_00)]}, {**AURORA, "purpose": "guest-water", "party": "guests"}),
     ("collect", {"from": [line("support")], "to": [cash(5_00)]}, {"party": "reserve"}),
     ("collect", {"from": [line("borrowed", lot="loan-1")], "to": [cash(20_00)]}, {"party": "vega"}),
     ("move", {"cash": [till(15_00, "wallet:pilot-1")], "to": {"place": "treasury"}}),
     ("gap", {"how": "found", "cash": [till(8_00)]}))

case("106", "106-sale", "Four units that cost 10 cr each are sold at 15 cr with a fee of 2 cr", "Profit 60 − 40 − 2 = 18 cr, cash +58",
     {"cr equity:opening": -200_00, "cr asset:cash place=treasury": 158_00, "cr asset:stock place=aurora item=water": 60_00,
      "cr revenue:goods place=aurora item=water party=vega": -60_00, "cr expense:goods place=aurora item=water party=vega": 40_00,
      "cr expense:fee place=aurora party=vega": 2_00},
     start(goods=[good("water", 10, 100_00, **AURORA)]),
     ("sell", {"goods": [good("water", 4, 60_00)], "charges": [line("fee", 2_00)], "by": [cash()]}, {**AURORA, "party": "vega"}))

case("201", "201-uncertain", "The server does not say whether Vega bought 4 water for 60 cr", "Nothing booked, one open line until a record settles it",
     {"cr equity:opening": -200_00, "cr asset:cash place=treasury": 100_00, "cr asset:stock place=aurora item=water": 100_00,
      "count memo:open:uncertain place=aurora lot=sale purpose=trade party=vega": 1, "count memo:contra lot=sale": -1},
     start(goods=[good("water", 10, 100_00, **AURORA)]),
     ("sell", {"goods": [good("water", 4, 60_00)], "by": [cash()], "basis": "uncertain"}, {**AURORA, "purpose": "trade", "party": "vega"}, {"id": "sale"}))

case("201", "201-two-records", "10 water that cost 50 cr are sold. The wallet shows 90 cr for them, the public list of fills 100 cr", "Sales 90, which both records support. The other 10 are one open line until somebody finds out",
     {"cr equity:opening": -150_00, "cr asset:cash place=treasury": 190_00, "cr revenue:goods place=aurora item=water party=vega": -90_00,
      "cr expense:goods place=aurora item=water party=vega": 50_00,
      "count memo:open:uncertain lot=the-rest party=vega": 1, "count memo:contra lot=the-rest": -1},
     start(goods=[good("water", 10, 50_00, **AURORA)]),
     ("sell", {"goods": [good("water", 10, 90_00)], "by": [cash()]}, {**AURORA, "party": "vega"}, {"evidence": ["wallet-log-7", "fill-7"]}),
     ("collect", {"from": [line("receivable", 10_00)], "to": [cash()], "basis": "uncertain"}, {"party": "vega"}, {"id": "the-rest", "evidence": ["fill-7"]}))

case("201", "201-summed", "Within one cycle three guests buy one water each for 15 cr. Nothing else touches the tank or the wallet in between", "One entry at the time of the last sale: 3 water, 45 cr, three receipts",
     {"cr equity:opening": -130_00, "cr asset:cash place=treasury": 145_00, "cr asset:stock place=aurora item=water": 21_00,
      "cr revenue:goods place=aurora item=water": -45_00, "cr expense:goods place=aurora item=water": 9_00},
     start(goods=[good("water", 10, 30_00, **AURORA)]),
     ("sell", {"goods": [good("water", 3, 45_00)], "by": [cash()]}, AURORA, {"evidence": ["fill-1", "fill-2", "fill-3"]}))

case("202", "202-no-time", "A receipt says that Vega paid 60 cr for 4 water. It does not say when", "An entry without a time, listed and in no total",
     {"cr equity:opening": -200_00, "cr asset:cash place=treasury": 100_00, "cr asset:stock place=aurora item=water": 100_00},
     start(goods=[good("water", 10, 100_00, **AURORA)]),
     ("sell", {"goods": [good("water", 4, 60_00)], "by": [cash()]}, {**AURORA, "purpose": "trade", "party": "vega"}, {"timeless": True}))

case("203", "203-explained-in-part", "On day 2 the treasury is 100 cr too high. On day 5 a sale of 62 cr from day 2 turns up", "62 cr of sales on day 2, 100 − 62 = 38 cr still open",
     {"cr equity:opening": -110_00, "cr asset:cash place=treasury": 200_00, "cr equity:unidentified place=treasury": -38_00,
      "cr revenue:goods place=aurora item=water party=vega": -62_00, "cr expense:goods place=aurora item=water party=vega": 10_00},
     start(goods=[good("water", 1, 10_00, **AURORA)]),
     ("gap", {"how": "found", "cash": [till(100_00)]}, {}, {"id": "surplus", "t": 172_800_000}),
     ("sell", {"goods": [good("water", 1, 62_00)], "by": [line("gap", of="surplus", place="treasury")]}, {**AURORA, "party": "vega"}, {"t": 172_800_000, "known": 432_000_000}))

case("203", "203-up-and-down", "The treasury rises 100 cr and later falls 100 cr, without explanation", "Net 0, and two open lines: 100 + 100 = 200 cr",
     {"cr equity:opening": -100_00, "cr asset:cash place=treasury": 100_00},
     start(), ("gap", {"how": "found", "cash": [till(100_00)]}, {}, {"id": "rise"}), ("gap", {"how": "missing", "cash": [till(100_00)]}, {}, {"id": "fall"}))

case("203", "203-shortage", "The books hold 3 ore and 5 are sold for 10 cr", "2 ore found, unpriced, at that moment. The sale goes on",
     {"cr equity:opening": -106_00, "cr asset:cash place=treasury": 110_00, "cr revenue:goods place=aurora item=ore party=vega": -10_00,
      "cr expense:goods place=aurora item=ore party=vega": 6_00, "item:ore in:opening place=aurora": -3, "item:ore in:found place=aurora": -2,
      "item:ore out:sold place=aurora party=vega": 5, "unpriced:ore in:found place=aurora": -2, "unpriced:ore out:sold place=aurora party=vega": 2},
     start(goods=[good("ore", 3, 6_00, **AURORA)]), ("sell", {"goods": [good("ore", 5, 10_00)], "by": [cash()]}, {**AURORA, "party": "vega"}))

case("203", "203-first-look", "On day 3 somebody reads a store at Borealis that was ours all along. It holds 40 water, and 10 of them were bought on day 2", "It opened with 40 − 10 = 30 water, unpriced. No income",
     {"cr equity:opening": -200_00, "cr asset:cash place=treasury": 100_00, "cr asset:stock place=borealis item=water": 100_00,
      "item:water in:opening place=borealis": -30, "item:water in:bought place=borealis": -10, "item:water held:free place=borealis": 40,
      "unpriced:water in:opening place=borealis": -30, "unpriced:water held:free place=borealis": 30},
     start(200_00),
     ("buy", {"goods": [good("water", 10, 100_00)], "by": [cash()]}, {"place": "borealis"}, {"t": 172_800_000}),
     ("open", {"goods": [good("water", 30, None)]}, {"place": "borealis"}, {"t": 0, "known": 259_200_000}),
     ("count", {"goods": [good("water", 40)]}, {"place": "borealis"}, {"t": 259_200_000}))

case("203", "203-late-receipt", "On day 4 somebody counts 90 cr, and the books say 100. On day 5 a receipt turns up for a fee of 10 cr on day 2", "Booked on day 2, so the count agrees: 100 − 10 = 90. Nothing is open",
     {"cr equity:opening": -100_00, "cr asset:cash place=treasury": 90_00, "cr expense:fee": 10_00},
     start(), ("count", {"cash": [till(90_00)]}, {}, {"id": "look", "t": 345_600_000}),
     ("spend", {"by": [cash(10_00)], "into": [line("fee")]}, {}, {"t": 172_800_000, "known": 432_000_000}))

case("203", "203-typed-count", "An officer takes 40 of the 100 cr in the treasury and types a count of 100. No answer of the game stands behind it", "The marks of the count are `asserted`, so the 100 cr were not checked. The game would have said 100 − 40 = 60",
     {"cr equity:opening": -100_00, "cr asset:cash place=treasury": 100_00,
      "count memo:counted place=treasury": 1, "count memo:contra": -1, "cr memo:counted place=treasury": 100_00, "cr memo:contra": -100_00},
     start(), ("count", {"cash": [till(100_00)]}, {}, {"asserted": True}))

case("203", "203-lost-ship", "The books hold three haulers of 80 cr. The game's list names two of them", "240 − 2 × 80 = 80 cr are missing, and stay open until the notice of the loss turns up",
     {"cr equity:opening": -340_00, "cr asset:cash place=treasury": 100_00, "cr asset:plant place=aurora item=hauler lot=hauler-1": 80_00,
      "cr asset:plant place=aurora item=hauler lot=hauler-2": 80_00, "cr equity:unidentified place=aurora item=hauler lot=hauler-3": 80_00},
     start(plant=[asset(f"hauler-{n}", 80_00, item="hauler", **AURORA) for n in (1, 2, 3)]),
     ("count", {"goods": [good("hauler", units, lot=f"hauler-{n}") for n, units in ((1, 1), (2, 1), (3, 0))]}, AURORA))

case("203", "203-ship-notice", "The notice of the loss turns up: raiders took the third hauler the day before the list was read", "The loss of 80 cr stands on its own day. On the day of the list 240 − 80 = 160 cr are in the books, as on the list, and nothing is open",
     {"cr equity:opening": -340_00, "cr asset:cash place=treasury": 100_00, "cr asset:plant place=aurora item=hauler lot=hauler-1": 80_00,
      "cr asset:plant place=aurora item=hauler lot=hauler-2": 80_00, "cr expense:loss:raid place=aurora item=hauler lot=hauler-3": 80_00},
     start(plant=[asset(f"hauler-{n}", 80_00, item="hauler", **AURORA) for n in (1, 2, 3)]),
     ("count", {"goods": [good("hauler", units, lot=f"hauler-{n}") for n, units in ((1, 1), (2, 1), (3, 0))]}, AURORA, {"t": 172_800_000}),
     ("lose", {"cause": "raid", "plant": [asset("hauler-3")]}, {}, {"id": "notice", "t": 86_400_000, "known": 259_200_000}))

case("203", "203-unknown-purse", "On day 3 an officer reads 500 cr in a wallet that the books never named, and says that they were there all along. The log of the game shows 40 cr for the first day", "40 cr complete the opening. 500 − 40 = 460 cr are an open line",
     {"cr equity:opening": -140_00, "cr asset:cash place=treasury": 100_00, "cr asset:cash place=wallet:pilot-1": 500_00, "cr equity:unidentified place=wallet:pilot-1": -460_00},
     start(),
     ("count", {"cash": [till(500_00, "wallet:pilot-1")]}, {}, {"t": 259_200_000}),
     ("open", {"balances": [cash(40_00, "wallet:pilot-1")]}, {}, {"id": "log-1", "t": 0, "known": 259_300_000}))

case("203", "203-ship-nobody-saw", "Lantern sells a hauler for 100 cr. The receipt of its purchase for 80 cr has no time", "The hauler was found at that moment, without a price: 100 − 0 = 100 cr of gain, \"at most\". The receipt is listed and in no total",
     {"cr equity:opening": -100_00, "cr asset:cash place=treasury": 200_00, "cr revenue:gain place=aurora item=hauler lot=ship-1 party=vega": -100_00,
      "item:hauler in:found place=aurora lot=ship-1": -1, "item:hauler out:sold place=aurora lot=ship-1 party=vega": 1,
      "unpriced:hauler in:found place=aurora lot=ship-1": -1, "unpriced:hauler out:sold place=aurora lot=ship-1 party=vega": 1},
     start(), ("buy", {"plant": [asset("ship-1", 80_00, item="hauler")], "by": [cash()]}, {**AURORA, "party": "kestrel"}, {"timeless": True}),
     ("sell", {"plant": [asset("ship-1", 100_00, item="hauler")], "by": [cash()]}, {**AURORA, "party": "vega"}))

case("203", "203-ship-receipt", "On day 4 Lantern sells a hauler for 100 cr, and nobody knows how it came. On day 6 its receipt turns up: 80 cr on day 2", "It was bought and not found: 100 − 80 = 20 cr of gain on day 4",
     {"cr equity:opening": -100_00, "cr asset:cash place=treasury": 120_00, "cr revenue:gain place=aurora item=hauler lot=ship-1 party=vega": -20_00,
      "item:hauler in:bought place=aurora lot=ship-1 party=kestrel": -1, "item:hauler out:sold place=aurora lot=ship-1 party=vega": 1},
     start(), ("sell", {"plant": [asset("ship-1", 100_00, item="hauler")], "by": [cash()]}, {**AURORA, "party": "vega"}, {"t": 345_600_000}),
     ("buy", {"plant": [asset("ship-1", 80_00, item="hauler")], "by": [cash()]}, {**AURORA, "party": "kestrel"}, {"id": "receipt", "t": 172_800_000, "known": 518_400_000}))

JOB = [("begin", {"as": "job", "goods": [good("ore", 10)], "from": FOUNDRY, "makes": [good("plate", 5)]}, {**FOUNDRY, "lot": "job-1"}),
       ("use", {"goods": [good("ore", 4)], "from": {"lot": "job-1"}}, {"lot": "job-1"}), ("spend", {"by": [cash(3_00)], "into": [into("job-1", "fee")]}),
       ("count", {"goods": [good("plate", 0, lot="job-1")]}, {}, {"t": 172_800_000})]

case("203", "203-job-that-is-gone", "A job is to make five plates. It has used four of the ten ore that cost 10 cr, and a fee of 3 cr. The list of the game no longer shows it",
     "The six ore that waited cost 10 × 6 ÷ 10 = 6 cr, the job 4 + 3 = 7 cr. 6 + 7 = 13 cr are missing, and stay open until somebody finds out",
     {"cr equity:opening": -110_00, "cr asset:cash place=treasury": 97_00, "cr equity:unidentified place=foundry item=ore lot=job-1": 6_00,
      "cr equity:unidentified place=foundry item=plate lot=job-1": 7_00},
     start(goods=[good("ore", 10, 10_00, **FOUNDRY)]), *JOB)

case("203", "203-job-had-ended", "The log of the game turns up: the job had given its five plates the day before", "The plates cost 10 + 3 = 13 cr, on their own day. The count agrees, and nothing is open",
     {"cr equity:opening": -110_00, "cr asset:cash place=treasury": 97_00, "cr asset:stock place=foundry item=plate": 13_00},
     start(goods=[good("ore", 10, 10_00, **FOUNDRY)]), *JOB,
     ("yield", {"used": [good("ore", 6)], "goods": [good("plate", 5)], "final": True}, {"lot": "job-1"}, {"id": "log", "t": 86_400_000, "known": 259_200_000}))

case("203", "203-ship-in-the-yard", "A yard builds a hauler from plates for 40 cr and labor for 10 cr. The list of the game shows it, with one hauler still to come", "It is there. 40 + 10 = 50 cr stay under construction",
     {"cr equity:opening": -140_00, "cr asset:cash place=treasury": 90_00, "cr asset:plant:building place=aurora lot=slip-1": 40_00, "cr asset:plant:building:labor place=aurora lot=slip-1": 10_00,
      "item:hauler memo:open:product place=aurora lot=slip-1 purpose=fleet": 1, "item:hauler memo:contra lot=slip-1": -1},
     start(goods=[good("plate", 10, 40_00, **AURORA)]),
     ("begin", {"as": "build", "makes": [good("hauler", 1)]}, {**AURORA, "lot": "slip-1", "purpose": "fleet"}),
     ("use", {"goods": [good("plate", 10)], "from": AURORA, "into": [into("slip-1")]}),
     ("spend", {"by": [cash(10_00)], "into": [into("slip-1", "labor")]}, {"party": "yard"}),
     ("count", {"goods": [good("hauler", 1, lot="slip-1")]}))

case("204", "204-late-receipt", "A week closed with a profit of 12 cr. A fuel receipt of 3 cr for that week arrives", "12 as known then, 12 − 3 = 9 as known now",
     {"cr equity:opening": -140_00, "cr asset:cash place=treasury": 149_00, "cr revenue:service:guest place=aurora party=guests": -52_00,
      "cr expense:supplies place=aurora item=water": 40_00, "cr expense:fuel": 3_00},
     start(goods=[good("water", 4, 40_00, **AURORA)]),
     ("earn", {"services": [line("guest")], "by": [cash(52_00)]}, {**AURORA, "party": "guests"}, {"t": 100_000_000}),
     ("use", {"goods": [good("water", 4)], "into": [line("supplies")]}, AURORA, {"t": 100_000_000}),
     ("spend", {"by": [cash(3_00)], "into": [line("fuel")]}, {}, {"id": "late", "t": 90_000_000, "known": 700_000_000}))

case("204", "204-two-mistakes", "A fee was booked with 3 cr and was in fact 2 cr. Another fee of 3 cr was for a different purpose", "3 − 2 = 1 cr comes back. The other 3 cr come back too, and 3 cr are booked where they belong",
     {"cr equity:opening": -100_00, "cr asset:cash place=treasury": 95_00, "cr expense:fee purpose=trade": 2_00, "cr expense:fee purpose=haul": 3_00},
     start(), ("spend", {"by": [cash(3_00)], "into": [line("fee")]}, {"purpose": "trade"}, {"id": "amount"}),
     ("spend", {"by": [cash(3_00)], "into": [line("fee")]}, {"purpose": "trade"}, {"id": "purpose"}),
     ("spend", {"by": [cash(2_00)], "into": [line("fee")]}, {"purpose": "trade"}, {"id": "amount-2", "revision": 2, "corrects": "amount", "with": "amount", "known": 90_000}),
     ("spend", {"by": [cash(3_00)], "into": [line("fee")]}, {"purpose": "haul"}, {"id": "purpose-2", "revision": 2, "corrects": "purpose", "with": "purpose", "known": 90_000}))

case("204", "204-typed-away", "The shop earns 20 cr. Vega repairs it for 50 cr, payable later. Somebody takes the bill back and shows nothing for it", "The books say +20 cr, and the correction names no receipt. If the bill stands after all, it is 20 − 50 = −30",
     {"cr equity:opening": -100_00, "cr asset:cash place=treasury": 120_00, "cr revenue:service:guest place=aurora party=guests": -20_00},
     start(), ("earn", {"services": [line("guest")], "by": [cash(20_00)]}, {**AURORA, "party": "guests"}),
     ("spend", {"by": [line("payable", 50_00)], "into": [line("upkeep")]}, {**AURORA, "party": "vega", "lot": "bill-1"}, {"id": "bill"}),
     ("void", {}, {}, {"id": "typed", "revision": 2, "corrects": "bill", "with": "bill", "known": 90_000, "asserted": True}))

case("205", "205-one-tick", "In one tick 10 units are bought for 140 cr and 4 are sold. The pool held 10 for 100 cr", "Average 240 ÷ 20 = 12. Cost of sales 48, left 192",
     {"cr equity:opening": -300_00, "cr asset:cash place=treasury": 120_00, "cr asset:stock place=aurora item=water": 192_00,
      "cr revenue:goods place=aurora item=water party=vega": -60_00, "cr expense:goods place=aurora item=water party=vega": 48_00},
     start(200_00, goods=[good("water", 10, 100_00, **AURORA)]),
     ("sell", {"goods": [good("water", 4, 60_00)], "by": [cash()]}, {**AURORA, "party": "vega"}, {"t": 50_000}),
     ("buy", {"goods": [good("water", 10, 140_00)], "by": [cash()]}, AURORA, {"t": 50_000}))

case("207", "207-swap", "A new version swaps an office carried at 900 cr for 600 cr and 40 plates", "The plates cost 900 − 600 = 300 cr",
     {"cr equity:opening": -1000_00, "cr asset:cash place=treasury": 700_00, "cr asset:stock place=aurora item=plate": 300_00},
     start(plant=[asset("office-1", 900_00, item="office", **AURORA)]),
     ("buy", {"goods": [good("plate", 40)], "give": [asset("office-1")], "back": [cash(600_00)]}, AURORA))

case("207", "207-swap-with-a-gift", "The same swap of an office carried at 500 cr", "The plates cost nothing. 600 − 500 = 100 cr are a one-time grant",
     {"cr equity:opening": -600_00, "cr asset:cash place=treasury": 700_00, "cr revenue:grant place=aurora": -100_00,
      "item:plate in:bought place=aurora": -40, "item:plate held:free place=aurora": 40, "item:office in:opening place=aurora": -1,
      "item:office out:sold place=aurora lot=office-1": 1},
     start(plant=[asset("office-1", 500_00, item="office", **AURORA)]),
     ("buy", {"goods": [good("plate", 40)], "give": [asset("office-1")], "back": [cash(600_00)], "by": [line("grant")]}, AURORA))

case("207", "207-half-a-purchase", "Lantern has 100 cr and buys 10 ore for 40 cr. After a restart the 100 cr are back, and the ore is still there", "The ore cost 40 cr. 100 − 60 = 40 cr are a one-time grant",
     {"cr equity:opening": -100_00, "cr asset:cash place=treasury": 100_00, "cr asset:stock place=quarry item=ore": 40_00, "cr revenue:grant": -40_00},
     start(), ("buy", {"goods": [good("ore", 10, 40_00)], "by": [cash()]}, QUARRY),
     ("collect", {"from": [line("grant")], "to": [cash(40_00)]}),
     ("count", {"cash": [till(100_00)]}))

case("301", "301-bundle", "A trip and a meal are sold together for 90 cr. Alone they cost 80 and 20. The meal is served", "Revenue 18, unearned 72",
     {"cr equity:opening": -100_00, "cr asset:cash place=treasury": 190_00, "cr liability:unearned lot=ticket-1 party=guests": -72_00,
      "cr revenue:service:meal lot=ticket-1 party=guests": -18_00},
     start(), ("earn", {"services": [line("unearned", weight="80"), line("meal", weight="20")], "by": [cash(90_00)]}, {"lot": "ticket-1", "party": "guests"}))

case("302", "302-buy-order", "A buy order for 4 water at 10 cr with a fee of 1 % fills 2 at 9 cr", "Paid 18.18, back 2.02, still set aside 20.20",
     {"cr equity:opening": -100_00, "cr asset:cash place=treasury": 61_62, "cr asset:restricted place=aurora lot=bid-1": 20_20, "cr asset:stock place=aurora item=water": 18_18},
     start(), ("begin", {"as": "bid", "cash": [till(40_40)]}, {**AURORA, "lot": "bid-1"}),
     ("buy", {"goods": [good("water", 2, 18_00)], "charges": [line("fee", 18)], "by": [line("escrow", 20_20)], "back": [cash(2_02)]}, {"lot": "bid-1", "party": "vega"}))

case("302", "302-berth", "Vega pays Lantern 60 cr for a berth at Aurora for 30 days. 10 days pass", "60 × 10 ÷ 30 = 20 are earned, and 60 − 20 = 40 are still owed in time",
     {"cr equity:opening": -100_00, "cr asset:cash place=treasury": 160_00, "cr liability:unearned lot=berth-1 party=vega": -40_00, "cr revenue:service:berth place=aurora party=vega": -20_00,
      "cr memo:life:evenly lot=berth-1": 60_00, "cr memo:contra lot=berth-1": -60_00, "clock memo:due lot=berth-1 party=vega": 2_592_010_000, "clock memo:contra lot=berth-1": -2_592_010_000},
     start(), ("collect", {"from": [line("unearned", lot="berth-1", dueMs="2592010000", evenly="6000")], "to": [cash(60_00)]}, {**AURORA, "party": "vega"}),
     ("earn", {"services": [line("berth")], "by": [line("unearned", 20_00, lot="berth-1")]}, {**AURORA, "party": "vega"}, {"t": 864_010_000}))

case("302", "302-order-that-is-gone", "An officer sets 900 of 1,000 cr aside for a purchase, shows the receipt, cancels the order and takes the credits. The purse agrees with the books. The game lists no open order",
     "The purse was counted: 1,000 - 900 = 100 cr. The order was counted too: 0 of its 900 cr are there",
     {"cr equity:opening": -1000_00, "cr asset:cash place=treasury": 100_00, "cr equity:unidentified place=aurora lot=bid-1": 900_00,
      "count memo:open:bid place=aurora lot=bid-1": 1, "count memo:contra lot=bid-1": -2, "count memo:counted place=aurora lot=bid-1": 1, "count memo:counted place=treasury": 1, "count memo:contra": -1,
      "cr memo:counted place=treasury": 100_00, "cr memo:contra": -100_00},
     start(1000_00), ("begin", {"as": "bid", "cash": [till(900_00)]}, {**AURORA, "lot": "bid-1"}),
     ("count", {"cash": [till(100_00), {"lot": "bid-1", "amount": "0"}]}))

case("303", "303-landed-cost", "10 units for 100 cr, fee 1, tax 3, freight 6", "Cost 100 + 1 + 3 + 6 = 110",
     {"cr equity:opening": -200_00, "cr asset:cash place=treasury": 90_00, "cr asset:stock place=aurora item=water": 110_00},
     start(200_00), ("buy", {"goods": [good("water", 10, 100_00)], "charges": [line("fee", 1_00), line("tax", 3_00), line("freight", 6_00)], "by": [cash()]}, AURORA))

case("303", "303-one-fee", "Ore for 6 cr and gas for 3 cr come with one fee of 0.90 cr", "Ore 0.90 × 6 ÷ 9 = 0.60, gas 0.30",
     {"cr equity:opening": -100_00, "cr asset:cash place=treasury": 90_10, "cr asset:stock place=foundry item=ore": 6_60, "cr asset:stock place=foundry item=gas": 3_30},
     start(), ("buy", {"goods": [good("ore", 3, 6_00), good("gas", 1, 3_00)], "charges": [line("fee", 90)], "by": [cash()]}, FOUNDRY))

case("303", "303-unpriced-pool", "A pool of 10 cost 60 cr and 4 of its units have no price. 5 are sold for 50 cr", "Known cost 30, 2 of the 5 sold are unpriced, 2 stay",
     {"cr equity:opening": -160_00, "cr asset:cash place=treasury": 150_00, "cr asset:stock place=aurora item=ore": 30_00,
      "cr revenue:goods place=aurora item=ore party=vega": -50_00, "cr expense:goods place=aurora item=ore party=vega": 30_00,
      "unpriced:ore in:opening place=aurora": -4, "unpriced:ore held:free place=aurora": 2, "unpriced:ore out:sold place=aurora party=vega": 2},
     start(goods=[good("ore", 6, 60_00, **AURORA), good("ore", 4, None, **AURORA)]),
     ("sell", {"goods": [good("ore", 5, 50_00)], "by": [cash()]}, {**AURORA, "party": "vega"}))

case("303", "303-for-nothing", "Vega lets Lantern have 10 water for 0 cr, and 10 more cost 80 cr. 10 of the 20 are sold for 100 cr", "Known cost 10 × 80 ÷ 20 = 40 cr. 10 × 10 ÷ 20 = 5 of those sold are unpriced, and 5 stay",
     {"cr equity:opening": -100_00, "cr asset:cash place=treasury": 120_00, "cr asset:stock place=aurora item=water": 40_00,
      "cr revenue:goods place=aurora item=water party=kestrel": -100_00, "cr expense:goods place=aurora item=water party=kestrel": 40_00,
      "unpriced:water in:bought place=aurora party=vega": -10, "unpriced:water held:free place=aurora": 5, "unpriced:water out:sold place=aurora party=kestrel": 5},
     start(), ("buy", {"goods": [good("water", 10, 0)]}, {**AURORA, "party": "vega"}),
     ("buy", {"goods": [good("water", 10, 80_00)], "by": [cash()]}, AURORA),
     ("sell", {"goods": [good("water", 10, 100_00)], "by": [cash()]}, {**AURORA, "party": "kestrel"}))

case("303", "303-set-aside", "10 plates that cost 50 cr wait for a contract. 10 more are bought for 150 cr, and 10 are sold for 80 cr", "One pool: 200 × 10 ÷ 20 = 100 cr leave. 80 − 100 = −20, and the 10 that wait cost 100",
     {"cr equity:opening": -250_00, "cr asset:cash place=treasury": 130_00, "cr asset:stock place=aurora item=plate": 100_00,
      "cr revenue:goods place=aurora item=plate party=vega": -80_00, "cr expense:goods place=aurora item=plate party=vega": 100_00,
      "item:plate in:opening place=aurora": -10, "item:plate in:bought place=aurora": -10, "item:plate out:sold place=aurora party=vega": 10,
      "item:plate held:reserved place=aurora lot=contract-1": 10},
     start(200_00, goods=[good("plate", 10, 50_00, **AURORA)]),
     ("begin", {"as": "contract", "goods": [good("plate", 10)], "from": AURORA}, {**AURORA, "lot": "contract-1"}),
     ("buy", {"goods": [good("plate", 10, 150_00)], "by": [cash()]}, AURORA),
     ("sell", {"goods": [good("plate", 10, 80_00)], "by": [cash()]}, {**AURORA, "party": "vega"}))

case("303", "303-barter", "10 ore that cost 40 cr and 10 cr go for 8 plates", "The plates cost 40 + 10 = 50",
     {"cr equity:opening": -140_00, "cr asset:cash place=treasury": 90_00, "cr asset:stock place=foundry item=plate": 50_00},
     start(goods=[good("ore", 10, 40_00, **FOUNDRY)]),
     ("buy", {"goods": [good("plate", 8)], "give": [good("ore", 10)], "by": [cash(10_00)]}, {**FOUNDRY, "party": "vega"}))

case("304", "304-mining", "A trip that cost 50 cr lands 24 ore and 16 gas, without prices", "Ore 50 × 24 ÷ 40 = 30, gas 20",
     {"cr equity:opening": -150_00, "cr asset:cash place=treasury": 100_00, "cr asset:stock place=foundry item=ore": 30_00, "cr asset:stock place=foundry item=gas": 20_00},
     start(goods=[good("fuel", 10, 50_00, **AURORA)]),
     ("begin", {"as": "run"}, {**QUARRY, "lot": "trip-1", "purpose": "mining"}),
     ("use", {"goods": [good("fuel", 10)], "from": AURORA, "into": [into("trip-1", "fuel")]}),
     ("yield", {"goods": [good("ore", 24), good("gas", 16)], "to": FOUNDRY, "final": True}, {"lot": "trip-1"}))

case("304", "304-mission-and-ore", "A mission trip cost 46 cr, pays 200 cr and finds 5 silver ore with a bid of 6 cr", "Worth 200 and 30. 46 × 200 ÷ 230 = 40 to the mission, 6 to the ore",
     {"cr equity:opening": -146_00, "cr asset:cash place=treasury": 300_00, "cr asset:stock place=aurora item=silver-ore": 6_00,
      "cr expense:fuel place=aurora lot=trip-1 purpose=search": 40_00, "cr revenue:service:mission place=aurora lot=trip-1 purpose=search party=empire": -200_00},
     start(goods=[good("fuel", 10, 46_00, **AURORA)]),
     ("begin", {"as": "run"}, {**AURORA, "lot": "trip-1", "purpose": "search"}),
     ("use", {"goods": [good("fuel", 10)], "from": AURORA, "into": [into("trip-1", "fuel")]}),
     ("earn", {"services": [line("mission")], "by": [cash(200_00)]}, {"lot": "trip-1", "party": "empire"}),
     ("yield", {"goods": [good("silver-ore", 5)], "into": [line("kind", weight="20000")], "to": AURORA, "final": True}, {"lot": "trip-1"}))

case("304", "304-empty-trip", "A search burns 9 cr of fuel and 3 cr of supplies and finds nothing", "12 cr of cost: fuel 9, supplies 3",
     {"cr equity:opening": -112_00, "cr asset:cash place=treasury": 100_00, "cr expense:fuel place=aurora lot=trip-1 purpose=search": 9_00,
      "cr expense:supplies place=aurora lot=trip-1 purpose=search": 3_00},
     start(goods=[good("fuel", 9, 9_00, **AURORA), good("meal", 1, 3_00, **AURORA)]),
     ("begin", {"as": "run"}, {**AURORA, "lot": "trip-1", "purpose": "search"}),
     ("use", {"goods": [good("fuel", 9)], "from": AURORA, "into": [into("trip-1", "fuel")]}),
     ("use", {"goods": [good("meal", 1)], "from": AURORA, "into": [into("trip-1", "supplies")]}),
     ("close", {"into": [line("kind")]}, {"lot": "trip-1"}))

case("304", "304-sold-on-the-way", "Fuel for 10 cr brings 5 ore into the hold. The pilot sells 2 of them at Borealis. The way home burns fuel for 4 cr more", "The two cost 10 × 2 ÷ 5 = 4. The other 3 come home for 6 + 4 = 10",
     {"cr equity:opening": -114_00, "cr asset:cash place=treasury": 109_00, "cr asset:stock place=aurora item=ore": 10_00,
      "cr revenue:goods place=borealis item=ore party=vega": -9_00, "cr expense:goods place=borealis item=ore party=vega": 4_00},
     start(goods=[good("fuel", 10, 10_00, **QUARRY), good("fuel", 4, 4_00, place="borealis")]),
     ("begin", {"as": "run"}, {**QUARRY, "lot": "trip-1"}),
     ("use", {"goods": [good("fuel", 10)], "from": QUARRY}, {"lot": "trip-1"}),
     ("yield", {"goods": [good("ore", 5)], "to": HOLD, "final": True}, {"lot": "trip-1"}),
     ("sell", {"goods": [good("ore", 2, 9_00)], "from": HOLD, "by": [cash()]}, {"place": "borealis", "party": "vega"}),
     ("begin", {"as": "run", "goods": [good("ore", 3)], "from": HOLD}, {"place": "borealis", "lot": "trip-2"}),
     ("use", {"goods": [good("fuel", 4)], "from": {"place": "borealis"}}, {"lot": "trip-2"}),
     ("yield", {"how": "landed", "goods": [good("ore", 3)], "to": AURORA, "final": True}, {"lot": "trip-2"}))

case("305", "305-by-product", "A job of 48 cr makes 8 plates and 2 scrap. The bids are 7.50 and 2 cr", "Worth 60 and 4. Plates 48 × 60 ÷ 64 = 45, scrap 3",
     {"cr equity:opening": -148_00, "cr asset:cash place=treasury": 100_00, "cr asset:stock place=foundry item=plate": 45_00, "cr asset:stock place=foundry item=scrap": 3_00},
     start(goods=[good("ore", 24, 48_00, **FOUNDRY)]),
     ("begin", {"as": "job", "goods": [good("ore", 24)], "from": FOUNDRY}, {**FOUNDRY, "lot": "job-1", "purpose": "refining"}),
     ("yield", {"used": [good("ore", 24)], "goods": [good("plate", 8), good("scrap", 2)], "final": True}, {"lot": "job-1"}))

case("305", "305-idle-capacity", "A facility costs 60 cr a day for 12 normal runs and does 8", "60 × 8 ÷ 12 = 40 into goods, 20 idle",
     {"cr equity:opening": -108_00, "cr asset:cash place=treasury": 100_00, "cr liability:payable lot=rent-1 party=yard": -60_00,
      "cr asset:stock place=foundry item=plate": 48_00, "cr expense:idle place=foundry purpose=refining party=yard": 20_00},
     start(goods=[good("ore", 8, 8_00, **FOUNDRY)]),
     ("begin", {"as": "job", "goods": [good("ore", 8)], "from": FOUNDRY}, {**FOUNDRY, "lot": "job-1", "purpose": "refining"}),
     ("spend", {"by": [line("payable", 60_00, lot="rent-1")], "into": [into("job-1", "upkeep", weight="8"), line("idle", weight="4")]}, {**FOUNDRY, "party": "yard", "purpose": "refining"}),
     ("yield", {"used": [good("ore", 8)], "goods": [good("plate", 8)], "final": True}, {"lot": "job-1"}))

case("305", "305-waste", "The recipe takes 30 ore for 10 plates. 33 were used at 2 cr each", "Plates 60, waste (33 − 30) × 2 = 6",
     {"cr equity:opening": -166_00, "cr asset:cash place=treasury": 100_00, "cr asset:stock place=foundry item=plate": 60_00,
      "cr expense:waste place=foundry item=ore lot=job-1 purpose=refining": 6_00,
      "item:ore in:opening place=foundry": -33, "item:ore out:spent place=foundry lot=job-1 purpose=refining": 30, "item:ore out:lost place=foundry lot=job-1 purpose=refining": 3},
     start(goods=[good("ore", 33, 66_00, **FOUNDRY)]),
     ("begin", {"as": "job", "goods": [good("ore", 33)], "from": FOUNDRY}, {**FOUNDRY, "lot": "job-1", "purpose": "refining"}),
     ("use", {"goods": [good("ore", 33)], "from": {"lot": "job-1"}, "into": [into("job-1", weight="30"), line("waste", weight="3")]}, {"lot": "job-1"}),
     ("yield", {"goods": [good("plate", 10)], "final": True}, {"lot": "job-1"}))

case("305", "305-input-without-a-cost", "10 of 30 ore have no price. They make 10 plates", "10 × 10 ÷ 30 = 3.33, so 4 plates are unpriced",
     {"cr equity:opening": -140_00, "cr asset:cash place=treasury": 100_00, "cr asset:stock place=foundry item=plate": 40_00,
      "unpriced:ore in:opening place=foundry": -10, "unpriced:ore out:spent place=foundry lot=job-1 purpose=refining": 10,
      "unpriced:plate in:made place=foundry lot=job-1 purpose=refining": -4, "unpriced:plate held:free place=foundry": 4},
     start(goods=[good("ore", 20, 40_00, **FOUNDRY), good("ore", 10, None, **FOUNDRY)]),
     ("begin", {"as": "job", "goods": [good("ore", 30)], "from": FOUNDRY}, {**FOUNDRY, "lot": "job-1", "purpose": "refining"}),
     ("yield", {"used": [good("ore", 30)], "goods": [good("plate", 10)], "final": True}, {"lot": "job-1"}))

case("305", "305-no-record", "A refinery on board leaves no record. Before there were 30 ore at 2 cr, afterwards 9 plates and no ore. The recipe makes 10 plates of 30 ore", "By the recipe 10 plates cost 60 cr. One is missing: 60 ÷ 10 = 6 cr without an explanation",
     {"cr equity:opening": -160_00, "cr asset:cash place=treasury": 100_00, "cr asset:stock place=quarry item=plate": 54_00, "cr equity:unidentified place=quarry item=plate": 6_00},
     start(goods=[good("ore", 30, 60_00, **QUARRY)]),
     ("begin", {"as": "job", "goods": [good("ore", 30)], "from": QUARRY, "makes": [good("plate", 10)], "recipe": "plate-from-ore", "basis": "estimated"}, {**QUARRY, "lot": "job-1"}),
     ("yield", {"used": [good("ore", 30)], "goods": [good("plate", 10)], "final": True, "basis": "estimated"}, {"lot": "job-1"}),
     ("count", {"goods": [good("ore", 0), good("plate", 9)]}, QUARRY))

case("306", "306-write-off", "10 plates for sale cost 80 cr. Bids cover 6 of them for 36 cr", "Write off 48 − 36 = 12, carry 68",
     {"cr equity:opening": -180_00, "cr asset:cash place=treasury": 100_00, "cr asset:stock place=aurora item=plate": 80_00,
      "cr asset:writedown place=aurora item=plate": -12_00, "cr expense:impairment:price place=aurora item=plate": 12_00},
     start(goods=[good("plate", 10, 80_00, **AURORA)]), ("impair", {"goods": [good("plate", 6, 12_00)], "cause": "price"}, AURORA))

case("306", "306-a-job", "A job for 10 plates has cost 70 cr and still needs 5 cr. The bids would bring 60 cr", "Write off 70 − (60 − 5) = 15 now. The plates then cost 55 + 5 = 60",
     {"cr equity:opening": -170_00, "cr asset:cash place=treasury": 95_00, "cr asset:stock place=foundry item=plate": 60_00,
      "cr expense:impairment:price place=foundry lot=job-1 purpose=refining": 15_00},
     start(goods=[good("ore", 35, 70_00, **FOUNDRY)]),
     ("begin", {"as": "job", "goods": [good("ore", 35)], "from": FOUNDRY, "makes": [good("plate", 10)], "committed": str(5_00)}, {**FOUNDRY, "lot": "job-1", "purpose": "refining"}),
     ("use", {"goods": [good("ore", 35)], "from": {"lot": "job-1"}}, {"lot": "job-1"}),
     ("impair", {"plant": [asset("job-1", 15_00)], "cause": "price"}),
     ("spend", {"by": [cash(5_00)], "into": [into("job-1", "fee")]}, {"lot": "job-1"}),
     ("yield", {"goods": [good("plate", 10)], "final": True}, {"lot": "job-1"}))

case("307", "307-permit", "A permit for 30 days costs 60 cr. 10 days pass", "60 × 10 ÷ 30 = 20 used, 40 left",
     {"cr equity:opening": -100_00, "cr asset:cash place=treasury": 40_00, "cr asset:right lot=permit-1 party=empire": 40_00,
      "cr expense:upkeep lot=permit-1 purpose=trade party=empire": 20_00, "life:days memo:life lot=permit-1": 20, "life:days memo:contra lot=permit-1": -20},
     start(), ("begin", {"as": "right", "cash": [till(60_00)], "life": life("days", 30)}, {"lot": "permit-1", "party": "empire", "purpose": "trade"}),
     ("wear", {"units": "10", "into": [line("upkeep")]}, {"lot": "permit-1"}, {"t": 864_000_000}))

case("307", "307-dismantled", "A station of 160 cr is dismantled. Its core comes back at the 60 cr it cost", "Core 60, loss 160 − 60 = 100",
     {"cr equity:opening": -260_00, "cr asset:cash place=treasury": 100_00, "cr asset:stock place=quarry item=core": 60_00,
      "cr expense:impairment:disposal place=quarry lot=outpost-1": 100_00},
     start(plant=[asset("outpost-1", 160_00, item="outpost", **QUARRY)]),
     ("yield", {"goods": [good("core", 1, 60_00)], "into": [line("disposal")], "final": True}, {"lot": "outpost-1"}))

case("307", "307-station-sold", "A station carried at 700 cr is sold for 840 cr with 40 cr of fees", "Gain 140 less fees 40 = 100",
     {"cr equity:opening": -800_00, "cr asset:cash place=treasury": 900_00, "cr revenue:gain place=borealis item=station lot=borealis-station party=vega": -140_00,
      "cr expense:fee place=borealis lot=borealis-station party=vega": 40_00},
     start(plant=[asset("borealis-station", 700_00, item="station", place="borealis")]),
     ("sell", {"plant": [asset("borealis-station", 840_00)], "charges": [line("fee", 40_00)], "by": [cash()]}, {"party": "vega", "lot": "borealis-station"}))

case("307", "307-station-bought", "One price of 840 cr buys a facility worth 500 cr, a ship worth 100 cr and 10 water with an ask of 10 cr", "840 × 5 ÷ 7 = 600, then 120 and 120",
     {"cr equity:opening": -1000_00, "cr asset:cash place=treasury": 160_00, "cr asset:plant place=borealis item=farm lot=farm-1": 600_00,
      "cr asset:plant place=borealis item=scout lot=ship-4": 120_00, "cr asset:stock place=borealis item=water": 120_00},
     start(1000_00), ("buy", {"total": "84000", "goods": [good("water", 10)], "by": [cash()],
                              "plant": [asset("farm-1", item="farm", weight="50000"), asset("ship-4", item="scout", weight="10000")]}, {"place": "borealis", "party": "vega"}))

case("308", "308-freight-to-a-buyer", "A lot that cost 60 cr goes to Vega for 90 cr. Kestrel carries it for 8 cr", "Profit 90 − 60 − 8 = 22, no second sale at payment",
     {"cr equity:opening": -160_00, "cr asset:cash place=treasury": 182_00, "cr revenue:goods item=glass lot=crate-1 purpose=trade party=vega": -90_00,
      "cr expense:goods item=glass lot=crate-1 purpose=trade party=vega": 60_00, "cr expense:freight lot=crate-1 purpose=trade party=kestrel": 8_00},
     start(goods=[good("glass", 5, 60_00, **AURORA)]),
     ("begin", {"as": "parcel", "goods": [good("glass", 5)], "from": AURORA, "cash": [till(8_00)]}, {"lot": "crate-1", "party": "kestrel", "purpose": "trade"}),
     ("sell", {"goods": [good("glass", 5, 90_00)], "from": {"lot": "crate-1"}, "by": [line("receivable")]}, {"lot": "crate-1", "party": "vega"}),
     ("spend", {"by": [line("escrow", 8_00)], "into": [line("freight")]}, {"lot": "crate-1"}),
     ("collect", {"from": [line("receivable")], "to": [cash(90_00)]}, {"lot": "crate-1", "party": "vega"}),
     ("close", {}, {"lot": "crate-1"}))

case("308", "308-freight-inside", "The same lot goes to an own station", "The goods cost 60 + 8 = 68, no profit",
     {"cr equity:opening": -160_00, "cr asset:cash place=treasury": 92_00, "cr asset:stock place=borealis item=glass": 68_00},
     start(goods=[good("glass", 5, 60_00, **AURORA)]),
     ("begin", {"as": "parcel", "goods": [good("glass", 5)], "from": AURORA, "cash": [till(8_00)]}, {"lot": "crate-1", "party": "kestrel", "purpose": "haul"}),
     ("spend", {"by": [line("escrow", 8_00)], "into": [into("crate-1", "freight")]}, {"lot": "crate-1"}),
     ("yield", {"goods": [good("glass", 5)], "to": {"place": "borealis"}, "final": True}, {"lot": "crate-1"}))

case("308", "308-coming-back", "10 crates at 3 cr go to Borealis for 8 cr of fuel. 4 come back for 5 cr", "They had left with 4 × 3 = 12, so they cost 12 again. Freight 15.20 + 5 − 12 = 8.20",
     {"cr equity:opening": -143_00, "cr asset:cash place=treasury": 100_00, "cr asset:stock place=aurora item=crate": 12_00,
      "cr asset:stock place=borealis item=crate": 22_80, "cr expense:freight place=aurora item=crate lot=haul-2 purpose=haul": 8_20},
     start(goods=[good("crate", 10, 30_00, **AURORA), good("fuel", 8, 8_00, **AURORA), good("fuel", 5, 5_00, place="borealis")]),
     ("begin", {"as": "run", "goods": [good("crate", 10)], "from": AURORA}, {**AURORA, "lot": "haul-1", "purpose": "haul"}),
     ("use", {"goods": [good("fuel", 8)], "from": AURORA}, {"lot": "haul-1"}),
     ("yield", {"how": "landed", "goods": [good("crate", 10)], "to": {"place": "borealis"}, "final": True}, {"lot": "haul-1"}),
     ("begin", {"as": "run", "goods": [good("crate", 4)], "from": {"place": "borealis"}}, {"place": "borealis", "lot": "haul-2", "purpose": "haul"}),
     ("use", {"goods": [good("fuel", 5)], "from": {"place": "borealis"}}, {"lot": "haul-2"}),
     ("yield", {"how": "landed", "goods": [good("crate", 4)], "to": AURORA, "final": True}, {"lot": "haul-2"}))

case("308", "308-dearer-shelf", "10 crates that cost 30 cr come to Borealis for 10 cr. There lie 10 more, bought for 80 cr. 4 of the 20 go back for 2 cr", "They arrive with 4 × 6 + 2 = 26 and had left with 4 × 3 = 12. Only 10 × 4 ÷ 20 + 2 = 4 came from trips. Freight 4, crates 26 − 4 = 22",
     {"cr equity:opening": -222_00, "cr asset:cash place=treasury": 100_00, "cr asset:stock place=aurora item=crate": 22_00,
      "cr asset:stock place=borealis item=crate": 96_00, "cr expense:freight place=aurora item=crate lot=haul-2 purpose=haul": 4_00},
     start(goods=[good("crate", 10, 30_00, **AURORA), good("fuel", 10, 10_00, **AURORA), good("crate", 10, 80_00, place="borealis"), good("fuel", 2, 2_00, place="borealis")]),
     ("begin", {"as": "run", "goods": [good("crate", 10)], "from": AURORA}, {**AURORA, "lot": "haul-1", "purpose": "haul"}),
     ("use", {"goods": [good("fuel", 10)], "from": AURORA}, {"lot": "haul-1"}),
     ("yield", {"how": "landed", "goods": [good("crate", 10)], "to": {"place": "borealis"}, "final": True}, {"lot": "haul-1"}),
     ("begin", {"as": "run", "goods": [good("crate", 4)], "from": {"place": "borealis"}}, {"place": "borealis", "lot": "haul-2", "purpose": "haul"}),
     ("use", {"goods": [good("fuel", 2)], "from": {"place": "borealis"}}, {"lot": "haul-2"}),
     ("yield", {"how": "landed", "goods": [good("crate", 4)], "to": AURORA, "final": True}, {"lot": "haul-2"}))

case("308", "308-same-ship-twice", "10 water that cost 100 cr go to Borealis in the hold of `pilot-1`. 10 more that cost 100 cr come there on a trip for 8 cr. Then `pilot-1` loads 10 of the 20", "They cost 208 × 10 ÷ 20 = 104. The hold is no place to come back to, so none of it is freight",
     {"cr equity:opening": -308_00, "cr asset:cash place=treasury": 100_00, "cr asset:stock place=borealis item=water": 104_00, "cr asset:stock place=hold:pilot-1 item=water": 104_00},
     start(goods=[good("water", 10, 100_00, **AURORA), good("water", 10, 100_00, **QUARRY), good("fuel", 8, 8_00, **QUARRY)]),
     ("move", {"goods": [good("water", 10)], "from": AURORA, "to": HOLD}),
     ("move", {"goods": [good("water", 10)], "from": HOLD, "to": {"place": "borealis"}}),
     ("begin", {"as": "run", "goods": [good("water", 10)], "from": QUARRY}, {**QUARRY, "lot": "haul-1", "purpose": "haul"}),
     ("use", {"goods": [good("fuel", 8)], "from": QUARRY}, {"lot": "haul-1"}),
     ("yield", {"how": "landed", "goods": [good("water", 10)], "to": {"place": "borealis"}, "final": True}, {"lot": "haul-1"}),
     ("move", {"goods": [good("water", 10)], "from": {"place": "borealis"}, "to": HOLD}))

case("308", "308-sold-from-the-hold", "`pilot-1` buys 10 crates into the hold at Aurora for 100 cr. A trip to Borealis burns fuel for 8 cr. Then Vega buys them out of the hold at Aurora for 200 cr", "They have come back to Aurora, so they cost 100 again, and the trip was freight, 8",
     {"cr equity:opening": -308_00, "cr asset:cash place=treasury": 400_00, "cr revenue:goods place=aurora item=crate party=vega": -200_00,
      "cr expense:goods place=aurora item=crate party=vega": 100_00, "cr expense:freight place=aurora item=crate party=vega": 8_00},
     start(300_00, goods=[good("fuel", 8, 8_00, **AURORA)]),
     ("buy", {"goods": [good("crate", 10, 100_00)], "by": [cash()], "to": HOLD}, {**AURORA, "party": "kestrel"}),
     ("begin", {"as": "run", "goods": [good("crate", 10)], "from": HOLD}, {**AURORA, "lot": "haul-1"}),
     ("use", {"goods": [good("fuel", 8)], "from": AURORA}, {"lot": "haul-1"}),
     ("yield", {"how": "landed", "goods": [good("crate", 10)], "to": HOLD, "final": True}, {"place": "borealis", "lot": "haul-1"}),
     ("sell", {"goods": [good("crate", 10, 200_00)], "from": HOLD, "by": [cash()]}, {**AURORA, "party": "vega"}))

case("308", "308-sold-and-back", "The same trip. Vega buys the crates out of the hold at Borealis for 200 cr and sells them back for 200 cr. Then `pilot-1` brings them home to Aurora", "They were never sold. What the trip added came back with them: they cost 100 again, and the trip was freight, 8",
     {"cr equity:opening": -308_00, "cr asset:cash place=treasury": 200_00, "cr asset:stock place=aurora item=crate": 100_00, "cr expense:freight place=aurora item=crate": 8_00},
     start(300_00, goods=[good("fuel", 8, 8_00, **AURORA)]),
     ("buy", {"goods": [good("crate", 10, 100_00)], "by": [cash()], "to": HOLD}, {**AURORA, "party": "kestrel"}),
     ("begin", {"as": "run", "goods": [good("crate", 10)], "from": HOLD}, {**AURORA, "lot": "haul-1"}),
     ("use", {"goods": [good("fuel", 8)], "from": AURORA}, {"lot": "haul-1"}),
     ("yield", {"how": "landed", "goods": [good("crate", 10)], "to": HOLD, "final": True}, {"place": "borealis", "lot": "haul-1"}),
     ("sell", {"goods": [good("crate", 10, 200_00)], "from": HOLD, "by": [cash()]}, {"place": "borealis", "party": "vega"}),
     ("buy", {"goods": [good("crate", 10, 200_00)], "by": [cash()], "to": HOLD}, {"place": "borealis", "party": "vega"}),
     ("move", {"goods": [good("crate", 10)], "from": HOLD, "to": AURORA}))

case("308", "308-back-after-insurance", "10 crates that cost 30 cr are lost. The insurer pays 25 cr. Then the crates turn up at Borealis", "Loss 30, recovered 30. The 25 are a debt until they are paid back",
     {"cr equity:opening": -130_00, "cr asset:cash place=treasury": 125_00, "cr asset:stock place=borealis item=crate": 30_00,
      "cr expense:loss:raid place=aurora item=crate purpose=haul actor=pilot-2": 30_00, "cr revenue:recovery place=borealis item=crate purpose=haul actor=pilot-1": -30_00,
      "cr liability:payable lot=return-1 party=insurer": -25_00},
     start(goods=[good("crate", 10, 30_00, **AURORA)]),
     ("lose", {"cause": "raid", "goods": [good("crate", 10)]}, {**AURORA, "purpose": "haul", "actor": "pilot-2"}, {"id": "wreck"}),
     ("collect", {"from": [line("recovery")], "to": [cash(25_00)]}, {"party": "insurer", "purpose": "haul"}),
     ("gain", {"how": "recovered", "goods": [good("crate", 10, of="wreck")]}, {"place": "borealis", "purpose": "haul", "actor": "pilot-1"}),
     ("apply", {"from": [line("payable", 25_00, lot="return-1")], "to": [line("recovery")]}, {"party": "insurer", "purpose": "haul"}))

case("309", "309-wreck", "`pilot-2` loses a ship of 80 cr with 10 crates of 30 cr. Insurance pays 60 cr. `pilot-1` picks up 4 crates", "Loss 110. Recoveries 60 + 30 × 4 ÷ 10 = 72",
     {"cr equity:opening": -210_00, "cr asset:cash place=treasury": 160_00, "cr expense:loss:raid place=aurora item=hauler lot=ship-2 purpose=haul actor=pilot-2": 80_00,
      "cr expense:loss:raid place=aurora item=crate purpose=haul actor=pilot-2": 30_00, "cr revenue:recovery purpose=haul actor=pilot-2 party=insurer": -60_00,
      "cr revenue:recovery place=borealis item=crate purpose=haul actor=pilot-1": -12_00, "cr asset:stock place=borealis item=crate": 12_00},
     start(goods=[good("crate", 10, 30_00, **AURORA)], plant=[asset("ship-2", 80_00, item="hauler", **AURORA)]),
     ("lose", {"cause": "raid", "plant": [asset("ship-2")], "goods": [good("crate", 10)]}, {**AURORA, "purpose": "haul", "actor": "pilot-2"}, {"id": "wreck"}),
     ("collect", {"from": [line("recovery")], "to": [cash(60_00)]}, {"party": "insurer", "purpose": "haul", "actor": "pilot-2"}),
     ("gain", {"how": "recovered", "goods": [good("crate", 4, of="wreck")]}, {"place": "borealis", "purpose": "haul", "actor": "pilot-1"}))

case("309", "309-robbed", "`pilot-2` says that raiders took 4 of 10 crates that cost 30 cr. Nobody can show it until the private log turns up two days later", "First 30 × 4 ÷ 10 = 12 cr are missing. The log makes them a loss, on the day on which they went missing",
     {"cr equity:opening": -130_00, "cr asset:cash place=treasury": 100_00, "cr asset:stock place=aurora item=crate": 18_00,
      "cr expense:loss:raid place=aurora item=crate purpose=haul actor=pilot-2": 12_00},
     start(goods=[good("crate", 10, 30_00, **AURORA)]),
     ("gap", {"how": "missing", "goods": [good("crate", 4)], "note": "pilot-2 speaks of raiders"}, AURORA, {"id": "hole", "t": 86_400_000}),
     ("lose", {"cause": "raid", "goods": [good("crate", 4, of="hole")]}, {**AURORA, "purpose": "haul", "actor": "pilot-2"}, {"id": "raid", "with": "hole", "known": 259_200_000}))

case("309", "309-a-new-policy", "14 cr of a premium are left when a policy for 21 cr takes the place of the old one, and the insurer gives 13 cr back", "21 − 13 = 8 are paid. The new advance is 21, and 14 − 13 = 1 is used up",
     {"cr equity:opening": -100_00, "cr asset:cash place=treasury": 78_00, "cr asset:advance lot=policy-2 party=insurer": 21_00, "cr expense:premium lot=policy-1 party=insurer": 1_00},
     start(), ("begin", {"as": "prepaid", "cash": [till(14_00)], "life": life("days", 7)}, {"lot": "policy-1", "party": "insurer"}),
     ("collect", {"from": [line("advance", 13_00, lot="policy-1")], "to": [cash(13_00)]}, {"party": "insurer"}),
     ("close", {"into": [line("premium")]}, {"lot": "policy-1"}),
     ("begin", {"as": "prepaid", "cash": [till(21_00)], "life": life("days", 7)}, {"lot": "policy-2", "party": "insurer"}))

case("310", "310-loan", "Lantern lends Vega 100 cr for 10 days at 10 cr of interest. 4 days pass", "Claim 100, interest 10 × 4 ÷ 10 = 4",
     {"cr equity:opening": -100_00, "cr asset:lent lot=note-1 party=vega": 100_00, "cr asset:receivable lot=note-1 party=vega": 4_00, "cr revenue:interest party=vega": -4_00,
      "cr memo:life:evenly lot=note-1": 10_00, "cr memo:contra lot=note-1": -10_00, "clock memo:due lot=note-1 party=vega": 864_010_000, "clock memo:contra lot=note-1": -864_010_000},
     start(), ("pay", {"from": [cash()], "to": [line("lent", 100_00, lot="note-1", dueMs="864010000", evenly="1000")]}, {"party": "vega"}),
     ("earn", {"services": [line("interest")], "by": [line("receivable", 4_00, lot="note-1")]}, {"party": "vega"}, {"t": 345_610_000}))

case("310", "310-nobody-pays", "`pilot-5` buys 10 plates that cost 80 cr for 200 cr and never pays. Lantern gives the claim up", "200 − 80 − 200 = −80 cr. As a gift to the friend it would read +120",
     {"cr equity:opening": -180_00, "cr asset:cash place=treasury": 100_00, "cr revenue:goods place=aurora item=plate party=pilot-5": -200_00,
      "cr expense:goods place=aurora item=plate party=pilot-5": 80_00, "cr expense:credit party=pilot-5": 200_00},
     start(goods=[good("plate", 10, 80_00, **AURORA)]),
     ("sell", {"goods": [good("plate", 10, 200_00)], "by": [line("receivable", lot="bill-1")]}, {**AURORA, "party": "pilot-5"}),
     ("spend", {"by": [line("receivable", 200_00, lot="bill-1")], "into": [line("credit")]}, {"party": "pilot-5"}))

case("310", "310-pledged-twice", "A ship carried at 80 cr secures a loan of 60 cr and another one of 50 cr", "It stands beside both. 60 + 50 − 80 = 30 cr are not covered",
     {"cr equity:opening": -180_00, "cr asset:cash place=treasury": 210_00, "cr asset:plant place=aurora item=hauler lot=ship-1": 80_00,
      "cr liability:borrowed lot=loan-1 party=bank": -60_00, "cr liability:borrowed lot=loan-2 party=vega": -50_00,
      "count memo:exposed:pledge:loan-1 lot=ship-1 party=bank": 1, "count memo:exposed:pledge:loan-2 lot=ship-1 party=vega": 1, "count memo:contra lot=ship-1": -2},
     start(plant=[asset("ship-1", 80_00, item="hauler", **AURORA)]),
     ("collect", {"from": [line("borrowed", lot="loan-1")], "to": [cash(60_00)]}, {"party": "bank"}), ("amend", {"pledged": ["ship-1"]}, {"lot": "loan-1"}),
     ("collect", {"from": [line("borrowed", lot="loan-2")], "to": [cash(50_00)]}, {"party": "vega"}), ("amend", {"pledged": ["ship-1"]}, {"lot": "loan-2"}))

case("310", "310-freight-insured", "Vega posts a package at Aurora, covered for 200 cr. Kestrel loses it, and later pays its debt", "25 + 6 − 200 = −169, then 200 + 100 = 300 come back",
     {"cr equity:opening": -500_00, "cr asset:cash place=treasury": 631_00, "cr revenue:service:freight place=aurora purpose=trade party=vega": -25_00,
      "cr revenue:service:premium place=aurora purpose=trade party=vega": -6_00, "cr expense:credit place=aurora purpose=trade party=vega": 200_00,
      "cr revenue:recovery place=aurora purpose=trade party=kestrel": -300_00},
     start(500_00), ("earn", {"services": [line("freight")], "by": [cash(25_00)]}, {**AURORA, "purpose": "trade", "party": "vega"}),
     ("begin", {"as": "contract", "exposed": "20000"}, {**AURORA, "lot": "cover-1", "purpose": "trade", "party": "vega"}),
     ("close", {}, {"lot": "cover-1"}),
     ("earn", {"services": [line("premium")], "by": [cash(6_00)]}, {**AURORA, "purpose": "trade", "party": "vega"}),
     ("spend", {"by": [cash(200_00)], "into": [line("credit")]}, {**AURORA, "purpose": "trade", "party": "vega"}),
     ("collect", {"from": [line("recovery")], "to": [cash(300_00)]}, {**AURORA, "purpose": "trade", "party": "kestrel"}))

case("311", "311-property-tax", "Property tax of 14 cr for a week, 3 of its 7 days in the period", "14 × 3 ÷ 7 = 6 owed",
     {"cr equity:opening": -100_00, "cr asset:cash place=treasury": 100_00, "cr expense:tax party=empire": 6_00, "cr liability:tax lot=week-1 party=empire": -6_00},
     start(), ("spend", {"by": [line("tax", 6_00, lot="week-1")], "into": [line("tax")]}, {"party": "empire"}))

case("312", "312-reserve-bonus", "A delivery pays 8.40 cr. The receipt shows a bonus of 0.40 cr from the Reserve", "Services 8.00, support 0.40",
     {"cr equity:opening": -100_00, "cr asset:cash place=treasury": 108_40, "cr revenue:service:freight purpose=haul party=vega": -8_00, "cr revenue:support purpose=haul party=reserve": -40},
     start(), ("earn", {"services": [line("freight", 8_00), line("support", 40, party="reserve")], "by": [cash(8_40)]}, {"party": "vega", "purpose": "haul"}))

case("312", "312-forgiven", "Lantern loses 40 cr in a week. `pilot-5` forgives a loan of 500 cr", "The result stays −40. The 500 are a contribution",
     {"cr equity:opening": -100_00, "cr asset:cash place=treasury": 560_00, "cr expense:upkeep": 40_00, "cr equity:contributed party=pilot-5": -500_00},
     start(), ("collect", {"from": [line("borrowed", lot="loan-1")], "to": [cash(500_00)]}, {"party": "pilot-5"}),
     ("spend", {"by": [cash(40_00)], "into": [line("upkeep")]}),
     ("apply", {"from": [line("contributed")], "to": [line("borrowed", 500_00, lot="loan-1")]}, {"party": "pilot-5"}))

case("312", "312-one-night", "Lantern has 100 cr and owes 300 cr. `pilot-5` pays in 500 cr on day 7 and gets them back on day 9", "It was a loan, so nothing was paid in or out. At the close of day 7: 100 + 500 − 300 − 500 = −200",
     {"cr equity:opening": 200_00, "cr asset:cash place=treasury": 100_00, "cr liability:borrowed lot=loan-1 party=vega": -300_00},
     ("open", {"balances": [cash(100_00), line("borrowed", 300_00, lot="loan-1", party="vega")]}, {}, {"t": 0}),
     ("collect", {"from": [line("contributed")], "to": [cash(500_00)]}, {"party": "pilot-5"}, {"t": 604_800_000}),
     ("pay", {"from": [cash()], "to": [line("distributed", 500_00)]}, {"party": "pilot-5"}, {"t": 777_600_000}),
     then={604_800_000: {"cr equity:opening": 200_00, "cr asset:cash place=treasury": 600_00, "cr liability:borrowed lot=loan-1 party=vega": -300_00, "cr liability:borrowed party=pilot-5": -500_00}})

case("312", "312-borrowed-plates", "10 plates cost 120 cr. `pilot-5` brings 10 more that cost 80 cr, and gets 10 back two days later", "It was a loan. The plates go back at the 80 cr they came for, and those that stay cost 120 cr as before",
     {"cr equity:opening": -220_00, "cr asset:cash place=treasury": 100_00, "cr asset:stock place=aurora item=plate": 120_00},
     start(goods=[good("plate", 10, 120_00, **AURORA)]),
     ("gain", {"how": "contributed", "goods": [good("plate", 10, 80_00)]}, {**AURORA, "party": "pilot-5"}),
     ("use", {"goods": [good("plate", 10)], "into": [line("distributed")]}, {**AURORA, "party": "pilot-5"}, {"t": 172_820_000}))

case("312", "312-old-plates", "10 old plates cost 80 cr and would bring 10 cr. `pilot-5` gets them for nothing", "The distribution is 10, and 80 − 10 = 70 are a loss",
     {"cr equity:opening": -180_00, "cr asset:cash place=treasury": 100_00, "cr equity:distributed party=pilot-5": 10_00,
      "cr expense:impairment:price place=aurora item=old-plate party=pilot-5": 70_00},
     start(goods=[good("old-plate", 10, 80_00, **AURORA)]),
     ("use", {"goods": [good("old-plate", 10)], "into": [line("distributed")]}, {**AURORA, "party": "pilot-5"}))

case("312", "312-two-gifts", "20 old plates cost 160 cr. `pilot-5` gets 10 of them, and later the other 10. Others bid 1 cr each for 10", "The bid tests the first 10: 10 are a distribution, 80 − 10 = 70 a loss. Nobody bids for the rest, so all 80 are a distribution. One gift of 20 gives the same",
     {"cr equity:opening": -260_00, "cr asset:cash place=treasury": 100_00, "cr equity:distributed party=pilot-5": 90_00,
      "cr expense:impairment:price place=aurora item=old-plate party=pilot-5": 70_00},
     start(goods=[good("old-plate", 20, 160_00, **AURORA)]),
     *(("use", {"goods": [good("old-plate", 10)], "into": [line("distributed")]}, {**AURORA, "party": "pilot-5"}) for _ in range(2)))

case("313", "313-treaty-and-berth", "A treaty costs 50 cr, a berth fixed for 30 days 60 cr. 10 days pass", "Treaty 50 at once. Berth 20 used, 40 left",
     {"cr equity:opening": -200_00, "cr asset:cash place=treasury": 90_00, "cr expense:other party=vega": 50_00, "cr asset:right lot=berth-1 party=empire": 40_00,
      "cr expense:upkeep place=borealis lot=berth-1 party=empire": 20_00},
     start(200_00), ("spend", {"by": [cash(50_00)], "into": [line("other")]}, {"party": "vega"}),
     ("begin", {"as": "right", "cash": [till(60_00)], "life": life("days", 30)}, {"place": "borealis", "lot": "berth-1", "party": "empire"}),
     ("wear", {"units": "10", "into": [line("upkeep")]}, {"lot": "berth-1"}, {"t": 864_000_000}))

case("313", "313-licence", "The right to build one kind of hull costs 500 cr and has no end date. The first ship takes materials of 300 cr, work of 40 cr and the empire's share of 30 cr", "The right stays 500. The ship costs 300 + 40 + 30 = 370",
     {"cr equity:opening": -1300_00, "cr asset:cash place=treasury": 430_00, "cr asset:right lot=hull-licence party=empire": 500_00,
      "cr asset:plant place=aurora item=scout lot=ship-1": 370_00},
     start(1000_00, goods=[good("plate", 30, 300_00, **AURORA)]),
     ("begin", {"as": "right", "cash": [till(500_00)]}, {"lot": "hull-licence", "party": "empire"}),
     ("begin", {"as": "build"}, {**AURORA, "lot": "slip-1", "purpose": "fleet"}),
     ("use", {"goods": [good("plate", 30)], "from": AURORA, "into": [into("slip-1")]}),
     ("spend", {"by": [cash(40_00)], "into": [into("slip-1", "labor")]}, {"party": "yard"}),
     ("spend", {"by": [cash(30_00)], "into": [into("slip-1", "fee")]}, {"party": "empire"}),
     ("yield", {"plant": [asset("ship-1", item="scout")], "final": True}, {"lot": "slip-1"}))

case("314", "314-rent", "86 cycles of rent at 3 cr end in the period. 200 cr are paid", "Cost 258, still owed 58",
     {"cr equity:opening": -300_00, "cr asset:cash place=treasury": 100_00, "cr expense:upkeep place=foundry purpose=refining party=yard": 258_00,
      "cr liability:payable lot=rent-1 party=yard": -58_00},
     start(300_00), ("spend", {"by": [line("payable", 258_00, lot="rent-1")], "into": [line("upkeep")]}, {**FOUNDRY, "party": "yard", "purpose": "refining"}),
     ("pay", {"from": [cash()], "to": [line("payable", 200_00, lot="rent-1")]}, {"party": "yard"}))

case("314", "314-stay", "Whoever stays 28 days gets a hauler of 84 cr. `pilot-2` has stayed for 7", "84 × 7 ÷ 28 = 21 cr are earned and owed. 84 − 21 = 63 are still a promise",
     {"cr equity:opening": -100_00, "cr asset:cash place=treasury": 100_00, "cr liability:payable lot=stay-2 party=pilot-2": -21_00, "cr expense:labor lot=stay-2 party=pilot-2": 21_00,
      "cr memo:committed lot=stay-2 party=pilot-2": 63_00, "cr memo:life:evenly lot=stay-2": 84_00, "cr memo:contra lot=stay-2": -147_00},
     start(), ("begin", {"as": "contract", "committed": "8400", "evenly": "8400", "dueMs": "2419210000"}, {"lot": "stay-2", "party": "pilot-2"}),
     ("spend", {"by": [line("payable", 21_00)], "into": [line("labor")]}, {"lot": "stay-2", "party": "pilot-2"}, {"t": 604_810_000}))

case("314", "314-pay", "`pilot-2` sells goods of the group for 60 cr and may keep one tenth", "Sales 60, pay 6, of the wallet 54 belong to the group",
     {"cr equity:opening": -140_00, "cr asset:cash place=treasury": 100_00, "cr asset:cash place=wallet:pilot-2": 60_00,
      "cr revenue:goods place=aurora item=water purpose=trade actor=pilot-2 party=vega": -60_00, "cr expense:goods place=aurora item=water purpose=trade actor=pilot-2 party=vega": 40_00,
      "cr expense:labor purpose=trade actor=pilot-2 party=pilot-2": 6_00, "cr liability:payable lot=pay-2 party=pilot-2": -6_00},
     start(goods=[good("water", 4, 40_00, **AURORA)]),
     ("sell", {"goods": [good("water", 4, 60_00)], "by": [cash(place="wallet:pilot-2")]}, {**AURORA, "party": "vega", "actor": "pilot-2", "purpose": "trade"}),
     ("spend", {"by": [line("payable", 6_00, lot="pay-2")], "into": [line("labor")]}, {"party": "pilot-2", "actor": "pilot-2", "purpose": "trade"}))

case("315", "315-customs", "Customs assess 50 cr, collect 30 cr and seize goods that cost 12 cr", "Cost 30 + 12 = 42. The other 20 are only a note",
     {"cr equity:opening": -112_00, "cr asset:cash place=treasury": 70_00, "cr expense:penalty party=empire": 30_00, "cr expense:loss:seizure place=aurora item=water party=empire": 12_00},
     start(goods=[good("water", 3, 12_00, **AURORA)]),
     ("spend", {"by": [cash(30_00)], "into": [line("penalty")], "note": "50 cr assessed, 20 cr never collected"}, {"party": "empire"}),
     ("lose", {"cause": "seizure", "goods": [good("water", 3)]}, {**AURORA, "party": "empire"}))

case("316", "316-packages-in-custody", "Kestrel's side: a package covered for 3,000 cr, one covered for 200 cr and one without cover", "At the worst 3,300 + 300 + 500 = 4,100",
     {"cr equity:opening": -100_00, "cr asset:cash place=treasury": 100_00, "cr memo:exposed lot=package-1 party=vega": 3300_00, "cr memo:contra lot=package-1": -3300_00,
      "cr memo:exposed lot=package-2 party=vega": 300_00, "cr memo:contra lot=package-2": -300_00, "cr memo:exposed lot=package-3 party=vega": 500_00,
      "cr memo:contra lot=package-3": -500_00},
     start(), *(("begin", {"as": "custody", "goods": [good("glass", 5)], "exposed": str(most)}, {"place": "hold:pilot-1", "lot": f"package-{n}", "party": "vega"})
                for n, most in ((1, 3300_00), (2, 300_00), (3, 500_00))))

case("317", "317-round-trip", "10 units that cost 100 cr are sold to Vega for 200 cr and bought back for 210 cr", "Sales 0, other cost 210 − 200 = 10, stock 100",
     {"cr equity:opening": -400_00, "cr asset:cash place=treasury": 290_00, "cr asset:stock place=aurora item=water": 100_00, "cr expense:other place=aurora item=water party=vega": 10_00},
     start(300_00, goods=[good("water", 10, 100_00, **AURORA)]),
     ("sell", {"goods": [good("water", 10, 200_00)], "by": [cash()]}, {**AURORA, "party": "vega"}),
     ("buy", {"goods": [good("water", 10, 210_00)], "by": [cash()]}, {**AURORA, "party": "vega"}))

case("317", "317-bought-first", "10 units that cost 100 cr are on the shelf. Vega sells Lantern ten more for 210 cr and buys ten for 200 cr two days later", "Not bought. Sales 0, other cost 210 − 200 = 10, stock 100 + 210 − 210 = 100",
     {"cr equity:opening": -400_00, "cr asset:cash place=treasury": 290_00, "cr asset:stock place=aurora item=water": 100_00, "cr expense:other place=aurora item=water party=vega": 10_00},
     start(300_00, goods=[good("water", 10, 100_00, **AURORA)]),
     ("buy", {"goods": [good("water", 10, 210_00)], "by": [cash()]}, {**AURORA, "party": "vega"}),
     ("sell", {"goods": [good("water", 10, 200_00)], "by": [cash()]}, {**AURORA, "party": "vega"}, {"t": 172_820_000}))

case("317", "317-through-a-hold", "The store at Aurora sells Vega 10 plates that cost 100 cr for 200 cr. Two days later a ship that is docked there buys them back for 210 cr", "Store and ship are at one station, so the plates came back: other cost 210 − 200 = 10, and they cost 100 as before",
     {"cr equity:opening": -200_00, "cr asset:cash place=treasury": 90_00, "cr asset:stock place=hold:pilot-1 item=plate": 100_00, "cr expense:other place=aurora item=plate party=vega": 10_00},
     start(goods=[good("plate", 10, 100_00, **AURORA)]),
     ("sell", {"goods": [good("plate", 10, 200_00)], "by": [cash()]}, {**AURORA, "party": "vega"}),
     ("buy", {"goods": [good("plate", 10, 210_00)], "by": [cash()], "to": HOLD}, {**AURORA, "party": "vega"}, {"t": 172_820_000}))

case("317", "317-another-ship", "A hauler cost 500 cr. `pilot-5` sells Lantern a second one for 80 cr, and two days later buys the first one for 80 cr", "One hauler came and one went back, so nothing was bought. The one that stays has the old cost, 500 cr",
     {"cr equity:opening": -600_00, "cr asset:cash place=treasury": 100_00, "cr asset:plant place=aurora item=hauler lot=ship-2": 500_00},
     start(plant=[asset("ship-1", 500_00, item="hauler", **AURORA)]),
     ("buy", {"plant": [asset("ship-2", 80_00, item="hauler")], "by": [cash()]}, {**AURORA, "party": "pilot-5"}),
     ("sell", {"plant": [asset("ship-1", 80_00)], "by": [cash()]}, {**AURORA, "party": "pilot-5"}, {"t": 172_820_000}))

case("317", "317-returned-for-nothing", "10 crates cost 90 cr. Vega sells Lantern 10 more for 30 cr, and gets 10 back for nothing", "Not bought, but paid for: 30 cr of aid. The crates that stay cost 90 cr as before",
     {"cr equity:opening": -190_00, "cr asset:cash place=treasury": 70_00, "cr asset:stock place=aurora item=crate": 90_00, "cr expense:aid place=aurora item=crate party=vega": 30_00},
     start(goods=[good("crate", 10, 90_00, **AURORA)]),
     ("buy", {"goods": [good("crate", 10, 30_00)], "by": [cash()]}, {**AURORA, "party": "vega"}),
     ("use", {"goods": [good("crate", 10)], "into": [line("aid")]}, {**AURORA, "party": "vega"}))

case("317", "317-go-between", "10 plates that cost 80 cr go to `pilot-5` for 100 cr. `pilot-6`, who only passes them on, sells them back for 101 cr", "Not sold. Stock stays 80, other cost 101 − 100 = 1",
     {"cr equity:opening": -180_00, "cr asset:cash place=treasury": 99_00, "cr asset:stock place=aurora item=plate": 80_00, "cr expense:other place=aurora item=plate party=pilot-6": 1_00},
     start(goods=[good("plate", 10, 80_00, **AURORA)]),
     ("sell", {"goods": [good("plate", 10, 100_00)], "by": [cash()]}, {**AURORA, "party": "pilot-5"}),
     ("buy", {"goods": [good("plate", 10, 101_00, of="e2")], "by": [cash()]}, {**AURORA, "party": "pilot-6"}))

case("317", "317-ship", "A hauler that cost 80 cr goes to `pilot-5` for 500 cr and comes back two days later for 500 cr", "Not sold. The ship stands at 80 cr as before, and nothing is earned",
     {"cr equity:opening": -180_00, "cr asset:cash place=treasury": 100_00, "cr asset:plant place=aurora item=hauler lot=ship-1": 80_00},
     start(plant=[asset("ship-1", 80_00, item="hauler", **AURORA)]),
     ("sell", {"plant": [asset("ship-1", 500_00)], "by": [cash()]}, {**AURORA, "party": "pilot-5"}),
     ("buy", {"plant": [asset("ship-1", 500_00, item="hauler")], "by": [cash()]}, {**AURORA, "party": "pilot-5"}, {"t": 172_820_000}))

case("317", "317-half", "`pilot-5` pays 80 cr for 10 crates that cost 80 cr. Two days later 5 crates come back for 40 cr", "The other 5 stay sold: 40 − 40 = 0. From the first day on 5 crates of 40 cr were only with the friend, and 40 cr were owed",
     {"cr equity:opening": -180_00, "cr asset:cash place=treasury": 140_00, "cr asset:stock place=aurora item=crate": 40_00,
      "cr revenue:goods place=aurora item=crate party=pilot-5": -40_00, "cr expense:goods place=aurora item=crate party=pilot-5": 40_00},
     start(goods=[good("crate", 10, 80_00, **AURORA)]),
     ("sell", {"goods": [good("crate", 10, 80_00)], "by": [cash()]}, {**AURORA, "party": "pilot-5"}),
     ("buy", {"goods": [good("crate", 5, 40_00)], "by": [cash()]}, {**AURORA, "party": "pilot-5"}, {"t": 172_820_000}),
     then={86_400_000: {"cr equity:opening": -180_00, "cr asset:cash place=treasury": 180_00, "cr asset:stock place=aurora item=crate lot=e2": 40_00, "cr liability:borrowed lot=e2 party=pilot-5": -40_00,
                        "cr revenue:goods place=aurora item=crate party=pilot-5": -40_00, "cr expense:goods place=aurora item=crate party=pilot-5": 40_00}})

case("317", "317-joins", "10 plates that cost 80 cr go to `pilot-7` for 100 cr. Two days later the pilot joins and brings them along", "Not sold. The plates cost 80 cr as before, and the 100 cr are what the pilot paid in",
     {"cr equity:opening": -180_00, "cr asset:cash place=treasury": 200_00, "cr asset:stock place=aurora item=plate": 80_00, "cr equity:contributed party=pilot-7": -100_00},
     start(goods=[good("plate", 10, 80_00, **AURORA)]),
     ("sell", {"goods": [good("plate", 10, 100_00)], "by": [cash()]}, {**AURORA, "party": "pilot-7"}),
     ("gain", {"how": "contributed", "goods": [good("plate", 10, None)]}, {**AURORA, "party": "pilot-7"}, {"t": 172_820_000}))

case("317", "317-gift-returned", "10 crates that cost 30 cr are given to Kestrel, which brings them back a day later", "Not given. The crates cost 30 cr as before, and there is no aid",
     {"cr equity:opening": -130_00, "cr asset:cash place=treasury": 100_00, "cr asset:stock place=aurora item=crate": 30_00},
     start(goods=[good("crate", 10, 30_00, **AURORA)]),
     ("use", {"goods": [good("crate", 10)], "into": [line("aid")]}, {**AURORA, "party": "kestrel"}),
     ("gain", {"how": "given", "goods": [good("crate", 10, None)]}, {**AURORA, "party": "kestrel"}, {"t": 86_420_000}))

case("317", "317-after-a-swap", "10 plates that cost 80 cr go to `pilot-5` for 1 ore and 499 cr, and come back for 500 cr", "The 499 cr were the price. Not sold: stock 80, other cost 500 − 499 = 1",
     {"cr equity:opening": -180_00, "cr asset:cash place=treasury": 99_00, "cr asset:stock place=aurora item=plate": 80_00, "cr expense:other place=aurora item=plate party=pilot-5": 1_00},
     start(goods=[good("plate", 10, 80_00, **AURORA)]),
     ("buy", {"goods": [good("ore", 1)], "give": [good("plate", 10)], "back": [cash(499_00)]}, {**AURORA, "party": "pilot-5"}),
     ("buy", {"goods": [good("plate", 10, 500_00)], "by": [cash()]}, {**AURORA, "party": "pilot-5"}))

case("317", "317-own-order", "`pilot-1` fills an own sell order: 2 water that cost 20 cr for 30 cr, with a fee of 0.30 cr", "Nothing is earned and the water still costs 20 cr. The price stays with the transfer, and only the fee is a cost",
     {"cr equity:opening": -250_00, "cr asset:cash place=treasury": 129_70, "cr asset:cash place=wallet:pilot-1": 20_00, "cr asset:stock place=aurora item=water": 80_00,
      "cr asset:stock place=hold:pilot-1 item=water": 20_00, "cr expense:fee place=aurora purpose=trade": 30},
     ("open", {"balances": [cash(100_00), cash(50_00, "wallet:pilot-1")], "goods": [good("water", 10, 100_00, **AURORA)]}, {}, {"t": 0}),
     ("begin", {"as": "ask", "goods": [good("water", 2)], "from": AURORA}, {**AURORA, "lot": "ask-1", "purpose": "trade"}),
     ("move", {"goods": [good("water", 2)], "from": {"lot": "ask-1"}, "to": {"place": "hold:pilot-1"}, "cash": [{**till(30_00, "wallet:pilot-1"), "to": {"place": "treasury"}}]},
      {"lot": "ask-1", "actor": "pilot-1"}),
     ("spend", {"by": [cash(30)], "into": [line("fee")]}, {**AURORA, "purpose": "trade"}),
     ("close", {}, {"lot": "ask-1"}))

case("317", "317-two-good-deals", "Lantern sells Vega plates that cost 100 cr for 200 cr, and buys crates from Vega for 200 cr", "Cash as before, profit 200 − 100 = 100. Two deals, because other goods came than went",
     {"cr equity:opening": -200_00, "cr asset:cash place=treasury": 100_00, "cr asset:stock place=aurora item=crate": 200_00,
      "cr revenue:goods place=aurora item=plate party=vega": -200_00, "cr expense:goods place=aurora item=plate party=vega": 100_00},
     start(goods=[good("plate", 10, 100_00, **AURORA)]),
     ("sell", {"goods": [good("plate", 10, 200_00)], "by": [cash()]}, {**AURORA, "party": "vega"}),
     ("buy", {"goods": [good("crate", 20, 200_00)], "by": [cash()]}, {**AURORA, "party": "vega"}))

case("317", "317-one-credit", "`pilot-5`, a friend, buys a hauler that cost 80 cr. The price is 1 cr", "What was paid: 1 − 80 = −79",
     {"cr equity:opening": -180_00, "cr asset:cash place=treasury": 101_00, "cr expense:impairment:disposal place=aurora item=hauler lot=ship-1 party=pilot-5": 79_00},
     start(plant=[asset("ship-1", 80_00, item="hauler", **AURORA)]),
     ("sell", {"plant": [asset("ship-1", 1_00)], "by": [cash()]}, {**AURORA, "party": "pilot-5"}))

case("317", "317-sold-for-ten-days", "10 plates that cost 80 cr go to a friend for 100 cr. Ten days later they come back for 101 cr, as agreed", "Not sold. Stock stays 80, the 100 are a loan, 101 − 100 = 1 is interest",
     {"cr equity:opening": -180_00, "cr asset:cash place=treasury": 99_00, "cr asset:stock place=aurora item=plate": 80_00, "cr expense:interest party=pilot-5": 1_00},
     start(goods=[good("plate", 10, 80_00, **AURORA)]),
     ("begin", {"as": "parcel", "goods": [good("plate", 10)], "from": AURORA}, {**AURORA, "lot": "pledge-1", "party": "pilot-5"}),
     ("collect", {"from": [line("borrowed", lot="note-1", dueMs="864020000")], "to": [cash(100_00)]}, {"party": "pilot-5"}),
     ("pay", {"from": [cash()], "to": [line("borrowed", 100_00, lot="note-1")]}, {"party": "pilot-5"}, {"t": 864_020_000}),
     ("spend", {"by": [cash(1_00)], "into": [line("interest")]}, {"party": "pilot-5"}, {"t": 864_020_000}),
     ("close", {"to": AURORA}, {"lot": "pledge-1"}, {"t": 864_020_000}))

case("318", "318-stuck-job", "A job took in 70 cr nine days ago. Cancelling would return goods of 25 cr", "Carry 25, which is 10 of the 28 ore in the pool. Waste 70 − 25 = 45",
     {"cr equity:opening": -170_00, "cr asset:cash place=treasury": 55_00, "cr asset:stock place=foundry item=ore": 70_00, "cr expense:waste place=foundry lot=job-1 purpose=refining": 45_00},
     start(goods=[good("ore", 28, 70_00, **FOUNDRY)]),
     ("begin", {"as": "job", "goods": [good("ore", 10)], "from": FOUNDRY}, {**FOUNDRY, "lot": "job-1", "purpose": "refining"}),
     ("spend", {"by": [cash(45_00)], "into": [into("job-1", "fee")]}, {}),
     ("yield", {"into": [line("waste", 45_00)], "left": "1"}, {"lot": "job-1"}, {"t": 777_600_000}))

case("403", "403-bargain", "A trip of 48 cr brings 8 amber and 4 gravel. Somebody bids 0.10 cr for amber, and others sell it for 9 cr", "0.10 is below 9 ÷ 2 = 4.50, so it is no price, and the units count: 48 × 8 ÷ 12 = 32 and 16",
     {"cr equity:opening": -148_00, "cr asset:cash place=treasury": 100_00, "cr asset:stock place=foundry item=amber": 32_00, "cr asset:stock place=foundry item=gravel": 16_00},
     start(goods=[good("fuel", 8, 48_00, **AURORA)]),
     ("begin", {"as": "run"}, {**QUARRY, "lot": "trip-1", "purpose": "mining"}),
     ("use", {"goods": [good("fuel", 8)], "from": AURORA, "into": [into("trip-1", "fuel")]}),
     ("yield", {"goods": [good("amber", 8), good("gravel", 4)], "to": FOUNDRY, "final": True}, {"lot": "trip-1"}))

case("403.1", "403-gravel", "A trip of 50 cr brings 10 crystals and 40 gravel. The bid for a crystal is 10 cr, nobody bids for gravel", "The crystals are worth 100, so they take all 50. The gravel is unpriced",
     {"cr equity:opening": -150_00, "cr asset:cash place=treasury": 100_00, "cr asset:stock place=foundry item=crystal": 50_00,
      "unpriced:gravel in:mined place=foundry lot=trip-1 purpose=mining": -40, "unpriced:gravel held:free place=foundry": 40},
     start(goods=[good("fuel", 10, 50_00, **AURORA)]),
     ("begin", {"as": "run"}, {**QUARRY, "lot": "trip-1", "purpose": "mining"}),
     ("use", {"goods": [good("fuel", 10)], "from": AURORA, "into": [into("trip-1", "fuel")]}),
     ("yield", {"goods": [good("crystal", 10), good("gravel", 40)], "to": FOUNDRY, "final": True}, {"lot": "trip-1"}))

case("403.1", "403-depth", "A trip of 50 cr brings 10 pearls and 44 gravel. The only bid, 10 cr, is for 4 pearls", "4 pearls take 40. The other 10 go to 6 pearls and 44 gravel: 10 × 6 ÷ 50 = 1.20 and 8.80",
     {"cr equity:opening": -150_00, "cr asset:cash place=treasury": 100_00, "cr asset:stock place=foundry item=pearl": 41_20, "cr asset:stock place=foundry item=gravel": 8_80},
     start(goods=[good("fuel", 10, 50_00, **AURORA)]),
     ("begin", {"as": "run"}, {**QUARRY, "lot": "trip-1", "purpose": "mining"}),
     ("use", {"goods": [good("fuel", 10)], "from": AURORA, "into": [into("trip-1", "fuel")]}),
     ("yield", {"goods": [good("pearl", 10), good("gravel", 44)], "to": FOUNDRY, "final": True}, {"lot": "trip-1"}))

case("403.1", "403-no-bid", "A job of 48 cr makes 2 scrap with a bid of 2 cr and 10 beams that nobody bids for", "Scrap 2 × 2 = 4, beams 48 − 4 = 44",
     {"cr equity:opening": -148_00, "cr asset:cash place=treasury": 100_00, "cr asset:stock place=foundry item=beam": 44_00, "cr asset:stock place=foundry item=scrap": 4_00},
     start(goods=[good("ore", 24, 48_00, **FOUNDRY)]),
     ("begin", {"as": "job", "goods": [good("ore", 24)], "from": FOUNDRY}, {**FOUNDRY, "lot": "job-1", "purpose": "refining"}),
     ("yield", {"used": [good("ore", 24)], "goods": [good("beam", 10), good("scrap", 2)], "final": True}, {"lot": "job-1"}))

case("403.1", "403-advice", "A meal of 20 cr, a trip of 80 cr and advice without a price are sold together for 150 cr", "20, 80 and 150 − 20 − 80 = 50",
     {"cr equity:opening": -100_00, "cr asset:cash place=treasury": 250_00, "cr revenue:service:meal place=aurora party=guests": -20_00,
      "cr revenue:service:trip place=aurora party=guests": -80_00, "cr revenue:service:advice place=aurora party=guests": -50_00},
     start(), ("earn", {"services": [line("meal", 20_00), line("trip", 80_00), line("advice")], "by": [cash(150_00)]}, {**AURORA, "party": "guests"}))

case("403.1", "403-one-price", "4 water and 2 tea cost 96 cr together. The asks are 10 and 20 cr", "Worth 40 and 40, so 96 × 40 ÷ 80 = 48 each",
     {"cr equity:opening": -100_00, "cr asset:cash place=treasury": 4_00, "cr asset:stock place=borealis item=water": 48_00, "cr asset:stock place=borealis item=tea": 48_00},
     start(), ("buy", {"goods": [good("water", 4), good("tea", 2)], "by": [cash()], "total": "9600"}, {"place": "borealis", "party": "vega"}))

case("403.1", "403-own-goods", "A trip of 12 cr moves 10 lamps with a bid of 8 cr, and 20 crates that cost 40 cr and have no bid", "The lamps take part with 80, the crates with 40: 12 × 80 ÷ 120 = 8 and 4",
     {"cr equity:opening": -202_00, "cr asset:cash place=treasury": 100_00, "cr asset:stock place=borealis item=lamp": 58_00, "cr asset:stock place=borealis item=crate": 44_00},
     start(goods=[good("lamp", 10, 50_00, **AURORA), good("crate", 20, 40_00, **AURORA), good("fuel", 4, 12_00, **AURORA)]),
     ("begin", {"as": "run", "goods": [good("lamp", 10), good("crate", 20)], "from": AURORA}, {**AURORA, "lot": "haul-1", "purpose": "haul"}),
     ("use", {"goods": [good("fuel", 4)], "from": AURORA}, {"lot": "haul-1"}),
     ("yield", {"how": "landed", "goods": [good("lamp", 10), good("crate", 20)], "to": {"place": "borealis"}, "final": True}, {"lot": "haul-1"}))

case("804", "804-unknown-party", "Somebody nobody classified buys 9 water for 90 cr", "Sales 90, the buyer named as `stranger`, which the policy does not know",
     {"cr equity:opening": -200_00, "cr asset:cash place=treasury": 190_00, "cr asset:stock place=aurora item=water": 10_00,
      "cr revenue:goods place=aurora item=water purpose=trade party=stranger": -90_00, "cr expense:goods place=aurora item=water purpose=trade party=stranger": 90_00},
     start(goods=[good("water", 10, 100_00, **AURORA)]),
     ("sell", {"goods": [good("water", 9, 90_00)], "by": [cash()]}, {**AURORA, "purpose": "trade", "party": "stranger"}))

case("804", "804-no-purpose", "Upkeep of 108 cr, and nobody knows what 11 cr of it were for", "42 + 35 + 20 = 97 by purpose, 11 without one",
     {"cr equity:opening": -200_00, "cr asset:cash place=treasury": 92_00, "cr expense:upkeep purpose=trade": 42_00, "cr expense:upkeep purpose=search": 35_00,
      "cr expense:upkeep purpose=haul": 20_00, "cr expense:upkeep": 11_00},
     start(200_00), ("spend", {"by": [cash()], "into": [line("upkeep", 42_00, purpose="trade"), line("upkeep", 35_00, purpose="search"),
                                                     line("upkeep", 20_00, purpose="haul"), line("upkeep", 11_00)]}))

case("804", "804-open-receipt", "Of 52 cr that came in, 5 cr have no explanation", "Services 47, unexplained 5, never revenue 52",
     {"cr equity:opening": -100_00, "cr asset:cash place=treasury": 152_00, "cr revenue:service:guest place=aurora purpose=guest-water party=guests": -47_00,
      "cr equity:unidentified place=treasury": -5_00},
     start(), ("earn", {"services": [line("guest")], "by": [cash(47_00)]}, {**AURORA, "purpose": "guest-water", "party": "guests"}),
     ("count", {"cash": [till(152_00)]}))

case("806", "806-next-day", "On day 7 10 plates that cost 80 cr go to Vega for 100 cr. On day 8 they come back for 101 cr", "On day 7 there was no sale: the plates stand at 80, and 100 are owed. 101 − 100 = 1 is a cost of day 8",
     {"cr equity:opening": -180_00, "cr asset:cash place=treasury": 99_00, "cr asset:stock place=aurora item=plate": 80_00, "cr expense:other place=aurora item=plate party=vega": 1_00},
     start(goods=[good("plate", 10, 80_00, **AURORA)]),
     ("sell", {"goods": [good("plate", 10, 100_00)], "by": [cash()]}, {**AURORA, "party": "vega"}, {"t": 600_000_000}),
     ("buy", {"goods": [good("plate", 10, 101_00)], "by": [cash()]}, {**AURORA, "party": "vega"}, {"t": 640_000_000}),
     then={604_800_000: {"cr equity:opening": -180_00, "cr asset:cash place=treasury": 200_00, "cr asset:stock place=aurora item=plate lot=e2": 80_00, "cr liability:borrowed lot=e2 party=vega": -100_00,
                        "item:plate in:opening place=aurora": -10, "item:plate held:away place=aurora lot=e2 party=vega": 10}})

case("1001", "1001-another-purpose", "A haul burned fuel for 9 cr. Afterwards the leader gives 3 cr of it to the guests", "Haul 9 − 3 = 6, guests 3. The entry names the decision, and the first one stays as it was",
     {"cr equity:opening": -100_00, "cr asset:cash place=treasury": 91_00, "cr expense:fuel purpose=haul": 6_00, "cr expense:fuel purpose=guest-water": 3_00},
     start(), ("spend", {"by": [cash(9_00)], "into": [line("fuel")]}, {"purpose": "haul"}),
     ("post", {"moves": [{"unit": "cr", "amount": str(3_00), "from": {"account": "expense:fuel", "purpose": "haul"}, "to": {"account": "expense:fuel", "purpose": "guest-water"}}],
               "note": "The water would have run out"}))

MINIMUM = {11: ["303-unpriced-pool"], 12: ["203-explained-in-part"], 13: ["205-one-tick"], 14: ["304-mining"], 15: ["305-idle-capacity"], 16: ["302-buy-order"], 17: ["309-wreck"],
           18: ["317-round-trip", "317-bought-first"], 19: ["318-stuck-job"], 20: ["804-unknown-party"], 21: ["804-no-purpose"], 22: ["804-open-receipt"]}
