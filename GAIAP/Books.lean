import Std

namespace GAIAP

structure Key where
  source : String
  epoch : Nat
  eventId : String
  deriving DecidableEq, Repr

structure Books where
  cash : Nat := 0
  restricted : Nat := 0
  units : Nat := 0
  basis : Nat := 0
  debt : Nat := 0
  contributions : Nat := 0
  revenue : Nat := 0
  costOfSales : Nat := 0
  used : Nat := 0
  fees : Nat := 0
  openItems : Nat := 0
  pendingIn : Nat := 0
  pendingOut : Nat := 0
  deriving DecidableEq, Repr

inductive Event where
  | capital (amount : Nat)
  | loan (principal : Nat)
  | restrictCash (amount : Nat)
  | freeCash (amount : Nat)
  | buy (units landed : Nat)
  | sale (units gross fee : Nat)
  | service (units collected : Nat)
  | unidentifiedIn (amount : Nat)
  | unidentifiedOut (amount : Nat)
  | identifyRevenue (original : Key) (amount : Nat)
  deriving DecidableEq, Repr

def Books.netAssets (b : Books) : Int :=
  (b.cash : Int) + b.restricted + b.basis - b.debt

def Books.earnings (b : Books) : Int :=
  (b.revenue : Int) - b.costOfSales - b.used - b.fees

def Books.unexplained (b : Books) : Int := (b.pendingIn : Int) - b.pendingOut

def Books.balanced (b : Books) : Prop :=
  b.netAssets = (b.contributions : Int) + b.earnings + b.unexplained

def releaseCost (basis stock n : Nat) : Nat :=
  (stock / 2 + n * basis) / stock

theorem release_le_basis {basis stock n : Nat} (h : n ≤ stock) :
    releaseCost basis stock n ≤ basis := by
  simp only [releaseCost]
  by_cases hz : stock = 0
  · simp [hz]
  have hs : 0 < stock := by omega
  have hmul := Nat.mul_le_mul_right basis h
  rw [Nat.mul_comm stock basis] at hmul
  apply Nat.lt_succ_iff.mp
  rw [Nat.div_lt_iff_lt_mul hs, Nat.succ_mul]
  omega

theorem release_all (basis stock : Nat) (h : 0 < stock) :
    releaseCost basis stock stock = basis := by
  simp only [releaseCost]
  rw [Nat.add_mul_div_left _ _ h, Nat.div_eq_of_lt (by omega), Nat.zero_add]

def post (b : Books) : Event → Option Books
  | .capital a => some { b with cash := b.cash + a, contributions := b.contributions + a }
  | .loan a => some { b with cash := b.cash + a, debt := b.debt + a }
  | .restrictCash a =>
    if a ≤ b.cash then some { b with cash := b.cash - a, restricted := b.restricted + a }
    else none
  | .freeCash a =>
    if a ≤ b.restricted then some { b with cash := b.cash + a, restricted := b.restricted - a }
    else none
  | .buy q paid =>
    if 0 < q ∧ paid ≤ b.cash then
      some { b with cash := b.cash - paid, units := b.units + q, basis := b.basis + paid }
    else none
  | .sale q gross fee =>
    if 0 < q ∧ q ≤ b.units ∧ fee ≤ b.cash + gross then
      let cost := releaseCost b.basis b.units q
      some { b with cash := b.cash + gross - fee, units := b.units - q, basis := b.basis - cost,
                    revenue := b.revenue + gross, costOfSales := b.costOfSales + cost, fees := b.fees + fee }
    else none
  | .service q collected =>
    if 0 < q ∧ q ≤ b.units then
      let cost := releaseCost b.basis b.units q
      some { b with cash := b.cash + collected, units := b.units - q, basis := b.basis - cost,
                    revenue := b.revenue + collected, used := b.used + cost }
    else none
  | .unidentifiedIn a =>
    if 0 < a then some { b with cash := b.cash + a, openItems := b.openItems + 1, pendingIn := b.pendingIn + a }
    else none
  | .unidentifiedOut a =>
    if 0 < a ∧ a ≤ b.cash then some { b with cash := b.cash - a, openItems := b.openItems + 1, pendingOut := b.pendingOut + a }
    else none
  | .identifyRevenue _ a =>
    if 0 < a ∧ a ≤ b.pendingIn ∧ 0 < b.openItems then
      some { b with openItems := b.openItems - 1, pendingIn := b.pendingIn - a, revenue := b.revenue + a }
    else none

def Event.movement : Event → Int
  | .buy q _ => q
  | .sale q _ _ | .service q _ => -(q : Int)
  | _ => 0

def run (b : Books) : List Event → Option Books
  | [] => some b
  | e :: es => (post b e).bind fun next => run next es

theorem post_preserves_balance {b c : Books} {e : Event}
    (hb : b.balanced) (hp : post b e = some c) : c.balanced := by
  unfold Books.balanced Books.netAssets Books.earnings Books.unexplained at *
  cases e with
  | sale q g f | service q g =>
    have costBound := @release_le_basis b.basis b.units q
    simp only [post] at hp
    split at hp
    · simp only [Option.some.injEq] at hp
      subst c
      simp only
      omega
    · contradiction
  | _ =>
    simp only [post] at hp
    try split at hp <;> try contradiction
    all_goals
      simp only [Option.some.injEq] at hp
      subst c
      simp only
      omega

theorem post_reconciles_units {b c : Books} {e : Event}
    (hp : post b e = some c) : (c.units : Int) = b.units + e.movement := by
  cases e <;> simp only [post] at hp
  all_goals try split at hp <;> try contradiction
  all_goals
    simp only [Option.some.injEq] at hp
    subst c
    simp only [Event.movement]
    omega

theorem run_reconciles {b c : Books} {es : List Event}
    (hb : b.balanced) (hr : run b es = some c) :
    c.balanced ∧ (c.units : Int) = b.units + (es.map Event.movement).sum := by
  induction es generalizing b with
  | nil =>
    simp [run] at hr
    subst c
    simp [hb]
  | cons e es ih =>
    cases hp : post b e with
    | none => simp [run, hp] at hr
    | some next =>
      simp [run, hp] at hr
      obtain ⟨balance, units⟩ := ih (post_preserves_balance hb hp) hr
      have movement := post_reconciles_units hp
      exact ⟨balance, by simp only [List.map_cons, List.sum_cons]; omega⟩

theorem purchase_preserves_earnings {b c : Books} {q paid : Nat}
    (hp : post b (.buy q paid) = some c) : c.earnings = b.earnings := by
  simp only [post] at hp
  split at hp
  · simp only [Option.some.injEq] at hp
    subst c
    rfl
  · contradiction

theorem identification_preserves_cash {b c : Books} {k : Key} {a : Nat}
    (hp : post b (.identifyRevenue k a) = some c) : c.cash = b.cash := by
  simp only [post] at hp
  split at hp
  · simp only [Option.some.injEq] at hp
    subst c
    rfl
  · contradiction

end GAIAP
