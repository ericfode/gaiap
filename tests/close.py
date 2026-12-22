"""Check gaiap close: python3 tests/close.py [path/to/gaiap] [--seeds N] [--only NAME]"""

import argparse
import collections
import copy
import json
import pathlib
import random
import re
import subprocess
import sys
import tempfile

import close_compared
import close_docs
import close_journals
import close_judgement
import close_schema
from close_journals import DAY
from close_listed import shortened
from close_reference import digest

ROOT = pathlib.Path(__file__).resolve().parent.parent
CASES = ROOT / "examples" / "close"
KEYS = {
    "position": ("line",), "performance": ("line",), "cash": ("activity", "line"), "equity": ("line",), "funds": ("fund", "place", "lot"),
    "resources": ("item", "place"), "custody": ("item", "place", "lot", "party"), "values": ("item",), "pools": ("place", "lot", "line"), "rates": ("place",), "jobs": ("lot",), "products": ("item",), "outcomes": ("purpose", "metric"),
    "purposes": ("id",), "places": ("id",), "parties": ("id",), "friends": ("kind", "party", "line", "item", "way", "place", "purpose"), "trust": ("party",), "dear": ("party", "line", "item", "place", "lot"), "favors": ("way", "item", "place", "purpose", "toFriend"), "effort": ("line", "unit"), "instruments": ("unit",),
    "open": ("kind", "line", "lot", "party"), "ageing": ("kind", "line", "unit"), "counts": ("unit", "place", "lot", "kept"), "public": ("metric", "subject"),
    "verdicts": ("id",), "late": ("verdict",), "doubts": ("kind", "place", "item", "purpose", "party", "lot", "earlier"), "things": ("id",), "shifts": ("verdict",), "takes": ("thing",), "hours": ("pilot",), "notes": ("kind", "side", "line", "subject"), "trial": ("account", "unit"),
    "checks": ("id",), "lines": ("section", "line"), "measures": ("measure",), "parts": ("part",), "sales": ("item",), "margin": ("item",), "stock": ("item",),
    "owes": ("line",), "inputs": ("item",), "unpaid": ("line", "place", "purpose"), "within": ("part",), "members": ("member",), "lists": ("about",)}
ONLY_THE_JOURNAL = re.compile("|".join((
    r"period/knownByMs", r"prior/\w+", r"rules/.*", r"cash/evidenced", r"doubts/(amount|inputs/units|lines/amount|merged|shifts/(fewer|low|more|stuck)|sinceMs)", r"dear/(above|count|written)", r"favors/unpriced/units", r"friends/(bought/(elsewhere|paid|priced|units)|sold/(cost|units))", r"jobs/(products/units|written)", r"late/before",
    r"(funds|liquidity)/lowest/\w+", r"lists/rules", r"notes/.*/(count|goods/\w+|leadMs|method|oldestMs|parties)",
    r"notes/(admitted-late|after-the-period|commitments|count|exposure|high-limit|insurance-claims|known-later|other-purpose|seen-and-not-said|suspected-repeat|without-wear)\|.*/(amount|of)",
    r"notes/(concentration\|revenue-by-place|prior-needs-restating\|verdict)/(amount|of)", r"notes/policy-change\|period-\w+/(amount|of|then|now)", r"notes/both-ways\|\w+/bought",
    r"notes/round-trip\|undone-after-the-end/paid", r"open/(dueMs|evidenceMs|renewed|sinceMs)", r"outcomes/(begunMs|claimed|claimedToDate|setMs|toDate)", r"performance/before",
    r"purposes/(case/(endsMs|fromFriends|goodsCost|goodsSales|holds|sales)|ceiling|committed|elsewhere|toDate/elsewhere)", r"rates/(atMs|fee|sold|tax)", r"resources/(evidenced|lowest/\w+)", r"resources/prior/\w+/(aside/\w+|closing|service|sold|unpriced)", r"values/(asks/(depth|price)|bids/depth|pools/written)", r"checks/.*")))


