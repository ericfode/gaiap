import numpy as np

import picture
from basics import smooth
from harmony import pitches
from jobs import EARNING, LOSING
from ledger import EACH, UNKNOWN, result
from rails import step_of, unexplained
from ships import CLOSED, CROWDS

LADDER = pitches('G5 A5 B5 D6 E+6 G6 A6 B6 D7 E+7 G7')
CORNER = 0.5


def heaved(x):
    return smooth(x ** 0.72)


def plunged(x):
    return x ** 2


def folded(x):
    return x ** 3


def running_out(x):
    return 1 - (1 - x) ** 2


WEEK = (
    *((result(job), at, at + picture.RISEN, heaved) for (job, *_), at in zip(EARNING, picture.RISES)),
    *((result(job), at, at + picture.FALLEN, plunged) for (job, *_), at in zip(LOSING, picture.SINKS)),
)
LEFT = ((-UNKNOWN, *picture.UNEXPLAINED, running_out),)
SHUT = tuple((-result(job), start, end, folded) for (job, *_), start, end in zip(CLOSED, picture.FOLDING, picture.SHUTS))
SHIPS = tuple(sorted((at, EACH[job]) for crowds, job, *_ in CROWDS for at, *_ in picture.landings(crowds)))
HIGHEST = sum(result(job) for job, *_ in EARNING)


def total_at(t):
    counted = sum(amount * way(float(np.clip((t - start) / (end - start), 0, 1))) for amount, start, end, way in WEEK + LEFT + SHUT)
    return counted + sum(each for at, each in SHIPS if at <= t)


def tick(music, at, level, room):
    music.play('glass', step_of(LADDER, total_at(at) / HIGHEST), at, level, CORNER, 0.2, room, 0, seconds=0.4)


def counting(music, changes, level, room):
    for amount, start, end, way in changes:
        count = int(np.ceil(np.sqrt(abs(amount)) / 120))
        for k in range(count):
            tick(music, start + (end - start) * picture.when(way, (k + 0.5) / count, 0, 1), level, room)


def play(music, touch):
    tick(music, picture.APPEARS, -32, 'near')
    counting(music, WEEK, -32, 'near')
    counting(music, LEFT, -29, 'near')
    unexplained(music, touch, picture.UNEXPLAINED[1], -20, CORNER, 'dry', 0.6)
    counting(music, SHUT, -33, 'clear')
    for at, _ in SHIPS:
        tick(music, at, -31, 'clear')
