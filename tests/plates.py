"""The four weeks of plates give the numbers that were worked out by hand."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

PROGRAM = Path(sys.argv.pop(1)).resolve()
FOLDER = Path(__file__).resolve().parents[1] / "examples" / "plates"
RESULTS = {1: 70000, 2: 120000, 3: 140000, 4: 140000}
CASH = {1: 200000, 2: 250000, 3: 390000, 4: 530000}


def made():
    spec = importlib.util.spec_from_file_location("plates", FOLDER / "make.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.files()


class Plates(unittest.TestCase):
    def test_the_files_come_from_the_script(self):
        for name, text in made().items():
            with self.subTest(name):
                self.assertEqual((FOLDER / name).read_text(), text)

    def test_each_week_closes_with_the_numbers_of_the_table(self):
        with tempfile.TemporaryDirectory() as folder:
            journal = Path(folder) / "journal.ndjson"
            for week, result in RESULTS.items():
                with self.subTest(week=week):
                    policy = FOLDER / f"week-{week}.policy.json"
                    journal.write_text(self.run_program("book", FOLDER / "events.ndjson", policy))
                    page = json.loads(self.run_program("close", journal, policy))
                    self.assertEqual(int(page["result"]["net"]), result)
                    self.assertEqual(int(page["liquidity"]["closing"]), CASH[week])

    def run_program(self, *words):
        return subprocess.run([PROGRAM, *words], text=True, capture_output=True, check=True).stdout


if __name__ == "__main__":
    unittest.main()
