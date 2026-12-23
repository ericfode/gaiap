"""Planted mistakes that the guard must report, Rattle that must turn into the right Rust, and the tools that tests may use."""

import gzip
import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


FOLDER = Path(__file__).resolve().parents[1] / "toolchain"
CLEAN = {
    "crates.toml": '[crate.lamp]\npath = "crates/lamp"\ndeps = ["core"]\n\n'
                   '[crate.aurora]\npath = "crates/aurora"\ndeps = ["core", "lamp"]\nbinary = true\n',
    "crates/lamp/src/lib.rt": 'pub mod wick;\npub const LINK: &str = "https://example.org/unproved";\n',
    "crates/lamp/src/wick.rt": "pub mod flame;\npub const SLASH: char = '/';\npub fn pair(r: &((u8, u8), u8)) -> u8 { r.0.1 }\n",
    "crates/lamp/src/wick/flame.rt": "pub fn same<'a>(text: &'a str) -> &'a str { text }\n",
    "crates/lamp/proofs/Lib.antt": 'x--y = text "-- no comment"\n',
    "crates/aurora/src/main.rt": 'fn main() { print!("{}", "0.3 // of a lot"); }\n',
    "rows.sql": "select '--', \"/*\" from entries;\n",
    "check.cjs": "const strip = text.replace(/\\/\\/.*/, '//').split(`/*`);\n",
    "run.sh": "#!/usr/bin/env bash\necho ${#words[@]} \"# no\" '# no' $#\n",
    ".github/workflows/a.yml": "name: Lantern's checks\non: [push]\n",
    "tests/a.py": '"""One line."""\nMARK = "#"\nPROBE = "crates/lamp/probe"\n',
    "crates/lamp/probe/src/lib.rt": "pub mod light;\n",
    "crates/lamp/probe/src/light.rt": "pub fn lit() -> bool { true }\n",
    "AGENTS.md": "<b>aurora</b> calls <b>lamp</b> and <b>spare</b>\n",
    "fills.json": '{"id": "%s"}\n' % ("0" * 8 + "0123456789abcdef" + "0" * 8),
    "docs/guide.md": "[Crates](../crates.toml) · [Lamp](../crates/lamp) · [Site](https://example.org) · [Below](#below)\n",
}
PLANTED = [
    ("crates/lamp/src/lib.rt", "pub const A: u8 = 1; // one", "a comment"),
    ("crates/lamp/src/lib.rt", "/* one\ntwo */", "a comment"),
    ("crates/lamp/src/lib.rt", "pub const A: f64 = 1;", "a float"),
    ("crates/lamp/src/lib.rt", "pub const A: Cost = 1.5;", "a float"),
    ("crates/lamp/src/lib.rt", 'extern "C" { fn now() -> u64; }', "unproved"),
    ("crates/lamp/proofs/Lib.antt", "x = y -- because", "a comment"),
    ("crates/lamp/proofs/Lib.antt", "{- because -}", "a comment"),
    ("crates/lamp/proofs/Lib.antt", "axiom luck : ⊥", "unproved"),
    ("rows.sql", "-- all rows", "a comment"),
    ("check.cjs", "run(); // now", "a comment"),
    ("run.sh", "run # now", "a comment"),
    (".github/workflows/a.yml", "jobs: {} # none", "a comment"),
    ("tests/a.py", "x = 1  # one", "a comment"),
    ("tests/a.py", 'def f():\n    """Say more."""', "a docstring"),
    ("notes.md", "The base of Velvet Anvil Mining", "a private name"),
    ("notes.md", "bound for velvet-anvil", "a private name"),
    ("rows.sql", "select velvet_anvil_stock from entries;", "a private name"),
    ("notes.md", "id " + "0123456789abcdef" * 2, "a game id"),
    ("notes.md", "write to someone" + "@example.org", "a mail address"),
    ("feed/players.ndjson.gz", "id " + "0123456789abcdef" * 2, "a game id"),
    ("feed/players.ndjson.gz", "Velvet Anvil", "a private name"),
    ("feed/VelvetAnvil.json", "{}", "its name holds a private name"),
    ("docs/guide.md", "[Wick](wick.rt#L3)", "a link to wick.rt"),
    ("crates/lamp/src/spare.rt", "pub fn spare() {}", "nothing proves it"),
    ("crates/spare/src/spare.rt", "pub fn spare() {}", "nothing proves it"),
    ("crates/lamp/Spare.antt", "x = y", "proves nothing"),
    ("crates.toml", '[crate.spare]\npath = "crates/spare"\ndeps = ["core"]', "never proves it"),
]


