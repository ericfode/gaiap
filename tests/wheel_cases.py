"""Small weeks for gaiap wheel with every number worked out by hand, in credits."""

from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "examples" / "wheel"), str(HERE.parent / "examples" / "book")]

from make import AURORA, CASES, CR, FOUNDRY, HOUR, START, TRADE, WEEK, Case, closed
from say import asset, cash, good, into, line, till

STEEL = {"steel": 30 * CR}
SCANNER = {"scanner": 100 * CR}
FREE = {"place": "foundry", "purpose": TRADE}


def pays(case, amount, word, party="yard", **detail):
    case.tell(f"{word.replace(':', '-')}-{case.week}", case.at(5), "spend", {"by": case.pays(amount * CR), "into": [line(word)]}, party=party, **{**FREE, **detail})


def taken(case, amount):
    case.cash -= amount * CR
    return [till(amount * CR)]


def late():
    case = Case(3)
    case.trips(1, 2, 3)
    case.close()
    case.trips(1, 2, 3)
    case.tell("raid", case.at(120), "lose", {"plant": [asset("ship:hauler-3")], "cause": "combat"}, purpose=TRADE)
    case.close()
    case.trips(1, 2)
    case.ship(4)
    case.close()
    case.trips(1, 2, 4)
    case.close()
    return case


def credit():
    case = Case(1)
    due = str(case.at(9000))
    case.buy("fuel", 40, 5 * CR)
    case.tell("on-credit", case.at(2), "buy", {"goods": [good("plate", 100)], "by": [line("payable", 600 * CR, lot="bill-in", dueMs=due)]}, party="kestrel", **FREE)
    case.carry(1, "plate", 100)
    case.tell("sold-on-credit", case.at(101), "sell", {"goods": [good("plate", 100, 1200 * CR)], "by": [line("receivable", lot="bill-out", dueMs=due)]}, party="vega", purpose=TRADE, **AURORA)
    case.close()
    case.trips(1)
    case.cash += 600 * CR
    case.tell("collected", case.at(30), "collect", {"from": [line("receivable", lot="bill-out")], "to": [cash(1200 * CR)]}, party="vega")
    case.tell("settled", case.at(31), "pay", {"from": [cash(600 * CR)], "to": [line("payable", lot="bill-in")]}, party="kestrel")
    case.close()
    return case


def owners():
    case = Case(1)
    case.trips(1)
    case.tell("founder-ship", case.at(150), "gain", {"how": "contributed", "plant": [asset("ship:hauler-2", 700 * CR, item="hauler", **FOUNDRY)]}, party="pilot-6", **FREE)
    case.tell("shared-out", case.at(151), "spend", {"by": case.pays(250 * CR), "into": [line("distributed")]}, party="pilot-6")
    case.close()
    case.trips(1, 2)
    case.tell("raid", case.at(120), "lose", {"plant": [asset("ship:hauler-2")], "cause": "combat"}, purpose=TRADE)
    case.cash += 600 * CR
    case.tell("cover", case.at(130), "collect", {"from": [line("recovery", 500 * CR)], "to": [cash()]}, party="yard", purpose=TRADE)
    case.tell("prize", case.at(131), "collect", {"from": [line("grant", 100 * CR)], "to": [cash()]}, party="yard", purpose=TRADE)
    case.close()
    return case


def fitted():
    case = Case(1)
    case.trips(1)
    case.buy("scanner", 1, 100 * CR)
    case.close(**SCANNER)
    case.trips(1)
    case.tell("fitted", case.at(3), "move", {"goods": [good("scanner", 1)], "from": FOUNDRY, "to": {"lot": "ship:hauler-1"}}, **FREE)
    case.close(**SCANNER)
    case.trips(1)
    case.tell("taken-out", case.at(3), "move", {"goods": [good("scanner", 1)], "from": {"lot": "ship:hauler-1"}, "to": FOUNDRY}, **FREE)
    case.sell("scanner", 1, 90 * CR, "scanner", place="foundry")
    case.close(**SCANNER)
    return case


