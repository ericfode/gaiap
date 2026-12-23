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
assert.equal(cell('back', '-5').wrong, 'Money that left belongs under Costs')

const other = read(sheet(['Activity', 'Pilots', 'Income', 'Costs', 'Profit'], ['Mining', '12', '48,000', '15,500', '32,500'], ['Trading', '5', '130k', '118k', '12k'], ['Escort', '9', '22,000', '9,000', '13,000'], ['Salvage', '3', '4,100', '6,800', '-2,700']))
calm(other)
assert.deepEqual([roles(other), other.slips], [['job', 'ships', 'back', 'out', 'check'], []])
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
assert.deepEqual([diary.wallet, diary.notes], [{ before: 5000000, after: 5645000 }, ['The opening and closing balance come from \u201cBalance\u201d.']])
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

const net = found => Object.fromEntries(found.jobs.map(job => [job.name, job.out === null || job.back === null ? null : (job.back - job.out) / 100]))
const three = [['Copper', '9', '45,000', '89,000'], ['Gas', '10', '20,000', '18,000']]
const earlier = read(sheet(['Job', 'Ships', 'Spent', 'Earned', 'Earned (last week)'], ...three.map((line, i) => [...line, ['85,000', '33,000'][i]])))
calm(earlier)
assert.deepEqual([net(earlier), roles(earlier).at(-1)], [{ Copper: 44000, Gas: -2000 }, ''])
assert.match(earlier.notes.join(' '), /Earned \(last week\)\u201d is another week or a plan/)
const planned = read(sheet(['Job', 'Ships', 'Spent (plan)', 'Spent (actual)', 'Earned'], ['Copper', '9', '40,000', '45,000', '89,000'], ['Gas', '10', '18,000', '20,000', '18,000']))
calm(planned)
assert.deepEqual([net(planned), roles(planned)], [{ Copper: 44000, Gas: -2000 }, ['job', 'ships', '', 'out', 'back']])
const thousands = read(sheet(['Job', 'Ships', 'Spent (k)', 'Earned (k)'], ['Copper', '9', '45', '89'], ['Gas', '10', '20', '18.5']))
calm(thousands)
assert.deepEqual(net(thousands), { Copper: 44000, Gas: -1500 })
assert.match(thousands.notes.join(' '), /were multiplied by 1,000/)
const titledIn = read(sheet(['All numbers in thousands'], ['Job', 'Ships', 'Spent', 'Earned'], ['Copper', '9', '45', '89'], ['Gas', '10', '20k', '18'], ['Wallet before', '200']))
assert.deepEqual([net(titledIn), titledIn.wallet.before], [{ Copper: 44000, Gas: -2000 }, 20000000])
assert.match(titledIn.notes.join(' '), /All numbers in thousands\u201d, so every amount was multiplied by 1,000/)
const pieces = read(sheet(['Job', 'Fuel', 'Fuel (units)', 'Sold', 'Sold (units)'], ['Copper', '45,000', '300', '89,000', '1,200'], ['Gas', '20,000', '150', '18,000', '900']))
calm(pieces)
assert.deepEqual([net(pieces), roles(pieces)], [{ Copper: 44000, Gas: -2000 }, ['job', 'out', '', 'back', '']])
const both = read(sheet(['Job', 'Spent', 'Paid', 'Earned'], ['Copper', '45,000', '44,000', '89,000'], ['Gas', '20,000', '21,000', '18,000']))
assert.deepEqual([both.asks, net(both), both.doubts.length], [true, { Copper: 44000, Gas: -2000 }, 1])
assert.match(both.doubts[0], /\u201cSpent\u201d and \u201cPaid\u201d are costs/)
assert.equal(net(read(sheet(['Job', 'Fuel', 'Repairs', 'Ammo', 'Earned'], ['Copper', '1,000', '200', '50', '9,000']))).Copper, 7750)

const list = [['Copper', '1,200', '4,800'], ['Gas', '2,000', '1,400']]
for (const [head, out, back] of [['Type', 'spent', 'earned'], ['Type', 'Expense', 'Income'], ['Kind', 'Cost', 'Sold'], ['Direction', 'out', 'in']]) {
  const typed = read(sheet(['Job', head, 'Amount'], ...list.flatMap(([job, one, two]) => [[job, out, one], [job, back, two]])))
  calm(typed)
  assert.deepEqual([net(typed), roles(typed)], [{ Copper: 3600, Gas: -600 }, ['job', 'side', 'amount']], head)
}
const kindFirst = read(sheet(['Category', 'Job', 'Amount'], ['Fuel', 'Copper', '-1,200'], ['Fuel', 'Copper', '50'], ['Sales', 'Copper', '4,800'], ['Repairs', 'Gas', '-2,000'], ['Sales', 'Gas', '1,400'], ['Total', '', '3,050']))
calm(kindFirst)
assert.deepEqual([kindFirst.jobs.map(job => [job.name, job.out / 100, job.back / 100]), roles(kindFirst)], [[['Copper', 1150, 4800], ['Gas', 2000, 1400]], ['side', 'job', 'amount']])
assert.match(read(sheet(['Job', 'Budget', 'Spent', 'Earned'], ['Copper', '100', '1,200', '4,800'])).notes[0], /Budget\u201d is another week or a plan/)
const odd = sheet(['Job', 'Colour', 'Amount'], ['Copper', 'blue', '1,200'], ['Copper', 'red', '4,800'], ['Gas', 'blue', '2,000'], ['Gas', 'red', '1,400'])
assert.deepEqual([read(odd).asks, read(odd).doubts.length, read(odd, ['job', 'side', 'amount']).problems[0].why], [true, 1, 'Line 2: \u201cblue\u201d is neither a cost nor revenue'])

