import numpy as np

import made
import picture
import train
from basics import chance, ramp, samples, times
from clock import BAR, EIGHTH, SNAP, STRUCK, bar, bar_at, says
from harmony import chord, ground, overtone, pitch, pitches

BARS = ('G', 'C', 'C', 'D', 'D/F#', 'Em', 'Dsus', 'D')
LEAVE = (0, None, 3, 5, None, 2, 4, None, 1, 5, None, 3)
CHUFF = (0, -7, -3, -7)
STAMPED = (picture.REFUSED - 0.12, picture.REFUSED + 0.24)
NAMELESS = pitch('F6')


def name_at(t):
    return BARS[min(bar_at(t), len(BARS) - 1)]


def silenced(t):
    return STAMPED[0] < t < STAMPED[1]


def strike(music, touch):
    for note, level in (('G1', -4), ('G2', -5), ('D3', -5), ('G3', -4), ('B3', -5), ('D4', -9), ('G4', -12), ('B4', -13), ('D5', -13), ('G5', -13)):
        music.play('piano', note, STRUCK, level, 0.0, 0.8, 'hall', 0.001, seconds=7.0)
    for note in ('G2', 'D3', 'G3', 'B3', 'G4', 'D5', 'G5'):
        music.play('marimba', note, STRUCK, -11, 0.2, 0.8, 'hall', 0.002)
        music.play('pluck', pitch(note) * 2, STRUCK, -11, -0.2, 0.8, 'hall', 0.004)
    music.play('drum', 49.0, STRUCK, -1, hard=0.7, room='deep', loose=0, seconds=4.0, life=1.5, dive=1.1)
    music.play('drum', 73.5, STRUCK, -7, hard=0.9, room='hall', loose=0, seconds=3.0, life=1.4)
    music.play('cymbal', 260.0, STRUCK, -1, room='hall', loose=0)
    rng = chance('strike')
    for k in range(8, 81):
        for side in (-1, 1):
            music.play('glass', overtone(k * 2), STRUCK + rng.uniform(0, 0.012), -15 - 13 * np.log10(k / 4), side * rng.uniform(0.15, 1), 0.6, 'light', 0, seconds=2.0)
    for k in range(260):
        hz = overtone(int(rng.integers(50, 150)) * 2)
        music.play('glass', hz, STRUCK + 0.25 * rng.uniform(0, 1) ** 2, -28, rng.choice((-1, 1)) * rng.uniform(0.5, 1), 0.8, 'light', 0, seconds=0.5)


def bloom(music, touch):
    warm = ((0, 0), (0.05, 1.8), (0.7, 1.2), (1.65, 0.6), (2.9, 0.6), (4.0, 0.6), (5.4, 0))
    bright = ((0, 0), (0.05, 0.7), (0.6, 0.4), (2.6, 0.32), (3.3, 0.4), (4.3, 0.4), (5.4, 0))
    for k, level in ((1, -19), (2, -20), (3, -19), (4, -18), (5, -18), (6, -18), (8, -16), (10, -17), (12, -17), (16, -18), (20, -20), (24, -21)):
        kind, shape = ('cello', warm) if k < 4 else ('violin', bright)
        music.bow(overtone(k * 2), STRUCK, shape, level, 0.8 * ((k * 0.618) % 1 - 0.5), kind, 8)


def settle(music, touch):
    rng = chance('settle')
    for _ in range(150):
        late = 1.7 * rng.uniform(0, 1) ** 2.2
        music.play('glass', overtone(int(rng.choice((24, 32, 36, 40, 48, 64, 72, 80)))), SNAP + 0.04 + late, -31 - 4 * late, rng.uniform(-1, 1), 0.4, 'light', 0, seconds=0.7)
    touch.sound(made.falling_in(0.95), SNAP + 0.02, -15, 0, 'touch')


def canon(music, touch, first, last, level=0.0):
    steps = int(round((last - first) / EIGHTH))
    for step in range(steps):
        spot = LEAVE[step % len(LEAVE)]
        at = first + step * EIGHTH
        if spot is None or silenced(at) or silenced(at + 2 * EIGHTH):
            continue
        hz = chord(name_at(at))[spot]
        strong = 2.0 if step % 8 in (0, 3, 6) else 0.0
        music.play('marimba', hz, at, -15 + strong + level, -0.62, 0.8, 'clear', seconds=1.4)
        music.play('piano', hz, at, -19 + strong + level, -0.5, 0.6, 'clear', seconds=2.0)
        music.play('marimba', hz, at + 2 * EIGHTH, -17 + strong + level, 0.62, 0.8, 'clear', seconds=1.4)
        music.play('pluck', hz * 2, at + 2 * EIGHTH, -19 + strong + level, 0.7, 0.8, 'clear', seconds=1.4)


