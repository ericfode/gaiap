import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import median_filter
from scipy.signal import oaconvolve, resample_poly

import picture
from basics import RATE, band, decibels, high, low, samples, times
from clock import HUSH, LENGTH, STRUCK, bar
from files import opened
from harmony import pitch
from jobs import NOTES
from loudness import curve, integrated, limited, true_peak
from total import total_at
from voice import phrases

STEMS = ('voice', 'music', 'effects')
CHORDS = {
    'one credit': (picture.BORN + 0.1, 'G3 G4'),
    'the hit': (STRUCK + 0.02, 'D3 G3 B3'),
    'after the hit': (bar(1) + 0.05, 'G3 E4 G4'),
    'nobody can explain': (picture.PARKED + 0.05, 'F6'),
    'tower tops': (picture.TOPS_MEET + 0.1, 'G2 G3 D4 G4'),
    'still unexplained': (picture.UNEXPLAINED[1] + 0.01, 'F6'),
    'both stand': (picture.SLAB[1] + 0.1, 'C3 G3 E4'),
    'the empty outlines': (picture.OUTLINES[0] + 0.15, 'A4 E+5'),
    'four times': (picture.CROWN + 0.4, 'G2 D3 B4 G5 A5'),
    'held open': (picture.LEAVES - 0.9, 'G2 D3 B4 G5 A5'),
    'first quarter': (picture.GREEN[1] + 0.05, 'G2 G3'),
    'last credit': (picture.REST + 0.1, 'G3 G4'),
}
FALLS = [at + picture.FALLEN for at in picture.SINKS]
HITS = (*picture.PLATES, *picture.RISES, *FALLS, picture.UNEXPLAINED[1], picture.LIT, picture.WATER[0], *picture.SLAB,
        *(end for _, end in picture.ESCORTS.values()), picture.RED, *picture.SHUTS, picture.BLOCK, *picture.STOREYS, picture.CROWN,
        *picture.WHEEL, picture.GREEN[1], *picture.POSTS, *picture.BEYOND, *picture.WORDS, picture.REST)
CROWDS = (('Freight', picture.TO_FREIGHT), ('Exchange', picture.TO_EXCHANGE))
RESTS = (picture.LIT, picture.RED, picture.BLOCK, picture.WHEEL[0], picture.POSTS[0])
STILL = ((picture.UNEXPLAINED[1], picture.LIT), (picture.SLAB[1], picture.ESCORTS['Freight'][0]), (picture.LANDED, picture.BLOCK),
         (picture.CROWN, picture.LEAVES))
NEW = 83.7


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


def away(bed, at, reach=0.05, around=0.3, span=0.012):
    power = np.cumsum(np.sum(band(cut(bed, at - around, at + around), 200, 9000) ** 2, axis=0))
    spots, size = samples(around) + np.arange(-samples(reach), samples(reach)), samples(span)
    rise = (power[spots + size] - power[spots]) / (power[spots] - power[spots - size] + 1e-9)
    return abs(int(spots[np.argmax(rise)]) - samples(around)) / RATE


def landed(bed, job, crowds):
    note = pitch(NOTES[job])
    narrow = band(cut(bed, picture.LAUNCH, picture.BLOCK), note * 0.95, note * 1.055)
    level = np.convolve(np.sum(narrow ** 2, axis=0), np.ones(samples(0.006)) / samples(0.006), 'same')
    spots = [samples(at - picture.LAUNCH) for at, _, _ in picture.landings(crowds)]
    return sum(level[spot:spot + samples(0.018)].max() > 2 * level[spot - samples(0.008):spot + samples(0.001)].min() for spot in spots)


def stirred(bed, start, end, settle=0.08, span=0.02, faintest=-65):
    energy, size = np.cumsum(np.sum(band(cut(bed, start, end - span), 200, 9000) ** 2, axis=0)), samples(span)
    spots, floor = np.arange(samples(settle) + size, len(energy) - size, size // 4), size * 10 ** (faintest / 10)
    rise = (energy[spots + size] - energy[spots] + floor) / (energy[spots] - energy[spots - size] + floor)
    return float(decibels(np.sqrt(rise.max())))


def lowest(bed, at):
    part = cut(bed, at + 0.03, at + 0.25).mean(0)
    loud = np.abs(np.fft.rfft(part * np.hanning(len(part)), RATE))[30:200]
    tops = [hz for hz in range(1, len(loud) - 1) if loud[hz - 1] < loud[hz] >= loud[hz + 1] and loud[hz] > 0.3 * loud.max()]
    return 30 + tops[0]


def deeper(bed):
    roots = [lowest(bed, at) for at in FALLS]
    return sum(low < high for high, low in zip(roots, roots[1:]))


def let_go(bed):
    counts, after = band(cut(bed, *picture.UNEXPLAINED), 700, 3500, 4), band(cut(bed, picture.LIT - 0.7, picture.LIT - 0.1), 700, 3500, 4)
    return float(10 * np.log10(power(counts) / power(after)))


def hum(bed):
    return max(float(decibels(np.sqrt(power(low(cut(bed, at - 0.6, at - 0.02), 120, 4)[:, -samples(0.13):])))) for at in RESTS)


def jump(x):
    return float(np.abs(np.diff(x)).max())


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
        ('least speech above the rest, dB', lead(voice, bed), lambda ratio: ratio >= 13),
        ('silence after the short day, LUFS', loudest(mix, 32.2, 33.4), lambda loud: loud < -60),
        ('silence before the hit, dB', peak(cut(mix, HUSH + 0.005, STRUCK - 0.012)), lambda top: top < -50),
        ('hit above every other moment, dB', loudest(bed, 49, 50.2) - others, lambda ahead: ahead > 0),
        ('likeness of any eight seconds to what follows', repeated(music), lambda like: like < 0.9),
        ('furthest chord note from its pitch, cents', off_pitch(music), lambda cents: cents < 8),
        ('furthest hit from its moment in the picture, ms', 1000 * max(away(bed, at) for at in HITS), lambda late: late < 20),
        ('total at the end of the week, credits', total_at(picture.UNEXPLAINED[1]) / 100, lambda credits: credits == 34510.4),
        ('projected total, credits', total_at(picture.BLOCK) / 100, lambda credits: credits == 149372.65),
        ('total moved while the picture holds still, credits', max(abs(total_at(end) - total_at(start)) for start, end in STILL), lambda moved: moved == 0),
        ('ships heard landing', sum(landed(bed, *crowd) for crowd in CROWDS), lambda ships: ships == 64),
        ('sharpest rise while the picture holds still, dB', max(stirred(bed, *still) for still in STILL), lambda rise: rise < 3),
        ('lost jobs that fall deeper than the one before', deeper(bed), lambda count: count == 3),
        ('total while it counts above the stillness after it, dB', let_go(bed), lambda gap: gap > 15),
        ('low hum in the silences, dB', hum(bed), lambda left: left < -40),
        ('largest sample jump in the new half against the old, dB', float(decibels(jump(bed[:, samples(NEW):]) / jump(bed[:, :samples(NEW)]))), lambda over: over < 0),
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
