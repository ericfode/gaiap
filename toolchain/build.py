"""Compile, try and prove GAIAP's Rattle crates on x86-64 Linux."""

import argparse
import contextlib
import fcntl
import hashlib
import os
import re
import resource
import shutil
import struct
import subprocess
import sys
import time
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


COMPILER = "f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0"
ANTT = {"std": "lib", "text": "lib/native-text", "native": "lib/native",
        "reals": "lib/reals", "collections": "port/collections", "seplogic": "port/seplogic"}
RUNTIME = {
    "core": (),
    "os": ("core",),
    "access": ("core", "os"),
    "global": ("core",),
    "alloc": ("core", "global"),
    "heap": ("core", "access", "os"),
    "std": ("core", "access", "alloc", "global", "heap", "os"),
}
DEPTH = {"core": 2, "os": 1, "access": 0, "alloc": 6, "heap": 4, "std": 9}
APART = {"public_feed.py": "it reads the public game files"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, help="Rattle source tree containing rattle/, antt/, x86-model/")
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--cache", type=Path, required=True, help="Build directory, reusable between runs")
    parser.add_argument("--trials", type=Path, help="Keep the state of trials here and not in the cache")
    parser.add_argument("--threads", type=int, default=min(4, os.cpu_count() or 1))
    parser.add_argument("--slots", type=int, default=3, help="Proof steps that may run at once over this cache")
    parser.add_argument("--fresh", action="store_true", help="Refuse a cache that already holds anything")
    steps = parser.add_subparsers(dest="step", required=True)
    quick = steps.add_parser("build", help="Compile and link everything without proofs, in seconds")
    quick.add_argument("--output", type=Path, required=True)
    trial = steps.add_parser("trial", help="Report the open goals of one crate and write no theorem")
    trial.add_argument("crate")
    trial.add_argument("--only", help="Prove only the functions with this prefix")
    prove = steps.add_parser("prove", help="Check contracts, proofs and types of these crates and all below them")
    prove.add_argument("crates", nargs="*")
    verdict = steps.add_parser("verdict", help="Prove everything and link the checked executable")
    verdict.add_argument("--output", type=Path, required=True)
    tests = steps.add_parser("check", help="Run every test in tests/ on a built program")
    tests.add_argument("program", type=Path)
    tests.add_argument("--only", default="", help="Run only the tests whose names start with this")
    tests.add_argument("--with", dest="words", nargs=argparse.REMAINDER, default=[], help="Give all that follows to the one chosen test")
    args = parser.parse_args()
    soft, hard = resource.getrlimit(resource.RLIMIT_STACK)
    if soft != resource.RLIM_INFINITY and soft < 2**26:
        resource.setrlimit(resource.RLIMIT_STACK, (2**26, hard))
    for name in ("checkout", "project", "cache"):
        setattr(args, name, getattr(args, name).resolve())
    if args.step == "check":
        if not args.program.is_file():
            parser.error(f"{args.program} is missing. Build it first.")
        tools = {"GAIAP_PROJECT": args.project, "GAIAP_PROGRAM": args.program.resolve(), "GAIAP_COMPILER": args.checkout, "GAIAP_PROOFS": args.cache}
        return check(args.only, args.words, tools)
    if getattr(args, "output", None):
        args.output = args.output.resolve()
    args.cache.mkdir(parents=True, exist_ok=True)
    if args.fresh and any(args.cache.iterdir()):
        parser.error("Supply an empty --cache so no previously checked artifacts are trusted.")
    if hashlib.sha256((args.checkout / "rattle/build/rattle").read_bytes()).hexdigest() != COMPILER:
        parser.error("Unexpected Rattle compiler. Check the pinned build and its source.")
    work = Workshop(args.project, args.cache, (args.trials or args.cache / "trials").resolve(), args.threads, args.slots)
    work.enter(args.checkout, args.project)
    if args.step == "build":
        work.build(args.output)
    elif args.step == "trial":
        work.trial(args.crate, args.only)
    elif args.step == "prove":
        work.prove(args.crates or [c.name for c in work.crates.values() if not c.runtime and not c.binary])
    else:
        work.verdict(args.output)
    print(f"Peak compiler RSS {resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss // 1024} MiB")


