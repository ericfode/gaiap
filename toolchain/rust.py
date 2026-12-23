"""Turn the Rattle crates into Rust, build them with rustc and compare both programs on every test."""

import argparse
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path


LIBRARY = {"core", "std", "alloc", "os", "access", "global", "heap"}
MISSING = """pub fn chunk_at_mut<T, const N: usize>(slice: &mut [T], start: usize) -> &mut [T; N] {
    slice[start..].first_chunk_mut().expect("A chunk lies inside its slice")
}
"""
TOKEN = re.compile(
    r"""(?P<space>\s+|//[^\n]*)
      | (?P<text>[bc]*"(?:[^"\\]|\\.)*"|[bc]*r(?P<hashes>\#*)".*?"(?P=hashes))
      | (?P<char>b?'(?:[^'\\\n]|\\x[0-9a-fA-F]{2}|\\u\{[0-9a-fA-F_]+\}|\\.)')
      | (?P<word>'?(?:r\#)?[^\W\d]\w*)
      | (?P<number>\d\w*)
      | (?P<mark>.)""", re.X | re.S)
MARKS = {"dialect", "targets", "total", "partial", "never_panics", "unconfined"}
CLAUSES = {"requires", "ensures", "panics_only_if", "total_if", "always", "canceled", "spec"}
ONLY_PROOF = {"Model", "Unconditional"}
MANIFEST = """[package]
name = "{name}"
version = "0.0.0"
edition = "2024"

[{kind}]
name = "{name}"
path = "{root}"

[dependencies]
{deps}"""
WORKSPACE = """[workspace]
resolver = "3"
members = [{members}]

[profile.release]
overflow-checks = true
panic = "abort"
debug = "line-tables-only"
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Folder for the Rust workspace, kept between runs")
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--checkout", type=Path, default=Path("."), help="Rattle source tree, for crates that live in it and tests that build")
    parser.add_argument("--cache", type=Path, help="Folder with proofs, for tests that build")
    parser.add_argument("--against", type=Path, help="The Rattle program: run every test on both and compare")
    parser.add_argument("--built", action="store_true", help="Compare only, with the Rust program built before")
    args = parser.parse_args()
    output = args.output.resolve()
    program = output / "target/release" / program_name(args.project)
    if not args.built:
        write_workspace(args.project.resolve(), args.checkout, output)
        subprocess.run(["cargo", "build", "--release", "--offline", "--quiet"], cwd=output, check=True,
                       env={**os.environ, "RUSTC_BOOTSTRAP": "1", "RUSTFLAGS": "--cap-lints=allow"})
        print(program)
    if args.against:
        tools = [args.checkout.resolve(), "--project", args.project.resolve(), "--cache", args.cache or output]
        compare(output, args.against.resolve(), program, tools)


def rows(project):
    return tomllib.loads((project / "crates.toml").read_text())["crate"]


def program_name(project):
    return next(name for name, row in rows(project).items() if row.get("binary"))


def source(name, row, project, checkout):
    folder = checkout.resolve() / "rattle" / row["checkout"] if "checkout" in row else project / row["path"]
    if not folder.is_dir():
        raise SystemExit(f"{name} is not in {folder}")
    return folder / "src"


def write_workspace(project, checkout, output):
    missing, twin = output / "crates/missing", output / "crates/twin"
    members = ", ".join(f'"crates/{name}"' for name in (*rows(project), "missing", "twin"))
    wanted = {output / "Cargo.toml": WORKSPACE.format(members=members), missing / "src/lib.rs": MISSING,
              missing / "Cargo.toml": MANIFEST.format(name="missing", kind="lib", root="src/lib.rs", deps=""),
              twin / "src/main.rs": Path(__file__).resolve().with_name("twin.rs").read_text(),
              twin / "Cargo.toml": MANIFEST.format(name="twin", kind="[bin]", root="src/main.rs", deps="")}
    for name, row in rows(project).items():
        kind, root = ("[bin]", "src/main.rs") if row.get("binary") else ("lib", "src/lib.rs")
        folder = output / "crates" / name
        base = source(name, row, project, checkout)
        texts = {folder / "src" / path.relative_to(base).with_suffix(".rs"):
                 plain(path.read_text(), path).replace("core::slice::chunk_at_mut", "missing::chunk_at_mut")
                 for path in sorted(base.rglob("*.r[st]"))}
        whole = "".join(texts.values())
        texts |= {folder / "src" / path.relative_to(base): path.read_text() for path in sorted(base.rglob("*.txt"))}
        if "core::simd" in whole:
            texts[folder / root] = "#![feature(portable_simd)] " + texts[folder / root]
        deps = "".join(f'{dep} = {{ path = "../{dep}" }}\n' for dep in ("missing", *row["deps"])
                       if dep not in LIBRARY and re.search(rf"\b{dep}::", whole))
        wanted |= {folder / "Cargo.toml": MANIFEST.format(name=name, kind=kind, root=root, deps=deps), **texts}
    for path in (output / "crates").rglob("*"):
        if path.is_file() and path not in wanted:
            path.unlink()
    for path, text in wanted.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_text() != text:
            path.write_text(text)


def plain(text, path="source"):
    return "".join(Stripper(text, path).run())


class Stripper:
    def __init__(self, text, path):
        self.tokens = [(m.lastgroup if m.lastgroup != "hashes" else "text", m[0]) for m in TOKEN.finditer(text)]
        self.path = path
        self.out = []
        self.depth = 0
        self.header = None

    def run(self):
        at = 0
        while at < len(self.tokens):
            end = self.proof_until(at)
            if end is None:
                kind, word = self.tokens[at]
                self.follow(word)
                self.out.append(word)
                at += 1
            else:
                self.out.append("\n" * sum(word.count("\n") for _, word in self.tokens[at:end]))
                at = end
        return self.out

    def follow(self, word):
        if word == "fn":
            self.header = self.depth
        elif word in "([{":
            if word == "{" and self.header == self.depth:
                self.header = None
            self.depth += 1
        elif word in ")]}":
            self.depth -= 1
        elif word == ";" and self.header == self.depth:
            self.header = None

    def word(self, at):
        return self.tokens[at][1] if at < len(self.tokens) else ""

    def after(self, at):
        at += 1
        while at < len(self.tokens) and self.tokens[at][0] == "space":
            at += 1
        return at

    def proof_until(self, at):
        kind, word = self.tokens[at]
        if word == "#":
            return self.attribute(at)
        if word == "+" and self.word(self.after(at)) in ("Drop", *ONLY_PROOF):
            return self.after(at) + 1
        if kind != "word":
            return None
        if word == "ghost":
            return self.ghost(self.after(at))
        if word == "prove" and self.word(self.after(at)) == "!":
            return self.closed(self.after(self.after(at)), ";")
        if word in CLAUSES:
            return self.clause(word, at)
        if word in ("impl", "use"):
            stop = at
            while self.word(stop) not in ("{", ";", ""):
                stop += 1
            names = [w for k, w in self.tokens[at:stop] if k == "word"]
            if word == "use" and names[-1] in ONLY_PROOF:
                return stop + 1
            if word == "impl" and "for" in names and names[names.index("for") - 1] in ONLY_PROOF:
                return self.closed(stop, "")
        return None

    def attribute(self, at):
        start = self.after(at)
        if self.word(start) == "!":
            start = self.after(start)
        if self.word(start) != "[":
            return None
        end = self.matching(start, "[", "]")
        inside = [w for k, w in self.tokens[start + 1:end - 1] if k != "space"]
        if inside[0] in MARKS:
            return end
        if inside[0] == "derive" and "Drop" in inside:
            kept = [w for w in inside[2:-1] if w not in (",", "Drop")]
            if kept:
                self.out.append(f"#[derive({', '.join(kept)})]")
            return end
        return None

    def ghost(self, at):
        if self.tokens[at][0] == "word":
            at = self.after(at)
            if self.word(at) not in (":", "="):
                raise ValueError(f"{self.path}: ghost code of an unknown shape")
            at = self.after(at)
        return self.closed(at, ";,")

    def clause(self, word, at):
        next_at = self.after(at)
        if self.word(next_at) == "*":
            next_at = self.after(next_at)
        elif self.tokens[next_at][0] == "word":
            next_at = self.after(next_at)
        if self.word(next_at) != "{" or (word not in ("requires", "ensures") and self.header != self.depth):
            return None
        return self.closed(next_at, "")

    def closed(self, at, tail):
        if self.word(at) != "{":
            raise ValueError(f"{self.path}: expected proof text in braces")
        end = self.matching(at, "{", "}")
        following = end if end < len(self.tokens) and self.tokens[end][0] != "space" else self.after(end)
        return following + 1 if tail and self.word(following) and self.word(following) in tail else end

    def matching(self, at, opening, closing):
        depth = 0
        while at < len(self.tokens):
            depth += (self.word(at) == opening) - (self.word(at) == closing)
            at += 1
            if depth == 0:
                return at
        raise ValueError(f"{self.path}: a bracket is never closed")


def compare(output, first, second, tools):
    log, twin, wrapper = output / "twin.log", output / "target/release/twin", output / "twin"
    if subprocess.run([twin, log, "true", "false"], capture_output=True).returncode == 0:
        raise SystemExit("The comparison cannot tell true from false")
    log.unlink()
    wrapper.write_text(f'#!/bin/sh\nexec "{twin}" "{log}" "{first}" "{second}" "$@"\n')
    wrapper.chmod(0o755)
    build = Path(__file__).resolve().with_name("build.py")
    status = subprocess.call([sys.executable, "-B", build, *tools, "check", wrapper])
    seen = log.read_text().splitlines() if log.exists() else []
    differ = [line for line in seen if line != "same"]
    print("\n".join(differ[:20]))
    print(f"{len(seen)} runs compared, {len(differ)} differ")
    if differ:
        raise SystemExit("The two programs differ")
    if status or not seen:
        raise SystemExit("A test failed, so the comparison is not complete")


if __name__ == "__main__":
    main()
