{
  const { G } = globalThis
  const { h, cr } = G

  const full = 10, guests = 4, each = 1000
  const start = { target: full, served: guests, brought: 0 }
  const held = s => full - s.served + s.brought
  const lowest = held(start)
  const units = n => G.count(Math.round(n), 'unit')

  const plan = v => {
    const tight = v.w < 500
    const cell = tight ? 29 : 34, dot = tight ? 15 : 20, x = tight ? 10 : 12
    const wide = tight ? 150 : G.clamp(v.w - 330, 180, 350), foot = (tight ? 42 : 48) + full * cell
    const aside = x + wide + (tight ? 50 : 78)
    return {
      tight, cell, dot, x, wide, foot, aside, right: x + wide, knob: aside - (tight ? 22 : 30),
      size: tight ? 15 : 17, big: tight ? 17 : 22, y: n => foot - n * cell,
      tally: i => tight ? { x: 0, y: foot + 48 + i * 52 } : { x: aside, y: foot - 160 + i * 90 },
    }
  }

  const tank = p => G.shape(`M${p.x} ${p.y(full) - 26}V${p.foot - 12}l16 16H${p.right - 16}l16 -16V${p.y(full) - 26}`, { line: 'ink', size: p.tight ? 5 : 7 })
  const water = (p, s) => G.range(full).map(i => {
    const some = G.clamp(held(s) - i, 0, 1), wanted = G.clamp(s.target - i, 0, 1)
    return some > 0.02 ? G.box(p.x + 9, p.y(i + some) + 2, p.wide - 18, p.cell * some - 4, { fill: 'goods', line: 'goods-edge', size: 1.5, r: 3 })
      : wanted > 0.02 && G.box(p.x + 10.5, p.y(i + wanted) + 3.5, p.wide - 21, p.cell * wanted - 7, { fill: 'ground', line: 'short', dash: '6 6', size: 2.5, r: 3 })
  })
  const inside = (p, level, text, tone, lift = 0) => G.text(p.x + p.wide / 2, p.y(Math.floor(level) + 0.5) - lift, text, { size: p.big, weight: 800, at: 'middle', mid: true, tone })
  const amounts = (p, s) => {
    const have = Math.round(held(s)), gap = Math.round(s.target) - have, middle = have + Math.floor((gap - 1) / 2)
    return [
      inside(p, (have - 1) / 2, units(have), 'on-goods'),
      gap > 0 && s.target > middle + 0.8 && inside(p, middle, `${gap} missing`, 'short', 2),
    ]
  }

  const touchable = body => h`<g style="display:block;touch-action:none">${body}</g>`
  const line = (p, s) => {
    const y = p.y(s.target), end = p.right + (p.tight ? 28 : 46), old = p.y(full), lowered = (full - s.target) * 4
    const aside = G.clamp(lowered - 1, 0, 1), moved = G.clamp(lowered - 2, 0, 1)
    return [
      G.group(moved > 0 && [
        G.rule(p.x - 8, old, end + 8, old, { size: 3, tone: 'ink', dash: '3 7' }),
        G.text(p.aside, old - 10, `Target was ${full}`, { size: p.size, mid: true }),
        G.text(p.aside, old + 11, 'Policy changed', { size: p.size, mid: true, weight: 800 }),
      ], { fade: moved }),
      G.rule(p.x - 8, y, end, y, { size: p.tight ? 4 : 5, tone: 'ink' }),
      G.text(p.aside, Math.max(y, old + 34 * aside), `Target ${Math.round(s.target)}`, { size: p.big, weight: 800, mid: true }),
      touchable(G.knob(p.knob, y, { r: p.tight ? 14 : 18, way: 'v', grab: 'line', label: 'Target stock', now: Math.round(s.target), low: lowest, high: full })),
    ]
  }

  const tally = (p, i, { icon, tone, on, n, name, after }) => {
    const { x, y } = p.tally(i), r = p.dot
    return [
      G.text(x, y, `${name}: ${Math.round(n)}`, { size: p.size, weight: 700 }),
      G.range(guests).map(j => {
        const lit = j < n - 0.5, cx = p.tight ? 190 + j * 40 : x + r + j * (r * 2 + 6), cy = p.tight ? y - 5 : y + 31
        return [G.dot(cx, cy, r, lit ? { fill: tone } : { line: 'rule', size: 3 }), G.icon(icon, cx, cy, r * 1.15, { tone: lit ? on : 'soft' })]
      }),
      after && G.text(x, p.tight ? y + 20 : y + 70, after, { size: p.size - 1, tone: 'soft' }),
    ]
  }

  const reading = s => {
    const gap = s.target - held(s)
    if (s.target < full) return {
      say: `${gap ? `Only ${units(gap)} ${gap === 1 ? 'seems' : 'seem'} to be missing now.` : 'The gap is gone.'} The target fell from ${full} to ${s.target}. The tank holds the same ${units(held(s))}, and nobody brought any water.`,
      sign: { state: 'refused', word: 'Policy changed', figure: '+0', note: 'No water was gained. The report has to say that the target fell.' },
    }
    if (!s.served) return {
      say: 'The bar stayed closed, so nobody used any water. The tank is full and the day cost nothing, and four guests went without.',
      sign: { state: 'refused', word: 'Nobody served', figure: `0 of ${guests}`, note: `The ${cr(guests * each)} saved is the work not done.` },
    }
    if (s.brought) return {
      say: 'Four units arrived. The guests were served, the target never moved, and the tank is back where it started.',
      sign: { state: 'holds', word: 'Restocked', figure: `+${s.brought}`, note: 'The same target and the same service.' },
    }
    return {
      say: `Four guests were served and nobody refilled the tank, so ${gap} of its ${full} units are missing. Pull the line down and watch the gap close.`,
      sign: { state: 'short', word: 'Below target', figure: `−${gap}`, note: `The target is ${full} and the count is ${held(s)}.` },
    }
  }

  G.figure('baseline', {
    claim: 'Moving the goalposts is not scoring',
    rule: ['501', '502'],
    layout: 'split',
    state: start,
    draw(s, v) {
      const p = plan(v)
      return {
        h: p.tight ? p.tally(1).y + 30 : p.foot + 8,
        body: [
          G.group([water(p, s), tank(p), amounts(p, s)]),
          tally(p, 0, { icon: 'water', tone: 'goods', on: 'on-goods', n: s.brought, name: 'Water brought in' }),
          tally(p, 1, { icon: 'person', tone: 'ink', on: 'ground', n: s.served, name: 'Guests served', after: `The day cost ${cr(G.snap(s.served * each, 100))}` }),
          line(p, s),
        ],
      }
    },
    grab: { line: (now, { began, dy }, _, v) => ({ ...start, target: G.clamp(began.target - dy / plan(v).cell, lowest, full) }) },
    drop: { line: now => ({ target: Math.round(now.target) }) },
    nudge: { line: (now, { by }) => ({ ...start, target: G.clamp(now.target + by, lowest, full) }) },
    say: s => reading({ ...s, target: Math.round(s.target) }).say,
    sign: s => reading({ ...s, target: Math.round(s.target) }).sign,
    tries: [
      { name: 'Four short', set: start },
      { name: 'Lower the target', set: { ...start, target: lowest } },
      { name: 'Close the bar', set: { ...start, served: 0 } },
      { name: 'Bring four units', set: { ...start, brought: guests } },
    ],
    table: () => ({
      head: ['', 'Target', 'In the tank', 'Missing', 'Brought in', 'Guests served', 'The day cost'],
      rows: [['Four short', start], ['Lower the target', { ...start, target: lowest }], ['Close the bar', { ...start, served: 0 }], ['Bring four units', { ...start, brought: guests }]]
        .map(([name, s]) => [name, s.target, held(s), s.target - held(s), s.brought, s.served, cr(s.served * each)]),
    }),
  })
}
