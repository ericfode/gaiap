"""Book the independent faction books of section 1000 as events and compare every account at every moment."""

import json
import re
import subprocess
import sys
import tempfile
import unittest
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples/faction"
CHART = (ROOT / "crates/ledger/src/chart.rt").read_text()
ROWS = re.findall(r'(row|contra|once)\("([^"]+)"(?:, [A-Z][a-z]+)?, "[^"]+", ([A-Z][a-z]+)(?:, "([a-z]*)")?\)', CHART)
TAKES = {code: takes or "pilqaw" for _, code, _, takes in ROWS}
ACTIVITY = {code: activity for _, code, activity, _ in ROWS}
DIMS = {"p": "place", "i": "item", "l": "lot", "q": "purpose", "a": "actor", "w": "party"}
AIMS = {"build": "build", "haul": "move"}
WALLET = {"fee": "fee:pilot", "repair": "upkeep", "rent": "other:rent", "service": "other:service", "fuel": "fuel"}

WORTH = "memo:life:end"
MERGED = {"contra:idle": "contra:time", "contra:productive": "contra:time"}
DIFFERENCES = {
    "contra:cancelled": "A cancelled job is its closing entry. No second register counts it.",
    "memo:cancelled": "A cancelled job is its closing entry. No second register counts it.",
}


def natural(line, amount):
    return {**line, "amount": str(amount)}


def cash(amount, place="treasury"):
    return {"as": "cash", "place": place, "amount": str(amount)}


