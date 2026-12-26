"""What gaiap book refuses, each time with the words that it says."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples/book"))

from say import asset, cash, good, into, line, till

HUGE = 2 ** 62
FOUNDRY, AURORA, VEGA = {"place": "foundry"}, {"place": "aurora"}, {"place": "aurora", "party": "vega"}
START = ("open", {"balances": [cash(100_00)], "goods": [good("ore", 10, 10_00, **FOUNDRY)], "plant": [asset("hauler-1", 70_00, item="hauler", **FOUNDRY)]}, {}, {"t": 0})
FEE, FUEL, HULL = [line("fee")], [line("fuel")], [good("hauler", 1, lot="hauler-1")]


def begin(name, kind, **data):
    return "begin", {"as": kind, **data}, {**FOUNDRY, "lot": name}


def spend(amount, *aims, **at):
    return "spend", {"by": [cash(amount)], "into": list(aims)}, at


def bill(name, party="yard", amount=5_00):
    return "spend", {"by": [line("payable", amount, lot=name)], "into": FEE}, {"party": party}


def contributed(amount):
    return "gain", {"how": "contributed", "goods": [good("ore", 1, amount)]}, AURORA


def ore(units=1, **more):
    return [good("ore", units, **more)]


CRATES = ("begin", {"as": "custody", "goods": [good("medicine", 3)]}, {**AURORA, "lot": "crates-1", "party": "empire"})
JOB, TRIP, OFFER = begin("job-1", "job", goods=ore(4)), begin("trip-1", "run"), begin("ask-1", "ask", goods=ore(4))
RIGHT = begin("licence-1", "right", cash=[till(10_00)], dueMs="20000")

EVENTS = [
    ("e2: hauler-1 is here already", ("buy", {"plant": [asset("hauler-1", item="hauler")], "by": [cash(5)]}, FOUNDRY)),
    ("e2: Say in item what hauler-9 is", ("buy", {"plant": [asset("hauler-9")], "by": [cash(5)]}, FOUNDRY)),
    ("e3: job-1 is no ship or machine", JOB, ("lose", {"cause": "raid", "plant": [asset("job-1")]})),
    ("e3: crates-1 is no ship or machine", CRATES, ("lose", {"cause": "raid", "plant": [asset("crates-1")]})),
    ("e3: job-1 is no ship or machine", JOB, begin("trip-1", "run", **{"with": "job-1"})),
    ("e2: Say in to where the hauler goes", ("close", {}, {"lot": "hauler-1"})),
    ("e2: asset:stock stands at 1000, not at 1001 or more", ("impair", {"goods": ore(10, amount=10_01)}, FOUNDRY)),
    ("e3: equity:contributed would pass the largest number the books can keep", *[contributed(HUGE)] * 2),
    ("e2: So much ore would cost more than the books can keep", ("count", {"goods": ore(HUGE)}, FOUNDRY)),
    ("e2: trip-9 has not begun", spend(5, into("trip-9"))),
    *[("e4: trip-1 has ended", TRIP, ("close", {}, {"lot": "trip-1"}), event) for event in (spend(5, into("trip-1")), ("count", {"goods": ore(1, lot="trip-1")}))],
    ("e2: Say where the ore is", ("gain", {"how": "mined", "goods": ore()})),
    ("e3: contract-1 holds no goods", begin("contract-1", "contract"), ("move", {"goods": ore(), "from": {"lot": "contract-1"}, "to": AURORA})),
    *[("e3: The goods in crates-1 belong to others", CRATES, event) for event in (("use", {"goods": [good("medicine", 1, lot="crates-1")], "into": FUEL}), begin("job-1", "job", goods=[good("medicine", 1, lot="crates-1")]))],
    ("e3: crates-1 holds 3 medicine of others, not 4", CRATES, ("move", {"goods": [good("medicine", 4)], "from": {"lot": "crates-1"}, "to": AURORA})),
    *[("e2: hauler-1 is the hauler itself. Name it in plant", event) for event in (
        ("move", {"goods": HULL, "to": AURORA}), ("gap", {"how": "missing", "goods": HULL}), ("gap", {"how": "given-up", "goods": [{**HULL[0], "units": None}]}), ("impair", {"goods": [good("hauler", 1, 5, lot="hauler-1")]}), begin("job-1", "job", goods=HULL))],
    ("e3: hauler-1 is the hauler itself. Name it in plant", TRIP, ("yield", {"goods": HULL, "final": True}, {"lot": "trip-1"})),
    ("e3: hauler-1 is the hauler itself. Name it in plant", ("buy", {"plant": [asset("hauler-2", item="hauler")], "by": [cash(5)]}, FOUNDRY), ("close", {"to": {"lot": "hauler-1"}}, {"lot": "hauler-2"})),
    ("e2: A move needs two different holdings", ("move", {"goods": ore(), "from": FOUNDRY, "to": FOUNDRY})),
    ("e2: A move needs two different holdings", ("move", {"cash": [till(5)], "to": {"place": "treasury"}})),
    ("e2: A move needs two different holdings", begin("order-1", "reserve", cash=[{"lot": "order-1", "amount": "5"}])),
    ("e2: Say in to where hauler-1 goes", ("move", {"plant": [asset("hauler-1")]})),
    ("Line 2: e2: These numbers add up to more than the books can keep", ("buy", {"goods": ore(amount=HUGE), "by": [cash(HUGE)]}, FOUNDRY)),
    ("Line 2: e2: buy: A total is an amount above zero", ("buy", {"goods": ore(), "total": "0"}, FOUNDRY)),
    ("Line 2: e2: work: time 1: A measure is a number above zero", ("work", {"time": [line("work", 0)]})),
    ("Line 2: e2: gain: how: wished is not one of mined, salvaged, looted, given, contributed", ("gain", {"how": "wished", "goods": ore()}, FOUNDRY)),
    *[("Line 2: e2: gain: What nobody paid for costs what its trip cost. Leave the amount out", ("gain", {"how": how, "goods": ore(amount=5)}, FOUNDRY)) for how in ("mined", "salvaged", "looted", "given")],
    ("Line 2: e2: gap: how: hidden is not one of found, missing, given-up", ("gap", {"how": "hidden", "goods": ore()}, FOUNDRY)),
    ("Line 2: e2: gap: Giving up takes all that is still missing there. Say null", ("gap", {"how": "given-up", "goods": ore()}, FOUNDRY)),
    ("Line 2: e2: gap: Giving up takes all that is still missing there. Say null", ("gap", {"how": "given-up", "cash": [till(5)]})),
    ("Line 2: e2: A payment takes cash and gives it for something else", ("pay", {"from": [line("support", 5)], "to": [line("payable", lot="rent")]})),
    ("Line 2: e2: A payment takes cash and gives it for something else", ("pay", {"from": [cash(5)], "to": [cash(place="foundry")]})),
    ("Line 2: e2: A collection brings cash in from something else", ("collect", {"from": [cash(5)], "to": [line("lent", lot="loan-1")]})),
    ("Line 2: e2: A collection brings cash in from something else", ("collect", {"from": [cash(5)], "to": [cash(place="foundry")]})),
    ("Line 2: e2: A collection brings cash in from something else", ("collect", {"from": [line("support", 5)], "to": [line("lent", lot="loan-1")]})),
    ("Line 2: e2: Use pay or collect when cash moves", ("apply", {"from": [cash(5)], "to": [line("lent", lot="loan-1")]})),
    ("Line 2: e2: Use pay or collect when cash moves", ("apply", {"from": [line("support", 5)], "to": [cash()]})),
    ("Line 3: e3: yield: Say either final or how much is left to come", TRIP, ("yield", {"goods": ore(), "to": FOUNDRY}, {"lot": "trip-1"})),
    ("Line 3: e3: yield: Say either final or how much is left to come", TRIP, ("yield", {"goods": ore(), "to": FOUNDRY, "final": True, "left": "1"}, {"lot": "trip-1"})),
    ("Line 3: e3: yield: Say either final or how much is left to come", TRIP, ("yield", {"goods": ore(), "to": FOUNDRY, "left": "0"}, {"lot": "trip-1"})),
    *[("Line 2: e2: buy: Only fees, taxes and freight join the cost of what you buy. Tell the rest as spend", ("buy", {"goods": ore(), "charges": [charge], "by": [cash(5)]}, FOUNDRY)) for charge in (line("aid", 1), into("trip-1", "fee", 1))],
    *[("Line 2: e2: open: Only money, claims and debts open", ("open", {"balances": [line(word, 5, lot="bid-1")]})) for word in ("support", "escrow")],
    ("Line 2: e2: impair: claims 1: Only a claim can be written down this way", ("impair", {"claims": [line("payable", 5, lot="rent")]})),
    ("Line 2: e2: impair: goods 1 ore: Missing field amount", ("impair", {"goods": ore()}, FOUNDRY)),
    ("Line 3: e3: impair: claims 1: Missing field amount", bill("rent"), ("impair", {"claims": [line("receivable", lot="rent")]})),
    ("Line 2: e2: use: goods 1 ore: Unexpected field amount", ("use", {"goods": ore(amount=5), "into": FUEL}, FOUNDRY)),
    ("Line 3: e3: yield: used 1 ore: Unexpected field amount", JOB, ("yield", {"used": ore(4, amount=5), "goods": [good("plate", 2)], "final": True}, {"lot": "job-1"})),
    ("Line 3: e3: yield: used 1 ore: Unexpected field amount", JOB, ("yield", {"used": ore(4, amount=None), "goods": [good("plate", 2)], "final": True}, {"lot": "job-1"})),
    ("Line 2: e2: use: The books work out this cost. Leave the amount out", ("use", {"goods": ore(), "into": [line("fuel", 5)]}, FOUNDRY)),
    ("Line 2: e2: buy: goods 1 ore: This needs a known amount", ("buy", {"goods": ore(amount=None), "by": [cash(5)]}, FOUNDRY)),
    ("Line 2: e2: buy: goods 1 ore: Unexpected field how", ("buy", {"goods": ore(how="looted"), "by": [cash(5)]}, FOUNDRY)),
    ("Line 2: e2: move: goods 1 ore: Unexpected field weight", ("move", {"goods": ore(weight="1"), "to": AURORA}, FOUNDRY)),
    ("Line 2: e2: move: Goods need at least one unit", ("move", {"goods": ore(0), "to": AURORA}, FOUNDRY)),
    ("Line 2: e2: use: Goods need at least one unit", ("use", {"goods": ore(None), "into": FUEL}, FOUNDRY)),
    ("Line 2: e2: lose: Goods need at least one unit", ("lose", {"cause": "given-up", "goods": ore(None)}, FOUNDRY)),
    *[(f"Line 2: e2: move: cash 1: {why}", ("move", {"cash": [till(amount)], "to": {"place": "wallet:pilot-1"}})) for why, amount in (("amount: Expected a decimal string", None), ("Money needs an amount above zero", 0))],
    ("Line 2: e2: move: The event says nothing", ("move", {"to": AURORA})),
    ("Line 2: e2: gap: Cash needs a known amount above zero", ("gap", {"how": "missing", "cash": [till(None)]})),
    ("e2: Only 10 ore are there to miss", ("gap", {"how": "missing", "goods": ore(11)}, FOUNDRY)),
    ("e2: Only 10000 are there to miss", ("gap", {"how": "missing", "cash": [till(100_01)]})),
    ("e2: hauler-1 is one asset, here or missing", ("count", {"goods": [good("hauler", 2, lot="hauler-1")]})),
    ("e2: hauler-9 is no ship or machine of these books. The lot of a time line is the ship", ("work", {"time": [line("work", 5, lot="hauler-9")]})),
    ("e3: trip-1 is no ship or machine of these books. The lot of a time line is the ship", TRIP, ("work", {"time": [line("work", 5)]}, {"lot": "trip-1"})),
    ("e2: A move needs two different cells", ("post", {"moves": [{"unit": "cr", "amount": "5", "from": {"account": "expense:fee"}, "to": {"account": "expense:fee"}}]})),
    ("e2: Goods move with the other kinds of events", ("post", {"moves": [{"unit": "item:ore", "amount": "5", "from": {"account": "held:free"}, "to": {"account": "out:used"}}]}, FOUNDRY)),
    ("e2: A move cannot turn one kind of thing into another", ("post", {"moves": [{"unit": "cr", "amount": "5", "from": {"account": "asset:cash", "place": "treasury"}, "to": {"account": "memo:claimed"}}]})),
    ("e3: job-1 has begun already", JOB, begin("job-1", "job")),
    ("Line 2: e2: begin: Only a job, a trip or a building site has a ship or a machine", begin("ask-1", "ask", **{"with": "hauler-1"})),
    ("Line 2: e2: begin: Say in makes what this recipe gives", begin("job-1", "job", recipe="plate-from-ore")),
    *[("Line 2: e2: begin: An asset begins as one unit of one item", begin("drone-1", "plant", **data)) for data in ({"goods": ore(2)}, {"goods": [*ore(), good("plate", 1)]}, {"goods": ore(), "cash": [till(5)]})],
    ("e2: rent is no open claim or debt", ("amend", {"dueMs": "50000"}, {"lot": "rent"})),
    *[("e3: rent has not begun", bill("rent"), ("amend", {"dueMs": "50000", **data}, {"lot": "rent"})) for data in ({"makes": ore()}, {"committed": "5"})],
    ("e4: rent is open with several parties. Say in party with whom", bill("rent"), bill("rent", "bank"), ("amend", {"dueMs": "50000"}, {"lot": "rent"})),
    ("e3: Only a job or a building site says what it makes", TRIP, ("amend", {"makes": ore()}, {"lot": "trip-1"})),
    ("e3: Goods with several uses need weights", TRIP, ("use", {"goods": ore(), "into": [line("fuel"), into("trip-1")]}, FOUNDRY)),
    *[("e3: licence-1 takes no goods", RIGHT, event) for event in (("use", {"goods": ore(), "into": [into("licence-1")]}, FOUNDRY), ("close", {"into": [into("licence-1")]}, {"lot": "hauler-1"}))],
    ("e3: ask-1 makes nothing", OFFER, ("yield", {"goods": ore(), "final": True}, {"lot": "ask-1"})),
    ("e2: hauler-1 is one asset. Taking it apart is final", ("yield", {"goods": [good("scrap", 5)], "to": FOUNDRY, "left": "5"}, {"lot": "hauler-1"})),
    ("e4: trip-1 has collected cost. Say in into where it goes", TRIP, spend(5, into("trip-1")), ("yield", {"final": True}, {"lot": "trip-1"})),
    ("e4: trip-1 has collected cost. Say in into where it goes", TRIP, spend(5, into("trip-1")), ("close", {}, {"lot": "trip-1"})),
    *[(f"Line 3: e3: yield: {where}how: wished is not one of made, mined, salvaged, looted, given, landed", TRIP, ("yield", {"final": True, **data}, {"lot": "trip-1"})) for where, data in (("", {"how": "wished"}), ("goods 1 ore: ", {"goods": ore(how="wished"), "to": FOUNDRY}))],
    ("Line 2: e2: yield: The yield says how a ship or a machine came", ("yield", {"plant": [asset("hauler-2", item="hauler", how="made")], "to": FOUNDRY, "final": True}, {"lot": "trip-1"})),
    ("e3: Say in to where the goods land", TRIP, ("yield", {"goods": ore(), "final": True}, {**FOUNDRY, "lot": "trip-1"})),
    ("e3: An asset cannot be landed. Use move", TRIP, ("yield", {"how": "landed", "plant": [asset("hauler-2", item="hauler")], "to": FOUNDRY, "final": True}, {"lot": "trip-1"})),
    ("e3: Say in to where the ore goes", OFFER, ("close", {}, {"lot": "ask-1"})),
    ("e3: Say in cash where the money set aside goes", begin("bid-1", "bid", cash=[till(5)]), ("close", {}, {"lot": "bid-1"})),
    ("e3: bid-1 still holds 5", begin("bid-1", "bid", cash=[till(5)]), ("close", {"cash": [till(4)]}, {"lot": "bid-1"})),
    ("e3: job-1 still holds 4 ore", JOB, ("yield", {"goods": [good("plate", 2)], "final": True}, {**FOUNDRY, "lot": "job-1"})),
    ("e3: job-1 still holds 5 in asset:restricted", begin("job-1", "job", cash=[till(5)]), ("yield", {"goods": [good("plate", 2)], "final": True}, {**FOUNDRY, "lot": "job-1"})),
    ("e2: Neither side says how much", ("sell", {"goods": ore(), "by": [cash()]}, {**VEGA, **FOUNDRY})),
    ("e2: Neither side says how much", ("pay", {"from": [cash()], "to": [line("payable", lot="rent")]})),
    ("e2: Neither side says how much", ("spend", {"by": [cash()], "into": FEE})),
    ("e2: Neither side says how much", ("spend", {"by": [line("payable", lot="rent"), cash()], "into": FEE})),
    ("e3: Neither side says how much", begin("licence-1", "right", cash=[till(5)]), ("spend", {"by": [line("right", lot="licence-1")], "into": FEE})),
    *[("e3: Neither side says how much", RIGHT, ("spend", {"by": by, "into": FEE}, {"lot": "licence-1"}, {"t": 15_000})) for by in ([cash()], [line("right"), cash()])],
    ("e2: One side comes to 4000, the other to 4200", ("spend", {"by": [cash(4200)], "into": [line("fee", 4000)]})),
    ("e2: One side comes to 0, the other to 5", ("buy", {"goods": ore(amount=5)}, FOUNDRY)),
    *[("e3: One side comes to 5, the other to 0", TRIP, (kind, {**data, "into": [line("waste", 5)]}, {"lot": "trip-1"})) for kind, data in (("yield", {"final": True}), ("close", {}))],
    ("e2: Say in weight how to share 4000", ("buy", {"goods": [*ore(), good("plate", 1)], "by": [cash(4000)]}, FOUNDRY)),
    *[("e4: Say in weight how to share 5", TRIP, spend(5, into("trip-1")), ("yield", {"to": FOUNDRY, "final": True, **data}, {"lot": "trip-1"}))
      for data in ({"goods": [*ore(weight="1"), good("plate", 1)]}, {"goods": ore(), "into": [line("waste", weight="1")]})],
    ("e4: Say in weight how to share 5", begin("site-1", "build"), spend(5, into("site-1")), ("yield", {"goods": ore(), "plant": [asset("hauler-2", item="hauler")], "final": True}, {**FOUNDRY, "lot": "site-1"})),
    ("e2: The weights add up to zero", ("spend", {"by": [cash(5)], "into": [line("fee", weight="0"), line("fuel", weight="0")]})),
    ("e2: Cash needs a place", ("spend", {"by": [line("cash", 5)], "into": FEE})),
    ("e2: Cash needs a place", ("move", {"cash": [{"amount": "5"}], "to": {"place": "treasury"}})),
    ("e2: Money set aside belongs to a lot", ("spend", {"by": [line("escrow", 5)], "into": FEE})),
    ("e2: hauler-1 is an asset and holds no money", ("spend", {"by": [line("escrow", 5, lot="hauler-1")], "into": FEE})),
    ("e3: liability:payable stands on both sides", bill("rent"), ("apply", {"from": [line("payable", 5, lot="rent")], "to": [line("payable", lot="rent")]}, {"party": "yard"})),
    ("e2: More comes back than was paid", ("spend", {"by": [cash(5)], "back": [cash(5)], "into": FEE})),
    ("e4: Nothing of licence-1 has passed since the last time", RIGHT, *[("spend", {"by": [line("right", lot="licence-1")], "into": FEE}, {}, {"t": 15_000})] * 2),
    ("e2: Say in into what this was for", ("spend", {"by": [cash(5)]})),
    ("e2: Only the cost of a lot goes to its own kind", spend(5, line("kind"))),
    ("e2: Stock needs an item", spend(5, line("stock"), **FOUNDRY)),
    ("e2: No plate is left there to carry this cost", spend(5, line("stock", item="plate"), **FOUNDRY)),
    ("e3: ask-1 collects no cost", OFFER, spend(5, into("ask-1"))),
    ("e4: trip-1 collected cost of no stated kind. Say in into where it goes", TRIP, spend(5, into("trip-1")), ("close", {"into": [line("kind")]}, {"lot": "trip-1"})),
    ("e2: Only a claim or a debt with a lot falls due", ("collect", {"from": [line("support", 5, lot="gift", dueMs="50000")], "to": [cash()]})),
    *[("e3: Say where the ore is. job-1 holds some too", JOB, (kind, data, {**FOUNDRY, "lot": "job-1"})) for kind, data in (
        ("use", {"goods": ore(), "into": FUEL}), ("move", {"goods": ore(), "to": AURORA}), ("lose", {"cause": "raid", "goods": ore()}), ("impair", {"goods": ore(amount=5)}),
        ("count", {"goods": ore(4)}), ("gap", {"how": "missing", "goods": ore()}), ("gap", {"how": "given-up", "goods": ore(None)}))],
    ("e2: Name the ore you give once", ("buy", {"goods": [good("plate", 1)], "give": ore() * 2}, FOUNDRY)),
    ("e2: More comes back than was given. Tell it as a sale and a purchase", ("buy", {"goods": [good("plate", 1)], "give": ore(), "back": [cash(101)]}, FOUNDRY)),
    *[(f"Line 2: e2: {kind}: Say what was bought or sold", (kind, data, FOUNDRY)) for kind, data in (("buy", {"charges": [line("fee", 5)], "by": [cash(5)]}), ("buy", {"give": ore()}), ("sell", {"by": [cash(5)]}))],
    ("e2: pilot-2 belongs to lantern. Tell it as a move", ("sell", {"goods": ore(amount=5), "by": [cash()]}, {**FOUNDRY, "party": "pilot-2"})),
    ("e2: pilot-2 belongs to lantern. Tell it as a move", ("buy", {"goods": ore(), "by": [cash(5)]}, {**FOUNDRY, "party": "pilot-2"})),
    ("e2: Account cannot hold this unit", ("post", {"moves": [{"unit": "ms", "amount": "5", "from": {"account": "asset:cash", "place": "treasury"}, "to": {"account": "expense:fee"}}]})),
    ("Line 2: e2: post: moves 1: from: account: Account asset:gold is outside the standard chart", ("post", {"moves": [{"unit": "cr", "amount": "5", "from": {"account": "asset:gold"}, "to": {"account": "expense:fee"}}]})),
    ("Line 2: e2: A close event names its lot in at", ("close", {})),
    ("Line 2: e2: spend: Only the books can call something unexplained", ("spend", {"by": [cash(5)], "into": FEE, "basis": "unexplained"})),
    ("Line 2: e2: spend: basis: guessed is not one of observed, agreed, allocated, estimated, asserted, unexplained", ("spend", {"by": [cash(5)], "into": FEE, "basis": "guessed"})),
    ("Line 2: e2: gain: goods: an empty list says nothing", ("gain", {"how": "mined", "goods": []})),
    ("Line 2: e2: gain: goods: Expected an array", ("gain", {"how": "mined", "goods": {"item": "ore"}})),
    ("Line 2: e2: Place moon is not in the policy", ("count", {"goods": ore()}, {"place": "moon"})),
    ("Line 2: e2: Purpose fun is not in the policy", ("count", {"goods": ore()}, {"purpose": "fun"})),
    ("Line 2: e2: Place moon is not in the policy", ("count", {"goods": ore(place="moon")})),
    ("Line 2: e2: Place moon is not in the policy", ("move", {"goods": ore(), "to": {"place": "moon"}}, FOUNDRY)),
    ("Line 2: e2: move: from: Name a place or a lot", ("move", {"goods": ore(), "from": {}, "to": AURORA})),
    ("Line 2: e2: move: to: Unexpected field party", ("move", {"goods": ore(), "to": {"party": "vega"}}, FOUNDRY)),
    ("Line 2: e2: gain: Goods need an item", ("gain", {"how": "mined", "goods": [{"units": "5"}]}, FOUNDRY)),
    ("Line 2: e2: gain: Goods need at least one unit", ("gain", {"how": "mined", "goods": [{"item": "ore"}]}, FOUNDRY)),
    ("e2: A ship or a machine has a lot of its own", ("buy", {"plant": [{"item": "hauler"}], "by": [cash(5)]}, FOUNDRY)),
    ("Line 2: e2: buy: A ship or a machine is one thing. Leave the units out", ("buy", {"plant": [asset("hauler-2", item="hauler", units="1")], "by": [cash(5)]}, FOUNDRY)),
    ("Line 2: e2: The name of an item is too long", ("gain", {"how": "mined", "goods": [good("x" * 181, 1)]}, FOUNDRY)),
    ("Line 2: e2: spend: by 1: Unexpected field to", ("spend", {"by": [into("trip-1")], "into": FEE})),
    ("Line 2: e2: spend: by 1: Money needs an amount above zero", ("spend", {"by": [cash(0)], "into": FEE})),
    ("e2: Only a claim or a debt with a lot falls due", ("spend", {"by": [line("payable", 5, dueMs="50000")], "into": FEE})),
    *[(f"Line 2: e2: spend: by 1: as: {word} is no money word", ("spend", {"by": [line(word, 5)], "into": FEE})) for word in ("gold", "stock", "kind")],
    *[("Line 2: e2: spend: into 1: as: toll is no cost word", spend(5, aim)) for aim in (line("toll"), into("trip-1", "toll"))],
    ("Line 2: e2: spend: into 1: Say an amount or a weight, not both", spend(5, line("fee", 5, weight="1"))),
    ("Line 2: e2: gain: goods 1 ore: Unexpected field weight", ("gain", {"how": "mined", "goods": ore(amount=None, weight="1")}, FOUNDRY)),
    ("Line 2: e2: spend: into 1: Missing field as", spend(5, {})),
    ("Line 2: e2: work: time 1: as: sleep is not one of work, travel, wait, idle, offline", ("work", {"time": [line("sleep", 5)]})),
    ("Line 2: e2: work: spent 1: Missing field unit", ("work", {"spent": [{"amount": "5"}]})),
    ("Line 2: e2: The name of a result is too long", ("achieve", {"results": [{"metric": "x" * 190, "amount": "5"}]})),
    ("Line 2: e2: dream: Unknown kind of event", ("dream", {})),
    ("Line 2: e2: begin: as: dream is not one of job, build, run, parcel, bid, ask, reserve, contract, claim, custody, unresolved, plant, right, prepaid", begin("job-1", "dream")),
    ("Line 2: e2: gain: Missing field how", ("gain", {"goods": ore()}, FOUNDRY)),
    ("Line 2: e2: gain: Unexpected field price", ("gain", {"how": "mined", "goods": ore(), "price": "5"}, FOUNDRY)),
    ("Line 2: e2: use: Unexpected field wear", ("use", {"goods": ore(), "into": FUEL, "wear": "5"}, FOUNDRY)),
    ("Line 2: e2: wear: Unknown kind of event", ("wear", {"lot": "hauler-1"})),
    ("Line 2: e2: begin: Unexpected field life", begin("drone-1", "plant", goods=ore(), life="100")),
]

VOIDED = {"corrects": "e2", "revision": 2}
CHAINS = [
    ("e2: A void takes back an earlier event and names it in corrects", ("void", {})),
    ("e2: The corrected event is missing", ("void", {}, {}, {"corrects": "e9", "revision": 2})),
    ("e3: Correction out of order", spend(5, *FEE), ("void", {}, {}, {**VOIDED, "revision": 3})),
    ("e3: Correction out of order", ("spend", {"by": [cash(5)], "into": FEE}, {}, {"known": 50_000}), ("void", {}, {}, VOIDED)),
    ("e4: A void is final", spend(5, *FEE), ("void", {}, {}, VOIDED), (*spend(6, *FEE), {"corrects": "e3", "revision": 3})),
    ("e3: A correction keeps the time and the kind of its event. Void it and write a new one", spend(5, *FEE), ("earn", {"services": [line("berth", 5)], "by": [cash()]}, {}, VOIDED)),
    ("e4: Two corrections of one event", spend(5, *FEE), *[(*spend(6, *FEE), VOIDED)] * 2),
    ("e3: trip-1 has not begun", TRIP, spend(5, into("trip-1")), ("void", {}, {}, VOIDED)),
    ("e3: trip-1 has not begun", TRIP, spend(5, into("trip-1"))[:2] + ({}, {"t": 5_000, "known": 30_000})),
]

FIELDS = [
    ("Line 2: e2: format: gaiap-event/1 belongs here, not gaiap-event/2", {"format": "gaiap-event/2"}),
    ("Line 2: e2: Mixed scope", {"entity": "vega"}),
    ("Line 2: e2: Mixed scope", {"epoch": "s2"}),
    ("Line 2: e2/r2: An identity cannot end like a correction of the books", {"id": "e2/r2"}),
    ("Line 2: id: Invalid public identifier", {"id": "two words"}),
    ("Line 2: id: Expected a string", {"id": None}),
    ("Line 2: e1: the same identity tells two stories", {"id": "e1"}),
    ("Line 2: e2: Say when it happened. If nobody knows, say when you learned of it", {"effectiveMs": None}),
    ("Line 2: e2: effectiveMs: Expected a decimal string", {"effectiveMs": "yesterday"}),
    ("Line 2: e2: effectiveMs: Noncanonical decimal string", {"effectiveMs": "007"}),
    ("Line 2: e2: effectiveMs: Expected a decimal string", {"effectiveMs": 7}),
    ("Line 2: e2: Impossible clocks", {"effectiveMs": "20000"}),
    ("Line 2: e2: Impossible clocks", {"observedMs": "20000"}),
    ("Line 2: e2: Impossible clocks", {"observedMs": None, "effectiveMs": "20000"}),
    ("Line 2: e2: Impossible clocks", {"observedMs": "5"}),
    ("Line 2: e2: Invalid revision link", {"revision": 2}),
    ("Line 2: e2: Invalid revision link", {"corrects": "e1"}),
    ("Line 2: e2: Invalid revision link", {"revision": 0}),
    ("e2: Correction out of order", {"revision": 0, "corrects": "e1"}),
    ("e2: A correction keeps the time and the kind of its event. Void it and write a new one", {"kind": "void", "data": {}, "revision": 2, "corrects": "e1"}),
    ("Line 2: e2: evidence 1: Invalid public identifier", {"evidence": ["two words"]}),
    ("Line 2: e2: Repeated evidence reference", {"evidence": ["a", "a"]}),
    ("Line 2: e2: Unexpected field colour", {"colour": "red"}),
    ("Line 2: e2: spend: Expected an object", {"data": ["ore"]}),
    ("Line 2: e2: at: Unexpected field colour", {"at": {"colour": "red"}}),
]


def change(*path, value=None, more=None):
    def edit(policy):
        *steps, last = path
        for step in steps:
            policy = policy[step]
        if more is not None:
            policy[last] = [*(policy.get(last) or []), *more]
        else:
            policy[last] = value
    return edit


def spot(item="ore", place="foundry", units="1", **more):
    return {"item": item, "place": place, "units": units, **more}


def quote(**own):
    return change("quotes", more=[{"item": "ore", "place": "foundry", "side": "ask", "price": "5", "depth": None, "atMs": "0", **own}])


def way(**own):
    return change("ways", more=[{"id": "smelt", "gives": spot("plate"), "needs": [spot()], "fees": "0", "ship": None, "hoursMs": "0", "most": None, **own}])


def plan(measure, amount):
    return change("purposes", 0, "plan", value=[{"measure": measure, "amount": amount}])


def revised(*rows):
    whole = [{"revision": at + 1, "effectiveMs": str(at), "admittedMs": str(at), "status": "active", "officer": "pilot-1", "authority": "vote-1", "ceiling": None, **row} for at, row in enumerate(rows)]
    return change("purposes", 0, "revisions", value=whole)


SPAN = "it goes from fromMs to toMs, and knownByMs is not before its end"
LISTED = "is not one of result, received, spent, hours, units:<item>, metric:<name>"
POLICIES = [
    ("format: gaiap-policy/1 belongs here, not gaiap-policy/2", change("format", value="gaiap-policy/2")),
    ("entity: Invalid public identifier", change("entity", value="two words")),
    ("The policy is for another entity", change("entity", value="vega")),
    (f"period: {SPAN}", change("period", "fromMs", value="2592000001")),
    (f"period: {SPAN}", change("period", "knownByMs", value="1")),
    (f"prior: {SPAN}", change("prior", value={"fromMs": "5", "toMs": "4", "knownByMs": "5"})),
    ("pools: entity is not one of place", change("pools", value="entity")),
    ("materiality: Below zero", change("materiality", value="-5")),
    ("reserve: Expected a decimal string", change("reserve", value="much")),
    ("turnMs: a turn takes time", change("turnMs", value="0")),
    ("haircut: it takes at most the whole price, 10000", change("haircut", value="10001")),
    ("target: it has a price above zero", change("target", value={"title": "Second Foundry", "price": "0"})),
    ("limits: a time limit is above zero", change("limits", value={"freshMs": "0"})),
    ("limits: a time limit is above zero", change("limits", value={"idleMs": "0"})),
    ("limits: unexplained is at most the whole, 10000", change("limits", value={"unexplained": "10001"})),
    ("quotes 1 ore: side: offer is not one of bid, ask, sold", quote(side="offer")),
    ("quotes 1 ore: sold needs in depth how many units outsiders took at this mean price", quote(side="sold")),
    ("quotes 1 ore: sold needs in depth how many units outsiders took at this mean price", quote(side="sold", depth="0")),
    ("quotes 1 ore: price: Below zero", quote(price="-5")),
    ("quotes 1 two words: item: Invalid public identifier", quote(item="two words")),
    ("quotes ore: Place moon is not in the policy", quote(place="moon")),
    ("ways 1 smelt: Missing field needs", lambda policy: (way()(policy), policy["ways"][0].pop("needs"))),
    ("ways 1 smelt: Missing field fees", lambda policy: (way()(policy), policy["ways"][0].pop("fees"))),
    ("ways 1 smelt: A run gives and needs at least one unit of each good", way(gives=spot("plate", units="0"))),
    ("ways 1 smelt: A run gives and needs at least one unit of each good", way(needs=[spot(units="0")])),
    ("ways 1 smelt: It needs the same good at the same place twice", way(needs=[spot(), spot(units="3")])),
    ("ways 1 smelt: It needs the ore that it gives", way(gives=spot(), needs=[spot(), spot("fuel")])),
    ("ways 1 smelt: A way that takes time names its ship, and the other way round", way(hoursMs="5")),
    ("ways 1 smelt: A way that takes time names its ship, and the other way round", way(ship="hauler")),
    ("ways 1 smelt: most: leave it out, or say how many units a turn can bring", way(most="0")),
    ("ways 1 smelt: fees: Expected a decimal string", way(fees="some")),
    ("ways 1 smelt: needs 2 fuel: Missing field units", way(needs=[spot(), {"item": "fuel", "place": "foundry"}])),
    ("ways smelt: Place moon is not in the policy", way(needs=[spot(place="moon")])),
    ("The policy lists the way smelt twice, as plate and as lamp", lambda policy: (way()(policy), way(gives=spot("lamp"))(policy))),
    ("plate from foundry to foundry is both reachable and unreachable", change("unreachable", value=[{"item": "plate", "from": "foundry", "to": "foundry"}])),
    ("keep ore: Place moon is not in the policy", change("keep", more=[spot(place="moon")])),
    ("The policy lists the stock to keep of ore at foundry twice, as 1 and as 2", change("keep", more=[spot(), spot(units="2")])),
    ("uses 1 ore: designation: both is not one of supply, sale", change("uses", more=[{"item": "ore", "place": None, "designation": "both"}])),
    ("uses ore: Place moon is not in the policy", change("uses", more=[{"item": "ore", "place": "moon", "designation": "sale"}])),
    ("The policy lists the use of ore twice, as sale and as supply", change("uses", more=[{"item": "ore", "designation": "sale"}, {"item": "ore", "designation": "supply"}])),
    ("The policy lists the use of ore at foundry twice, as sale and as supply", change("uses", more=[{"item": "ore", "place": "foundry", "designation": "sale"}, {"item": "ore", "place": "foundry", "designation": "supply"}])),
    ("The policy lists the place aurora twice, as station and as mine", change("places", more=[{"id": "aurora", "parent": None, "kind": "mine"}])),
    ("The policy lists the party vega twice, as independent and as related", change("parties", more=[{"id": "vega", "kind": "related"}])),
    ("parties 1 pilot-1: kind: friend is not one of self, member, related, independent, autonomous, authority, unknown", change("parties", 0, "kind", value="friend")),
    ("purposes 1 plates: aim: win is not one of earn, make, move, build, defend, serve, explore, support", change("purposes", 0, "aim", value="win")),
    ("purposes 1 plates: level: dream is not one of initiative, project, order, standing", change("purposes", 0, "level", value="dream")),
    ("The policy lists the purpose plates twice, as standing to earn and as standing to make", change("purposes", more=[{"id": "plates", "title": "Plates", "level": "standing", "aim": "make"}])),
    ("Purpose plates has an unknown parent nothing", change("purposes", 0, "parent", value="nothing")),
    ("Purpose plates cannot contain itself", change("purposes", 0, "parent", value="plates")),
    ("Purpose plates cannot contain itself", lambda policy: (change("purposes", 0, "parent", value="smelt")(policy), policy["purposes"][2].update(parent="plates"))),
    ("The policy lists the goal guests of plates twice, as 4 and as 5", change("purposes", 0, "goals", value=[{"metric": "guests", "amount": "4"}, {"metric": "guests", "amount": "5"}])),
    ("purposes 1 plates: goals 1 guests: amount: Expected a decimal string", change("purposes", 0, "goals", value=[{"metric": "guests", "amount": "many"}])),
    ("The policy lists the plan result of plates twice, as 4 and as -5", change("purposes", 0, "plan", value=[{"measure": "result", "amount": "4"}, {"measure": "result", "amount": "-5"}])),
    (f"purposes 1 plates: plan 1 profit: measure: profit {LISTED}", plan("profit", "5")),
    (f"purposes 1 plates: plan 1 units:: measure: units: {LISTED}", plan("units:", "5")),
    ("purposes 1 plates: plan 1 result: amount: Expected a decimal string", plan("result", "much")),
    ("purposes 1 plates: plan 1 result: amount: Noncanonical decimal string", plan("result", "+5")),
    ("purposes 1 plates: plan 1 result: amount: 9223372036854775808 is too large", plan("result", str(2 ** 63))),
    ("purposes 1 plates: plan 1 result: A plan goes no lower than the largest loss the books can keep", plan("result", str(-2 ** 63))),
    ("purposes 1 plates: plan 1 hours: Only a result can be planned below zero", plan("hours", "-5")),
    ("purposes 1 plates: The revisions are out of order", revised({"revision": 2})),
    ("purposes 1 plates: The revisions are out of order", revised({}, {"effectiveMs": "0"})),
    ("purposes 1 plates: The revisions are out of order", revised({"admittedMs": "5"}, {"admittedMs": "4"})),
    ("purposes 1 plates: revisions 1: status: stopped is not one of active, paused, closed", revised({"status": "stopped"})),
]

OPTIONAL = """prior pools materiality limits limits.freshMs limits.idleMs limits.unexplained limits.reason reserve turnMs target haircut
purposes purposes.parent purposes.goals purposes.plan purposes.revisions purposes.revisions.ceiling places places.parent parties uses uses.place quotes ways ways.most keep""".split()

EDGES = [
    change("period", value={"fromMs": "5", "toMs": "5", "knownByMs": "5"}), change("haircut", value="10000"), change("limits", value={"unexplained": "10000"}),
    plan("hours", "0"), plan("result", str(1 - 2 ** 63)), revised({}, {"admittedMs": "0"}),
]