class Program:
    def __init__(self, path, folder, seeds):
        self.path, self.folder, self.seeds = path, pathlib.Path(folder), seeds

    def run(self, *args):
        return subprocess.run([self.path, "close", *map(str, args)], capture_output=True, text=True, cwd=ROOT)

    def close(self, *args):
        done = self.run(*args)
        assert done.returncode == 0, f"{' '.join(map(str, args))}: {done.stderr}"
        return done.stdout

    def save(self, name, content):
        path = self.folder / name
        path.write_text(content if isinstance(content, str) else json.dumps(content))
        return path

    def check(self, doc):
        done = self.run("--check", self.save("checked.json", doc))
        return json.loads(done.stdout) if done.returncode == 0 else {"holds": False, "status": "", "checks": [], "error": done.stderr}


def find(doc, path):
    here, name = doc, ""
    for part in path.split("/"):
        if isinstance(here, dict):
            here, name = here[part], part
        elif part.isdigit():
            if int(part) >= len(here):
                return None
            here = here[int(part)]
        else:
            wanted = part.split("|")
            rows = [row for row in here if ["-" if row[k] is None else str(row[k]) for k in KEYS[name]][:len(wanted)] == wanted]
            if not rows:
                return None
            assert len(rows) == 1, f"{path} names {len(rows)} rows"
            here = rows[0]
    return here


def told(compared):
    for path in sorted(CASES.glob("*/*expect.json")):
        expect = json.loads(path.read_text())
        if ("from" in expect) == compared:
            yield path, expect


def policy_of(path):
    return path.with_name(path.name.replace("expect", "policy"))


def case(name):
    name, _, part = name.partition("/")
    path = CASES / name
    journal, policy = next(iter(sorted(path.glob(f"{part}*.ndjson")))), sorted(path.glob(f"{part}*policy.json"))[-1]
    return journal.read_text(), json.loads(policy.read_text())


def mistakes(path, doc, values):
    for key, value in values.items():
        found = find(doc, key)
        if found != value:
            yield f"{path.relative_to(CASES)} {key}: by hand {value}, printed {found}"


def differences(mine, theirs, path=""):
    if isinstance(mine, dict) and isinstance(theirs, dict):
        for key in sorted(set(mine) | set(theirs)):
            yield from differences(mine.get(key, "absent"), theirs.get(key, "absent"), f"{path}/{key}")
    elif isinstance(mine, list) and isinstance(theirs, list) and len(mine) == len(theirs):
        for i, (a, b) in enumerate(zip(mine, theirs)):
            yield from differences(a, b, f"{path}/{i}")
    elif mine != theirs:
        yield f"{path}: expected {json.dumps(mine)[:300]}, printed {json.dumps(theirs)[:300]}"


def same(mine, theirs, where):
    wrong = list(differences(mine, theirs))
    assert not wrong, f"{where}\n" + "\n".join(wrong[:12])


def holds(doc):
    return {row["id"]: row["holds"] for row in doc["checks"]}


def hand_worked(program):
    sys.path.insert(0, str(CASES))
    import make
    for path, text in make.files().items():
        assert (CASES / path).read_text() == text, f"{path} is not what make.py writes"
    wrong, checked = [], 0
    for path, expect in told(False):
        doc = json.loads(program.close(path.parent / expect["journal"], policy_of(path)))
        failing = [name for name, held in holds(doc).items() if not held and expect["values"].get(f"checks/{name}/holds") is not False]
        wrong += [f"{path.relative_to(CASES)}: the check {name} fails" for name in failing]
        wrong += mistakes(path, doc, expect["values"])
        checked += len(expect["values"])
    assert not wrong, "\n".join(wrong)
    return f"{checked} numbers worked out by hand"


def booked_from_events(program):
    sys.path.insert(0, str(CASES))
    import booked
    told = [path.removesuffix(".events.ndjson") for path in booked.files() if path.endswith(".events.ndjson")]
    answer = booked.book(program.path, *(CASES / f"{told[0]}.{end}" for end in ("events.ndjson", "policy.json")))
    if "book is not built yet" in answer.stderr:
        return f"{len(told)} stories left out, this program cannot book events yet"
    changed = [path for path, text in booked.journals(program.path).items() if (CASES / path).read_text() != text]
    assert not changed, f"gaiap book writes other journals now, look at the change and run examples/close/make.py --book gaiap: {', '.join(changed[:12])}"
    return f"{len(told)} journals are what gaiap book writes"


