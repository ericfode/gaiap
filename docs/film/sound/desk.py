import numpy as np

from basics import gain, low, samples
from space import inside


class Desk:
    def __init__(self, seconds):
        self.n = samples(seconds)
        self.tracks = {}

    def track(self, name):
        if name not in self.tracks:
            self.tracks[name] = np.zeros((2, self.n), np.float32)
        return self.tracks[name]

    def add(self, name, sound, at, level=0.0, side=0.0):
        track = self.track(name)
        for ear, (part, late) in enumerate(leaned(sound, side)):
            start = samples(at) + late
            first, last = max(0, -start), min(part.shape[0], self.n - start)
            if last > first:
                track[ear, start + first:start + last] += part[first:last] * gain(level)

    def poured(self, sends, dull):
        out, rooms = np.zeros((2, self.n)), {}
        for name, track in self.tracks.items():
            if name not in sends:
                continue
            heard = low(track, dull[name], 3) if name in dull else track
            dry, wet = sends[name]
            out += heard * gain(dry)
            for room, level in wet.items():
                rooms.setdefault(room, np.zeros((2, self.n), np.float32))
                rooms[room] += (heard * gain(level)).astype(np.float32)
        for room, bus in rooms.items():
            pour(out, bus, room)
        return out


def pour(out, bus, room):
    loud = np.flatnonzero(np.any(bus, axis=0))
    if len(loud):
        first = loud[0]
        wet = inside(bus[:, first:loud[-1] + 1], room)[:, :out.shape[1] - first]
        out[:, first:first + wet.shape[1]] += wet


def leaned(sound, side):
    middle = (sound[0] + sound[1]) / 2
    apart = (sound[0] - sound[1]) / 2 * (1 - abs(side))
    turn = (side + 1) * np.pi / 4
    late = int(round(abs(side) * 15))
    yield (middle + apart) * np.cos(turn) * np.sqrt(2), late if side > 0 else 0
    yield (middle - apart) * np.sin(turn) * np.sqrt(2), late if side < 0 else 0