def check(only, extra, tools):
    project = tools["GAIAP_PROJECT"]
    env = {**os.environ, **tools, "PATH": f"{project}/toolchain/inside:{os.environ['PATH']}"}
    tests = sorted((project / "tests").glob("*.py"))
    helpers = {test for test in tests for owner in tests if test.stem.startswith(f"{owner.stem}_")}
    chosen = [test for test in tests if test.stem == only or test.stem.startswith(only) and test not in helpers]
    if not chosen:
        raise SystemExit(f"No test starts with {only}")
    if extra and len(chosen) > 1:
        raise SystemExit("Choose one test with --only before --with")
    failed = []
    for test in chosen:
        words = [*argument(test.read_text(), str(tools["GAIAP_PROGRAM"]), extra), *extra]
        if test.name in APART and not words:
            print(f"Run {test.name} on its own: {APART[test.name]}", flush=True)
            continue
        print(" ".join([test.name, *words]), flush=True)
        if subprocess.call([sys.executable, "-B", str(test), *words], cwd=project, env=env):
            failed.append(test.name)
    if failed:
        raise SystemExit(f"Failed: {', '.join(failed)}")


def argument(text, program, extra):
    if "--invented" in text:
        return ["--invented"]
    asks = re.search(r"\bargv(\[1\]|\.pop\(1\))", text) and '"tc"' not in text and "--planted" not in extra
    return [program] if asks else []


class Crate:
    def __init__(self, name, folder, deps, runtime=False, binary=False):
        self.name = name
        self.folder = folder
        self.deps = tuple(deps)
        self.runtime = runtime
        self.binary = binary
        self.root = folder / ("src/main.rt" if binary else "src/lib.rt")

    def sources(self):
        proofs = modules(self.folder, "proofs")
        specs = modules(self.folder, "specs") + modules(self.folder, "lemmas", "Lemmas/")
        specs += ["../proofs/" + module for module in proofs if module.startswith(("Impls/", "Impls.antt="))]
        return specs, proofs

    def content(self):
        for part in ("src", "specs", "lemmas", "proofs"):
            for path in sorted((self.folder / part).rglob("*"), key=str):
                if path.is_file():
                    yield str(path.relative_to(self.folder)), path.read_bytes()
        if self.runtime:
            yield "BUILD.bazel", (self.folder / "BUILD.bazel").read_bytes()

    def depth(self):
        return ["--max-type-depth", str(DEPTH[self.name])] if self.name in DEPTH else []

    def tracking(self):
        return [] if self.runtime else ["--untracked"]

    def place(self):
        return "" if self.runtime else f" {self.folder}"


def modules(folder, part, prefix=""):
    base = folder / part
    return [f"{prefix}{f.relative_to(base)}={f}" for f in sorted(base.rglob("*.antt"), key=str)]


def arguments(flag, values):
    return [token for value in values for token in (flag, value)]


def project_crates(project):
    crates = {name: Crate(name, Path("library") / name, deps, runtime=True) for name, deps in RUNTIME.items()}
    for name, row in tomllib.loads((project / "crates.toml").read_text())["crate"].items():
        folder = Path(row["checkout"] if "checkout" in row else row["path"])
        if "path" in row and folder.parts[0] != "crates":
            raise SystemExit(f"crates.toml puts {name} in {folder}, which is not under crates/")
        crates[name] = Crate(name, folder, row["deps"], binary=row.get("binary", False))
    return crates


