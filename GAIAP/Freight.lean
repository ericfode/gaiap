import Std

namespace GAIAP

structure SaleTerms where
  basis : Nat
  price : Nat
  freight : Nat
  deriving Repr

structure Trade where
  sellerCashChange : Int
  sellerClaim : Nat
  sellerEarnings : Int
  buyerCashChange : Int
  buyerDuty : Nat
  buyerInventory : Nat
  carrierReceipt : Nat
  deriving DecidableEq, Repr

def deliver (terms : SaleTerms) : Trade :=
  { sellerCashChange := -(terms.freight : Int)
    sellerClaim := terms.price
    sellerEarnings := (terms.price : Int) - terms.basis - terms.freight
    buyerCashChange := 0
    buyerDuty := terms.price
    buyerInventory := terms.price
    carrierReceipt := terms.freight }

def settle (t : Trade) : Trade :=
  { t with sellerCashChange := t.sellerCashChange + t.sellerClaim, sellerClaim := 0,
           buyerCashChange := t.buyerCashChange - t.buyerDuty, buyerDuty := 0 }

structure Group where
  cashChange : Int
  inventory : Int
  earnings : Int
  deriving DecidableEq, Repr

def consolidate (openingBasis : Nat) (t : Trade) : Group :=
  let cash := t.sellerCashChange + t.buyerCashChange
  let inventory := (t.buyerInventory : Int) - t.sellerEarnings
  { cashChange := cash, inventory, earnings := cash + inventory - openingBasis }

theorem delivery_reconciles (s : SaleTerms) :
    let t := deliver s
    t.sellerClaim = t.buyerDuty ∧
    t.sellerCashChange + t.sellerClaim - s.basis = t.sellerEarnings ∧
    t.buyerCashChange + t.buyerInventory - t.buyerDuty = 0 ∧
    t.sellerCashChange + t.buyerCashChange + t.carrierReceipt = 0 := by
  simp [deliver]
  omega

theorem settlement_once (t : Trade) :
    settle (settle t) = settle t ∧ (settle t).sellerEarnings = t.sellerEarnings ∧
    (settle t).sellerCashChange + (settle t).sellerClaim = t.sellerCashChange + t.sellerClaim ∧
    (settle t).buyerCashChange - (settle t).buyerDuty = t.buyerCashChange - t.buyerDuty := by
  simp [settle]

theorem eliminates_internal_margin (s : SaleTerms) :
    let g := consolidate s.basis (deliver s)
    g.inventory = (s.basis : Int) + s.freight ∧ g.earnings = 0 ∧
    g.cashChange + g.inventory = s.basis ∧ consolidate s.basis (settle (deliver s)) = g := by
  simp [consolidate, deliver, settle]
  omega

end GAIAP
