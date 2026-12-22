from functools import lru_cache

import numpy as np
from scipy.signal import oaconvolve

from basics import chance, high, samples, times, wander
from clock import BAR, SNAP
from loudness import brought
from space import late_tail

BOGIES = ((0, 4, 12), (0, 8, 12))
AXLES = ((0, 1.0), (1, 0.8))
BOUNCES = ((0, 0, 1), (0.001, 0.003, 0.7), (0.012, 0.022, 0.28), (0.03, 0.045, 0.14))
STEEL = dict(grow=0.0005, lives=(0.54, 0.55, 0.37, 0.40, 0.24, 0.17, 0.11, 0.06, 0.05), tint=(-4, -6, 2.5, 0, 0, 1.5, -9, -10, -18))


@lru_cache(None)
def track():
    ringing = late_tail(STEEL, chance('track', 10))
    return ringing / np.sqrt((ringing ** 2).sum(1).mean())


def bogies(first, last):
    bars = range(int(np.floor((first - SNAP) / BAR)), int(np.ceil((last - SNAP) / BAR)))
    joints = [(SNAP + (n + (spot + late) / 16) * BAR, force) for n in bars for spot in BOGIES[n % 2] for late, force in AXLES]
    return [(at - first, force) for at, force in joints if first <= at < last]


def pairs(moments, start, gap):
    return [(at - start + late * gap, force) for at in moments for late, force in AXLES]


def speed_of(way, start, end, step=0.01):
    moments = np.arange(start, end, step)
    speed = np.gradient([way(t) for t in moments])
    return np.interp(times(samples(end - start)), moments - start, speed / speed.max())


def pushes(joints, speed, rng):
    out = np.zeros(len(speed))
    for at, force in joints:
        for early, late, share in BOUNCES:
            start, m = samples(at + rng.uniform(early, late)), samples(0.0013 * rng.uniform(0.7, 1.3))
            if start + m < len(out):
                out[start:start + m] += 0.24 * force * share * speed[start] * np.hanning(m)
    return np.stack([out, np.roll(out, 9)])


def riding(joints, speed, take=0):
    rng, n = chance('riding', take), len(speed)
    rough = 0.11 * rng.normal(0, 1, (2, n)) * speed ** 1.5 * (0.75 + 0.4 * wander(n, 16, rng))
    wheels = rough + pushes(joints, speed, rng)
    return brought(high(np.stack([oaconvolve(wheels[ear], track()[ear])[:n] for ear in (0, 1)]), 35))
