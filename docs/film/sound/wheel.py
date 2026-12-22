import numpy as np

import made
import picture
import train
from basics import samples, times
from harmony import pitch

ROUND = ('G4', 'A4', 'B4', 'D5', 'E5', 'D5', 'B4', 'A4', 'G4')
CLIMB = ('A4', 'B4', 'C5', 'D5', 'E5', 'F#5', 'G5', 'A5', 'B5')
EMPTY = ('D4', 'A4', 'E5')


def spots(start, end, count):
    return [start + (end - start) * k / (count - 1) for k in range(count)]


def around(music, touch):
    start, end = picture.WHEEL
    for k, (note, at) in enumerate(zip(ROUND, spots(start, end, len(ROUND)))):
        turn = 2 * np.pi * k / 8
        side, away = 0.1 - 0.5 * np.cos(turn), 1.5 - 1.5 * np.sin(turn)
        music.play('piano', note, at, -16 - away, side, 0.4, 'clear', 0, seconds=2.0)
        music.play('marimba', note, at, -17 - away, side, 0.5, 'clear', 0, seconds=1.4)
    for note, at, level in (('G2', start, -17), ('G2', end, -15), ('D3', end, -19), ('G3', end, -18)):
        music.play('piano', note, at, level, 0, 0.4, 'hall', 0, seconds=2.4)


def rolling(music, touch):
    start, end = picture.WHEEL
    n = samples(end - start)
    turn = 2 * np.pi * times(n) / (end - start)
    speed = np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1]) / samples(0.12))
    joints = train.pairs(spots(start, end, 9)[:-1], start, 0.09)
    touch.moving(train.riding(joints, speed, 9), start, -16, (-0.4, 0.6), 0.5 - 0.5 * np.cos(turn), 'rail')


def green(music, touch):
    start, end = picture.GREEN
    for k, (note, at) in enumerate(zip(CLIMB, spots(start, end, len(CLIMB)))):
        for kind, lift, level in (('pluck', 1, -20), ('marimba', 1, -19), ('glass', 2, -28)):
            music.play(kind, pitch(note) * lift, at, level + 0.5 * k, 0.1 + 0.05 * k, 0.5, 'clear', 0, seconds=1.4)
    line = pitch('G4') * (pitch('B5') / pitch('G4')) ** (times(samples(end - start)) / (end - start))
    music.desk.add('glow', made.climbing(line, 7), start, -26, 0.3)


def first_quarter(music, touch):
    end = picture.GREEN[1]
    for note, level in (('G2', -14), ('G3', -15)):
        music.play('piano', note, end, level, 0.3, 0.5, 'hall', 0, seconds=0.9)
        music.play('marimba', note, end, level - 2, 0.3, 0.5, 'hall', 0, seconds=0.9)
        music.bow(note, end - 0.7, ((0, 0), (0.7, 1), (0.95, 0.7), (1.35, 0)), level - 6, 0.3, 'cello', 5, 'hall', shake=8)
    for k, note in enumerate(EMPTY):
        music.blow(note, end - 0.05, ((0, 0), (0.12, 1), (0.5, 0.7), (0.85, 0)), -21 - 2 * k, 0.3, 'far', air=0.4)


def play(music, touch):
    for scene in (around, rolling, green, first_quarter):
        scene(music, touch)
