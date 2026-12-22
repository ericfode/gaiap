{
  const { G } = globalThis
  const { gaiap, h, cr, amount } = G

  const opening = 1000, reserve = 1000
  const bill = { size: -2000, hour: 0.75, verb: 'Pay', tone: 'soft' }
  const fare = { size: 2600, hour: 0.25, verb: 'Get', tone: 'trade' }
  const facts = [bill, bill, fare, fare]
  const days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
  const start = [1, 1, 4, 4]

  const blocks = on => facts.map((fact, i) => ({ ...fact, i, day: on[i], at: on[i] + fact.hour }))
  const settled = now => ({ on: now.on.map(Math.round) })
  const moving = b => !Number.isInteger(b.day)
  const story = now => {
    const { on } = settled(now), { floor } = now
    const order = blocks(on).sort((a, b) => a.at - b.at)
    const flows = order.map(({ size }) => gaiap.step(size > 0 ? { collections: size } : { replacement: -size }))
    const cash = order.map((_, i) => opening + gaiap.surplus(flows.slice(0, i + 1)))
    const worst = cash.indexOf(Math.min(...cash)), back = cash.findIndex((c, i) => i > worst && c >= floor)
    return {
      on, adds: gaiap.surplus(flows), loan: gaiap.bridge(opening - floor, flows), holds: gaiap.selfFunding(opening - floor, flows),
      from: days[order[worst].day], until: days[order[back]?.day], again: days[order.find((_, i) => i > back && cash[i] < floor)?.day],
    }
  }
  const ends = opening + story({ on: start, floor: 0 }).adds

  const plan = v => {
    const tight = v.w < 620
    const left = tight ? 26 : 66, day = (v.w - left - (tight ? 34 : 94)) / days.length
    const scale = (tight ? 2.8 : 3.2) / 100, zero = (tight ? 54 : 60) + 6200 * scale
    return {
      tight, day, scale, w: v.w, block: day / 2 - Math.min(14, day * 0.08), size: tight ? 14 : 17, big: tight ? 17 : 24, line: tight ? 4 : 6,
      x: at => left + at * day, y: centi => zero - centi * scale, foot: zero + 3000 * scale + (tight ? 34 : 44),
      inset: tight ? 12 : 34, stop: { r: tight ? 7 : 11, size: tight ? 4 : 5 },
    }
  }

  const terrain = (on, p) => {
    const all = blocks(on).map(b => ({ ...b, x: p.x(b.at) }))
    const done = (x, b, lift = 0.5) => b.size * G.clamp((x - b.x) / p.block + lift, 0, 1)
    const level = x => opening + G.sum(all, b => done(x, b))
    const before = (b, o) => done(b.x, o, o.verb !== b.verb ? 0.5 : b.i > o.i ? 1 : 0)
    const edges = [0, ...all.flatMap(b => [b.x - p.block / 2, b.x + p.block / 2]).sort((a, b) => a - b), p.w]
    const spans = edges.slice(1).map((to, i) => ({ from: edges[i], to, low: Math.min(level(edges[i]), level(to)) })).filter(({ from, to }) => to - from > 0.5)
    return {
      level, edges,
      placed: all.map(b => ({ ...b, from: opening + G.sum(all.filter(o => o !== b), o => before(b, o)) })).sort((a, b) => moving(a) - moving(b)),
      flats: spans.filter(({ from, to }) => all.every(b => Math.abs((from + to) / 2 - b.x) > p.block / 2)),
    }
  }

  const valleys = (flats, floor) => flats
    .reduce((runs, flat) => flat.low > floor - 50 ? [...runs, []] : [...runs.slice(0, -1), [...runs.at(-1), flat]], [[]])
    .filter(run => run.length)
    .map(run => ({ from: run[0].from, to: run.at(-1).to, low: Math.min(...run.map(flat => flat.low)) }))

  const calendar = (p, on) => {
    const size = p.tight ? 15 : 17, whole = days.every(name => G.width(name, size, 800) < p.day)
    return days.map((name, i) => {
      const busy = on.some(day => Math.round(day) === i)
      return [
        G.text(p.x(i + 0.5), 30, whole ? name : name.slice(0, 3), { size, weight: busy ? 800 : 500, tone: busy ? 'ink' : 'soft', at: 'middle' }),
        i > 0 && G.rule(p.x(i), 42, p.x(i), p.foot),
      ]
    })
  }

  const ground = (p, { edges, level }, floor) => [
    G.shape(`M0 ${p.foot}${edges.map(x => `L${x} ${p.y(level(x))}`).join('')}L${p.w} ${p.foot}Z`, { fill: 'zone' }),
    G.shape(`M0 ${p.y(0)}${edges.map(x => `L${x} ${p.y(G.clamp(level(x), 0, floor))}`).join('')}V${p.y(0)}Z`, { fill: 'rule' }),
    G.rule(0, p.y(0), p.w, p.y(0), { tone: 'soft', size: 2, dash: '2 6' }),
    G.text(0, p.y(0) + (p.tight ? 17 : 21), p.tight ? '0' : cr(0), { size: p.tight ? 14 : 16, weight: 600, tone: 'soft' }),
    floor > 0 && G.group([
      G.icon('lock', p.w - (p.tight ? 12 : 76), p.y(floor / 2), p.tight ? 16 : 20),
      G.text(p.w, p.y(floor / 2), 'Reserve', { size: p.size, weight: 700, at: 'end', mid: true, room: p.tight ? 0 : 90 }),
    ], { fade: floor / reserve }),
  ]

  const bridge = (p, { from, to, low }, { level, placed }, floor) => {
    const deck = p.y(floor), loan = G.snap(floor - low, 100), next = placed.filter(b => b.x > to).sort((a, b) => a.x - b.x)[0]
    const words = [`Borrow ${cr(loan)} until ${days[Math.round(next.day)]}`, `Borrow ${cr(loan)}`, `Borrow ${amount(loan)}`], room = to - from - 8
    const piers = days.map((_, i) => p.x(i + 0.5)).filter(x => x > from && x < to && placed.every(b => Math.abs(b.x - x) > p.block / 2))
    return [
      piers.map(x => G.rule(x, deck, x, p.y(level(x)), { tone: 'fund', size: p.tight ? 3 : 5 })),
      G.rule(from, deck, to, deck, { tone: 'fund', size: p.tight ? 8 : 12 }),
      G.text((from + to) / 2, deck - (p.tight ? 12 : 18), words, { size: G.fit(words, room, p.big, 800) ? p.big : p.size, weight: 800, at: 'middle', room, halo: true }),
    ]
  }
  const depth = (p, flats, dips) => {
    const low = Math.min(...dips.map(dip => dip.low))
    const bed = flats.filter(flat => flat.low < low + 50).sort((a, b) => b.to - b.from - a.to + a.from)[0]
    return G.text((bed.from + bed.to) / 2, p.y(low) + (p.tight ? 22 : 30), cr(G.snap(low, 100)), { size: p.big, weight: 800, at: 'middle', tone: 'short' })
  }

  const grip = (x, y) => G.shape(`M${x - 4} ${y - 4}l-4 4 4 4M${x + 4} ${y - 4}l4 4 -4 4`, { line: 'ground', size: 2 })
  const pillar = (p, block) => {
    const { i, day, size, verb, tone, x, from } = block
    const high = Math.abs(size) * p.scale, top = p.y(Math.max(from, from + size)), reach = Math.max(p.block, 40)
    const words = `${verb} ${amount(Math.abs(size))}`
    return G.group([
      G.box(x - reach / 2, top, reach, high, { fill: 'transparent' }),
      G.box(x - p.block / 2, top + 1, p.block, high - 2, { fill: tone, r: 4, line: moving(block) && 'ground' }),
      G.text(x, top + high * 0.4, [words, amount(size, { sign: true }), amount(Math.abs(size))], { size: p.size, weight: 800, at: 'middle', mid: true, tone: 'ground', room: p.block - 2 }),
      grip(x, top + high * 0.72),
    ], { grab: `block:${i}`, label: `${words} on ${days[Math.round(day)]}`, now: Math.round(day), low: 0, high: days.length - 1 })
  }

  const touchable = body => h`<g style="display:block;touch-action:none">${body}</g>`
  const terminal = (p, centi, at) => [
    G.stop(at === 'start' ? p.inset : p.w - p.inset, p.y(centi), p.stop),
    G.text(at === 'start' ? 0 : p.w, p.y(centi) - (p.tight ? 14 : 20), p.tight ? amount(centi) : cr(centi), { size: p.big, weight: 800, at }),
  ]

  const put = (now, i, day) => ({ on: now.on.map((old, j) => j === Number(i) ? G.clamp(day, 0, days.length - 1) : old) })

  G.figure('lowpoint', {
    claim: 'Friday’s money cannot pay Tuesday’s bill',
    rule: ['504'],
    state: { on: start, floor: 0 },
    draw(s, v) {
      const p = plan(v), land = terrain(s.on, p), dips = valleys(land.flats, s.floor)
      const layers = [
        calendar(p, s.on),
        ground(p, land, s.floor),
        dips.map(dip => bridge(p, dip, land, s.floor)),
        land.flats.map(({ from, to, low }) => G.rule(from, p.y(low), to, p.y(low), { tone: 'ink', size: p.line })),
        dips.length > 0 && depth(p, land.flats, dips),
        terminal(p, opening, 'start'),
        terminal(p, ends, 'end'),
        !p.tight && G.text(v.w, p.y(ends) + 28, `${amount(ends - opening, { sign: true })} in any order`, { size: 16, weight: 600, at: 'end', tone: 'soft' }),
        touchable(land.placed.map(b => pillar(p, b))),
      ]
      return { h: p.foot, body: layers.map(layer => G.group(layer)) }
    },
    grab: { block: (now, p, i, v) => put(now, i, p.began.on[i] + p.dx / plan(v).day) },
    drop: { block: settled },
    nudge: { block: (now, { dx }, i) => put(now, i, now.on[i] + dx) },
    pick: { floor: (now, locked) => ({ set: { floor: locked ? reserve : 0 }, ms: 800 }) },
    say: now => {
      const { on, loan, holds, from, until, again, adds } = story(now), line = now.floor ? 'the reserve' : 'zero'
      if (holds) return `Cash never falls below ${line}, so nobody has to lend anything. The same four amounts in another order, and the week still ends at ${cr(ends)}.`
      const fall = `Cash would fall ${cr(loan)} below ${line} on ${from}`
      if (again) return `${fall} and dip again on ${again}. Each hole needs a loan, even though the week ends ${cr(adds)} up.`
      return String(on) === String(start) && !now.floor
        ? `${fall}, and the money from guests comes on ${until}. Drag a bill to Saturday and watch the hole shrink.`
        : `${fall}. A loan has to fill the hole until ${until}, even though the week ends ${cr(adds)} up.`
    },
    sign: now => {
      const { loan, holds, until, again, adds } = story(now)
      return holds ? { state: 'holds', word: 'Self-maintaining', figure: cr(adds, { sign: true }), note: 'The same four amounts, and no loan.' }
        : { state: 'draws', word: 'Draws on capital', figure: cr(loan), note: `${again ? 'The deeper of two holes.' : `Borrowed until ${until}.`} The week still adds ${cr(adds)}.` }
    },
    controls: [{ kind: 'switch', key: 'floor', label: `Keep ${cr(reserve)} in reserve` }],
    tries: [
      { name: 'Pay on Tuesday', set: { on: start } },
      { name: 'Pay half on Saturday', set: { on: [1, 5, 4, 4] }, ms: 1200 },
      { name: 'Pay all on Saturday', set: { on: [5, 5, 4, 4] }, ms: 1200 },
    ],
    table: now => {
      const all = blocks(settled(now).on), total = test => G.sum(all.filter(test), b => b.size)
      return {
        head: ['', 'Guests pay', 'Bills', 'Cash without a loan', 'Loan needed'],
        rows: days.map((name, day) => {
          const cash = opening + total(b => b.day <= day)
          return [name, cr(total(b => b.day === day && b.size > 0)), cr(total(b => b.day === day && b.size < 0)), cr(cash), cr(Math.max(0, now.floor - cash))]
        }),
      }
    },
  })
}
