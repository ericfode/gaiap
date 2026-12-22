{
  const { G } = globalThis
  const { cr, num, clamp, sum, range, lantern: L } = G

  const jobs = Object.fromEntries(L.jobs.map(job => [job.id, job]))
  const whole = centi => G.snap(centi, 100)
  const signed = centi => cr(whole(centi), { sign: true })
  const brief = centi => num(centi / 100, { sign: true })
  const each = id => jobs[id].net / jobs[id].ships

  const last = L.wallet.laps.at(-2), now = L.result, change = now - last
  const plates = jobs.exchange.trips * 10, own = plates / jobs.exchange.ships
  const wreck = Math.max(...G.trips(jobs.salvage).map(trip => trip.end))
  const newest = L.monday.find(order => order.job === 'exchange').ships
  const dearer = (change - sum(L.monday, order => order.ships * each(order.job)) - wreck + L.unexplained) / (plates - newest * own)
  const orders = L.monday.map(({ job, ships, each: hoped }) => {
    const real = each(job) - (job === 'exchange' ? own * dearer : 0)
    return { id: job, name: jobs[job].name, note: `${ships} more ships`, ships, hoped, real, promise: ships * hoped, came: whole(ships * real), page: `job-${job}` }
  })
  const luck = [
    { id: 'price', name: 'Plate price', note: `${cr(Math.round(dearer), { sign: true })} each`, came: whole(plates * dearer) },
    { id: 'wreck', name: 'One wreck', note: 'found by Salvage', came: whole(wreck), page: 'job-salvage' },
  ]
  const gap = { id: 'gap', name: 'Unexplained', note: '', came: whole(-L.unexplained), page: 'trust' }
  const total = list => sum(list, one => one.came)
  const promised = sum(orders, order => order.promise), ours = total(orders), gift = total(luck), more = total([...orders, ...luck, gap])
  const failed = orders.filter(order => order.came < 0), good = orders.length - failed.length
  const items = [...orders, ...luck, gap]
  const levels = key => items.reduce((sums, one) => [...sums, sums.at(-1) + (one[key] ?? one.came)], [last])
  const real = levels('came'), dream = orders.reduce((sums, one) => [...sums, sums.at(-1) + one.promise], [last])
  const roof = Math.max(dream.at(-1), ...orders.map((order, i) => real[i] + order.promise))

  const ease = t => t * t * (3 - 2 * t)
  const lerp = (a, b, t) => a + (b - a) * t
  const part = (t, from, to) => ease(clamp((t - from) / (to - from), 0, 1))
  const looks = { ours: value => value < 0 ? 'short' : 'trade', luck: () => 'soft', gap: () => 'none' }

  const plan = v => {
    const tall = v.w < 700, columns = items.length + 2
    if (tall) {
      const k = v.w / (roof * 1.02), row = 62, thick = 24, head = 30
      const top = i => 4 + i * row + (i > 0 ? head : 0) + (i > orders.length ? head : 0) + (i > orders.length + luck.length ? 12 : 0)
      return { tall, w: v.w, k, thick, top, size: 16, h: top(columns - 1) + row - 8, at: (i, money) => [money * k, top(i) + 22] }
    }
    const gap = v.w * 0.034, wide = (v.w - gap * (columns - 1)) / columns, high = v.wide ? 262 : 236, k = high / roof, ground = 74 + high
    return { tall, w: v.w, k, wide, gap, ground, size: v.wide ? 16 : 14, h: ground + 50, at: (i, money) => [i * (wide + gap), ground - money * k] }
  }
  const slab = (p, i, from, to, look) => {
    const [low, high] = [Math.min(from, to), Math.max(from, to)], long = Math.max((high - low) * p.k, 2)
    const [x, y] = p.at(i, p.tall ? low : high)
    return p.tall ? G.box(x, y, long, p.thick, look) : G.box(x, y, p.wide, long, look)
  }
  const outline = (p, i, from, to, fade) => {
    const [low, high] = [Math.min(from, to), Math.max(from, to)], [x, y] = p.at(i, p.tall ? low : high), long = (high - low) * p.k
    const [w, h] = p.tall ? [long, p.thick] : [p.wide, long]
    return G.box(x + 1.25, y + 1.25, w - 2.5, h - 2.5, { fill: 'none', line: 'trade', size: 2.5, fade })
  }

  const weeks = (p, s) => {
    const end = items.length + 1, grown = part(s.step, -1, 0)
    return [[0, 'Last week', last], [end, 'This week', now]].map(([i, name, money]) => G.group([
      slab(p, i, 0, money * grown, { fill: 'ink' }),
      caption(p, i, { name, note: '', value: cr(whole(money)), level: money, up: true }),
    ], { k: `week-${i}` }))
  }

  const caption = (p, i, { name, note, value, level, up, hoped, peak, tone = 'ink', fade = 1, dream = 0 }) => {
    if (p.tall) {
      const y = p.top(i) + 14, words = G.width(name, p.size, 800)
      return [
        G.text(0, y, name, { size: p.size, weight: 800, halo: true }),
        note && G.text(words + 9, y, [note], { size: 15, tone: 'soft', room: p.w - words - 100, halo: true }),
        G.text(p.w, y, value, { size: p.size, weight: 700, at: 'end', tone, fade }),
        hoped && G.text(p.w, y, hoped, { size: p.size, weight: 600, at: 'end', fade: dream }),
      ]
    }
    const [x] = p.at(i, 0), middle = x + p.wide / 2, y = p.at(i, level)[1], line = p.size * 1.25
    return [
      G.text(middle, p.ground + 21, name, { size: p.size, weight: 800, at: 'middle' }),
      note && G.text(middle, p.ground + 21 + line, note, { size: p.size - 1, tone: 'soft', at: 'middle' }),
      G.text(middle, up ? y - 9 : y + p.size + 4, value, { size: p.size + 1, weight: 800, at: 'middle', tone, fade }),
      hoped && G.text(middle, p.at(i, peak)[1] - 9, hoped, { size: p.size, weight: 600, at: 'middle', fade: dream }),
    ]
  }

  const given = (p, s) => orders.map((order, i) => {
    const seen = part(s.step, 0.1 + i * 0.25, 0.4 + i * 0.25), came = part(s.step, 1.1 + i * 0.25, 1.4 + i * 0.25), moved = part(s.step, 1.1 + (i - 1) * 0.25, 1.4 + (i - 1) * 0.25)
    const from = lerp(dream[i], real[i], moved), bad = order.came < 0
    if (!seen) return null
    return G.group([
      outline(p, i + 1, from, from + order.promise * seen, 1),
      came > 0 && slab(p, i + 1, from, from + order.came * came, { fill: looks.ours(order.came) }),
      caption(p, i + 1, {
        name: order.name, note: order.note, value: brief(order.came), up: !bad, tone: bad ? 'short' : 'ink', fade: came,
        level: bad ? from + order.came : from + Math.max(order.promise, order.came), hoped: brief(order.promise), peak: from + order.promise, dream: 1 - came,
      }),
    ], { fade: seen, k: `order-${order.id}` })
  })

  const nobody = (p, s) => [...luck, gap].map((one, n) => {
    const i = orders.length + n, grown = part(s.step, 2.15 + n * 0.22, 2.45 + n * 0.22), from = real[i]
    if (!grown) return null
    const look = one === gap ? { fill: 'none', line: 'ink', size: 2, dash: '5 4' } : { fill: 'soft' }
    return G.group([
      slab(p, i + 1, from, from + one.came * grown, look),
      caption(p, i + 1, { name: one.name, note: one.note, value: brief(one.came), up: one.came > 0, level: from + one.came }),
    ], { fade: Math.min(1, grown * 2), k: `luck-${one.id}` })
  })

  const threads = (p, s) => range(items.length + 1).map(i => {
    const shown = i <= orders.length ? part(s.step, 0.1 + i * 0.25, 0.4 + i * 0.25) : part(s.step, 2.15 + (i - 4) * 0.22, 2.45 + (i - 4) * 0.22)
    const level = i < dream.length ? lerp(dream[i], real[i], part(s.step, 1.1 + (i - 1) * 0.25, 1.4 + (i - 1) * 0.25)) : real[i]
    const fade = i === orders.length ? part(s.step, 2, 2.3) : i === items.length ? part(s.step, 2.7, 3) : shown
    if (!fade) return null
    if (p.tall) {
      const [x, y] = p.at(i, level)
      return G.rule(x, y + p.thick, x, p.at(i + 1, 0)[1], { tone: 'ink', size: 1.5, dash: '2 4', fade })
    }
    const [x, y] = p.at(i, level)
    return G.rule(x + p.wide, y, p.at(i + 1, level)[0], y, { tone: 'ink', size: 1.5, dash: '2 4', fade })
  })

  const heads = (p, s) => {
    const list = [
      { from: 1, to: orders.length, text: s.step < 1.5 ? `Three orders promised ${signed(promised)}` : `Our orders ${signed(ours)}`, fade: part(s.step, 0.6, 0.9) * (1 - 2 * Math.max(0, 0.5 - Math.abs(s.step - 1.5))) },
      { from: orders.length + 1, to: orders.length + luck.length, text: `Luck ${signed(gift)}`, fade: part(s.step, 2.6, 2.9) },
    ]
    return list.map(({ from, to, text, fade }) => p.tall
      ? G.text(0, p.top(from) - 12, text, { size: 18, weight: 800, halo: true, fade })
      : G.group([G.span(p.at(from, 0)[0], p.at(to, 0)[0] + p.wide, 34, { label: text, size: p.size + 3, weight: 800, tick: 8 })], { fade }))
  }

  const better = (p, s) => {
    const fade = 1 - part(s.step, 0, 0.25)
    if (!fade) return null
    if (p.tall) {
      const from = [last * p.k, p.top(0) + 52], to = [now * p.k, p.top(items.length + 1) + 16]
      return G.group([G.arrow([from, to], { tone: 'build', size: 4 }), G.text(0, (from[1] + to[1]) / 2, signed(more), { size: 27, weight: 800, tone: 'build', halo: true })], { fade, k: 'better' })
    }
    const [x0, y0] = p.at(0, last), [x1, y1] = p.at(items.length + 1, now), from = [x0 + p.wide + 14, y0], to = [x1 - 14, y1]
    return G.group([
      G.arrow([from, to], { tone: 'build', size: 4 }),
      G.text((from[0] + to[0]) / 2, (y0 + y1) / 2 - 26, signed(more), { size: p.w > 900 ? 52 : 38, weight: 800, at: 'middle', tone: 'build' }),
    ], { fade, k: 'better' })
  }

  const spots = (p, s) => items.map((one, i) => {
    const shown = i < orders.length ? s.step >= 1 : s.step >= 3
    if (!shown || s.step % 1) return null
    const [x, y] = p.tall ? [0, p.top(i + 1) - 2] : [p.at(i + 1, 0)[0] - 6, 50]
    return G.box(x, y, p.tall ? p.w : p.wide + 12, p.tall ? 54 : p.h - 50, { fill: 'transparent', tap: `look:${one.id}`, on: s.look === one.id, label: `${one.name}, ${signed(one.came)}` })
  })

  const reason = one => {
    if (one.id === 'price') return { note: `${num(plates)} plates sold for ${cr(Math.round(dearer))} more than last week.`, open: ['levers', 'What moves the price?'], say: 'The market did this. Next week it can take it back.' }
    if (one.id === 'wreck') return { note: 'One rich find among 44 trips.', open: [one.page, 'See the trip'], say: 'Salvage was not sent there on purpose, and the next wreck may be empty.' }
    if (one === gap) return { note: 'No job owns up to it.', open: [one.page, 'How it was searched'], say: 'It is too small to change any of these answers.' }
    const kept = one.came >= one.promise
    return {
      note: `Promised ${brief(one.promise)}, ${kept ? 'and it brought more' : 'and it did the opposite'}.`, open: [one.page, `Open ${one.name}`],
      say: `Each of the ${one.ships} ships was to bring ${cr(whole(one.hoped))} and ${one.real < 0 ? `lost ${cr(whole(-one.real))}` : `brought ${cr(whole(one.real))}${one.id === 'exchange' ? ' at last week\u2019s plate price' : ''}`}.`,
    }
  }
  const [bad] = failed
  const scenes = [
    { sign: { state: 'unknown', word: 'Was that us?', figure: signed(more), note: 'Better than last week.' }, say: `Last week ended at ${cr(whole(last))}, this week at ${cr(whole(now))}. A better week does not prove that the orders were good.` },
    { sign: { state: 'unknown', word: 'Promised', figure: signed(promised), note: 'Written down before the ships left.' }, say: `Last Monday ${sum(orders, order => order.ships)} idle ships got work. Each order said what it should bring, so today it can be checked.` },
    { sign: { state: 'short', word: bad.name, figure: signed(bad.came), note: `It was to bring ${signed(bad.promise)}.`, open: [bad.page, 'What went wrong?'] }, say: `${G.list(orders.filter(order => order.came >= 0).map(order => order.name))} brought more than promised. ${bad.name} ate all of it.` },
    { sign: { state: 'short', word: `${G.capital(G.word(good))} of ${G.word(orders.length)} worked`, figure: signed(ours), note: `${bad.name} ate more than the others made.`, open: [bad.page, 'Close it'] }, say: `The week was better only because plates sold for ${cr(Math.round(dearer))} more and one wreck paid ${cr(whole(wreck))}. Nobody ordered that, so do not count on it again.` },
  ]
  const told = s => {
    const one = s.look && items.find(item => item.id === s.look)
    if (!one) return scenes[Math.round(s.step)]
    const { note, open, say } = reason(one)
    return { sign: { state: one === gap ? 'unknown' : one.came < 0 ? 'short' : 'funded', word: one.name, figure: signed(one.came), note, open }, say }
  }

  G.figure('worked', {
    claim: `The week was better, but our orders cost ${cr(-ours)}`,
    rule: ['1007', '1003', '504'],
    chip: () => ({ state: 'short', figure: signed(ours), word: `${G.word(good)} worked, ${G.word(failed.length)} did not` }),
    state: { step: 0, look: '' },
    rest: { step: 3, look: '' },
    enter: () => G.walk(0, 3, 4200),
    pick: { step: (now, value) => ({ set: { step: value, look: '' }, ms: 500 + 900 * Math.abs(value - now.step), ease: t => t }) },
    tap: { look: (now, id) => ({ set: { look: now.look === id ? '' : id }, ms: 160 }) },
    topic: s => s.look && 'What came of it?',
    draw(s, v) {
      const p = plan(v)
      return {
        h: p.h,
        body: [
          !p.tall && G.rule(0, p.ground, p.w, p.ground, { tone: 'ink', size: 2 }),
          threads(p, s),
          weeks(p, s),
          given(p, s),
          nobody(p, s),
          heads(p, s),
          better(p, s),
          spots(p, s),
        ],
      }
    },
    controls: [{ kind: 'steps', key: 'step', label: 'From a better week to the reason', names: ['A better week', 'What we promised', 'What came of it', 'What was luck'] }],
    say: s => told(s).say,
    sign: s => told(s).sign,
    table: () => ({
      head: ['', 'Promised', 'Came', 'Difference'],
      rows: [
        ['Last week', '', cr(whole(last)), ''],
        ...orders.map(order => [`${order.name}, ${order.note}`, signed(order.promise), signed(order.came), signed(order.came - order.promise)]),
        ...luck.map(one => [`${one.name}, ${one.note}`, '', signed(one.came), '']),
        ['Unexplained', '', signed(gap.came), ''],
        ['This week', '', cr(whole(now)), ''],
      ],
    }),
  })
}
