{
  const { G } = globalThis
  const { gaiap, cr, amount } = G

  const paid = 10000
  const money = cr(paid)
  const trade = [{ unidentifiedIn: { amount: paid } }, { identifyRevenue: { amount: paid } }]
  const sources = {
    game: { name: 'Game', full: 'Game station', option: 'A game station', from: 'the game', tone: 'trade', events: trade, inside: 0, say: `A game station pays Lantern ${money} for a job. No player gave it up, so it is new money.` },
    buyer: { name: 'Buyer', option: 'A buyer', from: 'a buyer', tone: 'trade', events: trade, inside: 1, say: `Another faction pays Lantern ${money} for a delivery. Lantern earned it and the buyer spent it, so nothing is new.` },
    owners: { name: 'Owners', option: 'Its owners', from: 'owners', tone: 'fund', events: [{ capital: { amount: paid } }], inside: 1, say: `Lantern’s owners put in ${money}. That is funding, and nobody has earned anything yet.` },
    lender: { name: 'Lender', option: 'A lender', from: 'a lender', tone: 'fund', events: [{ loan: { principal: paid } }], inside: 1, say: `A lender gives Lantern ${money}. Lantern has to pay it back, so nobody has earned anything yet.` },
  }
  const factions = ['Lantern', 'Quarry', 'Kestrel', 'Vega']
  const payments = [
    { ask: 'Lantern buys ore', say: `Lantern spends the ${money} on ore, and Quarry earns it.` },
    { ask: 'Quarry pays for freight', say: `Quarry spends the ${money} on freight, and Kestrel earns it.` },
    { ask: 'Kestrel pays for repairs', say: `Kestrel spends the ${money} on repairs, and Vega earns it.` },
    { ask: 'Vega pays its taxes', say: `Vega pays the ${money} in tax, and it leaves the game.` },
  ]

  const earned = events => gaiap.earnings(gaiap.run(gaiap.books(), events))
  const reports = (source, at) => factions.slice(0, at + 1).map((name, i) => ({ name, from: i ? factions[i - 1] : sources[source].from, income: earned(i ? trade : sources[source].events) }))
  const totals = (source, at) => {
    const income = G.sum(reports(source, at), report => report.income)
    const fresh = at < 0 || sources[source].inside ? 0 : paid
    return { income, fresh, moved: income - fresh }
  }

  const upright = w => {
    const [start, step] = [92, 52]
    const deep = (w - 152) / 2
    return {
      upright: true, start, step, end: start + step * 4, line: 30, near: 2, far: 134, most: 24, half: 26, deep, lanes: [142, 150 + deep], high: 362,
      stops: [44, ...G.range(4).map(i => start + step * (i + 0.5)), 336],
    }
  }
  const level = (w, wide) => {
    const [start, rest, out, half] = wide ? [168, 168, 67, 48] : [92, 104, 45, 42]
    const step = (w - start - rest) / 4, first = wide ? 180 : 204
    return {
      wide, start, step, end: w - rest, line: 104, near: 24, far: 144, most: 2, half, deep: 50, lanes: [first, first + 68], high: first + 122,
      stops: [out, ...G.range(4).map(i => start + step * (i + 0.5)), w - out],
    }
  }
  const plan = w => w < 640 ? upright(w) : level(w, w >= 900)

  const spot = ({ stops }, t) => {
    const i = G.clamp(Math.floor(t + 1), 0, stops.length - 2)
    return G.mix(stops[i], stops[i + 1], t + 1 - i)
  }
  const point = ({ upright, line }, along) => upright ? [line, along] : [along, line]
  const cell = ({ upright, start, step, deep, lanes }, i, lane, part = 1) => upright
    ? { x: lanes[lane], y: start + step * i + 1, wide: deep, high: Math.max(0, step * part - 2) }
    : { x: start + step * i + 1, y: lanes[lane], wide: Math.max(0, step * part - 2), high: deep }

  const train = (set, along, tone) => {
    const [x, y] = point(set, along)
    const { upright, half } = set, high = upright ? 22 : 18
    const tip = way => upright ? `M${x - 5} ${y + way * 12}l5 ${way * 5} 5 ${-way * 5}` : `M${x + way * (half - 14)} ${y - 5}l${way * 5} 5l${-way * 5} 5`
    return [
      G.box(x - half - 3, y - high - 3, half * 2 + 6, high * 2 + 6, { r: 11, fill: 'ground' }),
      G.box(x - half, y - high, half * 2, high * 2, { r: 8, fill: tone }),
      G.shape(tip(-1), { line: 'ground', size: 2.5 }), G.shape(tip(1), { line: 'ground', size: 2.5 }),
      G.text(x, y, upright ? amount(paid) : cr(paid), { size: 16, weight: 800, at: 'middle', mid: true, tone: 'ground' }),
    ]
  }

  const zone = (set, from) => {
    const [x, y, wide, high] = set.upright ? [set.near, from, set.far - set.near, set.end - from] : [from, set.near, set.end - from, set.far - set.near]
    const cut = set.upright ? 10 : 18, tab = G.width('All players', 14, 700) + 16
    const left = set.upright ? x + wide - cut - tab : x + cut
    return [
      G.zone(x, y, wide, high, { cut, line: 'ink', size: 3 }),
      G.box(left, y - 22, tab, 23, { fill: 'ink' }),
      G.text(left + 8, y - 5.5, 'All players', { size: 14, weight: 700, tone: 'ground' }),
    ]
  }

  const map = (s, source, set) => {
    const { start, end, line, stops, wide, upright } = set
    const at = spot(set, s.t)
    const names = [wide && source.full || source.name, ...factions, 'Taxes']
    const track = (from, to, look) => to > from && G.track([point(set, from), point(set, to)], { size: 12, ...look })
    const crossed = edge => at > edge + 34 && G.dot(...point(set, edge), 8, { line: 'ink', size: 4 })
    return [
      zone(set, G.mix(start, set.most, s.inside)),
      G.group([
        track(Math.max(at, stops[1]), stops[5], { style: 'planned' }),
        track(at, stops[1], { tone: source.tone, style: 'planned' }),
        track(stops[1], at),
        track(stops[0], Math.min(at, stops[1]), { tone: source.tone }),
        s.inside < 0.5 && crossed(start), crossed(end),
      ]),
      stops.map((along, i) => G.stop(...point(set, along), { r: upright ? 9 : 11, ...i && { tap: `to:${i - 1}`, label: `Send the ${money} to ${names[i]}` } })),
      names.map((name, i) => upright
        ? G.text(line + 41, stops[i], name, { size: 15, weight: 700, mid: true })
        : G.text(stops[i], line - 32, name, { size: 17, weight: 700, at: 'middle' })),
      G.group(train(set, at, s.t > 3.96 ? 'soft' : s.t > 0.02 ? 'trade' : source.tone), { grab: 'train', label: `The ${money}`, now: s.t, low: 0, high: 4 }),
    ]
  }

  const block = ({ x, y, wide, high }, look, name, note) => {
    const room = wide - 10, small = wide < 120 ? 13 : 14
    const below = G.fit(note, room, small)
    const text = (dy, words, size, weight) => G.text(x + wide / 2, y + high / 2 + dy, words, { size, weight, at: 'middle', mid: true, tone: look.ink ?? 'ground', room })
    return [G.box(x, y, wide, high, look), text(below ? -9 : 0, name, 16, 700), below && text(11, below, small, 500)]
  }

  const total = ({ upright }, [x, y], value, words, w) => [
    G.text(x, y, cr(value), { size: 22, weight: 800 }),
    upright ? G.text(x, y + 20, words, { size: Math.min(14, (w - x) / G.width(words, 1, 600)), weight: 600 }) : G.text(x + G.width(cr(value), 22, 800) + 6, y, words, { size: 17, weight: 600 }),
  ]

  const why = (at, { fresh, moved }) => {
    if (at < 0) return null
    if (at === 4) return fresh ? 'All of it has left again, as tax' : `And ${money} has left the game, as tax`
    if (moved) return `${fresh ? 'The other' : 'All'} ${cr(moved)} was another faction’s spending`
    return fresh ? 'No other player had to spend it' : 'It only moved from one player to another'
  }

  const sums = (s, source, set, w) => {
    const { upright, wide, start, step, lanes, deep } = set
    const at = Math.floor(s.t + 0.03), part = at < 3 ? G.clamp(s.t - at, 0, 1) : 0
    const sum = totals(source, at)
    const name = (who, value) => upright ? amount(value) : `${who} ${amount(value)}`
    const next = cell(set, at + 1, 0, part)
    const beside = start + step + 14
    const [income, fresh, note] = upright
      ? [[lanes[0], 60], [lanes[1], 60], [lanes[1], start + step + 22]]
      : [wide ? [start + step * (Math.min(at, 3) + 1 + part) + 14, lanes[0] + 33] : [start, lanes[0] - 13], [beside, lanes[1] + 20], [beside, lanes[1] + 41]]
    const game = sum.fresh ? { fill: at === 4 ? 'soft' : 'ink' } : { fill: 'ground', line: 'rule', dash: '6 6', size: 2.5, ink: 'soft' }
    return [
      reports(source, at).map((report, i) => report.income
        ? block(cell(set, i, 0), { fill: 'trade' }, name(report.name, report.income), [`from ${report.from}`, report.from])
        : block(cell(set, i, 0), { fill: 'fund' }, 'Not income', [`${amount(paid)} from ${report.from}`, `from ${report.from}`])),
      part > 0.03 && G.box(next.x + 1, next.y + 1, next.wide - 2, next.high - 2, { fill: 'ground', line: at < 0 ? sources[source].tone : 'trade' }),
      block(cell(set, 0, 1), game, amount(sum.fresh), ['from the game', 'the game']),
      total(set, income, sum.income, 'of income', w), total(set, fresh, sum.fresh, 'of new money', w),
      G.text(...note, why(at, sum), { size: upright ? 14 : 15, tone: 'soft', wrap: upright ? deep : w - beside }),
    ]
  }

  const ride = to => G.range(to + 1).map(t => ({ set: { t }, ms: 750 }))

  G.figure('sources', {
    claim: 'One faction’s income is another’s spending',
    rule: ['105'],
    state: { source: 'game', t: 2, inside: 0 },
    enter: now => [{ set: { t: -1 }, ms: 0 }, ...ride(now.t)],
    draw(s, v) {
      const set = plan(v.w)
      return { h: set.high, body: [map(s, sources[v.now.source], set), sums(s, v.now.source, set, v.w)] }
    },
    grab: {
      train: (now, p, _, v) => {
        const { stops, upright } = plan(v.w)
        const along = upright ? p.y : p.x
        const i = G.clamp(stops.findLastIndex(stop => stop <= along), 1, 4)
        return { t: G.clamp(i - 1 + (along - stops[i]) / (stops[i + 1] - stops[i]), 0, 4) }
      },
    },
    nudge: { train: (now, { dx, dy }, _, v) => ({ t: G.clamp(Math.round(now.t) + (plan(v.w).upright ? dx - dy : dx + dy), 0, 4) }) },
    drop: { train: now => ({ t: Math.round(now.t) }) },
    tap: { to: (now, at) => ({ set: { t: Number(at) }, ms: 900 }) },
    press: { next: now => now.t < 4 ? { set: { t: Math.round(now.t) + 1 }, ms: 1000 } : [{ set: { t: -1 }, ms: 0 }, ...ride(0)] },
    pick: {
      source: (now, source) => [{ set: { source, t: -1 }, ms: 0 }, { set: { inside: sources[source].inside }, ms: 400 }, ...ride(Math.round(now.t))],
    },
    say(now) {
      const at = Math.round(now.t)
      const { income, fresh, moved } = totals(now.source, at)
      if (!(at > 0)) return sources[now.source].say
      if (at === 4) return `${payments[3].say} ${fresh ? `The four earned ${cr(income)} between them, and none of it is left.` : `The players together now hold ${money} less.`}`
      return `${payments[at - 1].say} A report for the whole galaxy counts ${fresh ? `${cr(fresh)} as new money and ${cr(moved)} as turnover, credits that changed hands.` : `this ${cr(income)} of income as turnover, credits that changed hands, and none of it as new money.`}`
    },
    controls: (now, v) => [
      { kind: 'choice', key: 'source', label: `Who pays Lantern the ${money}?`, options: Object.entries(sources).map(([key, { name, option }]) => [key, v.wide ? option : name]) },
      { kind: 'press', name: 'next', label: payments[Math.round(now.t)]?.ask ?? 'Start again' },
    ],
    table: now => {
      const at = Math.round(now.t)
      const { income, fresh } = totals(now.source, at)
      return {
        head: ['', 'Income', 'Paid by'],
        rows: [...reports(now.source, at).map(report => [report.name, cr(report.income), G.capital(report.from)]), ['Added up', cr(income), ''], ['New money', cr(fresh), '']],
      }
    },
  })
}
