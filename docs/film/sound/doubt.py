import made
import picture
from basics import chance
from clock import EIGHTH, says
from harmony import UNFINISHED, pitch, pitches

STEP = 2 * EIGHTH
ANSWERED = ('G4', 'A4', 'Bb4', 'A4')
NIGHT = (('A-2', 88.7, 91.0, -26), ('E3', 88.9, 91.0, -28), ('C4', 89.1, 91.0, -30),
         ('C3', 91.0, 92.6, -26), ('G3', 91.0, 92.6, -28), ('E4', 91.0, 92.6, -30),
         ('D3', 92.6, 95.3, -25), ('A3', 92.6, 95.3, -27), ('G4', 92.6, 94.1, -30), ('F#4', 94.1, 95.3, -27), ('D5', 94.1, 95.3, -28))


def told(music, touch):
    start = picture.FORGED + 0.26 - 6 * STEP
    for k, note in enumerate(UNFINISHED * 2):
        music.play('pluck', note, start + STEP * k, -18 - 2 * (k > 5), -0.7, 0.4)
        music.play('piano', note, start + STEP * k, -23 - 2 * (k > 5), -0.6, 0.1)
    for k, note in enumerate(ANSWERED):
        music.play('pluck', note, start + STEP * (4 + k), -18, 0.7, 0.4)
        music.play('piano', note, start + STEP * (4 + k), -22, 0.6, 0.1)
    music.bow('D3', start - 0.6, ((0, 0), (1.2, 0.8), (3.6, 1), (5.0, 0)), -30, 0, 'cello', 3, 'far', shake=5)
    for note, side in (('B4', -0.75), ('Bb4', 0.75)):
        music.bow(note, start + STEP * 6, ((0, 0), (0.25, 0.8), (0.9, 1), (1.6, 0)), -25, side, 'violin', 2, 'hall', shake=4)
    touch.sound(made.paper(3), picture.FORGED - 0.12, -25, 0.3, 'touch')


def night(music, touch):
    for note, start, end, level in NIGHT:
        long = end - start
        music.bow(note, start, ((0, 0), (0.5, 0.8), (long, 1), (long + 0.45, 0)), level, 0, 'cello' if note[-1] < '4' else 'violin', 5, 'far', shake=10)
    for k in range(13):
        at = 89.3 + STEP * k
        steps = 'E4 A-3 G4 C4' if at < 91.0 else 'E4 G3 G4 C4' if at < 92.6 else 'G4 A3 D4 A3' if at < 94.1 else 'F#4 A3 D4 A3'
        music.play('piano', steps.split()[k % 4], at, -28, 0.4 * (-1) ** k, 0.1, 'far')


def windows(music, touch):
    rng = chance('windows')
    high = pitches('D6 E6 G6 A6 D7 E7')
    for (start, long, count), side, level in zip(picture.WINDOWS[:2], (0.0, -0.55), (-37, -40)):
        for i in range(count):
            at = start + (i / count) ** 1.6 * long
            touch.sound(made.window(high[rng.integers(0, 6)], i % 3), at, level - 5 * rng.uniform(0, 1), side + rng.uniform(-0.3, 0.3), 'touch')


def trades(music, touch):
    for k in range(6):
        at = says('public', 1) + EIGHTH * k * 1.02
        for side in (-0.6, 0.6):
            note = 'D5' if (k % 2 == 0) == (side < 0) else 'G5'
            music.play('pluck', note, at, -21 - 0.7 * k, side, 0.5)


def roster(music, touch):
    for k in range(7):
        music.play('marimba', 'A4', says('public', 2) + EIGHTH / 2 * k, -21, -0.6 + 0.08 * k, 0.4)


def battles(music, touch):
    for i, level in enumerate((-15, -22, -17, -20)):
        music.play('drum', 55.0, says('public', 3) + (i / 4) ** 1.6 * 0.3 + 0.05 * i, level, 0.6, 0.6, 'far', life=1.0)


def anyone(music, touch):
    for k, note in enumerate(('D4', 'F#4', 'A4', 'D5', 'E+5', 'A5')):
        music.play('piano', note, says('public', 4) + 0.03 * k, -22, 0.2 * (k - 2.5), 0.3)
        music.play('glass', pitch(note) * 2, says('public', 4) + 0.03 * k + 0.1, -30, 0.3 * (k - 2.5), 0.4, 'light')


def play(music, touch):
    for scene in (told, night, windows, trades, roster, battles, anyone):
        scene(music, touch)
