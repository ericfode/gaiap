import GAIAP.Station

namespace GAIAP

def exampleStation (price : Nat) : Station :=
  { free := 10000, receipts := 5200, required := some 4
    offers := ⟨[price, price, price, price, price], true⟩
    slots := .exactCount 5 }

theorem restoration_threshold (p : Nat) :
    ((exampleStation p).plan 0).verdict = .selfMaintaining ↔ p ≤ 1300 := by
  simp [Station.plan, exampleStation, assess, Offers.supply, Offers.cost, Supply.rulesOut,
    Supply.covers, totalFor, selfFunding, surplus, bridge, lowPoint, Step.net]
  omega

theorem expansion_threshold (p : Nat) :
    (exampleStation p).incrementFunded = true ↔ p ≤ 1040 := by
  rw [Station.incrementFunded, decide_eq_true_iff, restoration_threshold]
  simp [Station.plan, exampleStation, assess, Offers.supply, Offers.cost, Supply.rulesOut,
    Supply.covers, totalFor, selfFunding, surplus, bridge, lowPoint, Step.net]
  omega

end GAIAP
