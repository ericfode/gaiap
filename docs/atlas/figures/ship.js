{
  const { G } = globalThis
  const { cr, num, clamp, range, sum, lantern: L } = G

  const jobs = Object.fromEntries(L.jobs.map(job => [job.id, job]))
  const wrecks = L.jobs.flatMap(job => job.lost.map(ship => ship.value))
  const price = Math.min(...wrecks), small = wrecks.filter(value => value === price).length
  const team = (...ids) => {
    const crew = ids.map(id => jobs[id])
    return {
      name: G.list(crew.map(job => job.name)), ships: sum(crew, job => job.ships), lost: sum(crew, job => job.lost.length),
      wrecks: sum(crew, job => job.wrecks), home: sum(crew, job => job.net + job.wrecks),
    }
  }
  const first = team('exchange'), others = [team('salvage'), team('freight'), team('guests', 'ice')]
  const idle = team('idle'), sinking = team(...L.close)
  const spare = sinking.ships + idle.ships
  const work = L.room.flatMap(room => range(room.ships).map(() => room.each))
  L.ship = {
    price, lost: { ships: wrecks.length, value: sum(wrecks) }, teams: [first, ...others, idle, sinking],
    spare, work: work.length, over: spare - work.length, gain: sum(work),
  }
  const span = 12, far = 38.5, ahead = 10, abreast = 13
  const weeks = one => price * one.ships / one.home
  const due = one => Math.ceil(weeks(one))
  const gain = sent => sum(work.slice(0, sent)) + (work[Math.floor(sent)] ?? 0) * (sent % 1)

  const flat = t => t
  const ease = t => t * t * (3 - 2 * t)
  const lerp = (a, b, t) => a + (b - a) * t
  const part = (t, from, to) => clamp((t - from) / (to - from), 0, 1)
  const dice = seed => () => {
    seed = seed + 0x6D2B79F5 | 0
    let t = Math.imul(seed ^ seed >>> 15, 1 | seed)
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t
    return ((t ^ t >>> 14) >>> 0) / 4294967296
  }

  const replay = job => {
    const roll = dice(1), trips = G.trips(job), each = job.trips / job.ships, legs = job.route.length - 1
    const fleet = range(job.ships).map(() => ({ path: [[0, -price]] }))
    const fly = (ship, week) => (trip, n) => {
      if (ship.end) return
      const [u, m] = ship.path.at(-1), next = m + trip.end, paid = !trip.lost && next >= 0
      const at = week + (n + (trip.lost ? (trip.lost.leg + trip.lost.at) / legs : 1)) / each
      ship.path.push(paid ? [lerp(u, at, -m / trip.end), 0] : [at, next])
      if (paid || trip.lost) ship.end = { u: ship.path.at(-1)[0], paid }
    }
    for (const week of range(span)) {
      const dealt = trips.map(trip => [roll(), trip]).toSorted((a, b) => a[0] - b[0]).map(([, trip]) => trip)
      fleet.forEach((ship, i) => dealt.slice(i * each, (i + 1) * each).toSorted((a, b) => Boolean(a.lost) - Boolean(b.lost)).forEach(fly(ship, week)))
    }
    return fleet.toSorted((a, b) => b.end.paid - a.end.paid || a.end.u - b.end.u)
  }
  const fleet = replay(jobs.exchange)
  const back = fleet.filter(ship => ship.end.paid).map(ship => ship.end.u), gone = fleet.filter(ship => !ship.end.paid).map(ship => ship.end.u)
  const cliff = gone.toSorted((a, b) => Math.abs(a - span / 2) - Math.abs(b - span / 2))[0]
  L.ship.replay = { ships: fleet.length, paid: back.length, lost: gone.length }

  const plan = v => {
    const tall = v.w < 640, deep = tall ? Math.round(v.w * 0.49) : v.wide ? 206 : 190
    const top = tall ? deep + 28 : 184, from = tall ? 128 : 18, long = tall ? 452 : v.w - from, k = deep / price
    const spot = (a, m, lift = 0) => tall ? [top + m * k + lift, from + a] : [from + a, top - m * k - lift]
    const ends = [L.room[0].ships, work.length, spare], gap = tall ? 20 : 36
    const pitch = ((tall ? long : v.w - 12) - gap * ends.length) / (spare + 1)
    const slot = i => (tall ? 0 : -from) + (i + 0.5) * pitch + gap * ends.filter(end => i >= end).length
    const sink = tall ? 28 : 56, dive = sink / k * sinking.ships / -sinking.home
    return {
      tall, wide: v.wide, w: v.w, h: tall ? from + long + 38 : top + deep + 60, deep, top, from, long, k, spot, pitch, slot, sink, dive,
      edge: tall ? -14 : -from, bar: Math.max(2.6, pitch - 3), thin: tall ? 9 : Math.max(10, pitch), herd: tall ? 334 : dive * long / far + 14,
      q: tall ? 6.6 : 8.4, small: tall ? 7 : 9, large: clamp(pitch, 6, 15), up: tall ? 0 : -90, name: v.wide ? 18 : v.w < 300 ? 14 : 16, note: v.wide ? 15 : 14,
    }
  }
  const scale = (p, s) => p.long / (span * (far / span) ** ease(part(s.step, 1, 1.9)))
  const during = (s, k, [a, b], [c, d], body, also = 1) => {
    const fade = part(s.step, a, b) * (1 - part(s.step, c, d)) * also
    return fade > 0 && G.group(body(), { fade, k })
  }
  const box = (p, a0, a1, m0, m1, o) => {
    const [[x0, y0], [x1, y1]] = [p.spot(a0, m0), p.spot(a1, m1)]
    return G.box(Math.min(x0, x1), Math.min(y0, y1), Math.abs(x1 - x0), Math.abs(y1 - y0), o)
  }
  const drawn = points => points.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`).join('')
  const hull = [[10.5, 0], [-8.5, 7.6], [-4.6, 0], [-8.5, -7.6]]
  const ships = (marks, size, tone, k) => G.shape(marks.map(([x, y, turn]) => {
    const a = turn * Math.PI / 180, c = Math.cos(a) * size / 21, d = Math.sin(a) * size / 21
    return `${drawn(hull.map(([f, g]) => [x + f * c - g * d, y + f * d + g * c]))}Z`
  }).join(''), { fill: tone, k })
  const until = (path, u) => {
    const next = path.findIndex(point => point[0] > u)
    if (next < 0) return path
    const [a, b] = [path[next - 1], path[next]]
    return [...path.slice(0, next), [u, lerp(a[1], b[1], (u - a[0]) / (b[0] - a[0]))]]
  }
  const caption = (p, x, y, name, note, { at, halo } = {}) => [
    G.text(x, y, name, { size: p.name, weight: 800, at, halo }),
    G.text(x, y + (name.split('\n').length - 1) * p.name * 1.25 + p.name * 0.36 + p.note, note, { size: p.note, at, halo }),
  ]

  const calendar = (p, s) => during(s, 'calendar', [-1, 0], [1, 1.4], () => range(span).map(i => {
    const px = scale(p, s), [x, y] = p.spot((i + 0.5) * px, p.tall ? 0 : -price), strong = i + 1 === due(first) && s.step > 0.5
    const look = { size: 14, weight: strong ? 800 : 500, tone: strong ? 'ink' : 'soft', at: p.tall ? 'end' : 'middle' }
    return [
      i < span - 1 && G.rule(...p.spot((i + 1) * px, 0), ...p.spot((i + 1) * px, -price)),
      G.text(p.tall ? p.w : x, y + (p.tall ? 5 : 22), i && !strong ? num(i + 1) : `week ${i + 1}`, look),
    ]
  }))

  const mark = (p, s) => {
    const over = ease(part(s.step, 2.1, 2.8)), a0 = lerp(p.edge, p.slot(spare) - p.thin / 2, over)
    const grown = Math.max(a0 + p.thin, Math.min(s.week, cliff) * scale(p, s))
    return { over, a0, a1: lerp(grown, a0 + p.thin, ease(part(s.step, 0, 0.7))) }
  }
  const pit = (p, s) => {
    const { over, a0, a1 } = mark(p, s)
    return box(p, a0, lerp(p.long, a1, part(over, 0.8, 1)), 0, -price, { k: 'pit' })
  }
  const slab = (p, s) => {
    const { over, a0, a1 } = mark(p, s)
    return [
      box(p, a0, a1, 0, -price, { fill: 'goods', fade: s.sent > spare ? 1 : lerp(1, 0.4, over), k: 'price' }),
      during(s, 'hole', [2.7, 3], [4, 5], () => [
        box(p, a0, a1, 0, -price, { fill: 'none', line: 'goods-edge', size: 2 }),
        ships([[...p.spot(p.slot(spare), -price, p.large / 2 + 4), p.up]], p.large, 'ink'),
      ]),
    ]
  }

  const books = (p, s) => during(s, 'books', [-1, 0], [0, 0.35], () => {
    const { a1: now } = mark(p, s), lost = part(s.week, cliff, cliff + 0.35), middle = p.top + p.deep / 2, week = Math.ceil(cliff)
    const line = [p.spot(p.edge, 0), p.spot(now, 0), p.spot(now, -price * lost), p.spot(Math.max(now, s.week * scale(p, s)), -price * lost)]
    const x = p.wide ? 96 : 78, size = p.wide ? 56 : 44, [ix, iy, big] = p.tall ? [p.top - p.deep / 2, p.from + 60, 62] : [x / 2 + 2, middle, size]
    const note = 'in the books, the same every week', room = x + G.width(note, size * 0.33, 600) - p.from
    return [
      G.shape(drawn(line), { line: 'ink', size: 3.5, cap: 'butt' }),
      G.icon('ship', ix, iy, big, { tone: 'on-goods', fade: part(now, 70, 110) }),
      !p.tall && G.group([
        G.text(x, middle + size / 7, cr(price), { size, weight: 800, tone: 'on-goods' }),
        G.text(x + 1, middle + size * 0.67, note, { size: size * 0.33, weight: 600, tone: 'on-goods' }),
      ], { fade: part(now, room - 50, room) }),
      G.group(p.tall ? caption(p, p.top - p.deep + 14, p.from + now + 34, `This one is lost\nin week ${week}`, 'All of it, in one day', { halo: 'zone' })
        : caption(p, p.from + now + 30, middle - 4, `This one is lost in week ${week}`, 'The whole price, in one day', { halo: 'zone' }), { fade: lost }),
    ]
  })
  const wreck = (p, s) => during(s, 'wreck', [-1, 0], [0, 0.35], () => {
    const over = part(s.week, cliff, cliff + 0.3)
    return over > 0 && G.icon('burst', ...p.spot(mark(p, s).a1, 0), (p.tall ? 34 : 42) * lerp(1.6, 1, over), { tone: 'short' })
  })

  const beam = (p, s) => during(s, 'beam', [0.9, 1], [1.6, 1.9], () => {
    const px = scale(p, s), t = ease(part(s.step, 1.05, 1.8)), lanes = {}
    fleet.forEach(({ path, end }, i) => {
      const pull = end.paid ? lerp(1, weeks(first) / end.u, t) : 1
      const line = until(path, s.week).map(([u, m]) => p.spot(u * pull * px, lerp(m, -price * (1 - u * pull / weeks(first)), t)))
      ;(lanes[end.paid ? i % 8 : 'gone'] ??= []).push(drawn(line))
    })
    const { gone: red, ...blue } = lanes
    return [
      Object.entries(blue).map(([k, lines]) => G.shape(lines.join(''), { line: 'trade', size: 1.4, fade: 0.42, k })),
      G.shape(red.join(''), { line: 'short', size: 1.8, fade: 0.8 * (1 - t), k: 'gone' }),
    ]
  })

  const pile = (p, px, one, n) => {
    const columns = Math.ceil(one.ships / 8), middle = Math.min(weeks(one) * px, p.long - columns * p.q / 2)
    return [...p.spot(middle + (Math.floor(n / 8) - (columns - 1) / 2) * p.q, 0, p.small / 2 + 4 + n % 8 * p.q), p.up]
  }

  const climbers = (p, s) => during(s, 'climbers', [0.9, 1], [2, 2.3], () => {
    const px = scale(p, s), zoom = px * span / p.long, t = ease(part(s.step, 1.15, 1.9)), rows = {}, afloat = []
    const [ax, ay] = p.spot(0, -price), [bx, by] = p.spot(weeks(first) * px, 0), climb = Math.atan2(by - ay, bx - ax) * 180 / Math.PI
    const bursts = fleet.map(({ path, end: { u, paid } }, n) => {
      const pull = lerp(1, weeks(first) / u, t), column = Math.round(u * p.long / span / p.q), row = paid ? rows[column] = (rows[column] ?? -1) + 1 : 0
      const over = part(s.week, u, u + 0.3), [at, m] = until(path, s.week).at(-1), [x1, y1] = pile(p, px, first, n)
      const [x0, y0] = paid && over ? p.spot(column * p.q * zoom * pull, 0, (p.small / 2 + 4 + row * p.q) * ease(over)) : p.spot(at * px, m)
      if (paid || !over || t > 0) afloat.push([lerp(x0, x1, t), lerp(y0, y1, t), lerp(climb, p.up, Math.max(paid ? over : 0, t))])
      return !paid && over > 0 && G.icon('burst', x0, y0, (p.tall ? 20 : 24) * lerp(1.7, 1, over) * (1 - part(s.step, 1, 1.4)), { tone: 'short' })
    })
    return [ships(afloat, p.small, 'trade', 'afloat'), bursts]
  })

  const fan = (p, s) => during(s, 'fan', [1.2, 1.25], [2, 2.3], () => {
    const grow = ease(part(s.step, 1.25, 1.9)), px = scale(p, s)
    const line = (weeks, m, o, t = grow) => G.shape(drawn([p.spot(0, -price), p.spot(weeks * px * t, lerp(-price, m, t))]), o)
    return [
      line(far, -price, { line: 'soft', size: 3, cap: 'butt' }),
      line(p.dive, -price - p.sink / p.k, { line: 'short', size: 4 }),
      others.map(one => line(weeks(one), 0, { line: 'trade', size: 2.5 })),
      line(weeks(first), 0, { line: 'trade', size: 6, fade: part(s.step, 1.6, 1.85) }, 1),
      G.group(ships(others.flatMap(one => range(one.ships).map(n => pile(p, px, one, n))), p.small, 'trade'), { fade: part(s.step, 1.7, 2) }),
    ]
  })

  const berth = (p, n) => {
    const sinks = n < sinking.ships, i = sinks ? n : n - sinking.ships, lift = p.small / 2 + 5 + Math.floor(i / abreast) * p.q
    return [...p.spot(p.herd + (i % abreast + 0.5) * p.q, -price, sinks ? -lift : lift), p.up + (sinks ? 180 : 0)]
  }
  const own = (p, s, target) => during(s, 'own', [1.7, 2], [4, 5], () => {
    const f = part(s.step, 2, 2.9), wave = clamp(target - s.sent, 1, 8), side = p.bar / 2, groups = { short: [], soft: [], trade: [] }
    const bars = range(spare).map(n => {
      const t = ease(clamp(f * 1.5 - n / spare * 0.5, 0, 1)), rise = f < 1 || !work[n] ? 0 : ease(clamp((s.sent - n) / wave, 0, 1)) * work[n] * ahead
      const [x0, y0, turn] = berth(p, n), [x1, y1] = p.spot(p.slot(n), rise, p.large / 2 + 2)
      groups[rise > 0 ? 'trade' : n < sinking.ships && t < 0.5 ? 'short' : 'soft'].push([lerp(x0, x1, t), lerp(y0, y1, t), lerp(turn, p.up, t)])
      return rise > 0 ? `${drawn([[-side, 0], [-side, rise], [side, rise], [side, 0]].map(([a, m]) => p.spot(p.slot(n) + a, m)))}Z` : ''
    })
    return [
      G.shape(bars.join(''), { fill: 'trade', fade: 0.42, k: 'bars' }),
      Object.entries(groups).map(([tone, marks]) => ships(marks, lerp(p.small, p.large, f), tone, tone)),
    ]
  })

  const level = (p, s) => during(s, 'level', [0.8, 1], [2, 2.2], () => p.tall ? [
    G.text(p.top - p.deep, p.from - 24, `${cr(price)} to earn back`, { size: 15, weight: 700 }),
    G.text(p.top, p.from + p.long + 22, 'Paid for itself', { size: 15, weight: 600, at: 'middle' }),
  ] : [
    caption(p, p.from + 4, p.top + 26, cr(price), 'to earn back', { halo: 'zone' }),
    G.text(p.from + 4, p.top - 11, 'Paid for itself', { size: p.note, weight: 600 }),
  ])

  const risk = (p, s) => during(s, 'risk', [0.8, 1], [1, 1.25], () => {
    const lost = `${G.capital(G.word(gone.length))} of ${fleet.length} are`, look = { size: p.name, weight: 700, tone: 'short', halo: 'zone' }
    return p.tall ? G.text(p.top - p.deep + 10, p.from + 392, `${lost}\nlost on the way`, look) : G.text(p.w - 14, p.top + p.deep * 0.72, `${lost} lost on the way`, { ...look, at: 'end' })
  }, part(s.week, Math.max(...gone), Math.max(...gone) + 0.6))

  const name = (p, s, one, from) => during(s, one.name, [from, from + 0.2], [2, 2.2], () => {
    const [x, y] = p.spot(weeks(one) * scale(p, s), 0, 12 + 8 * p.q), lines = p.w > 1060 ? [one.name] : one.name.split(' and ')
    const half = Math.max(...lines.map(line => G.width(line, p.name, 800))) / 2, at = p.tall ? 'start' : x + half > p.w ? 'end' : 'middle'
    return caption(p, at === 'end' ? p.w : x, y - (p.tall ? 4 : 24) - (lines.length - 1) * p.name * 1.25, lines.join(',\n'), `week ${due(one)}`, { at })
  })

  const never = (p, s) => during(s, 'never', [1.8, 2], [2, 2.2], () => {
    const [x, y] = p.spot(p.herd + (p.tall ? 0 : abreast * p.q + 18), -price)
    const who = [`${idle.ships} with no job,`, `${sinking.ships} on ${sinking.name}`]
    return p.tall ? caption(p, x + 28, y + 15, `${spare} ships`, who.join('\n').replace(' and', '\nand')) : [
      G.text(x, y - 13, `${spare} ships never earn it back`, { size: p.wide ? 28 : 22, weight: 800 }),
      G.text(x, y + 25, who.join(' '), { size: p.note }),
    ]
  })

  const lineup = (p, s) => during(s, 'lineup', [2.8, 3], [4, 5], () => {
    const label = (a, tall, name, note) => {
      const [x, y] = p.spot(a, 0)
      return caption(p, p.tall ? 0 : x, y + (p.tall ? tall : 32), name, note)
    }
    const blocks = L.room.map(({ job, ships, each }, i) => {
      const start = i ? L.room[0].ships : 0, sent = clamp(Math.round(s.sent) - start, 0, ships), high = each * ahead
      const a0 = p.slot(start) - p.pitch / 2, a1 = p.slot(start + ships - 1) + p.pitch / 2
      return [
        box(p, a0, a1, 0, high, { fill: 'none', line: 'trade', size: 2 }),
        label(a0, (a1 - a0) / 2 - 2, `${sent === ships ? '' : `${sent} of `}${ships} to ${jobs[job].name}`, `${cr(high)} each in ten weeks`),
      ]
    })
    const [x, y] = p.spot(p.slot(spare), -price)
    return [
      blocks,
      label(p.slot(work.length) - p.pitch / 2, 30, `${L.ship.over} spare`, 'no work left'),
      p.tall ? [
        G.text(x, y + 30, 'The one you would buy', { size: p.name, weight: 800 }),
        G.text(p.top + 20, y + 7, cr(-price), { size: 20, weight: 800 }),
      ] : [
        G.text(x - 22, y - 25, cr(-price), { size: p.wide ? 44 : 34, weight: 800, at: 'end' }),
        G.text(x - 22, y, 'for the one you would buy, with nothing to do', { size: p.name, weight: 600, at: 'end' }),
      ],
    ]
  })

  const headline = (p, s) => {
    const size = p.tall ? 40 : p.wide ? 66 : 46, x = p.tall ? 0 : p.w, at = p.tall ? 'start' : 'end', count = clamp(Math.ceil(s.week), 1, due(first))
    const show = (text, note, { tone, fade } = {}) => () => [
      G.text(x, size * 0.86, text, { size, weight: 800, at, tone }),
      G.text(x, size * 0.86 + 27, note, { size: p.tall ? 16 : 18, weight: 600, at, fade }),
    ]
    return [
      p.tall && during(s, 'cost', [-1, 0], [0, 0.35], show(cr(price), 'in the books, the same every week')),
      during(s, 'count', [0.8, 1], [1, 1.25], show(G.count(count, 'week'), 'to earn back a ship on Exchange', { fade: part(s.week, weeks(first), weeks(first) + 0.4) })),
      p.tall && during(s, 'none', [1.8, 2], [2, 2.2], show(`${spare} ships`, 'never earn it back')),
      during(s, 'gain', [2.8, 3], [4, 5], show(`${num(gain(s.sent) / 100, { sign: true })}${'\u00a0'}cr`, 'a week, projected, from ships you own', { tone: 'build' })),
    ]
  }

  const grip = (p, s) => {
    const n = Math.round(s.sent), a = n > spare ? p.slot(spare) : n ? (p.slot(n - 1) + p.slot(n)) / 2 : p.edge + 16
    return G.knob(...p.spot(a, 0), { r: p.tall ? 14 : 15, way: p.tall ? 'v' : 'h', grab: 'send', label: 'Ships you send', said: G.count(n, 'ship'), now: n, low: 0, high: spare + 1 })
  }

  const scenes = [
    {
      say: () => 'A ship does not wear out. It stays in the books at the price you paid until the day it is lost, and that day the whole price is gone.',
      sign: () => ({ state: 'short', word: 'Ships lost', figure: cr(-sum(wrecks)), note: `${G.capital(G.word(small))} small and ${G.word(wrecks.length - small)} large, this week.` }),
    },
    {
      say: () => `Here are all ${fleet.length} ships on Exchange. If every week is like this one, ${G.word(gone.length)} are lost on the way and the rest have paid for themselves around week ${G.word(due(first))}.`,
      sign: () => ({ state: 'funded', word: 'Pays back in', figure: `${due(first)} weeks`, note: 'An estimate that covers the lost ships.' }),
    },
    {
      say: () => `Every other job takes at least three times as long, and ${spare} ships never earn it back where they are now. Guard is left out, because it protects the others.`,
      sign: () => ({ state: 'holds', word: 'Exchange first', figure: `${due(first)} weeks`, note: `The next ship there needs ${Math.ceil(price / L.room[0].each)} weeks.` }),
    },
    {
      say: ({ sent }) => sent > spare ? `This is the ship you would buy. All the work is taken, so it waits behind the ${L.ship.over} spare ones you already own.`
        : `There is work for ${work.length} more ships, and ${spare} of yours earn nothing today. Send ${L.room[0].ships} to Exchange first, then ${L.room[1].ships} to Freight.`,
      sign: ({ sent }) => {
        const left = work.length - sent
        if (!sent) return { state: 'holds', word: `Work for ${left}`, figure: `${spare} ships`, note: 'And all of them are yours already.' }
        if (sent > spare) return { state: 'short', word: 'Nothing to do', figure: cr(-price), note: 'Buy when there is more work than ships.' }
        const rest = left > 0 ? `${left} places still open.` : left ? `The last ${-left} have no work.` : 'Nothing to pay first.'
        return { state: 'funded', word: left ? `Move ${sent}` : `Move ${sent}, buy none`, figure: cr(gain(sent), { sign: true }), note: `A week, projected. ${rest}` }
      },
    },
  ]
  const scene = s => scenes[Math.round(s.step)]
  const climb = [{ set: { step: 1, week: 0 }, ms: 800 }, { set: { week: span }, ms: 4200, ease: flat }]

  G.figure('ship', {
    claim: `Do not buy a ship yet. ${spare}${'\u00a0'}of yours earn nothing`,
    rule: ['401', '505'],
    chip: () => ({ state: 'short', figure: `${spare} ships`, word: 'earn nothing. Buy none yet' }),
    state: { step: 0, week: span, sent: work.length },
    rest: { step: 3 },
    enter: () => [{ set: { step: 3, sent: 0 }, ms: 700 }, { set: { sent: work.length }, ms: 2400, ease: flat }],
    order: () => ({ does: `Move ${work.length} ships, buy none`, why: `${G.list(L.room.map(room => `${room.ships} to ${jobs[room.job].name}`))}.`, gain: gain(work.length), each: 'a week', sure: true }),
    pick: {
      step: (now, value) => {
        const move = { set: { step: value }, ms: 900 + 900 * Math.abs(value - now.step), ease: flat }
        if (value === 3) return [{ set: { sent: 0, week: span }, ms: 0 }, move, { set: { sent: work.length }, ms: 2400, ease: flat }]
        if (now.step === 3) return [{ set: { sent: 0 }, ms: 500 }, move, { set: { sent: work.length }, ms: 0 }]
        return value === 1 && now.step < 2 ? climb : move
      },
    },
    draw(s, v) {
      const p = plan(v)
      return { h: p.h, body: [
        pit(p, s), calendar(p, s), slab(p, s), beam(p, s), fan(p, s), books(p, s),
        G.rule(...p.spot(p.tall ? 0 : p.edge, 0), ...p.spot(p.long, 0), { tone: 'ink', size: 2 }),
        wreck(p, s), climbers(p, s), own(p, s, v.now.sent), level(p, s), risk(p, s),
        name(p, s, first, 1.4), others.map(one => name(p, s, one, 1.8)), never(p, s), lineup(p, s), headline(p, s), s.step === 3 && grip(p, s),
      ] }
    },
    grab: { send: (now, { x, y }, _, v) => { const p = plan(v), a = (p.tall ? y : x) - p.from; return { sent: range(spare + 1).filter(i => p.slot(i) < a).length } } },
    nudge: { send: (now, { by }) => ({ sent: clamp(now.sent + by, 0, spare + 1) }) },
    controls: [{ kind: 'steps', key: 'step', label: 'Should you buy a ship', names: ['In the books', 'What it brings home', 'Which job', 'Before you buy'] }],
    say: s => scene(s).say(s),
    sign: s => scene(s).sign(s),
    table: () => {
      const lost = one => one.lost ? `${one.lost}, worth ${cr(one.wrecks)}` : 0, long = weeks => `${weeks.toFixed(1)} weeks`
      const between = list => `weeks ${Math.ceil(Math.min(...list))} to ${Math.ceil(Math.max(...list))}`
      return {
        head: ['', 'Ships', 'Lost this week', 'One ship, a week', 'One ship, ten weeks', 'All of them, a week', `Earns back ${cr(price)} in`],
        rows: [
          ...L.ship.teams.map(one => [one.name, one.ships, lost(one), cr(G.snap(one.home / one.ships, 1)), '', cr(one.home), one.home > 0 ? long(weeks(one)) : 'never']),
          ['Guard', jobs.guard.ships, lost(team('guard')), 'it protects', '', '', ''],
          ['All ships', L.ships, lost({ lost: wrecks.length, wrecks: sum(wrecks) }), '', '', '', ''],
          ['Ships that earn nothing', spare, '', '', '', '', ''],
          ...L.room.map(({ job, ships, each }) => [`${jobs[job].name}, work still open`, ships, '', cr(each), cr(each * ahead), cr(each * ships), long(price / each)]),
          ['Both together', work.length, '', '', '', cr(sum(work)), ''],
          ['Spare, no work left', L.ship.over, '', '', '', '', ''],
          [`Exchange, ${span} weeks like this one`, fleet.length, `${gone.length}, in ${between(gone)}`, '', '', '', between(back)],
        ],
      }
    },
  })
}
