import numpy as np
from scipy.ndimage import minimum_filter1d, uniform_filter1d

from basics import RATE, chance, gain, path, samples, smooth, times
from clock import HUSH, LENGTH, SNAP, STRUCK, said, spoken
from loudness import integrated, limited
from voice import phrases, spread

STEP = RATE // 1000
MARGIN, ROLLING = 13.8, 25.5
DEEPEST = -24.0
CENTRE, SIDES = 1.3, 0.75
SPOKEN, HIGHEST = -16.5, -4.0
WHOLE = (0.9, 0.9)


def closing(start, end):
    return 1 - smooth((times(samples(LENGTH)) - start) / (end - start))


CLOSED = {'station': (said('short') - 1.2, said('short') + 0.1), 'swarm': (HUSH - 0.012, HUSH), 'whole': (129.4, 131.2)}


def closed(x, scene):
    return x * closing(*CLOSED[scene]) if scene in CLOSED else x


def split(x):
    n = x.shape[1]
    hz = np.maximum(np.fft.rfftfreq(n, 1 / RATE), 1.0)
    whole = np.fft.rfft(x)
    under = 1 - smooth(np.log2(hz / 212) + 0.5)
    over = smooth(np.log2(hz / 5600) + 0.5)
    low, high = np.fft.irfft(whole * under, n), np.fft.irfft(whole * over, n)
    return low, x - low - high, high


def framed(x, reach):
    count = len(x) // STEP
    return uniform_filter1d((x[:count * STEP] ** 2).reshape(count, STEP).mean(1), reach)


def halves(x):
    return (x[0] + x[1]) * np.sqrt(0.5), (x[0] - x[1]) * np.sqrt(0.5)


def needed(centre, sides, allowed):
    low, high = np.full(len(allowed), DEEPEST), np.zeros(len(allowed))
    for _ in range(24):
        guess = (low + high) / 2
        heard = centre * gain(CENTRE * guess) ** 2 + sides * gain(SIDES * guess) ** 2
        low, high = np.where(heard > allowed, low, guess), np.where(heard > allowed, guess, high)
    return high


def wanted_dip(voice, bed, margin):
    spoken = sum(framed(half, 1) for half in halves(split(voice)[1]))
    centre, sides = (framed(half, 250) for half in halves(split(bed)[1]))
    dip = np.zeros(len(spoken))
    for start, end in phrases():
        first, last = int(start * 1000), int(end * 1000)
        here = slice(first - 60, last + 30)
        allowed = np.full(last - first + 90, spoken[first:last].mean() * gain(-margin) ** 2)
        dip[here] = np.minimum(dip[here], minimum_filter1d(needed(centre[here], sides[here], allowed), 700, mode='nearest'))
    return dip


def bridged(dip, longest=0.75):
    out = np.copy(dip)
    spoken = phrases()
    for (_, end), (start, _) in zip(spoken, spoken[1:]):
        if start - end < longest:
            first, last = int(end * 1000), int(start * 1000)
            out[first:last] = np.linspace(out[first - 1], out[last + 1], last - first)
    return out


def eased(dip):
    shade = np.hanning(260)
    return np.convolve(minimum_filter1d(bridged(dip), 260), shade / shade.sum(), 'same')


def struck_free(dip, until, falling):
    t = np.arange(len(dip)) / 1000
    free = smooth((t - said('rule', 0)) / 0.14) * (1 - smooth((t - until) / falling))
    return dip * (1 - free)


def ducked(x, dip, under=0.15, over=0.5):
    n, word = x.shape[1], spoken('rule')[1]['start']
    inner, outer = spread(struck_free(dip, word - 0.055, 0.06), n), spread(struck_free(dip, SNAP + 0.3, 0.7), n)
    low, middle, high = split(x)
    centre, sides = halves(middle)
    centre, sides = centre * gain(CENTRE * inner), sides * gain(SIDES * inner)
    return low * gain(under * outer) + high * gain(over * outer) + np.stack([centre + sides, centre - sides]) * np.sqrt(0.5)


def room_tone():
    n = samples(LENGTH)
    rng = chance('air')
    hz = np.maximum(np.fft.rfftfreq(n, 1 / RATE), 20.0)
    shade = (hz / 100) ** -0.9 / (1 + (hz / 5000) ** 2)
    air = np.fft.irfft(np.fft.rfft(rng.normal(0, 1, (2, n))) * shade, n)
    air *= gain(-66) / np.sqrt(np.mean(air ** 2))
    return air * path(((0, 0), (1.2, 1), (HUSH - 0.05, 1), (HUSH, 0), (STRUCK, 0), (STRUCK + 0.3, 1), (130.0, 1), (131.1, 0), (LENGTH, 0)), times(n))


def blended(voice, music, effects, wheels):
    voice, effects = held(voice * gain(SPOKEN - integrated(voice)), HIGHEST), effects + room_tone()
    dip = eased(wanted_dip(voice, music + effects + wheels, MARGIN))
    rolling = np.minimum(dip, eased(wanted_dip(voice, wheels, ROLLING)))
    return balanced([voice, held(ducked(music, dip)), ducked(effects, dip) + ducked(wheels, rolling, *WHOLE)])


def held(stem, ceiling=-1.9):
    return limited(stem, ceiling)[0]


def balanced(stems, target=-16.0):
    lift = 0.0
    for _ in range(4):
        mix = limited(sum(stems) * gain(lift))[0]
        lift += target - integrated(mix)
    return [stem * gain(lift) for stem in stems]
