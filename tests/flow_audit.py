"""Check one flow report from its own numbers alone: every amount ends once, and every sum can be done again."""

from collections import defaultdict

SIGN = {"back": 1, "in": -1, "lost": -1, "unexplained": -1}
LASTING = ("liability:", "custody:owner", "equity:unidentified")


class Broken(AssertionError):
    pass


def need(truth, *words):
    if not truth:
        raise Broken(" ".join(str(word) for word in words))


def number(text):
    value = int(text)
    need(isinstance(text, str) and str(value) == text, "not a canonical decimal string:", repr(text))
    return value


def total(rows, key="amount"):
    return sum(number(row[key]) for row in rows)


def by(rows, *keys):
    sums = defaultdict(int)
    for row in rows:
        sums[tuple(row[key] for key in keys)] += number(row["amount"])
    return dict(sums)


def settled(sums):
    return {key: amount for key, amount in sums.items() if amount}


def cited(row):
    need(number(row["count"]) >= len(row["entries"]), "more entries than its count:", row)
    need(len(set(row["entries"])) == len(row["entries"]), "an entry named twice:", row)


def ends_once(page):
    sources, ends = by(page["sources"], "unit"), by(page["ends"], "unit")
    need(settled(sources) == settled(ends), "sources", sources, "ends", ends)
    for row in page["sources"] + page["ends"]:
        cited(row)


def stands(row):
    opening, grown, closing = number(row["opening"]), number(row["in"]) - number(row["out"]), number(row["closing"])
    if row["role"] == "holding" or row["account"].startswith(LASTING):
        need(opening + (-grown if row["role"] == "source" else grown) == closing, "node", row)
    else:
        need(opening == closing == 0, "a node that holds nothing", row)


def nodes_balance(page):
    nodes = {row["id"]: row for row in page["nodes"]}
    need(len(nodes) == len(page["nodes"]), "a node is listed twice")
    for row in page["nodes"]:
        stands(row)
    into, out = defaultdict(int), defaultdict(int)
    for edge in page["edges"]:
        need(edge["from"] in nodes and edge["to"] in nodes, "an edge without its nodes:", edge)
        need({nodes[edge["from"]]["unit"], nodes[edge["to"]]["unit"]} == {edge["unit"]}, "an edge between two units:", edge)
        need(sum(number(part) for part in edge["basis"].values()) == number(edge["amount"]), "the basis of an edge:", edge)
        need(0 <= number(edge["evidenced"]) <= number(edge["amount"]) and number(edge["firstMs"]) <= number(edge["lastMs"]), "edge", edge)
        cited(edge)
        into[edge["to"]] += number(edge["amount"])
        out[edge["from"]] += number(edge["amount"])
    whole = settled(by(page["edges"] + page["detail"]["edges"]["rest"], "unit"))
    unseen = page["detail"]["nodes"]["rest"]
    for side in ("in", "out"):
        passed = by([{"unit": row["unit"], "amount": row[side]} for row in page["nodes"] + unseen], "unit")
        need(settled(passed) == whole, "all nodes", side, settled(passed), "all edges", whole)
    need((page["detail"]["nodes"]["all"], page["detail"]["nodes"]["shown"]) == (str(len(nodes) + total(unseen, "nodes")), str(len(nodes))), "the number of nodes", page["detail"]["nodes"])
    if not page["detail"]["edges"]["rest"]:
        for key, row in nodes.items():
            need((into[key], out[key]) == (number(row["in"]), number(row["out"])), "the edges of node", row, into[key], out[key])
    if unseen:
        return
    held = by([{**row, "amount": row["closing"]} for row in page["nodes"] if row["role"] == "holding" and row["account"] != "held:custody"], "unit", "line")
    told = by([row for row in page["ends"] if row["end"] == "held"], "unit", "line")
    need(settled(held) == settled(told), "held by nodes", held, "by ends", told)


def origins_end(page):
    need(len({row["id"] for row in page["origins"]}) == len(page["origins"]), "an origin is listed twice")
    for row in page["origins"]:
        ways = [tuple(way[key] for key in ("end", "line", "word", "item", "place", "lot", "purpose")) for way in row["ends"]]
        need(len(set(ways)) == len(ways), "one end of an origin is told in two rows:", row["id"], row["ends"])
        need(number(row["opening"]) + number(row["added"]) == number(row["amount"]) == total(row["ends"]), "origin", row["id"])
        cited(row)


def worth(row):
    return sum(SIGN[side] * number(line["amount"]) for side in SIGN for line in row[side] if line["unit"] == "cr" and line["nature"] != "unidentified")


def purposes_add_up(page):
    rows = {row["id"]: row for row in page["purposes"]}
    below = {key: [key] for key in rows}
    for key, row in rows.items():
        while row["parent"]:
            below[row["parent"]].append(key)
            row = rows[row["parent"]]
    for key, row in rows.items():
        need(worth(row) == number(row["result"]), "the lines of", key, "give", worth(row), "not", row["result"])
        need(total(row["spent"]["ends"]) == number(row["spent"]["amount"]), "what became of the spending of", key)
        for side in SIGN:
            for line in row[side]:
                if line.get("places"):
                    need(total(line["places"]) == number(line["amount"]), "the places of", line)
        whole = row["whole"]
        need((whole is not None) == (len(below[key]) > 1), key, "has children and no whole, or the other way round")
        if whole:
            need(number(whole["purposes"]) == len(below[key]), "the number of purposes below", key)
            for name in ("result", "capital", "ownMs", "fullMs"):
                need(number(whole[name]) == sum(number(rows[child][name]) for child in below[key]), "the", name, "of all below", key)
            need(number(whole["back"]) - sum(number(whole[name]) for name in ("used", "lost", "unexplained")) == number(whole["result"]), "the whole of", key)
        ranged(key, row, number((whole or row)["result"]))
        lasted(key, row, rows)
        allowed(key, row["authority"])
        guarded(key, row, whole or {"ownMs": row["ownMs"], "used": str(sum(number(line["amount"]) for line in row["in"] if line["unit"] == "cr"))})