def site(case, name, fee, steel):
    case.tell(f"{name}-start", case.at(3), "begin", {"as": "build", **({"goods": [good("steel", steel)], "from": FOUNDRY} if steel else {}), "makes": [good("hauler", 1)]}, lot=name, **FREE)
    case.tell(f"{name}-fee", case.at(4), "spend", {"by": case.pays(fee * CR), "into": [into(name, "fee")]}, party="yard", **FREE)


def yard():
    case = Case(1)
    case.trips(1)
    case.buy("steel", 10, 30 * CR)
    site(case, "build-1", 100, 10)
    case.close(**STEEL)
    case.trips(1)
    case.tell("build-1-more", case.at(4), "spend", {"by": case.pays(50 * CR), "into": [into("build-1", "fee")]}, party="yard", **FREE)
    case.tell("build-1-done", case.at(9), "yield", {"used": [good("steel", 10)], "plant": [asset("ship:hauler-2", item="hauler", **FOUNDRY)], "final": True}, lot="build-1", **FREE)
    case.close(**STEEL)
    case.trips(1, 2)
    case.close(**STEEL)
    return case


def given_up():
    case = Case(1)
    case.trips(1)
    site(case, "build-2", 60, 0)
    case.close()
    case.trips(1)
    case.tell("build-2-over", case.at(9), "close", {"into": [line("waste")]}, lot="build-2", purpose=TRADE)
    case.close()
    return case


def swap():
    case = Case(1, stock=[("crystal", 60, 0)])
    case.trips(1)
    case.tell("ship-for-crystal", case.at(3), "buy", {"plant": [asset("ship:hauler-2", item="hauler", **FOUNDRY)], "give": [good("crystal", 60, **FOUNDRY)]}, party="kestrel", **FREE)
    case.tell("scrap", case.at(4), "gain", {"how": "looted", "goods": [good("scrap", 10)]}, **FREE)
    case.tell("fuel-for-scrap", case.at(5), "buy", {"goods": [good("fuel", 7)], "give": [good("scrap", 10, **FOUNDRY)]}, party="kestrel", **FREE)
    case.close()
    return case


def apart():
    case = Case(4)
    case.trips(1)
    case.cash += 500 * CR
    case.tell("ship-sold", case.at(3), "sell", {"plant": [asset("ship:hauler-2", 500 * CR)], "by": [cash()]}, party="kestrel", **FREE)
    case.tell("scrapped", case.at(4), "yield", {"how": "salvaged", "goods": [good("steel", 10)], "to": FOUNDRY, "final": True}, lot="ship:hauler-3", **FREE)
    case.tell("steel-for-ship", case.at(5), "buy", {"goods": [good("steel", 20)], "give": [{"lot": "ship:hauler-4"}]}, party="kestrel", **FREE)
    case.tell("gift", case.at(6), "gain", {"how": "given", "goods": [good("fuel", 20)]}, party="kestrel", **FREE)
    case.close(**STEEL)
    return case


def licence():
    case = Case(1)
    case.tell("licence", case.at(0) + 1, "begin", {"as": "right", "cash": taken(case, 140), "dueMs": str(case.end + 2 * WEEK + 1)}, lot="licence-1", purpose=TRADE, party="empire")
    for week in (1, 2):
        case.trips(1)
        case.close(counted=False)
        case.tell(f"licence-{week}", case.end, "spend", {"by": [line("right", lot="licence-1")], "into": [line("fee")]}, purpose=TRADE, party="empire")
    return case


def loot():
    case = Case(2, stock=[("crystal", 100, 0)])
    case.trips(1)
    case.tell("scrap", case.at(4), "gain", {"how": "looted", "goods": [good("scrap", 10)]}, **FREE)
    case.close(bids=[("scrap", "foundry", 350, 100)])
    case.trips(1)
    case.sell("scrap", 10, 350, "scrap", place="foundry")
    case.close(bids=[("scrap", "foundry", 350, 100)])
    case.trips(1)
    case.buy("fuel", 40, 5 * CR, name="more")
    case.carry(2, "crystal", 100, 3 * CR)
    case.close()
    return case


