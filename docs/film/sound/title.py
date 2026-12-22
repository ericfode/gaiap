import numpy as np

import picture
import train
from harmony import THEME, UNFINISHED, pitch
from station import credit

SIDES = (-0.6, -0.3, 0.0, 0.3, 0.6)
SPELLED = (-20.9, -18.0, -18.9, -16.4, -17.7)


def edge_on(music, touch):
    start, end = picture.TURNS
    music.bow('D5', start, ((0, 0), (0.6, 1), (1.3, 0.8), (end - start, 0)), -25, 0, 'violin', 5, 'far', shake=8)


def letters(music, touch):
    for at, note, side, level in zip(picture.WORDS, THEME, SIDES, SPELLED):
        music.play('bell', f'{note}5', at, level, side, 0.3, 'hall', 0, seconds=6.0)
        music.play('glass', pitch(f'{note}5') * 2, at, level - 13, side, 0.4, 'light', 0)
        music.play('piano', f'{note}4', at, level - 7, side * 0.6, 0.1, 'hall', 0)
    for note, level in (('G2', -27), ('D3', -29), ('G3', -28)):
        music.bow(note, picture.TURNS[0] + 0.75, ((0, 0), (1.0, 1), (3.0, 0.7), (4.6, 0)), level, 0, 'cello', 5, 'far', shake=5)


def coming_to_rest(music, touch):
    start, end = picture.ROLLS, picture.REST
    joints = [picture.when(rolled, spot, start, end) for spot in np.arange(0.03, 0.985, 0.2444)]
    speed = train.speed_of(rolled, start, end)
    sound = train.riding(train.pairs(joints, start, 0.105), speed, 8)
    touch.moving(sound, start, -21, (-0.6, 0.5), np.cumsum(speed) / speed.sum(), 'rail')
    for note, spot, side in zip(UNFINISHED, picture.LETTERS, SIDES):
        at = picture.when(rolled, spot, start, end)
        music.play('piano', note, at, -22, side, 0.1, 'hall', 0, seconds=4.0)
        music.play('glass', pitch(note) * 2, at, -31, side, 0.3, 'light', 0)
    credit(music, end, -11.3)


def rolled(t):
    x = float(np.clip((t - picture.ROLLS) / (picture.REST - picture.ROLLS), 0, 1))
    return x * x * x * (x * (x * 6 - 15) + 10)


def play(music, touch):
    for scene in (edge_on, letters, coming_to_rest):
        scene(music, touch)
