import assert from 'node:assert/strict'
import '../kit.js'
import '../ledger.js'
import '../reader.js'

const { ledger, reader, range, sum } = globalThis.G
const cents = value => value === null ? null : value * 100
const job = (name, ships, out, back, lost = 0, kept = null) => ({ name, ships, out: cents(out), back: cents(back), lost: cents(lost), kept: cents(kept) })
const purse = (before, after, more = {}) => Object.fromEntries(Object.entries({ before, after, ...more }).map(([key, value]) => [key, value * 100]))
const example = [job('Plates', 6, 22900, 41300), job('Ore', 12, 18400, 31250), job('Ice', 5, 9800, 6150), job('Far run', 8, 14700, 19900, 12450)]
const week = (jobs, wallet, last) => ledger.reckon({ jobs, wallet, last })
const results = found => Object.values(found.bars).map(bar => [bar.name, bar.value / 100])
const chain = found => found.chain.map(({ id, value }) => [id, value / 100])
const kinds = found => found.doubts.map(({ kind, job }) => [kind, job])
const swapped = (jobs, name, change) => jobs.map(one => one.name === name ? { ...one, ...change } : one)

const own = week(example, purse(60000, 79480, { bought: 12450 }))
assert.deepEqual(results(own), [['Plates', 18400], ['Ore', 12850], ['Ice', -3650], ['Far run', -7250]])
assert.deepEqual([own.earned, own.says, own.gap], [2035000, 1948000, -87000])
assert.deepEqual(own.first, { look: 'job', name: 'Far run', loss: 725000, minor: false })
assert.deepEqual(chain(own), [['wallet', 19480], ['bought', 12450], ['lost', -12450], ['week', 19480], ['jobs', 20350], ['gap', -870]])
assert.deepEqual(chain(week(example)), [['jobs', 20350]])
assert.deepEqual(week(example, purse(60000, 90000, { bought: 12450 })).first, { look: 'gap', name: 'Far run', loss: 725000, minor: false })
assert.equal(week(swapped(example, 'Far run', { lost: null })).first, null)
assert.deepEqual(week(swapped(example, 'Far run', { out: null })).empty, [{ job: 'Far run', key: 'out' }])
assert.equal(week(swapped(example, 'Far run', { back: null })).told, false)

const calm = [job('Mining', 12, 15500, 48000), job('Trading', 5, 118000, 130000), job('Escort', 9, 9000, 22000)]
assert.deepEqual(week(calm).first, { look: 'job', name: 'Escort', loss: 0, minor: false })
assert.deepEqual(week(calm, purse(100000, 157499)).first, { look: 'job', name: 'Escort', loss: 0, minor: true })
assert.equal(week(calm, purse(100000, 155500)).first.look, 'job')
assert.equal(week(calm, purse(100000, 147500)).first.look, 'gap')

const loose = week([...calm, job('Fuel cells', null, 200, 90000), job('Tax', null, 4000, 0)])
assert.deepEqual(results(loose).map(([name]) => name), ['Mining', 'Trading', 'Escort', 'Fuel cells', 'Tax'])
assert.ok(loose.bars['Fuel cells'].each < loose.bars.Mining.each)
assert.ok(Math.abs(loose.bars['Fuel cells'].each * loose.bars['Fuel cells'].units - 8980000) < 1)

assert.deepEqual(kinds(week([...calm, job('Loan from Asa', null, 0, 20000)])), [['loan', 'Loan from Asa']])
assert.deepEqual(kinds(week([...calm, job('Hull plates', 4, 22000, 0)])), [['goods', 'Hull plates']])
assert.deepEqual(kinds(week([...calm, job('Hull plates', 4, 22000, 0, 0, 22000)])), [])
assert.deepEqual([kinds(week([...calm, job('Tax', null, 4000, 0)])), week([...calm, job('Tax', null, 4000, 0)]).first.name], [[], 'Escort'])
assert.deepEqual(kinds(week(swapped(example, 'Far run', { lost: 0 }), purse(60000, 79480, { bought: 12450 }))), [['unsold', 'Ice'], ['replaced', 'w']])