class Translator:
    def __init__(self, data):
        self.data, self.rows, self.places = data, [], {"treasury", "port"}
        self.left, self.jobs, self.orders, self.assets = {}, {}, {}, {}
        self.begun, self.delivered, self.moments, self.sides = set(), {}, {}, {}

    def translate(self):
        for self.now in self.data["events"]:
            (name, body), = self.now["action"].items()
            self.parts = 0
            self.moments[self.now["id"]] = self.now["at"]
            getattr(self, "on_" + name)(body)
        self.counts()
        return self.rows

    def add(self, kind, data, lot=None, party=None, time=None):
        e, self.parts = self.now, self.parts + 1
        at = {"place": e.get("site"), "lot": lot, "purpose": e.get("work"), "actor": e.get("pilot"), "party": party}
        self.rows.append({
            "format": "gaiap-event/1", "entity": self.data["entity"], "source": self.data["source"], "epoch": self.data["epoch"],
            "id": e["id"] if self.parts == 1 else f"{e['id']}.{self.parts}", "kind": kind,
            "effectiveMs": str(e["at"] if time is None else time), "observedMs": str(e["observed"]), "admittedMs": str(e["admitted"]),
            "revision": 1, "corrects": None, "evidence": [e["ref"]], "at": {key: value for key, value in at.items() if value}, "data": data})

    def goods(self, item, units, amount=None):
        return {"item": item, "units": str(units), **({} if amount is None else {"amount": str(amount)})}

    def site(self, place):
        self.places.add(place)
        return {"place": place}

    def job(self, name):
        return f"{self.now['work']}:{name}"

    def counts(self):
        goods, purses = [], []
        for count in self.data["counts"]:
            code, *rest = count["account"].split(":")
            units = str(count["quantity"])
            if count["unit"] == "cr":
                place = {"treasury": {"place": "treasury"}, "protected": {"lot": "protected"}}.get(rest[0]) or {"lot": rest[1]}
                purses.append({**place, "amount": units})
            elif count["unit"].startswith("serial:"):
                serial = count["unit"].split(":")[1]
                goods.append({"item": self.assets[serial]["class"], "lot": serial, "units": units})
            else:
                place = {"lot": rest[0].split(".")[1]} if rest[0].startswith("escrow.") else {"place": rest[0]}
                goods.append({"item": rest[1], **place, "units": units})
        if goods or purses:
            first = self.data["counts"][0]
            self.now = {"id": "counts", "at": first["at"], "observed": first["admitted"], "admitted": first["admitted"], "ref": "count-0"}
            self.parts = 0
            self.add("count", {"goods": goods, "cash": purses})
            self.rows[-1]["evidence"] = [count["ref"] for count in self.data["counts"]]

    def on_capital(self, b):
        self.add("collect", {"from": [{"as": "contributed"}], "to": [cash(b["amount"])]})

    def on_grant(self, b):
        self.add("collect", {"from": [{"as": "grant"}], "to": [cash(b["amount"])]})

    def on_service(self, b):
        self.add("earn", {"services": [{"as": "general"}], "by": [cash(b["amount"])]})

    def on_borrow(self, b):
        self.add("collect", {"from": [{"as": "borrowed", "lot": b["loan"]}], "to": [cash(b["amount"])]})

    def on_repay(self, b):
        self.add("pay", {"from": [cash(b["amount"])], "to": [{"as": "borrowed", "lot": b["loan"]}]})

    def on_interest(self, b):
        self.add("spend", {"by": [cash(b["amount"])], "into": [{"as": "interest", "lot": b["loan"]}]})

    def on_distribute(self, b):
        self.add("pay", {"from": [cash(b["amount"])], "to": [{"as": "distributed"}]}, party="holders")

    def on_taxPaid(self, b):
        self.add("spend", {"by": [cash(b["amount"])], "into": [{"as": "tax"}]})

    def on_overhead(self, b):
        self.add("spend", {"by": [cash(b["amount"])], "into": [{"as": "other:overhead"}]})

    def on_sharedBill(self, b):
        into = [{"as": "other:overhead", "purpose": w["work"], "weight": str(w["weight"])} for w in b["weights"]]
        self.add("spend", {"by": [cash(b["amount"])], "into": into, "note": b["policy"]})

    def on_reserve(self, b):
        amount = [{"place": "treasury", "amount": str(b["amount"])}]
        if "protected" in self.begun:
            return self.add("move", {"cash": amount, "to": {"lot": "protected"}})
        self.begun.add("protected")
        self.add("begin", {"as": "reserve", "cash": amount}, "protected")

    def on_unreserve(self, b):
        self.add("move", {"cash": [{"lot": "protected", "amount": str(b["amount"])}], "to": {"place": "treasury"}})

    def on_unidentifiedIn(self, b, how="found"):
        self.add("gap", {"how": how, "cash": [{"place": "treasury", "amount": str(b["amount"])}], "note": f"{b['owner']} looks for the {b['needed']}"})

    def on_unidentifiedOut(self, b):
        self.on_unidentifiedIn(b, "missing")

    def on_identify(self, b):
        gap = [{"as": "gap", "of": b["entry"], "place": "treasury", "amount": str(b["amount"])}]
        time, what = self.moments[b["entry"]], b["classification"]
        if what == "service":
            return self.add("earn", {"services": [{"as": "general"}], "by": gap}, time=time)
        if what in ("grant", "capital"):
            return self.add("apply", {"from": [{"as": {"grant": "grant", "capital": "contributed"}[what]}], "to": gap}, time=time)
        self.add("spend", {"by": gap, "into": [{"as": {"fee": "fee", "tax": "tax", "overhead": "other:overhead"}[what]}]}, time=time)

    def on_purchaseCommit(self, b, word="committed"):
        self.left[b["contract"]] = b["amount"]
        self.sides[b["contract"]] = "purchase" if word == "committed" else "service"
        self.add("begin", {"as": "contract", word: str(b["amount"]), "dueMs": str(b["deadline"])}, b["contract"], b["party"])

    def on_serviceContract(self, b):
        self.on_purchaseCommit(b, "promised")

    def on_releaseCommitment(self, b, word="committed"):
        self.left[b["contract"]] -= b["amount"]
        self.add("amend", {word: str(self.left[b["contract"]])}, b["contract"])

    def on_releaseService(self, b):
        self.on_releaseCommitment(b, "promised")

    def on_vendorAdvance(self, b):
        self.add("pay", {"from": [cash(b["amount"])], "to": [{"as": "advance"}]}, b["contract"])

    def on_vendorRefund(self, b):
        self.add("collect", {"from": [{"as": "advance"}], "to": [cash(b["amount"])]}, b["contract"])

    def on_vendorInvoice(self, b):
        total = b["expense"] + b["tax"]
        self.left[b["contract"]] -= total
        by = [natural({"as": "advance"}, b["applyAdvance"]), natural({"as": "payable:retained", "lot": b["invoice"]}, b["retained"]),
              natural({"as": "payable", "lot": b["invoice"], "dueMs": str(b["due"])}, total - b["applyAdvance"] - b["retained"])]
        into = [natural({"as": "other:contract"}, b["expense"]), natural({"as": "tax:contract"}, b["tax"])]
        self.add("spend", {"by": [line for line in by if line["amount"] != "0"], "into": [line for line in into if line["amount"] != "0"]}, b["contract"])

    def on_releaseRetention(self, b):
        self.add("apply", {"from": [{"as": "payable", "lot": b["invoice"]}], "to": [natural({"as": "payable:retained", "lot": b["invoice"]}, b["amount"])]}, b["contract"])

    def on_vendorPayment(self, b):
        self.add("pay", {"from": [cash(b["amount"])], "to": [{"as": "payable", "lot": b["invoice"]}]}, b["contract"])

    def on_customerDeposit(self, b):
        self.add("collect", {"from": [{"as": "unearned"}], "to": [cash(b["amount"])]}, b["contract"])

    def on_customerRefund(self, b):
        self.add("pay", {"from": [cash(b["amount"])], "to": [{"as": "unearned"}]}, b["contract"])

    def on_performService(self, b):
        self.left[b["contract"]] -= b["amount"]
        self.delivered[b["delivery"]] = b["contract"]
        by = [natural({"as": "unearned"}, b["applyDeposit"]), natural({"as": "receivable:unbilled", "lot": b["delivery"]}, b["amount"] - b["applyDeposit"])]
        self.add("earn", {"services": [{"as": "contract"}], "by": [line for line in by if line["amount"] != "0"]}, b["contract"])

    def on_billCustomer(self, b):
        self.add("apply", {"from": [{"as": "receivable:unbilled", "lot": b["delivery"]}],
                           "to": [natural({"as": "receivable", "lot": b["invoice"], "dueMs": str(b["due"])}, b["amount"])]}, b["contract"])

    def on_collectInvoice(self, b):
        self.add("collect", {"from": [{"as": "receivable", "lot": b["invoice"]}], "to": [cash(b["amount"])]}, b["contract"])

    def on_purchase(self, b):
        self.add("buy", {"goods": [self.goods(b["item"], b["units"])], "to": self.site(b["place"]), "by": [cash(b["landed"])]})

    def on_mine(self, b):
        lot = self.now["id"] + ":run"
        self.add("begin", {"as": "run"}, lot)
        self.add("spend", {"by": [cash(b["cost"])]}, lot)
        self.add("yield", {"goods": [self.goods(b["item"], b["units"])], "to": self.site(b["place"]), "final": True}, lot)

    def on_transferStock(self, b):
        self.add("move", {"goods": [self.goods(b["item"], b["units"])], "from": self.site(b["from"]), "to": self.site(b["to"])})

    def on_useStock(self, b):
        self.add("use", {"goods": [self.goods(b["item"], b["units"])], "from": self.site(b["place"]), "into": [{"as": "supplies"}]})

    def on_loseStock(self, b):
        self.add("lose", {"goods": [self.goods(b["item"], b["units"])], "from": self.site(b["place"]), "cause": "incident"})

    def on_sellStock(self, b):
        self.add("sell", {"goods": [self.goods(b["item"], b["units"], b["gross"])], "from": self.site(b["place"]),
                          "charges": [natural({"as": "fee:selling"}, b["fee"])], "by": [cash(b["gross"])]})

    def on_issueStock(self, b):
        lot, goods = self.job(b["job"]), [self.goods(b["item"], b["units"])]
        inside = self.jobs.setdefault(lot, defaultdict(int))
        inside[b["item"]] += b["units"]
        if lot in self.begun:
            return self.add("move", {"goods": goods, "from": self.site(b["place"]), "to": {"lot": lot}})
        self.begun.add(lot)
        self.add("begin", {"as": "job", "goods": goods, "from": self.site(b["place"])}, lot)

    def on_returnStock(self, b):
        lot = self.job(b["job"])
        self.jobs[lot][b["item"]] -= b["units"]
        source = {"lot": lot} if lot in self.begun else {"place": self.now["site"], "lot": lot + ":return"}
        self.add("move", {"goods": [self.goods(b["item"], b["units"])], "from": source, "to": self.site(b["place"])})

    def on_convertJob(self, b):
        lot = self.job(b["job"])
        if b["cost"]:
            self.add("spend", {"by": [cash(b["cost"])]}, lot)
        if b.get("inputs"):
            for line in b["inputs"]:
                self.jobs[lot][line["item"]] -= line["units"]
            self.add("use", {"goods": [self.goods(line["item"], line["units"]) for line in b["inputs"]], "from": {"lot": lot}}, lot)

    def on_completeJob(self, b):
        lot = self.job(b["job"])
        rest = [self.goods(item, units) for item, units in sorted(self.jobs[lot].items()) if units]
        self.begun.discard(lot)
        self.add("yield", {"goods": [self.goods(b["item"], b["units"])], "to": self.site(b["place"]), "final": True, **({"used": rest} if rest else {})}, lot)

    def on_cancelJob(self, b):
        lot = self.job(b["job"])
        self.begun.discard(lot)
        self.add("close", {"to": {"place": self.now["site"], "lot": lot + ":return"}, **({"into": [{"as": "loss"}]} if b.get("writeOff") else {})}, lot)

    def on_assignPilot(self, b):
        self.sides[b["assignment"]] = "assignment"
        self.add("begin", {"as": "contract"}, b["assignment"], self.now["pilot"])

    def on_releasePilot(self, b):
        self.add("close", {}, b["assignment"])

    def on_advanceWallet(self, b):
        self.add("move", {"cash": [{"amount": str(b["amount"])}], "from": {"place": "treasury"}, "to": self.site(f"wallet:{self.now['pilot']}")})

    def on_returnWallet(self, b):
        self.add("move", {"cash": [{"amount": str(b["amount"])}], "from": self.site(f"wallet:{self.now['pilot']}"), "to": {"place": "treasury"}})

    def on_spendWallet(self, b):
        self.add("spend", {"by": [cash(b["amount"], f"wallet:{self.now['pilot']}")], "into": [{"as": WALLET[b["purpose"]]}]})

    def on_recordDuty(self, b):
        time = [natural({"as": "work"}, b["productiveMs"]), natural({"as": "idle"}, b["idleMs"])]
        spent = [natural({"unit": "tokens"}, b["tokens"]), natural({"unit": "micro_usd"}, b["microUsd"])]
        self.add("work", {"time": time, "spent": spent, "imputed": [natural({"unit": "cr"}, b["imputedCenti"])]}, b["assignment"])
        self.add("spend", {"by": [natural({"as": "payable:stipend"}, b["stipendCenti"])], "into": [{"as": "labor"}]}, b["assignment"], self.now["pilot"])

    def on_settleStipend(self, b):
        self.add("pay", {"from": [cash(b["amount"])], "to": [{"as": "payable:stipend"}]}, b["assignment"], self.now["pilot"])

    def life(self, life):
        return {"life": {"in": life["measure"], "units": str(life["remaining"])}, "residual": str(life["residual"])}

    def on_constructAsset(self, b):
        lot = b["serial"] + ":building"
        if b["serial"] not in self.assets:
            self.assets[b["serial"]] = {"class": b["class"], "meter": 0, "fitted": []}
            self.add("begin", {"as": "build"}, lot)
        self.add("spend", {"by": [cash(b["amount"])]}, lot)

    def on_buildWithStock(self, b):
        self.add("use", {"goods": [self.goods(b["item"], b["units"])], "from": self.site(b["place"])}, b["serial"] + ":building")

    def on_commissionAsset(self, b):
        plant = {"lot": b["serial"], "item": self.assets[b["serial"]]["class"], **self.life(b["life"])}
        self.add("yield", {"plant": [plant], "final": True}, b["serial"] + ":building")

    def on_acquireAsset(self, b):
        self.assets[b["serial"]] = {"class": b["class"], "meter": 0, "fitted": []}
        self.add("buy", {"plant": [{"lot": b["serial"], "item": b["class"], "amount": str(b["amount"]), **self.life(b["life"])}], "by": [cash(b["amount"])]})

    def on_fitModule(self, b):
        self.assets[b["host"]]["fitted"].append(b["serial"])
        self.add("move", {"plant": [{"lot": b["serial"]}], "to": self.site(f"on:{b['host']}")})

    def on_unfitModule(self, b):
        self.assets[b["host"]]["fitted"].remove(b["serial"])
        self.add("move", {"plant": [{"lot": b["serial"]}], "to": self.site(self.now["site"])})

    def on_deployAsset(self, b):
        self.add("move", {"plant": [{"lot": lot} for lot in (b["serial"], *self.assets[b["serial"]]["fitted"])], "to": self.site(f"out:{self.now['work']}")})

    def on_returnAsset(self, b):
        self.add("move", {"plant": [{"lot": b["serial"]}], "to": self.site(self.now["site"])})
        for lot in self.assets[b["serial"]]["fitted"]:
            self.add("move", {"plant": [{"lot": lot}], "to": self.site(f"on:{b['serial']}")})

    def on_useAsset(self, b):
        asset = self.assets[b["serial"]]
        used, asset["meter"] = b["meter"] - asset["meter"], b["meter"]
        self.add("wear", {"units": str(used), "into": [{"as": "wear"}]}, b["serial"])

    def on_repairAsset(self, b):
        self.add("spend", {"by": [cash(b["amount"])], "into": [{"as": "upkeep"}]}, b["serial"])

    def on_improveAsset(self, b):
        self.add("spend", {"by": [cash(b["amount"])], "into": [{"to": b["serial"]}]}, b["serial"])
        self.add("amend", self.life(b["life"]), b["serial"])

    def on_impairAsset(self, b):
        self.add("impair", {"plant": [{"lot": b["serial"], "amount": str(b["amount"])}]})

    def on_loseAsset(self, b):
        self.add("lose", {"plant": [{"lot": b["serial"]}], "cause": "incident"})

    def on_retireAsset(self, b):
        self.add("close", {"into": [{"as": "disposal"}]}, b["serial"])

    def on_sellAsset(self, b):
        self.add("sell", {"plant": [{"lot": b["serial"], "amount": str(b["proceeds"])}], "by": [cash(b["proceeds"])]})

    def on_recoverAsset(self, b):
        self.add("collect", {"from": [{"as": "recovery"}], "to": [cash(b["amount"])]}, b["serial"])

    def on_progress(self, b):
        self.add("achieve", {"results": [{"metric": b["unit"], "amount": str(b["quantity"])}]})

    def on_placeOrder(self, b):
        self.orders[b["order"]] = {**b, "left": b["units"]}
        if b["side"] == "buy":
            held = str(b["units"] * b["limit"])
            return self.add("begin", {"as": "bid", "cash": [{"place": "treasury", "amount": held}], "committed": held}, b["order"])
        self.add("begin", {"as": "ask", "goods": [self.goods(b["item"], b["units"])], "from": self.site(b["place"])}, b["order"])

    def on_fillOrder(self, b):
        order, gross = self.orders[b["order"]], b["units"] * b["price"]
        order["left"] -= b["units"]
        goods = [self.goods(order["item"], b["units"], gross)]
        if order["side"] == "buy":
            held = b["units"] * order["limit"]
            back = [cash(held - gross - b["fee"])] if held > gross + b["fee"] else []
            self.add("buy", {"goods": goods, "charges": [natural({"as": "fee"}, b["fee"])], "by": [natural({"as": "escrow"}, held)],
                             "to": self.site(order["place"]), **({"back": back} if back else {})}, b["order"])
        else:
            self.add("sell", {"goods": goods, "charges": [natural({"as": "fee:selling"}, b["fee"])], "by": [cash(gross)], "from": {"lot": b["order"]}}, b["order"])
        if order["left"] == 0:
            self.add("close", {}, b["order"])

    def on_cancelOrder(self, b):
        order = self.orders[b["order"]]
        self.add("close", {"cash": [{"place": "treasury"}]} if order["side"] == "buy" else {"to": self.site(order["place"])}, b["order"])

    def policy(self):
        purposes = {}
        for work in self.data["work"]:
            node = purposes.setdefault(work["id"], {"id": work["id"], "parent": work["parent"], "title": work["id"], "level": work["kind"],
                                                    "aim": AIMS.get(work["id"], "earn"), "goals": [], "revisions": []})
            node["goals"] = [{"metric": work["unit"], "amount": str(work["planned"])}]
            node["revisions"].append({"revision": work["revision"], "effectiveMs": str(work["effective"]), "admittedMs": str(work["admitted"]),
                                      **{key: work[key] for key in ("status", "officer", "authority")}, "ceiling": str(work["ceiling"])})
        return {"format": "gaiap-policy/1", "entity": self.data["entity"], "pools": "place", "materiality": "0", "prior": None,
                "period": {"fromMs": str(self.data["start"]), "toMs": str(self.data["end"]), "knownByMs": str(self.data["knowledge"])},
                "purposes": list(purposes.values()), "places": [{"id": place, "parent": None, "kind": "place"} for place in sorted(self.places)],
                "parties": [], "uses": [], "quotes": [], "baseline": None, "public": None}

    def named(self, unit, account, at):
        lot, place, item = at.get("lot", ""), at.get("place", ""), at.get("item", "")
        base = lot.removesuffix(":building").removesuffix(":return").removesuffix(":run")
        kind, _, thing = unit.partition(":")
        if kind == "item" and account.startswith(("held:", "in:", "out:")):
            if lot in self.assets or base in self.assets and account == "in:made":
                stage = "contra:register" if not account.startswith("held:") else \
                    {"out": f"stock:deployed:{place[4:]}", "on": f"stock:fitted:{place[3:]}:port"}.get(place.split(":")[0], f"stock:ready:{place}")
                return f"serial:{base}", stage
            if account.startswith("held:") and account != "held:job":
                spot = f"escrow.{lot}" if lot in self.orders else f"wip:{base}" if base in self.jobs else place
                return unit, f"stock:{spot}:{thing}"
            made = account in ("held:job", "out:spent", "out:lost") and base in self.jobs
            return unit, "contra:received" if account.startswith("in:") else "contra:consumed" if made else "contra:issued"
        fixed = {
            "asset:restricted": "asset:protected" if lot == "protected" else f"asset:escrow:{lot}", "asset:receivable": f"asset:receivable:{lot}",
            "asset:receivable:unbilled": f"asset:unbilled:{self.delivered.get(lot)}", "asset:advance": f"asset:vendor_advance:{lot}", "asset:wip": f"asset:wip:{lot}",
            "asset:plant:building": f"asset:construction:{base}", "asset:plant": f"asset:fixed:{lot}", "asset:wear": f"asset:fixed:{lot}",
            "liability:payable": f"liability:vendor:{lot}", "liability:payable:retained": f"liability:retention:{lot}", "liability:payable:stipend": f"liability:stipend:{lot}",
            "liability:unearned": f"liability:customer_deposit:{lot}", "liability:borrowed": f"liability:loan:{lot}",
            "equity:contributed": "equity:paid-in", "equity:distributed": "equity:distributions", "equity:unidentified": "equity:unidentified",
            "revenue:goods": "revenue:market_sale", "revenue:service:contract": "revenue:contract_service", "revenue:service:general": "revenue:service",
            "revenue:grant": "revenue:grant", "revenue:recovery": f"revenue:recovery:{lot}", "revenue:gain": f"revenue:disposal:{lot}",
            "expense:goods": "expense:cost_of_sales", "expense:supplies": "expense:consumables", "expense:fee": "expense:fee", "expense:fee:selling": "expense:selling_fees",
            "expense:fee:pilot": "expense:pilot:fee", "expense:labor": "expense:stipend", "expense:other:contract": "expense:contract_service",
            "expense:tax:contract": "expense:contract_tax", "expense:tax": "expense:tax", "expense:other:overhead": "expense:overhead", "expense:interest": f"expense:interest:{lot}",
            "expense:wear": f"expense:depreciation:{lot}", "expense:upkeep": f"expense:repairs:{lot}", "expense:impairment": f"expense:impairment:{lot}",
            "expense:impairment:disposal": f"expense:disposal:{lot}", "expense:loss": "expense:loss", "expense:loss:incident": f"expense:loss:{lot}" if lot else "expense:loss"}
        if account == "asset:cash":
            return unit, f"asset:{place}"
        if account == "asset:stock":
            return unit, f"asset:wip:{base}" if base in self.jobs else f"asset:stock:escrow.{lot}:{item}" if lot else f"asset:stock:{place}:{item}"
        if account in fixed:
            return unit, fixed[account]
        side = self.sides.get(lot, "order")
        other = {
            "memo:committed": ("memo:cr", f"commitment:{side}:{lot}"), "memo:promised": ("memo:cr", f"service:remaining:{lot}"),
            "operator:imputed": ("memo:cr", "expense:imputed"), "operator:spent": (unit, "usage:tokens" if unit == "tokens" else "expense:operator"),
            "operator:budget": ("memo:cr", "contra:imputed") if unit == "cr" else (unit, "contra:tokens" if unit == "tokens" else "contra:operator"),
            "outcome:achieved": (f"output:{thing}", f"delivered:{at.get('purpose')}"), "outcome:measured": (f"output:{thing}", "contra:delivery")}
        if account.startswith("time:"):
            return unit, {"available": "contra:time", "work": "usage:productive", "idle": "usage:idle"}[account[5:]]
        if unit == "cr" and account == "memo:contra":
            return "memo:cr", f"contra:{side}:{lot}"
        if unit == "count" and lot.endswith(":building"):
            return f"serial:{base}", f"stock:construction:{place}" if account == "memo:open:build" else "contra:register"
        if unit == "count" and side == "assignment":
            return side, "usage:assignment:ace" if account == "memo:open:contract" else f"contra:assignment:{lot}"
        return other.get(account)


