import assert from 'node:assert/strict'
import '../kit.js'
import '../ledger.js'
import '../reader.js'
import '../sheet.js'

const { ledger, reader, sheet, range, sum } = globalThis.G
const { join, next, answered, unheard, linesIn, tale } = sheet
const read = (...lines) => reader.read(lines.join('\n')).jobs
const rows = (...lines) => join([], read(...lines))
const plain = list => list.map(({ job, ships, out, back, lost, kept }) => [job, ships, out, back, lost, kept].map(text => text ?? '').join(' | ').replace(/( \| )+$/, ''))
const week = (list, last = null) => {
  const { jobs } = reader.gather(list.map(row => Object.fromEntries(['job', 'ships', ...ledger.amounts].map(key => [key, reader.cell(key, row[key]).value]))))
  return { jobs, wallet: {}, week: ledger.reckon({ jobs, last }) }
}

const asa = rows('Asa, Ore, 1200, 4650, 0, 300')
assert.deepEqual(plain(asa), ['Ore | 1 | 1,200 | 4,650 | 0 | 300'])
assert.deepEqual(plain(join(asa, read('asa, ore, 800, 2000, 0, 0'))), ['Ore | 1 | 2,000 | 6,650 | 0 | 300'])
assert.deepEqual(plain(join(asa, read('Eli, Ore, 800, 2000, 0, 0'))), ['Ore | 2 | 2,000 | 6,650 | 0 | 300'])
assert.deepEqual(plain(join(asa, read('Asa, Ice, 900, 1000, 0, 0'))), ['Ore | 0.5 | 1,200 | 4,650 | 0 | 300', 'Ice | 0.5 | 900 | 1,000 | 0 | 0'])
assert.deepEqual(plain(join(asa, read('Asa, Ore, 1300, 4650, 0, 0'), { instead: true })), ['Ore | 1 | 1,300 | 4,650 | 0 | 0'])

const two = join(asa, read('Eli, Ore, 800, 2000, 450, 0'))
assert.deepEqual(plain(join(two, read('Eli, Ore, 900, 2500, 0, 100'), { instead: true })), ['Ore | 2 | 2,100 | 7,150 | 0 | 400'])
assert.deepEqual(plain(join(two, read('Uma, Ore, 100, 200, 0, 0'), { instead: true })), ['Ore | 3 | 2,100 | 6,850 | 450 | 300'])
assert.deepEqual(answered(two, read('ELI, Ore, 900, 2500, 0, 100\nUma, Ore, 1, 2, 0, 0')), [{ who: 'Eli', job: 'Ore' }])
assert.deepEqual(answered(two, read('Eli, Ice, 900, 2500, 0, 100')), [])

const pair = rows('Pilot\tJob\tSpent\tEarned', 'Asa & Eli\tOre\t2,000\t9,000')
assert.deepEqual(plain(pair), ['Ore | 2 | 2,000 | 9,000'])
assert.deepEqual(plain(join(pair, read('Pilot\tJob\tSpent\tEarned', 'Eli and Asa\tOre\t2,100\t9,000'), { instead: true })), ['Ore | 2 | 2,100 | 9,000'])
assert.deepEqual(answered(pair, read('Pilot\tJob\tSpent\tEarned', 'Asa\tOre\t2,100\t9,000')), [])
assert.deepEqual(plain(join(pair, read('Pilot\tJob\tSpent\tEarned', 'Asa\tOre\t100\t500'), { instead: true })), ['Ore | 2 | 2,100 | 9,500'])

