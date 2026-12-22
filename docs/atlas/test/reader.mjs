import assert from 'node:assert/strict'
import '../kit.js'
import '../ledger.js'
import '../reader.js'

const { ledger, reader, range, sum } = globalThis.G
const { read, money, count, cell } = reader
const sheet = (...lines) => lines.map(line => line.join('\t')).join('\n')
const jobs = found => found.jobs.map(({ name, ships, out, back, lost, kept }) => [name, ships, out, back, lost, kept].map(value => typeof value === 'number' ? value / 100 : value)).map(([name, ships, ...rest]) => [name, ships === null ? null : Math.round(ships * 10000) / 100, ...rest])
const roles = found => found.columns.map(({ role }) => role)
const calm = found => assert.deepEqual([found.problems, found.asks], [[], false])

const numbers = {
  '1,200': 1200, '1.200': 1200, "1'200": 1200, '1 200': 1200, '1200.50': 1200.5, '1.200,50': 1200.5, '1,200.5': 1200.5, '12.0': 12, '1.2k': 1200, '12k': 12000, '1.5m': 1.5e6, '3.4M': 3.4e6, '2 mil': 2e6,
  '(75)': -75, '(5,000)': -5000, '\u221275 cr': -75, '-1.200': -1200, '+300': 300, '15,500 credits': 15500, '~12k': 12000, '-': 0, '\u2013': 0, '\u2014': 0, none: 0, nil: 0, no: 0, 0: 0,
  '0.125': null, '1,2,3': null, abc: null, '12k5': null, '': null,
}
for (const [text, value] of Object.entries(numbers)) assert.equal(money(text), value === null ? null : Math.round(value * 100), text)
assert.deepEqual(['12', '12.0', '6,0', '2.5', '1,200', '1.200', '12 ships', '-', 'none', 'a few', '0.125'].map(count), [12, 12, 6, 2.5, 1200, 1200, 12, 0, 0, null, null])
assert.deepEqual([cell('lost', '-'), cell('out', '-1,200'), cell('ships', '2.5'), cell('back', ''), cell('out', '?'), cell('job', ' Ore ')], [{ value: 0 }, { value: 120000 }, { value: 2.5 }, { value: null }, { value: null }, { value: 'Ore' }])
assert.equal(cell('out', 'lots').wrong, '\u201clots\u201d is not a number')
assert.equal(cell('back', '-5').wrong, 'Money that left belongs under Went out')

const other = read(sheet(['Activity', 'Pilots', 'Income', 'Costs', 'Profit'], ['Mining', '12', '48,000', '15,500', '32,500'], ['Trading', '5', '130k', '118k', '12k'], ['Escort', '9', '22,000', '9,000', '13,000'], ['Salvage', '3', '4,100', '6,800', '-2,700']))
calm(other)
assert.deepEqual(roles(other), ['job', 'ships', 'back', 'out', ''])
assert.deepEqual(jobs(other), [['Mining', 12, 15500, 48000, null, null], ['Trading', 5, 118000, 130000, null, null], ['Escort', 9, 9000, 22000, null, null], ['Salvage', 3, 6800, 4100, null, null]])
assert.equal(sum(other.jobs, job => job.back - job.out), 5480000)
assert.deepEqual(other.columns[2], { name: 'Income', sample: '48,000', role: 'back' })

const several = read(sheet(['Mission', 'Members', 'Revenue', 'Fuel', 'Repairs', 'Notes'], ['Mining', '12', '48,000', '9,500', '6,000', 'ok'], ['Taxi', '2', '500', '300', '200', '']))
calm(several)
assert.deepEqual(jobs(several), [['Mining', 12, 15500, 48000, null, null], ['Taxi', 2, 500, 500, null, null]])
const twice = read(sheet(['Job', 'Fuel', 'Repairs', 'Total costs', 'Income'], ['Mining', '9,500', '6,000', '15,500', '48,000'], ['Taxi', '300', '200', '500', '500']))
assert.deepEqual([roles(twice), jobs(twice)[0]], [['job', 'out', 'out', '', 'back'], ['Mining', null, 15500, 48000, null, null]])
assert.match(twice.notes[0], /Total costs/)

