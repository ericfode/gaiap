"""Replay the native Rattle proof stages for GAIAP on x86-64 Linux."""

import argparse
import hashlib
import os
import re
import resource
import shutil
import struct
import subprocess
from pathlib import Path


COMPILER = "f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0"
ANTT = {"std": "lib", "text": "lib/native-text", "native": "lib/native",
        "reals": "lib/reals", "collections": "port/collections", "seplogic": "port/seplogic"}
LIBRARIES = {
    "core": (),
    "os": ("core",),
    "access": ("core", "os"),
    "global": ("core",),
    "alloc": ("core", "global"),
    "heap": ("core", "access", "os"),
    "std": ("core", "access", "alloc", "global", "heap", "os"),
}
DEPTH = {"core": 2, "os": 1, "access": 0, "alloc": 6, "heap": 4, "std": 9}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, help="Rattle source tree containing rattle/, antt/, x86-model/")
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--cache", type=Path, required=True, help="Fresh, empty build directory")
    parser.add_argument("--threads", type=int, default=min(4, os.cpu_count() or 1))
    parser.add_argument("--kernel-only", action="store_true")
    args = parser.parse_args()
    if args.threads < 1:
        parser.error("Supply a positive worker count.")
    project = args.project.resolve()
    out = args.cache.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        parser.error("Supply an empty --cache so no previously checked artifacts are trusted.")
    os.chdir(args.checkout / "rattle")
    if hashlib.sha256(Path("build/rattle").read_bytes()).hexdigest() != COMPILER:
        parser.error("Unexpected Rattle compiler. Check the pinned build and its source.")
    soft, hard = resource.getrlimit(resource.RLIMIT_STACK)
    if soft != resource.RLIM_INFINITY and soft < 2**26:
        resource.setrlimit(resource.RLIMIT_STACK, (2**26, hard))
    build = Build(out, args.threads)
    build.check_logic(not args.kernel_only)
    build.library("core", Path("library/core"), ())
    build.library("witness", project / "kernel", ("core",))
    if not args.kernel_only:
        for name, dependencies in LIBRARIES.items():
            if name != "core":
                build.library(name, Path("library") / name, dependencies)
        build.binary(project)
    rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    print(f"Peak compiler RSS {rss // 1024} MiB")


def call_table(folder):
    parents = {}
    for line in Path("logic/linux/table/model.lock").read_text().splitlines():
        digest, name = line.split()
        text = (Path("../x86-model") / name).read_text()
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


def arguments(flag, values):
    return [token for value in values for token in (flag, value)]


def modules(root, folder, prefix=""):
    base = root / folder
    return [f"{prefix}{f.relative_to(base)}={f}" for f in sorted(base.rglob("*.antt"), key=str)]


def sources(folder):
    proofs = modules(folder, "proofs")
    specs = modules(folder, "specs") + modules(folder, "lemmas", "Lemmas/")
    specs += ["../proofs/" + module for module in proofs if module.startswith(("Impls/", "Impls.antt="))]
    return specs, proofs


class Build:
    def __init__(self, out, threads):
        self.out = out
        self.threads = threads
        self.flags = {}
        self.below = {}

    def run(self, step, name, output, *flags):
        print(f"Checking {name} {step}", flush=True)
        args = ["build/rattle", step, "--crate-name", name, "--threads", str(self.threads),
                "--output", self.out / output, *flags]
        status = subprocess.call(args)
        if status:
            raise SystemExit(f"{name} {step} failed ({status})")
        scratch = self.out / f"{output}.cache"
        if scratch.is_dir():
            shutil.rmtree(scratch)

    def check_logic(self, need_linux):
        table = self.out / "table"
        call_table(table)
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
            if name in ("RattleReordering", "RattleLinuxHost"):
                mode = "logic" if name == "RattleReordering" else "linux"
                if mode == "linux" and not need_linux:
                    return
                bundle = self.out / (mode + ".hashes")
                bundle.write_text("\n".join(hashes) + "\n")
                options = ["--logic-hashes", bundle, *flags]
                (self.out / mode).mkdir()
                self.run("logic", "checked_logic", mode, *options)
                self.flags[mode] = [*options, "--checked-logic", self.out / mode]

    def files(self, crates, ext):
        return [self.out / f"{name}.{ext}" for name in crates]

    def library(self, name, root, deps):
        runtime = name in LIBRARIES
        below = list(dict.fromkeys(c for dep in deps for c in (*self.below[dep], dep)))
        self.below[name] = below
        std = ["--library-crates", name] if runtime else []
        ri = arguments("--interface", self.files(deps, "rti"))
        rc = arguments("--codegen-interface", self.files(deps, "rtc"))
        source = root / "src/lib.rt"
        self.run("interface", name, name + ".rti", *std, "--codegen-output", self.out / (name + ".rtc"),
                 *ri, *rc, source)
        options = self.flags["logic"]
        depth = ["--max-type-depth", str(DEPTH[name])] if name in DEPTH else []
        contracts = arguments("--contracts", self.files(below, "contracts"))
        flags = [*options, *depth, *ri, *rc, *contracts]
        specs, proofs = sources(root)
        libs = below + ([name] if runtime else [])
        self.run("contracts", name, name + ".contracts", *flags, "--library-crates", ",".join(libs),
                 *arguments("--antt", specs), source)
        sliced = ["--sliced"] if runtime else []
        exclusions = []
        if runtime:
            config = (root / "BUILD.bazel").read_text()
            match = re.search(r"unproved\s*=\s*\[([^\]]*)\]", config)
            if match:
                exclusions = arguments("--unproved-module", re.findall(r'"([^"]+)"', match[1]))
        self.run("theorem", name, name + ".theorem", *flags, *std, *sliced, *exclusions, "--contracts",
                 self.out / (name + ".contracts"), *arguments("--antt", proofs), source)
        self.run("typing", name, name + ".typing", *options, *contracts, *sliced, self.out / (name + ".theorem"))

    def binary(self, project):
        specs, proofs = sources(project)
        deps = ("core", "std", "witness")
        ri = arguments("--interface", self.files(deps, "rti"))
        rc = arguments("--codegen-interface", self.files(deps, "rtc"))
        contracts = arguments("--contracts", self.files((*LIBRARIES, "witness"), "contracts"))
        self.run("theorem", "gaiap", "gaiap.theorem", *self.flags["logic"], *ri, *rc, *contracts,
                 *arguments("--spec", specs), *arguments("--antt", proofs), project / "src/main.rt")
        self.run("verdict", "gaiap", "gaiap", *self.flags["linux"], "--baseline",
                 *self.files(LIBRARIES, "theorem"), self.out / "witness.typing", self.out / "gaiap.theorem")


if __name__ == "__main__":
    main()