def across():
    case = Case(1)
    case.buy("plate", 100, 6 * CR)
    case.buy("fuel", 40, 5 * CR)
    case.ship(2, hour=1)
    case.carry(2, "plate", 100, 12 * CR, start=150, hours=208)
    for counted in (False, False, True):
        case.close(bids=[("plate", "aurora", 12 * CR, 100)], counted=counted)
    return case


def made():
    case = Case(1, stock=[("steel", 10, 30 * CR)])
    case.ways = [("smelt", ("steel", "foundry", 10), [("ore", "foundry", 20)], 0, None, 0)]
    case.trips(1)
    case.make("beam", 5, 50 * CR, ("steel", 10))
    case.close(bids=[("beam", "foundry", 100 * CR, 10)])
    case.trips(1)
    case.sell("beam", 2, 100 * CR, "beams", place="foundry")
    case.close()
    return case


def unquoted():
    case = Case(1)
    case.trips(1, bought=120)
    case.close(fuel=None, plate=None)
    case.buy("plate", 100, 6 * CR)
    case.carry(1, "plate", 100, 12 * CR)
    case.close(fuel=10 * CR)
    return case


def half():
    case = Case(3)
    case.trips(1, 2, 3)
    case.ship(4, 5, each=600 * CR)
    case.close()
    case.trips(1, 2, 3, 4)
    case.close()
    return case


def corrected():
    case = Case(1)
    case.trips(1)
    when = case.at(160)
    case.ship(2)
    case.close(counted=False)
    case.trips(1)
    case.cash += 50 * CR
    case.tell("hauler-2-right", when, "buy", {"plant": [asset("ship:hauler-2", 650 * CR, item="hauler", **FOUNDRY)], "by": [cash(650 * CR)]}, place="foundry", purpose=TRADE, actor="pilot-5", party="yard")
    case.events[-1].update(revision=2, corrects="hauler-2", observedMs=str(case.at(1)), admittedMs=str(case.at(1)))
    case.close()
    return case


def explained():
    case = Case(1)
    case.trips(1)
    when = case.at(20)
    case.cash -= 100 * CR
    case.close()
    case.trips(1, each=1210)
    case.tell("found-receipt", when, "buy", {"goods": [good("fuel", 20)], "by": [cash(100 * CR)]}, place="foundry", purpose=TRADE, actor="pilot-1", party="kestrel")
    case.events[-1].update(observedMs=str(case.at(1)), admittedMs=str(case.at(1)))
    case.close()
    return case


