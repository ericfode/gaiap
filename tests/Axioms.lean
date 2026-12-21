import GAIAP
import Lean

open Lean Elab Command

run_cmd do
  let env ← getEnv
  let allowed := [``propext, ``Classical.choice, ``Quot.sound]
  for (name, info) in env.constants do
    if (`GAIAP).isPrefixOf name && info.isTheorem then
      for ax in ← collectAxioms name do
        unless allowed.contains ax do
          throwError "{name} depends on an unapproved axiom {ax}"