def settled_since(page):
    for row in page["purposes"]:
        for line in [*row["waiting"], *row["unexplained"]]:
            settled, amount = number(line.get("settled", "0")), number(line["amount"] or "0")
            need(settled * amount >= 0 and abs(settled) <= abs(amount), "more was settled than was open:", line)


def lasted(key, row, rows):
    long = row["level"] in ("order", "project")
    need(row["span"] == ("start" if long else "period"), "the span of", key)
    need((row["endsMs"] is not None) == (long and row["begunMs"] is not None), "the end of", key)
    need(not row["older"] or row["parent"] is None or rows[row["parent"]]["older"], key, "is older than the books and its parent is not")
    since = row["toDate"]
    need(since is None or long, key, "is judged for the period and shows sums since its first entry")
    if since:
        need(number(since["back"]) - sum(number(since[name]) for name in ("used", "lost", "unexplained")) == number(since["result"]), "the sums to date of", key)
        ranged(key, since, number(since["result"]))


def ranged(key, row, result):
    for end in ("low", "high"):
        limit, gaps = row["range"][end], row["range"]["gaps"]
        unlimited = any(gap[end] is None for gap in gaps)
        need((limit is None) == unlimited, "the", end, "end of", key)
        need(unlimited or number(limit) == result + total(gaps, end), "the", end, "end of", key)


def allowed(key, row):
    if row and row["ceiling"] is not None:
        need(number(row["ceiling"]) - number(row["charged"]) - number(row["committed"]) == number(row["remaining"]), "the authority of", key)


def guarded(key, row, whole):
    watch = row["watch"]
    need((watch is not None) == (row["kind"] == "defend"), key, "is a watch without its losses, or the other way round")
    if not watch:
        return
    need(number(watch["count"]) >= len(watch["places"]) and watch["places"] == sorted(set(watch["places"])), "the places of", key, watch)
    need(all(watch["now"][name] == whole[name] for name in ("ownMs", "used")), "a watch that did something else than its purpose:", key, watch["now"], whole)
    for turn in (watch["before"], watch["now"]):
        need(turn is None or number(watch["count"]) or turn["placeless"] == "0", "a watch over everything that leaves something out:", key, turn)
        if turn:
            cited(turn)
            stake = turn["stake"] or {"amount": "1", "carried": "0", "unpriced": []}
            need(0 <= number(stake["carried"]) <= number(stake["amount"]) and (stake["unpriced"] or number(stake["amount"])), "what one raid could cost at the places of", key, stake)


def cuts_agree(page):
    result = total(page["purposes"], "result")
    for cut in page["cuts"]:
        need(total(cut["rows"], "result") == result, "the cut by", cut["by"], "gives", total(cut["rows"], "result"), "not", result)
    known = {cut["by"]: [row for row in cut["rows"] if row["capital"] is not None] for cut in page["cuts"]}
    need(all((row["capital"] is None) == (row["average"] is None) and (row["id"] or row["capital"]) for cut in page["cuts"] for row in cut["rows"]), "a cut says half of what somebody holds")
    need(all(len(known[cut["by"]]) == len(cut["rows"]) or cut["by"] == "pilot" for cut in page["cuts"]), "only what a pilot holds may be unknown")
    need(len({total(rows, "capital") for rows in known.values()}) == 1, "the cuts tie up different amounts")
    lay = [(total(rows, "average"), len(rows)) for rows in known.values()]
    need(all(2 * abs(one - other) <= many + few for one, many in lay for other, few in lay), "the cuts tie up different averages", lay)


def still_open(found, waiting):
    left = {number(line["amount"]) - number(line["settled"]) for line in waiting if "what" in line and all(line[name] == found[name] for name in ("what", "lot", "party", "place", "unit"))}
    return number(found["amount"]) + number(found.get("givenUp", "0")) in left or any("what" not in line for line in waiting)


def findings_ask(page):
    rows = {row["id"]: row for row in page["purposes"]}
    for row in page["findings"]:
        if "span" in row:
            need(row["span"] == rows[row["purpose"]]["span"], "a finding about another span:", row)
            need(row["sinceMs"] in (None, rows[row["purpose"]]["begunMs"]), "a finding with another start:", row)
        need(number(row.get("stillRunning", "0")) <= number(row["amount"]), "more still runs than is asked about:", row)
        need(number(row["amount"]) > 0 and row["entries"], "a finding without an amount or an entry:", row)
        need(number(row["amount"]) <= number(row["share"]["amount"]), "a finding larger than what it is a share of:", row)
        need(row["asks"].endswith("?"), "a finding that does not ask:", row)
        need("what" not in row or still_open(row, rows[row["purpose"] or "unassigned"]["waiting"]), "a question about something that is not open to that amount:", row)
        for part in ("parties", "help", "purposes"):
            shares = [share for share in row.get(part) or () if "amount" in share]
            need(not shares or sum(number(share["amount"]) for share in shares) == number(row["amount"]), "parts that do not add up to what is asked about:", row)
        for after in ("withoutIt", "withIt"):
            need(row.get(after) is None or number(row["result"]) - number(row["amount"]) == number(row[after]), "a result that does not follow from the amount:", row)
        cited(row)


def audit(page):
    broken = [check for check in page["checks"] if not check["holds"]]
    need(not broken, "checks that do not hold:", broken)
    for test in (ends_once, nodes_balance, origins_end, purposes_add_up, settled_since, cuts_agree, findings_ask):
        test(page)
    return page
