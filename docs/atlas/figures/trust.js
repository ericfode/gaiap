{
  const { G } = globalThis
  const { h, cr, num, clamp, range, sum, word, lantern: L } = G

  const jobs = Object.fromEntries(L.jobs.map(job => [job.id, job]))
  const posted = (id, place, name) => Math.abs(G.steps(jobs[id]).find(step => step.place === place && step.name === name).total)
  const cash = L.wallet.opening + sum(L.wallet.laps), purses = L.ships * 12500
  const made = jobs.exchange.trips * 10, fuel = 320, ore = posted('exchange', 'Quarry', 'Ore') / made / 3, plate = ore * 3 + posted('exchange', 'Foundry', 'Works') / made
  const here = { plates: 230, ore: 1500 }, gone = { plates: 270, fuel: 180, ore: 40 }
  const landings = 190, landing = posted('freight', 'Kestrel', 'Docking') / jobs.freight.trips
  const pipe = { units: 400, price: 2900, plates: 200, press: 300 }
  const repairs = [posted('exchange', 'Aurora', 'Repairs'), posted('salvage', 'Foundry', 'Repairs')]

  L.trust = {
    places: [
      { id: 'treasury', name: 'Treasury', count: cash - purses, loose: 0, what: 'Cash' },
      { id: 'wallets', name: 'Pilots’ wallets', count: purses, loose: L.unexplained - gone.fuel * fuel - gone.ore * ore, what: `Cash of ${L.ships} pilots` },
      { id: 'shelf', name: 'Aurora shelf', count: here.plates * plate, loose: 0, what: `${here.plates} of ${here.plates + gone.plates} plates, ${cr(plate)} each` },
      { id: 'tank', name: 'Borealis tank', count: 0, loose: gone.fuel * fuel, what: `Dry. The books still say ${gone.fuel} fuel, ${cr(fuel)} each` },
      { id: 'yard', name: 'Foundry yard', count: here.ore * ore, loose: gone.ore * ore, what: `${num(here.ore)} of ${num(here.ore + gone.ore)} ore, ${cr(ore)} each` },
    ],
    found: [
      { name: 'Crate still flying', brief: 'Crate', icon: 'crate', place: 'shelf', amount: gone.plates * plate, landed: true, proof: `${gone.plates} plates, loaded Sunday 20:40, landed Monday 01:10` },
      { name: 'Docking bill', icon: 'station', place: 'treasury', amount: landings * landing, proof: `Kestrel, the week before, ${landings} landings at ${cr(landing)}, paid Sunday 18:00` },
      { name: 'Two repair bills', brief: 'Repairs', icon: 'wrench', place: 'wallets', amount: sum(repairs), proof: `Paid by pilots, ${cr(repairs[0])} at Aurora and ${cr(repairs[1])} at the Foundry` },
      { name: 'Vega’s sale, twice', icon: 'book', place: 'treasury', amount: posted('vega', 'Vega', 'Ore'), proof: 'Written down as owed, then on Saturday again as paid. Vega has not paid yet' },
    ],
    pipes: { units: pipe.units, make: pipe.plates * (Math.round(posted('exchange', 'Aurora', 'Plate') / made) + pipe.press), buy: pipe.units * pipe.price },
    line: Math.round(L.kinds.sales / 100),
  }

  const { places, found, pipes, line: percent } = L.trust
  const twice = found.at(-1).amount
  const send = ({ job, ships, each }) => ({ name: jobs[job].name, does: [`Send ${ships} ships`, `Send ${ships}`], value: ships * each, plan: true, why: `Projected: ${ships} more ships at ${cr(each)} a week` })
  const decisions = [
    { name: 'Outer run', does: ['Close'], value: jobs.outer.net, why: 'Lost this week' },
    ...L.room.map(send),
    { name: 'Deep ice', does: ['Keep'], value: jobs.ice.net + L.supply.units * L.supply.price, why: `${cr(jobs.ice.net)}, and ${num(L.supply.units)} ${L.supply.item} for ${jobs.guests.name} at ${cr(L.supply.price)}` },
    { name: 'Vega', does: ['Close'], value: jobs.vega.net, was: { does: ['Keep'], value: jobs.vega.net + twice }, why: `Lost this week. On Sunday the books said it earned ${cr(jobs.vega.net + twice)}` },
    { name: 'Pipes', does: ['Buy'], value: pipes.make - pipes.buy, plan: true, why: `Projected: ${pipes.units} cost ${cr(pipes.make)} at home, ${cr(pipes.buy)} bought` },
  ]
  const missing = place => place.loose + sum(found.filter(find => find.place === place.id), find => find.amount)
  const booked = place => place.count + missing(place)
  const stake = d => Math.abs(d.value)
  const start = sum(places, missing)
  const stops = found.reduce((all, find) => [...all, all.at(-1) - find.amount], [start])
  const closest = Math.min(...decisions.map(stake)), least = 50000, most = 2200000
  const doubted = gap => decisions.filter(d => stake(d) <= gap)

  const flat = t => t
  const ease = t => t * t * (3 - 2 * t)
  const lerp = (a, b, t) => a + (b - a) * t
  const part = (t, from, to) => clamp((t - from) / (to - from), 0, 1)
  const blend = (a, b, t) => a.map((x, i) => lerp(x, b[i], t))
  const around = (middle, wide) => [middle - wide / 2, middle + wide / 2]
  const chance = n => Math.abs(Math.sin(n * 12.9898) * 43758.5453) % 1

  const hunt = step => {
    const at = part(step, 1, 2) * found.length, i = Math.min(found.length - 1, Math.floor(at))
    return { i: step > 1 ? i : -1, t: at - i }
  }
  const gapAt = s => {
    if (s.step > 2) return lerp(L.unexplained, s.gap, ease(part(s.step, 2.2, 2.9)))
    const { i, t } = hunt(s.step)
    return i < 0 ? start : lerp(stops[i], stops[i + 1], ease(part(t, 0.3, 0.82)))
  }
  const coverAt = (s, gap) => s.step < 1 ? start * part(s.step, 0.54, 0.98) : gap
  const asBooked = (d, gap, s) => {
    if (!d.was || s.step > 2) return d
    const value = d.was.value - clamp(stops.at(-2) - gap, 0, twice)
    return { ...d, value, does: value < 0 ? d.does : d.was.does }
  }
  const sure = (d, cover, s) => Number.isInteger(s.step) ? Number(stake(d) > cover) : part(stake(d) - cover, -60000, 90000)

  const phone = (w, step) => {
    const left = lerp(128, 88, ease(part(step, 0, 0.4))), board = 80, top = 74, first = 188, pitch = 56, foot = first + pitch * decisions.length, reach = w - 88 - board, k = (reach - 4) / start
    return {
      tall: true, w, h: foot, k, top, board, tab: 36, bar: 30, heap: 44, size: 15, reach: reach / k,
      field: [lerp(top, first, part(step, 1, 1.3)), foot], far: foot, knob: top + 74, ticks: [top + 30, top + 42],
      seat: i => top + (foot - top) / places.length * (i + 0.5), row: i => first + pitch * (i + 0.5), slip: i => [top + 2 + i * 27, top + 24 + i * 27],
      at: (across, money) => [left + money * k, across], money: ({ x }) => (x - left) / k,
    }
  }
  const desk = (w, step, big) => {
    const side = big ? 236 : 166, top = 84, ground = top + 322, k = 322 / start, col = (w - side - 14) / decisions.length, knob = w - side + 24
    return {
      w, h: ground + 50, k, ground, big, board: Math.min(146, col - 6), tab: 40, bar: Math.min(76, col * 0.52), heap: Math.min(150, w / places.length - 18), size: big ? 17 : 15, reach: (ground - 48) / k,
      field: [0, lerp(w, knob, part(step, 2.1, 2.5))], far: 0, knob, ticks: [knob + 30, knob + 44],
      seat: i => w / places.length * (i + 0.5), row: i => col * (i + 0.5), slip: () => [w - side + 1, w - 1],
      at: (across, money) => [across, ground - money * k], money: ({ y }) => (ground - y) / k,
    }
  }
  const plan = (v, step) => v.w < 680 ? phone(v.w, step) : desk(v.w, step, v.wide)
  const slab = (p, [a, b], from, to) => {
    const [x0, y0] = p.at(a, from), [x1, y1] = p.at(b, to)
    return [x0, Math.min(y0, y1), x1 - x0, Math.abs(y1 - y0)]
  }

  const torn = (seed, count) => {
    const sizes = range(count + seed % 3).map(i => 0.12 + chance(seed * 7.31 + i * 3.17) ** 1.6), gaps = sizes.map((_, i) => 0.18 + chance(seed * 5.13 + i * 1.93) ** 2)
    const all = sum(sizes), air = sum(gaps) + chance(seed * 2.77) * 0.8
    let whole = 0, loose = 0
    return sizes.map((size, i) => {
      const from = whole, away = loose += gaps[i] / air * 0.2
      return { whole: [from, whole += size / all], loose: [away, loose += size / all * 0.8], far: chance(seed * 3.7 + i * 1.3) > 0.55 }
    })
  }

  const grain = 50000
  const layers = [
    ...places.filter(place => place.loose).toReversed().map(place => ({ place: place.id, amount: place.loose, find: -1 })),
    ...found.map((find, i) => ({ place: find.place, amount: find.amount, find: i })).toReversed(),
  ]
  const bands = (() => {
    const held = Object.fromEntries(places.map(place => [place.id, missing(place) - place.loose]))
    const under = layers.map(layer => layer.find < 0 ? held[layer.place] : held[layer.place] -= layer.amount)
    let from = 0
    return layers.flatMap((layer, l) => {
      const n = Math.max(1, Math.round(layer.amount / grain)), size = layer.amount / n, seat = places.findIndex(place => place.id === layer.place)
      return range(n).map(i => ({ find: layer.find, seat, late: (n - 1 - i) / n, size, at: under[l] + (i + 0.5) * size, from: (from += size) - size }))
    }).map((band, i) => ({ ...band, strokes: torn(i + 3, 5) }))
  })()

  const plain = [{ whole: [0, 1], loose: [0, 1], far: false }]
  const brush = (k, fade, depth) => {
    const paths = {}
    const add = (strokes, [a, b], y, wide, loose, [low, high] = [a, b]) => (loose ? strokes : plain).forEach((stroke, i) => {
      const thick = Math.min(wide, high - low), key = `${thick.toFixed(1)}${stroke.far ? '-far' : ''}`, join = 2 * part(loose, 0, 0.15) - 1
      const [from, to] = blend(stroke.whole, stroke.loose, loose).map(x => lerp(a, b, x))
      const head = Math.max(from + thick / 2 * (i ? join : 1), low + thick / 2), tail = Math.min(to - thick / 2 * (i < strokes.length - 1 ? join : 1), high - thick / 2)
      if (thick > 0.4 && tail >= head) paths[key] = `${paths[key] ?? ''}M${head.toFixed(1)} ${y.toFixed(1)}h${(tail - head + 0.1).toFixed(1)}`
    })
    const paint = tone => Object.entries(paths).map(([key, d]) => G.shape(d, { line: tone, size: parseFloat(key), fade: tone === 'soft' && key.endsWith('far') ? depth : 1, k: `${tone}-${key}` }))
    return { add, all: () => G.group([paint('ground'), G.group(paint('soft'), { fade })], { k }) }
  }

  const layered = (p, s, gap, real, guessed) => {
    const { i: hunting, t: now } = hunt(s.step), thick = 0.6 * p.k, y = money => p.at(0, money)[1]
    for (const band of bands) {
      const rise = 0.34 + band.from / start * 0.44, t = s.step < 1 ? ease(part(s.step, rise, rise + 0.22)) : 1, size = s.step > 2 ? clamp(gap - band.from, 0, band.size) : band.size
      const lifted = band.find < 0 || hunting < band.find ? 0 : hunting > band.find ? 1 : ease(part(now, 0.27 + band.late * 0.3, 0.55 + band.late * 0.3))
      const spread = blend(blend(around(p.seat(band.seat), p.heap), p.field, t), band.find < 0 ? p.field : p.slip(), lifted)
      if (lifted < 1) real.add(band.strokes, spread, y(lerp(band.at, band.from + size / 2, t)), size * thick, t * (1 - lifted))
    }
    if (s.step > 2) for (const i of range(Math.ceil(Math.max(0, gap - L.unexplained) / grain))) {
      const from = L.unexplained + i * grain, size = Math.min(grain, gap - from)
      guessed.add(torn(i + 40, 5), p.field, y(from + size / 2), size * thick, 1)
    }
  }

  const lined = (p, s, gap, real, guessed) => {
    const pitch = 7, tall = (p.h - p.top) / places.length, full = start * p.k, [left] = p.at(0, 0)
    for (const r of range(Math.floor((p.h - p.top) / pitch))) {
      const y = p.top + (r + 0.5) * pitch, i = Math.min(places.length - 1, Math.floor((r + 0.5) * pitch / tall)), off = Math.abs(y - p.seat(i)), strokes = torn(r + 5, 2)
      const t = s.step < 1 ? ease(clamp(part(s.step, 0.34, 1) * 1.6 - off / tall * 1.2, 0, 1)) : 1, own = off < p.heap / 2 ? missing(places[i]) * p.k : 0
      const spread = blend([0, own], [-0.06 * full, 1.06 * full], t).map(x => left + x), edge = lerp(own, gap * p.k, t), now = s.step > 2 ? Math.min(edge, L.unexplained * p.k) : edge
      if (y < p.field[0]) continue
      real.add(strokes, spread, y, 4, t, [left, left + now])
      if (edge > now) guessed.add(strokes, spread, y, 4, t, [left + now, left + edge])
    }
  }

  const mist = (p, s, gap) => {
    const spread = part(s.step, 0.3, 1), depth = lerp(1, 0.55, spread), real = brush('mist', lerp(0.72, 0.42, spread), depth), guessed = brush('guess', 0.26, depth), fill = p.tall ? lined : layered
    fill(p, s, gap, real, guessed)
    return [guessed.all(), real.all()]
  }

  const veil = (p, s, cover) => G.box(...slab(p, p.field, 0, cover), { fill: 'ground', fade: 0.4 * part(s.step, 0.3, 0.6) })

  const post = (p, d, i, grow) => {
    const box = slab(p, around(p.row(i), p.bar), 0, Math.min(stake(d), p.reach) * grow), [x, y, wide, high] = box
    const cut = stake(d) > p.reach && grow === 1 && (p.tall ? `M${x + wide - 12} ${y - 4}l-10 ${high + 8}` : `M${x - 6} ${y + 30}l${wide + 12} -14`)
    return [
      d.plan ? [G.box(...box, { fill: 'trade', fade: 0.42 }), G.box(x + 1, y + 1, wide - 2, high - 2, { fill: 'none', line: 'trade', size: 2 })] : G.box(...box, { fill: d.value < 0 ? 'short' : 'trade' }),
      cut && G.shape(cut, { line: 'ground', size: 7, cap: 'butt' }),
    ]
  }

  const board = (p, d, i, s, cover, grow) => {
    const t = sure(d, cover, s), turn = Math.max(0.04, Math.abs(1 - 2 * t)), look = { size: p.size, weight: 700, at: 'middle', mid: true }
    const said = G.fit(d.does.map(text => `${text}?`), p.board - 10, p.size, 700), w = p.tall ? p.board : clamp(G.width(said, p.size, 700) + 26, p.bar + 16, p.board)
    const [x, y] = p.at(p.row(i), Math.min(stake(d), p.reach) * grow), half = p.tab / 2, middle = p.tall ? [x + w / 2, y] : [x, y - half], was = part(s.step, 1.94, 1.98) * (1 - part(s.step, 2, 2.2))
    return [
      h`<g data-k="board-${i}" transform="translate(${middle.join(' ')}) scale(1 ${turn})">${t > 0.5
        ? [G.box(-w / 2, -half, w, p.tab, { r: 4, fill: 'sign' }), G.rule(-w / 2, 5.5 - half, w / 2, 5.5 - half, { tone: 'sign-ink', size: 1.5 }), G.text(0, 4, said.slice(0, -1), { ...look, tone: 'sign-ink' })]
        : [G.box(1 - w / 2, 1 - half, w - 2, p.tab - 2, { r: 4, fill: 'ground', line: 'soft', size: 2, dash: '5 4' }), G.text(0, 2, said, { ...look, tone: 'soft' })]}</g>`,
      d.was && was > 0 && G.text(middle[0] + (p.tall ? w / 2 + 9 : 0), middle[1] - (p.tall ? 0 : half + 9), `was ${d.was.does[0]}`, { size: 15, weight: 600, tone: 'soft', mid: p.tall, at: p.tall ? 'start' : 'middle', fade: was }),
    ]
  }

  const tag = (p, across, name, said, tone) => {
    const [x, y, at] = p.tall ? [0, across - 3, 'start'] : [across, p.ground + 23, 'middle']
    return [G.text(x, y, name, { size: p.big ? 18 : 15, weight: 800, at }), G.text(x, y + (p.big ? 20 : 18), said, { size: p.big ? 17 : p.tall ? 15 : 14, at, tone })]
  }

  const heaps = (p, s) => {
    const fade = 1 - part(s.step, 0, 0.12)
    return fade > 0 && G.group(places.map((place, i) => {
      const lost = `${num(missing(place) / 100)} missing`, [x, y] = p.at(p.seat(i), missing(place))
      return [
        tag(p, p.seat(i), place.name, `${num(place.count / 100)} counted`),
        p.tall ? G.text(x + 10, y, lost, { size: 16, weight: 800, mid: true }) : G.text(x, y - 11, lost, { size: p.big ? 18 : 16, weight: 800, at: 'middle' }),
      ]
    }), { fade, k: 'heaps' })
  }

  const stub = (find, [x, y, wide, high], fade, rest, end) => {
    const said = [find.name, find.brief].filter(Boolean).map(name => `${name} ${num(find.amount / 100)}`), before = rest - 8 > G.width(said[0], 15, 700)
    return [
      G.ticket(x + 1, y, wide - 2, high, { notch: Math.min(4, high / 5) }),
      G.text(before ? x - 8 : x + wide + 8, y + high / 2, said, { size: 15, weight: 700, mid: true, at: before ? 'end' : 'start', fade, room: before ? rest - 8 : end - x - wide - 8 }),
    ]
  }
  const ticket = (big, find, [x, y, wide, high], fade) => {
    const value = num(find.amount / 100), thin = high < 60, roomy = big && !thin, tear = big ? 46 : 30, from = x + tear + (big ? 11 : 9), mid = y + high / 2, name = { size: roomy ? 16 : 14, weight: 700 }
    return [
      G.ticket(x, y + 1.5, wide, high - 3, { notch: Math.min(6, high / 4), tear }),
      G.group([
        G.icon(find.icon, x + tear / 2 + 3, mid, roomy ? 26 : 17),
        thin ? [G.text(from, mid, [find.name, 'Docking'], { ...name, mid: true, room: wide - tear - 70 }), G.text(x + wide - 13, mid, value, { mid: true, at: 'end' })]
          : [G.text(from, mid - 4, find.name, name), G.text(from, mid + 16, value, { size: 16 })],
      ], { fade }),
    ]
  }
  const receipts = (p, s) => {
    const fade = 1 - part(s.step, 2, 2.2), { i: hunting, t } = hunt(Math.min(2, s.step))
    return fade > 0 && G.group(found.slice(0, hunting + 1).map((find, i) => {
      const grown = i < hunting ? 1 : ease(part(t, 0, 0.2)), told = i < hunting ? 1 : part(t, 0.12, 0.26), box = slab(p, p.slip(i), stops[i] - find.amount * grown, stops[i])
      return grown > 0.3 && G.group(p.tall ? stub(find, box, told, p.at(0, stops[i + 1])[0], p.w) : ticket(p.big, find, box, told), { k: `slip-${i}` })
    }), { fade, k: 'receipts' })
  }

  const handle = (p, s, gap) => {
    const fade = part(s.step, 2.6, 3), knob = p.at(p.knob, gap), ink = { tone: 'ink', size: 2 }
    return fade > 0 && G.group([
      G.rule(...p.at(p.far, gap), ...knob, ink),
      [[percent, '1% of sales'], [L.unexplained, 'today']].map(([money, text], i) => {
        const [[x0, y0], [x1, y1]] = p.ticks.map(across => p.at(across, money))
        return [G.rule(x0, y0, x1, y1, ink), p.tall ? G.text(x0 + (i ? 4 : -4), y0 - 7, text, { weight: 700, at: i ? 'end' : 'start' }) : G.text(x1 + 8, y1, text, { size: 16, weight: 700, mid: true })]
      }),
      G.knob(...knob, { way: p.tall ? 'h' : 'v', grab: 'gap', label: 'Missing money', said: whole(gap), now: Math.round(gap / 100), low: least / 100, high: most / 100 }),
    ], { fade, k: 'handle' })
  }

  const whole = money => cr(G.snap(money, 100))
  const share = gap => `${(gap / L.kinds.sales * 100).toFixed(1).replace('.0', '')}% of sales`
  const total = (p, s, gap) => {
    const size = p.tall ? 40 : p.big ? 60 : 44, x = p.tall ? 0 : p.w, at = p.tall ? 'start' : 'end'
    const note = s.step <= 1 ? 'missing' : s.step < 2 ? 'still missing' : s.step < 2.2 ? 'left after these receipts' : gap === L.unexplained ? 'missing today' : `if ${share(gap)} were missing`
    return [G.text(x, size * 0.86, whole(gap), { size, weight: 800, at }), G.text(x, size * 0.86 + 24, note, { size: p.tall ? 16 : 17, weight: 600, at })]
  }

  const often = gap => word(Math.floor(stake(decisions[0]) / gap)), tally = n => `${word(n)} decision${n > 1 ? 's' : ''}`
  const look = (gap, then) => {
    const lost = doubted(gap)
    return { state: 'unknown', word: 'Look first', figure: whole(sum(lost, stake)), note: `${G.capital(tally(lost.length))} worth that much could still turn. ${then}` }
  }
  const stop = gap => ({ state: 'holds', word: 'Stop looking', figure: whole(gap), note: `Too little to turn a sign. Write it down as unexplained and act on all ${word(decisions.length)}.` })
  const verdict = gap => doubted(gap).length ? look(gap, `Stop below ${whole(closest)}.`) : stop(gap)
  const tried = gap => {
    const lost = doubted(gap)
    if (gap === percent) return `1% sounds careful and leaves ${tally(lost.length)} in doubt. Outer run could stand ${often(gap)} times as much. ${pale}`
    return `${gap === L.unexplained ? 'Today’s gap' : whole(gap)} is ${share(gap)}. ${lost.length ? `It could turn ${G.list(lost.map(d => d.name))}.` : 'It is smaller than every number here, so it turns nothing.'} ${pale}`
  }
  const counted = sum(places, place => place.count), books = counted + start, pale = 'Pale bars are projected.'
  const scenes = [
    () => ({
      say: `On Sunday night everything was counted. The books say ${whole(books)}, the shelves and wallets hold ${num(counted / 100)}.`,
      sign: { state: 'unknown', word: 'Is that a lot?', figure: `${Math.round(start / books * 100)}%`, note: 'Of everything in the books. It depends on what you have to decide today.' },
    }),
    () => ({ say: `Every sign stands on a number. The missing money could belong to any of them, for better or worse. ${pale}`, sign: look(start, 'Outer run can close now.') }),
    () => ({
      say: `Receipts explain ${whole(start - L.unexplained)}. Vega’s sale was written down twice, so its gain was a loss. ${pale}`,
      sign: stop(L.unexplained),
    }),
    ({ gap }) => ({ say: tried(gap), sign: verdict(gap) }),
  ]
  const scene = s => scenes[Math.floor(s.step)](s)

  const rise = { set: { step: 1 }, ms: 3000, ease: flat }
  const search = [{ set: { step: 1.25 }, ms: 1900, ease: flat }, { set: { step: 1.75 }, ms: 2500, ease: flat }, { set: { step: 1.99 }, ms: 2600, ease: flat }, { set: { step: 2, gap: percent }, ms: 0 }]
  const travel = ({ step }, to) => {
    if (to === 1 && step < 1) return rise
    if (to === 2 && step < 2) return step < 1 ? [rise, ...search] : search
    return { set: { step: to, gap: percent }, ms: 1000 + 900 * Math.abs(to - step), ease: flat }
  }
  const settle = (money, k) => [L.unexplained, percent].find(mark => Math.abs(mark - money) * k < 5) ?? clamp(G.snap(money, 10000), least, most)

  const mended = sum(found.filter(find => !find.landed), find => find.amount), landed = sum(found.filter(find => find.landed), find => find.amount)
  const inDoubt = gap => `It leaves ${tally(doubted(gap).length)} in doubt, ${cr(sum(doubted(gap), stake))} together`
  const table = () => ({
    head: ['', 'In the books', 'Counted', 'Missing', 'What it is'],
    rows: [
      ...places.map(place => [place.name, cr(booked(place)), cr(place.count), cr(missing(place)), place.what]),
      ['Sunday night', cr(books), cr(counted), cr(start), inDoubt(start)],
      ...found.map(find => [find.name, find.landed ? '' : cr(-find.amount), find.landed ? cr(find.amount, { sign: true }) : '', cr(-find.amount), find.proof]),
      ['Monday 08:00', cr(books - mended), cr(counted + landed), cr(L.unexplained), 'Nobody can explain it. No decision turns'],
      ['1% of sales', '', '', cr(percent), `Sales were ${cr(L.kinds.sales)}. ${inDoubt(percent)}`],
      ['A decision could turn at', '', '', '', ''],
      ...decisions.map(d => [`${d.name}: ${d.does[0]}`, '', '', cr(stake(d)), d.why]),
    ],
  })

  G.figure('trust', {
    claim: 'A gap is fine until it could change your mind',
    rule: ['801', '203'],
    chip: () => ({ state: 'holds', figure: whole(L.unexplained), word: 'missing, safe to act anyway' }),
    state: { step: 0, gap: percent },
    rest: { step: 2, gap: L.unexplained },
    enter: () => [{ set: { step: 1 }, ms: 700 }, ...[travel({ step: 1 }, 2)].flat()],
    pick: { step: travel },
    grab: { gap: (now, point, arg, v) => { const p = plan(v, now.step); return { gap: settle(p.money(point), p.k) } } },
    nudge: { gap: (now, { by }) => ({ gap: clamp(G.snap(now.gap, 10000) + by * 10000, least, most) }) },
    draw(s, v) {
      const p = plan(v, s.step), gap = gapAt(s), cover = coverAt(s, gap), grow = ease(part(s.step, 0.06, 0.34)), shown = part(s.step, 0.14, 0.34)
      const each = make => decisions.map((d, i) => make(asBooked(d, gap, s), i))
      return { h: p.h, body: [
        grow > 0 && each((d, i) => post(p, d, i, grow)),
        veil(p, s, cover), mist(p, s, gap),
        !p.tall && G.rule(0, p.ground, p.w, p.ground, { tone: 'ink', size: 2 }),
        heaps(p, s), receipts(p, s), handle(p, s, gap),
        shown > 0 && G.group([
          each((d, i) => board(p, d, i, s, cover, grow)),
          each((d, i) => tag(p, p.row(i), d.name, num(d.value / 100, { sign: true }), d.value < 0 ? 'short' : 'ink')),
        ], { fade: shown, k: 'signs' }),
        total(p, s, gap),
      ] }
    },
    controls: [{ kind: 'steps', key: 'step', label: 'From a count to a decision', names: ['The count', 'What hangs on it', 'Find the receipts', 'Is 1% fine?'] }],
    say: s => scene(s).say,
    sign: s => scene(s).sign,
    table,
  })
}
