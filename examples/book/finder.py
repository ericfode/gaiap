"""Every row of the standard's event finder, the events that say it and the moves it must give."""

from say import asset, cash, good, into, life, line, till

FINDER = []
AURORA, FOUNDRY = {"place": "aurora"}, {"place": "foundry"}
VEGA = {"place": "aurora", "party": "vega", "purpose": "trade", "actor": "pilot-1"}
KESTREL = {**VEGA, "party": "kestrel"}


def row(title, moves, *events, note=""):
    FINDER.append({"section": SECTION, "title": title, "moves": moves, "events": list(events), "note": note})


SECTION = "Gaps and changes of the game"
row("The books begin with a count",
    ["equity:opening → asset:cash", "equity:opening → asset:stock", "equity:opening → asset:plant", "in:opening → held:free", "in:opening → held:service"],
    ("open", {
        "balances": [cash(10000000), cash(50000, "wallet:pilot-1")],
        "goods": [good("water", 1000, 1000000, **AURORA), good("fuel", 1000, 500000, **AURORA), good("kit", 100, 400000, **AURORA),
                  good("module", 10, 100000, **AURORA), good("probe", 5, 100000, **AURORA), good("meal", 100, 20000, **AURORA),
                  good("charge", 100, 30000, **AURORA), good("flask", 100, 8000, **AURORA), good("ore", 1000, 200000, **FOUNDRY), good("scrap", 100, 5000, **FOUNDRY)],
        "plant": [asset("mill-1", 1000000, item="mill", **FOUNDRY)]}))

SECTION = "Buying and selling"
row("Buy from the market", ["asset:cash → asset:stock", "in:bought → held:free"],
    ("buy", {"goods": [good("water", 10, 9600)], "charges": [line("fee", 100), line("tax", 300)], "by": [cash()]}, KESTREL))
row("Sell on the market", ["revenue:goods → asset:cash", "asset:cash → expense:fee", "asset:stock → expense:goods", "held:free → out:sold"],
    ("sell", {"goods": [good("water", 4, 6000)], "charges": [line("fee", 200)], "by": [cash()]}, VEGA))
row("The Galactic Reserve adds to the price", ["revenue:support → asset:cash"],
    ("collect", {"from": [line("support", 40)], "to": [cash()]}, {**AURORA, "party": "reserve", "purpose": "trade"}))
row("Post a buy order", ["asset:cash → asset:restricted"],
    ("begin", {"as": "bid", "cash": [till(4040)], "committed": "4040"}, {**AURORA, "lot": "bid-1", "purpose": "trade"}))
row("Buy order fills", ["asset:restricted → asset:stock", "in:bought → held:free"],
    ("buy", {"goods": [good("water", 2, 1800)], "charges": [line("fee", 18)], "by": [line("escrow")]}, {"lot": "bid-1", "party": "kestrel"}))
row("Better price, or order cancelled", ["asset:restricted → asset:cash"],
    ("move", {"cash": [{"amount": "202"}], "from": {"lot": "bid-1"}, "to": {"place": "treasury"}}, {"lot": "bid-1"}),
    ("close", {"cash": [till()]}, {"lot": "bid-1"}))
row("Post a sell order", ["held:free → held:reserved"],
    ("begin", {"as": "ask", "goods": [good("water", 10)], "from": AURORA}, {**AURORA, "lot": "ask-1", "purpose": "trade"}))
row("Sell order fills", ["revenue:goods → asset:cash", "asset:cash → expense:fee", "asset:stock → expense:goods", "held:reserved → out:sold"],
    ("sell", {"goods": [good("water", 4, 6000)], "from": {"lot": "ask-1"}, "charges": [line("fee", 60)], "by": [cash()]}, {"lot": "ask-1", "party": "vega"}))
row("One call sells some and lists the rest",
    ["revenue:goods → asset:cash", "asset:stock → expense:goods", "held:free → out:sold", "held:free → held:reserved"],
    ("sell", {"goods": [good("water", 3, 4500)], "by": [cash()]}, VEGA),
    ("begin", {"as": "ask", "goods": [good("water", 5)], "from": AURORA}, {**AURORA, "lot": "ask-2", "purpose": "trade"}))
row("Own order filled by an own pilot", ["asset:cash → expense:fee", "held:reserved → held:free"],
    ("move", {"goods": [good("water", 2)], "from": {"lot": "ask-2"}, "to": {"place": "hold:pilot-1"}, "cash": [{**till(3000, "wallet:pilot-1"), "to": {"place": "treasury"}}]}, {"lot": "ask-2", "actor": "pilot-1"}),
    ("spend", {"by": [cash(30)], "into": [line("fee")]}, {**AURORA, "purpose": "trade"}), note="The money in the same event keeps the price")
row("Sell now, be paid later",
    ["revenue:goods → asset:receivable", "asset:stock → expense:goods", "held:free → out:sold", "asset:receivable → asset:cash"],
    ("sell", {"goods": [good("water", 2, 3000)], "by": [line("receivable", lot="bill-1", dueMs="900000")]}, VEGA),
    ("collect", {"from": [line("receivable", lot="bill-1")], "to": [cash(3000)]}, {"party": "vega"}))
row("Receive an advance, then finish the work", ["liability:unearned → asset:cash", "revenue:service → liability:unearned"],
    ("collect", {"from": [line("unearned", lot="survey-1")], "to": [cash(7200)]}, {"party": "vega"}),
    ("earn", {"services": [line("survey")], "by": [line("unearned", 7200, lot="survey-1")]}, {"party": "vega", "purpose": "search"}))
row("Barter", ["asset:stock → asset:stock", "held:free → out:sold", "in:bought → held:free"],
    ("buy", {"goods": [good("plate", 8)], "give": [good("ore", 10)]}, {**FOUNDRY, "party": "kestrel", "purpose": "trade"}))
row("Sell intel, maps, advice or safe passage", ["revenue:service → asset:cash"],
    ("earn", {"services": [line("intel")], "by": [cash(900)]}, {"party": "vega", "purpose": "search", "actor": "pilot-2"}))
row("Sell to a member at cost in the company store", ["asset:stock → asset:stock", "held:free → held:free", "asset:cash → asset:cash"],
    ("move", {"goods": [good("water", 1)], "from": AURORA, "to": {"place": "hold:pilot-1"}, "cash": [{**till(1000, "wallet:pilot-1"), "to": {"place": "treasury"}}]}, {"actor": "pilot-1"}),
    note="Outside the group it is a sale to a related party")