const diary = read(sheet(['Date', 'What', 'Amount', 'Balance'], ['12/14', 'Ore sold', '4,650', '54,650'], ['12/14', 'Fuel', '-1,200', '53,450'], ['12/16', 'Ore sold', '3,000', '56,450']))
calm(diary)
assert.deepEqual(jobs(diary), [['Ore sold', null, 0, 7650, null, null], ['Fuel', null, 1200, 0, null, null]])
assert.deepEqual([diary.wallet, diary.notes], [{ before: 5000000, after: 5645000 }, ['The wallet before and after comes from \u201cBalance\u201d.']])
const log = read(sheet(['Date', 'What', 'Amount', 'Balance'], ['12/14', 'Fuel', '-4,200', '95,800'], ['12/14', 'Ore sale', '18,000', '113,800'], ['12/15', 'New ship', '-25,000', '88,800'], ['12/16', 'Loan', '12,500', '101,300'], ['12/17', 'Insurance payout', '9,000', '110,300']))
assert.deepEqual([log.jobs.map(job => job.name), log.wallet], [['Fuel', 'Ore sale', 'Insurance payout'], { before: 10000000, after: 11030000, bought: 2500000, otherIn: 1250000 }])
const newest = read(sheet(['Date', 'What', 'Amount', 'Balance'], ['12/16', 'Ore sold', '3,000', '56,150'], ['12/15', 'Fuel', '-1,200', '53,450'], ['12/14', 'Ore sold', '4,650', '54,650'], ['12/14', 'Ice sold', '1,000', '50,000']))
assert.deepEqual([newest.wallet, newest.notes], [{ before: 4900000, after: 5615000 }, ['Between line 2 and line 3 \u201cBalance\u201d moves by \u2212300 that no line explains.']])
const signed = read(sheet(['Date', 'Job', 'Amount'], ['12/14', 'Mining', '-4,200'], ['12/14', 'Mining', '18,000'], ['12/15', 'Far run', '-25,000'], ['12/16', 'Far run', '12,500']))
assert.deepEqual(jobs(signed), [['Mining', null, 4200, 18000, null, null], ['Far run', null, 25000, 12500, null, null]])
const journal = read('Day;Job;What;Amount;Ships lost\nMon;Ore;Fuel;-1.200;\nMon;Ore;Ore sold;4.650;\nWed;Far run;Ship lost;;12.450\nThu;;Docking;-150;')
assert.deepEqual(jobs(journal), [['Ore', null, 1200, 4650, 0, null], ['Far run', null, 0, 0, 12450, null], ['No job named', null, 150, 0, 0, null]])

const head = ['Job', 'Ships', 'Went out', 'Came back', 'Ships lost']
const base = [head, ['Mining', '12', '15,500', '48,000', '0'], ['Trading', '5', '118,000', '130,000', '0']]
for (const label of ['Total', 'Totals', 'Grand total', 'Subtotal', 'SUM', 'All jobs', '', 'Everything']) {
  const found = read(sheet(...base, [label, '17', '133,500', '178,000', '0']))
  calm(found)
  assert.deepEqual([found.jobs.length, found.left.map(({ line, why }) => [line, why])], [2, [[4, 'adds up the lines above']]], label)
}
const headless = read(sheet(...base.slice(1), ['Total', '17', '133,500', '178,000', '0']))
calm(headless)
assert.deepEqual(jobs(headless), [['Mining', 12, 15500, 48000, 0, null], ['Trading', 5, 118000, 130000, 0, null]])
assert.equal(read(sheet(...base, ['Total', '17', '133,000', '178,000', '0'])).left[0].why, 'is a total of 133,000, but the lines above add up to 133,500')
const parted = read(sheet(...base, ['Subtotal', '17', '133,500', '178,000', '0'], ['Ice', '4', '3,000', '2,500', '0'], ['Taxi', '2', '500', '500', '0'], ['Subtotal', '6', '3,500', '3,000', '0'], ['Grand total', '23', '137,000', '181,000', '0']))
assert.deepEqual([parted.jobs.map(job => job.name), parted.left.map(({ why }) => why)], [['Mining', 'Trading', 'Ice', 'Taxi'], Array(3).fill('adds up the lines above')])
const patrol = read(sheet(...base, ['Week patrol', '3', '26,150', '0', '0'], ['Unexplained', '', '', '-870', '']))
assert.deepEqual([patrol.jobs.map(job => job.name), patrol.left.length], [['Mining', 'Trading', 'Week patrol'], 1])