def compared_by_hand(program):
    wrong, checked = [], 0
    for path, expect in told(True):
        pair = []
        for side in ("from", "to"):
            journal = json.loads((path.parent / f"{expect[side]}.expect.json").read_text())["journal"]
            pair.append(program.save(f"{side}.json", program.close(path.parent / journal, path.parent / f"{expect[side]}.policy.json")))
        wrong += mistakes(path, json.loads(program.close("--compare", *pair)), expect["values"])
        checked += len(expect["values"])
    assert not wrong, "\n".join(wrong)
    return f"{checked} numbers worked out by hand"


def agrees(doc, journal, policy, where):
    c = close_judgement.Judged(journal, policy)
    mine = {name: getattr(c, name)() for name in close_judgement.EVERYTHING}
    mine["status"], mine["reasons"] = c.status()
    assert set(doc) == {*mine, "format", "entity", "source", "epoch", "period", "prior", "replacement", "checks"}
    theirs = {k: doc[k] for k in mine}
    theirs["reasons"] = [{**r, "names": sorted(r["names"])} if r["reason"] == "a-check-fails" else r for r in doc["reasons"]]
    same(mine, theirs, where)
    found, failing = holds(doc), c.failing()
    assert set(close_judgement.IDENTITIES) <= set(found) and len(found) == len(doc["checks"])
    same({name: name not in failing for name in found}, found, f"{where}, checks")
    return mine


def agrees_with_second_close(program):
    checked = 0
    for path, expect in told(False):
        journal, policy = path.parent / expect["journal"], policy_of(path)
        agrees(json.loads(program.close(journal, policy, "--refs", "all")), journal.read_text(), policy.read_text(), path.relative_to(CASES))
        checked += 1
    return f"{checked} example statements equal in full"


def outline(doc):
    def bare(x):
        if isinstance(x, dict):
            return {k: bare(v) for k, v in x.items() if k not in ("entries", "detail", "names", "merged", "refs", "rows", "parts", "left", "right", "failing", "fails")}
        return [bare(v) for v in x] if isinstance(x, list) else x
    out = {k: bare(v) for k, v in doc.items() if k not in ("open", "lists", "reasons")}
    out["notes"] = [n for n in out["notes"] if n["kind"] != "folded"]
    out["verdicts"] = [{k: v for k, v in row.items() if k != "doubts"} for row in out["verdicts"]]
    strangers = [row for row in out["doubts"] if row["kind"] == "unknown-party"]
    out["doubts"] = [{k: v for k, v in row.items() if k != "id"} for row in out["doubts"] if row["kind"] != "unknown-party"]
    out["strangers"] = collections.Counter()
    for row in strangers:
        out["strangers"].update({key: int(row[key]) for key in ("amount", "worth", "count")})
        out["strangers"].update({f"over {name}": 0 for name in row["over"] if not name.startswith("party:")})
        out["strangers"].update({f"{shift['verdict']} {end}": int(shift[end]) for shift in row["shifts"] for end in ("low", "high")})
        out["strangers"].update({line["line"]: int(line["amount"]) for line in row["lines"]})
        out["strangers"]["material"] = max(out["strangers"]["material"], row["material"])
    return out


def random_closes(program):
    for seed in range(program.seeds):
        journal, policy = close_journals.make(seed)
        rules, where = program.save("policy.json", policy), f"seed {seed}"
        full = json.loads(program.close(program.save("journal.ndjson", journal), rules, "--refs", "all"))
        mine = agrees(full, journal, policy, where)
        few = json.loads(program.close(program.folder / "journal.ndjson", rules, "--refs", "3"))
        listed = {**shortened(mine, 3), "reasons": full["reasons"]}
        listed["rules"]["refs"] = "3"
        same(listed, {name: few[name] for name in listed}, f"{where}, three entries listed")
        lines = journal.splitlines()
        random.Random(seed).shuffle(lines)
        mixed = json.loads(program.close(program.save("mixed.ndjson", "\n".join(lines) + "\n"), rules, "--refs", "all"))
        mixed["rules"]["journal"] = full["rules"]["journal"]
        same(full, mixed, f"{where}, lines in another order")
        short = json.loads(program.close(program.folder / "journal.ndjson", rules, "--refs", "3", "--rows", "2"))
        same(outline(full), outline(short), f"{where}, fewer rows and entries listed")
    return f"{program.seeds} journals: equal to the second close, also with three entries listed, to their own lines in another order and to their short form"


