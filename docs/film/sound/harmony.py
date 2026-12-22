import re

HOME = 196.0
STEPS = {'G': 1, 'A-': 10 / 9, 'A': 9 / 8, 'Bb': 6 / 5, 'B': 5 / 4, 'C': 4 / 3, 'D': 3 / 2, 'D#': 25 / 16, 'E': 5 / 3, 'E+': 27 / 16,
         'F': 7 / 4, 'F#': 15 / 8}
LETTERS = {'G': 'G', 'A': 'A', 'I': 'B', 'P': 'B'}
NAME = 'GAIAP'
THEME = [LETTERS[letter] for letter in NAME]
UNFINISHED = [f'{note}4' for note in THEME[:-1]]


def pitch(name):
    letter, octave = re.fullmatch(r'([A-G][b#+-]?)(\d)', name).groups()
    height = int(octave) - 3 - (letter[0] in 'CDEF')
    return HOME * STEPS[letter] * 2.0 ** height


def pitches(names):
    return [pitch(name) for name in names.split()]


def overtone(k):
    return HOME / 4 * k


def bent(hz, cents):
    return hz * 2 ** (cents / 1200)


CHORDS = {
    'G': 'G4 A4 B4 D5 G5 A5',
    'C': 'G4 C5 D5 E5 G5 B5',
    'D': 'A4 D5 E+5 F#5 A5 D6',
    'D/F#': 'A4 D5 E+5 F#5 A5 D6',
    'Dsus': 'A4 C5 D5 G5 A5 D6',
    'Em': 'G4 B4 D5 E5 F#5 B5',
    'Am': 'G4 A-4 C5 E5 G5 A-5',
}
GROUND = {'G': 'G', 'C': 'C', 'D': 'D', 'D/F#': 'F#', 'Dsus': 'D', 'Em': 'E', 'Am': 'A-'}


def chord(name, octave=0):
    return [hz * 2.0 ** octave for hz in pitches(CHORDS[name])]


def ground(name, octave=1):
    return pitch(f'{GROUND[name]}{octave}')