row("Sell and buy back from the same party",
    ["revenue:goods → asset:cash", "asset:stock → expense:goods", "held:free → out:sold", "asset:cash → revenue:goods", "expense:goods → asset:stock",
     "out:sold → held:free", "liability:borrowed → asset:cash", "held:free → held:away", "held:away → held:free", "asset:cash → liability:borrowed",
     "asset:cash → expense:other"],
    ("sell", {"goods": [good("water", 10, 20000)], "by": [cash()]}, {**VEGA, "party": "pilot-5"}),
    ("buy", {"goods": [good("water", 10, 21000)], "by": [cash()]}, {**VEGA, "party": "pilot-5"}),
    note="Within the idle limit nobody has to say so. The first entry is corrected: the buyer only had the goods, and the money was owed. Only the difference stays. `of` names a sale that is older. What you bought first and hand back was never bought")
row("Sale stock would bring less than it cost", ["asset:writedown → expense:impairment"],
    ("impair", {"goods": [good("flask", 60, 1200)], "cause": "price"}, AURORA))

SECTION = "Getting goods"
row("A trip starts and burns fuel", ["asset:stock → asset:wip", "held:free → out:used"],
    ("begin", {"as": "run"}, {"place": "quarry", "lot": "trip-1", "purpose": "mining", "actor": "pilot-1"}),
    ("use", {"goods": [good("fuel", 10)], "from": AURORA, "into": [into("trip-1", "fuel")]}, {"purpose": "mining"}))
row("Pay a toll, a tow or safe passage on the way", ["asset:cash → asset:wip", "asset:cash → expense:fee"],
    ("spend", {"by": [cash(40, "wallet:pilot-1")], "into": [into("trip-1", "fee")]}, {"party": "vega", "actor": "pilot-1"}),
    ("spend", {"by": [cash(60, "wallet:pilot-1")], "into": [line("fee")]}, {"party": "vega", "purpose": "trade", "actor": "pilot-1"}), note="Without a trip it is a cost at once")
row("Mined or hunted goods land", ["asset:wip → asset:stock", "in:mined → held:free"],
    ("yield", {"goods": [good("ore", 24), good("gas", 16)], "to": FOUNDRY, "left": "10"}, {"lot": "trip-1"}))
row("Loot or salvage lands", ["asset:wip → asset:stock", "in:looted → held:free", "in:salvaged → held:free"],
    ("yield", {"goods": [good("plate", 2, how="looted"), good("scrap", 4, how="salvaged")], "to": FOUNDRY, "final": True}, {"lot": "trip-1"}))
row("Sell a wreck to a yard, keep its modules",
    ["asset:stock → asset:wip", "held:free → out:used", "asset:wip → asset:stock", "in:salvaged → held:free", "revenue:goods → asset:cash", "asset:stock → expense:goods", "held:free → out:sold"],
    ("begin", {"as": "run"}, {"place": "aurora", "lot": "tow-1", "purpose": "search", "actor": "pilot-2"}),
    ("use", {"goods": [good("fuel", 6)], "from": AURORA}, {"lot": "tow-1"}),
    ("yield", {"how": "salvaged", "goods": [good("wreck", 1), good("module", 1)], "to": AURORA, "final": True}, {"lot": "tow-1"}),
    ("sell", {"goods": [good("wreck", 1, 5000)], "by": [cash()]}, {**AURORA, "party": "yard", "purpose": "search"}),
    note="The wreck is stock for a moment, so its cost passes through the shelf")
row("A trip brings nothing", ["asset:stock → asset:wip", "held:free → out:used", "asset:cash → asset:wip", "asset:wip → expense:fuel", "asset:wip → expense:supplies"],
    ("begin", {"as": "run"}, {"place": "aurora", "lot": "search-1", "purpose": "search", "actor": "pilot-2"}),
    ("use", {"goods": [good("fuel", 4)], "from": AURORA, "into": [into("search-1", "fuel")]}, {"purpose": "search"}),
    ("spend", {"by": [cash(300)], "into": [into("search-1", "supplies")]}, {"purpose": "search"}),
    ("close", {"into": [line("kind")]}, {"lot": "search-1"}))
row("Receive goods as a gift", ["in:given → held:free"], ("gain", {"how": "given", "goods": [good("gas", 5, None)]}, {**FOUNDRY, "party": "kestrel"}))

SECTION = "Making"
row("Queue a job", ["asset:cash → asset:restricted", "held:free → held:reserved"],
    ("begin", {"as": "job", "goods": [good("ore", 30)], "cash": [till(900)], "from": FOUNDRY, "makes": [good("plate", 12)], "recipe": "plate-2", "with": "mill-1"},
     {**FOUNDRY, "lot": "job-1", "purpose": "refining", "actor": "pilot-2"}),
    note="`makes` says what it will give, `recipe` how, `with` which machine does it")
row("A run starts", ["asset:stock → asset:wip", "asset:restricted → asset:wip", "liability:payable → asset:wip", "held:reserved → held:job"],
    ("use", {"goods": [good("ore", 20)], "from": {"lot": "job-1"}}, {"lot": "job-1"}),
    ("spend", {"by": [line("escrow", 600)], "into": [into("job-1", "fee")]}, {"lot": "job-1"}),
    ("spend", {"by": [line("payable", 500, lot="rent-1")], "into": [into("job-1", "upkeep")]}, {"lot": "job-1", "party": "yard"}))
row("A run ends", ["asset:wip → asset:stock", "held:job → out:spent", "in:made → held:free"],
    ("yield", {"goods": [good("plate", 8)], "left": "8", "to": FOUNDRY}, {"lot": "job-1"}))
row("Cancel a job",
    ["asset:cash → asset:restricted", "held:free → held:reserved", "asset:restricted → asset:wip", "asset:restricted → asset:cash", "asset:wip → expense:waste", "held:reserved → held:free"],
    ("begin", {"as": "job", "goods": [good("ore", 6)], "cash": [till(400)], "from": FOUNDRY}, {**FOUNDRY, "lot": "job-2", "purpose": "refining"}),
    ("spend", {"by": [line("escrow", 100)], "into": [into("job-2", "fee")]}, {"lot": "job-2"}),
    ("close", {"to": FOUNDRY, "cash": [till()], "into": [line("waste")]}, {"lot": "job-2"}))
row("Facility stands idle", ["liability:payable → expense:idle"],
    ("spend", {"by": [line("payable", 2000, lot="rent-1")], "into": [line("idle")]}, {**FOUNDRY, "party": "yard", "purpose": "refining"}))
row("Recycle goods", ["held:free → held:reserved", "asset:stock → asset:wip", "held:reserved → held:job", "asset:wip → asset:stock", "held:job → out:spent", "in:made → held:free"],
    ("begin", {"as": "job", "goods": [good("scrap", 20)], "from": FOUNDRY}, {**FOUNDRY, "lot": "recycle-1", "purpose": "refining"}),
    ("yield", {"used": [good("scrap", 20)], "goods": [good("ore", 5)], "final": True, "to": FOUNDRY}, {"lot": "recycle-1"}))
