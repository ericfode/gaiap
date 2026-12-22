from functools import lru_cache

import numpy as np

from basics import RATE, band, chance, dying, edges, gain, high, low, samples, times
from bodies import through
from loudness import evened


def ring(n, partials, rng, spread=0.0):
    out = np.zeros((2, n))
    t = times(n)
    for hz, loud, t60 in partials:
        m = min(n, samples(1.4 * t60))
        if hz > 16000 or m < 2:
            continue
        tone = loud * np.exp(-6.9078 * t[:m] / t60) * np.sin(2 * np.pi * hz * t[:m] + rng.uniform(0, 2 * np.pi))
        lean = np.clip(rng.normal(0, spread), -0.9, 0.9)
        out[0, :m] += tone * (1 - lean)
        out[1, :m] += tone * (1 + lean)
    return out


def onset(n, seconds):
    return 1 - np.exp(-times(n) / seconds)


def knock(n, bottom, top, count, t60, rng):
    hz = np.exp(rng.uniform(np.log(bottom), np.log(top), count))
    loud = rng.uniform(0.4, 1.0, count) * (bottom / hz) ** 0.6
    last = t60 * (bottom / hz) ** 0.35 * rng.uniform(0.6, 1.3, count)
    return ring(n, zip(hz, loud, last), rng, 0.35) / np.sqrt(count)


def hiss(n, bottom, top, t60, rng):
    return band(rng.normal(0, 1, (2, n)), bottom, top) * dying(n, t60)


def string_life(hz):
    return 9.5 / (1 + (hz / 330) ** 0.95)


def piano_partials(hz, hard, rng):
    stiff = 3.0e-4 * (hz / 262) ** 1.25
    edge = 560 * 6.0 ** hard * (hz / 262) ** 0.55
    for k in range(1, 90):
        f = hz * k * np.sqrt((1 + stiff * k * k) / (1 + stiff))
        if f > 12000:
            return
        loud = (1 + (f / edge) ** 2) ** -1.75 / (1 + (135 / f) ** 2) * gain(rng.normal(0, 3.5))
        loud *= 0.3 + 0.7 * abs(np.sin(np.pi * k * 0.119)) if k < 20 else 0.6
        life = 1.4 * string_life(f) * np.exp(rng.normal(0, 0.45))
        for cents, share, last in ((-0.8, 0.45, 0.42), (0.1, 0.38, 0.6), (0.95, 0.22, 1.35)):
            yield f * 2 ** ((cents + rng.normal(0, 0.15)) / 1200), loud * share, life * last


def hammer(n, seconds):
    m = samples(seconds)
    push = np.zeros(n)
    push[:m] = np.sin(np.pi * np.arange(m) / m) ** 2
    return push / np.sqrt(np.sum(push ** 2))


@lru_cache(None)
def piano(hz, seconds=5.0, hard=0.3, take=0):
    rng = chance('piano', hz, hard, take)
    n = samples(seconds)
    strings = ring(n, piano_partials(hz, hard, rng), rng, 0.22) * onset(n, 0.0024 - 0.0014 * hard)
    struck = strings + hammer(n, 0.0052 / (1 + hard)) * (0.9 + 1.2 * hard)
    felt = hiss(n, 900, 2600 + 4000 * hard, 0.03, rng) * (0.006 + 0.012 * hard)
    return evened(edges(high(through(struck, 'piano') + felt, 30), 0.0006, min(0.3, seconds / 3)))


@lru_cache(None)
def marimba(hz, seconds=2.0, hard=0.4, take=0):
    rng = chance('marimba', hz, hard, take)
    n = samples(seconds)
    life = 1.9 * (196 / hz) ** 0.62
    bar = [(hz, 1.0, life), (hz * 1.0012, 0.18, life * 0.8), (hz * 3.97, 0.10 + 0.22 * hard, life * 0.24),
           (hz * 9.35, 0.03 + 0.10 * hard, life * 0.09), (hz * 15.9, 0.05 * hard, life * 0.05)]
    tone = ring(n, bar, rng, 0.08) * onset(n, 0.0022)
    stick = knock(n, 240, 2400, 26, 0.05, rng) * (0.10 + 0.16 * hard)
    felt = hiss(n, 500, 2600, 0.014, rng) * (0.02 + 0.05 * hard)
    return evened(edges(tone + stick + felt, 0.0006, min(0.2, seconds / 3)))


@lru_cache(None)
def glass(hz, seconds=2.2, hard=0.4, take=0):
    rng = chance('glass', hz, hard, take)
    n = samples(seconds)
    life = 1.7 * (1568 / hz) ** 0.5
    shell = [(hz * (1 + d), a, life * l) for d, a, l in ((0, 0.62, 1.0), (0.0011, 0.38, 0.85))]
    shell += [(hz * 2.0 * (1 + rng.normal(0, 0.0006)), 0.10, life * 0.6), (hz * 2.74, 0.16 * (0.4 + hard), life * 0.42),
              (hz * 5.36, 0.09 * (0.3 + hard), life * 0.2), (hz * 8.8, 0.05 * hard, life * 0.1)]
    tone = ring(n, shell, rng, 0.25) * onset(n, 0.0014)
    touch = hiss(n, 3000, 11000, 0.006, rng) * 0.05 * hard
    return evened(edges(tone + touch, 0.0004, min(0.2, seconds / 3)))


