import { createRequire } from 'node:module'

const { chromium } = createRequire(import.meta.url)('playwright')
const base = process.argv[2] ?? 'http://127.0.0.1:4801/index.html'
const pages = ['push', 'worked', 'trust', 'goal', 'wheel', 'ship', 'today', 'levers', 'make', 'job-exchange', 'job-guests', 'job-salvage', 'job-freight', 'job-ice', 'job-vega', 'job-outer']
const browser = await chromium.launch()

const read = async width => {
  const page = await browser.newPage({ viewport: { width, height: 900 }, reducedMotion: 'reduce' })
  page.on('pageerror', error => { throw error })
  await page.goto(base)
  await page.waitForFunction(() => 'ready' in document.documentElement.dataset)
  const all = await page.evaluate(async ({ pages, wide }) => {
    const out = {}, wait = () => new Promise(done => setTimeout(done, 40))
    for (const id of pages) {
      const box = document.createElement('div')
      box.style.width = wide ? '1100px' : '350px'
      document.body.append(box)
      const host = G.mount(box, id), steps = box.querySelectorAll('.steps li').length || 1, look = () => ({
        sign: box.querySelector('.fig-sign').textContent, say: box.querySelector('.say').textContent,
        texts: [...box.querySelectorAll('svg text')].filter(text => text.checkVisibility({ opacityProperty: true })).map(text => text.textContent),
        rows: [...box.querySelectorAll('.fig-table tr')].map(row => [...row.children].map(cell => cell.textContent)),
      })
      out[id] = { steps: [], other: {} }
      for (let step = 0; step < steps; step++) {
        host.show({ set: { step }, ms: 0 })
        await wait()
        out[id].steps.push(look())
      }
      const tries = {
        today: Array.from({ length: 61 }, (_, i) => ({ step: 3, fuel: 12 + i, all: 0 })).concat(Array.from({ length: 61 }, (_, i) => ({ step: 3, fuel: 12 + i, all: 1 }))),
        ship: Array.from({ length: 65 }, (_, i) => ({ step: 3, sent: i })),
        'job-guests': [{ step: 1, water: 1 }, { step: 2, water: 1 }], 'job-ice': [{ step: 1, water: 1 }, { step: 2, water: 1 }], 'job-outer': [{ step: 1, cut: 1 }, { step: 2, cut: 1 }],
        'job-exchange': [0.35, 0.8, 0.9, 1.15].map(sales => ({ step: 2, m: { sales, goods: 0.95, fuel: 1.1, fees: 0.85, repairs: 1.05, ships: 2 } })),
      }[id] ?? []
      out[id].tries = []
      for (const set of tries) {
        host.show({ set, ms: 0 })
        await new Promise(done => setTimeout(done, 5))
        out[id].tries.push({ set, ...look() })
      }
      box.remove()
    }
    return out
  }, { pages, wide: width > 700 })
  await page.close()
  return all
}

const amounts = text => [...String(text).matchAll(/([+\u2212]?)(\d[\d,]*(?:\.\d+)?)/g)].map(([, sign, digits]) => (sign === '\u2212' ? -1 : 1) * Number(digits.replaceAll(',', '')))
const first = text => amounts(text)[0]
const add = list => Math.round(list.reduce((all, x) => all + x, 0) * 100) / 100
let bad = 0, good = 0
const same = (name, parts, total) => {
  const sum = Array.isArray(parts) ? add(parts) : parts
  if (Number.isFinite(total) && sum === total) return good++
  bad++
  console.log(`WRONG ${name}: ${Array.isArray(parts) ? parts.join(' + ') : ''} = ${sum}, shown ${total}`)
}
const after = (texts, name) => first(texts[texts.indexOf(name) + 1])
const cells = (rows, name, at = 1) => first(rows.find(row => row[0].startsWith(name))?.[at])