def cell(entry, end):
    code = ":".join(end["account"].split(":")[:2])
    dims = {**entry["at"], **{key: value for key, value in end.items() if key != "account"}}
    return end["account"], tuple((DIMS[mark], dims[DIMS[mark]]) for mark in "pilqaw" if mark in TAKES[code] and dims.get(DIMS[mark]))


class Parity(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.first = json.loads((DEMO / "initiative.json").read_text())

    def sample(self, name):
        if name == "initiative":
            return self.first
        rows = OWN[name] if name in OWN else json.loads((DEMO / f"{name}.json").read_text())
        return {**self.first, "work": json.loads((DEMO / "work.json").read_text()), "counts": [], "events": [self.first["events"][0], *rows]}

    def command(self, *args):
        run = subprocess.run([BINARY, *map(str, args)], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        return run.stdout

    def theirs(self, data, **cut):
        path = self.folder / "faction.json"
        path.write_text(json.dumps({**data, **cut}))
        return json.loads(self.command("faction", path))

    def ours(self, data):
        desk = Translator(data)
        events, policy = self.folder / "events.ndjson", self.folder / "policy.json"
        events.write_text("".join(json.dumps(row) + "\n" for row in desk.translate()))
        policy.write_text(json.dumps(desk.policy()))
        text = self.command("book", events, policy)
        journal = self.folder / "journal.ndjson"
        journal.write_text(text)
        self.assertEqual(self.command("journal", journal), text)
        return desk, [json.loads(line) for line in text.splitlines()]

    def seen(self, entries, end, known):
        return [entry for entry in entries if int(entry["effectiveMs"]) <= end and int(entry["admittedMs"]) <= known]

    def closing(self, desk, entries):
        total = defaultdict(int)
        for entry in entries:
            for move in entry["moves"]:
                if WORTH in (move["from"]["account"], move["to"]["account"]):
                    continue
                for sign, end in ((-1, move["from"]), (1, move["to"])):
                    account, at = cell(entry, end)
                    name = desk.named(move["unit"], account, dict(at))
                    if name:
                        total[name] += sign * int(move["amount"])
                if move["unit"].startswith("life:") and entry["kind"] == "wear":
                    total[f"usage:{entry['at']['lot']}", f"stock:service:{entry['at']['purpose']}"] += int(move["amount"])
                    total[f"usage:{entry['at']['lot']}", "contra:meter"] -= int(move["amount"])
        self.give_what_is_set_aside_its_share(desk, entries, total)
        return {key: value for key, value in total.items() if value}

    def give_what_is_set_aside_its_share(self, desk, entries, total):
        pools = defaultdict(lambda: defaultdict(int))
        for entry in entries:
            for move in entry["moves"]:
                for sign, end in ((-1, move["from"]), (1, move["to"])):
                    account, at = cell(entry, end)
                    place, lot = dict(at).get("place"), dict(at).get("lot")
                    if move["unit"].startswith("item:") and (account == "held:reserved" or account == "held:free" and not lot):
                        pools[place, move["unit"].removeprefix("item:")][lot] += sign * int(move["amount"])
        for (place, item), units in pools.items():
            pool = "cr", f"asset:stock:{place}:{item}"
            cost = total[pool]
            for lot in units:
                if lot and units[lot]:
                    share, rest = divmod(cost * units[lot], sum(units.values()))
                    self.assertEqual(rest, 0, (place, item, lot))
                    total[pool] -= share
                    total[desk.named("cr", "asset:stock", {"place": place, "item": item, "lot": lot})] += share

    def trial(self, result):
        rows = defaultdict(int)
        for row in result["financial"]["trial"]:
            if row["closing"] and ":".join(row["account"].split(":")[:2]) not in DIFFERENCES:
                rows[row["unit"], MERGED.get(row["account"], row["account"])] += row["closing"]
        return dict(rows)

    def money(self, entries):
        position, income, flows = defaultdict(int), defaultdict(int), defaultdict(int)
        for entry in entries:
            for move in entry["moves"]:
                if move["unit"] != "cr" or move["from"]["account"].startswith(("memo:", "operator:")):
                    continue
                ends = [cell(entry, move["from"]), cell(entry, move["to"])]
                amount = int(move["amount"])
                for sign, (account, at) in ((-1, ends[0]), (1, ends[1])):
                    element = account.split(":")[0]
                    if element in ("asset", "liability"):
                        position[element] += sign * amount
                    if element in ("revenue", "expense"):
                        income[element, dict(at).get("purpose")] += sign * amount
                purse = [account in ("asset:cash", "asset:restricted") for account, _ in ends]
                if purse[0] != purse[1]:
                    other = ends[1 if purse[0] else 0][0]
                    flows[ACTIVITY[":".join(other.split(":")[:2])]] += -amount if purse[0] else amount
        return position, income, flows

    def agree(self, desk, entries, result):
        self.assertEqual(self.closing(desk, entries), self.trial(result))
        position, income, flows = self.money(entries)
        financial = result["financial"]
        self.assertEqual({"assets": position["asset"], "obligations": -position["liability"], "netAssets": position["asset"] + position["liability"]},
                         {key: financial["position"][key] for key in ("assets", "obligations", "netAssets")})
        total = lambda element: sum(value for (kind, _), value in income.items() if kind == element)
        self.assertEqual((-total("revenue"), total("expense")), (financial["income"]["revenue"], financial["income"]["expenses"]))
        self.assertEqual([flows[kind] for kind in ("Operating", "Investing", "Financing", "Unidentified")],
                         [financial["cash"][kind] for kind in ("operating", "investing", "financing", "unexplained")])
        for node in result["work"]["nodes"]:
            direct = node["direct"]["cumulative"]
            self.assertEqual((-income["revenue", node["id"]], income["expense", node["id"]]), (direct["revenue"], direct["expenses"]), node["id"])

    def test_every_account_agrees_at_every_moment(self):
        for name in NAMES:
            data = self.sample(name)
            desk, entries = self.ours(data)
            moments = sorted({event["at"] for event in data["events"]})
            for end in moments:
                known = max(event["admitted"] for event in data["events"] if event["at"] == end)
                with self.subTest(sample=name, end=end, known=known):
                    self.agree(desk, self.seen(entries, end, known), self.theirs(data, end=end, knowledge=known, counts=[]))

    def test_the_initiative_closes_on_the_published_numbers(self):
        desk, entries = self.ours(self.first)
        entries = [entry for entry in entries if entry["kind"] != "count"]
        result = self.theirs(self.first)
        self.agree(desk, entries, result)
        position, _, flows = self.money(entries)
        self.assertEqual((position["asset"], -position["liability"]), (121749, 17500))
        self.assertEqual((flows["Operating"], flows["Investing"], flows["Financing"]), (2644, -9000, 115000))
        closing = self.closing(desk, entries)
        self.assertEqual(sum(v for (_, k), v in closing.items() if k.startswith("asset:stock:")), result["stores"]["inventoryBasis"])
        self.assertEqual(sum(v for (_, k), v in closing.items() if k.startswith("asset:wip:")), result["stores"]["wipBasis"])
        registers = {"commitment:purchase:design": "committed", "service:remaining:delivery": "promised"}
        self.assertEqual({key: closing["memo:cr", key] for key in registers}, {key: result["contracts"][name] for key, name in registers.items()})
        self.assertEqual(closing["cr", "liability:vendor:bill1"], -result["contracts"]["payable"])
        self.assertEqual(closing["cr", "liability:retention:bill1"], -result["contracts"]["retained"])

    def test_one_changed_centicredit_breaks_the_agreement(self):
        for name, action, key in (("initiative", "sharedBill", "amount"), ("stores", "sellStock", "fee"), ("contracts", "vendorInvoice", "tax"), ("fleet", "impairAsset", "amount")):
            data = self.sample(name)
            desk, entries = self.ours(data)
            changed = json.loads(json.dumps(data))
            next(event for event in changed["events"] if action in event["action"])["action"][action][key] += 1
            with self.subTest(sample=name), self.assertRaises(AssertionError):
                self.agree(desk, entries, self.theirs(changed, counts=[]))

    def test_a_delivery_in_between_is_shared_with_what_is_set_aside(self):
        data = self.sample("delivery")
        desk, entries = self.ours(data)
        ours, theirs = self.closing(desk, entries), self.trial(self.theirs(data))
        self.assertEqual({key: (ours.get(key, 0), theirs.get(key, 0)) for key in {*ours, *theirs} if ours.get(key, 0) != theirs.get(key, 0)},
                         {("cr", "asset:stock:port:ore"): (2250, 2500), ("cr", "asset:wip:build:kiln"): (790, 540)})

    def test_counts_agree_and_leave_no_open_difference(self):
        _, entries = self.ours(self.first)
        counted = next(entry for entry in entries if entry["kind"] == "count")
        self.assertEqual({move["to"]["account"] for move in counted["moves"]}, {"memo:counted"})
        self.assertEqual(sum(move["unit"] == "count" for move in counted["moves"]), len(self.first["counts"]))

    def test_due_dates_agree_with_the_open_invoices(self):
        for name in ("initiative", "contracts"):
            data = self.sample(name)
            _, entries = self.ours(data)
            due = defaultdict(int)
            for entry in entries:
                for move in entry["moves"]:
                    for sign, end in ((-1, move["from"]), (1, move["to"])):
                        account, at = cell(entry, end)
                        if account == "memo:due":
                            due[dict(at)["lot"]] += sign * int(move["amount"])
            result = self.theirs(data)["contracts"]
            wanted = {row["invoice"]: row["due"] for row in result["openInvoices"]} | {row["contract"]: row["deadline"] for row in result["orders"]}
            self.assertEqual({lot: time for lot, time in due.items() if time}, wanted, name)

    def test_what_an_asset_will_be_worth_at_its_end_is_what_the_events_say(self):
        found = set()
        for name in NAMES:
            data, kept, said = self.sample(name), defaultdict(int), {}
            for row in data["events"]:
                (action, body), = row["action"].items()
                if "life" in body:
                    said[body["serial"]] = body["life"]["residual"]
                if action in ("loseAsset", "retireAsset", "sellAsset"):
                    said.pop(body["serial"])
            for entry in self.ours(data)[1]:
                for move in entry["moves"]:
                    for sign, end in ((-1, move["from"]), (1, move["to"])):
                        if end["account"] == WORTH:
                            kept[dict(cell(entry, end)[1])["lot"]] += sign * int(move["amount"])
            self.assertEqual({lot: amount for lot, amount in kept.items() if amount}, {lot: amount for lot, amount in said.items() if amount})
            found |= {name for amount in kept.values() if amount}
        self.assertEqual(found, {"initiative", "fleet"})

    def test_the_policy_carries_the_same_dated_authority(self):
        purposes = {row["id"]: row for row in Translator(self.first).policy()["purposes"]}
        for end, known in ((59, 60), (100, 110)):
            for node in self.theirs(self.first, end=end, knowledge=known, counts=[])["work"]["nodes"]:
                rows = [r for r in purposes[node["id"]]["revisions"] if int(r["effectiveMs"]) <= end and int(r["admittedMs"]) <= known]
                self.assertEqual([rows[-1][key] for key in ("revision", "status", "officer", "authority", "ceiling")],
                                 [node["revision"], node["status"], node["officer"], node["authority"], str(node["ceiling"])])

    def test_an_identification_is_dated_at_the_movement_it_explains(self):
        desk, entries = self.ours(self.first)
        early = self.closing(desk, self.seen(entries, 50, 110))
        late = self.trial(self.theirs(self.first, end=50, knowledge=110, counts=[]))
        self.assertEqual({key: (early.get(key, 0), late.get(key, 0)) for key in {*early, *late} if early.get(key, 0) != late.get(key, 0)},
                         {("cr", "revenue:service"): (-200, 0), ("cr", "expense:fee"): (200, 0)})

    def test_the_named_differences_are_the_only_ones(self):
        used = set()
        for name in NAMES:
            for row in self.theirs(self.sample(name))["financial"]["trial"]:
                code = ":".join(row["account"].split(":")[:2])
                if row["closing"] and code in DIFFERENCES:
                    used.add(code)
        self.assertEqual(used, set(DIFFERENCES))


def step(index, action, work=None):
    return {"id": f"other-{index}", "at": 5 + index, "observed": 5 + index, "admitted": 6 + index, "ref": f"other-receipt-{index}", "work": work,
            "revision": 1 if work else None, "pilot": None, "site": "port", "action": action}


OWN = {name: [step(index, action, work) for index, (action, work) in enumerate(rows)] for name, rows in {
    "delivery": [
        ({"purchase": {"place": "port", "item": "ore", "units": 10, "landed": 1000}}, "build"),
        ({"issueStock": {"job": "kiln", "place": "port", "item": "ore", "units": 5}}, "build"),
        ({"purchase": {"place": "port", "item": "ore", "units": 10, "landed": 2000}}, "build"),
        ({"convertJob": {"job": "kiln", "cost": 40, "inputs": [{"item": "ore", "units": 5}]}}, "build")],
    "other": [
        ({"grant": {"amount": 700}}, None), ({"service": {"amount": 900}}, "haul"), ({"reserve": {"amount": 300}}, None), ({"reserve": {"amount": 40}}, None),
        ({"unreserve": {"amount": 100}}, None), ({"distribute": {"amount": 250}}, None), ({"taxPaid": {"amount": 60}}, None),
        ({"unidentifiedIn": {"amount": 90, "owner": "treasurer", "needed": "receipt"}}, None),
        ({"identify": {"entry": "other-7", "amount": 30, "classification": "grant"}}, None),
        ({"identify": {"entry": "other-7", "amount": 20, "classification": "capital"}}, None),
        ({"unidentifiedOut": {"amount": 50, "owner": "treasurer", "needed": "invoice"}}, None),
        ({"identify": {"entry": "other-10", "amount": 10, "classification": "tax"}}, "build"),
        ({"identify": {"entry": "other-10", "amount": 15, "classification": "overhead"}}, None)]}.items()}
NAMES = ["initiative", "stores", "contracts", "fleet", "assignments", "other"]


if __name__ == "__main__":
    BINARY = str(Path(sys.argv.pop(1)).resolve())
    unittest.main()
