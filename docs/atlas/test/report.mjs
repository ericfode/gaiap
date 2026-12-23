import assert from 'node:assert/strict'
import { readFileSync, readdirSync } from 'node:fs'
import '../kit.js'
import '../ledger.js'
import '../reader.js'
import '../sheet.js'
import '../report.js'

const { G } = globalThis
const home = new URL('../../../examples/manager/', import.meta.url)
const files = readdirSync(home, { recursive: true }).filter(name => /(report|week-\d+)\.json$/.test(name))
assert.ok(files.length > 4)
for (const name of files) {
  const text = readFileSync(new URL(name, home), 'utf8'), { result, jobs } = JSON.parse(text)
  const found = G.report(text), week = G.ledger.reckon({ ...found, certain: true })
  assert.equal(week.earned, Number(result.netIncome), name)
  assert.equal(week.gap, Number(result.cash.unexplained), name)
  for (const job of jobs.rows) assert.equal(week.bars[job.title]?.value ?? 0, Number(job.result), `${name}, ${job.title}`)
}
assert.equal(G.report('Job\tShips'), null)
assert.match(G.report('{"format":').why, /cut off/)
assert.match(G.report('{"format":"gaiap-policy/1"}').why, /gaiap-policy\/1/)
console.log(`${files.length} reports of the program give the same result, job by job`)
