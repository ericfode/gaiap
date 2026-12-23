"""Black-box replay checks for the faction journal, registers and work hierarchy."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


BASE = Path(__file__).resolve().parents[1] / "examples"
DEMO = BASE / "faction"
SQL = BASE / "ecdysis"


def load(path):
    return json.loads(path.read_text())


def find(data, key):
    return next(e for e in data["events"] if e["id"] == key)


def nodes(result):
    return {x["id"]: x for x in result["work"]["nodes"]}


class Operations(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.data = load(DEMO / "initiative.json")

    def save(self, x, name="batch.json"):
        path = self.folder / name
        path.write_text(x if isinstance(x,str) else json.dumps(x))
        return path

    def command(self, *args, error=None, stream=False):
        p = subprocess.run([BIN, *args], capture_output=True, text=True)
        if error:
            self.assertEqual(p.returncode, 1, p.stderr)
            self.assertIn(error, p.stderr)
            self.assertEqual(p.stdout, "")
            return
        self.assertEqual(p.returncode, 0, p.stderr)
        return p.stdout if stream else json.loads(p.stdout)

    def close(self, data=None, error=None):
        return self.command("faction", self.save(data or self.data), error=error)

    def sample(self, name):
        return dict(self.data, work=load(DEMO / "work.json"), counts=[],
                    events=[self.data["events"][0], *load(DEMO / f"{name}.json")])

    def test_initiative(self):
        result = self.close()
        self.assertEqual(result["entries"], 50)
        self.assertEqual(result["status"], "reconciled")
        self.assertFalse(result["authorizesAction"])
        financial = result["financial"]
        self.assertEqual(financial["income"]["net"], 4249)
        self.assertEqual(financial["position"], dict(assets=121749,obligations=17500,netAssets=104249,
                                                    openingNetAssets=0,nonIncomeChanges=100000))
        self.assertEqual(financial["cash"], dict(opening=0,operating=2644,investing=-9000,financing=115000,
                                                unexplained=0,closing=108644,treasury=97644,wallets=0,restricted=11000))
        self.assertEqual(financial["debits"],financial["credits"])
        self.assertEqual(result["controls"]["cashStress"]["residual"],73944)
        self.assertEqual(result["stores"]["inventoryBasis"],1025)
        self.assertEqual(result["stores"]["wipBasis"],180)
        self.assertEqual(result["fleet"][0]["carrying"],9900)
        self.assertEqual(result["fleet"][0]["materialsInCost"],900)
        self.assertEqual(result["contracts"]["overdueReceivable"],2000)
        self.assertEqual(result["contracts"]["overduePayable"],1800)
        self.assertEqual(result["assignments"]["stipendDueCenti"],200)
        self.assertEqual(result["assignments"]["activePilots"],0)
        by_id = nodes(result)
        self.assertEqual(by_id["build"]["revision"],2)
        self.assertEqual(by_id["initiative"]["delivered"],10)
        self.assertEqual(by_id["initiative"]["shortfall"],5)
        self.assertEqual(by_id["initiative"]["charged"],23206)
        self.assertEqual(by_id["initiative"]["commitments"],7200)
        self.assertEqual(by_id["initiative"]["remaining"],769594)
        for key in ["debits","credits","expenses","revenue","cash"]:
            self.assertEqual(by_id["initiative"]["inclusive"]["period"][key],
                sum(by_id[name]["direct"]["period"][key] for name in by_id))

    def test_independent_schedules(self):
        for name,cash,net in [("stores",97185,-295),("assignments",99190,-700),
                              ("contracts",100600,5200),("fleet",74600,-9400)]:
            with self.subTest(name=name):
                result = self.close(self.sample(name))
                self.assertEqual(result["financial"]["cash"]["treasury"],cash)
                self.assertEqual(result["financial"]["income"]["net"],net)

    def test_period_partition(self):
        whole = self.close()["financial"]
        for when in (1,15,23,29,34,37,38,60,65,71):
            a = self.close(dict(self.data,end=when,counts=[]))["financial"]
            b = self.close(dict(self.data,start=when))["financial"]
            self.assertEqual(a["position"]["netAssets"],b["position"]["openingNetAssets"])
            self.assertEqual(a["cash"]["closing"],b["cash"]["opening"])
            self.assertEqual(a["income"]["net"] + b["income"]["net"],whole["income"]["net"])
            closing = {(r["unit"],r["account"]):r["closing"] for r in a["trial"]}
            for row in b["trial"]:
                self.assertEqual(row["opening"],closing.get((row["unit"],row["account"]),0))

    def test_knowledge_and_count_disputes(self):
        early = self.close(dict(self.data,end=50,knowledge=51,counts=[]))
        self.assertEqual(early["suspense"]["gross"],400)
        self.assertEqual(early["suspense"]["net"],0)
        self.assertEqual(nodes(early)["build"]["revision"],1)
        self.assertEqual(self.close(dict(self.data,knowledge=100))["status"],"provisional")
        self.data["counts"][0]["quantity"] -= 100
        self.assertEqual(self.close()["financial"]["exceptions"][0]["difference"],-100)
        self.assertEqual(self.close()["financial"]["cash"]["treasury"],97644)

    def test_roundtrip(self):
        src = DEMO / "initiative.json"
        ledger = self.save(self.command("post",src,stream=True),"journal")
        dims = self.save(self.command("dimensions",src,stream=True),"dimensions")
        scope = self.save({k:v for k,v in self.data.items() if k not in ("events","counts","format")})
        self.assertEqual(self.command("validate",ledger)["openItems"],0)
        read = self.command("allocate",scope,ledger,dims)
        self.assertEqual(read["work"],self.close()["work"])
        self.assertEqual(read["attributedLegs"],len(dims.read_text().splitlines()))
        self.assertEqual(read["missingClocks"],0)

    def test_export_allocation(self):
        scope, ledger, dimensions = DEMO / "allocation.json", SQL / "export.ndjson", SQL / "dimensions.ndjson"
        r = self.command("allocate",scope,ledger,dimensions)
        self.assertEqual(r["attributedLegs"],10)
        self.assertEqual(r["missingClocks"],1)
        self.assertEqual(nodes(r)["haul"]["inclusive"]["period"]["expenses"],10000)
        self.assertEqual(nodes(r)["build"]["inclusive"]["period"]["revenue"],800)
        lines = dimensions.read_text().splitlines()
        self.command("allocate",scope,ledger,self.save("\n".join(lines[:-1])),error="Missing posting")
        self.command("allocate",scope,ledger,self.save("\n".join(lines+lines[:1])),error="Ambiguous posting")

    def test_duplicate_and_conflicting_evidence(self):
        first = self.close()
        self.data["events"].append(dict(self.data["events"][0]))
        self.assertEqual(self.close(),dict(first,duplicates=1))
        self.data["events"][-1]["ref"] = "another"
        self.close(error="Event ID reused")
        self.data["events"][-1].update(id="duplicate",ref=self.data["events"][0]["ref"])
        self.close(error="Duplicate economic receipt")

    def test_authority_and_limits(self):
        self.data["work"][2]["ceiling"] = 2000
        flags = self.close()["work"]["flags"]
        self.assertIn("budgetOverrun",[r["reason"] for r in flags])
        self.data["work"][4]["status"] = "closed"
        result = self.close()
        self.assertEqual(result["status"],"provisional")
        self.assertIn("closedObligations",[r["reason"] for r in result["work"]["flags"]])
        self.assertEqual(result["contracts"]["payable"],1800)
        find(self.data,"releaseRetention-62")["revision"] = 1
        self.close(error="inactive work revision")

    def test_hierarchy(self):
        data = self.sample("assignments")
        data["work"][2]["parent"] = "build"
        by_id = nodes(self.close(data))
        self.assertEqual(by_id["build"]["inclusive"]["period"]["expenses"],700)
        self.assertEqual(by_id["build"]["direct"]["period"]["expenses"],0)
        data["work"][3]["parent"] = "haul"
        self.close(data,error="cycle in work hierarchy")

    def test_late_revision(self):
        data = self.sample("assignments")
        data["work"].append(dict(data["work"][2],revision=2,effective=10,admitted=90))
        result = self.close(data)
        self.assertIn("lateRevision",[r["reason"] for r in result["work"]["flags"]])
        as_known = self.close(dict(data,end=40,knowledge=80))
        self.assertEqual(nodes(as_known)["haul"]["revision"],1)
        self.assertEqual(as_known["work"]["flags"],[])

    def test_failures_are_atomic(self):
        for key,attr,value,error in [
            ("capital-1","amount",5,"Insufficient balance"),
            ("fillOrder-15","price",151,"Buy above limit"),
            ("fillOrder-36","price",549,"Sale below limit"),
            ("fillOrder-36","units",3,"Invalid market fill"),
            ("returnWallet-31","amount",2601,"assignment"),
            ("vendorPayment-32","amount",6001,"exceeds open invoice"),
            ("identify-71","amount",201,"outstanding amount"),
            ("useStock-18","place","escrow.spares","escrow is restricted"),
        ]:
            with self.subTest(key=key,attr=attr):
                data = load(DEMO / "initiative.json")
                next(iter(find(data,key)["action"].values()))[attr] = value
                self.close(data,error=error)


if __name__ == "__main__":
    BIN = Path(sys.argv.pop(1)).resolve()
    unittest.main()
