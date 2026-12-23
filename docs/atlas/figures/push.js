{
  const { G } = globalThis
  const { h, cr, num, clamp, lantern: L } = G

  const jobs = Object.fromEntries(L.jobs.map(job => [job.id, job]))
  const water = L.supply.units * L.supply.price
  const { result: week, close: shut, pushed } = L
  const sent = G.sum(L.room, room => room.ships)
  const fed = { ice: jobs.ice.net + water, guests: jobs.guests.net - water }
  const saved = -G.sum(shut, id => jobs[id].net), moved = G.sum(L.room, room => room.ships * room.each), closed = G.list(shut.map(id => jobs[id].name))

  const crew = L.jobs.flatMap(job => G.range(job.ships).map(i => ({ job: job.id, i })))
  const free = [...shut, 'idle'].flatMap(id => crew.filter(ship => ship.job === id))
  const moves = new Map()
  let next = 0
  for (const room of L.room) for (const i of G.range(room.ships)) moves.set(free[next + i], room), i === room.ships - 1 && (next += room.ships)

  const block = (id, value, extra = []) => {
    const own = crew.filter(ship => ship.job === id && !(extra !== null && moves.has(ship) && extra.moving))
    return { id, value, ships: own, each: own.length ? value / own.length : 0 }
  }
  const inOrder = list => list.toSorted((a, b) => b.each - a.each)
  const plain = L.jobs.map(job => block(job.id, jobs[job.id].net))
  const valued = L.jobs.map(job => block(job.id, fed[job.id] ?? jobs[job.id].net))
  const after = valued.filter(b => !shut.includes(b.id)).map(b => {
    const room = L.room.find(r => r.job === b.id)
    const stay = b.ships.filter(ship => !moves.has(ship))
    return { ...b, ships: stay, plus: room ? { ...room, crew: free.filter(ship => moves.get(ship) === room) } : null }
  })

  const lay = (blocks, each) => {
    const seats = new Map(), spans = {}
    let at = 0
    blocks.forEach((b, gap) => {
      const from = at
      for (const ship of b.ships) seats.set(ship, { at: at++, gap, each: each ?? b.each })
      const own = at
      for (const ship of b.plus?.crew ?? []) seats.set(ship, { at: at++, gap, each: b.plus.each, plus: true })
      spans[b.id] = { from, own, to: at, gap, each: each ?? b.each, value: b.value, plus: b.plus, ships: b.ships.length }
    })
    return { seats, spans, gaps: blocks.length - 1 }
  }
  const views = [lay(inOrder(plain), week / L.ships), lay(inOrder(plain)), lay(inOrder(valued)), lay(inOrder(after))]
  const spread = views.map((view, i) => i ? view.gaps : 0)
  const most = views[1].spans.exchange.each, least = views[1].spans.outer.each

  const ease = t => t * t * (3 - 2 * t)
  const lerp = (a, b, t) => a + (b - a) * t
  const part = (t, from, to) => clamp((t - from) / (to - from), 0, 1)
  const local = (f, order, wait) => ease(clamp(f * (1 + wait) - order * wait, 0, 1))

  const plan = v => {
    const tall = v.w < 640
    if (tall) {
      const unit = 1.5, scale = v.w / (most - least), zero = -least * scale
      const top = 118, gap = 27
      const seat = (view, s) => top + s.at * unit + (view ? s.gap : views[1].gaps / 2) * gap
      return { tall, w: v.w, unit, scale, zero, seat, h: top + L.ships * unit + views[1].gaps * gap + 8, big: 40 }
    }
    const least0 = 9
    const unit = Math.floor((v.w - least0 * views[1].gaps) / (L.ships + 1.5) * 2) / 2
    const scale = v.wide ? 0.00142 : 0.00132
    const zero = 62 + most * scale
    const seat = (view, s) => {
      const gaps = spread[view]
      const gap = gaps ? (v.w - (L.ships + 1.5) * unit) / (gaps + 1) : 0
      return (gaps ? 0 : (v.w - L.ships * unit) / 2) + s.at * unit + s.gap * gap
    }
    return { tall, w: v.w, unit, scale, zero, seat, h: zero - least * scale + 12, big: v.wide ? 66 : 46 }
  }

  const bar = (p, u, value) => {
    const wide = p.unit > 2.2 ? p.unit - 0.8 : p.unit + 0.15
    const long = Math.max(Math.abs(value) * p.scale, 2.5)
    const [a, b] = [u, value >= 0 ? p.zero - long : p.zero]
    return p.tall
      ? `M${(value >= 0 ? p.zero : p.zero - long).toFixed(1)} ${a.toFixed(2)}h${long.toFixed(1)}v${wide.toFixed(2)}h${(-long).toFixed(1)}z`
      : `M${a.toFixed(2)} ${b.toFixed(1)}h${wide.toFixed(2)}v${long.toFixed(1)}h${(-wide).toFixed(2)}z`
  }

  const kind = (ship, value, plus) => plus ? 'plus' : ship.job === 'guard' && value < 0 ? 'guard' : Math.abs(value) < 1 ? 'idle' : value < 0 ? 'short' : 'trade'
  const looks = { trade: ['trade', 1], short: ['short', 1], guard: ['soft', 1], idle: ['soft', 0.6], plus: ['trade', 0.42] }

  const fleet = (p, a, b, f) => {
    const paths = {}, flights = []
    crew.forEach((ship, n) => {
      const s = views[a].seats.get(ship), e = views[b].seats.get(ship)
      const from = p.seat(a, s), to = p.seat(b, e)
      if (e.plus && !s.plus) {
        const t = clamp(f * 1.7 - free.indexOf(ship) / sent * 0.7, 0, 1)
        const drop = part(t, 0, 0.26), rise = part(t, 0.74, 1), way = ease(part(t, 0.2, 0.8))
        if (drop < 1) (paths[kind(ship, s.each)] ??= []).push(bar(p, from, s.each * (1 - ease(drop))))
        else if (rise > 0) (paths.plus ??= []).push(bar(p, to, e.each * ease(rise)))
        if (drop >= 1 && rise <= 0) flights.push([lerp(from, to, way), Math.sin(way * Math.PI)])
        return
      }
      const t = local(f, n / crew.length, a === 0 ? 0.8 : 0.15)
      const value = lerp(s.each, e.each, t)
      ;(paths[kind(ship, value, s.plus && e.plus)] ??= []).push(bar(p, lerp(from, to, t), value))
    })
    const lift = p.tall ? 60 : 150
    return [
      Object.entries(looks).map(([name, [tone, fade]]) => G.shape((paths[name] ?? []).join(''), { fill: tone, fade, k: `ships-${name}` })),
      h`<g data-k="flights">${flights.map(([u, up]) => p.tall ? G.dot(p.zero + up * lift, u, 2.6, { fill: 'trade' }) : G.dot(u, p.zero - up * lift, 3, { fill: 'trade' }))}</g>`,
    ]
  }

  const edge = (p, view, span, end) => p.seat(view, { at: span[end], gap: span.gap })
  const money = value => num(value / 100, { sign: true })
  const said = (id, span) => [jobs[id].name, id === 'idle' ? G.count(span.ships, 'ship') : money(span.value)]

  const beside = (p, size) => L.room.map(({ job, ships, each }) => {
    const words = [`${ships} more`, money(ships * each)]
    return { x: edge(p, 3, views[3].spans[job], 'own') + 4, y: p.zero - each * p.scale - 12, words, wide: Math.max(G.width(words[0], size, 800), G.width(words[1], size, 600)) }
  })

  const labels = (p, view, size) => {
    if (!view) return {}
    const all = Object.entries(views[view].spans).map(([id, span]) => {
      const from = edge(p, view, span, 'from'), to = edge(p, view, span, 'own'), up = span.each > 0
      const own = { id, value: span.value, ships: span.ships, lead: 0 }
      return p.tall
        ? { ...own, x: up ? p.zero - 9 : p.zero + 9, y: (from + to) / 2, at: up ? 'end' : 'start' }
        : { ...own, x: from, y: up ? p.zero - span.each * p.scale - 12 : p.zero - 14, at: 'start', wide: Math.max(G.width(said(id, span)[0], size, 800), G.width(said(id, span)[1], size, 600)) }
    })
    if (!p.tall) for (const i of G.range(all.length - 1).reverse()) {
      const [one, two] = [all[i], all[i + 1]]
      if (one.x + one.wide + 9 < two.x || one.y < two.y - two.lead - size * 2.4) continue
      const lift = one.y - (two.y - size * 2.75)
      one.lead = lift
      one.y -= lift
    }
    if (!p.tall && view === 3) for (const near of beside(p, size)) for (const one of all) {
      if (one.x < near.x || near.x + near.wide + 9 < one.x || Math.abs(one.y - near.y) > size * 2.1) continue
      one.lead += one.y - near.y + size * 2.4
      one.y = near.y - size * 2.4
      one.x = Math.max(one.x, near.x + near.wide + 7)
    }
    return Object.fromEntries(all.map(one => [one.id, one]))
  }

  const link = (x, y, job, size, at) => {
    const wide = G.width(job.name, size, 800), from = at === 'end' ? x - wide : x
    return [G.text(x, y, job.name, { size, weight: 800, at }), G.figures[`job-${job.id}`] && G.rule(from, y + 4, from + wide, y + 4, { tone: 'trade', size: 2 })]
  }

  const names = (p, a, b, f, v) => {
    const size = v.wide ? 18 : p.tall ? 16 : 14, small = 14
    const before = labels(p, a, size), behind = labels(p, b, size)
    return L.jobs.map(job => {
    const s = before[job.id], e = behind[job.id]
    if (!s && !e) return null
    const t = ease(f)
    const fade = s && e ? 1 : s ? 1 - part(f, 0, 0.35) : part(f, 0.55, 1)
    const one = s ?? e, two = e ?? s
    const x = lerp(one.x, two.x, t), y = lerp(one.y, two.y, t), value = lerp(one.value, two.value, t)
    const side = f < 0.5 ? one.at : two.at, lead = lerp(one.lead, two.lead, t)
    const ships = G.count((f < 0.5 ? one : two).ships, 'ship')
    const tone = value < 0 && job.id !== 'guard' ? 'short' : 'ink'
    const inset = job.id === L.supply.to ? 10 * (1 - Math.abs(clamp(a + f, 1, 3) - 2)) : 0
    return G.group(p.tall ? [
      link(x, y - 2, job, size, side),
      G.text(x, y + 15, job.id === 'idle' ? ships : money(value), { size: small, weight: 600, at: side, tone }),
    ] : [
      lead > 1 && G.rule(x + 1, y + 6, x + 1, y + lead + 9, { tone: 'ink', size: 1.5 }),
      link(x + inset, y - size * 1.17, job, size, 'start'),
      G.text(x + inset, y, job.id === 'idle' ? ships : money(value), { size, weight: 600, tone }),
    ], { fade, k: `name-${job.id}` })
    })
  }

  const doors = (p, view, v) => {
    if (!view) return null
    const at = labels(p, view, v.wide ? 18 : p.tall ? 16 : 14)
    return Object.entries(views[view].spans).filter(([id]) => G.figures[`job-${id}`]).map(([id, span]) => {
      const from = edge(p, view, span, 'from'), to = edge(p, view, span, 'to'), one = at[id]
      const reach = p.zero - span.each * p.scale
      const box = p.tall
        ? [0, Math.min(from, one.y - 20), p.w, Math.max(to - from, 44)]
        : [from - 3, Math.min(reach, one.y - 40), Math.max(to - from, 40) + 6, Math.max(Math.abs(p.zero - reach), one.y - Math.min(reach, one.y - 40)) + 12]
      return G.box(...box, { fill: 'transparent', tap: `open:${id}`, label: `Open ${jobs[id].name}` })
    })
  }

  const joined = (p, s, v) => {
    const t = part(s, 2.72, 3)
    if (t <= 0) return null
    const size = v.wide ? 18 : 14, near = p.tall ? [] : beside(p, size)
    return G.group(L.room.map((room, i) => {
      const span = views[3].spans[room.job], from = edge(p, 3, span, 'own'), to = edge(p, 3, span, 'to')
      const long = room.each * p.scale, wide = to - from
      return p.tall ? [
        G.box(p.zero, from, long, wide, { fill: 'none', line: 'trade', size: 2 }),
        long > 80 ? G.text(p.zero + 10, (from + to) / 2, `${room.ships} more`, { size: 15, weight: 700, mid: true })
          : G.text(p.zero + long + 8, (from + to) / 2, `${room.ships} more`, { size: 15, weight: 700, mid: true }),
      ] : [
        G.box(from, p.zero - long, wide - 1, long, { fill: 'none', line: 'trade', size: 2 }),
        G.text(near[i].x, near[i].y - size * 1.17, near[i].words[0], { size, weight: 800 }),
        G.text(near[i].x, near[i].y, near[i].words[1], { size, weight: 600 }),
      ]
    }), { fade: t, k: 'joined' })
  }

  const thirst = (p, s, v) => {
    const t = part(s, 1.7, 2) * (1 - part(s, 2, 2.2))
    if (t <= 0) return null
    const ice = views[2].spans.ice, bar0 = views[2].spans.guests
    const from = edge(p, 2, bar0, 'from'), to = edge(p, 2, bar0, 'own')
    const low = bar0.each * p.scale, high = jobs.guests.net / jobs.guests.ships * p.scale
    const mid = (edge(p, 2, ice, 'from') + edge(p, 2, ice, 'own')) / 2, top = ice.each * p.scale
    const units = `${num(L.supply.units)} water`, owed = `${jobs.guests.name} owes ${cr(water)} for ${units}`
    return G.group(p.tall ? [
      G.box(p.zero + low, from, high - low, to - from, { fill: 'none', line: 'goods-edge', size: 2.5, dash: '6 5' }),
      G.arrow([[p.zero + (low + high) / 2, from], [p.zero + (low + high) / 2, mid], [p.zero + top + 8, mid]], { tone: 'goods-edge', size: 3 }),
    ] : [
      G.box(from, p.zero - high, to - from - 1, high - low - 1, { fill: 'none', line: 'goods-edge', size: 2.5, dash: '6 5' }),
      G.arrow([[from + (to - from) * 0.35, p.zero - high], [from + (to - from) * 0.35, p.zero - high - 34], [mid, p.zero - high - 34], [mid, p.zero - top - 52]], { tone: 'goods-edge', size: 3 }),
      G.text(mid - 4, p.zero - high - 44, [owed, `${cr(water)} for ${units}`, units], { size: v.wide ? 17 : 15, weight: 700, room: Math.min(v.w * 0.42, v.w - G.width(`${num(week / 100, { sign: true })}\u00a0cr`, p.big, 800) - 12 - mid) }),
    ], { fade: t, k: 'water' })
  }

  const gapLine = (p, s, v) => {
    const t = part(s, 0.7, 1)
    if (p.tall || t <= 0) return null
    const x = v.w - p.unit - 1, long = L.unexplained * p.scale
    return G.group([
      G.box(x, p.zero, p.unit, long, { fill: 'none', line: 'ink', size: 1.5, dash: '3 3' }),
    ], { fade: t, k: 'gap' })
  }

  const total = (p, s, v) => {
    const t = ease(part(s, 2.15, 3)), sum = lerp(week, pushed, t)
    const x = p.tall ? 0 : v.w, at = p.tall ? 'start' : 'end'
    const note = s > 2.5 ? `Projected, same ${L.ships} ships` : `This week, ${L.ships} ships`
    const lost = `${cr(G.snap(L.unexplained, 100))} unexplained`, seen = part(s, 0.7, 1), size = p.tall ? 16 : 18
    return G.group([
      G.text(x, p.big * 0.86, `${num(sum / 100, { sign: true })}${'\u00a0'}cr`, { size: p.big, weight: 800, at, tone: s > 2.5 ? 'build' : 'ink' }),
      G.text(x, p.big * 0.86 + 27, note, { size, weight: 600, at }),
      G.group([
        G.text(x, p.big * 0.86 + 50, lost, { size: size - 2, tone: 'soft', at }),
        !p.tall && G.box(x - G.width(lost, size - 2, 500) - 16, p.big * 0.86 + 34, 6, 18, { fill: 'none', line: 'ink', size: 1.5, dash: '3 3' }),
      ], { fade: seen }),
    ], { k: 'total' })
  }

  const measure = (p, v, s) => {
    const fade = part(s, 0.6, 1)
    if (p.tall || fade <= 0) return null
    const [high, low] = [1000, -1000].map(each => p.zero - each * 100 * p.scale)
    return G.group([
      G.rule(0, high, v.w, high, { tone: 'rule', size: 1 }), v.wide && G.text(v.w * 0.63, high - 8, '1,000 cr a ship', { size: 14, tone: 'soft' }),
      G.group([G.rule(0, low, v.w, low, { tone: 'rule', size: 1 }), G.text(0, low - 8, '1,000 cr lost a ship', { size: 14, tone: 'soft' })], { fade: 1 - part(s, 2.2, 2.6) }),
    ], { fade, k: 'measure' })
  }

  const adds = (p, v, s) => {
    const seen = part(s, 2.5, 2.7), grown = part(s, 2.6, 3)
    if (p.tall || seen <= 0) return null
    const long = v.w * 0.72 / pushed, size = v.wide ? 18 : 14, high = v.wide ? 40 : 28, top = p.zero + (v.wide ? 112 : 84)
    const parts = [
      { name: 'This week', value: week, tone: 'trade' },
      { name: `${closed} closed`, value: saved, tone: 'build', page: 'job-outer' },
      { name: `${sent} ships moved`, value: moved, tone: 'trade', page: 'ship' },
    ]
    return G.group(parts.map(({ name, value, tone, page }, i) => {
      const from = G.sum(parts.slice(0, i), one => one.value) * long + i * 3, wide = value * long * (i ? ease(clamp(grown * 2 - i + 1, 0, 1)) : 1)
      return [
        G.box(from, top, wide, high, { fill: tone, fade: page ? 0.42 : 1 }),
        page && G.box(from + 1, top + 1, Math.max(0, wide - 2), high - 2, { fill: 'none', line: tone, size: 2 }),
        G.text(from, top - 12 - size * 1.17, name, { size, weight: 800 }),
        G.figures[page] && G.rule(from, top - 8 - size * 1.17, from + G.width(name, size, 800), top - 8 - size * 1.17, { tone: 'trade', size: 2 }),
        G.text(from, top - 12, money(value), { size, weight: 600 }),
        page && G.box(from - 3, top - 24 - size * 1.17, Math.max(wide, G.width(name, size, 800)) + 6, high + 28 + size * 1.17, { fill: 'transparent', tap: `page:${page}`, label: `Open ${name}` }),
      ]
    }), { fade: seen, k: 'adds' })
  }

  const scenes = [
    { say: 'The wallet is up. That one number is all it can tell you.', sign: { state: 'unknown', word: 'Good week?', figure: cr(G.snap(week, 100)), note: 'You cannot steer by one number.' } },
    { say: 'Every bar is one ship: how tall, what it brought home. Outer run lost nearly everything Exchange earned.', sign: { state: 'short', word: 'Outer run', figure: cr(G.snap(jobs.outer.net, 100)), note: 'Fuel, repairs and two lost ships cost more than it sold.' } },
    { say: 'Deep ice looked like a loss because it hands its water to Guests. Priced at what Guests would pay a stranger, it earns its keep. The total does not move.', sign: { state: 'holds', word: 'Keep Deep ice', figure: cr(G.snap(fed.ice, 100)), note: 'Cut it and Guests has to buy water.' } },
    { say: `Close ${closed}: ${money(saved)}. Send ${sent} ships to where buyers still wait: ${money(moved)}. Pale bars are projected.`, sign: { state: 'funded', word: 'Next week, same ships', figure: cr(G.snap(pushed, 100)), note: `${(pushed / week).toFixed(1)} times this week, if the next one is like it.` } },
  ]

  G.figure('push', {
    claim: 'See what every job earns. Then push where it pays',
    rule: ['505', '1007'],
    state: { step: 0 },
    rest: { step: 3 },
    enter: () => G.walk(1, 3, 2800),
    pick: { step: (now, value) => ({ set: { step: value }, ms: 1000 + 900 * Math.abs(value - now.step), ease: t => t }) },
    tap: { open: (now, id) => { location.hash = `job-${id}` }, page: (now, id) => { location.hash = id } },
    ships(step, v) {
      const p = plan(v)
      return { ...p, bars: crew.map(ship => {
        const seat = views[step].seats.get(ship), at = p.seat(step, seat), [tone, fade] = looks[kind(ship, seat.each, seat.plus)]
        return { job: ship.job, at, long: Math.sign(seat.each || 1) * Math.max(Math.abs(seat.each) * p.scale, 2.5), d: bar(p, at, seat.each), tone, fade }
      }) }
    },
    draw(s, v) {
      const p = plan(v)
      const a = clamp(Math.floor(s.step), 0, 3), b = Math.min(3, a + 1), f = s.step - a
      return {
        h: p.h,
        body: [
          measure(p, v, s.step),
          fleet(p, a, b, f),
          p.tall ? G.rule(p.zero, 106, p.zero, p.h, { tone: 'ink', size: 2 }) : G.rule(0, p.zero, v.w, p.zero, { tone: 'ink', size: 2 }),
          gapLine(p, s.step, v),
          thirst(p, s.step, v),
          joined(p, s.step, v),
          names(p, a, b, f, v),
          total(p, s.step, v),
          adds(p, v, s.step),
          f === 0 && doors(p, a, v),
        ],
      }
    },
    controls: [{ kind: 'steps', key: 'step', label: 'From one number to a decision', names: ['The wallet', 'Job by job', 'Who feeds whom', 'Push'], start: 'Start here' }],
    say: s => scenes[Math.round(s.step)].say,
    sign: s => scenes[Math.round(s.step)].sign,
    table: () => ({
      head: ['', 'Ships', 'Went out', 'Came back', 'Ships lost', 'Result', 'With water priced', 'Per ship'],
      rows: L.jobs.map(job => {
        const value = fed[job.id] ?? job.net
        return [job.id === 'guard' ? `${job.name}, escort for ${G.list(Object.keys(L.escort.now).map(id => jobs[id].name))}` : job.name, job.ships, cr(job.out), cr(job.back), cr(job.wrecks), cr(job.net), cr(value), cr(G.snap(value / job.ships, 100))]
      }).concat([['Unexplained', '', '', '', '', cr(-L.unexplained), cr(-L.unexplained), ''], ['Week', L.ships, '', '', '', cr(week), cr(week), cr(G.snap(week / L.ships, 100))]], [
        [`Projected, close ${closed}`, G.sum(shut, id => jobs[id].ships), '', '', '', cr(saved), cr(saved), ''],
        [`Projected, move ${sent} ships`, sent, '', '', '', cr(moved), cr(moved), ''],
        ['The next week, if it is like this one', L.ships, '', '', '', cr(pushed), cr(pushed), cr(G.snap(pushed / L.ships, 100))],
        [`Closing ${closed}, if no ship had been lost`, '', '', '', '', cr(saved - G.sum(shut, id => jobs[id].wrecks)), cr(saved - G.sum(shut, id => jobs[id].wrecks)), ''],
      ]),
    }),
  })
}
