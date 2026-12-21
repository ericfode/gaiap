import Std

namespace GAIAP

structure Step where
  collections : Nat := 0
  recurring : Nat := 0
  replacement : Nat := 0
  mandatory : Nat := 0
  reserveIncrease : Nat := 0
  support : Nat := 0
  deriving DecidableEq, Repr

def Step.net (s : Step) : Int :=
  (s.collections : Int) - s.recurring - s.replacement - s.mandatory - s.reserveIncrease

def surplus (steps : List Step) : Int := (steps.map Step.net).sum

def supportedSurplus (steps : List Step) : Int :=
  surplus steps + (steps.map Step.support).sum

theorem support_is_separate (s : Step) (amount : Nat) (ss : List Step) :
    surplus ({ s with support := amount } :: ss) = surplus (s :: ss) := rfl

def lowPoint : List Step → Int
  | [] => 0
  | s :: ss => min 0 (s.net + lowPoint ss)

def bridge (free : Nat) (ss : List Step) : Nat :=
  (-(free : Int) - lowPoint ss).toNat

def respectsFloors (free : Int) (ss : List Step) : Prop :=
  ∀ pre rest : List Step, ss = pre ++ rest → 0 ≤ free + surplus pre

theorem lowPoint_spec (free : Int) (ss : List Step) :
    respectsFloors free ss ↔ 0 ≤ free + lowPoint ss := by
  induction ss generalizing free with
  | nil =>
    constructor
    · intro h
      simpa [surplus, lowPoint] using h [] [] rfl
    · intro h pre rest heq
      cases pre with
      | nil => simpa [surplus, lowPoint] using h
      | cons => contradiction
  | cons s ss ih =>
    have step (x : Step) (xs : List Step) : surplus (x :: xs) = x.net + surplus xs := by
      simp [surplus]
    constructor
    · intro h
      have opening : 0 ≤ free := by simpa [surplus] using h [] (s :: ss) rfl
      have later : respectsFloors (free + s.net) ss := by
        intro pre rest heq
        have hh := h (s :: pre) rest (by simp [heq])
        rw [step] at hh
        omega
      have tail := (ih (free + s.net)).mp later
      rw [lowPoint]
      omega
    · intro h pre rest heq
      rw [lowPoint] at h
      cases pre with
      | nil =>
        simp only [surplus, List.map_nil, List.sum_nil]
        omega
      | cons x xs =>
        obtain ⟨rfl, tailEq⟩ := List.cons.inj heq
        have tail := (ih (free + s.net)).mpr (by omega)
        have hh := tail xs rest tailEq
        rw [step]
        omega

theorem bridge_minimal (free extra : Nat) (ss : List Step) :
    respectsFloors ((free : Int) + extra) ss ↔ bridge free ss ≤ extra := by
  rw [lowPoint_spec]
  unfold bridge
  omega

def selfFunding (free : Nat) (ss : List Step) : Bool :=
  decide (0 ≤ surplus ss ∧ bridge free ss = 0)

theorem selfFunding_spec (free : Nat) (ss : List Step) :
    selfFunding free ss = true ↔ 0 ≤ surplus ss ∧ respectsFloors free ss := by
  rw [selfFunding, decide_eq_true_iff, lowPoint_spec, bridge]
  omega

theorem replacement_bridge (receipts historical replacement other : Nat) :
    let realized := (receipts : Int) - historical - other
    let step : Step := { collections := receipts, recurring := other, replacement }
    surplus [step] = realized + historical - replacement := by
  simp [surplus, Step.net, -Int.natCast_mul]
  omega

theorem uniform_break_even (receipts units price : Nat) :
    0 ≤ surplus [{ collections := receipts, replacement := units * price }] ↔
    units * price ≤ receipts := by
  simp [surplus, Step.net, -Int.natCast_mul]

end GAIAP
