import numpy as np

import made
import picture
import train
from basics import ramp, samples, times
from clock import EIGHTH, says
from harmony import pitch, pitches

LADDER = pitches('G4 A4 B4 D5 G5 A5 B5 D6 G6 A6 B6 D7 G7')


def credit(music, at, level):
    music.play('piano', 'G4', at, level, hard=0.1, loose=0, seconds=7.0)
    music.play('piano', 'G3', at + 0.014, level - 8, hard=0.1, loose=0, seconds=7.0)
    music.play('glass', 'G6', at + 0.03, level - 25, loose=0)


def one(music, touch):
    music.bow('G4', picture.BORN - 0.9, ((0, 0), (1.1, 0.7), (2.0, 1), (4.2, 0)), -22, players=2, spread=2, shake=3, room='glow')
    credit(music, picture.BORN, -13)


def joints_of_ride():
    step = 0.0611
    first = picture.ridden(8.98) % step
    spots = np.arange(first + step * (first < 0.04), 0.985, step)
    return [picture.when(picture.ridden, spot, picture.DEPART, picture.ARRIVE) for spot in spots]


def ride(music, touch):
    bend = picture.when(picture.ridden, 0.561, picture.DEPART, picture.ARRIVE)
    music.bow('G3', picture.DEPART, ((0, 0), (0.5, 0.5), (2.3, 0.9), (bend - picture.DEPART + 0.35, 0)), -23, -0.25, 'cello', 2, shake=9)
    music.bow('A3', bend, ((0, 0), (0.3, 0.8), (1.5, 1), (picture.ARRIVE - bend + 0.3, 0)), -22, -0.1, 'cello', 2, shake=9)
    music.play('piano', 'G2', picture.DEPART, -20, hard=0.1)
    joints = joints_of_ride()
    speed = train.speed_of(picture.ridden, picture.DEPART, picture.ARRIVE + 0.3)
    touch.sound(train.riding(train.pairs(joints[::2], picture.DEPART, 0.105), speed), picture.DEPART, -21, -0.1, 'rail')
    for k, at in enumerate(joints):
        note = 'G4' if at < bend - 0.02 else 'A4'
        music.play('piano', note, at, -27 + min(k, 6) * 0.8 - 2 * (k % 2), -0.12, 0.1, seconds=2.5)
        music.play('marimba', 'G3' if at < bend else 'D3', at, -29 + min(k, 6) * 0.7 - 2 * (k % 2), 0.1, 0.2)


def chime(music, touch):
    touch.sound(made.door_chime(pitch('B5'), pitch('G5')), 8.02, -13, 0.55, 'distant')


def arrive(music, touch):
    for i, (note, side) in enumerate((('G2', -0.2), ('D3', -0.1), ('B3', 0.1), ('G4', 0.0), ('B4', 0.15))):
        music.play('piano', note, picture.ARRIVE + 0.012 * i, -17 - (i == 0) * 3, side, 0.2)
    music.play('marimba', 'B4', picture.ARRIVE, -17, 0.0, 0.4)
    music.play('drum', 49.0, picture.ARRIVE, -20, hard=0.2, room='deep')


def others(music, touch):
    for k, at in enumerate(picture.LANDINGS):
        turn, far = k * 2.399963, 0.74 * np.sqrt(k + 1.35) / 6.4
        step = min(12, max(0, int(round(k * 11 / 50)) + (0, 1, -1)[k % 3]))
        kind = 'glass' if k % 2 else 'pluck'
        music.play(kind, LADDER[step], at, -26 + 4 * (k / 50) ** 2, float(np.cos(turn) * far), 0.5, 'light', 0.0, seconds=1.2)
    music.play('glass', 'G6', picture.LANDINGS[-1] + 0.02, -21, 0, 0.4, 'light')
    touch.sound(made.points(2), picture.LANDINGS[-1] + 0.09, -25, 0.0, 'touch')
    for k in range(52):
        touch.sound(made.window(LADDER[8 + k % 5], k % 4), 12.98 + 0.011 * k, -42, k / 26 - 1, 'touch')


def units(music, touch):
    for j, at in enumerate(picture.UNITS):
        side = (-0.3, -0.08, 0.12, 0.4)[j]
        music.play('marimba', 'C3', at, -15, side, 0.5, loose=0)
        music.play('marimba', 'G3', at, -18, side, 0.4, loose=0)
        touch.sound(made.stamp(j % 2), at, -27, side, 'touch')


