import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import median_filter
from scipy.signal import oaconvolve, resample_poly

import picture
from basics import RATE, band, decibels, high, samples, times
from clock import EIGHTH, HUSH, LENGTH, STRUCK, bar, says
from files import opened
from harmony import pitch
from loudness import curve, integrated, limited, true_peak
from voice import phrases

STEMS = ('voice', 'music', 'effects')
CHORDS = {
    'one credit': (picture.BORN + 0.1, 'G3 G4'),
    'the hit': (STRUCK + 0.02, 'D3 G3 B3'),
    'after the hit': (bar(1) + 0.05, 'G3 E4 G4'),
    'tower tops': (picture.TOPS_MEET + 0.1, 'G2 G3 D4 G4'),
    'made eighteen': (says('twins', 3) + 0.05, 'C2 G2'),
    'lost two': (says('twins', 4) + 0.05, 'B2'),
    'told whole': (picture.TOMORROW + 0.75 + 4 * EIGHTH + 0.05, 'G2 G3'),
    'last credit': (picture.REST + 0.1, 'G3 G4'),
}


def cut(x, start, end):
    return x[:, samples(start):samples(end)]


def power(x):
    return float(np.mean(x ** 2)) + 1e-15


def lead(voice, bed):
    voice, bed = band(voice, 300, 4000, 4), band(bed, 300, 4000, 4)
    return min(10 * np.log10(power(cut(voice, *spoken)) / power(cut(bed, *spoken))) for spoken in phrases())


def clicks(x):
    frame = RATE // 1000
    sharp = np.abs(high(high(x, 17000, 6), 17000, 6))
    level = decibels(sharp[:, :sharp.shape[1] // frame * frame].reshape(2, -1, frame).max((0, 2)))
    return int(np.sum((level > -65) & (level - median_filter(level, 61) > 24)))


def lost_in_mono(x):
    return integrated(x) - integrated(np.broadcast_to(x.mean(0), x.shape))


def likeness(part, ahead):
    n = 2 ** int(np.ceil(np.log2(len(part) + len(ahead))))
    match = np.fft.irfft(np.fft.rfft(ahead, n) * np.conj(np.fft.rfft(part, n)), n)[:len(ahead) - len(part) + 1]
    energy = np.concatenate([[0.0], np.cumsum(ahead ** 2)])
    there = energy[len(part):] - energy[:-len(part)]
    return match / np.sqrt(np.sum(part ** 2) * np.maximum(there, 1e-9) + 1e-12)


def repeated(music, long=8.0, rate=4000):
    x = resample_poly(music.mean(0), 1, RATE // rate)
    size, step, soonest = int(long * rate), 2 * rate, rate // 5
    starts = range(0, len(x) - 2 * size, step)
    return max(float(likeness(x[start:start + size], x[start:start + 4 * size])[soonest:].max()) for start in starts)


def strayed(x, at, hz, long=0.8, shade=0.2):
    part = cut(x, at, at + long)
    still = oaconvolve(part * np.exp(-2j * np.pi * hz * times(part.shape[1])), np.hanning(samples(shade))[None], 'valid', axes=1)
    turn = np.angle(np.sum(still[:, 1:] * np.conj(still[:, :-1])))
    return 1200 * np.log2(1 + turn * RATE / (2 * np.pi * hz))


def off_pitch(music):
    return max(abs(strayed(music, at, pitch(note))) for at, notes in CHORDS.values() for note in notes.split())


def loudest(x, start, end):
    return float(curve(cut(x, start, end), 0.4, 0.02)[1].max())


def measured(mix, stems):
    voice, music, effects = stems
    bed = music + effects
    peak = lambda x: float(decibels(np.abs(x).max()))
    others = max(loudest(bed, 0, 48.5), loudest(bed, 50.5, LENGTH))
    return (
        ('samples', mix.shape[1], lambda n: n == samples(LENGTH)),
        ('loudness, LUFS', integrated(mix), lambda loud: abs(loud + 16) < 0.1),
        ('true peak, dBTP', float(decibels(true_peak(mix))), lambda top: top < -1),
        ('limited sum of the stems against the mix, dB', peak(limited(voice + bed)[0] - mix), lambda gap: gap < -100),
        ('highest stem peak, dB', max(map(peak, stems)), lambda top: top < 0),
        ('constant offset, dB', peak(mix.mean(1)), lambda offset: offset < -80),
        ('clicks', clicks(mix), lambda count: count == 0),
        ('lost in mono, dB', lost_in_mono(mix), lambda lost: lost < 1.5),
        ('least speech above the rest, dB', lead(voice, bed), lambda ratio: ratio >= 12),
        ('silence after the short day, LUFS', loudest(mix, 32.2, 33.4), lambda loud: loud < -60),
        ('silence before the hit, dB', peak(cut(mix, HUSH + 0.005, STRUCK - 0.012)), lambda top: top < -50),
        ('hit above every other moment, dB', loudest(bed, 49, 50.2) - others, lambda ahead: ahead > 0),
        ('likeness of any eight seconds to what follows', repeated(music), lambda like: like < 0.9),
        ('furthest chord note from its pitch, cents', off_pitch(music), lambda cents: cents < 8),
        ('last fifth of a second, dB', peak(mix[:, -samples(0.2):]), lambda top: top < -60),
    )


def main(folder):
    stems = [opened(folder / 'stems' / f'{name}.wav')[0] for name in STEMS]
    failed = 0
    for name, value, wanted in measured(opened(folder / 'sound.wav')[0], stems):
        failed += not wanted(value)
        print(f'{"good" if wanted(value) else "BAD":5}{value:12.7g}  {name}')
    sys.exit(failed)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
