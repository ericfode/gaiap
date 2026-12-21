import GAIAP.Books

namespace GAIAP

structure Entry where
  key : Key
  effective : Nat
  observed : Nat
  admitted : Nat
  event : Event
  deriving DecidableEq, Repr

abbrev Journal := List Entry

def lookupKey (j : Journal) (k : Key) : Option Entry :=
  j.find? fun x => decide (x.key = k)

def Event.resolves (root : Key) : Event → Bool
  | .identifyRevenue k _ => decide (k = root)
  | _ => false

def hasEvidence (j : Journal) (e : Entry) : Bool :=
  match e.event with
  | .identifyRevenue k a =>
    match lookupKey j k with
    | none => false
    | some original =>
      decide (original.event = .unidentifiedIn a ∧ original.effective = e.effective ∧
        k.epoch = e.key.epoch ∧ a > 0) && !(j.any fun x => x.event.resolves k)
  | _ => true

def admissible (j : Journal) (e : Entry) : Bool :=
  decide (e.key.source ≠ "" ∧ e.key.eventId ≠ "" ∧ e.effective ≤ e.observed ∧
    e.observed ≤ e.admitted ∧ (j.head?.map Entry.admitted).getD 0 ≤ e.admitted) &&
    hasEvidence j e

def admitEntry (j : Journal) (e : Entry) : Option Journal :=
  match lookupKey j e.key with
  | some prev =>
    if prev.effective = e.effective ∧ prev.event = e.event then some j else none
  | none => if admissible j e then some (e :: j) else none

structure Cutoff where
  economic : Nat
  knowledge : Nat
  deriving Repr

def visible (j : Journal) (cut : Cutoff) : List Entry :=
  (j.filter fun e => decide (e.effective ≤ cut.economic ∧ e.admitted ≤ cut.knowledge)).reverse

def close (opening : Books) (j : Journal) (cut : Cutoff) : Option Books :=
  let entries := (visible j cut).mergeSort (fun a b => a.effective ≤ b.effective)
  run opening (entries.map Entry.event)

theorem close_balanced {opening result : Books} {j : Journal} {cut : Cutoff}
    (hb : opening.balanced) (hc : close opening j cut = some result) : result.balanced :=
  (run_reconciles hb hc).1

theorem admit_shape {j j' : Journal} {e : Entry} (ha : admitEntry j e = some j') :
    j' = j ∨ j' = e :: j := by
  unfold admitEntry at ha
  split at ha <;> split at ha <;> simp_all

theorem replay_once {j j' : Journal} {e : Entry} (ha : admitEntry j e = some j') :
    admitEntry j' e = some j' := by
  rcases admit_shape ha with rfl | rfl
  · exact ha
  · simp [admitEntry, lookupKey]

theorem preserves_issued_close {j j' : Journal} {e : Entry} {cut : Cutoff}
    (opening : Books) (ha : admitEntry j e = some j') (late : cut.knowledge < e.admitted) :
    close opening j' cut = close opening j cut := by
  rcases admit_shape ha with rfl | rfl
  · rfl
  · simp [close, visible, Nat.not_le_of_lt late]

theorem cannot_resolve_twice {j : Journal} {correction prev : Entry} {k : Key} {a : Nat}
    (he : correction.event = .identifyRevenue k a) (fresh : lookupKey j correction.key = none)
    (hp : prev ∈ j) (resolved : prev.event.resolves k = true) :
    admitEntry j correction = none := by
  have seen : j.any (fun x => x.event.resolves k) = true :=
    List.any_eq_true.mpr ⟨prev, hp, resolved⟩
  simp [admitEntry, fresh, admissible, hasEvidence, he, seen]
  split <;> simp

structure Package where
  owner : String
  custodian : String
  units : Nat
  deriving Repr

def Package.ownedBy (p : Package) (entity : String) : Nat :=
  if p.owner = entity then p.units else 0

def Package.handoff (p : Package) (carrier : String) : Package :=
  { p with custodian := carrier }

theorem handoff_preserves_ownership (p : Package) (carrier entity : String) :
    (p.handoff carrier).ownedBy entity = p.ownedBy entity := rfl

structure Job where
  accountable : String
  reserved : Nat
  operator : Option String
  deriving Repr

def Job.endAssignment (j : Job) : Job := { j with operator := none }

theorem assignment_preserves_obligation (j : Job) :
    j.endAssignment.reserved = j.reserved ∧ j.endAssignment.accountable = j.accountable :=
  ⟨rfl, rfl⟩

end GAIAP
