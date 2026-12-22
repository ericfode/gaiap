import picture
from clock import says
from harmony import THEME, ground
from jobs import NOTES

OPEN = (('D3', 0, 'cello'), ('A3', -0.4, 'cello'), ('G4', 0.4, 'violin'), ('E5', -0.7, 'violin'), ('A5', 0.7, 'violin'))
INNER = {'C': 'C3 E3 C4 E4', 'D': 'D3 F#3 D4 F#4', 'Em': 'E3 G3 E4 G4', 'Dsus': 'D3 G3 C4 E4'}


def plain(music, at, long, name, tune, level=0.0):
    held = ((0, 0), (0.12, 0.6), (long * 0.6, 1), (long - 0.15, 0.6), (long, 0))
    music.play('piano', ground(name, 2), at, level - 11, 0, 0.6, 'near', 0, seconds=long + 0.08)
    for k, note in enumerate([*INNER[name].split(), f'{tune}4', f'{tune}5']):
        side = 0.16 * (k - 2.5)
        music.play('piano', note, at, level - 15, side, 0.5, 'hall', 0.001, seconds=long + 0.08)
        music.bow(note, at, held, level - 23, -side, 'cello' if note[-1] < '4' else 'violin', 6, 'hall', shake=12)


def posts(music, touch):
    for at, end, name, tune in zip(picture.POSTS, picture.POSTS[1:] + [says('all', 3)], ('C', 'D', 'Em'), THEME):
        plain(music, at, end - at, name, tune)


def asking(music, touch):
    start, end = picture.BEYOND
    plain(music, says('all', 3), 1.1, 'Dsus', THEME[3], -2)
    music.blow('A5', start, ((0, 0), (end - start, 1), (end - start + 0.3, 0.6), (2.3, 0)), -23, 0.4, 'far', air=0.3)
    for k, job in enumerate(('Exchange', 'Freight')):
        for kind, level in (('tile', -19), ('marimba', -18)):
            music.play(kind, NOTES[job], picture.NAMED + 2 * k * picture.TICK, level, 0.5, 0.5, 'near', 0, seconds=0.3)
    for note, level in (('D6', -14), ('A6', -20)):
        music.play('glass', note, end, level, 0.5, 0.3, 'light', 0, seconds=2.2)
    for note, side, kind in OPEN:
        music.bow(note, end, ((0, 0), (0.7, 1), (0.95, 0.8), (1.45, 0)), -14, side, kind, 6, 'hall', shake=10)


def play(music, touch):
    for scene in (posts, asking):
        scene(music, touch)