def earlier(policy):
    period = policy["period"]
    before = {**period, "fromMs": "0", "toMs": period["fromMs"] if period["fromMs"] != "0" else period["toMs"]}
    return {**policy, "period": policy["prior"] or before, "prior": None}


def random_comparisons(program):
    found = collections.Counter()
    for seed in range(program.seeds):
        journal, policy = close_journals.make(seed)
        policy, lines = json.loads(policy), journal.splitlines(True)
        whole = program.save("journal.ndjson", journal)
        lost = [line for line in lines[1:] if json.loads(line)["corrects"] is None and f'"{json.loads(line)["id"]}' not in "".join(x for x in lines if x != line)]
        first = program.save("lost.ndjson", "".join(line for line in lines if line != lost[0])) if seed % 3 == 0 and lost else whole
        texts = [program.close(first, program.save("a.policy.json", earlier(policy))), program.close(whole, program.save("b.policy.json", policy))]
        theirs = json.loads(program.close("--compare", *(program.save(f"{side}.json", text) for side, text in zip("ab", texts))))
        mine = close_compared.Compared(*texts).everything()
        same(mine, {**theirs, "checks": holds(theirs)}, f"seed {seed}")
        found[theirs["relation"] + ("" if holds(theirs)["history-unaltered"] else " with altered history")] += 1
    return ", ".join(f"{count} {name}" for name, count in sorted(found.items()))


def bump(doc, *path):
    for key in path[:-1]:
        doc = doc[key]
    doc[path[-1]] = str(int(doc[path[-1]]) + 1)


def changed_rules(doc):
    return {n["side"]: (n["unit"], n["amount"], n["of"], n["then"], n["now"]) for n in doc["notes"] if n["kind"] == "policy-change" and not n["side"].startswith("period")}


def prior_report(program):
    checked = 0
    for seed in range(program.seeds):
        journal, policy = close_journals.make(seed)
        policy = json.loads(policy)
        if not policy["prior"]:
            continue
        books, rules = program.save("journal.ndjson", journal), program.save("policy.json", policy)
        text = program.close(books, program.save("last.policy.json", earlier(policy)))
        last = json.loads(text)
        doc = json.loads(program.close(books, rules, "--prior", program.save("last.json", text)))
        assert holds(doc)["prior-report-comes-out-again"], f"seed {seed}"
        assert doc["rules"]["prior"] == {"statement": digest(text), "status": last["status"]}, f"seed {seed}"
        assert not changed_rules(doc), f"seed {seed}: a rule changed that did not"
        other = {**earlier(policy), "materiality": str(int(policy["materiality"]) + 5), "pools": "entity" if policy["pools"] == "place" else "place", "limits": {"freshMs": str(DAY + 7), "idleMs": "9", "reason": "few traders"}}
        old = json.loads(program.close(books, program.save("last.policy.json", other)))
        old["rules"]["standard"] = "0.2"
        doc = json.loads(program.close(books, rules, "--prior", program.save("last.json", old)))
        now = {"freshMs": str(DAY), "idleMs": str(7 * DAY), **policy.get("limits", {})}
        steps = {"standard": (None, "0.2", "0.3"), "pools": (None, other["pools"], policy["pools"]), "materiality": ("cr", other["materiality"], policy["materiality"]),
                 "fresh-limit": ("ms", str(DAY + 7), now["freshMs"]), "idle-limit": ("ms", "9", now["idleMs"])}
        same({side: (unit, now if unit else None, then if unit else None, then, now) for side, (unit, then, now) in steps.items()}, changed_rules(doc), f"seed {seed}, changed rules")
        assert holds(doc)["prior-report-comes-out-again"], f"seed {seed}: other rules changed the amounts of the journal"
        section = random.Random(seed).choice([name for name in ("position", "performance", "resources") if last[name]])
        bump(last, section, -1, "amount" if section == "performance" else "closing")
        doc = json.loads(program.close(books, rules, "--prior", program.save("last.json", last)))
        assert not holds(doc)["prior-report-comes-out-again"] and doc["status"] is None, f"seed {seed}: a changed prior report went unnoticed"
        checked += 1
    return f"{checked} reports come out again, {checked} changed ones are caught, {checked} with other rules name all five"


