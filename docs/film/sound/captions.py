import json
import sys
from pathlib import Path

from clock import CUES, LENGTH, spoken

WIDTH = 42
SHORTEST, LINGER = 0.85, 0.6
WEAK = {'a', 'and', 'can', 'do', 'does', 'had', 'has', 'in', 'is', 'just', 'must', 'not', 'of', 'on', 'one', 'the', 'to', 'what', 'you'}


def grouped(phrases):
    groups = [[phrases[0]]]
    for phrase in phrases[1:]:
        if phrase['start'] - groups[-1][0]['start'] < SHORTEST:
            groups[-1].append(phrase)
        else:
            groups.append([phrase])
    return groups


def broken(text):
    if len(text) <= WIDTH:
        return text
    spots = [i for i, letter in enumerate(text) if letter == ' ']
    spot = min(spots, key=lambda i: abs(2 * i - len(text)) + 12 * (text[:i].split()[-1].lower() in WEAK))
    return f'{text[:spot]}\n{text[spot + 1:]}'


def spans():
    groups = [group for name in CUES for group in grouped(spoken(name))]
    starts = [group[0]['start'] for group in groups]
    for group, start, following in zip(groups, starts, starts[1:] + [float('inf')]):
        yield start, min(group[-1]['end'] + LINGER, following), broken(' '.join(phrase['text'] for phrase in group))


def stamp(seconds):
    minutes, rest = divmod(round(seconds * 1000), 60000)
    return f'00:{minutes:02}:{rest // 1000:02}.{rest % 1000:03}'


def track():
    return 'WEBVTT\n' + ''.join(f'\n{stamp(start)} --> {stamp(end)}\n{text}\n' for start, end, text in spans())


def script():
    rows = ''.join(f'  {json.dumps([round(start, 3), round(end, 3), text])},\n' for start, end, text in spans())
    return f'G.film = {{ length: {LENGTH} }}\nG.film.words = [\n{rows}]\n'


if __name__ == '__main__':
    path = Path(sys.argv[1])
    path.write_text(track() if path.suffix == '.vtt' else script())
