import numpy as np

import picture
import train
from basics import ramp, samples, times
from clock import EIGHTH, says
from harmony import THEME, UNFINISHED, chord, ground, pitch
from station import credit

ARRIVALS = [says('all', i) for i in range(4)] + [picture.TOMORROW]
GROUNDS = ('C', 'D', 'Em', 'Dsus', 'G')
STEPS = (4, 5, 6, 6)
GATHERING = 8
END = 122.75
SIDES = (-0.6, -0.3, 0.0, 0.3, 0.6)
SPELLED = (-12, -16, -16, -16, -16)
AGAIN = picture.TOMORROW + 0.75
INNER = {'C': 'C3 E3 C4 E4', 'D': 'D3 F#3 D4 F#4', 'Em': 'E3 G3 E4 G4', 'Dsus': 'D3 G3 C4 E4', 'G': 'G2 D3 G3 D4 G4'}


def gathering(music, touch):
    first = ARRIVALS[0] - GATHERING * EIGHTH
    for step in range(GATHERING):
        at, along = first + step * EIGHTH, step / GATHERING
        for k, side in ((0, -0.4), (2, 0.4)):
            music.play('piano', chord('Dsus', -1)[k], at, -27 + 11 * along, side, 0.2 + 0.4 * along, seconds=1.4)
        music.play('marimba', chord('D' if along > 0.5 else 'Dsus')[(0, 2, 3, 1, 4, 2, 5, 3)[step % 8]], at, -26 + 11 * along, 0.5 * (-1) ** step, 0.4)
    long = ARRIVALS[0] - first
    for note, level in (('D2', -17), ('A2', -20), ('A3', -21), ('C4', -22), ('G4', -23)):
        music.bow(note, first, ((0, 0), (long * 0.5, 0.35), (long - 0.06, 1), (long + 0.02, 0)), level, 0, 'cello' if note[-1] < '4' else 'violin', 7, shake=12)


def arrival(music, at, long, name, tune, level):
    giving_room = ((0, 0), (0.06, 1), (0.45, 0.75), (0.75, 0.24), (long + 0.02, 0.24), (long + 0.25, 0))
    for octave, kind, loud in ((4, 'violin', -10), (5, 'violin', -11), (3, 'cello', -14)):
        music.bow(f'{tune}{octave}', at, giving_room, loud + level, 0.15 * (octave - 4), kind, 8, shake=15)
    for octave in (4, 5):
        music.play('piano', f'{tune}{octave}', at, -12 + level, 0.1, 0.7, loose=0.001)
    music.play('bell', f'{tune}5', at, -20 + level, 0.0, 0.4, loose=0.001, seconds=4.0)
    for k, note in enumerate(INNER[name].split()):
        music.bow(note, at, giving_room, -18 + level, 0.5 * (k - 1.5) / 1.5, 'cello' if note[-1] < '4' else 'violin', 6, shake=12)
        music.play('piano', note, at, -17 + level, 0.2 * (k - 1.5), 0.6, loose=0.001)
    for octave, loud in ((1, -9), (2, -10)):
        music.play('piano', ground(name, octave), at, loud + level, 0, 0.7, 'deep', loose=0.001)
    music.play('drum', ground(name, 1), at, -10 + level, hard=0.4, room='deep', loose=0, life=1.2)


def four_and_one(music, touch):
    ends = ARRIVALS[1:] + [END]
    for i, (at, end, name, tune) in enumerate(zip(ARRIVALS, ends, GROUNDS, THEME)):
        arrival(music, at, end - at, name, tune, (-2, -1.5, -1, -1, 0.5)[i])


def told_at_last(music, touch):
    music.swell(picture.TOMORROW - 1.7, ((0, 0), (1.0, 0.2), (1.68, 1), (2.0, 0.6), (3.6, 0)), -13)
    for side, late, level in ((-0.6, 0, -9.5), (0.6, 2 * EIGHTH, -11.5)):
        for k, note in enumerate(THEME):
            at = AGAIN + late + EIGHTH * k
            music.play('bell', f'{note}5', at, level - 5, side, 0.5, 'clear', 0, seconds=1.0)
            music.play('marimba', f'{note}5', at, level, side, 0.8, 'clear', 0)
            music.play('piano', f'{note}4', at, level - 1, side, 0.7, 'clear', 0)
            music.play('glass', f'{note}6', at, level - 12, side, 0.5, 'clear', 0, seconds=0.9)
    for k, name in enumerate(GROUNDS):
        at, last = AGAIN + EIGHTH * k, k == len(GROUNDS) - 1
        for octave, loud in ((1 if last else 2, -11), (2 if last else 3, -14)):
            music.play('piano', ground(name, octave), at, loud, 0, 0.6, 'deep', 0)
            music.play('marimba', ground(name, octave) * 2, at, loud - 3, 0, 0.6, loose=0)
    music.play('drum', ground('G', 1), AGAIN + 4 * EIGHTH, -10, hard=0.4, room='deep', loose=0, life=1.6)


