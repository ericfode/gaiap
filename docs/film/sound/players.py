from basics import chance, samples
from bowed import blown, bowed, drawn
from harmony import pitch
from plucked import pluck
from struck import bell, cymbal, drum, glass, marimba, piano

MAKERS = {'piano': piano, 'marimba': marimba, 'glass': glass, 'bell': bell, 'pluck': pluck, 'drum': drum, 'cymbal': cymbal}


def height(note):
    return round(pitch(note) if isinstance(note, str) else float(note), 3)


class Players:
    def __init__(self, desk, name):
        self.desk = desk
        self.rng = chance('players', name)
        self.turn = 0

    def play(self, kind, note, at, level, side=0.0, hard=0.3, room='hall', loose=0.004, **more):
        self.turn += 1
        sound = MAKERS[kind](height(note), hard=round(hard, 1), take=self.turn % 3, **more)
        self.desk.add(room, sound, at + self.rng.normal(0, loose), level + self.rng.normal(0, 0.5), side)

    def same(self, kind, note, at, level, side=0.0, hard=0.3, room='near', **more):
        self.desk.add(room, MAKERS[kind](height(note), hard=hard, take=1, **more), at, level, side)

    def bow(self, note, at, shape, level, side=0.0, kind='violin', players=8, room='glow', **more):
        self.turn += 1
        sound = bowed(height(note), round(shape[-1][0], 3), players=players, kind=kind, take=self.turn % 2, **more)
        self.desk.add(room, drawn(sound, shape), at, level, side)

    def swell(self, at, shape, level, room='hall'):
        self.desk.add(room, drawn(cymbal(seconds=9.0, hard=0.2)[:, :samples(shape[-1][0])], shape), at, level)

    def blow(self, note, at, shape, level, side=0.0, room='far', **more):
        self.desk.add(room, drawn(blown(height(note), round(shape[-1][0], 3), **more), shape), at, level, side)


class Hands:
    def __init__(self, desk):
        self.desk = desk

    def sound(self, sound, at, level, side=0.0, room='touch'):
        self.desk.add(room, sound, at, level, side)

    def moving(self, sound, at, level, sides, along, room):
        for share, side in zip((1 - along, along), sides):
            self.sound(sound * share, at, level, side, room)