const slip = (jobs, more = {}) => {
  const true_ = purse(200000, 200000 + 20350 + 12450 + (more.shift ?? 0), more.wallet)
  return week(jobs, true_).suspects.map(({ job, key, why, value }) => [job, key, why, value / 100])
}
assert.deepEqual(slip(swapped(example, 'Ice', { out: 890000 })), [['Ice', 'out', 'swap', 9800]])
assert.deepEqual(slip(swapped(example, 'Ore', { back: 312500 })), [['Ore', 'back', 'zero', 31250]])
assert.deepEqual(slip(swapped(example, 'Plates', { out: 0, back: 4130000 + 2290000 })), [])
assert.deepEqual(slip(example, { shift: -12450 }), [['Far run', 'lost', 'replaced', 12450]])
assert.deepEqual(slip([...example, job('Taxi', 1, 0, 3170)]), [['Taxi', 'back', 'twice', 0]])
assert.deepEqual(slip(example), [])
assert.deepEqual(slip(example, { shift: -1234 }), [])

const move = ledger.trade(week(calm), 'Escort', 'Mining', 3)
assert.deepEqual([move.ships, Math.round(move.each), Math.round(move.gain)], [3, 270833, 379167])
assert.equal(ledger.trade(week(calm), 'Trading', 'Mining', 40).ships, 5)

const later = week(swapped(calm, 'Mining', { ships: 15, back: 5900000 }), {}, { week: week(calm), promise: { from: 'Escort', to: 'Mining', ships: 3, each: 270833 } })
assert.deepEqual([later.change, Math.round(later.last.promise.came), Math.round(later.last.promise.old)], [1100000, 290000, 144444])

const wild = week([job('Ore', 2, 0, 200)], undefined, week([job('Ore', 2, 0, 90000)]))
assert.deepEqual([wild.last.eachs.Ore, Math.round(wild.up), wild.down], [4500000, 14000, 0])
assert.equal(week(calm, {}, { ...week(calm), promise: null }).change, 0)

const guarded = week([job('Ore', 12, 18400, 31250), job('Mining', 6, 9000, 21000), job('Escort', 3, 3650, 0)])
assert.deepEqual([guarded.first.name, guarded.bars.Escort.guard, guarded.doubts, guarded.earned], ['Ore', true, [], 2120000])
assert.equal(Object.keys(guarded.bars).at(-1), 'Escort')
assert.equal(week(calm).bars.Escort.guard, false)
const freed = ledger.reckon({ jobs: [job('Ore', 12, 18400, 31250), job('Shield wing', 3, 3650, 0), job('Escort', 2, 500, 0)], guards: { 'Shield wing': true, Escort: false } })
assert.deepEqual([freed.bars['Shield wing'].guard, freed.bars.Escort.guard, freed.first.name, kinds(freed)], [true, false, 'Escort', [['goods', 'Escort']]])
for (const name of ['Guard', 'Station defence', 'Defense', 'Patrol', 'Scouts', 'Escorts']) assert.equal(week([job(name, 3, 3650, 0)]).bars[name].guard, true, name)
for (const name of ['Watchmaking', 'Salvage', 'Guardian ore']) assert.equal(week([job(name, 3, 3650, 100)]).bars[name].guard, false, name)

const wreck = week(swapped(calm, 'Mining', { lost: 100 }))
assert.deepEqual([wreck.numbered, wreck.unsure, wreck.first], [[{ job: 'Mining', ships: 1 }], ['Mining'], null])
assert.deepEqual(week(swapped(calm, 'Mining', { lost: 450000 })).numbered, [])