for (const width of [1440, 390]) {
  const all = await read(width), at = name => `${name}, ${width}`, tall = width < 700
  const jobs = ['Exchange', 'Guests', 'Salvage', 'Freight', 'Deep ice', 'Vega', 'Guard', 'Outer run']

  for (const step of [1, 2]) {
    const { texts } = all.push.steps[step]
    same(at(`push ${step}`), [...jobs.map(job => after(texts, job)), -first(texts.find(text => text.includes('unexplained')))], first(texts.find(text => /^\+34,510/.test(text))))
  }
  const push = all.push.steps[3], total = first(push.texts.find(text => /^\+.*cr$/.test(text)))
  same(at('push plan'), [34510, ...amounts(push.say.replace(/64 ships/, ''))], total)
  same(at('push sign'), first(push.sign.replace(/^\D+/, '')), total)
  const rows = all.push.steps[3].rows, column = i => rows.slice(1, 11).map(row => first(row[i]) ?? 0)
  for (const i of [5, 6]) same(at(`push table ${i}`), column(i), cells(rows, 'Week', i))
  same(at('push table plan'), [cells(rows, 'Week', 5), ...rows.filter(row => /^Projected/.test(row[0])).map(row => first(row[5]))], cells(rows, 'The next week', 5))

  const worked = all.worked.steps, last = worked[3].texts
  const orders = ['Freight', 'Exchange', 'Outer run'], came = name => {
    const from = last.indexOf(name)
    return first(last.slice(from + 1).find(text => /^[+\u2212][\d,]+$/.test(text)))
  }
  const heads = group => first(last.find(text => text.startsWith(group)))
  same(at('worked orders'), orders.map(came), heads('Our orders'))
  same(at('worked luck'), ['Plate price', 'One wreck', 'Ships lost'].map(came), heads('Good and bad luck'))
  same(at('worked chain'), [after(last, 'Week before'), heads('Our orders'), heads('Good and bad luck'), came('Other trips'), came('Unexplained')], after(last, 'This week'))
  same(at('worked luck words'), [amounts(worked[3].say)[0], -amounts(worked[3].say)[1]], heads('Good and bad luck'))
  same(at('worked better'), [after(last, 'Week before'), first(worked[0].sign)], after(last, 'This week'))
  same(at('worked promised'), worked[1].texts.flatMap(text => /(?:promised|of) [\d,]+$/.test(text) ? [amounts(text).at(-1)] : []), first(worked[1].sign))
  const chain = worked[3].rows.slice(1)
  same(at('worked table'), chain.slice(0, -1).map((row, i) => first(row[i < 4 ? 2 : 3])), first(chain.at(-1)[2]))
  for (const row of chain.slice(1, -1)) same(at(`worked table ${row[0]}`), [first(row[2]), -first(row[1])], first(row[3]))

  const [count, hangs, found] = all.trust.steps, missing = count.texts.filter(text => text.endsWith('missing')).map(first), counted = count.texts.filter(text => text.endsWith('counted')).map(first), books = amounts(count.say)
  same(at('trust missing'), missing, first(count.texts.find(text => /^[\d,]+\u00a0cr$/.test(text))))
  same(at('trust counted'), counted, books[1])
  same(at('trust books'), [books[1], ...missing], books[0])
  const bills = ['Crate still flying', 'Docking bill', tall ? 'Repairs' : 'Two repair bills', 'Vega\u2019s sale, twice'].map(name => tall ? amounts(found.texts.find(text => text.startsWith(name))).at(-1) : after(found.texts, name))
  same(at('trust receipts'), bills, amounts(found.say)[0])
  same(at('trust bridge'), [add(missing), ...bills.map(x => -x)], first(found.sign))
  const held = found.rows.slice(1)
  for (const i of [1, 2, 3]) same(at(`trust table ${i}`), held.slice(0, 5).map(row => first(row[i])), first(held[5][i]))
  for (const row of held.slice(0, 6)) same(at(`trust table ${row[0]}`), [first(row[2]), first(row[3])], first(row[1]))
  for (const i of [1, 2, 3]) same(at(`trust table Monday ${i}`), held.slice(5, 10).map(row => first(row[i]) ?? 0), first(held[10][i]))

  const [six, straight, , plan] = all.goal.steps
  same(at('goal to save'), [480000, -first(six.texts.find(text => /saved|^120,000$/.test(text)))], first(six.sign))
  same(at('goal straight'), Math.round(360000 / amounts(straight.sign)[1] * 10) / 10, amounts(straight.sign)[0])
  const goal = plan.rows, results = goal.find(row => row[0].startsWith('Result a week')).slice(2).map(first)
  same(at('goal both'), [results[1] - results[0], results[2]], results[3])
  same(at('goal plan'), results[3], cells(goal, 'Result with the plan'))

  const wheel = all.wheel.steps[2], laps = wheel.rows.slice(2, 8)
  same(at('wheel laps'), [cells(wheel.rows, 'Start', 5), ...laps.map(row => first(row[6]))], first(laps.at(-1)[5]))
  for (const i of [1, 2, 3, 4]) same(at(`wheel trade ${i}`), laps.map(row => first(row[i])), cells(wheel.rows, 'Six weeks', i))
  laps.forEach((row, i) => same(at(`wheel week ${i + 1}`), [i ? first(laps[i - 1][5]) : cells(wheel.rows, 'Start', 5), first(row[6])], first(row[5])))
  for (const i of [2, 3, 4]) {
    same(at(`wheel put back ${i}`), [cells(wheel.rows, 'Six weeks', 6), -cells(wheel.rows, 'Not earned', i)], cells(wheel.rows, 'Six weeks', i))
    same(at(`wheel left ${i}`), [cells(wheel.rows, 'Start', 5), cells(wheel.rows, 'Six weeks', i)], cells(wheel.rows, 'Left if put back', i))
  }

  const [lost, , room] = all.ship.steps, move = all.ship.steps[3], each = room.texts.filter(text => /cr( a week( each)?)?$/.test(text) && !/pay/i.test(text)).map(first).slice(1, 5)
  same(at('ships lost'), lost.texts.flatMap(text => /^[A-Z].*[\d,]+\u00a0cr$/.test(text) ? [amounts(text).at(-1)] : []), first(lost.texts.find(text => /^87/.test(text))))
  same(at('ships moved'), [each[0] * 8, each[1] * 8, each[2] * 8, each[3] * 40], first(move.sign.replace(/^\D*64\D*/, '')))
  const places = move.rows.slice(1)
  same(at('ships table'), places.slice(0, 4).map(row => first(row[4])), first(places[4][4]))
  for (const row of places.filter(row => row[2] && row[3])) same(at(`ships table ${row[0]}`), [first(row[2]), -first(row[3])], first(row[4]))
  same(at('ships up front'), places.filter(row => row[0].startsWith('First trips')).map(row => first(row[3])), first(places.find(row => row[0].startsWith('Up front'))[3]))
  same(at('ships again'), places.filter(row => row[0].startsWith('Bought again')).map(row => first(row[3])), 87150)

  const waits = all.today.steps[1]
  same(at('today a day'), waits.texts.filter(text => /a day$/.test(text) && !/saves/.test(text)).map(first), first(waits.sign))
  const hours = text => add([...text.matchAll(/([\d.]+)\u00a0?\s?(day|hour)s?/g)].map(([, n, unit]) => n * (unit === 'day' ? 24 : 1)))
  const near = x => Math.ceil(x - 0.5)
  for (const { set, sign } of all.today.tries) {
    const shown = first(sign.match(/[+\u2212][\d,]+(?=\u00a0cr)/)?.[0] ?? '0'), span = hours(sign.replace(/a day/g, ''))
    if (set.all) same(at(`today all ${set.fuel}`), near((72 - set.fuel) / 24 * (8275 - 10735) - 360), shown)
    else if (set.fuel === 12) same(at('today tonight'), near(span / 24 * 8275 - 360), shown)
    else same(at(`today ${set.fuel}`), -near(span / 24 * 8275), shown)
  }
  same(at('today hours'), [12 + hours(all.today.tries[30].sign.replace(/a day/g, ''))], 42)
  const gains = all.today.steps[3].rows, sooner = gains.find(row => /sooner brings$/.test(row[0])).slice(1).map(first)
  same(at('today table'), near(add([sooner[0], sooner[1], -cells(gains, 'The extra trip')])), cells(gains, 'Gain with'))

  const levers = all.levers.steps[3], make = all.make.steps
  const minutes = levers.rows.map(row => [row[0], first(row[1]), first(row[4])]), wait = name => minutes.find(row => row[0].startsWith(name)), week = wait('Minutes in the week')[2]
  for (const i of [1, 2]) same(at(`prices table ${i}`), [wait('After 20 to 40')[i], wait('After more than 40')[i]], wait('Plate loads after 20')[i])
  same(at('prices minutes'), [wait('Plate loads within')[2], wait('Plate loads after')[2]], week)
  same(at('prices'), Math.round(129 * 182.39), first(levers.sign.replace(/^\D*20\D*/, '')))
  same(at('make'), [amounts(make[3].texts.find(text => /^14,/.test(text)))[0], -first(make[3].texts.find(text => /^11,/.test(text)))], first(make[3].sign))

  for (const id of pages.filter(id => id.startsWith('job-'))) {
    const { steps, tries } = all[id], seen = [steps[1], ...tries.filter(one => one.set.step === 1 && !one.set.cut)], money = [steps[2], ...tries.filter(one => one.set.step === 2 && !one.set.cut)]
    for (const [i, one] of seen.entries()) {
      const parts = one.texts.filter(text => /^[A-Z][a-z]+ [+\u2212]?[\d,]+$/.test(text)).map(first), wreck = one.texts.filter(text => /lost ships? \u2212/.test(text)).map(text => amounts(text).at(-1)), end = one.texts.indexOf('a trip') < 0 ? one.texts.findIndex(text => text.startsWith('a trip')) - 1 : one.texts.indexOf('a trip') - 1
      same(at(`${id} a trip ${i}`), [...parts, ...wreck], first(one.texts[end]))
    }
    for (const [i, one] of money.entries()) {
      const lines = tall ? one.texts.filter(text => /^[A-Z].* [+\u2212]?[\d,]+\u00a0cr$/.test(text)).map(text => amounts(text).at(-1)) : one.texts.filter(text => /^[\u2212]?[\d,]+\u00a0cr$/.test(text)).map(first)
      const result = i ? first(one.sign.replace(/^\D*?(?=[+\u2212\d])/, '')) : cells(one.rows.map(row => row.slice(1)), 'Result', 1)
      if (i || !/priced/.test(one.texts.join())) same(at(`${id} what changes it ${i}`), lines, result)
    }
    const table = steps[1].rows.slice(1), end = table.findIndex(row => row[1] === 'Result')
    for (const i of [2, 3]) same(at(`${id} table ${i}`), table.slice(0, end).map(row => first(row[i])), first(table[end][i]))
  }
}
await browser.close()
console.log(bad ? `${bad} sums do not add up, ${good} do` : `All ${good} sums add up`)
process.exitCode = bad ? 1 : 0
