import numpy as np

import made
import picture
from basics import chance, ramp, samples, times
from clock import EIGHTH, HUSH, says
from harmony import bent, chord, pitch

HARMONY = ((0, 'C'), (picture.JOINING[1], 'Em'), (picture.JOINING[2], 'Am'), (picture.JOINING[4], 'C'), (picture.JOINING[6], 'Dsus'))
VOICES = (
    dict(kind='marimba', cell=(0, 3, 1), pace=1.0, side=-0.55, level=-17, octave=0, joins=0),
    dict(kind='pluck', cell=(2, 4, 3, 5), pace=0.8, side=0.6, level=-19, octave=0, joins=0, late=0.62),
    dict(kind='piano', cell=(5, 2, 4, 1, 3), pace=1.2, side=0.1, level=-20, octave=0, joins=0, late=1.33),
    dict(kind='piano', cell=(0, 2, 1, 3, 0, 4, 2), pace=0.75, side=-0.8, level=-21, octave=-1, joins=1),
    dict(kind='marimba', cell=(4, 1, 3), pace=1.0417, side=0.8, level=-19, octave=0, joins=1, late=0.4),
    dict(kind='glass', cell=(0, 3, 5, 2, 4), pace=0.6667, side=-0.3, level=-24, octave=1, joins=1, late=0.7),
    dict(kind='glass', cell=(5, 5, 3), pace=0.5, side=-0.9, level=-23, octave=1, joins=2),
    dict(kind='marimba', cell=(0, 0, 2, 0, 1), pace=0.6, side=0.35, level=-19, octave=-1, joins=3),
    dict(kind='piano', cell=(0, 1, 0, 2, 1), pace=1.5, side=-0.15, level=-16, octave=-2, joins=4),
    dict(kind='pluck', cell=(0, 1, 2, 3, 4, 5), pace=0.45, side=0.9, level=-20, octave=1, joins=5),
    dict(kind='glass', cell=(5, 4, 3, 2, 1, 0, 3, 2, 1, 0, 0), pace=0.9, side=-0.6, level=-22, octave=1, joins=6),
)
CROWD = ((34.5, 0), (36.4, 1), (38.8, 14), (40.2, 60), (41.4, 160), (42.4, 330), (43.6, 520), (45.4, 520))
LOST = (43.75, 45.1)
LOW = pitch('D3') / 4
ROW = (3, 4, 5, 6, 7, 8, 9, 10, 12, 14, 16, 18, 20, 24, 28, 32)


def harmony_at(t):
    return chord([name for start, name in HARMONY if t >= start][-1])


def fading(t):
    return -46 * float(ramp(t, *LOST)) ** 1.5


def one_station(music, touch):
    music.play('glass', 'G5', says('onestation') + 0.05, -29, 0.0, 0.3, 'far')
    for k, note in enumerate(('G5', 'A5', 'B5', 'A5')):
        music.play('glass', pitch(note) * 2, picture.GUESTS[k] + 0.12, -34, -0.3 + 0.2 * k, 0.2, 'far')
        music.play('glass', note, says('onestation', 1) + 0.84 + 0.19 * k, -28, 0.25 * (k - 1.5), 0.3, 'far')
    music.bow('G3', says('onestation') - 0.4, ((0, 0), (1.5, 0.8), (3.0, 1), (4.4, 0)), -30, 0, 'cello', 4, 'far', shake=6)


def voice(music, k, look):
    rng = chance('voice', k)
    start = picture.JOINING[look['joins']] + look.get('late', 0.0)
    out_of_tune = rng.normal(0, 8)
    step = look['pace'] * EIGHTH
    for i in range(int((picture.swarm_clock(LOST[1]) - start) / step) + 1):
        at = picture.swarm_when(start + i * step)
        if at > LOST[1]:
            return
        hz = harmony_at(at)[look['cell'][i % len(look['cell'])]] * 2.0 ** look['octave']
        accent = 1.5 if i % len(look['cell']) == 0 else -1.0
        level = look['level'] + accent + fading(at) + 4 * float(1 - ramp(at, start, start + 1.0))
        music.play(look['kind'], bent(hz, out_of_tune), at, level, look['side'], 0.4, 'swarm', seconds=1.6)