def issue_time(program):
    journal, policy = case("station")
    books, known = program.save("journal.ndjson", journal), int(policy["period"]["knownByMs"])
    policy["materiality"] = "1000000"
    rules = program.save("policy.json", policy)
    for at, early in ((known - 1, True), (known, False), (known + 1, False)):
        doc = json.loads(program.close(books, rules, "--at", at))
        assert doc["rules"]["issuedMs"] == str(at)
        assert ("the-cutoff-is-not-past" in [r["reason"] for r in doc["reasons"]]) == early and (doc["status"] == "provisional" or not early), at
    assert json.loads(program.close(books, rules))["rules"]["issuedMs"] is None
    return "a report issued before its cutoff is provisional"


def fits_the_schema(program):
    close_schema.Draft202012Validator.check_schema(close_schema.SCHEMA)
    kinds, documents = {}, 0

    def fits(text, where):
        nonlocal documents
        doc = json.loads(text)
        wrong = list(close_schema.misfits(doc, close_schema.SCHEMA if documents % 25 == 0 else None))
        assert not wrong, f"{where}\n" + "\n".join(wrong[:12])
        documents += 1
        for path, node, row in close_schema.rows(close_schema.WHOLE, doc):
            kinds.setdefault((doc["format"], *close_schema.kind_of(path, row)), (node, row))
        return program.save("fitting.json", text)

    for path, expect in told(False):
        fits(program.close(path.parent / expect["journal"], policy_of(path)), path)
    for seed in range(min(program.seeds, 24)):
        journal, policy = close_journals.make(seed)
        books, rules = program.save("journal.ndjson", journal), program.save("policy.json", policy)
        first = program.save("last.json", program.close(books, program.save("last.policy.json", earlier(json.loads(policy)))))
        size = (("--rows", "1"), ("--rows", "2", "--refs", "1", "--at", "7"), ("--refs", "all"))[seed % 3]
        given = ("--prior", first) if json.loads(policy)["prior"] else ()
        page = fits(program.close(books, rules, *size, *given), f"seed {seed}")
        fits(program.close("--compare", first, page), f"seed {seed} compared")
        fits(program.close("--check", first), f"seed {seed} checked again")
    slack = {f"{'/'.join(map(str, kind))} {fault}" for kind, (node, row) in kinds.items() for fault in close_schema.loose(node, row)}
    assert not slack, "\n".join(sorted(slack)[:20])
    return f"{documents} documents fit, and {len(kinds)} kinds of row take no other field, miss none and refuse a bare number"