const typed = [{ job: 'Ore', ships: '12', out: '15,500', back: '48,000', lost: '0' }]
assert.deepEqual(plain(join(typed, read('Asa, Ore, 1200, 4650, 0, 0'))), ['Ore | 13 | 16,700 | 52,650 | 0 | 0'])
assert.deepEqual(plain(join(join(typed, read('Asa, Ore, 1200, 4650, 0, 0')), read('Asa, Ore, 100, 100, 0, 0'))), ['Ore | 13 | 16,800 | 52,750 | 0 | 0'])
assert.deepEqual(plain(join([{ ...two[0], ships: '12' }], read('Uma, Ore, 100, 200, 0, 0'))), ['Ore | 13 | 2,100 | 6,850 | 450 | 300'])
assert.deepEqual(plain(join([{ ...two[0], ships: '1' }], read('Uma, Ore, 100, 200, 0, 0'))), ['Ore | 2 | 2,100 | 6,850 | 450 | 300'])
assert.deepEqual(plain(join([{ ...typed[0], ships: '' }], read('Asa, Ore, 1200, 4650, 0, 0'))), ['Ore |  | 16,700 | 52,650 | 0 | 0'])
assert.deepEqual(plain(join([{ job: 'Ore', ships: '12' }], read('Asa, Ore, 1200, 4650, 0, 0\nEli, Ore, 800, 2000, 0, 0'))), ['Ore | 2 | 2,000 | 6,650 | 0 | 0'])
assert.deepEqual(plain(join([{ job: 'Ore', ships: '12' }], read('Job\tSpent\tEarned', 'Ore\t1,200\t4,650'))), ['Ore | 12 | 1,200 | 4,650'])
assert.deepEqual(plain(join(typed, read('Job\tShips\tSpent\tEarned\tLost', 'Ore\t2\t1,200\t4,650\t0', 'Ice\t?\t100\t200\t0'))), ['Ore | 14 | 16,700 | 52,650 | 0', 'Ice |  | 100 | 200 | 0'])
assert.deepEqual(plain(join([{ ...typed[0], out: 'lots' }], read('Asa, Ore, 1200, 4650, 0, 0'))), ['Ore | 12 | lots | 48,000 | 0', 'Ore | 1 | 1,200 | 4,650 | 0 | 0'])
assert.deepEqual(plain(join([{ job: 'Ore', ships: '1', out: '100', back: '200' }], read('Asa, Ore, 100, 100, 0, 0'))), ['Ore | 2 | 200 | 300 |  | 0'])

const chat = 'Hi all\nJob notes for week 51\nAsa, Ore, 1200, 4650, 0, 300\n  eli,  Ore, 800, 2000, 0, 0'
const heard = linesIn('For example: Asa, Ore, 1200, 4650\nASA, Ore, 1200, 4650, 0, 300\nthank you')
assert.deepEqual(heard, ['asa, ore, 1200, 4650, 0, 300'])
assert.equal(unheard(chat, heard), 'Hi all\nJob notes for week 51\n  eli,  Ore, 800, 2000, 0, 0')
const top = 'Job (week 51)\tShips\tOut\tIn'
assert.equal(unheard(`${top}\nOre\t1\t2\t3`, [top.toLowerCase().replace(/\t/g, ' '), 'ore 1 2 3'], reader.read(`${top}\nOre\t1\t2\t3`).top), top)

const books = [{ job: 'Gas', ships: '10', out: '20,000', back: '18,000', lost: '0' }, { job: 'Bounty', ships: '6', out: '16,000', back: '58,000', lost: '0' }]
const promise = { from: 'Gas', to: 'Bounty', ships: 2, each: 700000 }
const first = next({ rows: books, wallet: {}, promise }, { ...week(books), wallet: { after: 500000 } })
assert.deepEqual([plain(first.rows), first.wallet, first.last.promise], [['Gas | 8', 'Bounty | 8'], { before: '5,000' }, promise])
const turned = (changes, sheet = first) => {
  const list = sheet.rows.map((row, i) => ({ ...books[i], ...row, ...changes[i] }))
  return next({ ...sheet, rows: list }, week(list, { week: week(books).week, promise: sheet.last.promise }))
}
const idle = turned([{ ships: '10' }, { ships: '6' }])
assert.deepEqual([plain(idle.rows), idle.last.promise], [['Gas | 10', 'Bounty | 6'], promise])
assert.equal(turned([]).last.promise, null)
assert.equal(turned([{ ships: '9' }, { ships: '7' }]).last.promise, null)
assert.deepEqual(turned([{ ships: '1' }, { ships: '6' }]).last.promise, { ...promise, ships: 1 })
assert.equal(turned([{ ships: '0' }, { ships: '6' }]).last.promise, null)
assert.equal(turned([{ ships: '' }, { ships: '6' }]).last.promise, null)
const newer = { from: 'Bounty', to: 'Gas', ships: 1, each: 100 }, both = next({ ...first, rows: books, promise: newer }, week(books, { week: week(books).week, promise }))
assert.deepEqual([both.last.promise, plain(both.rows)], [newer, ['Gas | 11', 'Bounty | 5']])
const stocked = next({ rows: [{ ...books[0], ships: '0', kept: '900' }], wallet: {} }, week([{ ...books[0], ships: '0', kept: '900' }]))
assert.deepEqual([plain(stocked.rows), stocked.wide, stocked.last.shelf], [['Gas | 0'], true, { Gas: 90000 }])