const first = [job('Gas', 10, 20000, 18000), job('Bounty', 6, 16000, 58000), job('Copper', 9, 45000, 65000)]
const plan = { from: 'Gas', to: 'Bounty', ...ledger.trade(week(first), 'Gas', 'Bounty', 2) }
const next = (gas, bounty, copper = first[2]) => {
  const { promise } = week([job('Gas', ...gas), job('Bounty', ...bounty), copper], {}, { week: week(first), promise: plan }).last
  return [promise.moved, promise.change / 100, Math.round(promise.due) / 100, promise.lost.map(one => one.name), promise.tide]
}
assert.deepEqual(next([10, 20000, 18000], [6, 16000, 58000]), [0, 0, 0, [], ''])
assert.deepEqual(next([10, 20000, 18000], [8, 16000, 72000]), [0, 14000, 0, [], ''])
assert.deepEqual(next([8, 20000, 18400], [8, 16000, 72000, 60000]), [2, 14400, 14400, ['Bounty'], ''])
assert.deepEqual(next([8, 20000, 18400], [8, 16000, 46000]), [2, -11600, 14400, [], ''])
assert.deepEqual(next([8, 20000, 18400], [8, 16000, 58000]), [2, 400, 14400, [], ''])
assert.deepEqual(next([9, 20000, 18200], [7, 16000, 65000]), [1, 7200, 7200, [], ''])
assert.equal(next([8, 20000, 15000], [8, 16000, 40000], job('Copper', 9, 45000, 55000)).at(-1), 'down')
assert.equal(next([8, 20000, 28000], [8, 16000, 90000], job('Copper', 9, 45000, 85000)).at(-1), 'up')
const gone = week([job('Bounty', 16, 40000, 150000), first[2]], {}, { week: week(first), promise: { ...plan, ships: 10 } }).last.promise
assert.deepEqual([gone.moved, gone.stay, gone.change], [10, 0, 7000000])

let seed = 7
const roll = most => (seed = seed * 48271 % 2147483647) % most
for (const _ of range(400)) {
  const jobs = range(1 + roll(9)).map(i => ({ name: `Job ${i}`, ships: roll(6) ? 1 + roll(40) : null, out: roll(9e6), back: roll(9e6), lost: roll(3) ? 0 : roll(4e6), kept: roll(4) ? null : roll(5e6) - 2e6 }))
  const wallet = { before: roll(9e7), after: roll(9e7), bought: roll(4e6), otherIn: roll(4e6), otherOut: roll(4e6) }
  const found = ledger.reckon({ jobs, wallet }), bars = Object.values(found.bars), links = Object.fromEntries(found.chain.map(({ id, value }) => [id, value]))
  assert.equal(found.earned + found.gap, found.says)
  assert.equal(found.gap, wallet.after - wallet.before - wallet.otherIn + wallet.otherOut + wallet.bought - sum(jobs, job => job.back - job.out))
  assert.equal(sum(['wallet', 'bought', 'lost', 'other', 'kept'], id => links[id] ?? 0), links.week)
  assert.equal(links.jobs + links.gap, links.week)
  assert.ok(found.chain.every(({ id, value }) => value || ['wallet', 'week', 'jobs', 'gap'].includes(id)))
  assert.ok(bars.every((bar, i) => Math.abs(bar.start - sum(bars.slice(0, i), one => one.units)) < 1e-6 && Math.abs(bar.each * bar.units - bar.value) < 1e-3))
  const flown = bars.filter(bar => bar.ships), bare = bars.filter(bar => !bar.ships)
  assert.ok(flown.every((bar, i) => !i || bar.each <= flown[i - 1].each))
  if (flown.length) assert.ok(bare.every(bar => bars.indexOf(bar) > 0 || flown.every(one => one.value < 0)))
  if (found.first && !found.first.loss && flown.length) assert.ok(flown.every(bar => bar.each >= found.bars[found.first.name].each))
  for (const { job, key, value, was } of found.suspects) {
    if (key === 'lost') continue
    const fixed = job === 'w' ? ledger.reckon({ jobs, wallet: { ...wallet, [key]: value } }) : ledger.reckon({ jobs: jobs.map(one => one.name === job ? value < 0 ? { ...one, [key]: 0, [key === 'out' ? 'back' : 'out']: one[key === 'out' ? 'back' : 'out'] + was } : { ...one, [key]: value } : one), wallet })
    assert.equal(fixed.gap, 0)
  }
  const whole = jobs.map(job => ({ ...job, kept: jobs.some(one => one.kept !== null) ? job.kept ?? 0 : null }))
  const again = reader.read(ledger.write({ jobs: whole, wallet }))
  assert.deepEqual([again.problems, again.jobs, again.wallet], [[], whole, wallet])
}
console.log('Own books add up')
