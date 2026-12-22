import numpy as np

import made
import picture
from basics import samples, smooth
from harmony import pitch
from jobs import NOTES

CROWDS = ((picture.TO_FREIGHT, 'Freight', 0.2, 0), (picture.TO_EXCHANGE, 'Exchange', -0.5, -1))
GUARDED = (('Freight', 'A-4', 'G4'), ('Exchange', 'A-5', 'D6'))
SAGS = ((0.0, 'E', -20), (0.5, 'D#', -21))
CLOSED = (('Vega', 'D3', -20), ('Outer run', 'D2', -17))
ROOM = (('Freight', 'A4'), ('Exchange', 'E+5'))
LIFT = ('D5', 'A5', 'D6', 'E+6', 'A6', 'D7')
STEPS = ('B1', 'E2', 'A1', 'D2')
PULSE = 5 * picture.TICK


def escorted(music, touch):
    for job, leaves, arrives in GUARDED:
        start, end = picture.ESCORTS[job]
        along = smooth(np.linspace(0, 1, samples(end - start)))
        line = pitch(leaves) * (pitch(arrives) / pitch(leaves)) ** along
        touch.moving(made.climbing(line, 11, 1), start, -22, (picture.PLACES['Guard'], picture.PLACES[job]), along, 'touch')
        music.play('glass', pitch(NOTES[job]) * 2, end, -25, picture.PLACES[job] / 2, 0.3, 'light', 0, seconds=0.9)


def red(music, touch):
    for late, step, level in SAGS:
        for octave, job, lower in ((3, 'Vega', 2), (2, 'Outer run', 0)):
            at, side = picture.RED + late, picture.PLACES[job] / 2
            music.play('piano', f'{step}{octave}', at, level - lower, side, 0.2, 'near', 0, seconds=0.52)
            music.bow(f'{step}{octave}', at, ((0, 0), (0.12, 1), (0.34, 0.7), (0.52, 0)), level - lower - 2, side, 'cello', 3, 'near', shake=4)


def shutting(music, touch):
    for end, (job, note, level) in zip(picture.SHUTS, CLOSED):
        side = picture.PLACES[job] / 2
        touch.sound(made.paper(4), end - 0.29, level - 4, side, 'touch')
        touch.sound(made.laid_down(), end, level - 1, side, 'touch')
        music.play('piano', note, end, level, side, 0.2, 'near', 0, seconds=0.45)
        music.play('drum', note, end, level, side, 0.2, 'deep', 0, life=0.3, seconds=0.5)


def outlined(music, touch):
    start, end = picture.OUTLINES
    for (job, note), at in zip(ROOM, (start, start + 0.15)):
        side, asks = picture.PLACES[job], ((0, 0), (0.1, 0.7), (end - at, 1), (end - at + 0.15, 0.7), (end - at + 0.5, 0))
        music.play('marimba', note, at, -25, side, 0.1, 'glow', 0, seconds=0.4)
        music.blow(note, at, asks, -17.5, side, 'glow', air=0.7)


def lifting(music, touch):
    for k, note in enumerate(LIFT):
        side = 0.7 - 0.16 * k
        music.play('tile', note, picture.LAUNCH + 0.02 + picture.TICK / 2 * k, -31 + 0.5 * k, side, 0.3, 'clear', 0)


def landing(music, touch):
    for crowds, job, side, lower in CROWDS:
        for at, along, early in picture.landings(crowds):
            note, level = NOTES[job], -24 + 12 * along + lower
            music.play('tile', note, at, level - 3 * early, side, 0.3 + 0.5 * along, 'near', 0)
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


def play(music, touch):
    for scene in (escorted, red, shutting, outlined, lifting, landing, walking):
        scene(music, touch)
