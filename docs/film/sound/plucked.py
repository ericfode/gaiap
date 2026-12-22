from functools import lru_cache

import numpy as np
from scipy.signal import lfilter

from basics import RATE, chance, edges, high, low, samples, smooth
from bodies import through
from loudness import evened


def loop(hz, dull, life):
    turn = RATE / hz
    whole = int(turn - 1.5)
    rest = turn - 1 - whole
    soften = np.array([dull, 1 - 2 * dull, dull])
    between = np.array([-rest * (rest - 1) * (rest - 2) / 6, (rest + 1) * (rest - 1) * (rest - 2) / 2,
                        -(rest + 1) * rest * (rest - 2) / 2, (rest + 1) * rest * (rest - 1) / 6])
    keep = 10 ** (-3 / (life * hz))
    back = np.zeros(whole + 6)
    back[0] = 1
    back[whole - 1:whole + 5] -= keep * np.convolve(soften, between)
    return back


def pluck_push(n, hz, hard, spot, rng):
    m = max(8, int(RATE / hz))
    push = np.zeros(n)
    push[:m] = low(low(rng.normal(0, 1, m) + 1.6 * np.linspace(1, -1, m), 1000 + 3500 * hard, 1), 8000)
    push[:m] *= smooth(np.arange(m) / 12) * smooth((m - np.arange(m)) / 12)
    away = max(1, int(spot * RATE / hz))
    push[away:] -= 0.85 * push[:-away]
    return push / np.sqrt(np.sum(push ** 2))


@lru_cache(None)
def pluck(hz, seconds=2.5, hard=0.4, take=0):
    rng = chance('pluck', hz, hard, take)
    n = samples(seconds)
    last = 6.5 * (196 / hz) ** 0.5
    both = np.zeros((2, n))
    for ear, cents in ((0, -0.7), (1, 0.8)):
        pitch = hz * 2 ** (cents / 1200)
        dull = float(np.clip(0.15 * (hz / 300) ** -0.35, 0.02, 0.24))
        both[ear] = lfilter([1.0], loop(pitch, dull, last), pluck_push(n, hz, hard, 0.4, rng))
    middle = both.mean(0)
    mixed = np.stack([0.72 * middle + 0.28 * both[0], 0.72 * middle + 0.28 * both[1]])
    return evened(edges(high(through(mixed, 'harp'), 60), 0.0003, min(0.25, seconds / 3)))
