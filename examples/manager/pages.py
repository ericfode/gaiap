"""Write every finished page of this folder, and the one that the guide shows: python3 examples/manager/pages.py PROGRAM"""

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import faction
import pilot

HERE = Path(__file__).resolve().parent
EXAMPLES, GUIDE = HERE.parent, HERE.parents[1] / "docs" / "report.md"


def loaded(path):
    text = path.read_text()
    return [json.loads(line) for line in text.splitlines()] if path.suffix == ".ndjson" else json.loads(text)


def laid(node, room=300, pad=""):
    text = json.dumps(node, ensure_ascii=False, separators=(",", ":"))
    if len(pad) + len(text) <= room or not isinstance(node, (dict, list)) or not node:
        return text
    more = pad + " "
    parts = [f"{json.dumps(key)}:{laid(value, room, more)}" for key, value in node.items()] if isinstance(node, dict) else [laid(value, room, more) for value in node]
    return "{["[isinstance(node, list)] + "\n" + ",\n".join(more + part for part in parts) + "\n" + pad + "}]"[isinstance(node, list)]


class Desk:
    def __init__(self, program, folder):
        self.program, self.folder = Path(program).resolve(), Path(folder)

    def run(self, *words):
        return subprocess.run([self.program, *map(str, words)], text=True, capture_output=True)

    def told(self, *words):
        done = self.run(*words)
        if done.returncode:
            raise AssertionError(f"{words}: {done.stderr}")
        return done.stdout

    def booked(self, name, events, policy):
        folder = self.folder / name
        folder.mkdir(parents=True, exist_ok=True)
        if not isinstance(events, Path):
            (folder / "events.ndjson").write_text("".join(json.dumps(event) + "\n" for event in events))
            events = folder / "events.ndjson"
        (folder / "policy.json").write_text(json.dumps(policy))
        (folder / "journal.ndjson").write_text(self.told("book", events, folder / "policy.json"))
        return folder / "journal.ndjson", folder / "policy.json"

    def page(self, books, *words):
        return json.loads(self.told("report", *books, *words))

    def brief(self, books):
        return self.told("report", *books, "--brief")


def finished(desk):
    plates, lantern = EXAMPLES / "plates", EXAMPLES / "lantern"
    books = {f"plates/week-{number}": desk.booked(f"finished/week-{number}", plates / "events.ndjson", loaded(plates / f"week-{number}.policy.json")) for number in (1, 2, 3, 4)}
    books["lantern/report"] = desk.booked("finished/lantern", lantern / "events.ndjson", loaded(lantern / "policy.json"))
    books["pilot/report"] = desk.booked("finished/pilot", pilot.events(), pilot.policy())
    books["faction/report"] = desk.booked("finished/faction", faction.Week().write(), faction.policy())
    out = {HERE / name: text for name, text in {**faction.files(), **pilot.files()}.items()}
    for name, own in books.items():
        out[HERE / f"{name}.json"] = laid(desk.page(own, *(["--rows", "all"] if name.startswith("faction") else []))) + "\n"
        out[HERE / f"{name}.txt"] = desk.brief(own)
    shown = f"```text\n{desk.brief(books['plates/week-1'])}```"
    return {**out, GUIDE: re.sub(r"```text\n.*?```", lambda _: shown, GUIDE.read_text(), count=1, flags=re.S)}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        for path, text in finished(Desk(sys.argv[1], folder)).items():
            path.parent.mkdir(exist_ok=True)
            path.write_text(text)
