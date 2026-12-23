{
  const { G } = globalThis
  const { cr, num, clamp, range, sum, lantern: L } = G

  const jobs = Object.fromEntries(L.jobs.map(job => [job.id, job]))
  const [plates, loads] = L.room, exchange = jobs[plates.job], freight = jobs[loads.job]
  const lost = L.jobs.flatMap(job => G.trips(job).filter(trip => trip.lost).map(trip => ({ job: job.id, value: trip.lost.value, day: trip.i / job.trips * 7 }))).toSorted((a, b) => a.day - b.day)
  const wrecks = sum(lost, ship => ship.value), price = Math.min(...lost.map(ship => ship.value))
  const upFront = job => {
    const steps = G.steps(job)
    return -sum(steps.slice(0, steps.findIndex(step => step.total > 0)), step => step.total) / job.trips
  }
  const crew = 8, load = 10, wanted = crew * exchange.trips / exchange.ships * load, cost = Math.round((exchange.out + exchange.wrecks) / exchange.ships * crew)
  const buyer = paid => ({ job: exchange.id, ships: crew, plates: wanted, price: Math.round(paid / wanted), paid, cost, left: paid - cost, each: Math.round((paid - cost) / crew) })
  const sure = [6200, 5800].map(each => each * wanted), rest = plates.ships * plates.each + plates.ships / crew * cost - sum(sure)
  L.places = {
    open: [...[...sure, rest].map(buyer), { job: freight.id, ships: loads.ships, loads: loads.ships * freight.trips / freight.ships, left: loads.ships * loads.each, each: loads.each }],
    next: buyer(4000 * wanted), plate: Math.ceil(cost / wanted),
    free: [...L.close, 'idle'].map(id => ({ job: id, ships: jobs[id].ships })),
    first: [exchange, freight].map(job => ({ job: job.id, each: upFront(job) })),
  }
  const docking = -G.steps(freight).find(step => step.name === 'Docking').total, owed = jobs.vega.back - docking
  L.ship = { price, lost, again: { paid: wrecks - owed, owed } }

  const { open, next, plate, first } = L.places, { again } = L.ship
  const work = open.flatMap(place => range(place.ships).map(() => place.left / place.ships)), all = work.length
  const free = sum(L.places.free, team => team.ships), over = free - all, sinking = free - jobs.idle.ships
  const gain = sent => sum(work.slice(0, sent)), before = sent => sum(range(sent), n => first[n < plates.ships ? 0 : 1].each)
  const pays = price / work[0], span = 12, closed = G.list(L.close.map(id => jobs[id].name)), whole = centi => num(centi / 100)
  const ends = [...open.map((_, i) => sum(open.slice(0, i + 1), place => place.ships)), free]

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
      const [u, m] = ship.path.at(-1), after = m + trip.end, paid = !trip.lost && after >= 0
      const at = week + (n + (trip.lost ? (trip.lost.leg + trip.lost.at) / legs : 1)) / each
      ship.path.push(paid ? [lerp(u, at, -m / trip.end), 0] : [at, after])
      if (paid || trip.lost) ship.end = { u: ship.path.at(-1)[0], paid }
    }
    for (const week of range(span)) {
      const dealt = trips.map(trip => [roll(), trip]).toSorted((a, b) => a[0] - b[0]).map(([, trip]) => trip)
      fleet.forEach((ship, i) => dealt.slice(i * each, (i + 1) * each).toSorted((a, b) => Boolean(a.lost) - Boolean(b.lost)).forEach(fly(ship, week)))
    }
    return fleet
  }
  const fleet = replay(exchange)
  const back = fleet.filter(ship => ship.end.paid).map(ship => ship.end.u), gone = fleet.filter(ship => !ship.end.paid).map(ship => ship.end.u)

  const plan = v => {
    const tall = v.w < 640, gap = tall ? 11 : v.wide ? 22 : 14, h = tall ? 486 : 400, top = tall ? 112 : 140, deep = h - top - 32
    const from = tall ? 94 : 0, pitch = ((tall ? h - from - 12 : v.w) - gap * ends.length) / (free + 1)
    const base = tall ? 140 : 272, k = tall ? Math.min((v.w - base - 40) / work[0], (v.w - base - 40 - G.width(jobs[L.room[0].job].name, 15, 800)) / open[2].each) : 196 / work[0], up = tall ? 180 : -90
    const slot = n => from + (n + 0.5) * pitch + gap * ends.filter(end => n >= end).length
    const thin = 14, x = u => thin + 4 + u * (v.w - thin - 4) / span, y = m => top - m / price * deep
    return {
      tall, wide: v.wide, w: v.w, h, top, deep, base, k, up, pitch, slot, gap, thin, x, y, bar: Math.max(pitch - 3, pitch * 0.64), ship: tall ? 7 : clamp(pitch, 7, 14),
      spot: (n, value, lift = 0) => tall ? [base + value * k + lift, slot(n)] : [slot(n), base - value * k - lift],
      wait: n => tall ? [v.w - 6 - n % 2 * 8, slot(n)] : [slot(n), base + 62],
      name: v.wide ? 18 : 15, note: v.wide ? 15 : 14,
    }
  }
  const during = (s, k, [a, b], [c, d], body) => {
    const fade = part(s.step, a, b) * (1 - part(s.step, c, d))
    return fade > 0 && G.group(body(), { fade, k })
  }
  const drawn = points => points.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`).join('')
  const hull = [[10.5, 0], [-8.5, 7.6], [-4.6, 0], [-8.5, -7.6]]
  const ships = (marks, size, turn, o) => {
    const a = turn * Math.PI / 180, c = Math.cos(a) * size / 21, d = Math.sin(a) * size / 21
    return G.shape(marks.map(([x, y]) => `${drawn(hull.map(([f, g]) => [x + f * c - g * d, y + f * d + g * c]))}Z`).join(''), o)
  }
  const link = (x, y, job, long, size, room) => {
    const words = G.fit([long, jobs[job].name], room, size, 800) ?? jobs[job].name, wide = G.width(words, size, 800), name = G.width(jobs[job].name, size, 800)
    return [
      G.text(x, y, words, { size, weight: 800 }), G.rule(x + wide - name, y + 4, x + wide, y + 4, { tone: 'trade', size: 2 }),
      G.box(x - 4, y - size - 8, wide + 8, size + 20, { fill: 'transparent', tap: `open:${job}`, label: `Open ${jobs[job].name}` }),
    ]
  }

  const lanes = p => {
    const gap = p.tall ? 10 : 12, k = (p.deep - gap * (lost.length - 1)) / wrecks
    return lost.map((ship, i) => ({ ...ship, y: p.top + sum(lost.slice(0, i), one => one.value) * k + gap * i, high: ship.value * k, end: ship.day / 7 * p.w }))
  }
  const small = lost.findIndex(ship => ship.value === price)
  const amber = (x, y, wide, high, o) => G.box(x, y, wide, high, { fill: 'goods', ...o })

  const week = (p, s) => during(s, 'week', [-1, 0], [0.05, 0.45], () => {
    const list = lanes(p), shop = p.w * 6 / 7, debt = list[0].high * again.owed / list[0].value, look = { size: p.tall ? 15 : 16, weight: 700 }
    return [
      list.map((one, i) => {
        const label = `${jobs[one.job].name}, ${cr(one.value)}`
        return [
          i !== small && amber(0, one.y, one.end, one.high),
          amber(shop, one.y, p.w - shop, one.high - (i ? 0 : debt)),
          one.end < 120 ? G.text(one.end + 22, one.y + 24, label, look) : G.text(12, one.y + one.high / 2, [label, label.replace(', ', '\n')], { ...look, tone: 'on-goods', mid: true, room: one.end - 28 }),
          s.look === i && G.box(1.5, one.y + 1.5, one.end - 3, one.high - 3, { fill: 'none', line: 'ink', size: 3 }),
          G.icon('burst', one.end, one.y + one.high / 2, p.tall ? 30 : 38, { tone: 'short' }),
        ]
      }),
      s.step === 0 && list.map((one, i) => {
        const high = Math.max(one.high, 44)
        return G.box(0, one.y + one.high / 2 - high / 2, p.w, high, { fill: 'transparent', tap: `lost:${i}`, on: s.look === i, label: `${jobs[one.job].name}, ${cr(one.value)}` })
      }),
      G.box(shop + 1, list[0].y + list[0].high - debt, p.w - shop - 2, debt - 1, { fill: 'ground', line: 'goods-edge', size: 2 }),
      G.text(shop - 10, list[0].y + list[0].high - debt / 2, [`${cr(again.owed)} still to pay`, `${whole(again.owed)} still to pay`], { ...look, at: 'end', mid: true, room: shop - list[0].end - 34 }),
      G.text(list[1].end + (p.tall ? 22 : 30), list[1].y + list[1].high / 2, ['The whole price, gone in one day', 'All of it gone\nin one day'], { ...look, mid: true, room: shop - list[1].end - 32 }),
      G.text(p.w, p.top - 11, 'Bought again', { ...look, at: 'end' }),
      ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'].map((day, i) => G.text((i + 0.5) * p.w / 7, p.h - 10, p.tall ? day.slice(0, 3) : day, { size: 14, tone: 'soft', at: 'middle' })),
    ]
  })

  const until = (path, u) => {
    const at = path.findIndex(point => point[0] > u)
    if (at < 0) return path
    const [a, b] = [path[at - 1], path[at]]
    return [...path.slice(0, at), [u, lerp(a[1], b[1], (u - a[0]) / (b[0] - a[0]))]]
  }
  const climb = (p, s) => during(s, 'climb', [0.65, 1], [1, 1.25], () => {
    const lanes = {}, trail = path => until(path, s.week).map(([u, m]) => [p.x(u), p.y(m)])
    fleet.forEach(({ path, end }, i) => (lanes[end.paid ? i % 8 : 'gone'] ??= []).push(drawn(trail(path))))
    const { gone: red, ...blue } = lanes, line = trail([[0, -price], [pays, 0]]), [hx, hy] = line.at(-1), landed = part(s.week, pays, span)
    return [
      range(span).map(i => {
        const strong = i + 1 === Math.ceil(pays)
        return [i > 0 && G.rule(p.x(i), p.top, p.x(i), p.top + p.deep), G.text(!strong || p.tall ? p.x(i + 0.5) : Math.min(p.x(i + 0.5), p.w - G.width(`week ${i + 1}`, 14, 800) / 2), p.h - 10, i && !(strong && !p.tall) ? num(i + 1) : p.tall ? '1' : `week ${i + 1}`, { size: 14, weight: strong ? 800 : 500, tone: strong ? 'ink' : 'soft', at: 'middle' })]
      }),
      Object.entries(blue).map(([k, lines]) => G.shape(lines.join(''), { line: 'trade', size: 1.3, fade: 0.32, k })),
      G.shape(drawn(line), { line: 'trade', size: 8, cap: 'butt' }), G.shape(drawn(line), { line: 'zone', size: 3.5, cap: 'butt' }),
      G.shape(red.join(''), { line: 'short', size: 1.8, fade: 0.8, k: 'gone' }),
      fleet.filter(({ end }) => !end.paid && s.week > end.u).map(({ path, end: { u } }) => G.icon('burst', p.x(u), p.y(path.at(-1)[1]), (p.tall ? 20 : 24) * lerp(1.7, 1, part(s.week, u, u + 0.3)), { tone: 'short' })),
      ships([[hx, hy - (p.tall ? 8 : 10) * landed]], p.tall ? 18 : 22, lerp(Math.atan2(-p.deep, p.x(pays) - p.x(0)) * 180 / Math.PI, -90, landed), { fill: 'trade', k: 'next' }),
      G.text(p.tall ? p.w : p.x(pays) - 17, p.top - (p.tall ? 24 : 10), 'The next ship', { size: p.name, weight: 800, at: 'end', fade: landed }),
      G.text(p.x(0) + 6, p.top - 11, 'Paid for itself', { size: p.note, weight: 600 }),
      G.text(p.x(0) + 8, p.top + 28, cr(price), { size: p.name, weight: 800, halo: 'zone' }), G.text(p.x(0) + 8, p.top + 48, 'to earn back', { size: p.note, halo: 'zone' }),
      G.text(p.w - 14, p.top + p.deep * 0.78, `${G.capital(G.word(gone.length))} of ${fleet.length} are${p.tall ? '\n' : ' '}lost on the way`, { size: p.name, weight: 700, tone: 'short', at: 'end', halo: 'zone', fade: part(s.week, Math.max(...gone), Math.max(...gone) + 0.6) }),
    ]
  })

  const money = (p, s) => {
    const lane = lanes(p)[small], tag = p.tall ? [p.w - 100, p.slot(free) - 13, 78, 24] : [p.w - 84, p.base + 76, 84, 26]
    const stops = [[0, [0, lane.y, lane.end, lane.high]], [0.7, [0, p.top, p.thin, p.deep]], [1, [0, p.top, p.thin, p.deep]], [1.35, [0, ...tag.slice(1)]], [1.85, tag], [3, tag]]
    const i = stops.findLastIndex(([from], n) => s.step >= from && n < stops.length - 1), [[from, here], [to, there]] = stops.slice(i, i + 2)
    const [x, y, wide, high] = here.map((at, j) => lerp(at, there[j], ease(part(s.step, from, to))))
    return [
      amber(x, y, wide, high, { k: 'price' }),
      during(s, 'tag', [1.8, 2], [4, 5], () => [
        G.text(x + wide / 2, y + high / 2, cr(price), { size: 15, weight: 800, tone: 'on-goods', at: 'middle', mid: true }),
        ships([p.wait(free)], p.ship * 1.25, p.up, { fill: 'goods', line: 'goods-edge', size: 1.5 }),
        p.tall ? G.text(x - 8, y + high / 2, ['from the shop', 'shop'], { size: 14, at: 'end', mid: true, room: x - p.base - 16 }) : G.text(p.w, y + high + 17, 'from the shop', { size: 14, at: 'end' }),
      ]),
    ]
  }

  const flights = s => {
    const f = part(s.step, 2, 3), wave = 9
    return work.map((_, n) => ease(clamp((f * (s.sent + wave) - n) / wave, 0, 1)) * clamp(s.sent - n, 0, 1))
  }
  const rects = (p, list) => list.map(([n, value]) => {
    const side = p.bar / 2, [x0, y0] = p.spot(n, 0), [x1, y1] = p.spot(n, value)
    return p.tall ? `M${x0.toFixed(1)} ${(y0 - side).toFixed(1)}H${x1.toFixed(1)}v${p.bar.toFixed(1)}H${x0.toFixed(1)}Z` : `M${(x0 - side).toFixed(1)} ${y0.toFixed(1)}V${y1.toFixed(1)}h${p.bar.toFixed(1)}V${y0.toFixed(1)}Z`
  }).join('')

  const places = (p, s) => {
    const grown = n => ease(clamp(part(s.step, 1.2, 1.9) * 1.6 - n / all * 0.6, 0, 1)), flown = flights(s)
    if (s.step <= 1.2) return null
    const shape = work.map((value, n) => [n, value * grown(n)]), loses = range(crew, all).map(n => [n, next.left / crew * grown(n)])
    return [
      p.tall ? G.shape(rects(p, shape), { fill: 'trade', fade: 0.2, k: 'open' }) : G.shape(rects(p, shape), { line: 'trade', size: 1.5, k: 'open' }),
      G.shape(rects(p, flown.map((t, n) => [n, work[n] * part(t, 0.25, 1)]).filter(([, value]) => value > 0)), { fill: 'trade', fade: p.tall ? 0.6 : 0.42, k: 'full' }),
      G.shape(rects(p, loses), { line: 'short', size: 1.5, k: 'loses' }),
    ]
  }
  const queue = (p, s) => during(s, 'queue', [1.6, 1.95], [4, 5], () => {
    const groups = { short: [], soft: [], trade: [] }, flown = flights(s)
    range(free).forEach(n => {
      const t = flown[n] ?? 0, a = p.wait(n), b = p.spot(n, (work[n] ?? 0) * part(t, 0.25, 1), p.ship / 2 + 2)
      groups[t > 0 ? 'trade' : n < sinking ? 'short' : 'soft'].push([lerp(a[0], b[0], part(t, 0, 0.25)), lerp(a[1], b[1], part(t, 0, 0.25))])
    })
    return Object.entries(groups).map(([tone, marks]) => ships(marks, p.ship, p.up, { fill: tone, k: tone }))
  })

  const tell = (p, s) => during(s, 'tell', [1.75, 2], [4, 5], () => {
    const first = i => i ? ends[i - 1] : 0, edge = i => p.slot(first(i)) - p.bar / 2, middle = i => (p.slot(first(i)) + p.slot(ends[i] - 1)) / 2
    const notes = [
      `Buyer pays ${whole(open[0].price)} cr`, `Next pays ${whole(open[1].price)} cr`, `Next pays ${Math.floor(open[2].price / 100)} cr`,
      `${open[3].loads} loads wait${p.tall ? '' : ' at Kestrel'}`, p.w > 1000 ? `The next buyer pays ${whole(next.price)} cr,\na plate costs ${Math.ceil(plate / 100)} to bring` : `Next buyer pays ${whole(next.price)},\na plate costs ${Math.ceil(plate / 100)}`,
    ]
    return [
      [...open, next].map(({ each }, i) => {
        const loses = each < 0, calm = loses ? 0 : ease(part(s.step, 2.08, 2.3)), room = p.tall ? p.w : i < 3 ? edge(i + 1) - edge(i) - 8 : p.w - edge(i)
        const [x, y] = p.tall ? [0, middle(i) + 14] : [edge(i), p.base - Math.max(0, each) * p.k - (loses ? p.note * 1.25 + 19 : p.ship + 8)]
        const lift = p.tall ? lerp(17, 9, calm) : lerp(p.note * 1.45, 0, calm)
        return [
          G.text(x, y - lift, `${cr(G.snap(each, 100))}${i ? '' : p.tall ? ' a week' : ' a week each'}`, { size: p.name, weight: 800, tone: loses ? 'short' : 'ink' }),
          G.text(x, y, [notes[i], notes[i].replace(/^Next buyer/, 'Next'), notes[i].replace(/^(Next|Buyer) p/, 'P')], { size: p.note, room, fade: loses ? 1 : 1 - part(s.step, 2, 2.1) }),
        ]
      }),
      L.room.map(({ job, ships }, i) => {
        const [x, y] = p.tall ? [p.base + open[i + 2].each * p.k + 18, middle(i + 2) + 5] : [edge(i * 3), p.base + 28]
        return link(x, y, job, `${ships} to ${jobs[job].name}`, p.name, p.tall ? p.w - 22 - x : p.w)
      }),
    ]
  })
  const who = (p, s) => [
    during(s, 'who', [1.8, 2], [2, 2.2], () => p.tall ? G.text(p.w, p.slot(0) - 14, `${free} free ships`, { size: 14, weight: 700, at: 'end' }) : [
      G.text(p.slot(0) - p.bar / 2, p.base + 92, `${sinking} on ${closed}, which close`, { size: p.note, weight: 600 }),
      G.text(p.slot(sinking) - p.bar / 2, p.base + 92, `${jobs.idle.ships} without a job`, { size: p.note, weight: 600 }),
    ]),
    s.sent === all && during(s, 'left', [2.93, 3], [4, 5], () => G.text(...(p.tall ? [p.w - 24, (p.slot(all) + p.slot(free - 1)) / 2 + 5] : [p.slot(all) - p.pitch, p.base + 68]), `${over} left over`, { size: p.name, weight: 800, at: 'end' })),
  ]

  const ground = (p, s) => {
    const seen = part(s.step, 0.5, 0.9), t = ease(part(s.step, 1, 1.3)), y = p.tall ? p.top : lerp(p.top, p.base, t), from = p.slot(0) - 8
    return [
      seen > 0 && G.rule(0, y, p.w, y, { tone: 'ink', size: 2, fade: p.tall ? seen * (1 - t) : seen }),
      p.tall && t > 0 && G.rule(p.base, from, p.base, lerp(from, p.h, t), { tone: 'ink', size: 2 }),
    ]
  }

  const headline = (p, s) => {
    const size = p.tall ? 40 : p.wide ? 66 : 46, x = p.tall ? 0 : p.w, at = p.tall ? 'start' : 'end', made = sum(flights(s).map((t, n) => work[n] * part(t, 0.25, 1)))
    const show = (k, a, b, text, note, { tone, fade } = {}) => during(s, k, a, b, () => [
      G.text(x, size * 0.86, text, { size, weight: 800, at, tone }), G.text(x, size * 0.86 + (p.tall ? 23 : 27), note, { size: p.tall ? 15 : 18, weight: 600, at, fade }),
    ])
    return [
      show('h0', [-1, 0], [0, 0.35], cr(wrecks), `for ${G.word(lost.length)} lost ships this week`),
      show('h1', [0.7, 1], [1, 1.3], G.count(clamp(Math.ceil(s.week), 1, Math.ceil(pays)), 'week'), 'until the next ship has paid for itself', { fade: part(s.week, pays, span) }),
      show('h2', [1.7, 2], [2, 2.15], `${all} places`, 'where a ship would still earn, projected'),
      show('h3', [2.15, 2.3], [4, 5], `${num(made / 100, { sign: true })}\u00a0cr`, 'a week, projected, and no ship bought', { tone: 'build' }),
    ]
  }

  const grip = (p, s) => {
    const n = Math.round(s.sent), a = n ? n < all ? (p.slot(n - 1) + p.slot(n)) / 2 : p.slot(n - 1) + p.pitch / 2 + p.gap / 2 : p.slot(0)
    return G.knob(...(p.tall ? [p.base, a] : [Math.max(16, a), p.base]), { r: 14, way: p.tall ? 'v' : 'h', grab: 'send', label: 'Ships that move', said: G.count(n, 'ship'), now: n, low: 0, high: all })
  }

  const scenes = [
    {
      say: () => `A ship stays in the books at its price until the day it is lost. The ${G.word(lost.length)} lost this week were all bought again, and ${cr(again.owed)} of that is still to pay.`,
      sign: () => ({ state: 'short', word: 'Ships lost', figure: cr(-wrecks), note: 'One small and three large, this week.' }),
    },
    {
      say: () => `At this rate ${G.word(gone.length)} of the ${fleet.length} ships on Exchange are lost on the way. With that counted, the next one needs ${Math.ceil(pays)} weeks.`,
      sign: () => ({ state: 'holds', word: 'The next ship', figure: `${Math.ceil(pays)} weeks`, note: 'Projected, and only if it finds work.' }),
    },
    {
      say: () => `Buyers and loads are waiting for ${all} more ships. After that the next buyer pays ${cr(next.price)} for a plate that costs ${Math.ceil(plate / 100)} to bring.`,
      sign: () => ({ state: 'holds', word: 'Room for', figure: `${all} ships`, note: `${free} are free once`, open: ['job-outer', `${closed} close`] }),
    },
    {
      say: ({ sent }) => sent < all ? `${sent ? `${G.count(sent, 'ship')} moved` : 'No ship has moved'}. The next one earns ${cr(G.snap(work[sent], 100))} a week on ${jobs[sent < plates.ships ? plates.job : loads.job].name}.`
        : `Send ${plates.ships} to Exchange, then ${loads.ships} to Freight. ${over} are left over, and one from the shop would wait behind them.`,
      sign: ({ sent }) => !sent ? { state: 'holds', word: 'Move none', figure: cr(0), note: `${free} ships go on earning nothing.` } : ({ state: 'funded', word: sent < all ? `Move ${sent}` : `Move ${all}, buy none`, figure: cr(G.snap(gain(sent), 100), { sign: true }), note: `A week, projected. ${cr(before(sent))} up front.`, open: ['job-outer', `Close ${jobs.outer.name} first`] }),
    },
  ]
  const days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
  const wreck = one => ({
    say: () => `It stood in the books at ${cr(one.value)} until that day, however old it was. ${G.capital(G.word(jobs[one.job].lost.length))} of ${jobs[one.job].name}’s ${jobs[one.job].ships} ships ${jobs[one.job].lost.length > 1 ? 'were' : 'was'} lost this week.`,
    sign: () => ({ state: 'short', word: jobs[one.job].name, brief: `${jobs[one.job].name}, lost on ${days[Math.floor(one.day)]}`, figure: cr(-one.value), note: `Lost on ${days[Math.floor(one.day)]}, bought again on Sunday.`, open: [`job-${one.job}`, `Open ${jobs[one.job].name}`] }),
  })
  const scene = s => s.step === 0 && lost[s.look] ? wreck(lost[s.look]) : scenes[Math.round(s.step)]

  G.figure('ship', {
    claim: `Do not buy a ship yet. ${free} of ${L.name}’s earn nothing`,
    rule: ['318', '506'],
    state: { step: 0, week: span, sent: all, look: -1 },
    rest: { step: 3 },
    enter: () => G.walk(2, 3, 2300),
    order: () => ({ does: `Move ${all} ships, buy none`, why: `${G.list(L.room.map(room => `${room.ships} to ${jobs[room.job].name}`))}, once it has fuel. Takes ${cr(G.snap(before(all), 100))} up front.`, gain: Math.round(gain(all)), each: 'a week', counted: true, sure: true }),
    pick: {
      step: (now, value) => value === 1 && now.step < 2 ? [{ set: { step: 1, week: 0, look: -1 }, ms: 800 }, { set: { week: span }, ms: 3200, ease: flat }]
        : { set: { step: value, week: span, sent: all, look: -1 }, ms: (value === 3 ? 1500 : 700) + 800 * Math.abs(value - now.step), ease: flat },
    },
    tap: { open: (now, id) => { location.hash = `job-${id}` }, lost: (now, i) => ({ set: { look: now.look === Number(i) ? -1 : Number(i) }, ms: 0 }) },
    draw(s, v) {
      const p = plan(v)
      return { h: p.h, body: [
        G.box(0, p.top, p.w, p.deep, { fade: 1 - part(s.step, 1, 1.25), k: 'pit' }), money(p, s), week(p, s), climb(p, s), places(p, s), ground(p, s), tell(p, s), queue(p, s), who(p, s), headline(p, s), s.step === 3 && grip(p, s),
      ] }
    },
    grab: { send: (now, { x, y }, _, v) => { const p = plan(v); return { sent: range(all).filter(n => p.slot(n) < (p.tall ? y : x)).length } } },
    nudge: { send: (now, { by }) => ({ sent: clamp(now.sent + by, 0, all) }) },
    controls: [{ kind: 'steps', key: 'step', label: 'Should Lantern buy a ship', names: ['In the books', 'Earning it back', 'Is there room?', 'Move, buy none'] }],
    say: s => scene(s).say(s),
    sign: s => scene(s).sign(s),
    table: () => {
      const per = (place, name) => [name, place.ships, place.paid ? cr(place.paid) : '', place.cost ? cr(place.cost) : '', cr(place.left), cr(place.each), place.each > 0 ? `${(price * place.ships / place.left).toFixed(1)} weeks` : 'never']
      const sells = (one, who) => per(one, `${who}, ${one.plates} plates at ${cr(one.price)}`), between = list => `weeks ${Math.ceil(Math.min(...list))} to ${Math.ceil(Math.max(...list))}`
      const now = { ships: exchange.ships, paid: exchange.back, cost: exchange.out + exchange.wrecks, left: exchange.net, each: Math.round(exchange.net / exchange.ships) }
      const bill = (job, ships, each) => [`First trips, ${jobs[job].name}, ${cr(each)} a ship`, ships, '', cr(ships * each), '', '', '']
      return {
        head: ['', 'Ships', 'Comes in, a week', 'Goes out, a week', 'Left, a week', 'One ship, a week', `Earns back ${cr(price)} in`],
        rows: [
          ...open.slice(0, 3).map((one, i) => sells(one, `Exchange, buyer ${i + 1}`)), per(open[3], `Freight, ${open[3].loads} loads at Kestrel`),
          ['All open places', all, '', '', cr(gain(all)), '', ''], sells(next, 'Exchange, next buyer'), ['One plate, to bring it', '', '', cr(plate), '', '', ''],
          ...L.places.free.map(({ job, ships }) => [`Free: ${jobs[job].name}`, ships, '', '', '', '', '']), ['Left over', over, '', '', '', '', ''],
          bill(exchange.id, plates.ships, first[0].each), bill(freight.id, loads.ships, first[1].each), ['Up front, back after one trip', all, '', cr(before(all)), '', '', ''],
          per(now, 'Exchange now, lost ship counted'), [`${span} weeks like this one: paid back`, back.length, '', '', '', '', between(back)], [`${span} weeks like this one: lost`, gone.length, '', '', '', '', between(gone)],
          ...lost.map(ship => [`Lost this week, ${jobs[ship.job].name}`, 1, '', cr(ship.value), '', '', '']), ['All four lost ships', lost.length, '', cr(wrecks), '', '', ''],
          ['Bought again, paid', '', '', cr(again.paid), '', '', ''], ['Bought again, still to pay', '', '', cr(again.owed), '', '', ''],
          ['Net income of the week', '', '', '', cr(L.result), '', ''], ['Wallet: net income, lost ships back in, new ships paid, Vega and Kestrel not settled yet', '', cr(L.result + wrecks + docking), cr(again.paid + jobs.vega.back), cr(L.result + wrecks + docking - again.paid - jobs.vega.back), '', ''],
        ],
      }
    },
  })
}