def refusals(program):
    journal, policy = case("two-weeks")
    first = earlier(policy)
    last = json.loads(program.close(program.save("journal.ndjson", journal), program.save("first.json", first)))
    row = json.loads(journal.splitlines()[0])

    def changed(**fields):
        return journal, {**copy.deepcopy(policy), **fields}

    def twice(key, **fields):
        return changed(**{key: 2 * [{"id": "ghost", "parent": None, **fields}]})

    def line(**fields):
        return journal + json.dumps({**row, "id": "extra", "evidence": ["proof-extra"], **fields}) + "\n", policy

    def move(**fields):
        return line(moves=[{**row["moves"][0], **fields}])

    def bridge(twice=1, **fields):
        said = {"subject": "x", "metric": "exchange_credits_earned", "why": "by-faction-orders", "amount": "-5", **fields}
        return changed(public={"subjects": [{"id": "x"}], "bridge": twice * [said]})

    def prior(name, **fields):
        return journal, policy, "--prior", program.save(name, {**last, **fields})
    period, quote = policy["period"], {"item": "ice", "place": "aurora", "price": "1", "depth": "1", "atMs": "0"}
    table = {
        "another entity": (changed(entity="vega"), "The journal is about lantern and the policy about vega"),
        "a prior that knew more": (changed(prior={**policy["prior"], "knownByMs": str(int(period["knownByMs"]) + 1)}), "The prior report knew more than this one"),
        "a prior that is this report": (changed(prior=period), "The prior report is this report"),
        "a prior that overlaps": (changed(prior={**policy["prior"], "toMs": str(int(period["fromMs"]) + 1), "knownByMs": period["knownByMs"]}), "The prior period overlaps this period"),
        "a purpose twice": (twice("purposes", title="x", level="order", aim="earn", goals=[], revisions=[]), "ghost twice"),
        "a place twice": (twice("places", kind="station"), "ghost twice"), "a party twice": (changed(parties=2 * [{"id": "ghost", "kind": "self"}]), "ghost twice"),
        "a place inside itself": (changed(places=[{"id": "aurora", "parent": "borealis", "kind": "station"}, {"id": "borealis", "parent": "aurora", "kind": "station"}]), "contains itself"),
        "one use twice": (changed(uses=[{"item": "ice", "place": None, "designation": what} for what in ("sale", "supply")]), "The policy lists the use of ice twice, as sale and as supply"),
        "one goal twice": (changed(purposes=[{"id": "ghost", "parent": None, "title": "x", "level": "order", "aim": "earn", "revisions": [], "goals": [{"metric": "guests", "amount": n} for n in ("1", "2")]}]),
                           "guests of ghost twice, as 1 and as 2"),
        "evidence that stays fresh too long": (changed(limits={"freshMs": str(3 * DAY + 1), "reason": "slow lanes"}), "Evidence may not stay fresh for more than 3 days"),
        "evidence that goes stale within a day": (changed(limits={"freshMs": str(DAY - 1)}), "Evidence stays fresh for a day at least"),
        "evidence that stays fresh for longer without a reason": (changed(limits={"freshMs": str(DAY + 1)}), "Evidence that stays fresh for more than a day needs a reason"),
        "a designation without a rule": (changed(uses=[{"item": "ice", "place": None, "designation": "gift"}]), "gift"),
        "a side without a rule": (changed(quotes=[{**quote, "side": "swap"}]), "swap"),
        "a kind of party without a rule": (changed(parties=[{"id": "vega", "kind": "friend"}]), "friend"),
        "a public subject twice": (changed(public={"subjects": [{"id": "x"}, {"id": "x"}]}), "listed twice"),
        "a bridge for nobody": (bridge(subject="y"), "names a subject that is not listed"), "a bridge to no counter": (bridge(metric="gold_found"), "names an unknown metric"),
        "a bridge without a reason": (bridge(why="luck"), "this metric takes away-from-exchanges, between-members, by-faction-orders, own-account"),
        "a bridge in the wrong direction": (bridge(amount="5"), "has the wrong sign: it says what the counter leaves out"),
        "a bridge in fractions": (bridge(amount="-1.5"), "not a canonical decimal string"), "a bridge row twice": (bridge(twice=2), "is listed twice"),
        "an unknown policy key": (changed(margin="5"), "margin"),
        "money that is a number": (changed(materiality=5), "Expected a string"),
        "an unknown account": (move(to={"account": "asset:gold"}), "asset:gold"),
        "a unit its account cannot hold": (move(unit="item:ice"), "Line 18: Account cannot hold this unit"),
        "a move of nothing": (move(amount="0"), "Line 18: A move needs a positive amount"), "a move that is negative": (move(amount="-5"), "Line 18: Expected a decimal string"),
        "a move in fractions": (move(amount="1.5"), "Line 18: Expected a decimal string"),
        "a correction of nothing": (line(corrects="ghost", revision=2), "extra: Missing corrected entry"),
        "a clearing of nothing": (move(clears="ghost:0"), "ghost"),
        "one id with two contents": (line(id=row["id"], kind="other"), "Line 18: Conflicting entry identity"),
        "a prior from another period": (prior("p1.json", period={**last["period"], "toMs": "1"}), "another toMs"),
        "a prior of another entity": (prior("p2.json", entity="vega"), "another entity or epoch"), "a prior of another epoch": (prior("p3.json", epoch="s2"), "another entity or epoch"),
        "a prior in another format": (prior("p4.json", format="gaiap-comparison/1"), "another format"),
        "a prior the policy does not name": ((journal, first, "--prior", program.save("named.json", last)), "names no prior period"),
        "a limit that is no number": ((journal, policy, "--refs", "many"), "Use close"), "an option without a value": ((journal, policy, "--rows"), "Use close"),
        "an unknown option": ((journal, policy, "--fast", "1"), "Use close")}
    for name, ((books, rules, *args), words) in table.items():
        done = program.run(program.save("refused.ndjson", books), program.save("refused.json", rules), *args)
        assert done.returncode != 0 and not done.stdout, f"{name} was accepted"
        assert words in done.stderr and done.stderr.strip(), f"{name}: {done.stderr}"
    for args in ((), ("--check",), ("--check", program.save("x.json", policy)), ("--compare", program.save("y.json", last)), ("--compare", program.folder / "y.json", program.folder / "x.json"),
                 ("--compare", program.folder / "y.json", program.save("z.json", {**last, "epoch": "s2"}))):
        done = program.run(*args)
        assert done.returncode != 0 and not done.stdout and done.stderr.strip(), args
    return f"{len(table) + 6} wrong inputs, each named in the refusal"


