from functools import lru_cache

import numpy as np
from scipy.signal import oaconvolve

from basics import RATE, chance, dropped, high, low, samples, times, wander
from loudness import brought
from space import late_tail

STONE = dict(grow=0.0004, lives=(0.25, 0.22, 0.16, 0.10, 0.07, 0.05, 0.04, 0.03, 0.02), tint=(2, 3, 2, 1, 2, 2, 0, -6, -12))
APART = 1 / 900


@lru_cache(None)
def block():
    ringing = late_tail(STONE, chance('block'))
    return ringing / np.sqrt((ringing ** 2).sum(1).mean())


def moving(seconds, peak):
    x = times(samples(seconds)) / seconds
    return np.where(x < peak, np.sin(np.pi / 2 * x / peak), np.cos(np.pi / 2 * (x - peak) / (1 - peak))) ** 2


def grit(speed, rng):
    way = np.cumsum(speed) / RATE
    spots = np.cumsum(rng.exponential(APART, int(1.3 * way[-1] / APART) + 10))
    out = np.zeros((2, len(speed)))
    for start in np.searchsorted(way, spots[spots < way[-1]]):
        bump = rng.exponential(1.0) * speed[start] ** 0.7 * np.hanning(samples(rng.uniform(0.0003, 0.0012)))
        dropped(out, bump, start / RATE, rng.uniform(0.35, 0.65))
    return out


@lru_cache(None)
def dragged(seconds, peak=0.5, take=0):
    rng, speed = chance('dragged', seconds, take), moving(seconds, peak)
    n = len(speed)
    rough = low(rng.normal(0, 1, (2, n)), 6000, 1) * speed ** 1.2 * (1 + 0.9 * wander(n, 40, rng))
    push = grit(speed, rng) + 0.3 * rough
    return brought(high(np.stack([oaconvolve(push[ear], block()[ear])[:n] for ear in (0, 1)]), 35))