class Workshop:
    def __init__(self, project, cache, trials, threads, slots):
        self.cache = cache
        self.trials = trials
        self.threads = threads
        self.slots = slots
        self.crates = project_crates(project)
        self.digests = {}
        self.logic = {}

    def enter(self, checkout, project):
        folder = self.cache / "views" / hashlib.sha256(f"{checkout}\n{project}".encode()).hexdigest()[:20]
        with self.once(folder, "links") as needed:
            if needed:
                for path in (*(checkout / "rattle").iterdir(), checkout / "x86-model", project / "crates"):
                    (folder / path.name).unlink(missing_ok=True)
                    (folder / path.name).symlink_to(path)
        os.chdir(folder)

    def below(self, name):
        found = []
        for dep in self.crates[name].deps:
            found += [c for c in (*self.below(dep), dep) if c not in found]
        return found

    def digest(self, name):
        if name not in self.digests:
            crate = self.crates[name]
            total = hashlib.sha256(f"{COMPILER} {name} {crate.depth()} {crate.binary}{''.join(crate.tracking())}{crate.place()}\n".encode())
            for dep in crate.deps:
                total.update(self.digest(dep).encode())
            for path, content in crate.content():
                total.update(f"{path} {len(content)}\n".encode() + content)
            self.digests[name] = total.hexdigest()
        return self.digests[name]

    def file(self, name, ext):
        return self.cache / "crates" / f"{name}-{self.digest(name)[:20]}" / f"{name}.{ext}"

    def files(self, names, ext):
        return [self.file(name, ext) for name in names]

    def run(self, step, name, output, *flags):
        with self.slot():
            start = time.monotonic()
            args = ["build/rattle", step, "--crate-name", name, "--threads", str(self.threads),
                    "--output", output, *flags]
            done = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
        print(f"{done.stdout}{step} {name} {time.monotonic() - start:.1f}s\n", end="", flush=True)
        if done.returncode:
            raise SystemExit(f"{name} {step} failed ({done.returncode})")

    @contextlib.contextmanager
    def slot(self):
        folder = self.cache / "slots"
        folder.mkdir(exist_ok=True)
        while True:
            for number in range(self.slots):
                with open(folder / str(number), "w") as lock:
                    try:
                        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    except BlockingIOError:
                        continue
                    yield
                    return
            time.sleep(0.2)

    @contextlib.contextmanager
    def once(self, folder, label):
        folder.mkdir(parents=True, exist_ok=True)
        with open(folder / "lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            done = folder / f"{label}.done"
            if done.exists():
                yield False
            else:
                yield True
                done.touch()

    def step(self, step, name, output, *flags):
        with self.once(output.parent, step) as needed:
            if needed:
                self.run(step, name, output, *flags)
                shutil.rmtree(Path(f"{output}.cache"), ignore_errors=True)

    def build(self, output):
        output.parent.mkdir(parents=True, exist_ok=True)
        binary = next(c.name for c in self.crates.values() if c.binary)
        order = self.below(binary) + [binary]
        roots = [",".join([f"{name}={self.crates[name].root}", *self.crates[name].deps]) for name in order]
        self.run("build", binary, output, "--unproved", "--library-crates", ",".join(RUNTIME), *roots)

    def check_logic(self, mode):
        if mode not in self.logic:
            table = self.cache / "table"
            with self.once(table, "table") as needed:
                if needed:
                    call_table(table / "src")
            hashes, flags = logic_sources(table / "src", mode)
            text = "\n".join(hashes) + "\n"
            folder = self.cache / f"{mode}-{hashlib.sha256(text.encode()).hexdigest()[:20]}"
            with self.once(folder, "logic") as needed:
                (folder / "hashes").write_text(text)
                options = ["--logic-hashes", folder / "hashes", *flags]
                if needed:
                    (folder / "checked").mkdir(exist_ok=True)
                    self.run("logic", "checked_logic", folder / "checked", *options)
            self.logic[mode] = [*options, "--checked-logic", folder / "checked"]
        return self.logic[mode]

    def interfaces(self, name):
        for dep in self.crates[name].deps:
            self.interface(dep)
        deps = self.crates[name].deps
        return [*arguments("--interface", self.files(deps, "rti")),
                *arguments("--codegen-interface", self.files(deps, "rtc"))]

    def interface(self, name):
        crate = self.crates[name]
        std = ["--library-crates", name] if crate.runtime else []
        self.step("interface", name, self.file(name, "rti"), *std, "--codegen-output", self.file(name, "rtc"),
                  *self.interfaces(name), crate.root)

    def contracts(self, name):
        crate = self.crates[name]
        self.interface(name)
        for dep in self.below(name):
            self.contracts(dep)
        library = [c for c in (*self.below(name), name) if self.crates[c].runtime]
        self.step("contracts", name, self.file(name, "contracts"), *crate.tracking(), *self.check_logic("logic"), *crate.depth(),
                  *self.interfaces(name), *arguments("--contracts", self.files(self.below(name), "contracts")),
                  "--library-crates", ",".join(library), *arguments("--antt", crate.sources()[0]), crate.root)

    def prove(self, names):
        order = []
        for name in names:
            order += [c for c in (*self.below(name), name) if c not in order]
        for name in order:
            self.contracts(name)
        with ThreadPoolExecutor(self.slots) as pool:
            failed = [error for step in [pool.submit(self.theorem, name) for name in order] if (error := step.exception())]
        if failed:
            raise SystemExit("\n".join(map(str, failed)))

    def theorem(self, name):
        crate = self.crates[name]
        logic = self.check_logic("logic")
        contracts = arguments("--contracts", self.files(self.below(name), "contracts"))
        flags = ["--library-crates", name, "--sliced"] if crate.runtime else []
        if crate.runtime:
            match = re.search(r"unproved\s*=\s*\[([^\]]*)\]", (crate.folder / "BUILD.bazel").read_text())
            if match:
                flags += arguments("--unproved-module", re.findall(r'"([^"]+)"', match[1]))
        self.step("theorem", name, self.file(name, "theorem"), *crate.tracking(), *logic, *crate.depth(), *self.interfaces(name),
                  *contracts, *flags, "--contracts", self.file(name, "contracts"),
                  *arguments("--antt", crate.sources()[1]), crate.root)
        sliced = ["--sliced"] if crate.runtime else []
        self.step("typing", name, self.file(name, "typing"), *crate.tracking(), *logic, *contracts, *sliced, self.file(name, "theorem"))

    def trial(self, name, only):
        crate = self.crates[name]
        for dep in self.below(name):
            self.contracts(dep)
        specs, proofs = crate.sources()
        state = self.trials / hashlib.sha256(str(crate.folder.resolve()).encode()).hexdigest()[:20]
        state.mkdir(parents=True, exist_ok=True)
        library = ["--library-crates", name] if crate.runtime else []
        with open(state / "lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.run("theorem", name, state / "theorem", "--trial", "--untracked", *self.check_logic("logic"),
                     *library, *crate.depth(), *self.interfaces(name),
                     *arguments("--contracts", self.files(self.below(name), "contracts")),
                     *arguments("--records", self.files(self.below(name), "contracts.records")),
                     *arguments("--spec", specs), *arguments("--antt", proofs),
                     *(["--only", only] if only else []), crate.root)

    def verdict(self, output):
        output.parent.mkdir(parents=True, exist_ok=True)
        binary = next(c for c in self.crates.values() if c.binary)
        below = self.below(binary.name)
        self.prove(below)
        specs, proofs = binary.sources()
        self.step("theorem", binary.name, self.file(binary.name, "theorem"), "--untracked", *self.check_logic("logic"),
                  *self.interfaces(binary.name), *arguments("--contracts", self.files(below, "contracts")),
                  *arguments("--spec", specs), *arguments("--antt", proofs), binary.root)
        theorems = [self.file(name, "theorem" if self.crates[name].runtime else "typing") for name in below]
        self.run("verdict", binary.name, output, *self.check_logic("linux"), "-O3", *theorems,
                 self.file(binary.name, "theorem"))


def logic_sources(table, mode):
    hashes = []
    flags = []
    for label, name in re.findall(r'"//([^"]+)": "([^"]+)"', Path("bazel/BUILD.bazel").read_text()):
        path = Path("antt") / ANTT[name] if label.startswith("antt:") else Path(label)
        folder = table if name == "RattleCallTable" else path / "src"
        files = sorted(folder.rglob("*.antt"), key=str)
        if not files:
            raise ValueError(f"No sources for {name}")
        content = b"".join(f.read_bytes() + b"\0" for f in files)
        digest = hashlib.sha256(struct.pack("<Q", len(content)) + content).hexdigest()
        hashes.append(" ".join([name, digest] + [str(f.relative_to(folder)) for f in files]))
        flags.extend(["--logic", f"{name}={folder}"])
        if name == {"logic": "RattleReordering", "linux": "RattleLinuxHost"}[mode]:
            return hashes, flags
    raise ValueError(f"No end of the {mode} libraries")


def call_table(folder):
    parents = {}
    for line in Path("logic/linux/table/model.lock").read_text().splitlines():
        digest, name = line.split()
        text = (Path("x86-model") / name).read_text()
        if text.startswith("-- Copyright "):
            text = re.sub(r"\A(?:--[^\n]*\n)*?-- (?:SPDX-License-Identifier: |Modified by )[^\n]*\n", "", text)
        if hashlib.sha256(text.encode()).hexdigest() != digest:
            raise ValueError(f"Unexpected x86 model source {name}")
        target = folder / name.split("/", 3)[3]
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_text(re.sub(r"\bX86(?:User)?\.([A-Z])", r"RattleCallTable.\1", text))
        parent = folder
        for part in target.relative_to(folder).with_suffix("").parts:
            parents.setdefault(parent, {})[part] = None
            parent /= part
    for parent, names in parents.items():
        if not parent.with_suffix(".antt").exists():
            (parent / "Lib.antt").write_text("".join(f"pub mod {name}\n" for name in names))


if __name__ == "__main__":
    main()
