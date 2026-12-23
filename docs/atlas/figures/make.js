{
  const { G } = globalThis
  const { cr, num, amount, count, clamp, range, sum, snap, lantern: L } = G

  const jobs = Object.fromEntries(L.jobs.map(job => [job.id, job]))
  const booked = (id, name) => Math.abs(G.steps(jobs[id]).find(step => step.name === name).total)
  const each = (total, units) => Math.round(total / units)
  const hauled = { ore: jobs.exchange.trips * 30, plates: jobs.exchange.trips * 10, ice: jobs.ice.trips * 75 }
  const refining = booked('ice', 'Refining')

  L.make = {
    goods: {
      ore: { one: 'ore', many: 'ore', paid: each(booked('exchange', 'Ore'), hauled.ore), price: each(booked('exchange', 'Ore'), hauled.ore) },
      ice: { one: 'ice', many: 'ice', paid: each(jobs.ice.out - refining, hauled.ice), price: each(booked('ice', 'Ice'), hauled.ice - L.supply.units) },
      food: { one: 'food', many: 'food', paid: 800, price: 800 },
      circuit: { one: 'circuit', paid: 4500, price: 4500 },
      plate: { one: 'plate', price: each(booked('exchange', 'Plate'), hauled.plates) },
      pipe: { one: 'pipe', price: 2900 },
      frame: { one: 'frame', price: 26200 },
      engine: { one: 'engine', price: 61000 },
      ship: { one: 'small ship', price: jobs.exchange.lost[0].value },
      water: { one: 'water', many: 'water', price: L.supply.price },
      ration: { one: 'ration', price: 1950 },
    },
    crafts: [
      { makes: 'plate', gives: 1, fee: each(booked('exchange', 'Works'), hauled.plates), takes: { ore: 3 }, week: hauled.plates },
      { makes: 'pipe', gives: 2, fee: 300, takes: { plate: 1 }, week: 0 },
      { makes: 'frame', gives: 1, fee: 1200, takes: { plate: 2, pipe: 2 }, week: 0 },
      { makes: 'engine', gives: 1, fee: 3000, takes: { frame: 1, circuit: 4 }, week: 0 },
      { makes: 'ship', gives: 1, fee: 50000, takes: { frame: 20, engine: 4, plate: 60 }, week: 0 },
      { makes: 'water', gives: 1, fee: each(refining, L.supply.units), takes: { ice: 1 }, week: L.supply.units },
      { makes: 'ration', gives: 1, fee: 100, takes: { food: 1, water: 1 }, week: 0 },
    ],
    caution: 0.8,
    order: { good: 'pipe', units: 400 },
  }

  const { goods, crafts, caution, order } = L.make
  const one = good => goods[good].one
  const many = good => goods[good].many ?? `${one(good)}s`
  const title = good => G.capital(many(good))
  const some = (good, n) => count(n, one(good), many(good))
  const needs = craft => Object.entries(craft.takes).map(([good, n]) => some(good, n))

  const maker = good => crafts.find(craft => craft.makes === good)
  const price = good => goods[good].price
  const careful = good => Math.round(price(good) * caution)
  const paid = good => goods[good].paid ?? goesIn(maker(good), paid) / maker(good).gives
  const goesIn = (craft, worth = price) => craft.fee + sum(Object.entries(craft.takes), ([good, n]) => n * worth(good))
  const comesOut = (craft, worth = price) => craft.gives * worth(craft.makes)
  const share = (craft, worth = price) => goesIn(craft, worth) / comesOut(craft)
  const adds = craft => comesOut(craft) - goesIn(craft)

  const climb = craft => share(craft) - share(craft, paid)
  const highest = Math.max(...crafts.map(climb))
  const filled = (craft, t) => share(craft, paid) + Math.min(climb(craft), t * highest)
  const linked = i => i > 0 && crafts[i - 1].makes in crafts[i].takes

  const bad = maker(order.good), [hinge] = Object.keys(bad.takes), earlier = maker(hinge)
  const { fee } = bad, cost = paid(hinge), today = price(hinge), sold = comesOut(bad), turn = sold - fee
  const batches = order.units / bad.gives, buying = batches * sold, counted = batches * (fee + cost)
  const reach = Math.ceil(Math.abs(today - turn) / 500) * 500, least = turn - reach, most = turn + reach
  const making = at => batches * (fee + at)
  const saved = at => making(at) - buying
  const savedCarefully = batches * (goesIn(bad, careful) - comesOut(bad, careful))
  const units = some(bad.makes, order.units), plates = some(hinge, batches), pair = `${G.word(bad.gives)} ${many(bad.makes)}`

  const half = x => Math.floor(x * 2) / 2
  const plan = ({ w, wide }) => {
    const tall = w < 640, from = tall ? 30 : wide ? 204 : 186, cell = half((w - from - (tall ? 44 : 62)) / share(bad) / 50), unit = cell * 50
    const [top, pitch, thick, gap] = tall ? [44, 47, 20, 12] : [30, 42, 24, 12]
    const y = crafts.map((_, i) => top + i * pitch + (range(i, 1).some(n => !linked(n)) ? gap : 0))
    const [a, b, deep] = tall ? [28, 148, 60] : [40, 142, 66]
    return { tall, wide, w, h: y.at(-1) + thick + 10, lanes: tall ? 4 : 2, from, unit, y, thick, a, b, deep, left: tall ? 0 : from, k: tall ? half((w - 50) * 100 / (fee + most)) : half(unit * 100 / today) }
  }

  const ease = t => t * t * (3 - 2 * t)
  const during = (t, from, to) => clamp((t - from) / (to - from), 0, 1)
  const lerp = (a, b, t) => a + (b - a) * t
  const two = n => Math.round(n * 100) / 100
  const block = (x, y, w, h) => `M${two(x)} ${two(y)}h${two(w)}v${two(h)}h${two(-w)}z`
  const bar = ({ x, y, k, thick }, bands) => bands.filter(([, low, high, fade = 1]) => high > low && fade > 0).map(([tone, low, high, fade]) => G.shape(block(x + low * k, y, (high - low) * k, thick), { fill: tone, fade }))
  const sharp = n => Math.round(n) + 0.5
  const mesh = ({ x, y, k, thick }, end, { long, lanes }, fade = 1) => fade > 0 && G.shape([
    ...range(Math.max(0, Math.ceil(end / long - 0.01) - 1), 1).map(i => `M${sharp(x + i * long * k)} ${two(y)}v${two(thick)}`),
    ...range(lanes - 1, 1).map(i => `M${two(x)} ${sharp(y + i * thick / lanes)}h${two(end * k)}`),
  ].join(''), { line: 'ground', size: 1, cap: 'butt', fade })
  const edge = ({ x, y, k, thick }, low, high, tone, fade) => high > low && fade > 0 && G.shape(block(x + low * k + 0.75, y + 0.75, (high - low) * k - 1.5, thick - 1.5), { line: tone, size: 1.5, cap: 'butt', fade })

  const source = craft => `${some(craft.makes, craft.gives)} from ${G.list([...needs(craft), cr(craft.fee)])}`
  const about = craft => [source(craft), `One costs us ${cr(paid(craft.makes))}`, `Sells for ${cr(price(craft.makes))}`].map(line => `${line}.`).join('\n')
  const rowOf = (p, s, craft, i) => {
    const top = filled(craft, s.step) * 100, own = craft.fee / comesOut(craft) * 100, y = p.y[i], mid = y + p.thick / 2, still = s.step <= 1 || craft !== bad && craft !== earlier
    const list = needs(craft), name = title(craft.makes), look = { x: p.from, y, k: p.unit / 100, thick: p.thick }
    const recipe = [list.join(', '), `${list[0]} and more`]
    return G.group([
      G.box(0, y - (p.tall ? 22 : 6), p.w, p.tall ? 44 : 36, { fill: 'transparent' }),
      still && [bar(look, [['soft', 0, own], ['goods', own, Math.min(top, 100)], ['trade', top, 100], ['short', 100, top]]), mesh(look, Math.max(100, top), { long: p.lanes, lanes: p.lanes })],
      G.stop(10, mid, { r: 7, size: 3.5 }),
      p.tall ? [G.text(p.from, y - 7, name, { size: 15, weight: 700 }), G.text(p.from + G.width(name, 15, 700) + 8, y - 7, recipe, { size: 13, tone: 'soft', room: p.unit - G.width(name, 15, 700) - 16 })]
        : [G.text(30, y + 9, name, { size: 17, weight: 700 }), G.text(30, y + 26, recipe, { size: 14, tone: 'soft', room: p.from - 40 })],
      G.text(p.from + Math.max(1, top / 100) * p.unit + 9, mid, num(100 - Math.round(top), { sign: true }), { size: p.tall ? 17 : 20, weight: 800, tone: top > 100 ? 'short' : 'ink', mid: true }),
    ], { tip: about(craft) })
  }
  const field = (p, s) => {
    const fade = 1 - during(s.step, 1, 1.2), x = value => p.from + value * p.unit, own = earlier.fee / today, top = cost / today, later = s.step > 0.5
    return fade > 0 && G.group([
      crafts.map((_, i) => linked(i) && G.track([p.y[i - 1], p.y[i]].map(y => [10, y + p.thick / 2]), { tone: 'goods', size: 7 })),
      crafts.map((craft, i) => rowOf(p, s, craft, i)),
      G.text(x(1), p.tall ? 14 : 17, `sells for ${cr(10000)}`, { size: 14, weight: 700, at: 'middle' }),
      !p.tall && [
        G.text(x(own / 2), 17, 'fee', { size: 14, at: 'middle' }),
        G.text(x((own + top) / 2), 17, later ? ['goods in, at what they would sell for', 'goods in, at sale prices', 'at sale prices', 'goods in'] : ['goods in, at what we paid', 'goods, as we paid', 'goods in'], { size: 14, weight: later ? 700 : 500, at: 'middle', room: (top - own) * p.unit - 20 }),
        G.text(x((top + 1) / 2), 17, ['added by the craft', 'added'], { size: 14, at: 'middle', room: (1 - top) * p.unit - 120 }),
      ],
    ], { fade, k: 'field' })
  }

  const tiles = (p, stop, whole, end, pieces) => stop === 1 ? { long: p.lanes * whole / 100, lanes: p.lanes } : stop === 2 ? { long: 400, lanes: 4 } : { long: end / 50, lanes: pieces / 50 }
  const spot = (p, value) => p.left + value * p.k / 100
  const moved = s => [ease(during(s.step, 1.1, 1.8)), ease(during(s.step, 2.14, 2.76))]
  const couple = (p, s) => {
    if (s.step <= 1) return null
    const [t, u] = moved(s), stop = Math.round(s.step), seen = 1 - during(Math.abs(s.step - stop), 0.03, 0.13)
    const at = (i, y, whole) => ({ x: lerp(p.from, p.left, t), y: lerp(p.y[i], y, t), k: lerp(p.unit / whole, p.k / 100, t), thick: lerp(p.thick, p.deep, t) })
    const above = at(crafts.indexOf(earlier), p.a, today), below = at(crafts.indexOf(bad), p.b, sold)
    const end = lerp(today, fee + s.price, u), books = lerp(cost, fee + cost, u), own = lerp(earlier.fee, fee, u), foot = lerp(fee, earlier.fee, t), gain = lerp(sold, cost, t), over = lerp(lerp(sold, turn, t), sold, u)
    const red = { ...below, y: lerp(below.y, p.a, u) }, last = lerp(over + goesIn(bad) - sold, end, u)
    const gone = 1 - during(u, 0, 0.6), here = during(u, 0.3, 1)
    return G.group([
      bar(above, [['soft', 0, own, 1 - 0.4 * u], ['goods', own, books, 1 - 0.2 * u], ['trade', books, end, gone], ['goods', books, Math.min(end, sold), here * 0.36]]),
      bar(below, [['soft', 0, foot, gone], ['goods', foot, gain, gone], ['trade', gain, over, gone], ['goods', 0, over, here * 0.36]]),
      bar(red, [['short', over, last, lerp(1 - t, 0.85, u)]]),
      mesh(above, end, tiles(p, stop, today, end, batches), seen), mesh(below, t < 1 ? last : over, tiles(p, stop, sold, sold, order.units), seen),
      edge(above, 0, Math.min(end, sold), 'goods-edge', u), edge(below, 0, over, 'goods-edge', u), edge(red, over, last, 'short', t * (1 - u)),
    ], { k: 'couple' })
  }

  const strong = (p, s) => {
    const [t, u] = moved(s), x = lerp(lerp(p.from + p.unit, spot(p, today), t), spot(p, sold), u)
    return G.rule(x, lerp(p.y[0] - (p.tall ? 24 : 10), p.a - 4, t), x, lerp(p.h - 2, p.b + p.deep + 6, t), { tone: 'ink', size: 4 })
  }

  const caption = (p, y, name, value, note) => p.tall
    ? [G.text(0, y - 10, name, { size: 17, weight: 700 }), G.text(p.w, y - 10, cr(value), { size: 17, weight: 800, at: 'end' })]
    : [G.text(0, y + 16, name, { size: p.wide ? 18 : 17, weight: 700 }), G.text(0, y + 43, cr(value), { size: 26, weight: 800 }), note && G.text(0, y + 63, note, { size: 14, tone: 'soft' })]
  const part = (p, low, high, y, labels, side = 'above') => {
    const from = spot(p, low), to = spot(p, high)
    return G.span(from + 2, to - 2, y, { label: G.fit(labels, to - from, 14, 600), side, weight: 600 })
  }

  const beside = (p, x, figure, note, tone) => [
    G.text(x + 18, p.b + p.deep / 2 + 4, figure, { size: Math.min(p.wide ? 40 : 30, (p.w - x - 18) / G.width(figure, 1, 800)), weight: 800, tone }), G.text(x + 18, p.b + p.deep / 2 + 26, note, { size: 16, weight: 600, room: p.w - x - 18 }),
  ]
  const oneWay = (p, s) => {
    const fade = during(s.step, 1.8, 1.96) * (1 - during(s.step, 2.03, 2.16)), lost = goesIn(bad) - sold
    if (fade <= 0) return null
    const less = `${cr(sold)} less the fee of ${amount(fee)}`, gone = cr(-lost)
    return G.group([
      caption(p, p.a, `Sell the ${one(hinge)}`, today), caption(p, p.b, `Make ${pair}`, turn, less),
      p.tall ? [
        G.text(0, p.a + p.deep + 19, `we paid ${cr(cost)}`, { size: 14 }), G.text(spot(p, today) - 6, p.a + p.deep + 19, [`${amount(today - cost)} more than it cost`, `${amount(today - cost)} more`], { size: 14, at: 'end', room: spot(p, today) - 100 }),
        G.text(0, p.b + p.deep + 21, less, { size: 14 }), G.text(p.w, p.b + p.deep + 26, gone, { size: 22, weight: 800, tone: 'short', at: 'end' }),
      ] : [
        part(p, 0, cost, p.a - 8, [`we paid ${cr(cost)}, ore and fee`, `we paid ${cr(cost)}`]), part(p, cost, today, p.a - 8, [`sells for ${amount(today - cost)} more than it cost`, `${amount(today - cost)} more than it cost`, `${amount(today - cost)} more`]),
        part(p, cost, turn, p.b + p.deep + 8, [`${amount(turn - cost)} more, so the books look fine`, `${amount(turn - cost)} more in the books`, `${amount(turn - cost)} more`], 'below'),
        beside(p, spot(p, today), gone, [`lost on each ${one(hinge)}`, 'lost on each'], 'short'),
      ],
    ], { fade, k: 'one' })
  }

  const choice = (p, s) => {
    const fade = during(s.step, 2.78, 2.96), line = spot(p, sold), end = spot(p, fee + s.price)
    if (fade <= 0) return null
    const gain = saved(s.price), beyond = Math.max(end + 28, line + 16), at = cr(s.price), under = p.a + p.deep + 19
    const more = cr(snap(batches * (s.price - cost), 100)), figure = cr(Math.abs(snap(gain, 100))), room = p.w - line - 8
    return G.group([
      caption(p, p.a, `Make ${order.units} at home`, snap(making(s.price), 100), `${plates} and the fees`), caption(p, p.b, `Buy ${order.units}`, buying, `${units} at ${cr(price(bad.makes))}`),
      G.text(line, p.b + p.deep + 26, `the same with a ${one(hinge)} at ${cr(turn)}`, { size: 14, at: 'middle', tone: 'soft' }),
      p.tall ? [
        G.text(0, under, `the books count only ${cr(counted)}`, { size: 14 }), G.text(p.w, under, [`${one(hinge)} at ${at}`, `${one(hinge)} at ${amount(s.price)}`], { size: 14, weight: 700, at: 'end', room }),
        G.text(line + 12, p.b + 30, figure, { size: 21, weight: 800, tone: 'build' }), G.text(line + 12, p.b + 49, p.w < 300 ? 'projected' : 'saved, projected', { size: 13, weight: 600 }),
      ] : [
        part(p, 0, fee + cost, p.a - 8, [`the books count only ${cr(counted)}`, `in the books ${cr(counted)}`, `books ${cr(counted)}`]),
        part(p, fee + cost, fee + s.price, p.a - 8, [`the ${plates} would sell for ${more} more`, `the plates bring ${more} more`, `${more} more`]),
        G.text(beyond, p.a + p.deep / 2 - 4, `a ${one(hinge)} sells for`, { size: 15, weight: 600 }), G.text(beyond, p.a + p.deep / 2 + 17, at, { size: 18, weight: 800 }),
        beside(p, line, figure, [`saved by ${gain < 0 ? 'making' : 'buying'}, projected`, 'saved, projected'], 'build'),
      ],
      G.knob(end, p.a + p.deep / 2, { r: 16, grab: 'price', label: `Price of one ${one(hinge)}`, said: at, now: two(s.price / 100), low: least / 100, high: most / 100 }),
    ], { fade, k: 'choice' })
  }

  const hundred = snap(share(bad) * 10000, 100)
  const barely = crafts.filter(craft => share(craft) < 1 && share(craft) > 0.97).map(craft => ` ${title(craft.makes)} barely pay.`).join('')
  const decision = at => {
    const gain = saved(at), [does, doing] = gain < 0 ? ['Make', 'making'] : ['Buy', 'buying'], extra = cr(Math.abs(gain))
    const sign = { state: gain ? 'funded' : 'holds', word: gain ? `${does} ${many(bad.makes)}` : 'Same either way', figure: extra, note: `Projected, if a ${one(hinge)} sells for ${cr(at)}.` }
    if (at === today) return { say: `Made at home, the ${units} for the second Foundry cost ${extra} more. Pay that only to keep the pipe bench going.`, sign: { ...sign, note: `Once, projected. Sell the ${plates}.` } }
    return { say: gain ? `With a ${one(hinge)} at ${cr(at)}, ${doing} the ${units} saves ${extra}. At ${cr(turn)} it turns.` : `With a ${one(hinge)} at ${cr(at)}, the ${units} cost the same to make and to buy.`, sign }
  }
  const scenes = [
    () => ({
      say: `Each row is ${cr(10000)} of one good, a brick for every credit. Amber is what went in, at what we paid. Blue is what the craft added.`,
      sign: { state: 'unknown', word: 'All good?', figure: `${crafts.filter(craft => share(craft, paid) < 1).length} of ${crafts.length}`, note: 'Against what we paid, every craft pays.' },
    }),
    () => ({
      say: `But a ${one(hinge)} would sell for ${cr(today)} as it is. Count what goes in at such prices, and ${cr(10000)} of ${many(bad.makes)} takes ${cr(hundred)} to make.`,
      sign: { state: 'short', word: `${title(bad.makes)} lose`, figure: cr(hundred - 10000), note: `Per ${cr(10000)} sold.${barely}` },
    }),
    () => ({
      say: `Made into ${pair}, a ${one(hinge)} gains ${cr(turn - cost)} in the books. Sold as it is, it would bring ${amount(today - cost)} more than it cost.`,
      sign: { state: 'short', word: 'Gone', figure: cr(today - turn), note: `Every time a ${one(hinge)} becomes ${pair}.` },
    }),
    decision,
  ]
  const scene = s => scenes[Math.round(s.step)](s.price)

  const added = (craft, worth) => cr(Math.round((1 - share(craft, worth)) * 10000), { sign: true })
  const planned = craft => craft === bad ? [`, ${num(order.units)} planned`, `, ${cr(-saved(today))} projected`] : ['', '']
  const entry = (name, note, sells, total) => [name, note, '', '', sells, total, '', '', '', '', '']
  const table = () => ({
    head: ['', 'Made from', 'One costs us, goods and fees', `Cautious, ${caution * 100}% of the price`, 'Sells for', 'Goes in, at sale prices', 'Added each time', 'Added per 100 cr sold, at what we paid', 'at sale prices', 'Made this week', 'Added this week, at sale prices'],
    rows: [
      ...Object.keys(goods).filter(good => !maker(good)).map(good => [title(good), '', cr(paid(good)), cr(careful(good)), cr(price(good)), '', '', '', '', '', '']),
      ...crafts.map(craft => [
        title(craft.makes), source(craft), cr(paid(craft.makes)), cr(careful(craft.makes)), cr(price(craft.makes)), cr(goesIn(craft)), cr(adds(craft), { sign: true }),
        added(craft, paid), added(craft, price), `${num(craft.week)}${planned(craft)[0]}`, `${cr(craft.week / craft.gives * adds(craft), { sign: true })}${planned(craft)[1]}`,
      ]),
      entry(`Make ${units}`, `${plates} and ${cr(batches * fee)}`, '', cr(making(today))),
      entry(`Make ${units}`, 'in the books, at what we paid', '', cr(counted)),
      entry(`Buy ${units}`, `at ${cr(price(bad.makes))}`, '', cr(buying)),
      entry('Buying saves', 'once, projected', '', cr(saved(today))),
      entry('Buying saves', 'once, projected, at cautious prices', '', cr(savedCarefully)),
      entry('It turns', `when a ${one(hinge)} sells for`, cr(turn), ''),
      entry('It turns', `when a ${one(bad.makes)} sells for`, cr(goesIn(bad) / bad.gives), ''),
      entry('Not counted', `flying, both ways start with a ${one(hinge)} at Aurora`, '', ''),
    ],
  })

  const held = at => clamp(snap(at, 100), least, most)

  G.figure('make', {
    claim: 'We make pipes at a loss, and the plate hides it',
    rule: ['406', '403'],
    state: { step: 0, price: today },
    rest: { step: 3 },
    enter: () => G.walk(2, 3, 2200),
    order: () => ({ does: `Buy the ${units}, make none`, why: `A ${one(hinge)} sells for more than ${pair}.`, gain: saved(today), each: 'once', sure: true }),
    pick: { step: (now, value) => ({ set: { step: value, price: today }, ms: 900 + 1300 * Math.abs(value - now.step), ease: t => t }) },
    grab: { price: (now, { dx, began }, _, v) => ({ price: held(began.price + dx / plan(v).k * 100) }) },
    nudge: { price: (now, { by }) => ({ price: held(snap(now.price, 100) + by * 100) }) },
    draw(s, v) {
      const p = plan(v)
      return { h: p.h, body: [field, couple, strong, oneWay, choice].map(piece => piece(p, s)) }
    },
    controls: [{ kind: 'steps', key: 'step', label: 'From what we paid to a decision', names: ['At what we paid', 'At sale prices', 'One plate', 'Buy them'] }],
    say: s => scene(s).say,
    sign: s => scene(s).sign,
    table,
  })
}
