import numpy as np

import made
import picture
import stone
import water
from harmony import pitch

ICE, GUESTS = picture.PLACES['Deep ice'], picture.PLACES['Guests']
DROPS = ('G5', 'D6', 'B5', 'G6', 'E6', 'B5', 'G6', 'D6', 'B5')
FULL = (('C3', -12), ('G3', -13), ('E4', -13), ('B4', -14), ('D5', -15))


def lit(music, touch):
    music.play('glass', 'C6', picture.LIT, -25, ICE / 2, 0.3, 'light', 0, seconds=1.1)
    music.play('glass', 'G6', picture.LIT + 0.07, -31, ICE / 2, 0.2, 'light', 0, seconds=1.0)
    music.bow('C4', picture.LIT - 0.1, ((0, 0), (0.4, 1), (0.8, 0.8), (1.2, 0)), -28, ICE / 2, 'violin', 1, 'clear', shake=0)


def flowing(music, touch):
    start, end = picture.WATER
    falls = tuple((0.02 + (end - start) * k / (len(DROPS) - 1), pitch(note)) for k, note in enumerate(DROPS))
    sound = water.running(end - start + 0.4, falls)
    along = np.linspace(0, 1, sound.shape[1])
    touch.moving(sound, start - 0.03, -14, (ICE, GUESTS), along, 'touch')


def crossing(music, touch):
    start, end = picture.SLAB
    speed = stone.moving(end - start, 0.5)
    touch.sound(made.laid_down(1), start, -20, GUESTS, 'touch')
    touch.moving(stone.dragged(end - start), start, -7, (GUESTS, ICE), np.cumsum(speed) / speed.sum(), 'touch')
    music.play('piano', 'G4', start, -20, GUESTS / 2, 0.1, 'near', 0, seconds=1.8)
    music.desk.add('near', made.gliding(pitch('C2'), pitch('C3'), end - picture.LIFTED), picture.LIFTED, -13, ICE / 2)


def both_stand(music, touch):
    at = picture.SLAB[1]
    music.play('drum', 'C2', at, -6, hard=0.4, room='deep', loose=0, life=0.6, seconds=1.2)
    music.play('piano', 'C2', at, -7, 0, 0.6, 'near', 0, seconds=1.9)
    touch.sound(made.stamp(0), at, -11, ICE / 2, 'touch')
    for k, (note, level) in enumerate(FULL):
        side = 0.2 * (k - 2)
        music.play('piano', note, at, level, side, 0.6, 'hall', 0, seconds=2.0)
        music.play('marimba', note, at, level - 2, -side, 0.5, 'hall', 0, seconds=1.4)
        music.bow(note, at - 0.02, ((0, 0), (0.07, 0.4), (0.45, 0.3), (1.0, 1), (1.3, 0.75), (1.8, 0)), level + 1, side, 'cello' if k < 2 else 'violin', 6, 'hall', shake=12)


def play(music, touch):
    for scene in (lit, flowing, crossing, both_stand):
        scene(music, touch)
