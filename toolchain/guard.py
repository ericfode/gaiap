"""Refuse comments, private names, floats, dead links and code that no proof covers."""

import argparse
import ast
import gzip
import io
import os
import re
import subprocess
import tokenize
import tomllib
from pathlib import Path


TEXT = r'"(?:[^"\\]|\\.)*"'
SLASHES = r"(?P<comment>//[^\n]*|/\*.*?\*/)"
REGEX = r"(?<=[(,=:\[!&|?{};\n])[ \t]*/(?![/*])(?:[^/\\\n\[]|\\.|\[(?:[^\]\\\n]|\\.)*\])+/"
HASH = r"(?P<comment>(?:^|(?<=\s))#[^\n]*)|" + r'"(?:[^"\\\n]|\\.)*"' + r"|'[^'\n]*'"
SCRIPT = rf"{SLASHES}|{TEXT}|'(?:[^'\\\n]|\\.)*'|`(?:[^`\\]|\\.)*`|{REGEX}"
COMMENTS = {
    **dict.fromkeys((".rt", ".rs"), rf"{SLASHES}|{TEXT}|r(#*)\".*?\"\2|'(?:[^'\\\n]|\\[^\n]+?)'"),
    ".antt": rf"(?P<comment>(?:^|(?<=[\s(){{}}]))--[^\n]*|\{{-.*?-\}})|{TEXT}",
    ".sql": r"(?P<comment>--[^\n]*|/\*.*?\*/)|'(?:[^']|'')*'|" + r'"[^"]*"',
    **dict.fromkeys((".js", ".cjs", ".mjs", ".ts"), SCRIPT),
    **dict.fromkeys((".sh", ".yml", ".yaml", ".toml"), HASH),
}
SHAPES = {
    "a game id": r"\b(?!0{8})[0-9a-f]{32}\b",
    "a UUID": r"\b(?!0{8})[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\b",
    "a mail address": r"\b[\w.+-]+@[\w-]+\.[a-z]{2,}\b",
    "a network address": r"\b(?!127\.0\.0\.1\b)(?:\d{1,3}\.){3}\d{1,3}\b",
    "a key": r"\b(?:sk-|gh[opsu]_|github_pat_|xox[abp]-|AKIA|FlyV1 )[\w-]{8,}|BEGIN [A-Z ]*PRIVATE KEY",
}
RECORDED = {Path("docs/atlas/machine/test/recorded.js"): "a game id"}
UNPROVED = r"\b(?:unproved|axioms?|sorry|proved\s*=\s*[Ff]alse|extern)\b"
FLOATS = r"\bf(?:32|64)\b|(?<![\w.])\d[\d_]*\.\d"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--private", type=Path, help="A file outside the project with one private name a line")
    args = parser.parse_args()
    private = args.private.read_text() if args.private else os.environ.get("PRIVATE_NAMES", "")
    texts = {path: readable(args.project / path) for path in tracked(args.project)}
    found = sorted(problems(args.project, texts, private.splitlines()))
    print("\n".join(found))
    closed = [str(path) for path, text in texts.items() if text is None]
    if closed:
        print(f"Not text, so only their names were checked: {', '.join(closed)}")
    if not private.strip():
        print("No list of private names was given, so names were checked by shape alone.")
    if found:
        raise SystemExit(f"{len(found)} problem{'s' * (len(found) > 1)}")


def problems(project, texts, private):
    places = {str(place) for path in texts for place in (path, *path.parents)}
    for path in texts:
        for _, message in names(str(path), private):
            yield f"{path}: its name holds {message}"
    texts = {path: text for path, text in texts.items() if text is not None}
    for path, text in texts.items():
        for at, message in [*comments(path, text), *names(text, private, RECORDED.get(path)), *doubts(path, text), *dead_links(places, path, text)]:
            yield f"{path}:{text.count(chr(10), 0, at) + 1}: {message}"
    yield from uncovered(project, texts)


def tracked(project):
    listed = ["git", "-c", "safe.directory=*", "ls-files", "-z", "--cached", "--others", "--exclude-standard"]
    names = subprocess.run(listed, cwd=project, check=True, capture_output=True, text=True).stdout
    return sorted({Path(name) for name in names.split("\0") if name and (project / name).is_file()})