const later = next({ rows: two, wallet: {} }, week(two))
assert.deepEqual(later.last.crew, ['Asa', 'Eli'])
assert.deepEqual(plain(join(later.rows, read('Asa, Ore, 1, 2, 0, 0'))), ['Ore | 1 | 1 | 2 | 0 | 0'])

const told = (rows, text, how = 'add', last) => {
  const found = reader.read(text), after = { rows: how === 'add' || how === 'correct' ? join(rows, found.jobs, { instead: how === 'correct' }) : join([], found.jobs), last }
  return tale(found, how, { rows, wallet: { before: '100' } }, after, how === 'add' && rows.length ? 1 : 0)
}
assert.equal(told([], 'Asa, Ore, 1200, 4650, 0, 300', 'new'), '1\u00a0line read, 1\u00a0job found.')
assert.equal(told(two, 'Uma, Ore, 1, 2, 0, 0'), 'Added 1\u00a0line, 1 was there before. Ore was there already, so the numbers were added up.')
assert.equal(told(two, 'Eli, Ore, 1, 2, 0, 0'), 'Added 1\u00a0line, 1 was there before. Eli had answered for Ore before. Both answers count now, the ship once.')
assert.equal(told(two, 'Eli, Ore, 1, 2, 0, 0', 'correct'), 'Added 1\u00a0line. Eli\u2019s new answer replaced the old one.')
assert.equal(told(two, 'Eli, Ice, 1, 2, 0, 0'), 'Added 1\u00a0line, 1 was there before. Ice is new. Eli flew two jobs and counts as part of a ship on each.')
assert.equal(told([{ job: 'Ore', ships: '2' }], 'Eli, Ore, 1, 2, 0, 0', 'add', { crew: ['Asa', 'Eli', 'Uma'] }), 'Added 1\u00a0line, 1 was there before. No answer yet from Asa and Uma.')
assert.equal(told([{ job: 'Ore', ships: '2' }], 'Eli, Ore, 1, 2, 0, 0', 'add', { crew: ['Asa', 'Eli', 'Uma', 'Boro', 'Vex'] }), 'Added 1\u00a0line, 1 was there before. No answer yet from Asa, Uma and 2 more.')
assert.equal(told(two, 'Job\tSpent\tEarned\nIce\t1\t2\nGas\t3\t4\nWallet before\t200', 'replace'), 'Replaced your table. 2\u00a0lines read, 2\u00a0jobs found.')
assert.match(told(two, 'Job\tSpent\tEarned\nIce\t1\t2\nGas\t3\t4\nWallet before\t200'), /Ice and Gas are new\. Opening balance stays as you wrote it\.$/)
assert.equal(tale(reader.read('Wallet before\t100\nWallet after\t200'), 'add', { rows: two, wallet: {} }, { rows: two }), 'Opening balance and Closing balance filled in.')

let seed = 5
const roll = most => (seed = seed * 48271 % 2147483647) % most
for (const turn of range(400)) {
  const said = range(1 + roll(14)).map(() => ({ who: ['Asa', 'Eli', 'Uma', 'Boro', 'Vex'][roll(5)], job: ['Ore', 'Ice', 'Gas'][roll(3)], out: roll(5000), back: roll(9000), lost: roll(4) ? 0 : 100 + roll(9000), kept: roll(3) ? 0 : roll(900) }))
  const line = ({ who, job, out, back, lost, kept }) => `${who}, ${job}, ${out}, ${back}, ${lost}, ${kept}`, once = join([], read(...said.map(line)))
  let parts = []
  for (let from = 0; from < said.length;) {
    const size = 1 + roll(4)
    parts = join(parts, read(...said.slice(from, from + size).map(line)))
    from += size
  }
  const sorted = list => plain(list).toSorted()
  assert.deepEqual(sorted(parts), sorted(once), `${turn}\n${said.map(line).join('\n')}`)
  assert.ok(Math.abs(sum(parts, row => reader.cell('ships', row.ships).value) - new Set(said.map(one => one.who)).size) <= 0.051 * parts.length)
  const { who, job } = said[0], fixed = { who, job, out: 111, back: 222, lost: 0, kept: 0 }, after = join(parts, read(line(fixed)), { instead: true })
  assert.deepEqual(sorted(after), sorted(join([], read(...said.filter(one => one.who !== who || one.job !== job).map(line), line(fixed)))))
}
console.log('Answers join and weeks follow')
