{
  const { G } = globalThis
  const { cr, num, count, clamp, mix, range, sum, snap, lantern: L } = G

  const jobs = Object.fromEntries(L.jobs.map(job => [job.id, job]))
  const booked = (id, name) => Math.abs(G.steps(jobs[id]).find(step => step.name === name).total)
  const each = (total, units) => Math.round(total / units)
  const hauled = { ore: jobs.exchange.trips * 30, plates: jobs.exchange.trips * 10, scrap: jobs.salvage.trips * 50, ice: jobs.ice.trips * 75 }
  const refining = booked('ice', 'Refining'), pressing = each(booked('exchange', 'Works'), hauled.plates)

  L.make = {
    goods: {
      ore: { one: 'ore', many: 'ore', paid: each(booked('exchange', 'Ore'), hauled.ore), price: each(booked('exchange', 'Ore'), hauled.ore) },
      scrap: { one: 'scrap', many: 'scrap', paid: each(jobs.salvage.out, hauled.scrap), price: each(booked('salvage', 'Scrap'), hauled.scrap) },
      ice: { one: 'ice', many: 'ice', paid: each(jobs.ice.out - refining, hauled.ice), price: each(booked('ice', 'Ice'), hauled.ice - L.supply.units) },
      food: { one: 'food', many: 'food', paid: 800, price: 800 },
      circuit: { one: 'circuit', paid: 4500, price: 4500 },
      water: { one: 'water', many: 'water', price: L.supply.price },
      ration: { one: 'ration', price: 1950 },
      plate: { one: 'plate', price: each(booked('exchange', 'Plate'), hauled.plates) },
      pipe: { one: 'pipe', price: 2900 },
      frame: { one: 'frame', price: 26200 },
      engine: { one: 'engine', price: 61000 },
      ship: { one: 'small ship', price: jobs.exchange.lost[0].value },
    },
    crafts: [
      { makes: 'plate', gives: 1, fee: pressing, takes: { ore: 3 } },
      { makes: 'plate', gives: 1, fee: pressing, takes: { scrap: 2 } },
      { makes: 'water', gives: 1, fee: each(refining, L.supply.units), takes: { ice: 1 } },
      { makes: 'ration', gives: 1, fee: 100, takes: { food: 1, water: 1 } },
      { makes: 'pipe', gives: 2, fee: 300, takes: { plate: 1 } },
      { makes: 'frame', gives: 1, fee: 1200, takes: { plate: 2, pipe: 2 } },
      { makes: 'engine', gives: 1, fee: 3000, takes: { frame: 1, circuit: 4 } },
      { makes: 'ship', gives: 1, fee: 50000, takes: { frame: 20, engine: 4, plate: 60 } },
    ],
    caution: 0.8,
    order: { good: 'pipe', units: 400 },
  }

  const { goods, crafts, caution, order } = L.make
  const one = good => goods[good].one
  const many = good => goods[good].many ?? `${one(good)}s`
  const title = good => G.capital(many(good))
  const some = (good, n) => count(n, one(good), many(good))
  const needs = (craft, times = 1) => Object.entries(craft.takes).map(([good, n]) => some(good, n * times))

  const maker = good => crafts.find(craft => craft.makes === good)
  const price = good => goods[good].price
  const careful = good => Math.round(price(good) * caution)
  const paid = good => goods[good].paid ?? floor(maker(good))
  const goesIn = (craft, worth = price) => craft.fee + sum(Object.entries(craft.takes), ([good, n]) => n * worth(good))
  const comesOut = (craft, worth = price) => craft.gives * worth(craft.makes)
  const floor = craft => goesIn(craft, paid) / craft.gives
  const share = (craft, worth = price, sold = price) => goesIn(craft, worth) / comesOut(craft, sold)

  const depth = good => maker(good) ? 1 + Math.max(...Object.keys(maker(good).takes).map(depth)) : 0
  const deeper = (a, b) => depth(b.makes) - depth(a.makes)
  const placed = new Set()
  const chain = craft => {
    placed.add(craft)
    const [before] = crafts.filter(other => other.makes in craft.takes && !placed.has(other)).toSorted(deeper)
    return [...before ? chain(before) : [], craft]
  }
  const chains = crafts.toSorted(deeper).flatMap(craft => placed.has(craft) ? [] : [chain(craft)])
  const row = chains.flat()

  const climb = craft => share(craft) - share(craft, paid)
  const highest = Math.max(...crafts.map(climb))
  const filled = (craft, t) => share(craft, paid) + Math.min(climb(craft), t * highest)
  const paying = t => crafts.filter(craft => filled(craft, t) < 1).length

  const bad = maker(order.good), sold = comesOut(bad), asPaid = goesIn(bad, paid), asSold = goesIn(bad)
  const [hinge, used] = Object.entries(bad.takes).toSorted((a, b) => b[1] * price(b[0]) - a[1] * price(a[0]))[0]
  const batches = order.units / bad.gives, buying = batches * sold
  const today = price(hinge), turn = today - (asSold - sold) / used, reach = Math.ceil(Math.abs(today - turn) / 500) * 500
  const least = Math.max(0, turn - reach), most = turn + reach
  const batchAt = at => asSold + used * (at - today)
  const saved = at => batches * batchAt(at) - buying
  const savedCarefully = batches * (goesIn(bad, careful) - comesOut(bad, careful))
  const units = some(bad.makes, order.units), turns = `turns at ${cr(turn)}`, input = needs(bad).length > 1 ? 'goods' : one(hinge)
  const load = (fee, times) => G.capital(G.list([...needs(bad).length > 2 ? ['goods'] : needs(bad, times), fee]))

  const across = 5, rows = 100 / across, tallest = Math.ceil(Math.max(...crafts.map(craft => share(craft))) * rows) / rows
  const coin = 100 * [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000].find(size => sold / size <= 8000)
  const columns = Math.max(2, bad.gives), high = sold / coin / columns

  const seats = (from, room, thick, wider) => {
    const gap = (room - row.length * thick) / (row.length - chains.length + wider * (chains.length - 1) || 1)
    let at = from
    return chains.flatMap((crafts, c) => crafts.map((craft, i) => {
      if (c + i) at += thick + gap * (i ? 1 : wider)
      return { craft, from: Math.round(at), mid: Math.round(at) + thick / 2, linked: i > 0 }
    }))
  }
  const apart = (list, size) => {
    const wide = seat => G.width(title(seat.craft.makes), size, 700)
    return list.every((seat, i) => !i || (wide(seat) + wide(list[i - 1])) / 2 + 8 <= seat.mid - list[i - 1].mid)
  }
  const upright = ({ w, wide: roomy }) => {
    const [gutter, left, big, size] = roomy ? [122, 180, 60, 17] : [98, 118, 44, 15], right = 54 + G.width(turns, size - 2)
    const unit = rows * Math.min(12, Math.floor(300 / tallest / rows)), base = 77 + Math.round(tallest * unit)
    const thick = across * Math.floor((w - gutter) / row.length * 0.13), last = row.at(-1)
    const over = Math.max(thick, ...[title(last.makes), ...needs(last)].map(text => G.width(text, size, 700))) - thick, list = seats(gutter, w - gutter - Math.round(over / 2), thick, 2.2)
    const wide = 2 * Math.round(w * 0.0875), from = Math.round(w * 0.336), to = from + wide + Math.round(w * 0.1)
    const room = w - left - right, slot = room / batches, pitch = slot < 2 ? slot : Math.floor(slot), long = pitch * batches, start = left + Math.round((room - long) / 2)
    return {
      tall: false, w, h: base + 104, way: -1, unit, base, line: base - unit, end: w, gutter, thick, big, size, seats: list, name: [17, 15, 14, 13].find(n => n <= size && apart(list, n)),
      open: { unit: high * Math.floor(unit / high), from, wide, to }, block: { from: start, pitch, to: start + long, end: start + long + 40 },
    }
  }
  const lying = ({ w }) => {
    const unit = rows * Math.floor((w - 70) / tallest / rows), thick = across * ([6, 5, 4].find(cell => 508 / row.length - cell * across >= 26) ?? 3)
    return {
      tall: true, w, h: 620, way: 1, unit, base: 30, line: 30 + unit, end: 620, thick, big: 40, size: 15, seats: seats(104, 508, thick, 1.3), name: 15,
      open: { unit: high * Math.floor(unit / high), from: 150, wide: 104, to: 404 }, block: { from: 134, pitch: 400 / batches, to: 534, end: 574 },
    }
  }
  const plan = v => {
    const p = v.w >= 640 && upright(v)
    return p?.name ? p : lying(v)
  }

  const ease = t => t * t * (3 - 2 * t)
  const during = (t, from, to) => clamp((t - from) / (to - from), 0, 1)
  const two = n => Math.round(n * 100) / 100
  const level = (p, f, unit = p.unit) => p.line + p.way * (f - 1) * unit
  const rect = (p, from, wide, low, top, unit) => {
    const a = level(p, low, unit), b = level(p, top, unit)
    return p.tall ? [a, from, b - a, wide] : [from, b, wide, a - b]
  }
  const cut = ([x, y, w, h], right, below) => `M${two(x)} ${two(y)}h${two(w - right)}v${two(h - below)}h${two(right - w)}z`
  const wall = (p, { from, wide, across, high, gap = 1, unit }, low, top) => range(Math.max(0, top - low), low).map(i => {
    const brick = wide / across, step = Math.floor(i / across)
    return cut(rect(p, from + i % across * brick, brick, step / high, (step + 1) / high, unit), gap, gap)
  }).join('')
  const bands = (fee, top, full) => [['soft', 0, fee], ['goods', fee, Math.min(top, full)], ['trade', top, full], ['short', full, top]]
  const tower = (p, craft, top, look) => bands(Math.round(craft.fee / comesOut(craft) * 100), top, 100)
    .map(([fill, low, up]) => G.shape(wall(p, { across, high: rows, ...look }, low, up), { fill }))

  const station = (p, { craft, from, mid }) => {
    const name = title(craft.makes), list = needs(craft), after = p.base + G.width(name, p.name, 700) + 8
    return p.tall ? [
      G.stop(10, mid, { r: 7, size: 3.5 }), G.text(p.base, from - 8, name, { size: p.name, weight: 700 }),
      G.text(after, from - 8, [list.join(', '), `${list[0]} and more`, list[0]], { size: 13, tone: 'soft', room: p.line - after - 6 }),
    ] : [
      G.stop(mid, p.base + 15, { r: 8, size: 4 }), G.text(mid, p.base + 46, name, { size: p.name, weight: 700, at: 'middle' }),
      (list.length > 3 ? [list[0], list[1], 'and more'] : list).map((need, n) => G.text(mid, p.base + 64 + n * 17, need, { size: Math.max(13, p.name - 2), at: 'middle', tone: 'soft' })),
    ]
  }
  const source = craft => `${some(craft.makes, craft.gives)} from ${G.list([...needs(craft), cr(craft.fee)])}`
  const about = craft => [source(craft), `One costs us ${cr(floor(craft))}`, `Cautious price ${cr(careful(craft.makes))}`, `Sells for ${cr(price(craft.makes))}`].map(line => `${line}.`).join('\n')
  const field = (p, s) => {
    const fade = 1 - during(s.step, 1, 1.3), spot = seat => p.tall ? [10, seat.mid] : [seat.mid, p.base + 15]
    return fade > 0 && G.group([
      p.seats.map((seat, i) => seat.linked && G.track([spot(p.seats[i - 1]), spot(seat)], { tone: 'goods', size: 7 })),
      p.seats.map(seat => {
        const { craft, from, mid } = seat, top = Math.round(filled(craft, s.step) * 100), end = Math.max(1, Math.ceil(top / across) / rows)
        const look = { weight: 800, tone: top > 100 ? 'short' : 'ink' }, added = num(100 - top, { sign: true })
        return G.group([
          G.box(...rect(p, from, p.thick, 0, end), { fill: 'transparent' }),
          (craft !== bad || s.step <= 1) && tower(p, craft, top, { from, wide: p.thick }),
          p.tall ? G.text(level(p, end) + 8, mid, added, { ...look, size: 17, mid: true }) : G.text(mid, level(p, end) - 11, added, { ...look, size: p.size + 3, at: 'middle' }),
          station(p, seat),
        ], { tip: about(craft) })
      }),
    ], { fade, k: 'field' })
  }

  const opened = s => during(s.step, 1.86, 2) * (1 - during(s.step, 2, 2.1))
  const key = (p, s) => {
    const early = 1 - during(s.step, 1, 1.2), fade = early || opened(s), size = p.size - 2, value = cr(early ? 10000 : sold)
    if (fade <= 0) return null
    const [craft] = row, fee = craft.fee / comesOut(craft), top = filled(craft, s.step), later = s.step > 0.5
    const beside = (f, text, weight) => G.text(0, level(p, f), text, { size, weight, mid: true, wrap: p.gutter - 14 })
    return G.group([
      p.tall ? G.text(p.line, p.seats[0].from - 28, `sells for ${value}`, { size: 14, weight: 700, at: 'middle' }) : G.text(0, p.line - 11, `Sells for ${value}`, { size, weight: 700 }),
      !p.tall && early > 0 && [
        beside((1 + top) / 2, 'added by the craft'), beside(fee / 2, 'fee'),
        beside((fee + top) / 2, `goods in, at what ${later ? 'they would sell for' : 'we paid'}`, later ? 700 : 500),
      ],
    ], { fade, k: 'key' })
  }

  const pale = { soft: 0.42, goods: 0.42, trade: 0.42, short: 0.85 }
  const batch = (p, s) => {
    const t = during(s.step, 1.15, 1.6), last = during(s.step, 2.08, 2.4)
    if (s.step <= 1 || last >= 1) return null
    const grow = ease(t), thin = ease(last), { from } = p.seats[row.indexOf(bad)]
    const look = {
      from: mix(mix(from, p.open.from, grow), p.block.from, thin), wide: mix(mix(p.thick, p.open.wide, grow), p.block.pitch, thin),
      unit: mix(p.unit, p.open.unit, grow), gap: Math.abs(1 - 2 * t) * (1 - during(last, 0, 0.6)),
    }
    if (t < 0.5) return G.group(tower(p, bad, Math.round(share(bad) * 100), look), { k: 'batch' })
    const [fee, ours, top, full] = [bad.fee, asPaid, asSold, sold].map(value => Math.round(value / coin))
    const bricks = (low, up, fill, seen = 1) => G.shape(wall(p, { ...look, across: columns, high }, low, up), { fill, fade: mix(seen, pale[fill], thin) })
    return G.group([
      bricks(0, fee, 'soft'), bricks(fee, ours, 'goods'), bricks(ours, Math.min(top, full), 'goods', 1 - 0.5 * during(s.step, 1.86, 1.98)), bricks(full, top, 'short'),
    ], { k: 'batch' })
  }

  const made = (p, s) => {
    const t = ease(during(s.step, 1.58, 1.88)), fade = 1 - during(s.step, 2, 2.1)
    if (t <= 0 || fade <= 0) return null
    const { unit } = p.open, wide = p.open.wide / columns, from = i => mix(p.open.from, p.open.to, t) + i * wide + Math.floor(i * bad.gives / columns) * 8
    return G.group(range(columns).map(i => [
      G.shape(wall(p, { from: from(i), wide, across: 1, high, unit }, 0, Math.round(high)), { fill: 'goods' }),
      asSold > sold && G.box(...rect(p, from(i) + 1, wide - 3, 1, asSold / sold - 1 / unit, unit), { fill: 'none', line: 'short', fade: during(s.step, 1.84, 1.95) }),
    ]), { fade, k: 'made' })
  }

  const recipe = (p, s) => {
    const fade = opened(s)
    if (fade <= 0) return null
    const { from, wide, to, unit } = p.open, edge = p.tall ? from + wide + 10 : from - 12, at = value => level(p, value / sold, unit)
    const beside = (low, up, text) => p.tall ? [
      G.shape(`M${at(low) + 2} ${edge - 6}V${edge}H${at(up) - 2}V${edge - 6}`, { line: 'ink', cap: 'butt' }),
      G.text((at(low) + at(up)) / 2, edge + 20, text, { size: 14, at: 'middle' }),
    ] : [
      up - low > sold / 10 && G.shape(`M${edge + 6} ${at(low) - 2}H${edge}V${at(up) + 2}H${edge + 6}`, { line: 'ink', cap: 'butt' }),
      G.text(edge - 12, (at(low) + at(up)) / 2, text, { size: p.size, at: 'end', mid: true }),
    ]
    const label = (place, text, value) => p.tall
      ? [G.text(at(0), place - 12, text, { size: 16, weight: 700 }), G.text(p.w, place - 12, cr(value), { size: 16, weight: 700, at: 'end' })]
      : G.text(place + wide / 2, p.base + 26, `${text}, ${cr(value)}`, { size: p.size, weight: 700, at: 'middle' })
    const middle = (from + wide + to) / 2, low = level(p, 0.42), end = to + wide + (bad.gives - 1) * 8
    const gone = { size: p.size, weight: 700, tone: 'short', mid: true }
    return G.group([
      !p.tall && beside(0, bad.fee, `fee ${cr(bad.fee)}`), beside(bad.fee, asPaid, `we paid${p.w < 300 ? '\n' : ' '}${cr(asPaid - bad.fee)}`), beside(asPaid, asSold, `the ${input} had\nearned ${cr(asSold - asPaid)}`),
      label(from, load('the fee'), asSold), label(p.tall ? to : to + 4, some(bad.makes, bad.gives), sold),
      asSold > sold && (p.tall ? G.text(p.w, (to + end) / 2, 'gone', { ...gone, at: 'end' }) : G.text(end + 12, at((sold + asSold) / 2), 'gone', gone)),
      p.tall ? [G.icon('works', at(0) + 46, middle + 14, 30), G.arrow([[at(0) + 14, middle - 4], [at(0) + 14, middle + 32]], { size: 3.5, head: 11 })]
        : [G.icon('works', middle, low - 48, wide * 0.22), G.arrow([[from + wide + 14, low], [to - 20, low]], { size: 4, head: 13 })],
    ], { fade, k: 'recipe' })
  }

  const pile = (p, s) => {
    if (s.step < 2.4) return null
    const shown = Math.max(1, Math.round(during(s.step, 2.4, 2.92) * batches)), { from, pitch } = p.block, gap = pitch > 2 ? 1 : 0.5
    const bars = (low, up) => up > low ? range(shown).map(i => cut(rect(p, from + i * pitch, pitch, low, up, p.open.unit), p.tall ? 0 : gap, p.tall ? gap : 0)).join('') : ''
    const dear = batchAt(s.price) / sold, goods = rect(p, from, shown * pitch, bad.fee / sold, Math.min(dear, 1), p.open.unit)
    return [
      bands(bad.fee / sold, dear, 1).map(([fill, low, up]) => G.shape(bars(low, up), { fill, fade: pale[fill], k: `pile-${fill}` })),
      G.box(...goods, { fill: 'none', line: 'goods-edge', size: 1.5 }),
    ]
  }

  const choice = (p, s) => {
    const fade = during(s.step, 2.86, 3)
    if (fade <= 0) return null
    const { from, to } = p.block, dear = saved(s.price) >= 0, size = p.size + 1
    const spot = at => p.tall ? [level(p, batchAt(at) / sold, p.open.unit), to + 28] : [to + 28, level(p, batchAt(at) / sold, p.open.unit)]
    const [x, y] = spot(s.price), name = `${G.capital(one(hinge))} at`
    const amount = p.tall || G.width(`Make ${units}`, size, 800) > from - 20 ? num(order.units) : units
    const offer = (does, value, beyond) => {
      const [x, y, at] = p.tall ? [p.line + (beyond ? 8 : -8), from - 32, beyond ? 'start' : 'end'] : [from - 16, p.line + (beyond ? -34 : 24), 'end']
      return [G.text(x, y, `${does} ${amount}`, { size, weight: 800, at }), G.text(x, y + 20, cr(snap(value, 100)), { size, at })]
    }
    return G.group([
      offer('Make', batches * batchAt(s.price), dear), offer('Buy', buying, !dear),
      G.rule(...spot(least), ...spot(most), { tone: 'rule', size: 4, cap: 'round' }),
      G.knob(x, y, { r: 16, way: p.tall ? 'h' : 'v', grab: 'price', label: `Price of one ${one(hinge)}`, said: cr(s.price), now: two(s.price / 100), low: least / 100, high: most / 100 }),
      p.tall ? [G.text(0, y, `${name} ${cr(s.price)}`, { size: 16, weight: 700, mid: true }), G.text(p.line, y + 34, turns, { size: 14, at: 'middle', tone: 'soft' })] : [
        G.text(x + 26, y - 4, name, { size: p.size - 2, weight: 600 }), G.text(x + 26, y + 15, cr(s.price), { size: p.size, weight: 800 }),
        G.text(x + 26, p.line, turns, { size: p.size - 2, tone: 'soft', mid: true, fade: during(Math.abs(y - p.line), 26, 36) }),
        G.text((from + to) / 2, p.base + 26, load('the fees', batches), { size: p.size, weight: 700, at: 'middle' }),
      ],
    ], { fade, k: 'choice' })
  }

  const strong = (p, s) => {
    const last = during(s.step, 2, 2.3)
    if (!p.tall) return G.rule(0, p.line, mix(p.end, p.block.end, last), p.line, { tone: 'ink', size: 4 })
    const top = p.open.from + p.open.wide + 6, end = mix(mix(p.end, p.open.to + p.open.wide + 22, during(s.step, 1.2, 1.6)), p.block.end, last)
    return [[p.seats[0].from - 22, top], [top + 48 * Math.min(1, opened(s) * 3), end]].map(([from, to]) => G.rule(p.line, from, p.line, to, { tone: 'ink', size: 3.5 }))
  }

  const headline = s => {
    const gain = saved(s.price), counted = snap(Math.abs(gain) * during(s.step, 2.4, 2.92), 100)
    if (s.step < 1.5) return [`${paying(s.step)} of ${crafts.length}`, 'crafts that pay', 'ink']
    if (s.step < 2.4) return [cr(sold - asSold, { sign: true }), 'every batch', 'short']
    return gain ? [cr(counted, { sign: true }), `saved by ${gain < 0 ? 'making' : 'buying'}, projected`, 'build'] : [cr(0), 'either way, projected', 'ink']
  }
  const large = (p, s) => {
    const [figure, note, tone] = headline(s), look = { size: p.big, weight: 800, tone }, y = p.big * 0.84, wide = G.width(figure, p.big, 800)
    return G.group(p.tall
      ? [G.text(0, y, figure, look), G.text(wide + 12, y - p.big * 0.35, note, { size: 16, weight: 600, mid: true, wrap: p.w - wide - 12 })]
      : [G.text(p.w, y, figure, { ...look, at: 'end' }), G.text(p.w - wide - 16, y, note, { size: 18, weight: 600, at: 'end' })],
    { fade: Math.min(1, Math.abs(s.step - 1.5) * 8, Math.abs(s.step - 2.4) * 12), k: 'large' })
  }

  const pair = `${G.word(bad.gives)} ${(bad.gives > 1 ? many : one)(bad.makes)}`, hundred = snap(share(bad) * 10000, 100)
  const barely = crafts.filter(craft => share(craft) < 1 && share(craft) > 0.97).map(craft => ` ${title(craft.makes)} barely pay.`).join('')
  const decision = at => {
    const gain = saved(at), now = `With a ${one(hinge)} at ${cr(at)}`, [does, doing, as] = gain < 0 ? ['Make', 'making', many(bad.makes)] : ['Buy', 'buying', 'it is']
    const sign = { state: gain ? 'funded' : 'holds', word: gain ? `${does} ${many(bad.makes)}` : 'Same either way', figure: cr(Math.abs(gain)), note: `Projected, if a ${one(hinge)} sells for ${cr(at)}.` }
    if (at === today) return { say: `The second Foundry needs ${units}. Buy them, and sell the ${needs(bad, batches)[0]}. Drag the price of a ${one(hinge)} to see it turn.`, sign: { ...sign, note: `Projected. At cautious prices ${cr(savedCarefully)}.` } }
    return { say: gain ? `${now}, ${doing} the ${units} saves ${cr(Math.abs(gain))}. A ${one(hinge)} is worth more as ${as}.` : `${now} it makes no difference. The ${units} cost the same to make and to buy.`, sign }
  }
  const scenes = [
    p => ({
      say: `Each ${p.tall ? 'row' : 'tower'} is 100 cr of one good, a brick for every credit. Amber is what went in, at what we paid. Blue is what the craft added.`,
      sign: { state: 'unknown', word: 'All good?', note: 'Against what we paid, every craft pays.' },
    }),
    () => ({
      say: `But a ${one(hinge)} would sell for ${cr(today)} as it is. Count what went in at those prices, and 100 cr of ${many(bad.makes)} takes ${cr(hundred)} to make.`,
      sign: { state: 'short', word: `${title(bad.makes)} lose`, figure: cr(hundred - 10000), note: `Per 100 cr sold.${barely}` },
    }),
    () => ({
      say: `The books show ${cr(sold - asPaid)} gained on ${pair}. But the ${input} had already earned ${G.amount(asSold - asPaid)}, so the ${many(bad.makes)} gave ${G.amount(asSold - sold)} of it back.`,
      sign: { state: 'short', word: 'Gone', figure: cr(asSold - sold), note: `Every time a ${one(hinge)} becomes ${pair}.` },
    }),
    (_, at) => decision(at),
  ]
  const scene = (s, v) => scenes[Math.round(s.step)](plan(v), s.price)

  const added = (craft, ...worth) => cr(Math.round((1 - share(craft, ...worth)) * 10000), { sign: true })
  const entry = (name, note, sells, total) => [name, note, '', '', sells, total, '', '', '', '']
  const table = () => ({
    head: ['', 'Made from', 'Floor, what one costs us', `Cautious, ${caution * 100}% of the price`, 'Sells for', 'Goes in, at sale prices', 'Added per batch', 'Added per 100 cr sold, at what we paid', 'at sale prices', 'at cautious prices'],
    rows: [
      ...Object.keys(goods).filter(good => !maker(good)).map(good => [title(good), '', cr(paid(good)), cr(careful(good)), cr(price(good)), '', '', '', '', '']),
      ...row.map(craft => [
        title(craft.makes), source(craft), cr(floor(craft)), cr(careful(craft.makes)), cr(price(craft.makes)), cr(goesIn(craft)), cr(comesOut(craft) - goesIn(craft), { sign: true }),
        added(craft, paid), added(craft), added(craft, careful, careful),
      ]),
      entry(`Make ${units}`, G.list([...needs(bad, batches), cr(batches * bad.fee)]), '', cr(batches * asSold)),
      entry(`Buy ${units}`, `at ${cr(price(bad.makes))}`, '', cr(buying)),
      entry('Buying saves', 'projected', '', cr(saved(today))),
      entry('Buying saves', 'projected, at cautious prices', '', cr(savedCarefully)),
      entry('It turns', `when a ${one(hinge)} sells for`, cr(turn), ''),
      entry('It turns', `when a ${one(bad.makes)} sells for`, cr(asSold / bad.gives), ''),
    ],
  })

  const held = at => clamp(snap(at, 100), least, most)

  G.figure('make', {
    claim: 'We make pipes at a loss, and the plate hides it',
    rule: ['400', '503'],
    state: { step: 0, price: today },
    chip: () => ({ state: 'short', figure: cr(hundred), word: `to make 100 cr of ${many(bad.makes)}` }),
    rest: { step: 3 },
    enter: () => G.walk(2, 3, 2200),
    order: () => ({ does: `Buy the ${units}, make none`, why: `A ${one(hinge)} sells for more than ${pair}.`, gain: saved(today), each: 'once', sure: true }),
    pick: { step: (now, value) => ({ set: { step: value, price: today }, ms: 900 + 1300 * Math.abs(value - now.step), ease: t => t }) },
    grab: {
      price: (now, { dx, dy, began }, _, v) => {
        const p = plan(v)
        return { price: held(began.price + (p.tall ? dx : -dy) / p.open.unit * sold / used) }
      },
    },
    nudge: { price: (now, { by }) => ({ price: held(snap(now.price, 100) + by * 100) }) },
    draw(s, v) {
      const p = plan(v)
      return { h: p.h, body: [field, made, batch, pile, strong, key, recipe, choice, large].map(piece => piece(p, s)) }
    },
    controls: [{ kind: 'steps', key: 'step', label: 'From what we paid to a decision', names: ['At what we paid', 'At sale prices', 'One batch', 'Buy them'] }],
    say: (s, v) => scene(s, v).say,
    sign: (s, v) => scene(s, v).sign,
    table,
  })
}
