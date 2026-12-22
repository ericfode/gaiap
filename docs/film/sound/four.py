import picture

SOLID = ('G2', 'D3', 'G3', 'B3', 'D4')
HOLLOW = (('G2 D3 B3', 0.4, -13), ('G4 B4 D5', 0.6, -11), ('G5 B5 D6', 0.8, -12), ('G6 B6 D7', 1.0, -16), ('A5 A6', 0.7, -16))


def this_week(music):
    for note in SOLID:
        for kind, lower in (('piano', 0), ('marimba', -3)):
            music.play(kind, note, picture.BLOCK, -10 + lower, 0, 0.6, 'dry', 0, seconds=0.4)


def opened(at):
    opens, leaves = picture.CROWN - at, picture.LEAVES - at
    return ((0, 0), (0.1, 0.3), (opens + 0.12, 0.3), (opens + 0.8, 0.85), (leaves, 1), (leaves + 0.5, 0))


def projected(music):
    for at, (notes, wide, level) in zip((*picture.STOREYS, picture.CROWN), HOLLOW):
        shape = opened(at)
        for k, note in enumerate(notes.split()):
            kind, shake = ('cello', 4) if note[-1] < '4' else ('violin', 8)
            music.play('piano', note, at, level - 1, wide * (k - 1), 0.6, 'hall', 0, seconds=shape[-1][0])
            music.play('marimba', note, at, level - 3, wide * (k - 1), 0.5, 'hall', 0, seconds=0.5)
            for side in (-wide, wide):
                music.bow(note, at, shape, level - 2, side, kind, 6, 'hall', shake=shake)


def ground(music):
    for at, level, long in ((picture.BLOCK, -8, 1.4), (picture.CROWN, -5, 2.0)):
        music.play('piano', 'G1', at, level, 0, 0.6, 'deep', 0, seconds=long)
        music.play('drum', 'G1', at, level, hard=0.4, room='deep', loose=0, life=0.5, seconds=1.0)
    music.swell(picture.CROWN - 1.1, ((0, 0), (0.7, 0.2), (1.1, 1), (1.4, 0.5), (2.2, 0)), -16)


def play(music, touch):
    for scene in (this_week, projected, ground):
        scene(music)