const good = [['Copper', '9', '45,000', '89,000'], ['Gas', '10', '20,000', '18,000'], ['Ice', '5', '11,000', '11,000']], tops = ['Job', 'Ships', 'Spent', 'Earned']
for (const word of ['Avg', 'Average', 'Mean', 'Per ship', 'Best', 'Worst', 'Max', 'Min', 'Average per ship']) {
  const measured = read(sheet(tops, ...good, [word, '8', '38,000', '59,000'], ['Total', '24', '76,000', '118,000']))
  calm(measured)
  assert.deepEqual([net(measured), measured.left.map(({ why }) => why)], [{ Copper: 44000, Gas: -2000, Ice: 0 }, ['is not a job', 'adds up the lines above']], word)
}
const typedAbove = [{ ships: 9, out: 4500000, back: 8900000, lost: 0 }], under = sheet(['Gas', '10', '20,000', '18,000', '0'], ['Total', '19', '65,000', '107,000', '0'])
const added = read(under, ['job', 'ships', 'out', 'back', 'lost'], { above: typedAbove })
assert.deepEqual([net(added), added.left.map(({ why }) => why)], [{ Gas: -2000 }, ['adds up the lines above']])

const weekly = [['50', 'Copper', '9', '40,000', '55,000'], ['50', 'Gas', '10', '20,000', '23,000'], ['51', 'Copper', '9', '45,000', '55,000'], ['51', 'Gas', '10', '20,000', '18,000']]
for (const name of [week => week, week => `W${week}`, week => `Week ${week}`, week => ({ 50: '8 Dec', 51: '15 Dec' })[week], week => ({ 50: '08.12.', 51: '15.12.' })[week], week => ({ 50: '2026-12-08', 51: '2026-12-15' })[week]]) {
  const weeks = read(sheet([/\d.*[.-]|Dec/.test(name('50')) ? 'Date' : 'Week', 'Job', 'Ships', 'Spent', 'Earned'], ...weekly.map(([week, ...rest]) => [name(week), ...rest])))
  calm(weeks)
  assert.deepEqual([net(weeks), net({ jobs: weeks.last }), weeks.weeks.list.length, weeks.jobs.map(job => job.ships)], [{ Copper: 10000, Gas: -2000 }, { Copper: 15000, Gas: 3000 }, 2, [9, 10]], name('50'))
  assert.match(weeks.notes[0], /This sheet holds 2\sweeks/)
  const [first] = weeks.weeks.list, back = read(sheet(['Week', 'Job', 'Ships', 'Spent', 'Earned'], ...weekly), null, { week: 50 })
  assert.deepEqual([net(back), back.last, first.id === weeks.weeks.now], [{ Copper: 15000, Gas: 3000 }, null, false])
}

const shown = read(sheet([...tops, 'Profit'], ['Copper', '9', '45,000', '89,000', '44,000'], ['Gas', '10', '20,000', '18,000', '-2,000'], ['Ice', '5', '9,800', '61,500', '-3,650']))
assert.deepEqual([shown.asks, shown.slips.length, shown.slips[0].job, shown.slips[0].key, shown.slips[0].value], [false, 1, 'Ice', 'back', 615000])
assert.match(shown.slips[0].text, /^Line 4, Ice: \u201cProfit\u201d says \u22123,650, but revenue of 61,500 less costs of 9,800 makes \+51,700\. 6,150 under Revenue would fit$/)
const afterLoss = read(sheet([...tops, 'Lost', 'Net'], ['Copper', '9', '45,000', '89,000', '12,000', '32,000'], ['Gas', '10', '20,000', '18,000', '0', '-2,000']))
assert.deepEqual([afterLoss.slips, afterLoss.problems], [[], []])
assert.equal(read(sheet([...tops, 'Margin'], ['Copper', '9', '45,000', '89,000', '49'], ['Gas', '10', '20,000', '18,000', '-11'])).slips.length, 0)
const income = read(sheet(['Job', 'Ships', 'Revenue', 'Profit'], ['Copper', '9', '89,000', '44,000'], ['Gas', '10', '18,000', '-2,000']))
calm(income)
assert.deepEqual([net(income), income.jobs.map(job => job.out / 100)], [{ Copper: 44000, Gas: -2000 }, [45000, 20000]])
assert.deepEqual(net(read(sheet(['Job', 'Ships', 'Revenue', 'Profit'], ['Copper', '9', '89,000', '44,000'], ['Gas', '10', '18,000', '-2,000']), ['job', 'ships', 'back', 'amount'])), { Copper: 44000, Gas: -2000 })
assert.deepEqual(net(read(sheet(['Job', 'Ships', 'Profit'], ['Copper', '9', '44,000'], ['Gas', '10', '-2,000']))), { Copper: 44000, Gas: -2000 })

