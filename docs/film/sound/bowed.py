from functools import lru_cache

import numpy as np

from basics import RATE, band, chance, dying, edges, high, low, path, ramp, samples, times, wander
from bodies import through
from loudness import evened

TABLE = 4096
LEADER, DESKS = 4.0, 5


def one_turn(hz):
    turn = np.arange(TABLE + 2) * 2 * np.pi / TABLE
    k = np.arange(1, max(1, int(13600 / hz)) + 1)[:, None]
    return np.sum(np.sin(k * turn) / k, axis=0)


def read(table, phase):
    spot = (phase % 1.0) * TABLE
    left = spot.astype(int)
    return table[left] + (table[left + 1] - table[left]) * (spot - left)


def player_phase(hz, n, rng, spread, shake, late):
    t = times(n)
    cents = rng.normal(0, spread) + min(1, 0.1 + shake / 5) * (3.5 * wander(n, 2.2, rng) + 1.2 * wander(n, 9, rng))
    speed = rng.uniform(4.9, 6.1)
    sway = np.sin(2 * np.pi * (speed * t + 0.25 * wander(n, 1.1, rng)) + rng.uniform(0, 6.28))
    cents = cents + shake * rng.uniform(0.6, 1.25) * sway * ramp(t, late * 0.4, late + 0.35)
    return np.cumsum(hz * 2 ** (cents / 1200)) / RATE + rng.uniform(0, 1)


def lean(x, side):
    return np.stack([x * np.cos((side + 1) * np.pi / 4), x * np.sin((side + 1) * np.pi / 4)])


def bow(hz, n, table, air, leads, shake, spread, late, rng):
    phase = player_phase(hz, n, rng, 0.0 if leads else spread, shake, late)
    slip = 0.3 + 0.7 * (phase % 1.0 < 0.25)
    rub = high(rng.normal(0, 1, n), 900, 1) * slip
    grip = 1 + 0.16 * wander(n, 4.5, rng) + 0.07 * wander(n, 21, rng)
    bite = 1 + 2.5 * dying(n, 0.16)
    start = 0.0 if leads else rng.uniform(0, 0.07)
    return (read(table, phase) + air * bite * rub) * grip * ramp(times(n), start, start + 0.05)


@lru_cache(None)
def bowed(hz, seconds, players=8, kind='violin', air=0.09, shake=15.0, spread=5.0, late=0.15, take=0):
    rng = chance('bowed', hz, seconds, players, kind, take)
    n = samples(seconds)
    table = one_turn(hz)
    desks = np.zeros((min(DESKS, players), 2, n))
    for i in range(players):
        tone = bow(hz, n, table, air, i == 0, shake, spread, late, rng)
        desks[i % DESKS] += lean(tone, rng.uniform(-0.8, 0.8)) if i else LEADER * lean(tone, 0.0)
    out = sum(through(desk, kind, i) for i, desk in enumerate(desks))
    return evened(high(out, hz * 0.6), span=seconds)


@lru_cache(None)
def blown(hz, seconds, air=0.5, shake=6.0, take=0):
    rng = chance('blown', hz, seconds, air, take)
    n = samples(seconds)
    phase = player_phase(hz, n, rng, 0.0, shake, 0.4)
    press = 1 + 0.12 * wander(n, 5, rng) + 0.05 * wander(n, 17, rng)
    tone = np.sin(2 * np.pi * phase) + 0.11 * np.sin(4 * np.pi * phase + 1) + 0.05 * np.sin(6 * np.pi * phase + 2)
    noise = rng.normal(0, 1, (2, n))
    narrow = band(noise, hz * 0.94, hz * 1.06, 1) * 1.6 + band(noise, hz * 1.95, hz * 2.05, 1) * 0.6
    wide = band(noise, 900, 6500, 1) * 0.10
    return evened(0.7 * tone * press + air * (narrow + wide) * press, span=seconds)


def drawn(sound, points):
    n = sound.shape[1]
    press = path(points, times(n))
    peak = max(1e-9, max(value for _, value in points))
    dark = low(sound, 1400, 1)
    return edges(press * (dark + (sound - dark) * (0.35 + 0.65 * press / peak)), 0.004, 0.02)
