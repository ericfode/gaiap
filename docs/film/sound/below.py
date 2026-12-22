import numpy as np

import made
import picture
import train
from basics import ramp, samples, times
from clock import EIGHTH, said, says
from harmony import UNFINISHED, chord, ground, pitch, pitches
from rails import LEAVE

STREET_CHORD = pitches('D4 F#4 A4 D5 E+5 A5')
FLOOR_CHORD = pitches('C1 C2 C2 G2 C3 C3')
FALL = 2.15
RHYTHM = (0, 0.40, 0.80, 1.20)


def plunge(music, touch):
    floor = picture.FLOOR
    music.desk.add('hall', made.sinking(STREET_CHORD, FLOOR_CHORD, FALL), floor - FALL, 1)
    touch.sound(made.passing(1.5), picture.STREET - 0.78, -10, 0, 'abyss')
    music.play('drum', 32.7, floor, -10, hard=0.3, room='tunnel', loose=0, seconds=4.0, life=3.2)
    for k, (note, level) in enumerate((('C1', -14), ('G2', -19), ('C3', -17), ('G3', -18), ('C4', -20))):
        music.play('piano', note, floor + 0.01 * k, level, 0, 0.5, 'tunnel', 0, seconds=6.0)
    for note, level, side in (('C2', -18, 0), ('C3', -19, -0.4), ('G3', -20, 0.4), ('C4', -23, 0)):
        music.bow(note, floor - 0.1, ((0, 0), (0.3, 1), (1.2, 0.7), (3.0, 0)), level, side, 'cello', 6, 'tunnel', shake=5)


def nobody_speaks(t):
    return ramp(t, said('under') - 0.2, said('under') + 0.2) * (1 - ramp(t, says('twins') - 0.6, says('twins')))


def through_walls(music, touch):
    first, last = picture.FLOOR, 109.2
    for step in range(int((last - first) / EIGHTH)):
        at = first + step * EIGHTH
        name = 'C' if (step // 16) % 2 == 0 else 'Em'
        spot, level = LEAVE[step % 12], -32 + 3 * (step % 8 == 0) + 9 * nobody_speaks(at)
        if spot is not None:
            hz = chord(name)[spot]
            music.play('marimba', hz, at, level, -0.6, 0.5, 'walls', seconds=1.2)
            music.play('piano', hz / 2, at, level - 2, -0.5, 0.4, 'walls', seconds=1.4)
            music.play('marimba', hz, at + 2 * EIGHTH, level - 2, 0.6, 0.5, 'walls', seconds=1.2)
        if step % 8 in (0, 3, 6):
            music.play('piano', ground(name, 2), at, -30 + 5 * nobody_speaks(at), 0, 0.5, 'walls', seconds=1.6)


def trains(music, touch):
    for take, (start, long, side) in enumerate(((picture.FLOOR + 0.2, 4.6, 0.6), (101.2, 4.4, -0.6), (104.9, 4.2, 0.5))):
        near = np.sin(np.pi * times(samples(long)) / long)
        sound = train.riding(train.bogies(start, start + long), near, 4 + take)
        touch.moving(sound, start, -13, (side, -side), np.cumsum(near) / near.sum(), 'under')


def phrase(music, at, side, level=0.0):
    for note, late in zip(UNFINISHED, RHYTHM):
        music.same('pluck', note, at + late, -10 + level, side, 0.5, seconds=2.2)
        music.same('piano', note, at + late, -14 + level, side, 0.2, seconds=3.0)
        music.same('glass', pitch(note) * 4, at + late, -31 + level, side, 0.3, seconds=1.2)


def deep(music, at, root, fifth, third, side):
    for note, level in ((f'{root}1', -8), (f'{root}2', -9), (fifth, -14), (third, -17)):
        music.play('piano', note, at, level, side * 0.5, 0.4, 'near', 0, seconds=4.0)
        music.bow(note, at, ((0, 0), (0.1, 1), (1.1, 0.7), (1.75, 0)), level - 3, side * 0.5, 'cello', 5, 'near', shake=8)


def twins(music, touch):
    phrase(music, says('twins') - 0.03, -0.92)
    phrase(music, says('twins', 1), 0.92)
    phrase(music, says('twins', 3) - 0.02, -0.92)
    deep(music, says('twins', 3) - 0.02, 'C', 'G2', 'E3', -1)
    phrase(music, says('twins', 4) - 0.02, 0.92)
    deep(music, says('twins', 4) - 0.02, 'E', 'B2', 'G3', 1)
    for k, (note, late) in enumerate(zip(UNFINISHED, RHYTHM)):
        apart = 0.92 * (1 - (k + 0.5) / 4)
        for side in (-apart, apart):
            music.same('pluck', note, picture.SLIDE[0] + 0.1 + late, -16, side, 0.5, seconds=2.2)
            music.same('piano', note, picture.SLIDE[0] + 0.1 + late, -20, side, 0.2, seconds=3.0)


def alike(music, touch):
    for k, note in enumerate(('G6', 'B6', 'D7')):
        for side in (-0.92, 0.92):
            music.same('glass', note, picture.ALIKE + 0.05 * k, -32 - 2 * k, side, 0.3, seconds=1.6)


def honest(music, touch):
    for k, note in enumerate(('A-2', 'E3', 'C4', 'G4', 'B4')):
        music.bow(note, 108.3, ((0, 0), (0.9, 0.9), (2.2, 0.9), (2.8, 0)), -24 - k, 0.2 * (k - 2), 'cello' if k < 2 else 'violin', 6, shake=10)


def solid(music, touch):
    at = says('honest', 1)
    for k, note in enumerate(('D1', 'D2', 'A2', 'D3', 'F#3', 'A3', 'D4')):
        music.play('piano', note, at, -13 - (k > 3) * 2, 0.0, 0.6, 'near', 0.001, seconds=4.0)
        if k:
            music.play('marimba', note, at, -16, 0.0, 0.6, 'near', 0.001)
    music.play('drum', 73.5, at, -14, hard=0.4, room='deep', loose=0, life=0.7)
    music.bow('D2', at, ((0, 0), (0.05, 1), (1.0, 0.8), (1.6, 0)), -17, 0, 'cello', 6, 'near', shake=6)
    touch.sound(made.stamp(1), at, -12, 0, 'touch')


def hollow(music, touch):
    at, dash = says('honest', 2), EIGHTH / 2
    for k in range(14):
        for note, side, level in (('D4', -0.4, -24), ('A4', 0.4, -25), ('F#5', 0.0, -29)):
            music.blow(note, at + 2 * dash * k * 0.98, ((0, 0), (0.03, 1), (dash * 1.05, 0.8), (dash * 1.6, 0)), level - 0.8 * k, side, 'far', air=1.1)


def play(music, touch):
    for scene in (plunge, through_walls, trains, twins, alike, honest, solid, hollow):
        scene(music, touch)
