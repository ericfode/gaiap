import GAIAP.Funding

namespace GAIAP

inductive Supply where
  | exactCount (quantity : Nat)
  | atLeast (quantity : Nat)
  | unknown
  deriving DecidableEq, Repr

structure Claim (α : Type) where
  resource : α
  units : Nat
  deriving Repr

variable {α : Type} [DecidableEq α]

def totalFor (key : α) (claims : List (Claim α)) : Nat :=
  (claims.map fun c => if c.resource = key then c.units else 0).sum

def Supply.covers (s : Supply) (n : Nat) : Bool :=
  match s with
  | .exactCount q | .atLeast q => decide (n ≤ q)
  | .unknown => false

def Supply.rulesOut (s : Supply) (n : Nat) : Bool :=
  match s with
  | .exactCount q => decide (q < n)
  | _ => false

inductive Verdict where
  | unknown
  | physicallyShort
  | drawsCapital
  | selfMaintaining
  deriving DecidableEq, Repr

structure Report where
  verdict : Verdict
  margin : Option Int := none
  interimGap : Option Nat := none
  deriving DecidableEq, Repr

def assess (limits : α → Supply) (claims : List (Claim α)) (free : Nat)
    (cash : Option (List Step)) : Report :=
  if claims.any (fun c => (limits c.resource).rulesOut (totalFor c.resource claims)) then
    { verdict := .physicallyShort }
  else if claims.all (fun c => (limits c.resource).covers (totalFor c.resource claims)) then
    match cash with
    | none => { verdict := .unknown }
    | some ss =>
      { verdict := if selfFunding free ss then .selfMaintaining else .drawsCapital
        margin := some (surplus ss)
        interimGap := some (bridge free ss) }
  else { verdict := .unknown }

theorem funded_plan_sound {limits : α → Supply} {claims : List (Claim α)}
    {free : Nat} {cash : Option (List Step)}
    (h : (assess limits claims free cash).verdict = .selfMaintaining) :
    (∀ c ∈ claims, (limits c.resource).covers (totalFor c.resource claims) = true) ∧
    ∃ ss, cash = some ss ∧ 0 ≤ surplus ss ∧ respectsFloors free ss := by
  unfold assess at h
  split at h
  · contradiction
  split at h
  · rename_i covered
    cases cash with
    | none => contradiction
    | some ss =>
      have ok : selfFunding free ss = true := by
        cases he : selfFunding free ss <;> simp_all
      exact ⟨List.all_eq_true.mp covered, ss, rfl, (selfFunding_spec free ss).mp ok⟩
  · contradiction

theorem unpriced_shortage {limits : α → Supply} {claims : List (Claim α)}
    (free : Nat) (cash : Option (List Step)) (c : Claim α) (hc : c ∈ claims)
    (h : (limits c.resource).rulesOut (totalFor c.resource claims) = true) :
    assess limits claims free cash = { verdict := .physicallyShort } := by
  have short : claims.any (fun k => (limits k.resource).rulesOut (totalFor k.resource claims)) :=
    List.any_eq_true.mpr ⟨c, hc, h⟩
  simp [assess, short]

def fills (remaining : Nat) : List Nat → List Nat
  | [] => []
  | n :: ns => min remaining n :: fills (remaining - n) ns

theorem fills_total (capacity : Nat) (requests : List Nat) :
    (fills capacity requests).sum = min capacity requests.sum := by
  induction requests generalizing capacity with
  | nil => simp [fills]
  | cons n ns ih =>
    simp only [fills, List.sum_cons, ih]
    omega

end GAIAP
