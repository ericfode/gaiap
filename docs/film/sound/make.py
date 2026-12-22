import sys
from pathlib import Path

from files import saved
from loudness import limited
from mixing import blended, closed
from stage import SCENES, performed
from voice import narrated

STEMS = ('voice', 'music', 'effects')


def played():
    total = (0.0, 0.0, 0.0)
    for scene in SCENES:
        total = [so_far + closed(part, scene.__name__) for so_far, part in zip(total, performed(scene))]
    return total


def main(takes, folder):
    stems = blended(narrated(takes), *played())
    (folder / 'stems').mkdir(parents=True, exist_ok=True)
    for name, stem in zip(STEMS, stems):
        saved(folder / 'stems' / f'{name}.wav', stem)
    saved(folder / 'sound.wav', limited(sum(stems))[0])


if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]))