def load(name):
    spec = importlib.util.spec_from_file_location(name, FOLDER / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Guard(unittest.TestCase):
    def found(self, files):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            subprocess.run(["git", "init", "--quiet", folder], check=True)
            for name, text in files.items():
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_bytes(gzip.compress(text.encode()) if name.endswith(".gz") else text.encode())
            guard = load("guard")
            texts = {path: guard.readable(root / path) for path in guard.tracked(root)}
            return list(guard.problems(root, texts, ["Velvet Anvil"]))

    def test_clean_project_passes(self):
        self.assertEqual(self.found(CLEAN), [])

    def test_each_planted_mistake_is_the_only_one_found(self):
        for path, text, message in PLANTED:
            with self.subTest(path=path, text=text):
                before = CLEAN.get(path, "")
                found = self.found({**CLEAN, path: f"{before}{text}\n"})
                self.assertEqual(len(found), 1, found)
                self.assertIn(message, found[0])
                if not path.endswith((".toml", "spare.rt", "Spare.antt", "Anvil.json")):
                    lines = before.count("\n") + 1 + text[:text.find('"""') + 1].count("\n")
                    self.assertIn(f"{path}:{lines}:", found[0])

    def test_the_map_shows_every_crate(self):
        self.assertEqual(self.found({**CLEAN, "AGENTS.md": "<b>aurora</b>\n"}), ["AGENTS.md: the map of the crates does not show lamp"])


class Rust(unittest.TestCase):
    def test_proof_text_goes_and_lines_stay(self):
        source = '''#![dialect(Rust)]
#[derive(Clone, Copy, Drop)]
pub struct Lot(u64);

#[total]
pub fn cost(units: u64, price: u64) -> u64
    requires { units * price < 2 ^ 64 }
    ensures sum { result ≡ units * price }
{
    ghost before = { units };
    prove! { fits units price };
    let shown = "requires { }";
    units * price
}

impl Model for Lot { type View = ℕ; }
'''
        rust = load("rust").plain(source)
        self.assertEqual(source.count("\n"), rust.count("\n"))
        words = " ".join(rust.split())
        self.assertEqual(words, '#[derive(Clone, Copy)] pub struct Lot(u64); pub fn cost(units: u64, price: u64) -> u64 '
                                '{ let shown = "requires { }"; units * price }')

    def test_text_files_travel_with_their_crate(self):
        with tempfile.TemporaryDirectory() as folder:
            project, output = Path(folder, "project"), Path(folder, "output")
            code = project / "crates/shop/src"
            code.mkdir(parents=True)
            (project / "crates.toml").write_text('[crate.shop]\npath = "crates/shop"\ndeps = []\n')
            (code / "lib.rt").write_text('#![dialect(Rust)]\nconst HELP: &str = include_str!("help.txt");\n')
            (code / "help.txt").write_text("shop sells ore\n")
            load("rust").write_workspace(project, Path(folder), output)
            self.assertEqual((output / "crates/shop/src/help.txt").read_text(), "shop sells ore\n")


class Speed(unittest.TestCase):
    def test_every_command_takes_the_invented_journal(self):
        with tempfile.TemporaryDirectory() as folder:
            command = [sys.executable, "-B", FOLDER / "speed.py", shutil.which("gaiap"), folder, "300"]
            first, *rows = subprocess.run(command, check=True, capture_output=True, text=True).stdout.splitlines()
            self.assertEqual(first, "300 entries, 0 MB")
            self.assertEqual([row.split()[0] for row in rows], ["journal", "close", "flows", "value", "wheel", "report", "seal"])
            for row in rows:
                self.assertRegex(row, r"^[a-z]+ +\d+\.\d\d s +\d+\.\d\d s of CPU +\d+ MiB +\d{3,} bytes$")


class Inside(unittest.TestCase):
    def test_a_copy_of_the_project_has_a_program_of_its_own(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            subprocess.run(["git", "init", "--quiet", folder], check=True)
            shutil.copytree(FOLDER, root / "toolchain")
            (root / "crates.toml").write_text('[crate.kestrel]\npath = "crates/kestrel"\ndeps = ["core", "std"]\nbinary = true\n')
            (root / "crates/kestrel/src").mkdir(parents=True)
            (root / "crates/kestrel/src/main.rt").write_text('#![dialect(Rust)]\n\nfn main() { print!("Kestrel"); }\n')
            self.assertNotEqual(self.told(folder, "gaiap").returncode, 0)
            built = self.told(folder, "tc", "build")
            self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
            self.assertEqual(self.told(folder, "gaiap").stdout, "Kestrel")

    def test_the_command_is_the_program_under_test(self):
        self.assertIn("GAIAP: Use one of", self.told(FOLDER.parent, "gaiap").stderr)

    def told(self, folder, *command):
        return subprocess.run(command, cwd=folder, capture_output=True, text=True)


if __name__ == "__main__":
    unittest.main()
