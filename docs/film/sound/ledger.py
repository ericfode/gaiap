import re
from pathlib import Path

FACTION = (Path(__file__).resolve().parents[1] / 'source' / 'faction.js').read_text()
NAMED = r"name: '([\w ]+)'"
ROUTES = {name: int(returned) - int(spent) for name, spent, returned in re.findall(NAMED + r', spent: (\d+), returned: (\d+)', FACTION)}
WRECKS = {name: sum(map(int, lost.split(','))) for name, lost in re.findall(NAMED + r', ships: \d+, wrecks: \[([\d, ]+)\]', FACTION)}
EACH = {name: int(each) for name, each in re.findall(NAMED + r', ships: \d+, each: (\d+)', FACTION)}
UNKNOWN = int(re.search(r'unknown: (\d+)', FACTION)[1])


def result(job):
    return ROUTES.get(job, 0) - WRECKS.get(job, 0)
