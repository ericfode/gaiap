import numpy as np
from scipy.signal import butter, lfilter, sosfilt

RATE = 48000


def samples(seconds):
    return int(round(seconds * RATE))


def times(n):
    return np.arange(n) / RATE


def gain(decibels):
    return 10.0 ** (np.asarray(decibels, dtype=float) / 20)


def decibels(amount):
    return 20 * np.log10(np.maximum(np.asarray(amount, dtype=float), 1e-9))


def low(x, hz, order=2):
    return sosfilt(butter(order, min(hz, RATE * 0.49), 'low', fs=RATE, output='sos'), x)


def high(x, hz, order=2):
    return sosfilt(butter(order, hz, 'high', fs=RATE, output='sos'), x)


def band(x, bottom, top, order=2):
    return low(high(x, bottom, order), top, order)


def bell_curve(x, hz, lift, width=1.0):
    push = gain(lift / 2)
    turn = 2 * np.pi * hz / RATE
    slope = np.sin(turn) / (2 * width)
    front = [1 + slope * push, -2 * np.cos(turn), 1 - slope * push]
    back = [1 + slope / push, -2 * np.cos(turn), 1 - slope / push]
    return lfilter(np.array(front) / back[0], np.array(back) / back[0], x)


def shelf(x, hz, lift, side='low'):
    part = low(x, hz, 1) if side == 'low' else high(x, hz, 1)
    return x + (gain(lift) - 1) * part


def smooth(w):
    w = np.clip(w, 0, 1)
    return w * w * (3 - 2 * w)


def ramp(t, start, end):
    return smooth((np.asarray(t, dtype=float) - start) / (end - start))


def path(points, t):
    at, value = zip(*points)
    spot = np.clip(np.searchsorted(at, t, side='right') - 1, 0, len(at) - 2)
    at, value = np.array(at, dtype=float), np.array(value, dtype=float)
    return value[spot] + (value[spot + 1] - value[spot]) * smooth((t - at[spot]) / (at[spot + 1] - at[spot]))


def edges(x, rise=0.002, fall=0.01):
    out = np.array(x, dtype=float)
    head, tail = min(samples(rise), out.shape[-1]), min(samples(fall), out.shape[-1])
    if head:
        out[..., :head] *= smooth(np.arange(head) / head)
    if tail:
        out[..., -tail:] *= smooth(np.arange(tail)[::-1] / tail)
    return out


def dropped(out, sound, at, side):
    start = samples(at)
    m = min(len(sound), out.shape[1] - start)
    out[0, start:start + m] += sound[:m] * np.sqrt(1 - side)
    out[1, start:start + m] += sound[:m] * np.sqrt(side)


def dying(n, t60):
    return np.exp(-6.9078 * times(n) / t60)


def wander(n, speed, rng):
    knots = rng.uniform(-1, 1, max(4, int(n / RATE * speed) + 4))
    spot = np.arange(n) * speed / RATE + rng.uniform(0, 1)
    left = spot.astype(int)
    return knots[left] + (knots[left + 1] - knots[left]) * smooth(spot - left)


def chance(*seed):
    return np.random.default_rng([abs(hash_number(part)) for part in seed])


def hash_number(part):
    if isinstance(part, str):
        return sum(ord(letter) * 31 ** (i % 5) for i, letter in enumerate(part))
    return int(round(part * 1000)) if isinstance(part, float) else int(part)
