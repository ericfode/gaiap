"""Run the published examples and integration tests against the checked executable."""

import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
MARKET = EXAMPLES / "market"
ISSUER = MARKET / "issuer.ndjson"
TERMS = MARKET / "terms.json"
REPORT = MARKET / "report.json"
EXPORT = EXAMPLES / "ecdysis/export.ndjson"


def read(path):
    return json.loads(path.read_text())


def entries(path):
    return [json.loads(row) for row in path.read_text().splitlines()]


def stream(rows):
    return "".join(json.dumps(row) + "\n" for row in rows)


class Reference(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)

    def file(self, value, filename="input.json"):
        path = self.folder / filename
        path.write_text(value if isinstance(value, str) else json.dumps(value))
        return path

    def cli(self, *arguments, reject=None, raw=False):
        result = subprocess.run([BINARY, *arguments], text=True, capture_output=True)
        if reject:
            self.assertEqual(result.returncode, 1, result)
            self.assertIn(reject, result.stderr)
            self.assertEqual(result.stdout, "")
            return
        self.assertEqual(result.returncode, 0, result)
        return result.stdout if raw else json.loads(result.stdout)

    def test_conformance(self):
        paths = [EXAMPLES / "cases.json"] + sorted((EXAMPLES / "v1").glob("*.json"))
        total = 0
        for path in paths:
            if path.name == "public-fields.json":
                continue
            count = len(read(path))
            result = self.cli("check", path, raw=True)
            self.assertEqual(result.strip(), f"Passed {count} GAIAP cases.")
            total += count
        print(f"Passed {total} GAIAP cases.", flush=True)

    def test_station(self):
        result = self.cli("run", EXAMPLES / "station.json")
        self.assertEqual(result["restore"], dict(verdict="drawsCapital", margin=-400, interimGap=0))
        self.assertFalse(result["incrementFunded"])

    def test_anonymous_archive(self):
        data = self.file("4,15,60\n3,4,12\n1,75,73\n0,2,0\n")
        self.assertEqual(self.cli("fills", data), dict(rows=4, invalidFills=2))
        self.cli("fills", self.file("1,2,2,0"), reject="Extra fill field")

    def test_adapter(self):
        result = self.cli("validate", EXPORT)
        self.assertEqual(result["entries"], 4)
        self.assertEqual(result["missingClocks"], 1)
        self.assertEqual(result["entriesWithoutReferences"], 1)
        self.assertEqual(result["openItems"], 0)
        cash = sum(int(m["delta"]) for m in result["movements"] if m["account"] == "asset:cash")
        self.assertEqual(cash, -9200)
        repeated = self.cli("validate", self.file(EXPORT.read_text() * 2))
        self.assertEqual(repeated, {**result, "duplicates": 4})
        pending = self.cli("validate", self.file(stream(entries(EXPORT)[:-1])))
        self.assertEqual(pending["unidentifiedIn"], "800")
        self.assertEqual(pending["openItems"], 1)

    def test_knowledge_cutoff(self):
        rows = entries(EXPORT)
        cutoff = dict(economicMs=100, knowledgeMs=110)
        def query(items):
            return self.file(dict(exchange=dict(entries=items, cutoff=cutoff)))
        early = self.cli("run", query(rows[:2]))
        self.assertEqual(early["entries"], 1)
        cutoff["knowledgeMs"] = 451
        late = self.cli("run", query(rows[:2]))
        self.assertEqual(late["entries"], 2)
        self.cli("run", query(rows), reject="Unknown admission cutoff")

    def test_ledger_precision(self):
        rows = entries(EXPORT)[:1]
        maximum = 2**63 - 1
        for i, d in enumerate([maximum, -maximum]):
            rows[0]["legs"][i]["delta"] = str(d)
        r = self.cli("validate", self.file(stream(rows)))
        self.assertIn(str(-maximum), [v["delta"] for v in r["movements"]])
        rows[0]["legs"][0]["delta"] = str(maximum + 1)
        self.cli("validate", self.file(stream(rows)), reject="signed 64-bit")

    def test_ledger_rejections(self):
        def fail(reason, modify):
            data = entries(EXPORT)
            modify(data)
            self.cli("validate", self.file(stream(data)), reject=reason)
        fail("Mixed journal", lambda r: r[1].update(epoch="another"))
        fail("Conflicting event", lambda r: r.append(dict(r[0], evidence=[])))
        fail("Forked correction", lambda r: r.append(dict(r[1], id="second")))
        fail("balance per unit", lambda r: r[0]["legs"][2].update(unit="item:air"))
        fail("Duplicate line", lambda r: r[0]["legs"][2].update(line=1))
        fail("Noncanonical", lambda r: r[0]["legs"][1].update(delta="-010000"))
        fail("Over-cleared", lambda r: r.append(dict(r[-1], id="again")))
        fail("matched offset", lambda r: r[3]["legs"][1].update(clears=None))
        fail("cash twice", lambda r: r[3]["legs"][1].update(account="asset:cash"))
        fail("Missing entry", lambda r: r.pop(0))
        fail("Correction order", lambda r: r[1].update(effectiveMs="200"))
        fail("Impossible event clocks", lambda r: r[0].update(observedMs="5"))
        fail("Unexpected field", lambda r: r[0].update(private="x"))

    def test_capital(self):
        output = self.cli("capital", TERMS, ISSUER)
        self.assertEqual(output, read(MARKET / "public.json"))
        self.assertNotIn("holder:", json.dumps(output))
        self.assertFalse(output["publicOwnershipVerified"])

    def test_missing_coupon(self):
        terms = read(TERMS)
        terms["actions"] = terms["actions"][:-3]
        rows = entries(ISSUER)[:-3]
        result = self.cli("capital", self.file(terms), self.file(stream(rows), "ledger"))
        debt = result["instruments"][1]
        self.assertTrue(debt["couponEvidenceMissing"])
        self.assertIsNone(debt["unpaid"])
        self.assertEqual(debt["overduePrincipal"], "5000")

    def test_capital_rejections(self):
        def fail(reason, modify):
            terms = read(TERMS)
            rows = entries(ISSUER)
            indexed = {row["id"]: row for row in rows}
            modify(terms, indexed)
            self.cli("capital", self.file(terms), self.file(stream(indexed.values()),"ledger"),reject=reason)
        fail("scope mismatch", lambda t,r: t.update(issuer="other"))
        fail("authorized", lambda t,r: t["instruments"][0].update(authorized="99"))
        fail("Wrong record-date", lambda t,r: t["actions"][3].update(perShare="3"))
        fail("No matching", lambda t,r: t["actions"][5].update(declaration="other"))
        fail("Reused journal", lambda t,r: t["actions"].append(t["actions"][-1]))
        fail("Unreconciled capital", lambda t,r: t["actions"].pop())
        fail("exceeds owned", lambda t,r: r["resale"]["legs"][0].update(account="holder:z"))
        fail("unsupported basis", lambda t,r: r["loan"]["legs"][0].update(basis="accrual"))
        fail("Missing source", lambda t,r: r["loan"].update(evidence=[]))
        def double_pay(t, r):
            r["again"] = dict(r["payB"],id="again")
            t["actions"].insert(6,dict(t["actions"][5],entry="again"))
        fail("Payment exceeds", double_pay)
        def par(t, r):
            r["loan"]["legs"][0].update(delta="4500")
            r["loan"]["legs"][1].update(delta="-4500")
        fail("par principal", par)
        def omitted(t, r):
            t["actions"].pop(7)
            del r["accrue"]
        fail("Record the coupon", omitted)

    def test_debt_changes_growth(self):
        filing = self.cli("filing", REPORT, TERMS, ISSUER)
        self.assertEqual(filing["summary"]["recordedResult"], 950)
        self.assertEqual(filing["reservedClaimsMinimum"], 2150)
        self.assertEqual(filing["capital"], read(MARKET / "public.json"))
        self.assertEqual(filing["checks"]["status"], "closed")
        self.assertEqual(filing["checks"]["replacement"]["report"],
                         dict(verdict="drawsCapital",margin=-950,interimGap=0))
        self.assertNotIn("holder:", json.dumps(filing))
        hypothetical = copy.deepcopy(read(REPORT))
        hypothetical["replacement"]["scenario"]["plan"]["cash"][0]["mandatory"] = 0
        baseline = self.cli("run", self.file({"report":hypothetical}))
        self.assertEqual(baseline["replacement"]["report"]["margin"], 1200)
        self.cli("filing", self.file(hypothetical), TERMS, ISSUER, reject="Reserve all known")
        wrong = read(REPORT)
        wrong["performance"].update(revenue=6200, relatedCost=5000)
        self.cli("filing",self.file(wrong),TERMS,ISSUER,reject="Unreconciled performance")
        wrong = read(REPORT)
        wrong.update(knowledge=121)
        self.cli("filing",self.file(wrong),TERMS,ISSUER,reject="Different entity")


if __name__ == "__main__":
    BINARY = Path(sys.argv.pop(1)).resolve()
    unittest.main()