row("A machine converts goods without a record",
    ["held:free → held:reserved", "asset:stock → asset:wip", "held:reserved → held:job", "asset:wip → asset:stock", "held:job → out:spent", "in:made → held:free"],
    ("begin", {"as": "job", "goods": [good("ore", 12)], "from": FOUNDRY, "basis": "estimated"}, {**FOUNDRY, "lot": "press-1", "purpose": "refining"}),
    ("yield", {"used": [good("ore", 12)], "goods": [good("plate", 4)], "final": True, "to": FOUNDRY, "basis": "estimated"}, {"lot": "press-1"}),
    note="From two counts and the recipe, so its basis is `estimated`")
row("A farm or herd cycle",
    ["held:free → held:reserved", "asset:stock → asset:wip", "held:reserved → held:job", "asset:wip → asset:stock", "held:job → out:spent", "in:made → held:free"],
    ("begin", {"as": "job", "goods": [good("water", 8)], "from": AURORA}, {**AURORA, "lot": "herd-1", "purpose": "guest-water"}),
    ("yield", {"used": [good("water", 8)], "goods": [good("milk", 6), good("egg", 12)], "final": True, "to": AURORA}, {"lot": "herd-1"}))
row("Unpack a fuel cell",
    ["held:free → held:reserved", "asset:stock → asset:wip", "held:reserved → held:job", "asset:wip → asset:stock", "held:job → out:spent", "in:made → held:free", "asset:cash → asset:stock", "in:bought → held:free"],
    ("buy", {"goods": [good("cell", 1, 5000)], "by": [cash()]}, {**AURORA, "party": "vega"}),
    ("begin", {"as": "job", "goods": [good("cell", 1)], "from": AURORA}, {**AURORA, "lot": "cell-1", "purpose": "haul"}),
    ("yield", {"used": [good("cell", 1)], "goods": [good("fuel", 9), good("can", 1)], "final": True, "to": AURORA}, {"lot": "cell-1"}))

SECTION = "Moving and carrying"
row("Move goods between own places",
    ["asset:stock → asset:stock", "asset:stock → asset:wip", "asset:wip → asset:stock", "held:free → held:transit", "held:transit → held:free", "held:free → out:used"],
    ("begin", {"as": "run", "goods": [good("water", 50)], "from": AURORA}, {**AURORA, "lot": "haul-1", "purpose": "haul", "actor": "pilot-1"}),
    ("use", {"goods": [good("fuel", 5)], "from": AURORA, "into": [into("haul-1", "fuel")]}, {"purpose": "haul"}),
    ("yield", {"how": "landed", "goods": [good("water", 50)], "to": {"place": "borealis"}, "final": True}, {"lot": "haul-1"}))
row("Hand a package to an outside carrier", ["asset:cash → asset:restricted", "asset:cash → asset:wip", "held:free → held:away"],
    ("begin", {"as": "parcel", "goods": [good("plate", 5)], "from": FOUNDRY, "cash": [till(800)]}, {**FOUNDRY, "lot": "crate-1", "party": "kestrel", "purpose": "haul"}),
    ("spend", {"by": [cash(25)], "into": [into("crate-1", "fee")]}, {"party": "reserve", "purpose": "haul"}))
row("It arrives at an own place", ["asset:restricted → asset:wip", "asset:wip → asset:stock", "held:away → held:free"],
    ("spend", {"by": [line("escrow", 800)], "into": [into("crate-1", "freight")]}, {"lot": "crate-1"}),
    ("yield", {"goods": [good("plate", 5)], "to": AURORA, "final": True}, {"lot": "crate-1"}), note="The reward joins the fee in the lot first, then both go to the goods")
row("It arrives at the buyer",
    ["asset:cash → asset:restricted", "asset:cash → asset:wip", "held:free → held:away", "revenue:goods → asset:receivable", "asset:stock → expense:goods",
     "asset:restricted → expense:freight", "asset:wip → expense:freight", "held:away → out:sold"],
    ("begin", {"as": "parcel", "goods": [good("plate", 3)], "from": FOUNDRY, "cash": [till(800)]}, {**FOUNDRY, "lot": "crate-2", "party": "kestrel", "purpose": "trade"}),
    ("spend", {"by": [cash(25)], "into": [into("crate-2", "fee")]}, {"party": "reserve", "purpose": "trade"}),
    ("sell", {"goods": [good("plate", 3, 9000)], "from": {"lot": "crate-2"}, "by": [line("receivable", lot="bill-2")]}, {"party": "vega", "purpose": "trade"}),
    ("spend", {"by": [line("escrow", 800)], "into": [line("freight")]}, {"lot": "crate-2"}),
    ("close", {"into": [line("freight")]}, {"lot": "crate-2"}))
row("It fails or comes back",
    ["asset:cash → asset:restricted", "asset:cash → asset:wip", "held:free → held:away", "asset:restricted → asset:cash", "asset:wip → expense:freight", "held:away → held:free"],
    ("begin", {"as": "parcel", "goods": [good("ore", 5)], "from": FOUNDRY, "cash": [till(800)]}, {**FOUNDRY, "lot": "crate-3", "party": "kestrel", "purpose": "haul"}),
    ("spend", {"by": [cash(25)], "into": [into("crate-3", "fee")]}, {"party": "reserve", "purpose": "haul"}),
    ("close", {"to": FOUNDRY, "cash": [till()], "into": [line("freight")]}, {"lot": "crate-3"}))
row("Prepare to move a mobile base or a station, then move it", ["held:free → held:reserved", "asset:stock → expense:fuel", "held:reserved → out:used"],
    ("begin", {"as": "reserve", "goods": [good("fuel", 40)], "from": AURORA}, {**AURORA, "lot": "jump-1", "purpose": "fleet", "actor": "pilot-3"}),
    ("use", {"goods": [good("fuel", 40)], "from": {"lot": "jump-1"}, "into": [line("fuel")]}, {"lot": "jump-1"}),
    ("close", {}, {"lot": "jump-1"}), note="The fuel waits until it moves")
row("Carry a package for others and deliver it", ["custody:owner → held:custody", "held:custody → custody:owner", "revenue:service → asset:cash"],
    ("begin", {"as": "custody", "goods": [good("glass", 5)], "exposed": "11000"}, {"place": "hold:pilot-1", "lot": "job-for-vega", "party": "vega", "purpose": "haul", "actor": "pilot-1"}),
    ("close", {}, {"lot": "job-for-vega"}), ("earn", {"services": [line("freight")], "by": [cash(800)]}, {"party": "vega", "purpose": "haul", "actor": "pilot-1"}))
row("Lose a package of others", ["custody:owner → held:custody", "held:custody → custody:owner", "liability:payable → expense:penalty"],
    ("begin", {"as": "custody", "goods": [good("glass", 2)], "exposed": "5000"}, {"place": "hold:pilot-1", "lot": "lost-crate", "party": "vega", "purpose": "haul"}),
    ("lose", {"cause": "raid", "goods": [good("glass", 2)], "from": {"lot": "lost-crate"}}, {"lot": "lost-crate"}),
    ("spend", {"by": [line("payable", 5000)], "into": [line("penalty")]}, {"lot": "lost-crate"}),
    ("close", {}, {"lot": "lost-crate"}))
