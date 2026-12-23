from functools import lru_cache

import numpy as np
from scipy.signal import oaconvolve

from basics import chance, gain, samples, times

APART = 2500
SHAPES = {
    'piano': dict(wood=(2643,), modes=420, bottom=55, top=7000, sharp=8, straight=1.0, loud=1.2,
                  tint=((50, -10), (90, -5), (200, -4), (500, -2), (1200, -3), (3000, -8), (7000, -20))),
    'violin': dict(wood=(4041, 845, 4372, 1671, 2570), modes=260, bottom=250, top=9000, sharp=26, straight=0.25, loud=1.0,
                   tint=((240, -8), (280, 1), (460, -1), (560, -1), (800, 2), (1300, 6), (2400, 15), (3200, 15), (5000, 8), (9000, -8))),
    'cello': dict(wood=(2698, 4931, 1530, 5540, 3859), modes=260, bottom=85, top=6000, sharp=22, straight=0.25, loud=1.0,
                  tint=((80, -8), (100, 2), (190, 3), (260, 1), (450, -3), (800, -3), (1300, 2), (2200, 0), (4000, -9), (6000, -20))),
    'harp': dict(wood=(5538,), modes=200, bottom=90, top=5000, sharp=12, straight=1.0, loud=0.7,
                 tint=((85, -6), (150, 0), (400, 0), (1200, -6), (5000, -20))),
}


def tinted(shape, hz):
    at, lift = zip(*shape['tint'])
    return np.interp(np.log(hz), np.log(at), lift)


@lru_cache(None)
def body(name, desk=0):
    shape = SHAPES[name]
    rng = chance('body', name, shape['wood'][desk])
    count = shape['modes']
    hz = np.exp(np.sort(rng.uniform(np.log(shape['bottom']), np.log(shape['top']), count)))
    loud = gain(tinted(shape, hz) + rng.normal(0, 3, count)) * np.sqrt(hz / hz[0])
    push = loud * rng.uniform(0.6, 1.4, (2, count))
    turn = rng.uniform(0, 2 * np.pi, count)
    drift = rng.uniform(-np.pi, np.pi, count) * np.minimum(1, hz / APART)
    life = 2.2 * shape['sharp'] / hz
    t = times(samples(min(0.7, float(life.max()) * 1.3)))
    out = np.zeros((2, len(t)))
    for i, f in enumerate(hz):
        fading = np.exp(-6.9078 * t / life[i])
        for ear in (0, 1):
            out[ear] += push[ear, i] * fading * np.sin(2 * np.pi * f * t + turn[i] + ear * drift[i])
    out *= shape['loud'] / np.sqrt((out ** 2).sum(1).mean())
    out[:, 0] += shape['straight']
    return out


def through(x, name, desk=0):
    x = np.atleast_2d(x)
    ir = body(name, desk)
    return oaconvolve(np.broadcast_to(x, (2, x.shape[1])), ir, axes=1)[:, :x.shape[1]]
