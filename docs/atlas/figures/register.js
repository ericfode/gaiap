{
  const { G } = globalThis
  const { cr } = G
  const opening = 0, issued = 100, retired = 0, lot = 40, perShare = 2
  const first = 10, record = 40, last = 62, payday = { kestrel: 65, vega: 60 }
  const count = opening + issued - retired
  const strands = count / 10, moving = lot / 10, staying = strands - moving, bend = 20

  const holds = (s, day) => {
    const vega = (day >= s.buy ? lot : 0) - (day >= s.sell ? lot : 0)
    return { kestrel: count - vega, vega }
  }
  const dividend = s => {
    const { kestrel, vega } = holds(s, record)
    return { kestrel: kestrel * perShare, vega: vega * perShare }
  }

  const wide = w => {
    const roomy = w >= 900, size = roomy ? 17 : 15, pitch = roomy ? 9 : 8, left = 26
    const k = (w - left - 108) / (last - first)
    const top = 124, low = top + pitch * strands + 92
    const upper = top - 36, lower = low + pitch * moving + 48
    return {
      size, pitch, k, top, low, upper, lower, high: lower + 46, apart: pitch * moving + 50, clear: pitch * 2 + 16,
      at: (day, across) => [left + (day - first) * k, across],
      line: [42, lower],
      lanes: [[0, 42, w, top + pitch * strands - 28], [0, low - 14, w, lower + 60 - low]],
    }
  }
  const tall = w => {
    const [pitch, top, low] = w < 460 ? [7, 42, 170] : [10, 52, 240]
    const k = 8.6, end = 102 + (payday.kestrel - first) * k
    return {
      size: 15, pitch, k, top, low, upper: 18, lower: low + pitch * moving + 26, high: end, apart: pitch * moving + 40, clear: 45, upright: true,
      at: (day, across) => [across, 62 + (day - first) * k],
      line: [18, w],
      lanes: [[0, 0, top + pitch * strands + 10, end], [low - 14, 0, w - low + 14, end]],
    }
  }
  const layout = w => w < 620 ? tall(w) : wide(w)

  const limits = (set, which) => {
    const edge = Math.ceil((bend * 2 + set.pitch * 1.5) / set.k), apart = Math.ceil(set.apart / set.k)
    return which === 'buy' ? [first + edge, last - edge - apart] : [first + edge + apart, last - edge]
  }
  const keepOff = (day, clear, way) => Math.abs(day - record) >= clear ? day : record + clear * (way || (day < record ? -1 : 1))
  const move = (from, which, day, set, way = 0) => {
    const apart = Math.ceil(set.apart / set.k), clear = Math.ceil(set.clear / set.k)
    const moved = keepOff(G.clamp(Math.round(day), ...limits(set, which)), clear, way)
    return which === 'sell'
      ? { sell: moved, buy: keepOff(Math.min(from.buy, moved - apart), clear, -1) }
      : { buy: moved, sell: keepOff(Math.max(from.sell, moved + apart), clear, 1) }
  }
  const near = (set, day) => Math.abs(day - record) * set.k < set.clear - 1
  const settle = [{ set: { pay: 0 }, ms: 0 }, { set: { pay: 1 }, ms: 1300 }]

  const pens = size => ({ bold: { size, weight: 700 }, quiet: { size: size - 1, tone: 'soft' } })
  const opener = (x, y, { bold, quiet }) => [G.text(x, y, 'Kestrel', bold), G.text(x, y + bold.size + 3, `${count} shares`, quiet)]

  const flat = (set, s, held, paid, w) => {
    const { size, top, low, upper, lower, pitch, k } = set
    const X = day => set.at(day, 0)[0]
    const { bold, quiet } = pens(size)
    const gap = (top + pitch * strands + low) / 2
    const beside = (day, way, texts) => {
      const inside = Math.sign(day - record) === -way, side = inside ? -way : way
      const x = X(day) + side * 26
      const place = { at: side < 0 ? 'end' : 'start', room: inside ? (s.sell - s.buy) * k - pitch * 2 - 32 : side < 0 ? x - 4 : w - x - 4 }
      return !near(set, day) && [G.text(x, gap - 2, texts, { ...bold, ...place }), G.text(x, gap + size, [`day ${Math.round(day)}`, Math.round(day)], { ...quiet, ...place })]
    }
    const payment = (amount, day, y) => s.pay === 1 && [
      G.text(X(day) + 9, y, cr(amount), { size: size + 7, weight: 800, at: 'end' }),
      G.text(X(day) + 1 - G.width(cr(amount), size + 7, 800), y, amount ? `paid on day ${day}` : 'no dividend', { ...quiet, at: 'end' }),
    ]
    const onRecord = (y, shares) => G.text(X(record) - 14, y, `${shares} shares`, { ...bold, at: 'end', mid: true })
    return [
      opener(15, top - 40, { bold, quiet }), G.text(15, low + pitch * moving / 2, 'Vega', { ...bold, mid: true }),
      G.text(X(record), 28, `Record date, day ${record}`, { ...bold, at: 'middle' }),
      beside(s.buy, -1, ['Vega buys 40', 'buys 40', 'buys']), beside(s.sell, 1, ['Vega sells 40', 'sells 40', 'sells']),
      onRecord(upper, held.kestrel), onRecord(lower, held.vega),
      G.text(X(last) + 18, top + pitch * 5, `${count} shares`, { ...quiet, mid: true }),
      payment(paid.kestrel, payday.kestrel, upper - 18), payment(paid.vega, payday.vega, lower + 32),
    ]
  }

  const standing = (set, s, held, paid, w) => {
    const { size, top, low, pitch, lower } = set
    const Y = day => set.at(day, 0)[1]
    const { bold, quiet } = pens(size)
    const x = lower + 18
    const beside = (day, texts) => !near(set, day) && [G.text(x, Y(day) - 2, texts, { ...bold, room: w - x - 2 }), G.text(x, Y(day) + size, `day ${Math.round(day)}`, quiet)]
    const crossing = near(set, s.buy) || near(set, s.sell)
    const payment = (from, day, amount) => s.pay === 1 && [
      G.text(from, Y(day) + 6, cr(amount), { size: 21, weight: 800 }),
      G.text(from, Y(day) + 24, amount ? `paid, day ${day}` : 'no dividend', quiet),
    ]
    return [
      opener(14, 22, { bold, quiet }), G.text(low, 22, 'Vega', bold),
      G.text(w - 6, Y(record) - 12, [`Record date, day ${record}`, 'Record date'], { size: 14, weight: 700, at: 'end', room: w - low - pitch * moving - 9 }),
      beside(s.buy, ['Vega buys 40', 'buys 40']), beside(s.sell, ['Vega sells 40', 'sells 40']),
      !crossing && [G.text(top + pitch * held.kestrel / 10 + (held.vega ? 6 : 14), Y(record) + 25, held.kestrel, bold), G.text(x, Y(record) + 25, held.vega, bold)],
      G.text(top + pitch * strands + 14, Y(last) + 6, count, bold),
      payment(36, payday.kestrel, paid.kestrel), payment(x, payday.vega, paid.vega),
    ]
  }

  G.figure('register', {
    claim: 'Shares change hands and the count stays the same',
    rule: ['903', '902'],
    state: { buy: 30, sell: 50, pay: 1 },
    draw(s, v) {
      const set = layout(v.w)
      const { upright, at, pitch, top, low, upper, lower, lanes } = set
      const held = holds(s, record), paid = dividend(s)
      const slot = i => top + pitch * (i + 0.5)
      const home = slot(staying + (moving - 1) / 2), away = low + pitch * moving / 2
      const loop = [[first, home], [s.buy, home], [s.buy, away], [s.sell, away], [s.sell, home], [last, home]].map(p => at(...p))
      const line = { tone: 'fund', size: pitch - 2, cap: 'butt' }
      const capsule = (day, from, shares) => {
        const [x, y] = at(day, from + pitch * shares / 20), long = pitch * (shares / 10 - 1)
        return G.stop(x, y, { r: pitch, ...(upright ? { wide: long } : { tall: long }) })
      }
      const owed = (across, day, amount) => {
        const ends = [at(record, across), at(day, across)], path = G.path(ends)
        return [
          G.track(ends, { tone: 'ink', size: amount / 10, style: 'planned', cap: 'butt', back: 'zone' }),
          G.stop(...ends[1], { r: Math.max(9, amount / 20 + 2) }),
          s.pay > 0 && s.pay < 1 && [
            G.train(path, s.pay, { tone: 'ink', long: 34, high: 18 }),
            !upright && G.text(Math.max(path.at(s.pay).x, ends[0][0] + 34), across - 20, cr(amount), { size: 14, weight: 700, at: 'middle' }),
          ],
        ]
      }
      const knob = (which, label) => {
        const [least, most] = limits(set, which)
        return G.knob(...at(s[which], (top + pitch * strands + low) / 2), { r: 17, way: upright ? 'v' : 'h', grab: `trade:${which}`, label, now: v.now[which], low: least, high: most })
      }
      const [a, b] = [set.line[0] - (upright ? paid.kestrel / 20 : 0), set.line[1] + (upright ? 0 : paid.vega / 20)].map(across => at(record, across))
      return {
        h: set.high,
        body: [
          lanes.map(lane => G.zone(...lane, { cut: 18 })),
          G.range(staying).map(i => G.track([at(first, slot(i)), at(last, slot(i))], line)),
          G.range(moving).map(i => G.track(loop, { ...line, r: bend, by: (i - (moving - 1) / 2) * pitch * (upright ? -1 : 1) })),
          G.rule(...a, ...b, { tone: 'ink', size: 4 }),
          G.group([
            owed(upper, payday.kestrel, paid.kestrel), held.vega > 0 && owed(lower, payday.vega, paid.vega),
            capsule(first, top, count), capsule(last, top, count), capsule(record, top, held.kestrel), held.vega > 0 && capsule(record, low, held.vega),
            (upright ? standing : flat)(set, s, held, paid, v.w),
          ]),
          knob('buy', 'The day Vega buys'), knob('sell', 'The day Vega sells'),
        ],
      }
    },
    grab: { trade: (now, p, which, v) => {
      const set = layout(v.w)
      return move(p.began, which, p.began[which] + (set.upright ? p.dy : p.dx) / set.k, set)
    } },
    drop: { trade: () => settle },
    nudge: { trade: (now, { dx, dy }, which, v) => {
      const set = layout(v.w), step = set.upright ? dx - dy : dx + dy
      return move(now, which, now[which] + step, set, step)
    } },
    enter: () => settle,
    say: s => {
      const { vega, kestrel } = dividend(s)
      if (vega) return `Vega sells on day ${s.sell} and is still paid ${cr(vega)} on day ${payday.vega}. Each share pays ${cr(perShare)} to whoever holds it on the record date.`
      return s.sell < record
        ? `Vega sells on day ${s.sell}, before the record date. Kestrel holds all ${count} shares that day, so the whole ${cr(kestrel)} goes to Kestrel.`
        : `Vega buys on day ${s.buy}, after the record date. The shares arrive without this dividend, so the whole ${cr(kestrel)} goes to Kestrel.`
    },
    sign: () => ({ state: 'holds', word: 'The count holds', figure: count, note: `${opening} at the start, ${issued} issued, ${retired} retired.` }),
    tries: [
      { name: 'Vega sells on day 50', set: { buy: 30, sell: 50 } },
      { name: 'Sells on day 34', set: { buy: 22, sell: 34 } },
      { name: 'Buys on day 46', set: { buy: 46, sell: 55 } },
    ],
    table: s => {
      const { kestrel, vega } = dividend(s)
      const rows = [
        [first, `${issued} shares are issued`], [s.buy, 'Vega buys 40'], [s.sell, 'Vega sells 40'],
        [record, `Record date, ${cr(count * perShare)} is owed`], [payday.kestrel, `Kestrel is paid ${cr(kestrel)}`], vega > 0 && [payday.vega, `Vega is paid ${cr(vega)}`],
      ].filter(Boolean).sort((a, b) => a[0] - b[0])
      return { head: ['Day', '', 'Kestrel', 'Vega', 'Count'], rows: rows.map(([day, text]) => [day, text, holds(s, day).kestrel, holds(s, day).vega, count]) }
    },
  })
}
