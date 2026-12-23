import made
import picture
import stone
from clock import EIGHTH, says
from harmony import UNFINISHED, pitch

NOTES = dict(zip(picture.ROW, ('D5', 'B4', 'G4', 'D4', 'A3', 'E3', 'C3', 'A-2', 'E2')))
ASKED = (*zip(UNFINISHED, (0, 1, 2, 4)), ('D5', 6), ('E5', 7), ('F#5', 8))
EARNING = (('Salvage', 'D2', -15), ('Freight', 'G2', -13.5), ('Guests', 'B2', -12), ('Exchange', 'G1', -8))
LOSING = (('Vega', 'E2', -17), ('Deep ice', 'C2', -14.5), ('Guard', 'A-1', -12), ('Outer run', 'E1', -7))
DARK = (('E2', -19), ('A-2', -21), ('C3', -23))
RINGS = (picture.QUARTER + 0.08,) * 3


def asked(music, touch):
    start = says('use', 1)
    for k, (note, late) in enumerate(ASKED):
        at, side = start + EIGHTH * late, -0.3 + 0.1 * k
        music.play('pluck', note, at, -15, side, 0.5, 'clear', 0, seconds=1.2)
        music.play('marimba', note, at, -18, side, 0.4, 'clear', 0, seconds=0.9)
    music.bow('F#5', start + EIGHTH * 8, ((0, 0), (0.25, 1), (0.7, 0)), -30, 0.3, 'violin', 2, 'far', shake=6)


def laid_out(music, touch):
    for k, (job, at) in enumerate(zip(picture.ROW, picture.PLATES)):
        side = picture.PLACES[job]
        touch.sound(made.slid_out(k % 3), at - picture.SLIDES, -24, side, 'touch')
        music.play('marimba', NOTES[job], at, -15, side, 0.5, 'near', 0, seconds=0.9)
        music.play('pluck', NOTES[job], at, -18, side, 0.4, 'near', 0, seconds=0.9)


def earning(music, touch):
    end = picture.RISES[-1] + picture.RISEN
    for k, (at, (job, root, level), long) in enumerate(zip(picture.RISES, EARNING, (*RINGS, 0.85))):
        note, side = NOTES[job], picture.PLACES[job] / 2
        touch.sound(stone.dragged(picture.RISEN, 0.35, k), at, level - 7, side, 'touch')
        music.play('drum', root, at, level + 1, hard=0.4, room='deep', loose=0, life=0.4, seconds=long)
        music.play('piano', root, at, level + 2, 0, 0.7, 'near', 0, seconds=long)
        for kind, hz, loud in (('piano', pitch(note), -3), ('piano', pitch(note) / 2, -3), ('marimba', pitch(note), -5)):
            music.play(kind, hz, at, level + loud, side, 0.7, 'near', 0, seconds=0.8)
        music.bow(note, at, ((0, 0), (0.1, 0.35), (end - at, 1), (end - at + 0.35, 0)), -19, side, 'violin', 6, 'hall', shake=12)


def losing(music, touch):
    for at, (job, below, level), long in zip(picture.SINKS, LOSING, (*RINGS, 0.6)):
        side, hangs = picture.PLACES[job] / 2, at + picture.FALLEN
        music.desk.add('near', made.gliding(pitch(NOTES[job]), pitch(below), picture.FALLEN), at, level - 3, side)
        music.play('drum', below, hangs, level + 3, hard=0.3, room='deep', loose=0, life=0.9, seconds=long)
        music.play('piano', below, hangs, level, side, 0.6, 'near', 0, seconds=long)
        touch.sound(made.laid_down(), hangs, level - 8, side, 'touch')
    for note, level in DARK:
        music.bow(note, hangs - 0.02, ((0, 0), (0.05, 1), (0.28, 0.7), (0.62, 0)), level + 2, 0, 'cello', 5, 'deep', shake=5)


def play(music, touch):
    for scene in (asked, laid_out, earning, losing):
        scene(music, touch)
