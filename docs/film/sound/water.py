from functools import lru_cache

import numpy as np

from basics import band, chance, dropped, dying, path, samples, smooth, times
from loudness import brought

STREAM, SPRAY = dict(each=120, bottom=750, top=4300, lean=1.0), dict(each=900, bottom=4300, top=12000, lean=0.0)


def bubble(hz, rising):
    fall = 0.043 * hz + 0.0014 * hz ** 1.5
    m = samples(7 / fall)
    t = times(m)
    return np.sin(2 * np.pi * hz * (t + rising * fall * t * t / 2)) * np.exp(-fall * t) * smooth(np.arange(m) / 20)


def even(sound):
    return sound / np.sqrt(np.mean(sound ** 2))


def bubbles(seconds, rng, each, bottom, top, lean):
    out = np.zeros((2, samples(seconds)))
    for at in rng.uniform(0, seconds, int(each * seconds)):
        hz = np.exp(rng.uniform(np.log(bottom), np.log(top)))
        dropped(out, bubble(hz, rng.uniform(0, 0.12)) * rng.uniform(0.1, 1) ** 2 * (top / hz) ** lean, at, rng.uniform(0.35, 0.65))
    return even(out)


def drops(seconds, rng, falls):
    out, m = np.zeros((2, samples(seconds))), samples(0.02)
    for at, hz in falls:
        side = rng.uniform(0.35, 0.65)
        dropped(out, 0.3 * band(rng.normal(0, 1, m), 2500, 9000) * dying(m, 0.006) * smooth(np.arange(m) / 72), at, side)
        dropped(out, bubble(hz, rng.uniform(0.1, 0.3)) * rng.uniform(0.6, 1), at + rng.uniform(0.008, 0.016), side)
    return even(out)


@lru_cache(None)
def running(seconds, falls):
    rng = chance('running', seconds)
    flow = path(((0, 0), (0.25, 1), (seconds - 0.4, 1), (seconds, 0)), times(samples(seconds)))
    return brought((bubbles(seconds, rng, **STREAM) + 0.35 * bubbles(seconds, rng, **SPRAY)) * flow + 0.8 * drops(seconds, rng, falls))