def crowd(music, touch):
    rng = chance('crowd')
    spots, amounts = zip(*CROWD)
    t = spots[0]
    while t < LOST[1]:
        t += rng.exponential(1 / max(0.3, np.interp(t, spots, amounts)))
        at = picture.swarm_when(t)
        if at > LOST[1]:
            break
        far = rng.uniform(0, 1)
        hz = harmony_at(at)[rng.integers(0, 6)] * 2.0 ** rng.choice((0, 1, 1, 2, 2))
        kind = ('glass', 'pluck', 'marimba')[rng.choice(3, p=(0.6, 0.25, 0.15))]
        cents = round(float(rng.normal(0, 2))) * 7
        level = -34 - 9 * far + fading(at)
        music.play(kind, bent(hz, cents), at, level, rng.uniform(-1, 1), 0.4, 'far' if far > 0.45 else 'light', seconds=0.8)


def ground_swell(music, touch):
    for i, (start, name) in enumerate(HARMONY):
        start = max(start, says('faction'))
        end = HARMONY[i + 1][0] if i + 1 < len(HARMONY) else LOST[1] - 0.4
        long, loud = end - start, -27 + 3.2 * i
        shape = ((0, 0), (0.5, 0.8), (long, 1), (long + 0.7, 0))
        low_note = pitch({'C': 'C3', 'Em': 'E3', 'Am': 'A-2', 'Dsus': 'D3'}[name])
        music.bow(low_note, start, shape, loud, -0.2, 'cello', 5, shake=10)
        music.bow(low_note * 1.5, start, shape, loud - 3, 0.2, 'cello', 4, shake=10)
        for j, spot in enumerate((1, 3, 5)):
            music.bow(chord(name)[spot], start, shape, loud - 2 - j, 0.4 * (j - 1), 'violin', 6, shake=14)


def thread(music, touch):
    start = picture.JOINING[6] + 0.3
    long = HUSH - start
    music.bow('F#6', start, ((0, 0), (1.2, 0.35), (2.2, 0.75), (long - 1.5, 0.6), (long - 0.3, 1.0), (long + 0.05, 0.9)), -30, 0.12, 'violin', 1, 'far', shake=8, air=0.16)


def joining(music, touch):
    start = says('rule') - 0.1
    for i, k in enumerate(ROW):
        at = start + 0.87 * (HUSH - start) * (i / (len(ROW) - 1)) ** 0.6
        left = HUSH - at
        shape = ((0, 0), (left * 0.6, 0.3), (left, 1), (left + 0.05, 1))
        music.bow(LOW * k, at, shape, -21, 0.07 * i * (-1) ** i, 'cello' if k < 8 else 'violin', 4, shake=8)


def coming(music, touch):
    start = says('rule') - 0.25
    long = HUSH - start
    n = samples(long)
    press = np.expm1(3.4 * times(n) / long) / np.expm1(3.4)
    phase = 2 * np.pi * LOW * times(n)
    deep = (np.sin(phase) + 0.30 * np.sin(2 * phase) + 0.08 * np.sin(3 * phase)) * press
    music.desk.add('dry', np.stack([deep, deep]), start, -17)
    gap, at = 0.42, start + 0.25
    while at < HUSH - 0.03:
        along = (at - start) / long
        music.play('drum', LOW, at, -42 + 19 * along, hard=0.1, room='dry', loose=0, life=0.8)
        gap *= 0.87
        at += max(gap, 0.055)
    touch.sound(made.drawn_in(long * 0.8), HUSH - long * 0.8, -12, 0, 'dry')


def play(music, touch):
    one_station(music, touch)
    for k, look in enumerate(VOICES):
        voice(music, k, look)
    for scene in (crowd, ground_swell, thread, joining, coming):
        scene(music, touch)