row("Deliver late", ["asset:cash → expense:penalty"], ("spend", {"by": [cash(50)], "into": [line("penalty")]}, {"party": "vega", "purpose": "haul"}))
row("A hired carrier loses your goods",
    ["held:free → held:away", "asset:stock → expense:loss", "held:away → out:lost", "revenue:recovery → asset:receivable"],
    ("begin", {"as": "parcel", "goods": [good("ore", 10)], "from": FOUNDRY}, {**FOUNDRY, "lot": "crate-4", "party": "kestrel", "purpose": "haul"}),
    ("lose", {"cause": "carrier", "goods": [good("ore", 10)], "from": {"lot": "crate-4"}}, {"lot": "crate-4"}),
    ("apply", {"from": [line("recovery")], "to": [line("receivable", 2000)]}, {"lot": "crate-4"}),
    ("close", {}, {"lot": "crate-4"}))
row("Others post freight at an own station", ["revenue:service → asset:cash"],
    ("earn", {"services": [line("freight")], "by": [cash(2500)]}, {**AURORA, "party": "vega", "purpose": "trade"}),
    ("begin", {"as": "contract", "exposed": "20000"}, {**AURORA, "lot": "cover-1", "party": "vega", "purpose": "trade"}),
    ("close", {}, {"lot": "cover-1"}),
    ("earn", {"services": [line("premium")], "by": [cash(600)]}, {**AURORA, "party": "vega", "purpose": "trade"}), note="The fee when it is posted, the premium when the contract ends")
row("A package insured at an own station is lost", ["asset:cash → expense:credit", "revenue:recovery → asset:cash"],
    ("spend", {"by": [cash(20000)], "into": [line("credit")]}, {**AURORA, "party": "vega", "purpose": "trade"}),
    ("collect", {"from": [line("recovery")], "to": [cash(30000)]}, {**AURORA, "party": "kestrel", "purpose": "trade"}), note="What the carrier pays back is a recovery")
row("Passengers arrive", ["revenue:service → asset:cash", "asset:stock → expense:supplies", "held:free → out:used"],
    ("earn", {"services": [line("fare")], "by": [cash(3000)]}, {"party": "guests", "purpose": "haul", "actor": "pilot-1"}),
    ("use", {"goods": [good("meal", 3)], "from": AURORA, "into": [line("supplies")]}, {"purpose": "haul", "actor": "pilot-1"}))
row("A guest pays the station", ["revenue:service → asset:cash", "asset:stock → expense:supplies", "held:free → out:used"],
    ("earn", {"services": [line("guest")], "by": [cash(1300)]}, {**AURORA, "party": "guests", "purpose": "guest-water"}),
    ("use", {"goods": [good("water", 1)], "into": [line("supplies")]}, {**AURORA, "purpose": "guest-water"}))
row("Outsiders pay market fees, tolls, repairs or rent at an own station", ["revenue:service → asset:cash"],
    ("earn", {"services": [line("toll")], "by": [cash(70)]}, {**AURORA, "party": "vega", "purpose": "trade"}))
row("Outsiders buy fuel from the own tank", ["revenue:goods → asset:cash", "asset:stock → expense:goods", "held:free → out:sold"],
    ("sell", {"goods": [good("fuel", 2, 1600)], "by": [cash()]}, VEGA))

SECTION = "Ships, stations and facilities"
row("Buy a ship or facility", ["asset:cash → asset:plant", "in:bought → held:service"],
    ("buy", {"plant": [asset("ship-1", 800000, item="hauler", residual="100000", life=life("jumps", 100))], "by": [cash()]}, {**AURORA, "party": "yard", "purpose": "fleet"}))
row("Commission a ship", ["asset:cash → asset:restricted", "asset:restricted → asset:plant", "in:made → held:service"],
    ("begin", {"as": "build", "cash": [till(300000)]}, {**AURORA, "lot": "hull-2", "party": "yard", "purpose": "fleet"}),
    ("spend", {"by": [line("escrow", 300000)], "into": [into("hull-2")]}, {"lot": "hull-2"}),
    ("yield", {"plant": [asset("ship-2", item="scout")], "final": True, "to": AURORA}, {"lot": "hull-2"}))
row("Cancel a commission",
    ["asset:cash → asset:restricted", "asset:restricted → asset:plant", "asset:restricted → asset:cash", "asset:restricted → asset:stock", "asset:plant → expense:waste", "in:bought → held:free"],
    ("begin", {"as": "build", "cash": [till(50000)]}, {**AURORA, "lot": "hull-3", "party": "yard", "purpose": "fleet"}),
    ("spend", {"by": [line("escrow", 5000)], "into": [into("hull-3")]}, {"lot": "hull-3"}),
    ("buy", {"goods": [good("plate", 10, 12000)], "by": [line("escrow", 12000)]}, {**AURORA, "lot": "hull-3", "party": "yard"}),
    ("close", {"cash": [till()], "into": [line("waste")]}, {"lot": "hull-3"}), note="Parts that the yard had bought for you come to you")
row("Found a station, outpost or gate", ["asset:cash → asset:plant", "asset:stock → asset:plant", "held:free → out:spent", "in:made → held:service", "asset:cash → asset:stock", "in:bought → held:free"],
    ("buy", {"goods": [good("core", 1, 600000)], "by": [cash()]}, {**AURORA, "party": "yard"}),
    ("begin", {"as": "build"}, {"place": "borealis", "lot": "found-1", "purpose": "fleet"}),
    ("use", {"goods": [good("core", 1)], "from": AURORA, "into": [into("found-1")]}, {"purpose": "fleet"}),
    ("spend", {"by": [cash(400000)], "into": [into("found-1", "fee")]}, {"party": "empire"}),
    ("yield", {"plant": [asset("borealis-station", item="station")], "final": True}, {"lot": "found-1"}))
row("Build or improve", ["asset:stock → asset:plant", "asset:cash → asset:plant", "held:free → out:spent"],
    ("use", {"goods": [good("kit", 5)], "from": AURORA, "into": [into("borealis-station")]}, {"purpose": "fleet"}),
    ("spend", {"by": [cash(20000)], "into": [into("borealis-station")]}, {"purpose": "fleet", "party": "yard"}))
row("Fit a module", ["asset:stock → asset:plant", "held:free → held:service", "asset:plant → asset:stock", "held:service → held:free"],
    ("move", {"goods": [good("module", 2)], "from": AURORA, "to": {"lot": "ship-2"}}, {"purpose": "fleet"}),
    ("move", {"goods": [good("module", 1)], "from": {"lot": "ship-2"}, "to": AURORA}, {"purpose": "fleet"}), note="Taken off, it goes back")
