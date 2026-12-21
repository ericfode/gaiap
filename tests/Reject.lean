import GAIAP

open GAIAP

private def root : Entry :=
  ⟨⟨"station", 1, "credit"⟩, 8, 9, 10, .unidentifiedIn 500⟩

private def evidence : Entry :=
  ⟨⟨"station", 1, "receipt"⟩, 8, 13, 14, .identifyRevenue root.key 500⟩

example : post {} (.buy 2 100) = none := by decide
example : post { cash := 200 } (.buy 0 100) = none := by decide
example : post { units := 2, basis := 100 } (.sale 3 200 0) = none := by decide
example : post { units := 2, basis := 100 } (.sale 1 10 11) = none := by decide
example : post { restricted := 300 } (.buy 1 100) = none := by decide
example : post { cash := 100 } (.freeCash 1) = none := by decide
example : post { units := 2 } (.service 3 500) = none := by decide

example : admitEntry [] evidence = none := by decide
example : admitEntry [root] { root with event := .unidentifiedIn 800 } = none := by decide
example : admitEntry [] { root with observed := 7 } = none := by decide
example : admitEntry [root] { evidence with admitted := 12 } = none := by decide
example : admitEntry [root] { evidence with effective := 9 } = none := by decide
example : admitEntry [root] { evidence with key.epoch := 2 } = none := by decide
example : admitEntry [root] { evidence with event := .identifyRevenue root.key 499 } = none := by decide
example : admitEntry [evidence, root] { evidence with key.eventId := "other" } = none := by decide
example : admitEntry [root] evidence = some [evidence, root] := by decide

example : (assess (fun _ : String => .atLeast 2) [⟨"water", 3⟩] 100 (some [])).verdict =
    .unknown := by decide
example : (assess (fun _ : String => .exactCount 2) [⟨"water", 3⟩] 100 none).margin =
    none := by decide
example : (exampleStation 1041).incrementFunded = false := by decide
example : (exampleStation 1040).incrementFunded = true := by decide
