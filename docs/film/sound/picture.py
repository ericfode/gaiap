import numpy as np

from clock import said, says

BORN = 1.75
DEPART, ARRIVE = says('water'), 10.22
OTHERS = 51
LANDINGS = [says('till', 1) + 0.03 + k * (said('till') - says('till', 1) - 0.05) / (OTHERS - 1) for k in range(OTHERS)]
UNITS = [13.0 + 0.34 * j for j in range(4)]
GLOW = says('twelve', 2)
TURN = (17.35, 19.15)
ENTERS = 19.4
WAGON, HAVE = 14, 52
WAGONS = [float(at) for at in np.linspace(says('fiftysix', 1), says('fiftysix', 3), 4)]
BEAT = WAGONS[1] - WAGONS[0]
STOPS = WAGONS[-1] + BEAT
GUESTS = [says('onestation', 1) + 0.13 * j for j in range(4)]
JOINING = [says('faction', i) for i in (0, 1, 3, 4, 5, 6, 7)]
SLOWS = (43.84, 46.2)
THREAD = 0.045
REFUSED, FADING, CAUGHT, SIDING, PARKED = 54.8, 55.75, 56.62, 59.4, 60.45
POUR_IN, POUR_HERE, POUR_GONE = (62.72, 66.72), (63.3, 65.2), (65.42, 66.72)
STILL_HERE = 27813290 / 80354585
TOPS_MEET = says('equal', 2)
SPLIT = (70.3, 71.45)
OUT, SAND = (75.7, 77.8), (79.35, 81.6)
FOLDS = ((81.0, 82.15), (82.2, 83.35))
ROW = ('Exchange', 'Guests', 'Freight', 'Salvage', 'No job', 'Vega', 'Deep ice', 'Guard', 'Outer run')
PLACES = dict(zip(ROW, np.linspace(-0.8, 0.8, len(ROW))))
QUARTER = 0.25
PLATES, SLIDES = [88.2 + QUARTER * k for k in range(len(ROW))], 0.3
RISES, RISEN = [says('jobs', 2) + QUARTER * k for k in range(4)], 0.69
SINKS, FALLEN = [says('jobs', 3) + QUARTER * k for k in range(4)], 0.32
LIT = says('ice')
WATER = (96.4, 98.0)
SLAB, LIFTED = (98.3, 99.75), 98.9
RED, SHUTS = says('close'), (104.08, 104.4)
LAUNCH, LANDED = 104.5, 107.4
BLOCK, STOREYS = 108.1, [108.675 + 0.575 * k for k in range(4)]
TICK = (BLOCK - LANDED) / 6
TO_FREIGHT = (1,) * 5 + (2,) * 10 + (3,) * 5
TO_EXCHANGE = tuple(ships * beat for ships in (1, 2, 2, 3) for beat in (0, 1, 1, 0, 1))
WHEEL = (112.5, 114.2)
GREEN = (114.3, 116.0)
POSTS = [says('all', i) for i in range(3)]
BEYOND = (120.2, 121.4)
TURNS = (121.4, 123.4)
WORDS = (122.87, 123.55, 124.1, 124.82, 125.3)
LETTERS = [(11 + 31.5 * k) / 137 for k in range(5)]
ROLLS, REST = 125.9, 128.5


def rising(x):
    return x ** 4 * (x * x - 3 * x + 2.5)


def glide(x, start=0.36, end=0.1):
    whole = 1 - start / 2 - end / 2
    if x < start:
        return start * rising(x / start) / whole
    if x > 1 - end:
        return 1 - end * rising((1 - x) / end) / whole
    return (x - start / 2) / whole


def ridden(t):
    return glide(float(np.clip((t - DEPART) / (ARRIVE - DEPART), 0, 1)))


def tail(t):
    since, slowing = t - WAGONS[0], min(max(t - WAGONS[-1], 0), BEAT)
    pace = WAGON / BEAT
    if since < 0:
        return WAGON / 2 + pace * since - 9 * since ** 2
    if slowing:
        return 3.5 * WAGON + pace * slowing * (1 - slowing / BEAT / 2)
    return WAGON / 2 + pace * since


def when(reach, goal, start, end):
    for _ in range(50):
        middle = (start + end) / 2
        start, end = (middle, end) if reach(middle) < goal else (start, middle)
    return (start + end) / 2


def rolled_to(spot):
    return when(tail, spot, ENTERS, STOPS)


def wheels():
    return [rolled_to(WAGON * j + spot) for j in range(4) for spot in (2.6, 11.4)]


def swarm_clock(t):
    start, end = SLOWS
    x = np.clip((t - start) / (end - start), 0, 1)
    still = rising(x) * (end - start) + max(0.0, t - end)
    return t - still * (1 - THREAD)


def swarm_when(moment):
    return moment if moment < SLOWS[0] else when(swarm_clock, moment, SLOWS[0], 60.0)


def left_height(t):
    return float(np.clip((t - POUR_IN[0]) / (POUR_IN[1] - POUR_IN[0]), 0, 1))


def right_height(t):
    here = np.clip((t - POUR_HERE[0]) / (POUR_HERE[1] - POUR_HERE[0]), 0, 1)
    gone = np.clip((t - POUR_GONE[0]) / (POUR_GONE[1] - POUR_GONE[0]), 0, 1)
    return float(STILL_HERE * here + (1 - STILL_HERE) * gone)


def landings(crowds):
    first = LANDED - (len(crowds) - 1) * TICK
    return [(first + k * TICK - early * TICK / 4, k / (len(crowds) - 1), early) for k, ships in enumerate(crowds) for early in range(ships)[::-1]]