row("Repair, hire replacement crew, treat the injured", ["asset:cash → expense:upkeep", "asset:stock → expense:upkeep", "held:free → out:used"],
    ("spend", {"by": [cash(1500)], "into": [line("upkeep")]}, {**AURORA, "lot": "ship-1", "purpose": "fleet"}),
    ("use", {"goods": [good("kit", 1)], "from": AURORA, "into": [line("upkeep")]}, {"lot": "ship-1", "purpose": "fleet"}))
row("Station upkeep of a cycle", ["asset:stock → expense:upkeep", "held:free → out:used"],
    ("use", {"goods": [good("kit", 1), good("fuel", 2)], "into": [line("upkeep")]}, {**AURORA, "purpose": "guest-water"}))
row("Rent of a finished cycle", ["liability:payable → expense:upkeep", "asset:cash → liability:payable"],
    ("spend", {"by": [line("payable", 300, lot="rent-2")], "into": [line("upkeep")]}, {**FOUNDRY, "party": "yard", "purpose": "refining"}),
    ("pay", {"from": [cash()], "to": [line("payable", 300, lot="rent-2")]}, {"party": "yard"}))
row("Rent a facility out", ["liability:unearned → asset:cash", "revenue:service → liability:unearned"],
    ("collect", {"from": [line("unearned", lot="lease-1")], "to": [cash(1000)]}, {"party": "vega"}),
    ("earn", {"services": [line("rent")], "by": [line("unearned", 100, lot="lease-1")]}, {**FOUNDRY, "party": "vega", "purpose": "refining"}))
row("Buy a berth or a permit with an end date", ["asset:cash → asset:right", "memo:contra → memo:life"],
    ("begin", {"as": "right", "cash": [till(6000)], "life": life("days", 30)}, {"place": "borealis", "lot": "berth-1", "party": "empire", "purpose": "trade"}))
row("Buy a licence for a ship design", ["asset:cash → asset:right"],
    ("begin", {"as": "right", "cash": [till(50000)]}, {"lot": "hull-licence", "party": "empire", "purpose": "fleet"}), note="No end date, so nothing wears")
row("Wear, by a rule others can check", ["asset:wear → expense:wear", "memo:life → memo:contra"],
    ("wear", {"units": "5", "into": [line("wear")]}, {"lot": "ship-1", "purpose": "haul"}))
row("Dismantle, or scrap a ship",
    ["asset:cash → asset:plant", "in:bought → held:service", "asset:plant → asset:stock", "asset:plant → expense:impairment", "held:service → out:spent", "in:salvaged → held:free"],
    ("buy", {"plant": [asset("outpost-1", 160000, item="outpost")], "by": [cash()]}, {"place": "quarry", "party": "vega"}),
    ("yield", {"goods": [good("core", 1, 60000)], "into": [line("disposal")], "final": True, "to": {"place": "quarry"}}, {"lot": "outpost-1", "purpose": "fleet"}))
row("Sell a ship, facility or station", ["asset:plant → asset:cash", "revenue:gain → asset:cash", "asset:cash → expense:fee", "asset:plant → expense:impairment", "held:service → out:sold"],
    ("sell", {"plant": [asset("ship-2", 400000)], "charges": [line("fee", 4000)], "by": [cash()]}, {"party": "vega", "purpose": "fleet"}),
    ("sell", {"plant": [asset("borealis-station", 1000000)], "by": [cash()]}, {"party": "vega", "purpose": "fleet"}), note="A ship above its carrying amount, then a station below it")
row("Buy a station with everything in it", ["asset:cash → asset:plant", "asset:cash → asset:stock", "in:bought → held:service", "in:bought → held:free"],
    ("buy", {"total": "840000", "plant": [asset("farm-1", item="farm", weight="500000"), asset("ship-4", item="scout", weight="100000")],
             "goods": [good("water", 100)], "by": [cash()]}, {"place": "borealis", "party": "yard", "purpose": "fleet"}),
    note="One price for all of it. The water takes part with its ask, the others with the cost of their materials in `weight`")
row("Deliver a captured ship", ["asset:stock → asset:wip", "held:free → out:used", "asset:wip → asset:plant", "in:looted → held:service"],
    ("begin", {"as": "run"}, {**AURORA, "lot": "raid-1", "purpose": "fleet", "actor": "pilot-3"}),
    ("use", {"goods": [good("fuel", 20), good("charge", 10)], "from": AURORA}, {"lot": "raid-1"}),
    ("yield", {"how": "looted", "plant": [asset("ship-5", item="corsair")], "final": True, "to": AURORA}, {"lot": "raid-1"}))
row("Launch a drone or set a beacon", ["asset:stock → asset:plant", "held:free → held:service", "asset:plant → asset:stock", "held:service → held:free"],
    ("begin", {"as": "plant", "goods": [good("probe", 1)], "from": AURORA, "life": life("hours", 20)}, {**AURORA, "lot": "probe-1", "purpose": "search"}),
    ("close", {"to": AURORA}, {"lot": "probe-1"}), note="Recalled, it goes back")
row("Lay a mine, fire ammunition", ["asset:stock → expense:supplies", "held:free → out:used"],
    ("use", {"goods": [good("charge", 3)], "into": [line("supplies")]}, {**AURORA, "purpose": "fleet", "actor": "pilot-3"}))
row("Fight in the arena", ["asset:stock → expense:supplies", "held:free → out:used"],
    ("use", {"goods": [good("charge", 2)], "into": [line("supplies")]}, {**AURORA, "purpose": "fleet", "actor": "pilot-3"}), note="The ship comes back whole")
row("A ship's generator feeds a station", ["asset:stock → expense:upkeep", "asset:stock → expense:aid", "held:free → out:used", "held:free → out:given"],
    ("use", {"goods": [good("fuel", 3)], "into": [line("upkeep")]}, {**AURORA, "purpose": "guest-water", "actor": "pilot-3"}),
    ("use", {"goods": [good("fuel", 3)], "into": [line("aid")]}, {**AURORA, "party": "vega", "actor": "pilot-3"}), note="An own station, then the station of somebody else")
row("A store is confiscated or cannot be reached", ["held:free → held:away"],
    ("begin", {"as": "parcel", "goods": [good("water", 5)], "from": {"place": "borealis"}}, {"place": "borealis", "lot": "out-of-reach", "party": "empire"}),
    note="Same cost, with someone else")

SECTION = "Loss and rescue"
row("Lose a ship with its cargo and the jobs on board",
    ["held:free → held:reserved", "asset:stock → asset:wip", "held:reserved → held:job", "asset:plant → expense:loss", "asset:stock → expense:loss", "asset:wip → expense:loss",
     "held:service → out:lost", "held:free → out:lost", "held:job → out:lost"],
    ("move", {"goods": [good("water", 16)], "from": AURORA, "to": {"place": "hold:pilot-2"}}, {"purpose": "haul", "actor": "pilot-2"}),
    ("begin", {"as": "job", "goods": [good("water", 6)], "from": {"place": "hold:pilot-2"}}, {"place": "hold:pilot-2", "lot": "still-1", "purpose": "haul", "actor": "pilot-2"}),
    ("use", {"goods": [good("water", 6)], "from": {"lot": "still-1"}}, {"lot": "still-1"}),
    ("lose", {"cause": "raid", "plant": [asset("ship-4")], "goods": [good("water", 10)], "from": {"place": "hold:pilot-2"}}, {"purpose": "haul", "actor": "pilot-2"}, {"id": "wreck"}),
    ("close", {"into": [line("loss")]}, {"lot": "still-1"}))