def early():
    case = Case(1, start=START - 3 * WEEK // 7)
    case.tell("old-repair", case.end - WEEK // 7, "spend", {"by": case.pays(50 * CR), "into": [line("upkeep")]}, party="yard", **FREE)
    case.trips(1)
    case.close()
    case.ship(2, hour=1, each=1300 * CR)
    case.trips(1, 2)
    case.close()
    return case


def leaks():
    case = Case(2)
    case.trips(1, 2)
    pays(case, 10, "fee")
    pays(case, 20, "fee:toll")
    pays(case, 30, "tax")
    case.buy("plate", 10, 6 * CR, name="spare")
    case.tell("spoiled", case.at(6), "lose", {"goods": [good("plate", 10)], "cause": "fire"}, **FREE)
    case.tell("robbed", case.at(7), "lose", {"cash": taken(case, 40), "cause": "theft"}, purpose=TRADE)
    case.tell("away", case.at(110), "move", {"plant": [asset("ship:hauler-2")], "from": FOUNDRY, "to": AURORA}, purpose=TRADE)
    case.tell("raid", case.at(120), "lose", {"plant": [asset("ship:hauler-2")], "cause": "combat"}, purpose=TRADE)
    case.close(hauler=900 * CR)
    case.quotes.append({**case.quotes[2], "place": "aurora", "price": str(950 * CR)})
    return case


def shelf():
    case = Case(1)
    case.trips(1)
    case.buy("hauler", 1, 700 * CR)
    case.close()
    case.trips(1)
    case.tell("hauler-2", case.at(3), "begin", {"as": "plant", "goods": [good("hauler", 1)], "from": FOUNDRY}, lot="ship:hauler-2", **FREE)
    case.close()
    case.trips(1)
    case.close()
    return case


def planned():
    case = Case(1)
    case.plans, case.spare = {"grow": [{"measure": "result", "amount": str(350 * CR)}]}, {2: "grow"}
    case.trips(1)
    case.ship(2)
    case.close()
    case.trips(1, 2)
    case.close()
    return case


CASES = {**CASES, "late": late, "credit": credit, "owners": owners, "fitted": fitted, "yard": yard, "given-up": given_up, "swap": swap, "apart": apart, "licence": licence, "loot": loot,
         "across": across, "made": made, "unquoted": unquoted, "half": half, "corrected": corrected, "explained": explained, "early": early, "leaks": leaks, "shelf": shelf, "planned": planned, "fewer-guests": lambda: closed((120, 100))}

EXPECTED = {
"weeks": """
verdict reason received paid left put own ready credits work more hours use growth payback holds
unknown first  1200     500  700  700 700 700   0       80   -    -     -   -      -       ships
turns   hours  2400     1200 1200 700 700 700   500     120  500  350   150 500    1.4     goods
turns   hours  2400     1000 1400 0   0   0     1400    160  200  400  -200 200    3.5     buyers
stands  buyers 2400     1000 1400 0   0   0     1400    160  0    0     0   0      -       buyers
""",
"old-stock": """
verdict reason received paid stock left once credits more use
unknown first  2400     900  -1100 400  1100 1500    -    -
stands  stock  3600     1000 -2200 400  2200 2600    0    0
stands  stock  4800     1100 -3300 400  3300 3700    0    0
""",
"loan": """
verdict reason  received paid left outside put  own pushed unpaid ready credits more hours use growth payback
unknown first   1200     800  400  2100    2100 400 1700   1700   2100  400     -    -     -   -      -
pushed  outside 4800     3200 1600 0       0    0   0      100    0     1600    1200 1200  0   1200   1.75
stands  buyers  4800     3200 1600 0       700  700 0      0      700   900     0    0     0   0      -
turns   hours   6000     4000 2000 0       0    0   0      0      0     2000    400  400   0   400    1.75
""",
"dear": """
verdict reason received paid left more hours use prices growth
unknown first  1200     800  400  -    -     -   -      -
lifted  prices 2400     1600 800  400  0     0   400    0
""",
"idle": """
verdict reason received paid left put own credits more growth payback idle
unknown first  2400     1600 800  700 700 100     -    -      -       0
stands  idle   2400     1600 800  0   0   800     0    0      -       700
""",
"replaced": """
verdict reason received paid lost left put ready credits back more hours use  spared growth payback losses
unknown first  3600     2400 0    1200 0   0     1200    0    -    -     -    -      -      -       0
slows   losses 3600     2400 700  500  0   0     500     0    -700 0     -700 0      -700   -       700
lifted  losses 3600     2400 0    1200 0   0     1200    0    700  0     700  700    0      -       0
""",
"closed": """
verdict reason  received paid left more use spared growth
unknown first   2400     2100 300  -    -   -      -
lifted  service 2400     1600 800  500  500 500    0
""",
"own-fuel": """
verdict reason received paid left credits work fees
unknown first  3600     2060 1540 1540    160  60
""",
"two-haulers": """
verdict reason received paid left more hours use  growth
unknown first  1200     800  400  -    -     -    -
slows   use    1200     1000 200  -200 400   -600 -200
""",
"water": """
verdict   reason received paid stock left credits back more prices growth
unknown   first  52       0    -40   12   52      -40  -    -      -
runs-down stock  52       0    -56   -4   52      -56  -16  -16    0
""",
"unsure": """
verdict reason received paid left once credits gaps
unknown first  1200     800  400  0    400     0
unknown gaps   1200     800  400  -100 300     100
""",
"unpriced": """
verdict reason received paid left more use growth
unknown first  1200     800  400  -    -   -
unknown price  1700     1000 700  300  300 300
""",
"saved-up": """
verdict reason received paid left put  own saved pushed credits more hours growth payback
unknown first  2400     1600 800  0    0   0     0      800     -    -     -      -
stands  buyers 2400     1600 800  0    0   0     0      800     0    0     0      -
stands  buyers 2400     1600 800  1400 800 600   0      -600    0    0     0      -
turns   hours  4800     3200 1600 0    0   0     0      1600    800  800   800    1.75
""",
"late": """
verdict reason received paid lost left put ready credits back more hours use  spared growth payback
unknown first  3600     2400 0    1200 0   0     1200    0    -    -     -    -      -      -
slows   losses 3600     2400 700  500  0   0     1200    -700 -700 0     -700 0      -700   -
lifted  losses 2400     1600 0    800  0   0     100     700  300  -400  700  700    -400   -
turns   hours  3600     2400 0    1200 0   0     1200    0    400  400   0    0      400    -
""",
"credit": """
verdict reason received paid left kept credits claims debts more
unknown first  1200     800  400  400  -200    1200   -600  -
stands  buyers 1200     800  400  400  1000    -1200  600   0
""",
"owners": """
verdict reason received paid lost left once outside put own pushed unpaid ready out credits back more hours use  growth
unknown first  1200     800  0    400  0    700     700 400 300    300    700   250 150     0    -    -     -    -
slows   losses 2400     1600 700  100  600  0       0   0   0      200    0     0   1400    -700 -300 400   -700 -300
""",
"fitted": """
verdict reason received paid stock left put own ready credits back more use growth
unknown first  1200     900  100   400  100 100 100   300     0    -    -   -
stands  buyers 1200     800  0     400  0   0   100   400     0    0    0   0
stands  stock  1290     800  -100  390  0   0   0     490     -100 -10  -10 -10
""",
"yard": """
verdict reason received paid stock left put own ready credits more hours growth payback
unknown first  1200     1100 300   400  400 400 300   0       -    -     -      -
stands  buyers 1200     800  0     400  50  50  450   350     0    0     0      -
turns   hours  2400     1600 0     800  0   0   0     800     400  400   400    1.125
""",
"given-up": """
verdict reason received paid lost left put own ready credits back more use growth losses
unknown first  1200     800  0    400  60  60  0     340     0    -    -   -      0
slows   losses 1200     800  60   340  0   0   0     400     -60  -60  -60 -60    60
""",
"swap": """
verdict reason received paid stock left once put own pushed unpaid ready credits
unknown first  1200     800  35    435  700  735 435 300    300    735   400
""",
"apart": """
verdict reason received paid left once put  own pushed credits
unknown first  1200     800  400  1500 1000 400 600    900
""",
"licence": """
verdict reason received paid left credits claims more fees
unknown first  1200     870  330  260     70     -    70
stands  buyers 1200     870  330  400     -70    0    70
""",
"loot": """
verdict reason received paid stock left once credits work more hours use  growth
unknown first  1200     800  0     400  0    400     40   -    -     -    -
turns   use    1235     800  0     435  0    435     40   35   0     35   35
slows   use    1500     1000 -100  400  100  500     80   -35  435   -470 -35
""",
"across": """
verdict   reason  received paid stock left put  own pushed unpaid ready credits back work idle more hours use growth payback
unknown   first   0        800  800   0    1500 0   1500   1500   1500  -1500   0    0    0    -    -     -   -      -
runs-down costs   0        0    0     0    0    0   0      1500   0     0       0    0    0    0    0     0   0      -
pushed    savings 1200     0    -800  400  0    0   0      1100   0     1200    -800 208  0    400  0     400 400    -
""",
"made": """
verdict reason received paid stock left put own ready credits back more use prices growth payback
unknown first  1200     850  50    400  350 350 350   350     -300 -    -   -      -      -
turns   use    1400     800  -140  460  0   0   0     600     -140 60   60  0      60     5.8334
""",
"unquoted": """
verdict reason received paid stock left put own credits back more hours use prices growth
unknown first  1200     1200 400   400  400 400 0       0    -    -     -   -      -
slows   prices 1200     600  -400  200  0   0   600     -400 -200 0     0   -200   0
""",
"half": """
verdict reason received paid left put  own ready credits more hours growth payback idle
unknown first  3600     2400 1200 1200 1200 1200 0       -    -     -      -       0
turns   hours  4800     3200 1600 0    0    0    1600    400  400   400    3       600
""",
"corrected": """
verdict reason received paid left once put own pushed unpaid ready credits more
unknown first  1200     800  400  0    650 400 250    250    650   -250    -
stands  idle   1200     800  400  0    0   0   0      0      0     400     0
""",
"explained": """
verdict reason received paid stock left once put own credits gaps
unknown first  1200     900  100   400  0    100 100 300     0
stands  buyers 1210     800  0     410  0    0   0   410     0
""",
"early": """
verdict reason  received paid left put  own saved pushed unpaid credits more hours growth
unknown first   1200     800  400  0    0   0     0      0      400     -    -     -
pushed  savings 2400     1600 800  1300 800 400   100    100    -500    400  400   400
""",
"leaks": """
verdict reason received paid stock lost left once credits back losses fees tolls tax
unknown first  2400     1720 0     900  -220 -40  640     -900 1000   10   20    30
""",
"shelf": """
verdict reason received paid stock left put own pushed unpaid ready credits idle
unknown first  1200     1500 700   400  700 400 300    300    700   -300    0
stands  buyers 1200     800  0     400  0   0   0      0      700   400     0
stands  idle   1200     800  0     400  0   0   0      0      0     400     700
""",
"planned": """
verdict reason received paid left put own ready more hours growth payback forecast
unknown first  1200     800  400  700 400 700   -    -     -      -       -
pushed  savings 2400    1600 800  0   0   0     400  400   400    1.75    2
""",
"fewer-guests": """
verdict reason received paid left more use spared growth
unknown first  2400     2200 200  -    -   -      -
turns   use    2400     2100 300  100  100 0      100
""",
}


def held():
    base, wide = lambda **more: Case(1, **more), [("plate", "aurora", 12 * CR, 500)]
    lamps, two = base(stock=[("crystal", 5, 0)]), Case(2)
    lamps.make("lamp", 5, 5 * CR, ("crystal", 5))
    lamps.sell("lamp", 5, 12 * CR, "lamps", place="foundry")
    cases = {"ships": (base(), wide, {}), "idle": (two, wide, {}), "credits": (base(), wide, {"reserve": str(5000 * CR)}), "places": (base(), wide, {"most": "100"}),
             "goods": (lamps, [("lamp", "foundry", 20 * CR, 10)], {}), "buyers": (base(), [("plate", "aurora", 802, 500)], {}), "unquoted": (base(), wide, {"quotes": []})}
    for case, bids, more in cases.values():
        case.trips(1)
        case.close(bids=bids)
        if most := more.pop("most", None):
            more["ways"] = [{**way, "most": most} for way in case.policy()["ways"]]
    return {name: (case, more) for name, (case, _, more) in cases.items()}


def hold(by, item, place, units, each, gets=None, way=None, ship=None, idle=None):
    return {"by": by, "item": item, "place": place, "units": str(units), "each": str(each), "gets": gets and str(gets), "way": way, "ship": ship, "idle": idle and str(idle)}


HAUL = ("plate", "aurora", 500, 1200, 800, "carry-plates", "hauler")
HOLDS = {"ships": hold("ships", *HAUL, "0"), "idle": hold("ships", *HAUL, "1"), "credits": hold("credits", *HAUL, "0"), "places": hold("places", *HAUL, "0"),
         "goods": hold("goods", "lamp", "foundry", 10, 2000), "dearer": hold("goods", "ore", "foundry", 200, 200, 100, "mine-ore", "hauler", "0"),
         "buyers": hold("buyers", "plate", "aurora", 100, 1200), "unquoted": None}


def loop(item, made, used, ratio, before=None, bought=0, each=None, back=None):
    return {"item": item, "made": str(made), "used": str(used), "ratio": str(ratio), "before": before, "bought": str(bought), "each": each, "back": back}


def lot(name, item, week, hour, price, hours, more, replaces=0):
    at = None if week is None else str(START + (week - 1) * WEEK + hour * HOUR)
    return {"lot": name, "item": item, "atMs": at, "price": str(price * CR), "replaces": str(replaces * CR), "hoursMs": str(hours * HOUR), "more": None if more is None else str(more * CR)}


def put(name, item, week, hour, price, shelf, replaces, works):
    at = str(START + (week - 1) * WEEK + hour * HOUR)
    return {"lot": name, "item": item, "atMs": at, "price": str(price * CR), "shelf": str(shelf * CR), "replaces": str(replaces * CR), "amount": str((price - shelf - replaces) * CR), "works": works}


def row(name, item, place, units, amount):
    return {"line": name, "item": item, "place": place, "units": units and str(units), "amount": str(amount * CR)}


LOOPS = {"own-fuel": [loop("fuel", 120, 160, 7500, bought=40, each="500", back="30000"), loop("ore", 200, 200, 10000, back="30000")], "weeks": [loop("ore", 400, 400, 10000, before="10000")], "loan": []}
LOTS = {"weeks": [lot("ship:hauler-3", "hauler", 1, 160, 700, 120, 1900), lot("ship:hauler-4", "hauler", 2, 160, 700, 80, 400)],
        "replaced": [lot("ship:hauler-4", "hauler", 2, 160, 700, 40, None, replaces=700)], "yard": [lot("ship:hauler-2", "hauler", 2, 9, 450, 40, 400)],
        "fitted": [lot("ship:hauler-1", "scanner", 2, 3, 100, 80, -10)], "given-up": [lot("build-2", None, None, 0, 60, 0, None)], "idle": [lot("ship:hauler-3", "hauler", 1, 160, 700, 0, 0)],
        "swap": [lot("ship:hauler-2", "hauler", 1, 3, 700, 0, None)]}
TARGETS = {"weeks": {"title": "Second smelter", "price": "400000", "saved": "330000", "refill": "0", "missing": "70000", "turnsLeft": "5000", "projection": True}, "loan": None}
PUT = {("yard", 1): [put("ship:hauler-2", "hauler", 1, 4, 100, 0, 0, None), put(None, "steel", 1, 168, 300, 0, 0, None)],
       ("yard", 2): [put("ship:hauler-2", "hauler", 2, 4, 50, 0, 0, True), put("ship:hauler-2", "hauler", 2, 4, 300, 300, 0, True)],
       ("fitted", 2): [put("ship:hauler-1", "scanner", 2, 3, 100, 100, 0, True)], ("replaced", 2): [put("ship:hauler-4", "hauler", 2, 160, 700, 0, 700, True)]}
ONCE = {("apart", 1): [row("from-equipment", "steel", "foundry", 30, 900), row("equipment-sold", "hauler", "foundry", None, 500), row("given", "fuel", "foundry", 20, 100)]}
MISSING = {("unpriced", 2): [{"item": "spice", "place": "foundry", "side": "bid", "amount": "50000"}, {"item": "spice", "place": "foundry", "side": "ask", "amount": "-20000"}]}
