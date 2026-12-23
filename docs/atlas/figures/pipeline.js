{
  const { G } = globalThis
  const { h, cr, amount } = G
  const paid = 10000, units = 10, extra = 800, fee = 150

  const facts = [
    {
      step: `Paid ${amount(paid)}`, head: 'Receipt A', note: `paid ${cr(paid)} for ${G.word(units)} water`, receipt: 'A', from: 'cash', to: 'water', centi: paid, units, times: [100, 101, 102],
      say: `Holder, the link to the game, saw ${cr(paid)} leave and ${G.word(units)} water arrive. One fact changes two numbers.`,
    },
    {
      step: `${amount(extra)} extra`, head: 'No receipt', note: `a count finds ${cr(extra)} extra`, from: 'unknown', to: 'cash', centi: extra, times: [200],
      say: `Nobody saw these ${cr(extra)} arrive. They get a dashed line and stay out of profit until a receipt comes.`,
    },
    {
      step: 'Explained', head: 'Receipt B', note: `a guest had paid ${cr(extra)}`, receipt: 'B', from: 'guests', to: 'unknown', centi: extra, times: [300, 300, 301], about: 1, tie: 'explains',
      say: `Receipt B says a guest paid the ${cr(extra)}. A new entry explains the old one, and cash does not move again.`,
    },
    {
      step: 'Corrected', head: 'Receipt A again', note: `${cr(fee)} of it was a fee`, receipt: 'A', from: 'water', to: 'fees', centi: fee, times: [100, 450, 451], about: 0, tie: 'corrects',
      say: `Receipt A had a ${cr(fee)} fee inside it. A second entry corrects the first, which still says ${amount(paid)}.`,
    },
  ]
  const missing = { head: 'Ore came in', note: 'nobody noted its cost' }
  const lines = [
    { k: 'guests', name: 'Guests paid', counts: 'from' },
    { k: 'unknown', name: 'Unexplained', counts: 'from' },
    { k: 'cash', name: 'Cash change', counts: 'to' },
    { k: 'water', name: 'Water', counts: 'to' },
    { k: 'fees', name: 'Fees', counts: 'to' },
    { k: 'ore', name: 'Ore cost' },
  ]
  const stages = [
    { k: 'holder', name: 'Holder writes\nthe fact', short: 'Fact' },
    { k: 'brain', name: 'Brain finds\nboth sides', short: 'Sides' },
    { k: 'ledger', name: 'The ledger gets\none entry', short: 'Entry' },
    { k: 'report', name: 'The report\nadds them up', short: 'Report' },
  ]
  const ends = ['from', 'to'], dash = [9, 5], beat = G.sum(dash)
  const index = k => lines.findIndex(line => line.k === k)
  const reaching = k => facts.filter(fact => fact.from === k || fact.to === k)
  const effect = (fact, k) => fact[lines[index(k)].counts] === k ? fact.centi : -fact.centi
  const total = k => cr(G.sum(reaching(k), fact => effect(fact, k)))

  const words = {
    guests: `Guests paid ${total('guests')}, and receipt B says so. A count had found the credits before the receipt came.`,
    unknown: `Nothing is unexplained now. A count found ${cr(extra)}, receipt B explained it, and both entries stay on file.`,
    cash: `Cash fell by ${cr(paid - extra)}, and two facts are behind it. Tap any other number, fact or heading to follow it.`,
    water: `${G.capital(G.word(units))} units of water cost ${total('water')}. Receipt A said ${amount(paid)}, and a second reading took out a fee of ${amount(fee)}.`,
    fees: `The ${total('fees')} fee comes from reading receipt A again. The new entry leaves the first one as it was.`,
    ore: 'Nobody noted what mining the ore cost. No line leads here, so the report says unknown, never zero.',
    holder: 'Holder is the only program that talks to the game. What it saw is written down and never edited.',
    brain: 'Brain turns each fact into two sides of the same size. If they differ, the books refuse the entry.',
    ledger: `Each pair is exported as one ledger entry. One of the ${G.word(facts.length)} has no receipt, and none knows its exact tick.`,
    report: 'Each number is the sum of the sides that reach it. Nothing reaches the ore cost, so that one stays unknown.',
  }

  const plan = w => {
    const tight = w < 620, wide = w >= 900
    const size = tight ? 14 : 16, half = tight ? 16 : 22, spread = 12, lane = 6
    const pitch = tight ? 96 : 72, top = tight ? 56 : wide ? 66 : 76
    const start = tight ? 2 : 14 + Math.ceil(Math.max(...facts.map(({ note }) => G.width(note, size))))
    const stop = w - (tight ? 100 : wide ? 268 : 134), name = stop + (tight ? 15 : 26)
    const fork = start + (tight ? 30 : 28), drop = tight ? 43 : 36
    const ticket = tight ? stop - pitch + drop + spread - half - 11 : Math.round(G.mix(start, stop, 0.55))
    const pill = start + G.snap((fork + spread + ticket - half) / 2 - start, beat) + (tight ? beat / 2 : 0)
    const y = i => top + i * pitch, row = fact => y(index(fact.from)) + drop
    return {
      w, tight, wide, size, half, spread, lane, start, fork, pill, ticket, stop, name, y, row,
      rail: tight ? 7 : 9, part: ticket + half + (tight ? 5 : 16), high: y(5) + 30,
      heads: [0, tight ? pill - 20 : fork, ticket - half, name], edges: [0, fork - 5, ticket - half, ticket + half, w],
      side: fact => tight ? y(index(fact.from)) : row(fact),
    }
  }
  const route = (p, fact, end) => {
    const way = end === 'from' ? -1 : 1, row = p.row(fact), own = row + way * p.spread
    const dock = p.y(index(fact[end])) - (reaching(fact[end]).length > 1 ? way * p.lane : 0)
    return G.path([[p.start, row], [p.fork, row], [p.fork + p.spread, own], [p.part, own], [p.part + Math.abs(dock - own), dock], [p.stop, dock]], { r: 12 })
  }
  const along = (path, x) => G.range(16).reduce(([low, high]) => {
    const half = (low + high) / 2
    return path.at(half).x < x ? [half, high] : [low, half]
  }, [0, 1])[0]
  const reach = (p, trip) => {
    const spots = [p.start, p.pill, p.ticket, p.stop], leg = G.clamp(Math.floor(trip), 0, 2)
    return G.mix(spots[leg], spots[leg + 1], trip - leg)
  }

  const lamp = (s, p) => {
    const now = facts[Math.round(s.at)], stage = stages.findIndex(({ k }) => k === s.look)
    const front = reach(p, now ? s.go : 3 - s.go)
    const [from, to] = stage >= 0 ? p.edges.slice(stage, stage + 2) : now ? [0, front] : [front, p.w]
    const seen = now ? facts.slice(0, facts.indexOf(now) + 1) : facts
    const lit = fact => ends.filter(end => stage >= 0 || (now ? fact === now : fact[end] === s.look))
    return {
      now, stage, front, from, to, seen, lit,
      sides: seen.flatMap(fact => lit(fact).map(end => [fact, end])),
      here: stage >= 0 ? stage : p.edges.filter(x => x <= front).length - 1,
      open: G.clamp((p.edges[1] - from) / (p.edges[1] - p.start), 0, 1),
      landed: now ? G.clamp((s.go - 2.85) * 10, 0, 1) : 1,
      on: (fact, x) => lit(fact).length > 0 && x >= from - 0.5 && x <= to + 0.5,
    }
  }

  const tint = fact => fact.receipt ? 'trade' : 'ink'
  const rail = (p, fact, sides) => {
    const d = sides.map(end => route(p, fact, end).d).join('')
    return [
      G.shape(d, { line: tint(fact), size: p.rail, dash: !fact.receipt && dash.join(' '), cap: 'butt' }),
      !fact.receipt && G.shape(d, { line: 'ground', size: p.rail - 5, cap: 'butt' }),
    ]
  }
  const rails = (p, l, id) => [
    G.group(l.seen.filter(fact => fact !== l.now).map(fact => rail(p, fact, ends)), { fade: 0.16 }),
    h`<clipPath id="${id}-lamp"><rect x="${l.from}" y="0" width="${Math.max(0, l.to - l.from)}" height="${p.high}"/></clipPath>`,
    h`<g clip-path="url(#${id}-lamp)">${l.seen.map(fact => rail(p, fact, l.lit(fact)))}</g>`,
  ]
  const trains = (p, l, go) => l.sides.map(([fact, end]) => {
    const path = route(p, fact, end), long = p.tight ? 22 : 30
    const x = G.clamp(l.front, p.start + long / 2 + 4, p.stop - long / 2 - 14)
    return G.train(path, along(path, x), { tone: tint(fact), long, high: p.tight ? 13 : 16, fade: G.clamp((3 - go) * 10, 0, 1) })
  })
  const bar = (p, l, fact) => G.rule(p.start, p.row(fact) - 9, p.start, p.row(fact) + 9, { tone: l.on(fact, p.start) ? 'ink' : 'rule', size: 4 })
  const tie = (p, l, fact) => {
    const a = p.row(fact), b = p.row(facts[fact.about]), way = Math.sign(b - a)
    return l.on(fact, p.ticket)
      ? [G.arrow([[p.ticket, a + way * 25], [p.ticket, b - way * 31]], { size: 3 }), G.text(p.ticket - 10, (a + b) / 2 - (p.tight ? 17 : 0), fact.tie, { size: 14, weight: 600, at: 'end', mid: true })]
      : G.rule(p.ticket, a + way * 23, p.ticket, b - way * 23, { size: 3 })
  }
  const dashes = fact => !fact.receipt && '2.5 3.8 2.5 0'
  const ticket = (p, l, fact) => {
    const lit = l.on(fact, p.ticket), left = p.ticket - p.half, right = p.ticket + p.half, y = p.row(fact)
    const edge = `M${left} ${y - 23}H${right}V${y - 6}A6 6 0 0 0 ${right} ${y + 6}V${y + 23}H${left}V${y + 6}A6 6 0 0 0 ${left} ${y - 6}Z`
    return [
      G.shape(edge, { fill: 'ground', line: lit ? 'ink' : 'rule', dash: dashes(fact), cap: 'butt' }),
      G.text(p.ticket, y, fact.receipt, { size: 18, weight: 800, at: 'middle', mid: true, tone: lit ? 'ink' : 'soft' }),
    ]
  }
  const pill = (p, [fact, end], quiet) => {
    const wide = p.tight ? 46 : 60, x = p.pill - wide / 2, y = p.row(fact) + (end === 'from' ? -1 : 1) * p.spread
    const solid = fact.receipt && !quiet, tone = quiet ? 'soft' : 'ink'
    return [
      G.box(x - 4, y - 6, wide + 8, 12, { fill: 'ground' }),
      G.box(x, y - 10, wide, 20, { r: p.tight ? 5 : 6, fill: solid ? 'trade' : 'ground', line: !solid && tone, dash: dashes(fact) }),
      G.text(p.pill, y, amount(effect(fact, fact[end]), { sign: true }), { size: p.tight ? 14 : 15, weight: 800, at: 'middle', mid: true, tone: solid ? 'ground' : tone }),
    ]
  }
  const caption = (p, { head, note }, y, open) => {
    const half = p.size * 0.62
    return [
      G.text(0, y + G.mix(p.tight ? half : 0, -half, open), head, { size: p.size, weight: 700, tone: open ? 'ink' : 'soft', mid: true }),
      open > 0.5 && G.text(0, y + half, note, { size: p.size, mid: true, fade: open * 2 - 1 }),
    ]
  }
  const record = (p, l, fact) => G.group([
    G.box(0, p.side(fact) - 26, p.ticket + p.half, p.row(fact) - p.side(fact) + 52, { fill: 'transparent' }),
    caption(p, fact, p.side(fact), l.lit(fact).length && l.open),
  ], { tap: `fact:${facts.indexOf(fact)}`, label: `${fact.head}, ${fact.note}` })
  const worth = (l, { k, counts }) => {
    if (!counts) return 'unknown'
    const known = reaching(k).filter(fact => l.seen.includes(fact) && (fact !== l.now || l.landed > 0))
    const sum = G.sum(known, fact => effect(fact, k) * (fact === l.now ? l.landed : 1))
    return known.length ? cr(l.landed < 1 ? G.snap(sum, 100) : sum) : null
  }
  const number = (p, l, line, chosen) => {
    const y = p.y(index(line.k)), value = worth(l, line), many = reaching(line.k).length > 1
    const tone = chosen || l.stage === 3 || l.landed > 0 && reaching(line.k).includes(l.now) ? 'ink' : 'soft'
    return G.group([
      G.box(p.stop - 14, y - 26, p.w - p.stop + 14, 52, { fill: 'transparent' }),
      G.stop(p.stop, y, { r: p.tight ? 8 : 10, tall: many ? p.lane * 2 : 0, fill: chosen ? 'ink' : 'ground', tone: line.counts || chosen ? 'ink' : 'soft', size: p.tight ? 4 : 4.5 }),
      p.wide
        ? [G.text(p.name, y, line.name, { size: 19, weight: 700, tone, mid: true }), G.text(p.w, y, value, { size: 23, weight: 800, at: 'end', tone, mid: true })]
        : [G.text(p.name, y - 4, line.name, { size: p.size, weight: 700, tone }), G.text(p.name, y + (p.tight ? 15 : 18), value, { size: p.tight ? 17 : 20, weight: 800, tone })],
    ], { tap: `line:${line.k}`, label: `${line.name}${value == null ? '' : `, ${value}`}`.trim() })
  }
  const heading = (p, l, { k, name, short }, i) => {
    const line = name.replace('\n', ' '), text = p.tight ? short : p.wide ? line : name, size = p.wide ? 15 : 14
    const wide = Math.max(...text.split('\n').map(row => G.width(row, size, 600)))
    return G.group([
      G.box(p.heads[i] - 4, -6, wide + 8, 40, { fill: 'transparent' }),
      G.text(p.heads[i], 14, text, { size, weight: 600, tone: l.here === i ? 'ink' : 'soft' }),
    ], { tap: `stage:${k}`, label: line })
  }

  const all = facts.length
  const ride = at => [{ set: { at, go: 0, look: '' }, ms: 0 }, { set: { go: 1 }, ms: 800 }, { set: { go: 2 }, ms: 600 }, { set: { go: 3 }, ms: 800 }]
  const back = k => [{ set: { at: all, go: 0, look: k }, ms: 0 }, { set: { go: 3 }, ms: 1000 }]

  G.figure('pipeline', {
    claim: 'Every number in the report leads back to a fact',
    rule: ['201', '203', '204'],
    state: { at: all, go: 3, look: 'cash' },
    enter: () => back('cash'),
    draw(s, v) {
      const p = plan(v.w), l = lamp(s, p)
      const booked = l.seen.filter(fact => fact !== l.now || l.on(fact, p.ticket))
      const layers = [
        stages.map((stage, i) => heading(p, l, stage, i)),
        rails(p, l, v.id),
        l.now && s.go > 0 && s.go < 3 && trains(p, l, s.go),
        l.seen.map(fact => bar(p, l, fact)),
        booked.filter(fact => fact.tie).map(fact => tie(p, l, fact)),
        booked.map(fact => ticket(p, l, fact)),
        l.now?.tie && ends.map(end => pill(p, [facts[l.now.about], end], true)),
        l.sides.filter(([fact]) => l.on(fact, p.pill)).map(side => pill(p, side)),
        l.seen.map(fact => record(p, l, fact)),
        s.look === 'ore' && caption(p, missing, p.y(index('ore')), l.open),
        lines.map(line => number(p, l, line, line.k === s.look)),
      ]
      return { h: p.high, body: layers.map(layer => G.group(layer)) }
    },
    tap: {
      fact: (now, i) => ride(Number(i)),
      line: (now, k) => back(k),
      stage: (now, k) => ({ set: { at: all, go: 3, look: k }, ms: 0 }),
    },
    pick: { at: (now, to) => facts[to] ? ride(to) : back('cash') },
    say: s => facts[s.at]?.say ?? words[s.look],
    controls: [{ kind: 'steps', key: 'at', label: 'Facts', names: [...facts.map(({ step }) => step), 'Walk it back'] }],
    table: () => ({
      head: ['', ...facts.map(({ head }) => head), 'The report'],
      rows: [
        ...lines.map(({ k, name, counts }) => [name, ...facts.map(fact => reaching(k).includes(fact) ? cr(effect(fact, k), { sign: true }) : ''), counts ? total(k) : 'unknown']),
        ['Units of water', ...facts.map(fact => fact.units ? `+${fact.units}` : ''), units],
        ['Mark', ...facts.map(({ receipt }) => receipt ? 'measured' : 'worked out'), ''],
        ...['Happened', 'Seen', 'Booked'].map((name, i) => [name, ...facts.map(({ times }) => times[i] ? `${times[i]} ms` : 'not recorded'), '']),
        ['Exact tick', ...facts.map(() => 'not recorded'), ''],
      ],
    }),
  })
}