row("Robbed, boarded, jettisoned, decayed, starved", ["asset:stock → expense:loss", "held:free → out:lost"],
    ("lose", {"cause": "robbery", "goods": [good("water", 1)]}, {**AURORA, "purpose": "haul", "actor": "pilot-2"}))
row("An empire or a station takes a facility", ["asset:plant → expense:loss", "held:service → out:lost"],
    ("lose", {"cause": "seizure", "plant": [asset("farm-1")]}, {"place": "borealis", "party": "empire", "purpose": "fleet"}))
row("Buy insurance", ["asset:cash → asset:advance", "asset:advance → expense:premium", "memo:contra → memo:life", "memo:life → memo:contra"],
    ("begin", {"as": "prepaid", "cash": [till(700)], "life": life("days", 7)}, {"lot": "policy-1", "party": "insurer", "purpose": "haul"}),
    ("wear", {"units": "1", "into": [line("premium")]}, {"lot": "policy-1"}))
row("Insurance pays", ["memo:contra → memo:claimed", "revenue:recovery → asset:cash"],
    ("begin", {"as": "claim", "claimed": "60000", "dueMs": "3000000"}, {"lot": "claim-1", "party": "insurer", "purpose": "haul"}),
    ("collect", {"from": [line("recovery")], "to": [cash(60000)]}, {"lot": "claim-1"}),
    ("close", {}, {"lot": "claim-1"}))
row("Get cargo back from an own wreck",
    ["asset:stock → asset:wip", "held:free → out:used", "revenue:recovery → asset:stock", "in:salvaged → held:free", "asset:wip → expense:fuel"],
    ("begin", {"as": "run"}, {**AURORA, "lot": "rescue-1", "purpose": "haul", "actor": "pilot-1"}),
    ("use", {"goods": [good("fuel", 3)], "from": AURORA, "into": [into("rescue-1", "fuel")]}, {"purpose": "haul"}),
    ("gain", {"how": "recovered", "goods": [good("water", 4, of="wreck")]}, {**AURORA, "purpose": "haul", "actor": "pilot-1"}),
    ("close", {"into": [line("kind")]}, {"lot": "rescue-1"}))
row("Wallet topped up after a loss, starter ship", ["revenue:grant → asset:cash", "in:given → held:service"],
    ("collect", {"from": [line("grant")], "to": [cash(5000, "wallet:pilot-2")]}, {"party": "reserve", "actor": "pilot-2"}),
    ("gain", {"how": "given", "plant": [asset("ship-6", None, item="starter")]}, {**AURORA, "party": "reserve", "actor": "pilot-2"}))

SECTION = "Missions"
row("Receive goods to carry or use", ["custody:owner → held:custody"],
    ("begin", {"as": "custody", "goods": [good("sample", 4)], "exposed": "2000"}, {"place": "hold:pilot-1", "lot": "mission-1", "party": "empire", "purpose": "search", "actor": "pilot-1"}))
row("Complete a mission",
    ["asset:stock → asset:wip", "held:free → out:used", "held:custody → custody:owner", "revenue:service → asset:cash", "in:given → held:free", "asset:wip → asset:stock", "asset:wip → expense:fuel"],
    ("begin", {"as": "run"}, {**AURORA, "lot": "mission-trip-1", "purpose": "search", "actor": "pilot-1"}),
    ("use", {"goods": [good("fuel", 8)], "from": AURORA, "into": [into("mission-trip-1", "fuel")]}, {"purpose": "search"}),
    ("close", {}, {"lot": "mission-1"}),
    ("earn", {"services": [line("mission")], "by": [cash(20000)]}, {"lot": "mission-trip-1", "party": "empire"}),
    ("yield", {"how": "given", "goods": [good("module", 1)], "into": [line("kind", weight="20000")], "final": True, "to": AURORA}, {"lot": "mission-trip-1"}))
row("Lose what was handed out", ["custody:owner → held:custody", "held:custody → custody:owner", "liability:payable → expense:penalty", "asset:cash → expense:penalty"],
    ("begin", {"as": "custody", "goods": [good("sample", 2)]}, {"place": "hold:pilot-2", "lot": "mission-2", "party": "empire", "purpose": "search"}),
    ("lose", {"cause": "raid", "goods": [good("sample", 2)], "from": {"lot": "mission-2"}}, {"lot": "mission-2"}),
    ("spend", {"by": [line("payable", 900), cash(100)], "into": [line("penalty")]}, {"lot": "mission-2"}), note="Owed, or taken from the wallet at once")
row("Work off a debt", ["revenue:service → liability:payable"],
    ("earn", {"services": [line("mission")], "by": [line("payable", 900, lot="mission-2")]}, {"party": "empire", "purpose": "search"}))
row("Post a mission of the faction", ["asset:cash → asset:restricted", "held:free → held:reserved"],
    ("begin", {"as": "contract", "goods": [good("kit", 2)], "from": AURORA, "cash": [till(4000)]}, {**AURORA, "lot": "wanted-1", "purpose": "search"}))
row("Someone completes it", ["asset:restricted → expense:labor", "asset:stock → expense:labor", "held:reserved → out:given"],
    ("spend", {"by": [line("escrow", 4000)], "into": [line("labor")]}, {"lot": "wanted-1", "party": "kestrel"}),
    ("use", {"goods": [good("kit", 2)], "from": {"lot": "wanted-1"}, "into": [line("labor")]}, {"lot": "wanted-1", "party": "kestrel"}),
    ("close", {}, {"lot": "wanted-1"}), note="Inside the group it is an own transfer")
row("Rescue or be rescued by private agreement", ["revenue:service → asset:cash"],
    ("earn", {"services": [line("rescue")], "by": [cash(2500)]}, {"party": "vega", "purpose": "haul", "actor": "pilot-1"}), note="Here as an agreed service")

SECTION = "Authorities, treaties and war"
row("Tax builds up, is paid", ["liability:tax → expense:tax", "asset:cash → liability:tax"],
    ("spend", {"by": [line("tax", 500, lot="week-1")], "into": [line("tax")]}, {"party": "empire"}),
    ("pay", {"from": [cash()], "to": [line("tax", 500, lot="week-1")]}, {"party": "empire"}))
