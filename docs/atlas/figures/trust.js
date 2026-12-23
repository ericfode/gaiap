{
  const { G } = globalThis
  const { h, cr, num, clamp, range, sum, word, lantern: L } = G

  const jobs = Object.fromEntries(L.jobs.map(job => [job.id, job]))
  const posted = (id, place, name) => Math.abs(G.steps(jobs[id]).find(step => step.place === place && step.name === name).total)
  const cash = L.wallet.opening + sum(L.wallet.laps), purses = L.ships * 12500
  const made = jobs.exchange.trips * 10, fuel = 320, ore = posted('exchange', 'Quarry', 'Ore') / made / 3, plate = ore * 3 + posted('exchange', 'Foundry', 'Works') / made
  const here = { plates: 230, ore: 1500 }, gone = { plates: 270, fuel: 180, ore: 40 }
  const landings = 190, landing = posted('freight', 'Kestrel', 'Docking') / jobs.freight.trips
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
    all: sum(L.jobs, job => job.back + job.out + job.wrecks) + L.unexplained,
  }

  const { places, found, all } = L.trust, percent = Math.round(all / 100)
  const twice = found.at(-1).amount
  const closing = job => ({
    does: 'Close', thing: job.name, value: job.net, why: 'Lost this week',
    ...(job === jobs.vega && { was: { does: 'Keep', value: job.net + twice }, why: `Lost this week. On Sunday the books said it earned ${cr(job.net + twice)}` }),
  })
  const planned = id => {
    const { does: whole, why, gain, each } = G.figures[id].order(), [, does, thing] = whole.match(/^(\S+(?: out)?) (.+?)(?:,| to |$)/)
    return { does, thing, value: gain, plan: true, why: `${whole}. Projected, ${each}. ${why}` }
  }
  const stake = d => Math.abs(d.value)
  const orders = [
    ...L.close.map(id => closing(jobs[id])),
    { does: 'Keep', thing: jobs.ice.name, value: jobs.ice.net + L.supply.units * L.supply.price, why: `${cr(jobs.ice.net)}, and ${num(L.supply.units)} ${L.supply.item} for ${jobs.guests.name} at ${cr(L.supply.price)}` },
    ...G.orders.filter(id => id !== 'job-outer').map(planned),
  ].toSorted((a, b) => stake(b) - stake(a))
  const missing = place => place.loose + sum(found.filter(find => find.place === place.id), find => find.amount)
  const booked = place => place.count + missing(place)
  const start = sum(places, missing)
  const stops = found.reduce((all, find) => [...all, all.at(-1) - find.amount], [start])
  const least = 50000, most = Math.floor(start / 10000) * 10000
  const doubted = gap => orders.filter(d => stake(d) <= gap)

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
    if (s.step >= 2) return s.gap
    const { i, t } = hunt(s.step)
    return i < 0 ? start : lerp(stops[i], stops[i + 1], ease(part(t, 0.3, 0.82)))
  }
  const coverAt = (s, gap) => s.step < 1 ? start * part(s.step, 0.54, 0.98) : gap
  const asBooked = (d, gap, s) => {
    if (!d.was || s.step >= 2) return d
    const value = d.was.value - clamp(stops.at(-2) - gap, 0, twice)
    return { ...d, value, does: value < 0 ? d.does : d.was.does }
  }
  const sure = (d, cover, s) => Number.isInteger(s.step) ? Number(stake(d) > cover) : part(stake(d) - cover, -60000, 90000)

  const phone = (w, step) => {
    const left = lerp(128, 92, ease(part(step, 0, 0.4))), board = 88, top = 56, first = 200, pitch = 42, foot = first + pitch * orders.length, reach = w - left - board, k = (reach - 4) / start
    return {
      tall: true, w, h: foot, k, top, board, tab: 32, bar: 26, heap: 44, size: 15, reach: reach / k, room: left - 6,
      field: [lerp(top, first, part(step, 1, 1.3)), foot], far: foot, knob: top + 132, ticks: [top + 107, top + 114],
      seat: i => top + (foot - top) / places.length * (i + 0.5), row: i => first + pitch * (i + 0.5), slip: i => [top + i * 21, top + 18 + i * 21],
      at: (across, money) => [left + money * k, across], money: ({ x }) => (x - left) / k,
    }
  }
  const desk = (w, big) => {
    const side = big ? 236 : 176, lane = big ? 156 : 148, top = big ? 78 : 84, ground = top + (big ? 256 : 322), k = (ground - top) / start, col = (w - side - lane) / orders.length, knob = w - side - lane + 20
    return {
      w, h: ground + 50, k, ground, big, board: Math.min(146, col - 6), tab: 40, bar: Math.min(76, col * 0.52), heap: Math.min(150, w / places.length - 18), size: big ? 17 : 15, reach: (ground - 48) / k,
      field: [0, w], far: 0, knob, ticks: [knob + 25, knob + 35], room: col - 6,
      seat: i => w / places.length * (i + 0.5), row: i => col * (i + 0.5), slip: () => [w - side + 1, w - 1],
      at: (across, money) => [across, ground - money * k], money: ({ y }) => (ground - y) / k,
    }
  }
  const plan = (v, step) => v.w < 860 ? phone(v.w, step) : desk(v.w, v.w >= 1060)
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
      const rise = 0.34 + band.from / start * 0.44, t = s.step < 1 ? ease(part(s.step, rise, rise + 0.22)) : 1, size = s.step < 2 ? band.size : clamp(gap - band.from, 0, band.size)
      const lifted = band.find < 0 || hunting < band.find ? 0 : hunting > band.find ? 1 : ease(part(now, 0.27 + band.late * 0.3, 0.55 + band.late * 0.3))
      const spread = blend(blend(around(p.seat(band.seat), p.heap), p.field, t), band.find < 0 ? p.field : p.slip(), lifted)
      if (lifted < 1) real.add(band.strokes, spread, y(lerp(band.at, band.from + size / 2, t)), size * thick, t * (1 - lifted))
    }
    if (s.step >= 2) for (const i of range(Math.ceil(Math.max(0, gap - L.unexplained) / grain))) {
      const from = L.unexplained + i * grain, size = Math.min(grain, gap - from)
      guessed.add(torn(i + 40, 5), [0, p.knob], y(from + size / 2), size * thick, 1)
    }
  }

  const lined = (p, s, gap, real, guessed) => {
    const pitch = 7, tall = (p.h - p.top) / places.length, full = start * p.k, [left] = p.at(0, 0)
    for (const r of range(Math.floor((p.h - p.top) / pitch))) {
      const y = p.top + (r + 0.5) * pitch, i = Math.min(places.length - 1, Math.floor((r + 0.5) * pitch / tall)), off = Math.abs(y - p.seat(i)), strokes = torn(r + 5, 2)
      const t = s.step < 1 ? ease(clamp(part(s.step, 0.34, 1) * 1.6 - off / tall * 1.2, 0, 1)) : 1, own = off < p.heap / 2 ? missing(places[i]) * p.k : 0
      const spread = blend([0, own], [-0.06 * full, 1.06 * full], t).map(x => left + x), edge = lerp(own, gap * p.k, t), now = s.step < 2 ? edge : Math.min(edge, L.unexplained * p.k)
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

  const board = (p, d, i, s, gap, cover, grow) => {
    const t = sure(d, cover, s), turn = Math.max(0.04, Math.abs(1 - 2 * t)), look = { size: p.size, weight: 700, at: 'middle', mid: true }
    const w = p.tall ? p.board : clamp(G.width(`${d.does}?`, p.size, 700) + 22, p.bar + 16, p.board)
    const [x, y] = p.at(p.row(i), Math.min(stake(d), p.reach) * grow), half = p.tab / 2, middle = p.tall ? [x + w / 2, y] : [x, y - half], was = gap === L.unexplained || s.step < 2 ? part(s.step, 1.94, 1.98) : 0
    return [
      h`<g data-k="board-${i}" transform="translate(${middle.join(' ')}) scale(1 ${turn})">${t > 0.5
        ? [G.box(-w / 2, -half, w, p.tab, { r: 4, fill: 'sign' }), G.rule(-w / 2, 5.5 - half, w / 2, 5.5 - half, { tone: 'sign-ink', size: 1.5 }), G.text(0, 4, d.does, { ...look, tone: 'sign-ink' })]
        : [G.box(1 - w / 2, 1 - half, w - 2, p.tab - 2, { r: 4, fill: 'ground', line: 'soft', size: 2, dash: '5 4' }), G.text(0, 2, `${d.does}?`, { ...look, tone: 'soft' })]}</g>`,
      d.was && was > 0 && G.text(middle[0] + (p.tall ? w / 2 + 9 : 0), middle[1] - (p.tall ? 0 : half + 9), `was ${d.was.does}`, { size: 15, weight: 600, tone: 'soft', mid: p.tall, at: p.tall ? 'start' : 'middle', fade: was }),
    ]
  }

  const tag = (p, across, name, said, tone, room) => {
    const [x, y, at] = p.tall ? [0, across - 3, 'start'] : [across, p.ground + 23, 'middle']
    return [G.text(x, y, name, { size: p.big ? 17 : 15, weight: 800, at, room }), G.text(x, y + (p.big ? 20 : 18), said, { size: p.big ? 17 : 15, at, tone })]
  }
  const named = d => [d.thing.replace('the ', ''), d.thing.split(' ').at(-1)].map(G.capital)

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
    const { i: hunting, t } = hunt(s.step)
    return G.group(found.slice(0, hunting + 1).map((find, i) => {
      const grown = i < hunting ? 1 : ease(part(t, 0, 0.2)), told = i < hunting ? 1 : part(t, 0.12, 0.26), box = slab(p, p.slip(i), stops[i] - find.amount * grown, stops[i])
      return grown > 0.3 && G.group(p.tall ? stub(find, box, told, p.at(0, stops[i + 1])[0], p.w) : ticket(p.big, find, box, told), { k: `slip-${i}` })
    }), { k: 'receipts' })
  }

  const mark = (p, money, text, at) => {
    const [[x0, y0], [x1, y1]] = p.ticks.map(across => p.at(across, money))
    return [G.rule(x0, y0, x1, y1, { tone: 'ink', size: 2 }), p.tall ? G.text(x0 + (at === 'end' ? 4 : -4), y0 - 6, text, { weight: 700, at }) : G.text(x1 + 6, y1, text, { size: p.size - (p.big ? 1 : 0), weight: 700, mid: true, halo: true })]
  }
  const handle = (p, s, gap) => {
    const fade = part(s.step, 1.94, 2), knob = p.at(p.knob, gap), [x, y] = p.tall ? [knob[0] + 26, p.knob] : [p.ticks[0], p.ground - 56], still = gap === L.unexplained
    return fade > 0 && !G.bare && G.group([
      G.rule(...p.at(p.far, gap), ...knob, { tone: 'ink', size: 2 }),
      mark(p, percent, '1%', 'start'),
      still ? G.text(x, y, p.tall ? 'What if more were missing?' : 'What if more\nwere missing?', { mid: true, tone: 'soft' }) : mark(p, L.unexplained, 'today', 'end'),
      G.knob(...knob, { r: p.tall ? 16 : 18, way: p.tall ? 'h' : 'v', grab: 'gap', label: 'Missing money', said: whole(gap), now: Math.round(gap / 100), low: least / 100, high: most / 100 }),
    ], { fade, k: 'handle' })
  }

  const whole = money => cr(G.snap(money, 100))
  const share = gap => `${(gap / all * 100).toFixed(1).replace('.0', '')}% of all`
  const total = (p, s, gap) => {
    const size = p.tall ? 40 : p.big ? 56 : 44, said = whole(gap)
    const note = s.step <= 1 ? ['missing on', 'Sunday night'] : s.step < 2 ? ['still', 'missing'] : gap === L.unexplained ? ['left after', 'these receipts'] : [`if ${share(gap)}`, 'were missing']
    return p.tall
      ? [G.text(0, 34, said, { size, weight: 800 }), G.text(G.width(said, size, 800) + 12, 25, note.join('\n'), { weight: 600, mid: true })]
      : [G.text(p.w, size * 0.84, said, { size, weight: 800, at: 'end' }), G.text(p.w, size * 0.84 + 21, note.join(' '), { size: 17, weight: 600, at: 'end' })]
  }

  const phrase = d => `${d.does.toLowerCase()} ${d.thing}`, tally = n => G.count(n, 'decision').replace(num(n), word(n))
  const pale = 'Pale bars are projected.', limit = Math.floor(stake(orders.at(-1)) / 100) * 100
  const look = (gap, note) => ({ state: 'unknown', word: 'Look first', figure: `${doubted(gap).length} of ${orders.length}`, note })
  const stop = gap => ({ state: 'holds', word: 'Stop looking', figure: whole(gap), note: `Only ${(L.unexplained / all * 100).toFixed(2)}% of all that moved. Give all ${word(G.orders.length)} orders.` })
  const verdict = gap => doubted(gap).length ? look(gap, `The smallest decision is about ${cr(limit)}. Look until less is missing.`) : stop(gap)
  const tried = gap => {
    const first = doubted(gap).toReversed().map(phrase), n = first.length, some = G.list(n > 2 ? [...first.slice(0, 2), `${word(n - 2)} more`] : first)
    if (gap === L.unexplained) return `${G.capital(word(found.length))} receipts explain ${whole(start - gap)}. Vega’s sale was written down twice, so its gain was a loss.`
    if (!n) return `If ${whole(gap)} were missing, every decision would still stand.`
    return `${gap === percent ? 'At 1% of all that moved the books still count as sound, but' : `At ${whole(gap)},`} ${tally(n)} could turn: ${some}.`
  }
  const counted = sum(places, place => place.count), books = counted + start
  const scenes = [
    () => ({
      say: `The books say ${whole(books)} in cash and goods. Sunday’s count found ${num(counted / 100)}. By Monday receipts explained ${num((start - L.unexplained) / 100)} of the gap.`,
      sign: { state: 'unknown', word: 'Is that a lot?', figure: `${Math.round(start / books * 100)}%`, note: 'Of the cash and goods in the books.' },
    }),
    () => ({ say: `The missing money could sit in any of these numbers, for better or worse. ${pale}`, sign: look(start, `${G.capital(tally(doubted(start).length))} are smaller than the gap. The other ${word(orders.length - doubted(start).length)} can go.`) }),
    ({ gap }) => ({ say: `${tried(gap)} ${pale}`, sign: verdict(gap) }),
  ]
  const scene = s => scenes[Math.floor(s.step)](s)

  const travel = ({ step, gap }, to) => [
    ...(gap === L.unexplained ? [] : [{ set: { gap: L.unexplained }, ms: 400 }]),
    { set: { step: to }, ms: (to > step ? 3200 : 1100) * Math.abs(to - step), ease: flat },
  ]
  const settle = (money, k) => [L.unexplained, percent].find(mark => Math.abs(mark - money) * k < 5) ?? clamp(G.snap(money, 10000), least, most)

  const mended = sum(found.filter(find => !find.landed), find => find.amount), landed = sum(found.filter(find => find.landed), find => find.amount)
  const inDoubt = gap => `It leaves ${tally(doubted(gap).length)} in doubt`
  const table = () => ({
    head: ['', 'In the books', 'Counted', 'Missing', 'What it is'],
    rows: [
      ...places.map(place => [place.name, cr(booked(place)), cr(place.count), cr(missing(place)), place.what]),
      ['Sunday night', cr(books), cr(counted), cr(start), `${Math.round(start / books * 100)}% of the cash and goods in the books. ${inDoubt(start)}`],
      ...found.map(find => [find.name, find.landed ? '' : cr(-find.amount), find.landed ? cr(find.amount, { sign: true }) : '', cr(-find.amount), find.proof]),
      ['Monday 08:00', cr(books - mended), cr(counted + landed), cr(L.unexplained), `Nobody can explain it. ${inDoubt(L.unexplained)}`],
      ['1% of all that moved', '', '', cr(percent), `${cr(all)} came in or went out. ${inDoubt(percent)}`],
      ['A decision could turn at', '', '', '', ''],
      ...orders.map(d => [G.capital(phrase(d)), '', '', cr(stake(d)), d.why]),
    ],
  })

  G.figure('trust', {
    claim: `${whole(L.unexplained)} is missing, too little to change any order`,
    rule: ['805', '203'],
    chip: () => ({ state: 'holds', figure: whole(L.unexplained), word: 'missing, safe to act anyway' }),
    state: { step: 0, gap: L.unexplained },
    rest: { step: 2 },
    enter: () => G.walk(1, 2, 2300),
    pick: { step: travel },
    grab: {
      gap: (now, point, arg, v) => {
        const p = plan(v, now.step)
        return { gap: settle(p.money(point), p.k) }
      },
    },
    nudge: { gap: (now, { by }) => ({ gap: clamp(G.snap(now.gap, 10000) + by * 10000, least, most) }) },
    draw(s, v) {
      const p = plan(v, s.step), gap = gapAt(s), cover = coverAt(s, gap), grow = ease(part(s.step, 0.06, 0.34)), shown = part(s.step, 0.14, 0.34)
      const each = make => orders.map((d, i) => make(asBooked(d, gap, s), i))
      return { h: p.h, body: [
        grow > 0 && each((d, i) => post(p, d, i, grow)),
        veil(p, s, cover), mist(p, s, gap),
        !p.tall && G.rule(0, p.ground, p.w, p.ground, { tone: 'ink', size: 2 }),
        heaps(p, s), receipts(p, s), handle(p, s, gap),
        shown > 0 && G.group([
          each((d, i) => board(p, d, i, s, gap, cover, grow)),
          each((d, i) => tag(p, p.row(i), named(d), num(d.value / 100, { sign: true }), d.value < 0 ? 'short' : 'ink', p.room)),
        ], { fade: shown, k: 'signs' }),
        total(p, s, gap),
      ] }
    },
    controls: [{ kind: 'steps', key: 'step', label: 'From a count to a decision', names: ['The count', 'What hangs on it', 'Find the receipts'] }],
    say: s => scene(s).say,
    sign: s => scene(s).sign,
    table,
  })
}
