import json
from pathlib import Path

TIMELINE = json.loads((Path(__file__).resolve().parents[1] / 'source' / 'timeline.json').read_text())
LENGTH = TIMELINE['length']
CUES = {cue['id']: cue for cue in TIMELINE['cues']}


LATE = {'rule': (0, 0.09, 0.04)}


def spoken(name):
    phrases = CUES[name]['phrases']
    waits = LATE.get(name, (0,) * len(phrases))
    return [{**phrase, 'start': phrase['start'] + wait, 'end': phrase['end'] + wait} for phrase, wait in zip(phrases, waits)]


def says(name, phrase=0):
    return CUES[name]['phrases'][phrase]['start']


def said(name, phrase=-1):
    return CUES[name]['phrases'][phrase]['end']


BAR = 1.765
EIGHTH = BAR / 8
SNAP = says('rule', 1)
STRUCK = SNAP - 0.04
HUSH = STRUCK - 0.1


def bar(n, eighths=0):
    return SNAP + n * BAR + eighths * EIGHTH


def bar_at(t):
    return int((t - SNAP + 1e-6) // BAR)
