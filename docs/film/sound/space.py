from functools import lru_cache
from itertools import product

import numpy as np
from scipy.signal import oaconvolve

from basics import RATE, chance, gain, samples, smooth, times

OCTAVES = (62, 125, 250, 500, 1000, 2000, 4000, 8000, 16000)
SPEED = 343.0

HALL = dict(size=(23, 33, 13), ear=(10.6, 17.5, 3.4), front=8.0, wall=0.82, early=0.8, late=1.0, grow=0.03,
            lives=(3.3, 3.1, 2.9, 2.6, 2.35, 1.95, 1.35, 0.8, 0.45), tint=(-3, -1, 0, 0, 0, -1, -3, -7, -13))
ROOM = dict(size=(5.6, 4.3, 2.7), ear=(2.5, 1.6, 1.3), front=1.1, wall=0.55, early=1.0, late=0.55, grow=0.006,
            lives=(0.42, 0.40, 0.36, 0.33, 0.30, 0.27, 0.22, 0.17, 0.12), tint=(-9, -4, 0, 0, 0, -1, -3, -6, -12))
VOID = dict(size=None, early=0.0, late=1.0, grow=0.22,
            lives=(5.0, 5.2, 5.4, 5.0, 4.2, 2.8, 1.6, 0.8, 0.4), tint=(-4, -2, 0, -1, -4, -8, -14, -23, -34))
TUNNEL = dict(size=(140, 6.5, 5.2), ear=(60, 2.6, 1.7), front=24.0, wall=0.93, early=0.9, late=1.0, grow=0.05,
              lives=(6.5, 6.0, 5.2, 4.2, 3.0, 1.9, 1.0, 0.5, 0.25), tint=(2, 2, 1, 0, -3, -8, -15, -24, -34))
PLATE = dict(size=None, early=0.0, late=1.0, grow=0.004,
             lives=(1.2, 1.3, 1.6, 1.9, 2.1, 2.1, 1.8, 1.3, 0.8), tint=(-12, -8, -4, -1, 0, 0, -1, -3, -7))


def octave_weights(n):
    hz = np.maximum(np.fft.rfftfreq(n, 1 / RATE), 1.0)
    spot = np.clip(np.log2(hz / OCTAVES[0]), 0, len(OCTAVES) - 1)
    return [np.clip(1 - np.abs(spot - i), 0, 1) for i in range(len(OCTAVES))]


def closeness(n, gap=0.32):
    return np.sinc(2 * np.fft.rfftfreq(n, 1 / RATE) * gap / SPEED)


def late_tail(space, rng):
    n = samples(max(space['lives']) * 1.15)
    alike = closeness(n)
    middle, side = (np.fft.rfft(rng.normal(0, 1, n)) for _ in range(2))
    both = np.stack([middle * np.sqrt((1 + alike) / 2) + side * np.sqrt((1 - alike) / 2),
                     middle * np.sqrt((1 + alike) / 2) - side * np.sqrt((1 - alike) / 2)])
    out = np.zeros((2, n))
    for weight, life, tint in zip(octave_weights(n), space['lives'], space['tint']):
        out += np.fft.irfft(both * weight, n) * np.exp(-6.9078 * times(n) / life) * gain(tint)
    return out * smooth(times(n) / space['grow'])


def mirrors(space, side, reach=0.11):
    size, ear = np.array(space['size'], float), np.array(space['ear'], float)
    source = ear + (side * space['front'] * 0.55, 0, 0.2) + np.array([0, space['front'], 0]) * (np.arange(3) == 1)
    if size[0] > 100:
        source = ear + (space['front'], side * 1.2, 0.2)
    limits = [range(-int(reach * SPEED / s) - 1, int(reach * SPEED / s) + 2) for s in size]
    for cell in product(*limits):
        for flip in product((0, 1), repeat=3):
            shift = 2 * np.array(cell) * size + np.where(flip, -source, source) - ear
            bounces = sum(abs(2 * c - f) for c, f in zip(cell, flip))
            away = float(np.sqrt(np.sum(shift ** 2)))
            if 0 < bounces and away / SPEED < reach:
                yield shift, away, bounces


def early_echoes(space, side):
    n = samples(0.16)
    out = np.zeros((2, n + 512))
    straight = space['front']
    for shift, away, bounces in mirrors(space, side):
        turn = shift[0] / away if space['size'][0] < 100 else shift[1] / away
        at = samples((away - straight) / SPEED + 0.0006)
        loud = straight / away * space['wall'] ** bounces
        soft = min(0.75, 0.16 * bounces + 0.05)
        for ear, sign in ((0, -1), (1, 1)):
            late = samples(0.00033 * (1 - sign * turn))
            press = (1 - soft) * soft ** np.arange(24)
            out[ear, at + late:at + late + 24] += loud * press * (0.75 + 0.25 * sign * turn)
    return out


@lru_cache(None)
def echoes(name, side):
    space = globals()[name]
    rng = chance('space', name, 2 + side)
    tail = late_tail(space, rng)
    tail *= space['late'] / np.sqrt((tail ** 2).sum(1).mean())
    if space['early']:
        head = early_echoes(space, side)
        head *= space['early'] * 0.55 / np.sqrt((head ** 2).sum(1).mean())
        tail[:, :head.shape[1]] += head[:, :tail.shape[1]]
    return tail.astype(np.float32)


def inside(x, name):
    left, right = echoes(name, -1), echoes(name, 1)
    return np.stack([oaconvolve(x[0], left[ear]) + oaconvolve(x[1], right[ear]) for ear in (0, 1)]) * np.float32(np.sqrt(0.5))