const mixedUp = read(sheet(tops, ['Copper', '9', '45,000', '31,000 cr'], ['Gas', '10', '20,000', '250 platinum'], ['Ice', '5', '9,800', '900 units']))
assert.deepEqual([mixedUp.asks, mixedUp.jobs.map(job => job.back), mixedUp.problems.map(({ line, name, key }) => [line, name, key])], [false, [3100000, null, null], [[3, 'Gas', 'back'], [4, 'Ice', 'back']]])
const vex = read('Vex, Copper, 1200, 4800, 0, 0\nVex, Gas, 900, 1100, 0, 0')
assert.deepEqual([vex.headed, net(vex), read('Tolk, Gas, 2000, 1400, 0, 0').jobs.map(job => [job.name, job.ships, job.out, job.back])], [false, { Copper: 3600, Gas: 200 }, [['Gas', 1, 200000, 140000]]])
assert.equal(read('1,200,300'), null)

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
const names = { job: ['Job', 'Activity', 'Mission', 'Route'], ships: ['Ships', 'Pilots', 'Members'], out: ['Went out', 'Costs', 'Expenses', 'Spent (cr)'], back: ['Came back', 'Income', 'Revenue', 'Earned'], lost: ['Ships lost', 'Losses', 'Hull loss', 'Ship losses'], kept: ['Goods kept', 'Stock', 'Unsold', 'Inventory'] }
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
const spoken = {
  'Mining, 1 ship, spent 2,000, earned 9,000, lost 0': [['Mining', 1, 2000, 9000, 0, null]],
  'Mining spent 2k earned 9k': [['Mining', null, 2000, 9000, null, null]],
  'Asa: mining, spent 1,200 cr, made 4,650 cr, nothing lost': [['mining', 1, 1200, 4650, 0, null]],
  'I flew ice with 2 ships, spent 2,000 cr and earned 9,000 cr. No ships lost.': [['ice', 2, 2000, 9000, 0, null]],
  '2,000 spent, 9,000 earned from Far run': [['Far run', null, 2000, 9000, null, null]],
  'Mining, spent 2,000 on fuel, 500 on repairs, earned 9,000': [['Mining', null, 2500, 9000, null, null]],
  'Mining: spent 2000, earned 9000, lost 1 ship': [['Mining', null, 2000, 9000, null, null]],
  'Boro, Trading, spent 30,000, earned 41,000, unsold 2,500, lost 0': [['Trading', 1, 30000, 41000, 0, 2500]],
}
for (const [text, said] of Object.entries(spoken)) {
  assert.deepEqual(jobs(read(text)), said, text)
  assert.equal(read(text).headed, false)
}
const talk = read('Hi! Here is our week:\nMining: 12 ships, spent 15,500, earned 48,000\nTrading: 5 ships, spent 118,000, earned 130,000\nTreasury before 200,000')
assert.deepEqual([jobs(talk), talk.wallet], [[['Mining', 12, 15500, 48000, null, null], ['Trading', 5, 118000, 130000, null, null]], { before: 20000000 }])
for (const text of ['spent 2,000 on fuel and earned 9,000', 'we made some money today, 3 of us', 'Mining earned 48,000', 'Far run 2 spent 3,000 earned 5,000', 'Mining, 1, 1200, 7000, 0', 'Job,Ships,Spent,Earned\nMining,12,15500,48000']) assert.equal(reader.worded(text), null, text)
assert.equal(read('Mining, spent 2,000, 9,000 or so'), null)
const asked = read(sheet(['Job', 'Spent', 'Earned', 'Lost ships'], ['Mining', '2,000', '9,000', '?'], ['Trading', '1,000', '4,000', '']))
assert.deepEqual(jobs(asked), [['Mining', null, 2000, 9000, null, null], ['Trading', null, 1000, 4000, 0, null]])
const twoAside = read(sheet(['Job', 'Spent (k)', 'Spent last week (k)', 'Earned (k)', 'Earned (plan)'], ['Mining', '15.5', '14', '48', '60'], ['Trading', '118', '100', '130', '150']))
assert.deepEqual(twoAside.notes, ['\u201cSpent last week (k)\u201d and \u201cEarned (plan)\u201d are another week or a plan, so they were left out.', '\u201cSpent (k)\u201d and \u201cEarned (k)\u201d were multiplied by 1,000.'])

console.log('Any sheet can be read')