@lru_cache(None)
def bell(hz, seconds=6.0, hard=0.3, take=0):
    rng = chance('bell', hz, hard, take)
    n = samples(seconds)
    life = 7.0 * (784 / hz) ** 0.5
    parts = ((0.5, 0.22, 1.3), (1, 1.0, 1.0), (1.5, 0.05, 0.6), (2, 0.34, 0.62), (3, 0.16, 0.42), (4.02, 0.12 * hard + 0.05, 0.3),
             (5.43, 0.10 * hard + 0.03, 0.18), (6.8, 0.10 * hard, 0.12), (8.9, 0.08 * hard, 0.07))
    shell = [(hz * r * (1 + s), a * w, life * l) for r, a, l in parts for s, w in ((-0.00035, 0.55), (0.00042, 0.45))]
    tone = ring(n, shell, rng, 0.3) * onset(n, 0.0035 - 0.002 * hard)
    touch = knock(n, 900, 5200, 18, 0.03, rng) * 0.05 * (0.3 + hard)
    return evened(edges(tone + touch, 0.0008, min(0.6, seconds / 3)))


def skin_partials(hz, rng, life):
    for ratio, loud, last in ((1, 1.0, 1.0), (1.59, 0.55, 0.6), (2.14, 0.36, 0.45), (2.30, 0.28, 0.4), (2.65, 0.22, 0.34),
                              (2.92, 0.2, 0.3), (3.5, 0.13, 0.24), (4.06, 0.09, 0.2), (4.8, 0.06, 0.16), (5.6, 0.04, 0.12)):
        yield hz * ratio * (1 + rng.normal(0, 0.004)), loud, life * last


@lru_cache(None)
def drum(hz, seconds=3.0, hard=0.5, take=0, life=1.6, dive=0.35):
    rng = chance('drum', hz, hard, take, life)
    n = samples(seconds)
    t = times(n)
    bend = np.cumsum(hz * (1 + dive * np.exp(-t / 0.035))) / RATE
    core = np.sin(2 * np.pi * bend) * np.exp(-6.9078 * t / life)
    skin = ring(n, list(skin_partials(hz, rng, life))[1:], rng, 0.2) * 0.5
    beater = low(rng.normal(0, 1, (2, n)), 240 + 900 * hard, 2) * dying(n, 0.07) * (0.5 + hard)
    return evened(edges((core + skin + beater) * onset(n, 0.0025), 0.0008, min(0.5, seconds / 3)))


@lru_cache(None)
def wood(hz, seconds=0.6, hard=0.4, take=0):
    rng = chance('wood', hz, hard, take)
    n = samples(seconds)
    block = [(hz, 1.0, 0.13), (hz * 2.42, 0.4, 0.07), (hz * 3.9, 0.22, 0.045), (hz * 6.1, 0.12 * hard, 0.03)]
    tone = ring(n, block, rng, 0.1) + knock(n, hz * 0.4, hz * 6, 30, 0.06, rng) * 0.6
    return evened(edges(tone * onset(n, 0.0012), 0.0004, 0.1))


@lru_cache(None)
def tile(hz, seconds=0.35, hard=0.4, take=0):
    rng = chance('tile', hz, hard, take)
    n = samples(seconds)
    thin = [(hz, 1.0, 0.15), (hz * 2.0, 0.3, 0.10), (hz * 2.76, 0.12 + 0.2 * hard, 0.06), (hz * 5.4, 0.05 + 0.15 * hard, 0.03)]
    tap = hiss(n, 1800, 7000, 0.008, rng) * (0.04 + 0.08 * hard)
    return evened(edges(ring(n, thin, rng, 0.12) * onset(n, 0.0009) + tap, 0.0012, 0.1))


SHEETS = ((280, 900, 0.001, 1.0, 0.5), (900, 2600, 0.003, 0.95, 0.8), (2600, 6200, 0.008, 0.8, 1.0),
          (6200, 11000, 0.014, 0.55, 0.8), (11000, 17000, 0.02, 0.35, 0.4))


def sheet_modes(bottom, top, last, rng, count=200):
    hz = np.exp(rng.uniform(np.log(bottom), np.log(top), count))
    return zip(hz, rng.uniform(0.2, 1, count) / np.sqrt(count), last * rng.uniform(0.5, 1.2, count))


@lru_cache(None)
def cymbal(hz=260.0, seconds=5.0, hard=0.5, take=0):
    rng = chance('cymbal', hz, seconds, hard, take)
    n = samples(seconds)
    out = np.zeros((2, n))
    for bottom, top, rise, share, loud in SHEETS:
        wash = band(rng.normal(0, 1, (2, n)), bottom, top) * dying(n, seconds * share)
        out += loud * (0.3 * wash + ring(n, sheet_modes(bottom, top, seconds * share, rng), rng, 0.4)) * onset(n, rise * (1.6 - hard))
    return evened(edges(high(out, hz), 0.0005, min(1.0, seconds / 3)))
