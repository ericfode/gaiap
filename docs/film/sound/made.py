from functools import lru_cache

import numpy as np

from basics import RATE, band, chance, dying, edges, high, low, path, samples, smooth, times, wander
from bodies import through
from bowed import lean, one_turn, read
from loudness import brought
from struck import bell, knock, onset, ring, wood


@lru_cache(None)
def door_chime(first, second):
    n = samples(5.0)
    out = np.zeros((2, n))
    for at, hz in ((0.0, first), (0.62, second)):
        sound = bell(hz, 4.0, 0.5, 3)
        start = samples(at)
        out[:, start:start + sound.shape[1]] += sound[:, :n - start]
    return brought(out)


@lru_cache(None)
def stamp(take=0):
    rng = chance('stamp', take)
    n = samples(0.7)
    t = times(n)
    fall = np.sin(2 * np.pi * np.cumsum(62 + 90 * np.exp(-t / 0.018)) / RATE) * dying(n, 0.22)
    block = wood(118.0, 0.6, 0.2, take)
    out = 1.3 * fall + low(rng.normal(0, 1, (2, n)), 420, 2) * dying(n, 0.075) * 3.0
    out[:, :block.shape[1]] += 0.8 * low(block, 700, 2)
    return brought(edges(out * onset(n, 0.0014), 0.0005, 0.1))


@lru_cache(None)
def points(take=0):
    rng = chance('points', take)
    n = samples(0.9)
    out = np.zeros((2, n))
    for at, loud, bottom in ((0.0, 0.5, 500), (0.085, 1.0, 330), (0.21, 0.35, 700)):
        hit = knock(samples(0.3), bottom, 5200, 34, 0.09, rng) * onset(samples(0.3), 0.0007) * loud
        start = samples(at)
        out[:, start:start + hit.shape[1]] += hit
    return brought(edges(out, 0.0004, 0.1))


def grains(seconds, density, bottom, top, life, rng):
    return specks(seconds, rng.uniform(0, seconds, int(seconds * density)), bottom, top, life, rng)


def specks(seconds, moments, bottom, top, life, rng):
    n = samples(seconds)
    out = np.zeros((2, n + samples(0.2)))
    for at in moments:
        m = samples(life * rng.uniform(0.5, 1.6))
        hz = np.exp(rng.uniform(np.log(bottom), np.log(top)))
        speck = np.sin(2 * np.pi * hz * times(m) + rng.uniform(0, 6)) * dying(m, life) * smooth(np.arange(m) / 12) * rng.uniform(0.2, 1)
        start, side = samples(at), rng.uniform(0.15, 0.85)
        out[0, start:start + m] += speck * np.sqrt(1 - side)
        out[1, start:start + m] += speck * np.sqrt(side)
    return out[:, :n]


@lru_cache(None)
def sand(seconds, take=0):
    rng = chance('sand', seconds, take)
    n = samples(seconds)
    pour = band(rng.normal(0, 1, (2, n)), 2300, 9500, 1) * (0.55 + 0.45 * wander(n, 28, rng)) * 0.5
    dry = grains(seconds, 900, 2600, 8800, 0.006, rng) * 1.4
    return brought((pour + dry) * path(((0, 0), (seconds * 0.12, 1), (seconds * 0.55, 0.7), (seconds, 0)), times(n)) ** 1.4)


@lru_cache(None)
def paper(take=0):
    rng = chance('paper', take)
    n = samples(0.55)
    t = times(n)
    rush = np.exp(-((t - 0.10) / 0.055) ** 2) + 0.7 * np.exp(-((t - 0.27) / 0.05) ** 2)
    crease = grains(n / RATE, 420, 1500, 7800, 0.004, rng)[:, :n]
    return brought(edges((band(rng.normal(0, 1, (2, n)), 900, 7000, 1) * 0.35 + crease) * rush, 0.002, 0.08))


@lru_cache(None)
def window(hz, take=0):
    rng = chance('window', hz, take)
    n = samples(0.8)
    tick = knock(n, 1800, 7000, 14, 0.02, rng) * 0.5
    return brought(edges(tick + ring(n, ((hz, 0.5, 0.5), (hz * 2.76, 0.12, 0.2)), rng, 0.2) * onset(n, 0.004), 0.0005, 0.2))


def slide(start, goal, along, rng):
    n = len(along)
    leave, land = rng.uniform(0, 0.2), rng.uniform(0.86, 1.0)
    way = smooth((along - leave) / (land - leave))
    cents = rng.normal(0, 7) + 5 * wander(n, 3, rng)
    return start * (goal / start) ** way * 2 ** (cents / 1200)


def sinking(starts, goals, seconds, players=4):
    rng = chance('sinking', seconds)
    n = samples(seconds)
    along = times(n) / seconds
    out = np.zeros((2, n))
    for start, goal in zip(starts, goals):
        for _ in range(players):
            tone = read(one_turn(start), np.cumsum(slide(start, goal, along, rng)) / RATE + rng.uniform(0, 1))
            out += lean(tone * (1 + 0.2 * wander(n, 6, rng)), rng.uniform(-0.9, 0.9) * (1 - 0.7 * along))
    dark = sweeping(through(out, 'cello'), 260 + 5200 * (1 - smooth(along / 0.75)))
    return brought(edges(dark * path(((0, 0), (0.18, 0.7), (0.6, 1), (1, 0.55)), along), 0.01, 0.06))