def numbers(x, path=()):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from numbers(v, (*path, k))
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from numbers(v, (*path, i))
    elif isinstance(x, str) and re.fullmatch(r"-?\d+", x):
        yield path


def kind_of(doc, path):
    words = [part for part in path if isinstance(part, str)]
    more = {"notes": "{kind}|{side}", "friends": "{way}"}.get(path[0])
    return "/".join([path[0], more.format(**doc[path[0]][path[1]]), *words[1:]] if more else words)


def every_number_is_tied(program):
    kinds, seen, tried = set(), collections.Counter(), 0
    for name in ("month", "losses", "promises", "faction", "members", "two-weeks", "one-pool", "strangers", "capital", "stocktake", "long-loans", "stock-for-use", "public-bridge", "favors", "after-the-end", "bid-less-fee", "loan-again", "open-work"):
        journal, policy = case(name)
        doc = json.loads(program.close(program.save("journal.ndjson", journal), program.save("policy.json", policy)))
        assert program.check(doc)["holds"] == all(holds(doc).values()), name
        for path in numbers(doc):
            kind = kind_of(doc, path)
            if ONLY_THE_JOURNAL.fullmatch(kind) or seen[name, kind] == 2:
                continue
            seen[name, kind] += 1
            tampered = copy.deepcopy(doc)
            bump(tampered, *path)
            told = program.check(tampered)
            assert not told["holds"], f"{name}: one more in {'/'.join(map(str, path))} went unnoticed"
            kinds.add(kind)
            tried += 1
    return f"{len(kinds)} kinds of number, {tried} times one more, each noticed"


def negate(row, key):
    row[key] = str(-int(row[key]))


def drop(rows, **wanted):
    rows.remove(next(row for row in rows if all(row[k] == v for k, v in wanted.items())))


def scale(row, *keys):
    for key in keys:
        row[key] = str(2 * int(row[key]))


