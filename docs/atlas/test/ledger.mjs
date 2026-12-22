import assert from 'node:assert/strict'
import '../kit.js'
import '../ledger.js'

const { ledger, range, sum } = globalThis.G
const week = `Job\tShips\tWent out\tCame back\tShips lost
Plates\t6\t22,900\t41,300\t0
Ore\t12\t18,400\t31,250\t0
Ice\t5\t9,800\t6,150\t0
Far run\t8\t14,700\t19,900\t12,450
Wallet before\t60,000
Wallet after\t79,480
Ships bought\t12,450`
const answer = text => ledger.reckon(ledger.read(text))
const results = found => Object.values(found.bars).map(bar => [bar.name, bar.value / 100])

const own = answer(week)
assert.deepEqual(results(own), [['Plates', 18400], ['Ore', 12850], ['Ice', -3650], ['Far run', -7250]])
assert.deepEqual([own.earned, own.says, own.gap], [2035000, 1948000, -87000])
assert.deepEqual(own.first, { look: 'job', name: 'Far run', steady: true })

const pilots = `${ledger.pilots}
Asa, Ore, 1200, 4650, 0
Ivo, Far run, 6300, 7900, 12450
Pilot, Job, Went out, Came back, Ships lost
Uma, Ice, 900, 0, 0
Eli, Ore, 1000, 3000, 0`
assert.deepEqual(results(answer(pilots)), [['Ore', 5450], ['Ice', -900], ['Far run', -10850]])
assert.equal(answer(pilots).bars.Ore.ships, 2)

const journal = `Day;Job;What;Amount;Ships lost
Mon;Ore;Fuel;-1.200;
Mon;Ore;Ore sold;4.650;
Wed;Far run;Ship lost;;12.450
Thu;;Docking;-150;`
assert.deepEqual(results(answer(journal)), [['Ore', 3450], ['No job named', -150], ['Far run', -12450]])

assert.equal(answer(week.replace('12,450\nWallet', '\nWallet')).first, null)
assert.deepEqual(answer(week.replace('14,700', '')).blank, ['Far run'])
assert.deepEqual(answer(week.replace('79,480', '90,000')).first, { look: 'gap', loss: 725000 })
assert.deepEqual(ledger.read(week.replace('9,800', 'lots')).problems, ['Line 4, Went out: \u201clots\u201d is not a number'])
assert.deepEqual(ledger.read('Job\tShips\tWent out\nOre\t3').problems, ['Line 2 has 2 cells, the first line has 3'])
assert.equal(ledger.read('Fuel\t300\nRent\t20'), null)
assert.deepEqual(['1,200', '1.200', "1'200", '1200.50', '1.2k', '3m', '(75)', '\u221275 cr', '1,2,3', 'abc'].map(ledger.money), [120000, 120000, 120000, 120050, 120000, 300000000, -7500, -7500, null, null])

let seed = 7
const roll = most => (seed = seed * 48271 % 2147483647) % most
for (const _ of range(400)) {
  const jobs = range(1 + roll(9)).map(i => ({ name: `Job ${i}`, ships: 1 + roll(40), out: roll(9e6), back: roll(9e6), lost: roll(3) ? 0 : roll(4e6), kept: null }))
  const wallet = { before: roll(9e7), after: roll(9e7), bought: roll(4e6), otherIn: roll(4e6), otherOut: roll(4e6) }
  const found = ledger.reckon({ jobs, wallet }), bars = Object.values(found.bars)
  assert.equal(found.earned + found.gap, found.says)
  assert.equal(found.gap, wallet.after - wallet.before - wallet.otherIn + wallet.otherOut + wallet.bought - sum(jobs, job => job.back - job.out))
  assert.ok(bars.every((bar, i) => bar.start === sum(bars.slice(0, i), one => one.units) && (!i || bar.each <= bars[i - 1].each)))
  const again = ledger.read(ledger.write({ jobs, wallet }))
  assert.deepEqual([again.problems, again.jobs, again.wallet], [[], jobs, wallet])
}
console.log('Own books add up')