def sweeping(x, hz, width=2):
    n = x.shape[1]
    size, hop = 2048, 512
    shade = np.hanning(size)
    bins = np.fft.rfftfreq(size, 1 / RATE)
    out = np.zeros((2, n + size))
    weight = np.zeros(n + size)
    for start in range(0, n, hop):
        piece = np.zeros((2, size))
        part = x[:, start:start + size]
        piece[:, :part.shape[1]] = part
        mask = 1 / (1 + (bins / hz[min(start, n - 1)]) ** (2 * width))
        out[:, start:start + size] += np.fft.irfft(np.fft.rfft(piece * shade) * mask, size) * shade
        weight[start:start + size] += shade ** 2
    return out[:, :n] / np.maximum(weight[:n], 0.3)


@lru_cache(None)
def opening(seconds):
    rng = chance('opening', seconds)
    n = samples(seconds)
    t = times(n)
    air = sweeping(rng.normal(0, 1, (2, n)), 180 + 1500 * np.exp(-t / (seconds * 0.35)))
    return brought(high(air, 60) * path(((0, 0), (seconds * 0.3, 1), (seconds, 0)), t) * (0.8 + 0.2 * wander(n, 2, rng)))


@lru_cache(None)
def giving_way(seconds, top=61.0, bottom=17.0):
    n = samples(seconds)
    t = times(n) / seconds
    phase = 2 * np.pi * np.cumsum(bottom + (top - bottom) * (1 - smooth(t)) ** 1.3) / RATE
    tone = np.sin(phase) + 0.25 * np.sin(2 * phase + 0.4)
    return brought(np.stack([tone, tone]) * (1 - t) ** 1.2 * smooth(t * 30))


@lru_cache(None)
def drawn_in(seconds):
    rng = chance('drawn in', seconds)
    n = samples(seconds)
    along = times(n) / seconds
    air = sweeping(rng.normal(0, 1, (2, n)), 90 + 900 * along ** 3)
    return brought(high(air, 40) * along ** 3.2)


@lru_cache(None)
def falling_in(seconds):
    rng = chance('falling in', seconds)
    n = samples(seconds)
    dry = grains(seconds, 1500, 2400, 9800, 0.009, rng)
    return brought(dry * path(((0, 0.4), (0.12, 1), (seconds, 0)), times(n)))


@lru_cache(None)
def shaken(take=0):
    rng = chance('shaken', take)
    return brought(edges(specks(0.12, 0.075 * rng.beta(2.2, 3.0, 90), 3800, 9500, 0.006, rng), 0.002, 0.02))


@lru_cache(None)
def trying(hz, seconds):
    n = samples(seconds)
    along = times(n) / seconds
    tone = sum(a * np.sin(2 * np.pi * hz * r * times(n)) for r, a in ((1, 1), (2.76, 0.3), (0.5, 0.4)))
    return brought(edges(np.stack([tone, tone]) * along ** 2.6, 0.01, 0.003))


def climbing(hz, seed):
    rng = chance('climbing', seed + 2)
    n = len(hz)
    out = np.zeros((2, n))
    for _ in range(5):
        phase = np.cumsum(hz * 2 ** ((rng.normal(0, 4) + 3 * wander(n, 2, rng)) / 1200)) / RATE + rng.uniform(0, 1)
        tone = sum(np.sin(2 * np.pi * k * phase) / k ** 1.6 for k in range(1, 7)) * (1 + 0.15 * wander(n, 6, rng))
        side = rng.uniform(0.2, 0.8)
        out += np.stack([tone * np.sqrt(1 - side), tone * np.sqrt(side)])
    return brought(edges(out, 0.25, 0.12))


@lru_cache(None)
def burn(take=0):
    rng = chance('burn', take)
    n = samples(0.32)
    roar = band(rng.normal(0, 1, (2, n)), 90, 700, 1) + 0.25 * band(rng.normal(0, 1, (2, n)), 1500, 5000, 1)
    return brought(edges(roar * dying(n, 0.26), 0.012, 0.08))


@lru_cache(None)
def laid_down(take=0):
    rng = chance('laid down', take)
    n = samples(0.3)
    slap = low(rng.normal(0, 1, (2, n)), 500, 1) * dying(n, 0.09) * 2 + band(rng.normal(0, 1, (2, n)), 1500, 6000, 1) * dying(n, 0.04) * 0.5
    return brought(edges(slap * onset(n, 0.003), 0.001, 0.05))


@lru_cache(None)
def passing(seconds):
    rng = chance('passing', seconds)
    n = samples(seconds)
    along = times(n) / seconds
    shut = 9000 * np.exp(-6.0 * smooth((along - 0.35) / 0.5)) + 90
    rush = np.exp(-((along - 0.52) / 0.2) ** 2)
    air = sweeping(rng.normal(0, 1, (2, n)), shut)
    gap = samples(0.0016)
    air[:, gap:] += 0.6 * air[:, :-gap]
    return brought(high(air, 45) * rush)
