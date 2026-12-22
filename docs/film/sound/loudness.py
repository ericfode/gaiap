import numpy as np
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import lfilter, resample_poly

from basics import RATE, decibels, gain, samples

STAGES = (((1.53512485958697, -2.69169618940638, 1.19839281085285), (1.0, -1.69065929318241, 0.73248077421585)),
          ((1.0, -2.0, 1.0), (1.0, -1.99004745483398, 0.99007225036621)))


def weighted(x):
    for front, back in STAGES:
        x = lfilter(front, back, x)
    return x


def blocks(x, window, hop):
    power = np.cumsum(np.concatenate([[0.0], np.sum(weighted(x) ** 2, axis=0)]))
    size, step = samples(window), samples(hop)
    starts = np.arange(0, x.shape[1] - size + 1, step)
    return starts / RATE, (power[starts + size] - power[starts]) / size


def lufs(power):
    return -0.691 + 10 * np.log10(np.maximum(power, 1e-12))


def integrated(x):
    power = blocks(x, 0.4, 0.1)[1]
    kept = power[lufs(power) > -70]
    if not len(kept):
        return -120.0
    kept = kept[lufs(kept) > lufs(kept.mean()) - 10]
    return float(lufs(kept.mean()))


def curve(x, window=0.4, hop=0.1):
    at, power = blocks(x, window, hop)
    return at + window / 2, lufs(power)


def true_peak(x):
    return float(max(np.abs(resample_poly(ear, 4, 1)).max() for ear in x))


def limited(x, ceiling=-1.3, reach=0.004):
    top = gain(ceiling)
    peaks = np.max([np.abs(resample_poly(ear, 4, 1)).reshape(-1, 4).max(1) for ear in x], axis=0)
    size = samples(reach) | 1
    need = np.minimum(1, top / np.maximum(maximum_filter1d(peaks, 2 * size + 1), 1e-9))
    for _ in range(2):
        need = uniform_filter1d(need, size)
    return x * need, decibels(need)


def brought(sound, target=-18.0):
    room = max(0, samples(0.4) - sound.shape[1])
    return sound * gain(target - lufs(blocks(np.pad(sound, ((0, 0), (0, room))), 0.4, 0.02)[1].max()))


def evened(sound, target=-18.0, span=0.4):
    head = sound[:, :samples(span)]
    loud = lufs(np.sum(np.mean(weighted(head) ** 2, axis=1)))
    return sound * gain(target - loud)
