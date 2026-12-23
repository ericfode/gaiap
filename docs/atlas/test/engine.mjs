import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
import '../engine.js'

const { gaiap } = globalThis.G
const cases = JSON.parse(readFileSync(new URL('../../../examples/cases.json', import.meta.url)))
for (const { id, input, expected } of cases) assert.deepEqual(gaiap.answer(input), expected, id)

const start = gaiap.run(gaiap.books(), [{ capital: { amount: 20000 } }, { buy: { units: 10, landed: 10000 } }])
for (const event of [
  { capital: { amount: 500 } }, { loan: { principal: 700 } }, { restrictCash: { amount: 900 } }, { buy: { units: 3, landed: 4001 } },
  { sale: { units: 4, gross: 6000, fee: 200 } }, { service: { units: 4, collected: 5200 } }, { unidentifiedIn: { amount: 800 } }, { unidentifiedOut: { amount: 300 } },
]) {
  const { after, credits } = gaiap.moves(start, event)
  assert.equal(gaiap.cameIn(after), gaiap.stillHere(after) + gaiap.gone(after))
  assert.ok(credits.every(m => m.from !== m.to && m.amount > 0))
}
console.log(`${cases.length} reference cases agree`)
