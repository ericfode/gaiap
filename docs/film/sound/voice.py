import numpy as np
from scipy.signal import resample_poly

from basics import RATE, band, bell_curve, edges, gain, high, low, samples, shelf, times
from clock import CUES, LENGTH, spoken
from files import opened
from loudness import lufs, weighted
from space import inside

FRAME = RATE // 1000
LEVEL = -17.0


def taken(path):
    sound, rate = opened(path)
    return edges(resample_poly(sound[0], RATE // rate, 1), 0.004, 0.01)


def quietest(sound, start, end):
    first, last = int(start * 1000), int(end * 1000)
    return (first + int(np.argmin(level_of(sound, 20)[first:last]))) * FRAME


def pieces(name, sound):
    cue, now = CUES[name], spoken(name)
    rests = [quietest(sound, one['end'] - cue['start'], other['start'] - cue['start']) for one, other in zip(cue['phrases'], cue['phrases'][1:])]
    for first, last, written, heard in zip([0, *rests], [*rests, len(sound)], cue['phrases'], now):
        yield samples(cue['start'] + heard['start'] - written['start']) + first, sound[first:last]


def placed(folder):
    out = np.zeros(samples(LENGTH))
    for name in CUES:
        for start, piece in pieces(name, taken(folder / f'{name}.wav')):
            out[start:start + len(piece)] += piece
    return out


def phrases():
    return [(phrase['start'], phrase['end']) for name in CUES for phrase in spoken(name)]


def leveled(x, share=0.8):
    heard = weighted(x) ** 2
    lift = [share * (LEVEL - lufs(2 * heard[samples(start):samples(end)].mean())) for start, end in phrases()]
    spots = np.concatenate([[start - 0.06, end + 0.03] for start, end in phrases()])
    return x * gain(np.interp(times(len(x)), spots, np.repeat(lift, 2)))


def moves(wanted, fall, rise):
    down, up = 1 - np.exp(-1 / fall), 1 - np.exp(-1 / rise)
    out, now = np.empty(len(wanted)), 0.0
    for i, goal in enumerate(wanted):
        now += (goal - now) * (down if goal < now else up)
        out[i] = now
    return out


def level_of(x, reach):
    count = len(x) // FRAME
    power = (x[:count * FRAME] ** 2).reshape(count, FRAME).mean(1)
    keep = np.ones(reach) / reach
    return 10 * np.log10(np.convolve(power, keep, 'same') + 1e-12)


def spread(steps, n):
    return np.interp(np.arange(n), np.arange(len(steps)) * FRAME + FRAME / 2, steps)


def pressed(x, threshold=-26.0, ratio=2.5, knee=8.0):
    over = level_of(x, 10) - threshold
    bent = np.where(over < -knee / 2, 0, np.where(over > knee / 2, over, (over + knee / 2) ** 2 / (2 * knee)))
    return x * gain(spread(moves(-bent * (1 - 1 / ratio), 8, 120), len(x)))


def softened(x, bottom=4800, top=11500, threshold=-15.0):
    hiss = band(x, bottom, top, 2)
    over = level_of(hiss, 6) - level_of(low(x, 4000, 2), 120) - threshold
    push = moves(-np.clip(over, 0, 12) * 0.75, 2, 40)
    return x + hiss * (gain(spread(push, len(x))) - 1)


def toned(x):
    x = high(high(x, 72), 72)
    x = bell_curve(x, 150, 1.0, 0.9)
    x = bell_curve(x, 330, -1.5, 1.0)
    x = bell_curve(x, 4300, -2.0, 1.2)
    x = bell_curve(x, 10000, -5.0, 0.9)
    return shelf(x, 7500, -7.0, 'high')


def narrated(folder):
    dry = softened(pressed(toned(leveled(placed(folder)))))
    both = np.stack([dry, dry])
    return both + inside(both.astype(np.float32), 'ROOM')[:, :len(dry)] * gain(-20)