def planted_mistakes(program):
    def flow_twice(doc):
        row = find(doc, "cash/operating|services")
        for part in (row, *row["detail"]):
            scale(part, "in", "amount")
        scale(row["basis"], "observed")

    def hidden_doubt(doc):
        row = next(row for row in doc["doubts"] if row["turns"])
        row.update(material=False, why=None)

    def netted(doc):
        for side in ("in", "out"):
            row = find(doc, f"notes/unidentified|{side}")
            for key in ("amount", "arisen"):
                row[key] = str(int(row[key]) - 1)

    def own_sale(doc):
        row = next(row for row in doc["resources"] if row["moved"] != "0")
        row["out"]["sold"], row["moved"] = str(int(row["out"]["sold"]) - int(row["moved"])), "0"

    def paid_in_less(doc):
        for line, by in (("contributed", -1000), ("distributed", 1000)):
            row = find(doc, f"equity/{line}")
            for part in (row, row["basis"]):
                key = "amount" if part is row else "observed"
                part[key] = str(int(part[key]) + by)

    def ownerless(doc):
        for row in doc["purposes"]:
            row["inherited"] = "0"

    table = {
        "a contra account with the wrong sign": ("losses", lambda doc: negate(find(doc, "position/stock"), "contra"), "contra-reduces-its-line"),
        "a payment to members taken from what they paid in": ("capital", paid_in_less, "result-explains-net-assets"),
        "a dropped cell": ("station", lambda doc: find(doc, "position/cash/detail").pop(), "position-equals-detail"),
        "a dropped line": ("station", lambda doc: drop(doc["performance"], line="supplies"), "lines-equal-trial"),
        "a dropped account": ("station", lambda doc: drop(doc["trial"], account="asset:cash"), "trial-balances"),
        "a dropped debt": ("promises", lambda doc: drop(doc["open"], kind="owed-by-us"), "contracts-equal-lines"),
        "a dropped count": ("stocktake", lambda doc: doc["counts"].pop(), "counts-face-the-books"),
        "a cash flow counted twice": ("station", flow_twice, "cash-flow-explains-cash"),
        "a movement between own places counted as a sale": ("faction", own_sale, "own-transfers-cancel"),
        "receipts and payments nobody can explain netted": ("rise-and-fall", netted, "open-items-equal-unidentified"),
        "a doubt that could turn an answer called small": ("uncounted-tank", hidden_doubt, "small-doubts-turn-nothing"),
        "a one-time item called repeatable": ("losses", lambda doc: find(doc, "performance/casualties").update(repeats=True), "result-equals-performance"),
        "a note left out": ("uncounted-tank", lambda doc: drop(doc["notes"], kind="count"), "notes-equal-lines"),
        "a friend's low price left out": ("favors", lambda doc: doc["favors"].pop(0), "friends-face-the-price"),
        "a row missing from the bridge to a counter": ("public-bridge", lambda doc: next(row for row in doc["public"] if row["bridge"])["bridge"].pop(), "public-totals-equal-lines"),
        "a loss left without the purpose of its goods": ("whose-loss/written-off", ownerless, "losses-follow-their-goods"),
        "a loss under another purpose not said": ("whose-loss/under-the-watch", lambda doc: find(doc, "verdicts/pays:purpose:order-1").update(elsewhere="0", low="1000"), "losses-follow-their-goods"),
        "a stale price called fresh": ("purchase-and-sale", lambda doc: next(b for v in doc["values"] for b in v["bids"] + v["asks"] if b["stale"]).update(stale=False), "ages-fit-the-period")}
    for name, (where, plant, check) in table.items():
        journal, policy = case(where)
        doc = json.loads(program.close(program.save("journal.ndjson", journal), program.save("policy.json", policy)))
        before = holds(doc)
        plant(doc)
        after = program.check(doc)
        assert before[check] and not after["holds"] and not holds(after).get(check, False), f"{name}: {check} did not notice {after.get('error', '')}"
    journal, policy = case("uncounted-tank")
    doc = json.loads(program.close(program.save("journal.ndjson", journal), program.save("policy.json", policy)))
    assert doc["status"] == "provisional"
    doc["status"] = "closed"
    told = program.check(doc)
    assert not told["holds"] and (told["says"], told["status"]) == ("closed", "provisional")
    return f"{len(table) + 1} mistakes written into finished statements, each caught by its check"


def pages(program):
    return close_docs.pages(program, find)


CHECKS = (hand_worked, booked_from_events, compared_by_hand, agrees_with_second_close, random_closes, random_comparisons, prior_report, issue_time, fits_the_schema, refusals, planted_mistakes, every_number_is_tied, pages)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gaiap", nargs="?", default="gaiap")
    parser.add_argument("--seeds", type=int, default=200)
    parser.add_argument("--only", choices=[check.__name__ for check in CHECKS])
    args = parser.parse_args()
    path = pathlib.Path(args.gaiap)
    with tempfile.TemporaryDirectory() as folder:
        program = Program(str(path.resolve()) if path.exists() else args.gaiap, folder, args.seeds)
        for check in CHECKS:
            if args.only in (None, check.__name__):
                print(f"{check.__name__}: {check(program)}", flush=True)


if __name__ == "__main__":
    main()