def pulse(music, touch, first, last, level=0.0):
    for step in range(int(round((last - first) / EIGHTH))):
        at = first + step * EIGHTH
        if silenced(at):
            continue
        breath = -7 * np.cos(np.pi * step / 8) ** 2
        side = -0.25 if (step // 8) % 2 else 0.25
        for hz in (chord(name_at(at), -1)[k] for k in (0, 2, 3)):
            music.play('piano', hz, at, -24 + breath + level, side, 0.3, 'clear', seconds=1.2)


def floor(music, touch, first, last, level=0.0):
    for n in range(bar_at(first + 0.01), bar_at(last - 0.01) + 1):
        name = BARS[min(n, len(BARS) - 1)]
        for eighth in (0, 3, 6):
            at = bar(n, eighth)
            if silenced(at) or (n == 0 and eighth == 0):
                continue
            music.play('piano', ground(name), at, -9 + level - (eighth > 0) * 2, 0, 0.4, 'deep', seconds=2.0)
            music.play('marimba', ground(name, 2), at, -15 + level, 0, 0.5, 'clear', seconds=1.4)
        music.bow(ground(name, 2), bar(n), ((0, 0), (0.12, 1), (BAR * 0.8, 0.8), (BAR + 0.15, 0)), -14 + level, 0, 'cello', 6, shake=8)


def lights(music, touch, first, last, level=0.0):
    for step in range(int(round((last - first) / EIGHTH * 2))):
        at = first + step * EIGHTH / 2
        if silenced(at):
            continue
        side = np.sin(2 * np.pi * (at - first) / (BAR * 1.5))
        touch.sound(made.shaken(step % 7), at, -30 + level + CHUFF[step % 4], -side * 0.6, 'touch')
        if step % 8 in (0, 3, 6):
            spot = (0, 4, 2, 5, 1, 3, 4, 2)[(step + step // 8) % 8]
            kind, lift = ('glass', 2) if step % 16 == 6 else ('pluck', 1)
            music.play(kind, chord(name_at(at), lift)[spot], at, -28 + level + 2 * np.sin(step * 0.9), side, 0.4, 'light', 0.004, seconds=0.9)


def wheels(music, touch):
    first, last = bar(0, 4), picture.POUR_IN[1]
    t = times(samples(last - first)) + first
    speed = ramp(t, first, first + 0.3) * (1 - ramp(t, last - 3, last)) * (1 - np.exp(-((t - picture.REFUSED - 0.05) / 0.22) ** 6))
    touch.sound(train.riding(train.bogies(first, last), speed, 2), first, -13, -0.15, 'rail')


def together(music, touch):
    at = bar(1)
    for note, level in (('C2', -8), ('G3', -13), ('E4', -14), ('G4', -12), ('B4', -14), ('D5', -14), ('G5', -14)):
        music.play('piano', note, at, level, 0, 0.7, 'hall', 0.001)
    for k, side in ((16, -0.8), (18, -0.4), (20, 0), (24, 0.4), (30, 0.8)):
        music.play('bell', overtone(k), at, -18, side, 0.4, 'hall', 0.001)
    music.play('drum', 65.33, at, -5, hard=0.5, room='deep', loose=0, life=1.8)


def singing(music, touch):
    for note, start, end, level in (('G5', bar(1), bar(3), -15), ('A5', bar(3), bar(5), -17), ('B5', bar(5), bar(6), -18), ('A5', bar(6), bar(7, 5), -13)):
        long = end - start
        music.bow(note, start, ((0, 0), (0.25, 0.7), (long * 0.6, 1), (long, 0.7), (long + 0.4, 0)), level, 0.15, 'violin', 8, shake=16)
        music.bow(pitch(note) / 2, start, ((0, 0), (0.25, 0.7), (long * 0.6, 1), (long, 0.7), (long + 0.4, 0)), level - 2, -0.2, 'violin', 6, shake=14)


def refusal(music, touch):
    touch.sound(made.trying(pitch('B6'), 0.34), picture.REFUSED - 0.34, -17, 0.3, 'touch')
    touch.sound(made.stamp(0), picture.REFUSED, -4, 0.1, 'touch')


def unexplained(music, touch, at, level, side, room, seconds):
    music.play('glass', NAMELESS, at, level, side, 0.3, room, 0, seconds=seconds)
    touch.sound(made.window(NAMELESS, 1), at, level - 4, side, 'dry')


def siding(music, touch):
    music.play('glass', NAMELESS, picture.FADING, -28, 0.0, 0.2, 'far', 0, seconds=1.2)
    music.play('glass', NAMELESS, picture.CAUGHT, -21, -0.15, 0.4, 'light', 0, seconds=1.6)
    touch.sound(made.window(NAMELESS, 1), picture.CAUGHT, -25, -0.15, 'touch')
    touch.sound(made.points(0), picture.SIDING, -15, 0.0, 'touch')
    unexplained(music, touch, picture.PARKED, -15, 0.5, 'light', 1.6)
    for k in range(1, 8):
        music.play('glass', NAMELESS, picture.PARKED + 0.71 * k, -22 - 0.8 * k, 0.5, 0.3, 'light', 0, seconds=1.6)


SCALE = pitches('G2 A2 B2 D3 G3 A3 B3 D4 G4 A4 B4 D5 G5')


def step_of(ladder, height):
    return ladder[min(len(ladder) - 1, int(height * (len(ladder) - 1) + 1e-6))]


def tower(music, side, height, root, count, start):
    ladder = [hz * root for hz in SCALE]
    for k in range(count):
        at = picture.when(height, (k + 0.5) / count, start, picture.POUR_IN[1])
        up = (k + 0.5) / count
        hz = step_of(ladder, up)
        music.play('marimba', hz, at, -23 + 3 * up, side * 0.75, 0.4, seconds=0.9)
        music.play('glass' if up > 0.45 else 'piano', hz * (2 if up > 0.45 else 1), at, -28 + 4 * up, side * 0.85, 0.4, 'light', seconds=0.9)


def towers(music, touch):
    tower(music, -1, picture.left_height, 1.0, 72, picture.POUR_IN[0])
    tower(music, 1, picture.right_height, 1.5, 72, picture.POUR_HERE[0])
    t = times(samples(picture.POUR_IN[1] - picture.POUR_IN[0]))
    for side, height, root in ((-1, picture.left_height, 98.0), (1, picture.right_height, 147.0)):
        rise = np.array([height(picture.POUR_IN[0] + x) for x in t[::480]])
        climb = root * 2 ** (3 * np.interp(t, t[::480], rise))
        music.desk.add('glow', made.climbing(climb, side), picture.POUR_IN[0], -19, side * 0.6)
    for note, level in (('D2', -14), ('D3', -19), ('A3', -21), ('C4', -22)):
        long = picture.POUR_IN[1] - bar(7)
        music.bow(note, bar(7), ((0, 0), (0.6, 0.5), (long - 0.1, 1), (long + 0.12, 0)), level, 0, 'cello', 6, shake=8)


def level_tops(music, touch):
    at = picture.TOPS_MEET
    for hz, side in ((98.0, 0), (196.0, -0.3), (294.0, 0.3), (392.0, -0.5), (588.0, 0.5), (784.0, -0.6), (1176.0, 0.6)):
        music.play('bell', hz, at, -15 - 3 * np.log2(hz / 98.0), side, 0.2, 'hall', 0.0, seconds=6.0)
        music.play('piano', hz, at, -19 - 3 * np.log2(hz / 98.0), side, 0.3, 'hall', 0.0, seconds=6.0)
        music.bow(hz, at - 0.05, ((0, 0), (0.3, 1), (1.9, 0.8), (3.7, 0)), -18 - 2.5 * np.log2(hz / 98.0), side, 'cello' if hz < 200 else 'violin', 1, shake=0, air=0.12)
    for side in (-1, 1):
        music.play('glass', 'G7', says('equal', 2) + 0.72, -30, side, 0.3, 'light', 0.0)


def play(music, touch):
    end = picture.POUR_IN[0]
    for scene in (strike, bloom, settle, together, singing, refusal, siding, towers, level_tops, wheels):
        scene(music, touch)
    calm = bar(3)
    canon(music, touch, bar(0, 2), calm, 6.5)
    canon(music, touch, calm, end, -5)
    pulse(music, touch, bar(0, 1), calm, 11.5)
    pulse(music, touch, calm, end, 2)
    floor(music, touch, bar(0), calm, -1)
    floor(music, touch, calm, end, -2)
    lights(music, touch, bar(0, 4), end + 2, 7)