const crew = read(sheet(['Pilot', 'Job', 'Spent', 'Earned'], ['Asa', 'Ore', '1,200', '4,650'], ['Eli', 'Ore', '1,000', '3,000'], ['Asa', 'Ice', '900', '0'], ['Uma', 'Ice', '400', '1,100']))
calm(crew)
assert.deepEqual(jobs(crew), [['Ore', 1.5, 2200, 7650, null, null], ['Ice', 1.5, 1300, 1100, null, null]])
assert.match(crew.notes.join(' '), /Asa flew two jobs/)
const loners = read(sheet(['Pilot', 'Spent', 'Earned'], ['Asa', '1,200', '4,650'], ['Eli', '1,000', '3,000']))
assert.deepEqual([loners.asks, loners.jobs.map(job => job.name)], [false, ['Asa', 'Eli']])

const dated = read(sheet(['Date', 'Job', 'Ships', 'Went out', 'Came back', 'Ships lost'], ['12/14', 'Mining', '12', '15,500', '48,000', '0'], ['12/16', 'Mining', '10', '12,000', '39,000', '-'], ['12/16', 'Trading', '5', '118k', '130k', '-']))
calm(dated)
assert.deepEqual(jobs(dated), [['Mining', 12, 27500, 87000, 0, null], ['Trading', 5, 118000, 130000, 0, null]])
const wings = read(sheet(head, ['Mining', '6', '7,000', '20,000', '0'], ['Mining', '6', '8,500', '28,000', '']))
assert.deepEqual(jobs(wings), [['Mining', 12, 15500, 48000, 0, null]])
assert.match(wings.notes[0], /added up: 12/)
const trips = read(sheet(['Date', 'Pilot', 'Trip', 'Cost', 'Income'], ['2026-12-14', 'Asa', 'Ore belt', '400', '1,900'], ['2026-12-15', 'Eli', 'Ore belt', '380', '1,700'], ['2026-12-15', 'Asa', 'Ice field', '300', '250']))
calm(trips)
assert.deepEqual(jobs(trips), [['Ore belt', 1.5, 780, 3600, null, null], ['Ice field', 0.5, 300, 250, null, null]])

const chat = 'Job       Ships  Went out  Came back  Ships lost\nMining    12     15,500    48,000     0\nFar run   8      14,700    19,900     12,450'
calm(read(chat))
assert.deepEqual(jobs(read(chat)), [['Mining', 12, 15500, 48000, 0, null], ['Far run', 8, 14700, 19900, 12450, null]])
const answers = ['Asa, Ore, 1200, 4650, 0', 'Ivo, Far run, 6,300, 7,900, 12,450', 'Uma, Ice, 900, 0, -']
const told = [['Ore', 1, 1200, 4650, 0, null], ['Far run', 1, 6300, 7900, 12450, null], ['Ice', 1, 900, 0, 0, null]]
for (const text of [answers.join('\n'), `Kess \u2014 Today at 19:04\n${answers[0]}\nIvo \u2014 Today at 19:06\n${answers[1]}\nUma \u2014 Today at 19:31\n${answers[2]}`, `Pilot, Job, Went out, Came back, Ships lost\n${answers.join('\nthanks\n')}`]) {
  calm(read(text))
  assert.deepEqual(jobs(read(text)), told)
}
const message = read(`${reader.pilots}\nAsa, Ore, 1200, 4650, 0, 0\nKess \u2014 Today at 19:04\nIvo, Far run, 6,300, 7,900, 12,450, 1,100\nUma, Ice, 900, 0, 0, 650`)
calm(message)
assert.deepEqual(jobs(message), [['Ore', 1, 1200, 4650, 0, 0], ['Far run', 1, 6300, 7900, 12450, 1100], ['Ice', 1, 900, 0, 0, 650]])
assert.equal(read(reader.pilots).lines, 0)