row("Pay tax ahead, use it, get it back", ["asset:cash → asset:advance", "asset:advance → liability:tax", "asset:advance → asset:cash", "liability:tax → expense:tax"],
    ("pay", {"from": [cash()], "to": [line("advance:tax", 1000, lot="week-2")]}, {"party": "empire"}),
    ("spend", {"by": [line("tax", 700, lot="week-2")], "into": [line("tax")]}, {"party": "empire"}),
    ("apply", {"from": [line("advance:tax", 700, lot="week-2")], "to": [line("tax", lot="week-2")]}, {"party": "empire"}),
    ("collect", {"from": [line("advance:tax", lot="week-2")], "to": [cash(300)]}, {"party": "empire"}))
row("Customs fine and seizure", ["asset:cash → expense:penalty", "asset:stock → expense:loss", "held:free → out:lost"],
    ("spend", {"by": [cash(3000)], "into": [line("penalty")]}, {"party": "empire", "purpose": "haul", "actor": "pilot-2"}),
    ("lose", {"cause": "seizure", "goods": [good("water", 2)]}, {**AURORA, "party": "empire", "purpose": "haul", "actor": "pilot-2"}))
row("Bounty on an own pilot", ["liability:payable → expense:penalty", "asset:cash → liability:payable"],
    ("spend", {"by": [line("payable", 600, lot="bounty-1")], "into": [line("penalty")]}, {"party": "empire", "actor": "pilot-3"}),
    ("pay", {"from": [cash()], "to": [line("payable", 600, lot="bounty-1")]}, {"party": "empire"}))
row("Collect a bounty on someone else", ["revenue:service → asset:cash"],
    ("earn", {"services": [line("bounty")], "by": [cash(4000)]}, {"party": "empire", "purpose": "fleet", "actor": "pilot-3"}))
row("Fine another player, or be fined by another faction", ["revenue:support → asset:cash", "asset:cash → expense:penalty"],
    ("collect", {"from": [line("support")], "to": [cash(250)]}, {**AURORA, "party": "vega"}),
    ("spend", {"by": [cash(250)], "into": [line("penalty")]}, {"party": "vega"}), note="Only when it is paid")
row("Apply for citizenship", ["asset:cash → asset:restricted", "asset:restricted → expense:fee"],
    ("begin", {"as": "contract", "cash": [till(1000)]}, {"lot": "papers-1", "party": "empire", "actor": "pilot-1", "purpose": "fleet"}),
    ("spend", {"by": [line("escrow", 1000)], "into": [line("fee")]}, {"lot": "papers-1"}),
    ("close", {}, {"lot": "papers-1"}), note="Refused, `close` brings it back")
row("Sign a treaty, pay tribute", ["asset:cash → expense:other"], ("spend", {"by": [cash(5000)], "into": [line("other")]}, {"party": "vega", "purpose": "trade"}))
row("Receive tribute", ["revenue:support → asset:cash"], ("collect", {"from": [line("support")], "to": [cash(800)]}, {"party": "vega"}))
row("A pilot declares war and pays the fee", ["asset:cash → expense:other", "equity:contributed → expense:other"],
    ("spend", {"by": [cash(1000, "wallet:pilot-1")], "into": [line("other")]}, {"party": "empire", "actor": "pilot-1", "purpose": "fleet"}),
    ("spend", {"by": [line("contributed", 1000, party="pilot-5")], "into": [line("other")]}, {"party": "empire", "purpose": "fleet"}))
row("Give to an empire, a pirate crew or station repairs", ["asset:cash → expense:aid", "asset:stock → expense:aid", "held:free → out:given"],
    ("spend", {"by": [cash(400)], "into": [line("aid")]}, {"party": "empire"}),
    ("use", {"goods": [good("kit", 1)], "into": [line("aid")]}, {**AURORA, "party": "empire"}))

SECTION = "Money and people"
row("Owners or friends pay in", ["equity:contributed → asset:cash", "equity:contributed → asset:stock", "in:given → held:free"],
    ("collect", {"from": [line("contributed")], "to": [cash(10000)]}, {"party": "pilot-5"}),
    ("gain", {"how": "contributed", "goods": [good("fuel", 10, 5000)]}, {**AURORA, "party": "pilot-5"}))
row("Declare and pay a distribution", ["liability:declared → equity:distributed", "asset:cash → liability:declared"],
    ("apply", {"from": [line("declared", lot="share-out-1")], "to": [line("distributed", 2000)]}, {"party": "pilot-6"}),
    ("pay", {"from": [cash()], "to": [line("declared", 2000, lot="share-out-1")]}, {"party": "pilot-6"}),
    note="To someone who paid in within the last week it is a loan that goes back")
row("Borrow, owe interest, repay",
    ["liability:borrowed → asset:cash", "liability:interest → expense:interest", "asset:cash → liability:borrowed", "asset:cash → liability:interest"],
    ("collect", {"from": [line("borrowed", lot="loan-1", dueMs="8000000")], "to": [cash(10000)]}, {"party": "bank"}),
    ("amend", {"pledged": ["mill-1"]}, {"lot": "loan-1"}),
    ("spend", {"by": [line("interest", 400, lot="loan-1")], "into": [line("interest")]}, {"party": "bank"}),
    ("pay", {"from": [cash()], "to": [line("interest", 400, lot="loan-1"), line("borrowed", 10000, lot="loan-1")]}, {"party": "bank"}), note="`pledged` says what stands behind it")
row("Lend, earn interest, give up on it", ["asset:cash → asset:lent", "revenue:interest → asset:receivable", "asset:allowance → expense:credit"],
    ("pay", {"from": [cash()], "to": [line("lent", 10000, lot="note-1", dueMs="8000000")]}, {"party": "vega"}),
    ("earn", {"services": [line("interest")], "by": [line("receivable", 400, lot="note-1")]}, {"party": "vega"}),
    ("impair", {"claims": [line("lent", 6000, lot="note-1")]}, {"party": "vega"}))
row("Hold a deposit", ["liability:deposit → asset:cash"], ("collect", {"from": [line("deposit", lot="berth-of-vega")], "to": [cash(500)]}, {"party": "vega"}))
row("Issue shares or notes", ["equity:contributed → asset:cash", "liability:borrowed → asset:cash", "holder:outstanding → holder:register"],
    ("collect", {"from": [line("contributed", 5000), line("borrowed", 5000, lot="notes-a")], "to": [cash()]}, {"party": "pilot-5"}),
    ("post", {"moves": [{"unit": "share:common", "amount": "50", "from": {"account": "holder:outstanding", "lot": "common"},
                         "to": {"account": "holder:register", "lot": "common", "party": "pilot-5"}}]}))
row("A borrower you guaranteed stops paying", ["liability:provision → expense:credit", "asset:cash → liability:provision"],
    ("spend", {"by": [line("provision", 3000, lot="guarantee-1")], "into": [line("credit")]}, {"party": "bank"}),
    ("pay", {"from": [cash()], "to": [line("provision", 3000, lot="guarantee-1")]}, {"party": "bank"}))
