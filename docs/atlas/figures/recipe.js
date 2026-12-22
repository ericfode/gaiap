{
  const { G } = globalThis
  const { cr, amount, count } = G

  const ore = { name: 'Ore', icon: 'ore', cost: 1000 }
  const parts = [ore, ore, ore, { name: 'Power', icon: 'fuel', cost: 400 }, { name: 'Labor', icon: 'person', cost: 600 }]
  const needed = parts.filter(part => part === ore).length
  const whole = G.sum(parts, part => part.cost)
  const below = i => G.sum(parts.slice(0, i), part => part.cost)
  const names = ['Ore in store', 'In the job', 'Finished']
  const mix = [`${amount(needed * ore.cost)} for ore`, ...parts.slice(needed).map(part => `${amount(part.cost)} for ${part.name.toLowerCase()}`)].join(', ')

  const stored = s => needed + (s.extra === 'none' ? 0 : 1)
  const told = s => [
    `${G.capital(G.word(stored(s)))} ore wait in store, and each carries the ${cr(ore.cost)} that was paid for it. The plate is only a forecast, so it counts as nothing.`,
    `The ore is used up and ${cr(whole)} sits in the job: ${mix}. An unfinished job is neither ore nor plate.`,
    `The ore count went down by ${G.word(needed)} and the plate count went up by one. The cost only moved: ${cr(whole)} went into the job and ${cr(whole)} came out.`,
  ][s.at]
  const fate = s => {
    const still = s.at === 1 ? `the job still holds ${cr(whole)}` : `the plate still costs ${cr(whole)}`
    return s.extra === 'lost'
      ? { note: `The spilled ${cr(ore.cost)} is not in it.`, say: `A fourth ore was spilled. Its ${cr(ore.cost)} is lost, and ${still}, because only what a plate normally takes belongs to its cost.` }
      : { note: `The ore sent back kept its own ${cr(ore.cost)}.`, say: `A fourth ore went to the job and came back unused. Its ${cr(ore.cost)} came back with it, so ${still}.` }
  }
  const signs = s => [
    { word: 'The ore cost', figure: cr(stored(s) * ore.cost), note: `${G.capital(G.word(stored(s)))} units at ${cr(ore.cost)} each.` },
    { word: 'The job holds', figure: cr(whole), note: 'No longer ore, and not a plate yet.' },
    { word: 'The plate cost', figure: cr(whole), note: `${mix}.` },
  ][s.at]

  const phase = (t, from, to) => G.clamp((t - from) / (to - from), 0, 1)
  const place = v => {
    const tight = v.w < 620, unit = tight ? Math.floor(v.w * 0.122) : Math.min(108, Math.floor(v.w * 0.105))
    const px = 0.062, base = 40 + whole * px, plate = v.w - unit - (tight ? 10 : 22), shelf = unit * (needed + 1)
    return { tight, unit, px, base, plate, job: shelf + (plate - shelf - unit) / 2, lane: base + (tight ? 46 : 56), low: base + (tight ? 80 : 98), size: tight ? 14 : 16 }
  }
  const middle = (at, ride) => at.unit / 2 + (ride <= 1 ? G.mix(at.unit * (needed - 1) / 2, at.job, ride) : G.mix(at.job, at.plate, ride - 1))
  const travelled = (at, x) => {
    const [a, b, c] = [0, 1, 2].map(ride => middle(at, ride))
    return x < b ? phase(x, a, b) : 1 + phase(x, b, c)
  }

  const inside = (at, x, y, { name, icon, cost }, tone, lost) => {
    const high = cost * at.px, across = x + at.unit / 2, centre = y - high / 2, text = { size: at.tight ? 14 : 17, weight: 700, tone, mid: true }, middle = { ...text, at: 'middle' }
    if (at.unit > 95) return G.text(across, centre, `${lost ? 'Lost' : name} ${cr(cost)}`, middle)
    if (high < 40) return [G.icon(icon, across - (at.tight ? 8 : 20), centre, 16, { tone }), G.text(across - (at.tight ? -4 : 8), centre, at.tight ? amount(cost) : cr(cost), text)]
    return [lost ? G.text(across, centre - 13, 'Lost', middle) : G.icon(icon, across, centre - 14, 18, { tone }), G.text(across, centre + 8, cr(cost), middle)]
  }
  const block = (at, x, y, part, grey = 0) => {
    const high = part.cost * at.px, tall = high - 2, lost = grey > 0.5
    return [
      grey < 1 && G.box(x + 1.5, y - high + 1, at.unit - 3, tall * (1 - grey), { fill: 'goods' }), grey > 0 && G.box(x + 1.5, y - 1 - tall * grey, at.unit - 3, tall * grey, { fill: 'soft' }),
      inside(at, x, y, part, lost ? 'ground' : 'on-goods', lost),
    ]
  }
  const sites = (at, spots, name, tone = 'ink') => [
    spots.map(x => G.dot(x, at.lane, at.unit * 0.3, { fill: 'ground' })),
    spots.map(x => G.icon(name, x, at.lane, at.tight ? 26 : 42, { tone })),
  ]

  const spread = (at, ride, i) => middle(at, Math.min(ride, 1)) + (i - (needed - 1) / 2) * at.unit * (1 - phase(ride, 0.3, 0.85))
  const bill = (s, at, x, y, part) => {
    const paid = phase(s.ride, 0.7, 0.8), high = part.cost * at.px, floor = y - 30 * (1 - phase(s.ride, 0.8, 1))
    return [
      paid < 1 && G.box(x + 2, floor - high + 1, at.unit - 4, high - 3, { fill: 'none', line: 'soft', dash: '5 5' }),
      paid > 0 && G.box(x + 1.5, floor - 1 - (high - 2) * paid, at.unit - 3, (high - 2) * paid, { fill: 'goods' }),
      inside(at, x, floor, part, paid > 0.5 ? 'on-goods' : 'soft'),
    ]
  }
  const tower = (s, at) => {
    const lift = phase(s.ride, 0, 0.3), riding = middle(at, s.ride) - at.unit / 2
    return parts.map((part, i) => i < needed
      ? block(at, s.ride > 1 ? riding : spread(at, s.ride, i) - at.unit / 2, at.base - below(i) * at.px * lift, part)
      : bill(s, at, Math.max(at.job, riding), at.base - below(i) * at.px, part))
  }
  const spare = (s, at) => {
    const t = Math.min(phase(s.ride, 0, 1), s.trip), x = needed * at.unit
    return s.extra === 'lost'
      ? { x, y: at.base + (at.low + ore.cost * at.px - at.base) * phase(t, 0, 0.7) ** 2, grey: phase(t, 0.7, 1), fade: 1 - t }
      : { x: x + Math.sin(t * Math.PI) * (at.job - x), y: at.base, fade: 1 }
  }
  const goods = (s, at) => {
    const { x, fade } = spare(s, at)
    return [
      s.extra !== 'none' && G.group(sites(at, [x + at.unit / 2], 'ore'), { fade }),
      s.ride < 1 ? sites(at, G.range(needed).map(i => spread(at, s.ride, i)), 'ore') : s.ride > 1 && sites(at, [middle(at, s.ride)], 'plate'),
    ]
  }
  const fourth = (s, at) => {
    const { x, y, grey } = spare(s, at)
    return s.extra !== 'none' && block(at, x, y, ore, grey)
  }

  const imprint = (at, x, floor, { icon, cost }) => {
    const high = cost * at.px, y = at.base - floor * at.px - high
    return [
      G.box(x + 2.5, y + 2, at.unit - 5, high - 4, { line: 'rule', size: 1.5 }),
      G.icon(icon, x + at.unit / 2, y + high / 2, Math.min(at.tight ? 18 : 24, high - 8), { tone: 'rule' }),
    ]
  }
  const traces = (s, at) => [
    s.ride > 0 && [sites(at, G.range(stored(s)).map(i => (i + 0.5) * at.unit), 'ore', 'rule'), G.range(stored(s)).map(i => imprint(at, i * at.unit, 0, ore))],
    s.ride > 1 && parts.map((part, i) => imprint(at, at.job, below(i), part)),
    s.ride < 2 && [sites(at, [at.plate + at.unit / 2], 'plate', 'rule'), G.box(at.plate + 2, at.base - whole * at.px + 1, at.unit - 4, whole * at.px - 3, { fill: 'none', line: 'soft', dash: '5 5' })],
  ]

  const rails = at => {
    const away = at.tight ? 9 : 17, half = at.tight ? 11 : 15, ends = [at.job - away, at.job + at.unit + away]
    const line = { tone: 'goods', size: at.tight ? 6 : 9, cap: 'butt' }
    return [
      G.track([[at.unit / 2, at.lane], [ends[0], at.lane]], line), G.track([[ends[1], at.lane], [at.plate + at.unit / 2, at.lane]], line),
      ends.map(x => G.rule(x, at.lane - half, x, at.lane + half, { tone: 'ink', size: at.tight ? 4 : 6, cap: 'round' })),
    ]
  }
  const works = at => {
    const high = at.tight ? 40 : 56
    return [
      G.box(at.job + 3, at.lane - high / 2, at.unit - 6, high, { r: 8, fill: 'ground', line: 'ink', size: at.tight ? 4 : 5 }),
      G.icon('works', at.job + at.unit / 2, at.lane - 1, at.tight ? 24 : 34),
    ]
  }

  const labels = (s, at) => {
    const y = at.lane + (at.tight ? 46 : 60), waiting = stored(s), left = phase(s.ride, 0, 0.04), home = phase(s.ride, 0.85, 1), top = at.base - whole * at.px - 12, shelf = at.base - ore.cost * at.px - 12
    const name = (x, text, fade = 1) => fade > 0 && G.text(x, y, text, { size: at.size, weight: 700, at: 'middle', fade })
    const beside = (x, text, end) => G.text(x, at.lane + 38, text, { size: at.size, weight: 600, tone: 'soft', at: end })
    const ends = [['The ore line ends', 'A plate line starts'], ['Ore line ends', 'Plate line starts']].find(pair => pair.every(text => G.width(text, at.size, 600) < at.job - (needed + 1) * at.unit - 34))
    const total = (x, y, cost, fade) => fade > 0 && G.text(x, y, cr(cost), { size: at.tight ? 20 : 26, weight: 800, at: 'middle', fade })
    const was = (x, y, cost, fade) => fade > 0 && G.text(x, y, cr(cost), { size: at.size + 1, weight: 600, at: 'middle', tone: 'soft', fade })
    return [
      name(at.unit * waiting / 2, count(waiting, 'ore', 'ore'), 1 - left), name(at.unit * needed / 2, `${needed} ore used`, home),
      s.extra === 'back' && name(at.unit * (needed + 0.5), '1 ore back', phase(Math.min(s.ride, s.trip), 0.85, 1)),
      name(at.job + at.unit / 2, 'The job'), name(at.plate + at.unit / 2, count(s.ride > 1 ? 1 : 0, 'plate')),
      ends && [beside(at.job - 30, ends[0], 'end'), beside(at.job + at.unit + 30, ends[1], 'start')],
      s.ride < 2 && G.text(at.plate + at.unit / 2, top, 'Forecast', { size: at.size, weight: 600, at: 'middle', tone: 'soft', fade: 1 - phase(s.ride, 1.85, 1.95) }),
      total(at.unit * waiting / 2, shelf, waiting * ore.cost, 1 - left), was(at.unit * needed / 2, shelf, needed * ore.cost, home), was(at.job + at.unit / 2, top, whole, phase(s.ride, 1.85, 1.95)),
      s.ride > 0.5 && total(middle(at, s.ride), top, whole, 1 - phase(Math.abs(s.ride - Math.round(s.ride)), 0, 0.05)),
    ]
  }

  const stop = at => ({ at, ride: at })
  const onward = (from, to) => G.range(to - from, from + 1).map(at => ({ set: stop(at), ms: 1700 }))
  const send = extra => [{ set: { extra, trip: 0 }, ms: 0 }, { set: { trip: 1 }, ms: extra === 'back' ? 1400 : 700 }]

  G.figure('recipe', {
    claim: 'Three ore become one plate, and the cost rides along',
    rule: ['103.1', '300'],
    state: { ...stop(2), extra: 'none', trip: 1 },
    draw(s, v) {
      const at = place(v)
      return {
        h: at.low + ore.cost * at.px + 6,
        body: [
          G.group([
            rails(at), traces(s, at),
            G.track([[0, at.base + 6], [v.w, at.base + 6]], { tone: 'trade', size: at.tight ? 7 : 10, cap: 'butt' }),
            goods(s, at), works(at), tower(s, at), fourth(s, at), labels(s, at),
          ]),
          G.knob(middle(at, s.ride), at.base + 6, { r: at.tight ? 14 : 16, grab: 'ride', label: 'Where the cost is', now: v.now.at, low: 0, high: 2 }),
        ],
      }
    },
    grab: { ride: (now, p, _, v) => {
      const ride = travelled(place(v), p.x)
      return { ride, at: Math.round(ride) }
    } },
    drop: { ride: now => ({ set: stop(now.at), ms: 350 }) },
    nudge: { ride: (now, { by }) => stop(G.clamp(now.at + by, 0, 2)) },
    pick: {
      at: (now, to) => to > now.at ? onward(now.at, to) : { set: stop(to), ms: 700 },
      extra: (now, extra) => extra === 'none' ? { extra, trip: 1 } : send(extra),
    },
    enter: () => [{ set: stop(0), ms: 0 }, { set: { at: 0 }, ms: 600 }, ...onward(0, 2)],
    say: s => s.at && s.extra !== 'none' ? fate(s).say : told(s),
    sign: s => ({ state: 'holds', ...signs(s), ...(s.at && s.extra !== 'none' && { note: fate(s).note }) }),
    controls: [
      { kind: 'steps', key: 'at', label: 'Stages', names },
      { kind: 'choice', key: 'extra', label: 'A fourth ore', options: [['none', 'None'], ['lost', 'Spilled'], ['back', 'Sent back']] },
    ],
    table(s) {
      const back = s.extra === 'back' ? ore.cost : 0, lost = s.extra === 'lost' ? ore.cost : 0, made = whole + back + lost, bought = stored(s) * ore.cost
      return {
        head: ['', ...names],
        rows: [
          ['Ore', String(stored(s)), String(back / ore.cost), String(back / ore.cost)], ['Plates', '0', '0', '1'],
          ['Paid so far', cr(bought), cr(made), cr(made)], ['Cost of the ore left', cr(bought), cr(back), cr(back)],
          ['Cost in the job', cr(0), cr(whole), cr(0)], ['Cost of the plate', cr(0), cr(0), cr(whole)], ['Lost', cr(0), cr(lost), cr(lost)],
        ],
      }
    },
  })
}
