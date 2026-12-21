"""Short ways to write the lines of an event."""

SILENT = object()


def filled(line, amount):
    if amount is not SILENT:
        line["amount"] = None if amount is None else str(amount)
    return line


def good(item, units, amount=SILENT, **rest):
    return {**filled({"item": item, "units": None if units is None else str(units)}, amount), **rest}


def asset(lot, amount=SILENT, **rest):
    return {**filled({"lot": lot}, amount), **rest}


def line(word, amount=SILENT, **rest):
    return {**filled({"as": word}, amount), **rest}


def into(lot, word=None, amount=SILENT, **rest):
    return {**filled({"to": lot, **({"as": word} if word else {})}, amount), **rest}


def cash(amount=SILENT, place="treasury"):
    return filled({"as": "cash", "place": place}, amount)


def till(amount=SILENT, place="treasury"):
    return filled({"place": place}, amount)


def life(unit, units):
    return {"in": unit, "units": str(units)}
