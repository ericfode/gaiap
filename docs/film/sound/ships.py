import made
import picture
from jobs import NOTES

CROWDS = ((picture.TO_FREIGHT, 'Freight', 0.2, 0), (picture.TO_EXCHANGE, 'Exchange', -0.5, -1))
SAGS = ((picture.RED, 'E', -20), (picture.RED + 0.72, 'D#', -21))
CLOSED = (('Vega', 'D3', -20), ('Outer run', 'D2', -17))
LIFT = ('D5', 'F#5', 'A5', 'C6', 'D6', 'F#6', 'A6', 'C7')
STEPS = ('B1', 'E2', 'A1', 'D2')
PULSE = 5 * picture.TICK
SOLID = ('G2', 'D3', 'G3', 'B3', 'D4')
HOLLOW = (('G2 D3 B3', 0.4, -13), ('G4 B4 D5', 0.6, -11), ('G5 B5 D6', 0.8, -12), ('G6 B6 D7', 1.0, -16))


def red(music, touch):
    for at, step, level in SAGS:
        for octave, job, lower in ((3, 'Vega', 2), (2, 'Outer run', 0)):
            side = picture.PLACES[job] / 2
            music.play('piano', f'{step}{octave}', at, level - lower, side, 0.2, 'near', 0, seconds=0.75)
            music.bow(f'{step}{octave}', at, ((0, 0), (0.12, 1), (0.45, 0.7), (0.7, 0)), level - lower - 2, side, 'cello', 3, 'near', shake=4)


def shutting(music, touch):
    for end, (job, note, level) in zip(picture.SHUTS, CLOSED):
        side = picture.PLACES[job] / 2
        touch.sound(made.paper(4), end - 0.29, level - 4, side, 'touch')
        touch.sound(made.laid_down(), end, level - 1, side, 'touch')
        music.play('piano', note, end, level, side, 0.2, 'near', 0, seconds=0.45)
        music.play('drum', note, end, level, side, 0.2, 'deep', 0, life=0.3, seconds=0.5)


def lifting(music, touch):
    for k, note in enumerate(LIFT):
        side = 0.7 - 0.12 * k
        music.play('tile', note, picture.LAUNCH + 0.02 + picture.TICK / 2 * k, -29 + 0.5 * k, side, 0.3, 'clear', 0)


def landing(music, touch):
    for crowds, job, side, lower in CROWDS:
        for at, along, early in picture.landings(crowds):
            note, level = NOTES[job], -27 + 15 * along + lower
            music.play('tile', note, at, level - 4 * (early > 0), side, 0.3 + 0.5 * along, 'near', 0)
            if not early:
                music.play('marimba', note, at, level + 1, side, 0.4 + 0.4 * along, 'near', 0, seconds=0.16)


def walking(music, touch):
    first = picture.LANDED - 19 * picture.TICK
    for k, note in enumerate(STEPS):
        for beat, loud in ((0, 0), (3, -4)):
            at = first + k * PULSE + beat * picture.TICK
            long = 0.33 if beat == 0 else 0.22
            music.play('piano', note, at, -15 + 1.7 * k + loud, 0, 0.5, 'near', 0, seconds=long)
            music.play('drum', note, at, -18 + 1.7 * k + loud, hard=0.4, room='near', loose=0, life=0.2, seconds=long)


def four_times(music, touch):
    end = picture.STOREYS[-1]
    for note in SOLID:
        for kind, lower in (('piano', 0), ('marimba', -3)):
            music.play(kind, note, picture.BLOCK, -10 + lower, 0, 0.6, 'dry', 0, seconds=0.75)
    for at, (notes, wide, level) in zip(picture.STOREYS, HOLLOW):
        opens, long = ((0, 0), (0.1, 0.3), (end - at + 0.15, 0.3), (end - at + 0.6, 1), (end - at + 0.8, 0.85), (end - at + 1.4, 0)), end - at + 1.4
        for k, note in enumerate(notes.split()):
            music.play('piano', note, at, level - 2, wide * (k - 1), 0.6, 'hall', 0, seconds=long)
            for side in (-wide, wide):
                music.bow(note, at, opens, level - 2, side, 'cello' if note[-1] < '4' else 'violin', 6, 'hall', shake=13)
    for at, level in ((picture.BLOCK, -8), (end, -5)):
        music.play('piano', 'G1', at, level, 0, 0.6, 'deep', 0, seconds=1.4)
        music.play('drum', 'G1', at, level, hard=0.4, room='deep', loose=0, life=0.7, seconds=1.4)
    music.swell(end - 1.1, ((0, 0), (0.7, 0.2), (1.1, 1), (1.4, 0.5), (2.2, 0)), -16)


def play(music, touch):
    for scene in (red, shutting, lifting, landing, walking, four_times):
        scene(music, touch)