def readable(path):
    try:
        with gzip.open(path, "rt") if path.suffix == ".gz" else path.open() as file:
            return file.read()
    except UnicodeDecodeError:
        return None
    except (gzip.BadGzipFile, EOFError) as error:
        raise SystemExit(f"{path}: {error}")


def comments(path, text):
    if path.suffix == ".py":
        yield from python_comments(text)
    elif path.suffix in COMMENTS and path.parts[0] != "docs":
        for match in re.finditer(COMMENTS[path.suffix], text, re.M | re.S):
            if match["comment"] and not (match.start() == 0 and text.startswith("#!/")):
                yield match.start("comment"), "a comment"


def python_comments(text):
    starts = [0]
    for line in text.splitlines(keepends=True):
        starts.append(starts[-1] + len(line))
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type == tokenize.COMMENT:
            yield starts[token.start[0] - 1], "a comment"
    tree = ast.parse(text)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            words = ast.get_docstring(node)
            if words and (node is not tree or "\n" in words):
                yield starts[node.body[0].lineno - 1], "a docstring, where only one line at the top is allowed"


def names(text, private, known=None):
    for kind, shape in SHAPES.items():
        for match in re.finditer(shape, text):
            if kind != known and not match[0].endswith("@anthropic.com"):
                yield match.start(), f"what looks like {kind}"
    words = [spellings(name.strip()) for name in private if name.strip()]
    if words:
        for match in re.finditer(rf"(?<![^\W_])(?:{'|'.join(words)})(?![^\W_])", text, re.I):
            yield match.start(), "a private name"


def spellings(name):
    return r"[\s_-]*".join(map(re.escape, re.findall(r"[^\s_-]+", name))) or re.escape(name)


def doubts(path, text):
    if path.parts[0] == "crates" and path.suffix in (".rt", ".antt"):
        text = re.sub(TEXT, lambda quoted: re.sub(r"[^\n]", " ", quoted[0]), text, flags=re.S)
        for match in re.finditer(UNPROVED, text):
            yield match.start(), f"{match[0]!r}, which can leave something unproved"
        if path.suffix == ".rt":
            for match in re.finditer(FLOATS, text):
                yield match.start(), "a float"


def dead_links(places, path, text):
    if path.suffix == ".md":
        for match in re.finditer(r"\]\((?![a-z]+:|#)([^)\s#]+)", text):
            if os.path.normpath(path.parent / match[1]) not in places:
                yield match.start(), f"a link to {match[1]}, which is not in the project"


def uncovered(project, texts):
    rows = tomllib.loads((project / "crates.toml").read_text())["crate"]
    needed = {name for name, row in rows.items() if row.get("binary")}
    waiting = list(needed)
    while waiting:
        for dep in rows.get(waiting.pop(), {}).get("deps", ()):
            if dep in rows and dep not in needed:
                needed.add(dep)
                waiting.append(dep)
    for name in rows.keys() - needed:
        yield f"crates.toml: the program does not use {name}, so its check never proves it"
    for name, row in rows.items():
        if "path" in row and f"<b>{name}</b>" not in texts.get(Path("AGENTS.md"), ""):
            yield f"AGENTS.md: the map of the crates does not show {name}"
    homes = {Path(rows[name]["path"]): rows[name] for name in needed if "path" in rows[name]}
    compiled = {file for home, row in homes.items() for file in module_tree(texts, home, row)}
    read = {home / part for home in homes for part in ("specs", "lemmas", "proofs")}
    tests = "".join(text for path, text in texts.items() if path.parts[0] == "tests")
    for path in texts:
        home = next((folder.parent for folder in path.parents if folder.name == "src"), None)
        tried = home not in homes and f'"{home}"' in tests
        if path.suffix == ".rt" and path not in compiled and not tried:
            yield f"{path}: no crate of the program compiles this file, so nothing proves it"
        if path.suffix == ".antt" and not read & set(path.parents):
            yield f"{path}: no crate of the program reads this file, so it proves nothing"


def module_tree(texts, home, row):
    waiting = [home / "src" / ("main.rt" if row.get("binary") else "lib.rt")]
    root = waiting[0]
    while waiting:
        path = waiting.pop()
        yield path
        folder = path.parent if path == root else path.with_suffix("")
        for name in re.findall(r"\bmod\s+(\w+)\s*;", texts.get(path, "")):
            waiting.append(folder / f"{name}.rt")


if __name__ == "__main__":
    main()