def earned(music, touch):
    glow = picture.GLOW
    for i, note in enumerate(('C3', 'G3', 'E4', 'B4', 'D5')):
        music.bow(note, glow - 0.35, ((0, 0), (0.8, 0.7), (1.3, 1), (1.9, 0.8), (2.9, 0)), -21 - i, 0.25 * (i - 2), 'cello' if i < 2 else 'violin', 6)
        music.play('piano', note, glow + 0.05 * i, -17 - i, 0.15 * (i - 2), 0.2)
    for k in range(12):
        music.play('glass', LADDER[3 + (k * 2) % 9], 16.2 + 0.055 * k, -25, 0.1 + 0.05 * k, 0.4, 'light', 0)
    for i, note in enumerate(('G2', 'D3', 'B3', 'D4', 'G4')):
        music.play('piano', note, says('tomorrow') - 0.02 + 0.035 * i, -17, 0.12 * (i - 2), 0.2)
    for k in range(7):
        music.play('marimba', 'G3', 14.42 + 2 * EIGHTH * k + 0.012 * k * k, -28, 0.0, 0.2)


def turning(music, touch):
    start = picture.TURN[0] + 0.55
    music.bow('E2', start, ((0, 0), (1.3, 0.8), (2.4, 1), (3.6, 0)), -24, 0, 'cello', 4, 'void', shake=6)
    music.bow('E1', start + 0.3, ((0, 0), (1.4, 1), (3.4, 0)), -25, 0, 'cello', 2, 'void', shake=3)
    music.bow('G5', start - 0.4, ((0, 0), (0.9, 1), (2.6, 0.6), (4.0, 0)), -31, 0.3, 'violin', 1, 'far', shake=7)
    touch.sound(made.opening(3.2), start - 0.3, -24, 0, 'abyss')


STAIRS = (('G', 'E', 'B2 E3 G3'), ('A', 'D', 'A2 D3 F#3'), ('B', 'C', 'G2 C3 E3'), ('A', None, 'D#3 F#3 A3'))


def wagon(music, at, long, tune, root, inner, loud):
    for note in inner.split():
        music.play('piano', note, at + 0.01, loud - 7, 0.0, 0.6, 'cave')
        music.bow(note, at, ((0, 0), (0.07, 1), (long * 0.7, 0.55), (long * 1.4, 0)), loud - 10, 0, 'cello', 4, 'cave', shake=8)
    for octave, kind in ((3, 'cello'), (4, 'violin')):
        music.bow(f'{tune}{octave}', at, ((0, 0), (0.06, 1), (long * 0.8, 0.7), (long * 1.5, 0)), loud - 5, 0.1, kind, 5, 'cave', shake=12)
        music.play('piano', f'{tune}{octave}', at, loud - 4, 0.1, 0.7, 'cave')
    if root:
        music.play('piano', f'{root}1', at, loud + 3, -0.1, 0.7, 'deep')
        music.play('piano', f'{root}2', at, loud - 3, 0.0, 0.6, 'cave')
        music.play('drum', f'{root}1', at, loud + 5, hard=0.4, room='deep')
        music.bow(f'{root}2', at, ((0, 0), (0.08, 1), (long * 0.7, 0.7), (long * 1.1, 0)), loud, -0.1, 'cello', 5, 'cave', shake=6)


def backing_in(touch):
    start, end = picture.ENTERS, picture.STOPS + 0.5
    speed = train.speed_of(picture.tail, start, end)
    near = np.minimum(speed / speed[samples(23 - start)], 1.4) * ramp(times(len(speed)), 0, picture.WAGONS[0] - start)
    touch.sound(train.riding([(at - start, 1.6) for at in picture.wheels()], near, 1), start, -15, -0.25, 'yard')


def tomorrow(music, touch):
    step = picture.WAGONS[0] - picture.BEAT
    music.play('drum', 'E1', step, -22, hard=0.2, room='deep')
    music.play('piano', 'E1', step, -23, hard=0.4, room='cave')
    ends = picture.WAGONS[1:] + [picture.STOPS]
    for i, (at, end, (tune, root, inner)) in enumerate(zip(picture.WAGONS, ends, STAIRS)):
        wagon(music, at, end - at, tune, root, inner, -15 + 1.2 * i)
    backing_in(touch)
    touch.sound(made.giving_way(2.6), picture.rolled_to(picture.HAVE + 2.6), -13, 0.1, 'dry')


def short(music, touch):
    for note, at in (('G4', 27.86), ('B4', 28.28), ('D5', 28.70)):
        music.play('piano', note, at, -25, 0.15, 0.1, 'far')
    music.bow('A5', picture.WAGONS[-1] + 0.6, ((0, 0), (1.2, 1), (3.4, 0.7), (5.4, 0)), -33, 0.2, 'violin', 1, 'far', shake=9)
    music.bow('E3', says('short', 1), ((0, 0), (0.6, 1), (1.1, 0.6), (1.8, 0)), -27, 0, 'cello', 3, 'far', shake=5)


def play(music, touch):
    for scene in (one, ride, chime, arrive, others, units, earned, turning, tomorrow, short):
        scene(music, touch)