row("The group ends", ["asset:cash → equity:distributed", "asset:plant → expense:loss", "held:service → out:lost"],
    ("pay", {"from": [cash()], "to": [line("distributed", 3000)]}, {"party": "pilot-6"}),
    ("lose", {"cause": "given-up", "plant": [asset("mill-1")]}, {**FOUNDRY, "purpose": "refining"}), note="Cash is shared out. What nobody takes over is lost")
row("Pay a pilot", ["liability:payable → expense:labor", "asset:cash → liability:payable"],
    ("spend", {"by": [line("payable", 600, lot="pay-1")], "into": [line("labor")]}, {"party": "pilot-2", "actor": "pilot-2", "purpose": "trade"}),
    ("pay", {"from": [cash()], "to": [line("payable", 600, lot="pay-1")]}, {"party": "pilot-2"}))
row("Give a ship or facility to a pilot", ["asset:cash → asset:plant", "in:bought → held:service", "asset:plant → equity:distributed", "asset:plant → expense:aid", "held:service → out:given"],
    ("buy", {"plant": [asset("ship-7", 9000, item="scout"), asset("ship-8", 9000, item="scout")], "by": [cash()]}, {**AURORA, "party": "yard"}),
    ("close", {"into": [line("distributed")]}, {"lot": "ship-7", "party": "pilot-5"}),
    ("close", {"into": [line("aid")]}, {"lot": "ship-8", "party": "kestrel"}), note="A related pilot gets a distribution, anyone else aid")
row("Pilots inside refuel from the faction tank", ["asset:stock → asset:stock", "held:free → held:free"],
    ("move", {"goods": [good("fuel", 5)], "from": AURORA, "to": {"place": "hold:pilot-1"}}, {"actor": "pilot-1"}))
row("Allies refuel for free", ["asset:stock → expense:aid", "held:free → out:given"],
    ("use", {"goods": [good("fuel", 5)], "into": [line("aid")]}, {**AURORA, "party": "vega"}))
row("Refuel for free at an ally", ["in:given → held:free"],
    ("gain", {"how": "given", "goods": [good("fuel", 5, None)]}, {"place": "hold:pilot-1", "party": "kestrel", "actor": "pilot-1"}), note="The fuel is unpriced")
row("A pilot works, travels, waits, is idle or offline",
    ["time:available → time:work", "time:available → time:travel", "time:available → time:wait", "time:available → time:idle", "time:available → time:offline"],
    ("work", {"time": [line("work", 3600000), line("travel", 1200000), line("wait", 300000), line("idle", 600000), line("offline", 900000)]},
     {"actor": "pilot-1", "purpose": "haul"}, {"t": 7000000}))
row("Tokens and dollars are used", ["operator:budget → operator:spent", "operator:budget → operator:imputed"],
    ("work", {"spent": [{"unit": "tokens", "amount": "40000"}, {"unit": "micro_usd", "amount": "600000"}], "imputed": [{"unit": "micro_usd", "amount": "50000"}]},
     {"actor": "pilot-1", "purpose": "haul"}))
row("A goal is reached", ["outcome:measured → outcome:achieved", "outcome:measured → outcome:claimed"],
    ("achieve", {"results": [{"metric": "guests", "amount": "4"}]}, {**AURORA, "purpose": "guest-water"}),
    ("achieve", {"results": [{"metric": "guests", "amount": "1"}]}, {**AURORA, "purpose": "guest-water"}, {"asserted": True}), note="Without a record it is only claimed")
row("A due date is agreed", ["memo:contra → memo:due"], ("amend", {"dueMs": "9000000"}, {"lot": "note-1", "party": "vega"}))
row("Work begins: a job, trip, shipment or order", ["memo:contra → memo:open", "memo:open → memo:contra"],
    ("begin", {"as": "contract"}, {"lot": "tour-1", "purpose": "haul", "party": "vega"}), ("close", {}, {"lot": "tour-1"}))
row("Promise to pay or to deliver", ["memo:contra → memo:committed", "memo:contra → memo:promised", "memo:contra → memo:exposed"],
    ("begin", {"as": "contract", "committed": "6200", "promised": "9000", "exposed": "2000"}, {"lot": "deal-1", "purpose": "trade", "party": "vega"}))

SECTION = "Gaps and changes of the game"
row("A count is higher than the books", ["equity:unidentified → asset:cash", "in:found → held:free"],
    ("gap", {"how": "found", "cash": [till(8000)]}, {}, {"id": "surplus"}),
    ("gap", {"how": "found", "goods": [good("ore", 3)]}, FOUNDRY))
row("A count is lower", ["asset:cash → equity:unidentified", "asset:stock → equity:unidentified", "held:free → out:missing"],
    ("gap", {"how": "missing", "cash": [till(900)]}, {}, {"id": "shortfall"}),
    ("gap", {"how": "missing", "goods": [good("ore", 4)]}, FOUNDRY, {"id": "hole"}))
row("The cause is found", ["revenue:service → equity:unidentified"],
    ("earn", {"services": [line("berth")], "by": [line("gap", 6200, of="surplus", place="treasury")]}, {**AURORA, "party": "vega", "purpose": "trade"}, {"with": "surplus"}),
    note="A `gap` takes the place of the cash line. `of` names what it explains, and the event has the time of that")
row("Nobody finds the cause of a loss in time", ["equity:unidentified → expense:shrinkage", "out:missing → out:lost"],
    ("spend", {"by": [line("gap", 900, of="shortfall", place="treasury")], "into": [line("shrinkage")]}),
    ("lose", {"cause": "shrinkage", "goods": [good("ore", 4, of="hole")]}, FOUNDRY))
row("A count is taken", ["memo:contra → memo:counted"], ("count", {"goods": [good("meal", 97)]}, AURORA), note="Here it agrees")
row("Nobody could count", ["memo:contra → memo:unknown"], ("count", {"goods": [good("gas", None)]}, FOUNDRY))
row("A debt is forgiven", ["revenue:gain → liability:payable", "equity:contributed → liability:borrowed"],
    ("apply", {"from": [line("gain")], "to": [line("payable", 500, lot="rent-1")]}, {"party": "yard"}),
    ("apply", {"from": [line("contributed")], "to": [line("borrowed", 5000, lot="notes-a")]}, {"party": "pilot-5"}), note="A friend or an unknown party pays it in")
row("The server says the result is uncertain", [], note="Say nothing until a record or a count settles it")
row("Reset, rollback, new version", ["asset:cash → expense:fee", "expense:fee → asset:cash"],
    ("spend", {"by": [cash(75)], "into": [line("fee")]}, {}, {"id": "undone", "t": 9000000}),
    ("void", {}, {}, {"id": "rolled-back", "corrects": "undone", "revision": 2, "t": 9000000, "known": 9100000}),
    note="`void` takes back what the server rolled back. A new epoch begins with `open`")
