import made
import picture
import train
from basics import samples, smooth, times
from clock import BAR, EIGHTH, bar, says
from harmony import pitch

BARS = {12: 'C', 13: 'C', 14: 'Am', 15: 'Em', 16: 'Em'}
FATES = (('F5', 0.9, 70.45), ('D6', 0.5, 70.62), ('E4', 0.1, 70.80), ('A4', -0.26, 71.02), ('B4', -0.6, 71.34))
ROOTS = {'C': ('C2', 'G3', 'E4'), 'Am': ('A-1', 'E3', 'C4'), 'Em': ('E2', 'B2', 'G3')}


def apart(music, touch):
    for note, side, at in FATES:
        for k in range(3):
            music.play('pluck', note, at + 0.11 * k, -18 - 4 * k, side, 0.6)
        music.play('glass', pitch(note) * 2, at + 0.02, -27, side, 0.4, 'light')
        touch.sound(made.falling_in(0.5), at, -29, side, 'touch')


def under(music, touch):
    for n, name in BARS.items():
        root, fifth, third = ROOTS[name]
        long = BAR if n < 16 else 0.6
        music.bow(root, bar(n), ((0, 0), (0.3, 0.8), (long, 0.8), (long + 0.4, 0)), -18, 0, 'cello', 5, shake=8)
        music.bow(third, bar(n), ((0, 0), (0.5, 0.8), (long, 0.8), (long + 0.4, 0)), -26, 0.3, 'violin', 6, shake=12)
        for eighth in range(8 if n < 15 else 0):
            music.play('piano', fifth, bar(n, eighth), -25 - 3 * (eighth % 2), -0.3, 0.2, seconds=1.0)
            music.play('marimba', third, bar(n, eighth), -27 - 2 * (eighth % 3 > 0), 0.3, 0.3, seconds=1.0)


def wheels(music, touch):
    first, last = picture.SPLIT[0] + 0.1, says('route')
    along = times(samples(last - first)) / (last - first)
    touch.sound(train.riding(train.bogies(first, last), smooth(along * 8) * smooth((1 - along) * 4), 3), first, -17, 0, 'rail')


def more(music, touch):
    for k, note in enumerate(('G4', 'A4', 'B4')):
        at = says('gone', 1) - 0.1 + EIGHTH * k
        music.play('pluck', note, at, -14 - 2 * k, -0.35 - 0.2 * k, 0.6)
        music.play('marimba', note, at, -16 - 2 * k, -0.35 - 0.2 * k, 0.5)
    for k, note in enumerate(('G4', 'A4', 'B4', 'D5', 'G5')):
        at = says('gone', 1) - 0.1 + EIGHTH * (3 + k * 0.75)
        for kind, lift, level in (('pluck', 1, -15), ('marimba', 1, -14), ('glass', 2, -24)):
            music.play(kind, pitch(note) * lift, at, level + k, 0.75 - 0.15 * k, 0.6)


def less(music, touch):
    for k, note in enumerate(('D5', 'B4', 'A-4', 'G4', 'E4')):
        at = says('gone', 2) - 0.1 + EIGHTH * k * 0.75
        music.play('pluck', note, at, -13 - 1.5 * k, -0.3 - 0.12 * k, 0.6)
        music.play('marimba', note, at, -15 - 1.5 * k, -0.3 - 0.12 * k, 0.5)
    for k, note in enumerate(('A-3', 'E3')):
        music.play('marimba', note, says('gone', 2) + EIGHTH * (4.2 + 1.3 * k), -16 - 4 * k, 0.6, 0.3)


def nine_out(music, touch):
    for k in range(9):
        at, far = picture.OUT[0] + EIGHTH * k, k / 8
        for note, level in (('E2', -15), ('E3', -18), ('B3', -21)):
            music.play('piano', note, at, level - 7 * far, -0.2 + 1.1 * far, 0.6, 'hall' if far < 0.6 else 'far')
        music.play('marimba', 'E3', at, -19 - 6 * far, -0.2 + 1.1 * far, 0.6)
        touch.sound(made.burn(k % 4), at, -18 - 6 * far, -0.2 + 1.1 * far, 'rail')


def six_home(music, touch):
    start = says('route', 1)
    for k in range(6):
        at, near = start + EIGHTH * k, k / 5
        for kind, note, level in (('marimba', 'B3', -18), ('pluck', 'B4', -20), ('piano', 'G4', -22)):
            music.play(kind, note, at, level + 3 * near, 0.9 - 0.7 * near, 0.5)
    for root, at in (('E2', start), ('D#2', start + 4 * EIGHTH), ('D2', start + 7 * EIGHTH)):
        music.bow(root, at, ((0, 0), (0.12, 1), (4 * EIGHTH, 0.8), (4 * EIGHTH + 0.3, 0)), -19, 0, 'cello', 5, shake=6)
    touch.sound(made.sand(2.2), picture.SAND[0], -15, 0.35, 'touch')
    for k, note in enumerate(('B5', 'G5', 'E5', 'D5', 'B4', 'G4', 'E4', 'D4', 'B3')):
        music.play('glass', note, picture.SAND[0] + 0.05 + 0.13 * k + 0.012 * k * k, -27 - 1.3 * k, 0.5 - 0.04 * k, 0.3, 'light')


def one_page(music, touch):
    chords = ((79.95, 'A-2 E3 C4 G4', 1.2, 0.9), (81.05, 'D3 A3 C4 F#4', 1.2, 0.55), (82.2, 'B2 G3 D4 G4', 1.15, 0.25))
    for at, notes, long, wide in chords:
        for k, note in enumerate(notes.split()):
            side = wide * (-0.8, -0.3, 0.3, 0.8)[k]
            music.bow(note, at, ((0, 0), (0.3, 0.9), (long, 0.8), (long + 0.35, 0)), -20 - k, side, 'cello' if k < 2 else 'violin', 6, shake=11)
            for beat in range(int(long / (2 * EIGHTH))):
                music.play('piano', note, at + 2 * EIGHTH * beat, -24 - k, side, 0.2, seconds=1.4)
    for start, end in picture.FOLDS:
        touch.sound(made.paper(int(start)), start + 0.28, -18, 0.2, 'touch')
        touch.sound(made.laid_down(), end - 0.12, -21, 0, 'touch')
    for k, note in enumerate(('C3', 'G3', 'E4', 'G4', 'B4')):
        music.play('piano', note, picture.FOLDS[1][1] + 0.05 + 0.03 * k, -16 - (k == 0), 0.0, 0.2, 'near', seconds=4.0)


def play(music, touch):
    for scene in (apart, under, wheels, more, less, nine_out, six_home, one_page):
        scene(music, touch)
