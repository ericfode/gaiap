"""Read tables and texts out of the program's Blood source, so that the tests and the pages can be held against them."""

from collections import namedtuple
from pathlib import Path
import re


HOME = Path(__file__).resolve().parents[1] / "blood/pkg/gaiap"
Class = namedtuple("Class", "code element line activity repeats takes")
Kind = namedtuple("Kind", "name rank lot needs takes")
SPLIT = re.compile(r'(\w+): (?:\.?(\w+)|"([^"]*)")')
FIELD = re.compile(r"(?:@gaiap\.wire\.Write\(([^)]*)\) )?pub (\w+): ([\w.<>]+)")


def text(name):
    return (HOME / f"{name}.blood").read_text()


def rows(name, form):
    for row in re.findall(rf"^    {form} \{{ (.*) \}},$", text(name), re.M):
        yield [word or quoted for _, word, quoted in SPLIT.findall(row)]


def codes():
    return dict(re.findall(r'@std\.Name\(text: "([\w:-]+)"\) (\w+)', text("ledger/account").split("\n}")[0]))


def kebab(name):
    return re.sub(r"(?<!^)(?=[A-Z])", "-", name).lower()


def chart():
    return [Class(code, element, kebab(line), activity, repeats == "true", takes) for code, (element, line, activity, repeats, takes) in zip(codes(), rows("ledger/chart", "Class"), strict=True)]


def kinds():
    ranks = dict(arms(body("book/deeds", "Deed.rank")))
    lots = set(re.findall(r"\.(\w+)\(_\)", body("book/deeds", "Deed.needs_lot")))
    held = dict(re.findall(r"(\w+)\((\w+)\)[,\n]", text("book/deeds").split("}")[0]))
    return [Kind(name.lower(), int(rank), name in lots, *fields(held.get(name))) for name, rank in ranks.items()]


def variants(name, enum):
    listed = re.search(rf"^pub enum {enum} \{{(.*?)\}}$", text(name), re.M | re.S)[1]
    return {variant: said or variant.lower() for said, variant in re.findall(r'(?:@std\.Name\(text: "([^"]+)"\) )?\b([A-Z]\w*)', listed)}


def arms(code):
    for names, value in re.findall(r"^        (\..*) => (\w+),$", code, re.M):
        yield from ((name, value) for name in re.findall(r"\.(\w+)", names))


def fields(form):
    needs, takes = [], []
    for told, name, inner in FIELD.findall(record(form)) if form else ():
        if "flat: true" in told:
            more = fields(inner)
            needs, takes = needs + more[0], takes + more[1]
        else:
            key = re.search(r'key: "(\w+)"', told)
            (takes if "omit: true" in told else needs).append(key[1] if key else name)
    return needs, takes


def record(form):
    return next(found[1] for path in sorted(HOME.glob("book/*.blood")) if (found := re.search(rf"^pub struct {form} \{{(.*?)\}}$", path.read_text(), re.M | re.S)))


def shells():
    return [name.lower() for name in re.findall(r"\w+", re.search(r"^pub enum Shell \{(.*)\}$", text("book/words"), re.M)[1])]


def words(table):
    named = {name: code for code, name in codes().items()}
    listed = re.search(rf"^const {table}: .*?^\]$", text("book/words"), re.M | re.S)[0]
    return {word: ":".join(filter(None, (named[code], detail))) for word, code, detail in re.findall(r'text: "(\w+)", code: \.(\w+)(?:, detail: "(\w+)")?', listed)}


def body(name, function):
    return re.search(rf"^(?:pub |priv )?fn {re.escape(function)}\(.*?^\}}", text(name), re.M | re.S)[0]


def said(code):
    out, at = [], 0
    while (at := code.find('"', at)) >= 0:
        text, at = quoted(code, at + 1)
        out.append(text)
    return out


def quoted(code, at):
    text = ""
    while code[at] != '"':
        if code[at] == "\\":
            text, at = text + code[at:at + 2], at + 2
        elif code[at:at + 2] == "${":
            text, at = text + "\0", beyond(code, at + 2)
        elif name := re.compile(r"\$[a-z_]\w*").match(code, at):
            text, at = text + "\0", name.end()
        else:
            text, at = text + code[at], at + 1
    return text, at + 1


def beyond(code, at):
    depth = 1
    while depth:
        if code[at] == '"':
            _, at = quoted(code, at + 1)
            continue
        depth += (code[at] == "{") - (code[at] == "}")
        at += 1
    return at
