"""Short notation for hand-worked journals and policies in the Lantern world."""

import json

DAY = 86_400_000
DIMS = ("place", "item", "lot", "purpose", "actor", "party")


def end(text):
    account, *rest = text.split()
    out = {"account": account}
    for part in rest:
        key, value = part.split("=", 1)
        out[key] = None if value == "-" else value
    return out


def mv(amount, unit, source, target, basis="observed", clears=None):
    return {"unit": unit, "amount": str(amount), "from": end(source), "to": end(target), "basis": basis, "clears": clears}


def entry(key, kind, at, moves, seen=0, known=0, evidence=None, corrects=None, revision=1, entity="lantern", **dims):
    effective, observed, admitted = (None if t is None else str(t) for t in stamps(at, seen, known))
    return {"format": "gaiap-ledger/2", "entity": entity, "source": "books", "epoch": "s1", "id": key, "kind": kind,
            "effectiveMs": effective, "observedMs": observed, "admittedMs": admitted, "revision": revision, "corrects": corrects,
            "evidence": [f"proof-{key}"] if evidence is None else evidence, "at": dims, "moves": moves}


def stamps(at, seen, known):
    if at is None or seen is None or known is None:
        return at, seen, known
    observed = max(at, seen)
    return at, observed, max(observed, known)


def policy(to, known=None, start=0, entity="lantern", **fields):
    period = {"fromMs": str(start), "toMs": str(to), "knownByMs": str(to if known is None else known)}
    base = {"format": "gaiap-policy/1", "entity": entity, "period": period, "prior": None, "pools": "place", "materiality": "10000",
            "purposes": [], "places": [], "parties": [], "uses": [], "quotes": [], "baseline": None, "public": None}
    return {**base, **fields}


def purpose(key, parent=None, level="standing", aim="serve", goals=(), title=None, revisions=()):
    return {"id": key, "parent": parent, "title": title or key, "level": level, "aim": aim,
            "goals": [{"metric": m, "amount": str(a)} for m, a in goals], "revisions": list(revisions)}


def lines(entries):
    return "".join(json.dumps(e, separators=(",", ":")) + "\n" for e in entries)


def page(value):
    return json.dumps(value, indent=1) + "\n"


PURSE = {"as": "cash", "place": "treasury"}


def event(key, kind, at, data, seen=None, evidence=None, **dims):
    effective, admitted = (None if t is None else str(t) for t in (at, at if seen is None else seen))
    return {"format": "gaiap-event/1", "entity": "lantern", "source": "books", "epoch": "s1", "id": key, "kind": kind, "effectiveMs": effective, "observedMs": admitted,
            "admittedMs": admitted, "revision": 1, "corrects": None, "evidence": [f"proof-{key}"] if evidence is None else evidence, "at": dims, "data": data}


def thing(item, units, amount=None, **more):
    return {"item": item, "units": str(units), **({} if amount is None else {"amount": str(amount)}), **more}


def begins(amount, *things):
    goods = {"goods": [{"place": "aurora", **row} for row in things]} if things else {}
    return event("open", "open", 0, {"balances": [{**PURSE, "amount": str(amount)}], **goods})


def buys(key, at, item, units, amount, to=None, by=PURSE, **dims):
    goods, extra = [thing(item, units, amount)], {k: dims.pop(k) for k in ("seen", "evidence") if k in dims}
    return event(key, "buy", at, {"goods": goods, "by": [by], **({"to": {"place": to}} if to else {})}, **extra, **{"place": "aurora", "party": "kestrel", "purpose": "shop", **dims})


def sells(key, at, item, units, amount, out_of=None, by=PURSE, **dims):
    goods, extra = [thing(item, units, amount)], {k: dims.pop(k) for k in ("seen", "evidence") if k in dims}
    return event(key, "sell", at, {"goods": goods, "by": [by], **({"from": {"place": out_of}} if out_of else {})}, **extra, **{"place": "aurora", "party": "vega", "purpose": "shop", **dims})


def uses(key, at, item, units, word, **dims):
    extra, dims = {k: dims.pop(k) for k in ("seen", "evidence") if k in dims}, {"place": "aurora", **dims}
    return event(key, "use", at, {"goods": [thing(item, units)], "from": {"place": dims["place"]}, "into": [{"as": word}]}, **extra, **dims)


def earns(key, at, amount, word="water", **dims):
    return event(key, "earn", at, {"services": [{"as": word}], "by": [{**PURSE, "amount": str(amount)}]}, **{"place": "aurora", "party": "guests", "purpose": "shop", **dims})


def pays(key, at, word, amount, **dims):
    return event(key, "spend", at, {"by": [PURSE], "into": [{"as": word, "amount": str(amount)}]}, **{"purpose": "shop", **dims})


def raids(key, at, item, units, place="aurora", **dims):
    return event(key, "lose", at, {"cause": "raid", "goods": [thing(item, units)]}, place=place, **dims)


def looks(key, at, place, **units):
    return event(key, "count", at, {"goods": [thing(item, number) for item, number in units.items()]}, place=place)


def purse(at, amount):
    return event("purse", "count", at, {"cash": [{"place": "treasury", "amount": str(amount)}]})
