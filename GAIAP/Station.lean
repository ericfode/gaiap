import GAIAP.Books
import GAIAP.Capacity

namespace GAIAP

structure Offers where
  delivered : List Nat
  complete : Bool
  deriving Repr

def Offers.supply (offers : Offers) : Supply :=
  if offers.complete then .exactCount offers.delivered.length
  else .atLeast offers.delivered.length

def Offers.cost (offers : Offers) (n : Nat) : Option Nat :=
  if n ≤ offers.delivered.length then some (offers.delivered.take n).sum else none

theorem next_unit (offers : Offers) (n : Nat) (h : n < offers.delivered.length) :
    offers.cost (n + 1) = (offers.cost n).map (· + offers.delivered[n]) := by
  unfold Offers.cost
  rw [ite_eq_left (Nat.succ_le_of_lt h), ite_eq_left (Nat.le_of_lt h), List.take_succ_eq_append_getElem h,
      List.sum_append]
  simp

inductive Resource where
  | supply
  | serviceSlots
  deriving DecidableEq, Repr

structure Station where
  free : Nat
  receipts : Nat
  required : Option Nat
  offers : Offers
  slots : Supply
  deriving Repr

def Station.plan (s : Station) (extra : Nat) : Report :=
  match s.required with
  | none => { verdict := .unknown }
  | some n =>
    let capacities : Resource → Supply
      | .supply => s.offers.supply
      | .serviceSlots => s.slots
    let needs := [⟨Resource.supply, n⟩, ⟨Resource.serviceSlots, n⟩,
                  ⟨Resource.supply, extra⟩, ⟨Resource.serviceSlots, extra⟩]
    let flows := (s.offers.cost (n + extra)).map fun cost =>
      ([{ collections := s.receipts }, { replacement := cost }] : List Step)
    assess capacities needs s.free flows

def Station.incrementFunded (s : Station) : Bool :=
  decide ((s.plan 0).verdict = .selfMaintaining ∧ (s.plan 1).verdict = .selfMaintaining)

theorem growth_requires_restoration (s : Station) (h : s.incrementFunded = true) :
    (s.plan 0).verdict = .selfMaintaining ∧ (s.plan 1).verdict = .selfMaintaining :=
  of_decide_eq_true h

theorem funded_requires_extra_unit (s : Station) (h : s.incrementFunded = true) :
    ∃ n, s.required = some n ∧ n + 1 ≤ s.offers.delivered.length ∧
      (s.offers.delivered.take (n + 1)).sum ≤ s.receipts := by
  have funded := (growth_requires_restoration s h).2
  unfold Station.plan at funded
  cases he : s.required with
  | none => simp [he] at funded
  | some n =>
    simp only [he] at funded
    obtain ⟨_, ss, hs, nonnegative, _⟩ := funded_plan_sound funded
    unfold Offers.cost at hs
    split at hs
    · rename_i enough
      simp at hs
      subst ss
      refine ⟨n, rfl, enough, ?_⟩
      simp [surplus, Step.net] at nonnegative
      omega
    · contradiction

theorem service_to_replacement {b c : Books} {q receipts : Nat}
    (hp : post b (.service q receipts) = some c) (price : Nat) :
    surplus [{ collections := receipts }, { replacement := price }] =
      (c.earnings - b.earnings) + releaseCost b.basis b.units q - price := by
  simp only [post] at hp
  split at hp
  · simp only [Option.some.injEq] at hp
    subst c
    simp [surplus, Step.net, Books.earnings]
    omega
  · contradiction

end GAIAP
