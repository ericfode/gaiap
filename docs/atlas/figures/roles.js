{
  const { G } = globalThis
  const { gaiap } = G

  const parties = [['Aurora', 'sells it'], ['Kestrel', 'carries it'], ['Vega', 'buys it']]
  const names = parties.map(([name]) => name)
  const roles = [
    { k: 'owns', word: 'Owns it', size: 12, seats: () => [0, 0, 2] },
    { k: 'risk', word: 'Pays if lost', size: 8, tracer: { size: 2.4, dash: '9 7' }, seats: s => [0, s.risk, 2] },
    { k: 'move', word: 'May move it', size: 5, seats: () => [0, 1, 2] },
    { k: 'holds', word: 'Holds it', size: 12, tone: 'goods', seats: () => [0, 1, 2] },
    { k: 'owes', word: 'Owes delivery', size: 8, tracer: { size: 3.4, dash: '0 9', cap: 'round' }, seats: () => [0, 1] },
  ]
  const phases = ['In store', 'On the way', 'Delivered']
  const phase = now => Math.round(now.t)

  const loaded = gaiap.answer({ handoff: { lot: { owner: names[0], custodian: names[0], units: 1 }, carrier: names[1] } })
  const owner = now => phase(now) < 2 ? loaded.contract.owner : names[2]
  const who = (role, at, now) => {
    if (role.k === 'move' && at === 1 && now.quit) return 'Nobody'
    const seat = role.seats(now)[at]
    return seat == null ? 'Nobody, it is done' : names[seat]
  }

  const between = (list, at) => {
    const i = G.clamp(Math.floor(at), 0, list.length - 2)
    return G.mix(list[i], list[i + 1], at - i)
  }
  const stack = (sizes, gap) => sizes.map((size, i) => ({ from: G.sum(sizes.slice(0, i)) + gap * i, size }))
  const middle = band => band.from + band.size / 2

  const layout = (bands, { start, end, pitch, r }) => {
    const run = (end - start - r * 4) / 3
    const seat = bands.map(middle)
    return {
      bands, start, end, pitch, r, run, seat, base: [seat[0], seat[1] - pitch / 2, seat[2] + pitch / 2],
      load: start + run + r, hand: start + run * 2 + r * 3, stops: [0, 1, 2].map(i => start + run * (i + 0.5) + r * 2 * i),
    }
  }
  const plan = w => {
    if (w < 660) {
      const share = (w - 46) / 304
      return { upright: true, row: 23, size: 14, scale: 0.72, high: 584, ...layout(stack([105, 105, 94].map(size => size * share), 5), { start: 50, end: 584, pitch: 13, r: 33 }) }
    }
    const pitch = w < 800 ? 21 : 24
    const bands = stack([5, 4, 4].map(lanes => lanes * pitch + 22), 7)
    return { row: 0, size: 15, scale: 1, high: bands[2].from + bands[2].size, ...layout(bands, { start: w < 800 ? 92 : 116, end: w, pitch, r: pitch * 2 + 10 }) }
  }

  const course = (role, s, set, base) => {
    const spot = (along, level) => set.upright ? [level, along] : [along, level]
    const [a, b, c] = role.seats(s).map(seat => between(base, seat))
    const step = (at, from, to) => Math.abs(from - to) < 0.5 ? [] : [spot(at, from), spot(at, to)]
    return [
      spot(set.start, a), ...step(set.load, a, b),
      ...c == null ? [spot(set.hand - set.r * 0.86, b)] : [...step(set.hand, b, c), spot(set.end, c)],
    ]
  }

  const reach = (path, along, set) => {
    let low = 0, high = 1
    for (const _ of G.range(18)) {
      const t = (low + high) / 2
      const spot = path.at(t)
      if ((set.upright ? spot.y : spot.x) < along) low = t
      else high = t
    }
    return low
  }
  const ride = (path, along, set) => {
    const bend = [set.load, set.hand].find(at => Math.abs(along - at) < set.r)
    return bend == null
      ? reach(path, along, set)
      : G.mix(reach(path, bend - set.r, set), reach(path, bend + set.r, set), (along - bend + set.r) / set.r / 2)
  }

  const strand = ({ path, size, tone = 'ink', tracer, done }, scale) => {
    const wide = size * scale
    const ahead = { dash: `0 ${done * path.long} 9999` }
    const line = (tone, size, look) => G.shape(path.d, { line: tone, size, cap: 'butt', ...look })
    return [
      line('zone', wide + 5),
      tone === 'goods' && line('goods-edge', wide + 2.5),
      line(tone, wide),
      tracer && line('ground', tracer.size * scale, tracer),
      line(tone === 'goods' ? 'goods-edge' : 'ink', wide, ahead),
      line('ground', Math.max(1.5, wide - 3.4), ahead),
    ]
  }

  const plate = (x, y, word, size, { fill = 'ground', dash, fade } = {}) => {
    const wide = G.width(word, size, 700) + (size > 14 ? 20 : 13)
    const high = size + 5
    return G.group([
      G.box(x - wide / 2, y - high / 2, wide, high, { r: high / 2, fill, line: 'ink', size: 2, dash }),
      G.text(x, y + 0.5, word, { size, weight: 700, at: 'middle', mid: true, tone: { ink: 'ground', goods: 'on-goods' }[fill] ?? 'ink' }),
    ], { fade })
  }

  const band = ([name, does], { from, size }, set, w) => set.upright
    ? [G.zone(from, 0, size, set.high, { cut: 12 }), G.text(from + size / 2, 22, name, { size: 17, weight: 800, at: 'middle' }), G.text(from + size / 2, 39, does, { size: 14, tone: 'soft', at: 'middle' })]
    : [G.zone(0, from, w, size, { cut: 16 }), G.text(16, from + size / 2 - 2, name, { size: 19, weight: 800 }), G.text(16, from + size / 2 + 17, does, { size: 15, tone: 'soft' })]

  const gap = (move, s, set) => {
    const half = (set.upright ? 62 : 70) * s.quit
    if (half < 1) return null
    const [from, to] = [-half, half].map(by => reach(move.path, set.stops[1] + by, set))
    const bar = t => {
      const { x, y } = move.path.at(t)
      return set.upright ? G.rule(x - 6, y, x + 6, y, { tone: 'ink', size: 4 }) : G.rule(x, y - 9, x, y + 9, { tone: 'ink', size: 4 })
    }
    return [G.shape(move.path.d, { line: 'zone', size: 7, cap: 'butt', dash: `0 ${from * move.path.long} ${(to - from) * move.path.long} 9999` }), bar(from), bar(to)]
  }

  const axis = (set, w, y, at) => {
    const marks = [['Loading', set.load], ['Delivery', set.hand]].map(([name, x]) => ({ name, x, half: G.width(name, 15, 600) / 2 + 9 }))
    const ends = [set.start, ...marks.flatMap(({ x, half }) => [x - half, x + half]), w]
    return [
      G.range(ends.length / 2).map(i => G.rule(ends[i * 2], y, ends[i * 2 + 1], y, { tone: 'ink', size: 2 })),
      marks.map(({ name, x }) => G.text(x, y, name, { size: 15, weight: 600, tone: 'soft', at: 'middle', mid: true, fade: G.clamp(Math.abs(at - x) / 30 - 0.7, 0, 1) })),
    ]
  }

  G.figure('roles', {
    claim: 'Holding a thing is not owning it',
    rule: ['102'],
    state: { t: 1, risk: 1, quit: 0 },
    enter: now => [{ set: { t: 0 }, ms: 0 }, { set: { t: now.t }, ms: 2000 }],
    draw(s, v) {
      const set = plan(v.w)
      const at = between(set.stops, s.t)
      const strands = roles.map((role, i) => {
        const path = G.path(course(role, s, set, set.base), { r: set.r, by: (i - 2) * set.pitch * (set.upright ? -1 : 1) })
        const rail = set.upright ? G.path(course(role, s, set, set.seat), { r: set.r }) : path
        const along = at + (i - 2) * set.row
        const spot = rail.at(ride(rail, along, set))
        return { ...role, path, done: ride(path, along, set), spot: set.upright ? { x: spot.x, y: along } : spot }
      })
      const [, , move, , owes] = strands
      const end = owes.path.at(1)
      const alone = s.quit > 0.5 && Math.abs(at - set.stops[1]) < 60
      const knob = set.upright ? [v.w - 16, at] : [at, set.high + 30]
      return {
        h: set.high + (set.upright ? 4 : 54),
        body: [
          parties.map((party, i) => band(party, set.bands[i], set, v.w)),
          set.upright
            ? [G.rule(knob[0], set.stops[0], knob[0], set.stops[2], { tone: 'ink', size: 2 }), G.rule(0, at, knob[0], at, { tone: 'ink', size: 2 })]
            : [axis(set, v.w, knob[1], at), G.rule(at, 0, at, knob[1], { tone: 'ink', size: 2 })],
          strands.map(role => strand(role, set.scale)),
          G.group(gap(move, s, set)),
          G.stop(end.x, end.y, { r: 6 * set.scale + 1, size: 3.5 }),
          strands.map(({ k, word, tone, spot }) => plate(spot.x, spot.y, k === 'move' && alone ? 'No pilot' : word, set.size, {
            fill: k === 'owns' ? 'ink' : tone, dash: k === 'move' && alone ? '5 4' : null, fade: k === 'owes' ? G.clamp((set.hand - at) / 30, 0, 1) : null,
          })),
          G.knob(...knob, { r: set.upright ? 15 : 18, way: set.upright ? 'v' : 'h', grab: 'time', label: 'Time', now: s.t, low: 0, high: 2 }),
        ],
      }
    },
    grab: {
      time: (now, p, _, v) => {
        const { stops, upright } = plan(v.w)
        const along = upright ? p.y : p.x
        const i = along < stops[1] ? 0 : 1
        return { t: G.clamp(i + (along - stops[i]) / (stops[i + 1] - stops[i]), 0, 2) }
      },
    },
    nudge: { time: (now, { dx, dy }, _, v) => ({ t: G.clamp(phase(now) + (plan(v.w).upright ? dx - dy : dx + dy), 0, 2) }) },
    drop: { time: now => ({ t: phase(now) }) },
    pick: {
      risk: (now, risk) => ({ set: { risk, t: 1 }, ms: 800 }),
      quit: now => ({ set: { quit: now.quit ? 0 : 1, t: 1 }, ms: 800 }),
    },
    say(now) {
      if (phase(now) === 0) return 'The lot is still in Aurora’s store. All five answers are the same name, which is why people mix them up.'
      if (phase(now) === 2) return 'Vega accepted the lot, and ownership went straight from Aurora to Vega. Kestrel never owned it, and nobody owes a delivery any more.'
      if (now.quit) return 'Kestrel’s pilot quit, so nobody may move the lot. Kestrel still holds it and still owes the delivery until the job ends or is signed over.'
      return [
        'Kestrel holds the lot and owes the delivery. By these terms a loss on the way falls on Aurora, which still owns it.',
        'Kestrel holds the lot, flies it, owes the delivery and pays if it is lost. It still belongs to Aurora, so Kestrel counts no stock.',
        'By these terms Vega pays for a loss from the moment of loading. It does not own the lot yet, and it does not hold it.',
      ][now.risk]
    },
    sign: now => ({
      state: 'holds', word: `In ${owner(now)}’s books`, figure: '1 lot',
      note: ['It is in no other books.', 'Kestrel’s books list it as held for someone else.', 'It left Aurora’s books at the same moment.'][phase(now)],
    }),
    controls: [
      { kind: 'choice', key: 'risk', label: 'If it is lost on the way, who pays?', options: names.map((name, i) => [i, name]) },
      { kind: 'switch', key: 'quit', label: 'Kestrel’s pilot quits on the way' },
    ],
    tries: phases.map((name, t) => ({ name, set: { t }, ms: 1200 })),
    table: now => ({
      head: ['', ...phases],
      rows: [...roles.map(role => [role.word, ...phases.map((_, at) => who(role, at, now))]), ['Counts it in its stock', ...phases.map((_, t) => owner({ t }))]],
    }),
  })
}