assert.deepEqual(jobs(read('Asa: Ore, 1200, 4650, 0\nIvo: Far run, 6,300, 7,900, 12,450\nUma: Ice, 900, 0, 0')), told)
assert.deepEqual(jobs(read('| Job | Ships | Spent | Earned |\n|---|---:|---:|---:|\n| **Ore** | 12 | 18,400 | 31,250 |')), [['Ore', 12, 18400, 31250, null, null]])
const closed = read(sheet(['Day', 'Job', 'What', 'Amount', 'Ships lost'], ['Mon', 'Ore', 'Fuel', '-1,200', ''], ['Tue', 'Ore', 'Ore sold', '4,650'], ['Thu', 'Docking', '-150']))
assert.deepEqual([jobs(closed), closed.problems.map(({ line }) => line), closed.notes.length], [[['Ore', null, 1200, 4650, null, null]], [4], 1])

const titled = read('Week 51 - faction books\n\nWallet before\t60,000\nJob\tShips\tWent out\tCame back\tShips lost\nMining\t12\t15,500 cr\t48,000 cr\t0\nTrading\t5\t118,000 cr\t130,000 cr\tnone\nSUM\t17\t133,500 cr\t178,000 cr\t0\nClosing balance\t(5,000)\nShips bought: 12,450')
calm(titled)
assert.deepEqual([titled.jobs.length, titled.wallet], [2, { before: 6000000, after: -500000, bought: 1245000 }])
assert.deepEqual([read('Job,Went out,Came back\nOre,900,1200\nWallet before,60,000\nWallet after 60,300').wallet, read(sheet(['Mission', 'Costs', 'Income'], ['101', '900', '1,200'], ['102', '300', '0'])).jobs.map(job => job.name)], [{ before: 6000000, after: 6030000 }, ['101', '102']])
const fleet = read(sheet(['Job', 'Ships', 'Went out', 'Came back', 'Ships lost'], ['Ore', '12', '18,400', '31,250', '0'], ['New ships', '3', '36,000', '0', '0']))
assert.deepEqual([fleet.jobs.length, fleet.wallet], [1, { bought: 3600000 }])
const refunds = read(sheet(['Job', 'Went out', 'Came back'], ['Ore', '-1,200', '4,650'], ['Ore', '300', '0'], ['Ice', '-900', '0']))
assert.deepEqual(jobs(refunds), [['Ore', null, 900, 4650, null, null], ['Ice', null, 900, 0, null, null]])
const team = read(sheet(['Job', 'Crew', 'Costs', 'Income', 'Karma'], ['Ore', 'Asa, Eli & Uma', '900', '4,650', '7'], ['Ice', 'Ivo', '300', '100', '2'], ['Job', 'Crew', 'Costs', 'Income', 'Karma']))
assert.deepEqual([jobs(team), team.notes], [[['Ore', 3, 900, 4650, null, null], ['Ice', 1, 300, 100, null, null]], ['Left out, because nobody told what it is: \u201cKarma\u201d.']])
const slipped = read(sheet(['Date', 'Job', 'Amount'], ['12/14', 'Ore', '900'], ['12/15', 'Ice', 'lots'], ['12/16', 'Ice', '-200'], ['Total', '', '700']))
assert.deepEqual([slipped.jobs.map(({ out, back }) => [out, back]), slipped.problems.length, slipped.left.length], [[[0, 90000], [null, null]], 1, 1])
const wrecks = read(sheet(head, ['Ore', '4', '9,000', '14,000', '1'], ['Ice', '5', '9,800', '6,150', '0']))
assert.deepEqual([wrecks.jobs.map(job => job.lost), /count ships/.test(wrecks.notes[0])], [[null, 0], true])