def steps_between():
    return [(at + (end - at) * k / steps, name) for at, end, steps, name in zip(ARRIVALS, ARRIVALS[1:], STEPS, GROUNDS) for k in range(steps)]


def running(music, touch):
    moments = steps_between() + [(ARRIVALS[-1] + EIGHTH * k, 'G') for k in range(10)]
    for i, (at, name) in enumerate(moments):
        fade, side = -10 * max(0.0, (at - ARRIVALS[-1] - 0.6) / 2.2), 0.6 * np.sin(i * 0.7)
        for half, loud in ((0, -17), (1, -20)):
            spot = (0, 3, 2, 4, 1, 5, 3, 2)[(2 * i + half) % 8]
            music.play('piano', chord(name)[spot], at + EIGHTH / 2 * half, loud + fade, side, 0.5, seconds=1.6)
        music.play('marimba', chord(name, -1)[(0, 2, 3)[i % 3]], at, -19 + fade, -side, 0.4, seconds=1.2)
        music.play('pluck', chord(name)[(5, 3, 4, 2)[i % 4]], at + EIGHTH / 2, -23 + fade, -side, 0.5, seconds=1.4)


def last_train(music, touch):
    start = ARRIVALS[0] - GATHERING * EIGHTH
    t = times(samples(ARRIVALS[-1] + 0.6 - start)) + start
    speed = ramp(t, start - 0.5, ARRIVALS[0]) * (1 - ramp(t, 119.7, ARRIVALS[-1] + 0.05))
    moments = [start + EIGHTH * k for k in range(GATHERING)] + [at for at, _ in steps_between()]
    joints = train.pairs([at for k, at in enumerate(moments) if k % 4 == 0], start, 0.09)
    touch.sound(train.riding(joints, speed, 7), start, -14, 0, 'rail')


def letters(music, touch):
    for at, note, side, level in zip(picture.WORDS, THEME, SIDES, SPELLED):
        music.play('bell', f'{note}5', at, level, side, 0.3, 'hall', 0, seconds=6.0)
        music.play('glass', pitch(f'{note}5') * 2, at, level - 13, side, 0.4, 'light', 0)
        music.play('piano', f'{note}4', at, level - 7, side * 0.6, 0.1, 'hall', 0)
    for note, level in (('G2', -25), ('D3', -27), ('G3', -28)):
        music.bow(note, END - 0.6, ((0, 0), (1.0, 1), (3.0, 0.7), (4.6, 0)), level, 0, 'cello', 5, 'far', shake=5)


def coming_to_rest(music, touch):
    start, end = picture.ROLLS, picture.REST
    joints = [picture.when(rolled, spot, start, end) for spot in np.arange(0.03, 0.985, 0.2444)]
    speed = train.speed_of(rolled, start, end)
    sound = train.riding(train.pairs(joints, start, 0.105), speed, 8)
    touch.moving(sound, start, -21, (-0.6, 0.5), np.cumsum(speed) / speed.sum(), 'rail')
    for note, spot, side in zip(UNFINISHED, picture.LETTERS, SIDES):
        at = picture.when(rolled, spot, start, end)
        music.play('piano', note, at, -21, side, 0.1, 'hall', 0, seconds=4.0)
        music.play('glass', pitch(note) * 2, at, -31, side, 0.3, 'light', 0)
    credit(music, end, -12)


def rolled(t):
    x = float(np.clip((t - picture.ROLLS) / (picture.REST - picture.ROLLS), 0, 1))
    return x * x * x * (x * (x * 6 - 15) + 10)


def play(music, touch):
    for scene in (gathering, four_and_one, told_at_last, running, last_train, letters, coming_to_rest):
        scene(music, touch)
