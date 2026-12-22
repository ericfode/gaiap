import sys
from pathlib import Path

import numpy as np
from kokoro_onnx import Kokoro

from clock import CUES
from files import kept

SPELLED = {
    'water': 'sˈʌmbɑːdi dʒˈʌst spˈɛnt ɪt ˌɔn ɐ ɡlˈæs ʌv wˈɔːɾɚ.',
    'till': 'ɪt lˈændz ˌɪːn ɐ spˈeɪs stˈeɪʃᵊnz tˈɪl, wɪð fˈɪfti wˈʌn ˈʌðɚz.',
    'siding': 'nˈʌθɪŋ ɐpˈɪɹz fɹʌm nˈoʊwɛɹ. nˈʌθɪŋ kwˈaɪətli vˈænɪʃᵻz. '
              'ænd wʌt nˈoʊbɑːdi kæn ɛksplˈeɪn wˈeɪts ˌɔn ɐ sˈaːɪdɪŋ, ɪn plˈeɪn sˈaɪt.',
    'route': 'ðɪs ɹˈuːt bˈɜːnd nˈaɪn θˈaʊzənd ɪn fjˈuːəl, ænd bɹˈɔːt hˈoʊm sˈɪks.',
    'twins': 'hˈɪɹ ɑːɹ tˈuː fˈækʃənz. fɹʌmðə stɹˈiːt, ðeɪ ɑːɹ aɪdˈɛntɪkəl. wˈʌn ʌv ðˌɛm mˌeɪd ˌeɪtˈiːn. '
             'ðɪ ˈʌðɚ lˈɔst tˈuː. nˈoʊbɑːdi aʊtsˈaɪd kæn tˈɛl wˈɪtʃ.',
}
VOICE, PACE = 'af_heart', 0.95


def loud_frames(sound, frame):
    count = len(sound) // frame
    level = np.sqrt((sound[:count * frame] ** 2).reshape(count, frame).mean(1))
    return level > max(0.004, level.max() * 0.05)


def pauses(loud):
    turns = np.flatnonzero(np.diff(loud.astype(int)))
    return [(a + 1, b + 1) for a, b in zip(turns, turns[1:]) if not loud[a + 1]]


def phrases_of(sound, rate, count):
    frame = rate // 100
    loud = loud_frames(sound, frame)
    first, last = np.flatnonzero(loud)[[0, -1]]
    rests = sorted(sorted(pauses(loud), key=lambda rest: rest[0] - rest[1])[:count - 1])
    starts = [first] + [end for _, end in rests]
    ends = [start for start, _ in rests] + [last + 1]
    return [(start * frame, end * frame) for start, end in zip(starts, ends)]


def eased(piece, rise):
    along = np.arange(len(piece))
    return piece * np.minimum(1, np.minimum(along, along[::-1]) / rise)


def laid_out(sound, rate, cue):
    out = np.zeros(int(round((cue['end'] - cue['start']) * rate)))
    lead, tail = rate // 100, rate // 25
    for (start, end), phrase in zip(phrases_of(sound, rate, len(cue['phrases'])), cue['phrases']):
        first = max(0, start - lead)
        spot = int(round((phrase['start'] - cue['start']) * rate)) - (start - first)
        piece = eased(sound[first:end + tail], lead)[:len(out) - spot]
        out[spot:spot + len(piece)] += piece
    return out


def read_out(reader, name, cue):
    if name not in SPELLED:
        return reader.create(cue['text'], voice=VOICE, speed=PACE, lang='en-us')
    sound, rate = reader.create(SPELLED[name], voice=VOICE, speed=PACE, lang='en-us', is_phonemes=True)
    return laid_out(sound, rate, cue), rate


def main(models, folder):
    reader = Kokoro(str(models / 'kokoro.onnx'), str(models / 'voices.bin'))
    folder.mkdir(parents=True, exist_ok=True)
    for name, cue in CUES.items():
        kept(folder / f'{name}.wav', *read_out(reader, name, cue))


if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]))
