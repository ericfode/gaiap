{
  const { G } = globalThis
  const { gaiap, h, cr, clamp, snap } = G
  const most = 12000, step = 500
  const limits = { cost: [4000, most], support: [0, most] }
  const loops = { drawsCapital: 'draws', selfMaintaining: 'holds' }

  const answers = ({ cost, support }) => {
    const flows = [gaiap.step({ replacement: cost, support })]
    const { verdict, margin } = gaiap.assess(() => 'unknown', [], 0, flows)
    return { loop: loops[verdict], own: margin, helped: gaiap.supported(flows) }
  }

  const frame = ({ w }) => {
    const tight = w < 620
    const wide = Math.min(w, 780), high = tight ? 195 : 240
    const px = high / most, floor = 48 + high
    return { tight, wide, px, floor, half: tight ? 62 : 92, own: wide * 0.25, helped: wide * 0.75, y: centi => floor - centi * px, read: p => (floor - p.y) / px }
  }

  const big = { size: 17, weight: 800 }
  const label = (x, y, text, look) => G.text(x, y, text, { size: 15, weight: 500, at: 'middle', ...look })
  const slab = (f, x, from, to, look) => to > from && G.box(x - f.half, f.y(to), f.half * 2, (to - from) * f.px, look)
  const gap = (f, x, from, to) => {
    const x0 = x - f.half + 1.5, x1 = x + f.half - 1.5
    const { d } = G.path([[x0, f.y(from)], [x0, f.y(to)], [x1, f.y(to)], [x1, f.y(from)]], { r: 3 })
    return to > from && G.shape(d, { line: 'short', dash: '6 5', size: 3, cap: 'butt' })
  }

  const short = (f, x, from, to, amount) => {
    const room = (to - from) * f.px
    return label(x, room > 30 ? f.y(to) + room / 2 + 6 : f.y(to) - 11, `${cr(amount)} short`, { ...big, tone: 'short' })
  }

  const alone = (f, { cost }) => [
    gap(f, f.own, 0, cost),
    short(f, f.own, 24 / f.px, cost, cost),
    label(f.own, f.floor - 14, `Earned ${cr(0)}`, { weight: 600 }),
  ]

  const left = (f, amount, support, growth) => {
    const x = f.helped - (f.tight ? 10 : 0), y = f.y(support)
    return amount
      ? [label(x, y - 31, `${cr(amount)} left`, big), label(x, y - 11, growth ? ['may pay for growth', 'growth allowed'] : ['for readiness only', 'readiness only'], { room: f.half * 2 - 20 })]
      : label(x, y - 11, 'nothing left', big)
  }

  const supported = (f, { cost, support }, growth) => {
    const deep = support * f.px > 32
    return [
      gap(f, f.helped, support, cost),
      slab(f, f.helped, 0, Math.min(cost, support), { fill: 'fund' }),
      slab(f, f.helped, cost, support, { fill: growth ? 'build' : 'fund' }),
      label(f.helped, (deep ? f.floor : f.y(support)) - 14, `Support ${cr(support)}`, { weight: 600, tone: deep ? 'ground' : 'ink' }),
      support < cost ? short(f, f.helped, support + (deep ? 0 : 24 / f.px), cost, cost - support) : left(f, support - cost, support, growth),
    ]
  }

  const bill = (f, { cost }) => {
    const y = f.y(cost), [x, top] = f.tight ? [f.own, y - 30] : [f.wide / 2, y + 40]
    return [
      G.rule(f.own - f.half, y, f.helped + f.half, y, { tone: 'ink', size: 5 }),
      ['Staying ready', `costs ${cr(cost)}`].map((text, i) => label(x, top + i * 19, text, { weight: 700 })),
    ]
  }

  const plate = (f, x, title, loop, value) => {
    const wide = f.wide / 2 - (f.tight ? 6 : 12), y = f.floor + 18, side = f.tight ? 28 : 32
    return [
      G.box(x, y, wide, 88, { r: 4, fill: 'sign' }),
      G.rule(x, y + 8, x + wide, y + 8, { tone: 'sign-ink', size: 2 }),
      G.text(x + 16, y + 36, title, { size: 16, weight: 600, tone: 'sign-ink' }),
      G.text(x + 16, y + 70, cr(value, { sign: true }), { size: f.tight ? 25 : 28, weight: 800, tone: 'sign-ink' }),
      h`<g transform="translate(${x + wide - side - 14} ${y + 60 - side / 2})">${G.loop(loop, side, loop === 'draws' ? '#ff6a61' : 'var(--sign-ink)')}</g>`,
    ]
  }

  const handle = (f, x, key, value, name) =>
    G.knob(x, f.y(value), { way: 'v', r: 17, grab: `level:${key}`, label: name, now: value / 100, low: limits[key][0] / 100, high: limits[key][1] / 100 })

  const whole = s => ({ cost: snap(s.cost, 100), support: snap(s.support, 100) })
  const move = (now, key, centi) => ({ [key]: clamp(snap(centi, step), ...limits[key]) })

  const outcome = (support, helped, growth) =>
    !support ? 'With no support there is nothing to add, so both answers are the same.'
    : helped < 0 ? `With ${cr(support)} of support it is still ${cr(-helped)} short, and a report shows both answers.`
    : !helped ? `With ${cr(support)} of support it comes out even, and a report shows both answers.`
    : growth ? `With ${cr(support)} of support it has ${cr(helped)} left, and that may pay for growth, such as one more ship.`
    : `With ${cr(support)} of support it has ${cr(helped)} left, and a report shows both answers.`

  G.figure('rescue', {
    claim: 'Some services are not meant to pay for themselves',
    rule: ['1006', '312'],
    layout: 'split',
    state: { support: 10000, cost: 9000, growth: false },
    draw(s, v) {
      const f = frame(v), now = whole(s), { loop, own, helped } = answers(now)
      return {
        h: f.floor + 108,
        body: [
          G.group([alone(f, now), supported(f, now, s.growth), G.rule(0, f.floor, f.wide, f.floor, { tone: 'ink', size: 2 }), bill(f, now)]),
          handle(f, f.wide / 2, 'cost', now.cost, 'Cost of staying ready'),
          handle(f, f.helped + f.half, 'support', now.support, 'Continuing support'),
          plate(f, 0, 'On its own', loop, own),
          plate(f, f.wide / 2 + (f.tight ? 6 : 12), 'With its support', helped < 0 ? 'draws' : 'holds', helped),
        ],
      }
    },
    grab: { level: (now, p, key, v) => move(now, key, frame(v).read(p)) },
    nudge: { level: (now, { by }, key) => move(now, key, now[key] + by * step) },
    say: s => {
      const { own, helped } = answers(s)
      return `Nobody pays to be rescued, so on its own the service is ${cr(-own)} short. ${outcome(s.support, helped, s.growth)}`
    },
    controls: [{ kind: 'switch', key: 'growth', label: 'The terms allow growth' }],
    tries: [
      { name: 'Support 100', set: { support: 10000 } },
      { name: 'Support 60', set: { support: 6000 } },
      { name: 'None', set: { support: 0 } },
    ],
    table: s => {
      const { own, helped } = answers(s)
      return {
        head: ['', 'On its own', 'With its support'],
        rows: [
          ['Earned', cr(0), cr(0)],
          ['Support', 'left out', cr(s.support)],
          ['Cost of staying ready', cr(s.cost), cr(s.cost)],
          ['Answer', cr(own, { sign: true }), cr(helped, { sign: true })],
        ],
      }
    },
  })
}
