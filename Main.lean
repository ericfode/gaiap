import GAIAP
import Lean.Data.Json
import Lean.Elab.Deriving.FromToJson

open GAIAP Lean

deriving instance FromJson, ToJson for Key, Event, Entry, Cutoff, Package, Job,
  Step, Supply, Claim, Offers, Station, Verdict, Report, SaleTerms, Trade, Group

structure Limit where
  resource : String
  supply : Supply
  deriving FromJson, ToJson

inductive Request where
  | ledger (events : List Event) (estimatedValue : Option Nat)
  | journal (entries : List Entry) (cutoffs : List Cutoff)
  | station (terms : Station)
  | bid (depth price : Nat) (lots : List Nat)
  | plan (limits : List Limit) (claims : List (Claim String)) (free : Nat) (cash : Option (List Step))
  | freight (terms : SaleTerms)
  | handoff (lot : Package) (carrier : String)
  | endAssignment (job : Job)
  deriving FromJson, ToJson

def summarize (b : Books) : Json :=
  Json.mkObj [
    ("cash", toJson b.cash), ("restricted", toJson b.restricted), ("debt", toJson b.debt),
    ("units", toJson b.units), ("basis", toJson b.basis), ("netAssets", toJson b.netAssets),
    ("contributions", toJson b.contributions), ("earnings", toJson b.earnings),
    ("revenue", toJson b.revenue), ("costOfSales", toJson b.costOfSales),
    ("used", toJson b.used), ("fees", toJson b.fees),
    ("pendingIn", toJson b.pendingIn), ("pendingOut", toJson b.pendingOut),
    ("openItems", toJson b.openItems), ("grossUnexplained", toJson (b.pendingIn + b.pendingOut)),
    ("unexplained", toJson b.unexplained)]

def admitAll (entries : List Entry) : Except String Journal :=
  entries.foldlM (fun j e =>
    match admitEntry j e with
    | some next => .ok next
    | none => .error s!"Inadmissible evidence for {e.key.source}/{e.key.epoch}/{e.key.eventId}") []

def statement (j : Journal) (cut : Cutoff) : Except String Json :=
  match close {} j cut with
  | none => .error "Impossible posting at this cutoff"
  | some b => .ok (summarize b)

def answer : Request → Except String Json
  | .ledger events estimatedValue => do
    let entries := events.zipIdx.map fun (e, i) =>
      { key := ⟨"ledger", 1, toString i⟩, effective := i, observed := i, admitted := i, event := e : Entry }
    let j ← admitAll entries
    let result ← statement j ⟨events.length, events.length⟩
    return Json.mkObj [("books", result), ("estimatedValue", toJson estimatedValue)]
  | .journal entries cutoffs => do
    let j ← admitAll entries
    let statements ← cutoffs.mapM (statement j)
    return Json.mkObj [("uniqueEntries", toJson j.length), ("statements", toJson statements)]
  | .station s => .ok (Json.mkObj [
      ("restore", toJson (s.plan 0)), ("expand", toJson (s.plan 1)),
      ("incrementFunded", toJson s.incrementFunded)])
  | .bid depth price lots =>
    let allocated := fills depth lots
    .ok (Json.mkObj [("fills", toJson allocated), ("gross", toJson (allocated.sum * price)),
      ("unmatched", toJson (lots.sum - allocated.sum))])
  | .plan limits claims free cash => do
    unless (limits.map Limit.resource).Nodup do throw "Duplicate resource limit"
    let supply (key : String) :=
      ((limits.find? fun item => item.resource == key).map Limit.supply).getD .unknown
    let report := assess supply claims free cash
    let withSupport := report.margin.bind fun _ => cash.map supportedSurplus
    return Json.mkObj [("report", toJson report), ("includingSupport", toJson withSupport)]
  | .freight terms =>
    let t := deliver terms
    .ok (Json.mkObj [("delivery", toJson t), ("payment", toJson (settle t)),
      ("ifConsolidated", toJson (consolidate terms.basis t))])
  | .handoff lot carrier =>
    let p := lot.handoff carrier
    .ok (Json.mkObj [("contract", toJson p), ("ownerUnits", toJson (p.ownedBy lot.owner)),
      ("carrierOwnedUnits", toJson (p.ownedBy carrier))])
  | .endAssignment job => .ok (toJson job.endAssignment)

def evaluate (raw : Json) : Except String Json := do
  let request ← fromJson? (α := Request) raw
  unless toJson request == raw do
    throw "Input did not round-trip. Check field names, omitted fields and numeric units."
  answer request

def checkCases (data : Json) : Except String Nat := do
  let rows ← data.getArr?
  if rows.isEmpty then throw "No cases supplied"
  let mut ids := []
  for row in rows do
    let id ← row.getObjValAs? String "id"
    if id.isEmpty || ids.contains id then throw s!"Empty or duplicate case ID {id}"
    ids := id :: ids
    let input ← row.getObjVal? "input"
    let expected ← row.getObjVal? "expected"
    let actual ← (evaluate input).mapError (fun e => s!"{id} — {e}")
    unless actual == expected do
      throw s!"{id} failed\nExpected {expected.pretty}\nReceived {actual.pretty}"
  return rows.size

def readJson (file : String) : IO Json := do
  let source ← IO.FS.readFile file
  IO.ofExcept (Json.parse source)

def main (args : List String) : IO Unit := do
  match args with
  | ["run", file] =>
    IO.println (← IO.ofExcept (evaluate (← readJson file))).pretty
  | ["check", file] =>
    let n ← IO.ofExcept (checkCases (← readJson file))
    IO.println s!"Passed {n} GAIAP cases."
  | _ => throw (IO.userError "Usage: gaiap run INPUT.json | gaiap check CASES.json")