const strange = read(sheet(['Job', 'Foo', 'Bar'], ['Ore', '1,200', '4,650'], ['Ice', '900', '0']))
assert.deepEqual([strange.asks, roles(strange), strange.jobs.map(job => job.name)], [true, ['job', '', ''], ['Ore', 'Ice']])
const picked = read(sheet(['Job', 'Foo', 'Bar'], ['Ore', '1,200', '4,650'], ['Ice', '900', '0']), ['job', 'out', 'back'])
assert.deepEqual([picked.asks, jobs(picked)], [false, [['Ore', null, 1200, 4650, null, null], ['Ice', null, 900, 0, null, null]]])
const foreign = read(sheet(['Auftrag', 'Schiffe', 'Ausgaben', 'Einnahmen'], ['Erz', '4', '1.200', '4.650'], ['Eis', '5', '900', '0']))
assert.deepEqual([foreign.asks, foreign.jobs.map(job => job.name)], [true, ['Erz', 'Eis']])
assert.deepEqual([read('Fuel\t300\nRent\t20').asks, read('1,200\n4,650'), read('1\t2\n3\t4'), read('hello there'), read('')], [true, null, null, null, null])

const faulty = read(sheet(...base, ['Ice', '5', 'lots', '6,150', '0'], ['Taxi', '2', '500', '500', '0', '9', '9']))
assert.deepEqual(faulty.problems.map(({ line, name, key, text }) => [line, name, key, text]).slice(0, 2).toSorted((a, b) => a[0] - b[0]), [[4, 'Ice', 'out', 'lots'], [5, 'Taxi', '', 'Taxi\t2\t500\t500\t0\t9\t9']])
assert.deepEqual([faulty.jobs.at(-1).out, faulty.jobs.length], [null, 3])
assert.deepEqual(jobs(read('Job,Went out,Came back\n"Plates, two",1200,4650\nOre,900')), [['Plates, two', null, 1200, 4650, null, null], ['Ore', null, 900, null, null, null]])

let seed = 11
const roll = most => (seed = seed * 48271 % 2147483647) % most
const pick = list => list[roll(list.length)]
const shuffled = list => list.map(value => [roll(1e6), value]).toSorted(([a], [b]) => a - b).map(([, value]) => value)
const styles = [
  value => (value / 100).toFixed(2),
  value => ledger.write({ jobs: [{ name: 'x', out: value }] }).split('\t').at(-3),
  value => `${Math.trunc(value / 100)},${String(Math.abs(value) % 100).padStart(2, '0')}`,
  value => `${(value / 100).toFixed(2)} cr`,
]
const names = { job: ['Job', 'Activity', 'Mission', 'Route'], ships: ['Ships', 'Pilots', 'Members'], out: ['Went out', 'Costs', 'Expenses', 'Spent (cr)'], back: ['Came back', 'Income', 'Revenue', 'Earned'], lost: ['Ships lost', 'Losses', 'Hull loss'], kept: ['Goods kept', 'Stock', 'Unsold'] }
for (const turn of range(300)) {
  const mark = pick(['\t', ';', ' | ', ', ', ',']), style = mark.trim() === ',' || mark === ',' ? styles[0] : pick(styles)
  const list = range(1 + roll(9)).map(i => ({ name: `Work ${'abcdefghi'[i]}`, ships: 1 + roll(40), out: 100000 + roll(9e6), back: 100000 + roll(9e6), lost: roll(3) ? 0 : 100000 + roll(4e6), kept: roll(2) ? 0 : 100000 + roll(4e6) }))
  const order = shuffled(Object.keys(names)), wallet = { before: roll(9e7), after: roll(9e7), bought: roll(4e6) }
  const text = [
    order.map(key => pick(names[key])).join(mark),
    ...list.map(job => order.map(key => key === 'job' ? job.name : key === 'ships' ? String(job.ships) : job[key] ? style(job[key]) : pick(['0', '-', 'none'])).join(mark)),
    ...Object.entries(wallet).map(([key, value]) => `${ledger.accounts[key]}${mark}${style(value)}`),
  ].join('\n')
  const found = read(text)
  assert.deepEqual([found.asks, found.problems, found.left, found.jobs, found.wallet], [false, [], [], list, wallet], `${turn}\n${text}`)
}
console.log('Any sheet can be read')
