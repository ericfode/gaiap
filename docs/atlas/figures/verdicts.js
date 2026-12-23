{
  const { G } = globalThis
  const { gaiap, h, cr, amount, count } = G
  const needed = 4, takings = 5200
  const fine = { tank: true, guests: 'five' }

  const steps = [
    { news: 'Start again', found: 3, asked: false, price: 1400 },
    { news: 'Ask the other sellers', found: 3, asked: true, price: 1400 },
    { news: 'Find a new seller', found: 5, asked: true, price: 1400 },
    { news: 'Bargain down to 12 cr', found: 5, asked: true, price: 1200 },
    { news: 'Bargain down to 10 cr', found: 5, asked: true, price: 1000 },
    { news: 'Serve five, then count', found: 5, asked: true, price: 1000, seen: true },
  ]
  const slots = { five: { exactCount: { quantity: 5 } }, maybe: { atLeast: { quantity: 4 } }, none: 'unknown' }

  const gaps = p => [
    !p.tank && ['tank', 'Nobody counted the tank'],
    p.guests === 'none' && ['guests', 'Nobody counted the guests'],
    p.found < needed && !p.asked && ['some sellers', 'Three found, and some sellers not asked'],
  ].filter(Boolean)

  const answers = [
    {
      state: 'unknown', name: 'Unknown', when: 'A missing fact could change the answer',
      why: p => gaps(p).length > 1 ? `Missing: ${G.list(gaps(p).map(([name]) => name))}` : gaps(p)[0][1],
      say: p => !p.tank ? 'Nobody counted the tank, so nobody can say how much to buy back. A missing count is never read as zero, and never as fine.'
        : p.found < needed ? 'Four units are needed and three have turned up. Some sellers were not asked, so nobody can say yet whether a fourth exists.'
        : 'Nobody counted tomorrow\u2019s guests, so even four services are a guess. No price can settle that.',
    },
    {
      state: 'short', name: 'Physically short', when: 'The units needed cannot arrive', margin: p => count(needed - p.found, 'unit'),
      why: () => 'Everyone was asked, and only three exist',
      say: p => p.guests === 'none' ? 'Nobody counted the guests, and here it changes nothing. Three units exist, four are needed, and that settles it.'
        : 'Everyone was asked and three units exist, so this is no longer a guess. The station is one unit short, and cash cannot fix that.',
    },
    {
      state: 'draws', name: 'Draws on capital', when: 'The takings do not pay for them', margin: p => cr(p.restore.margin),
      why: p => `Four cost ${cr(p.price * 4)}, and ${cr(takings)} came in`,
      say: p => `Restocking takes ${cr(p.price * 4)} and ${cr(takings)} came in. The station can do it, but ${cr(-p.restore.margin)} must come out of its savings.`,
    },
    {
      state: 'holds', name: 'Self-maintaining', when: 'The takings pay for them, and no more', margin: p => cr(p.restore.margin, { sign: true }),
      why: p => p.guests === 'maybe' ? 'Four are paid for, a fifth guest is a maybe' : `Four cost ${cr(p.price * 4)}, five would cost ${cr(p.price * 5)}`,
      say: p => p.guests === 'maybe' ? `Four units are paid for, with ${cr(p.restore.margin)} left. Nobody knows if a fifth guest will come, so growth is left out and the rest still stands.`
        : `Four units leave ${cr(p.restore.margin)} over, and a fifth costs ${cr(p.price)}. The station can do the same again tomorrow, and that is all.`,
    },
    {
      state: 'funded', name: 'Growth funded', when: 'The takings pay for one more as well', margin: p => cr(p.expand.margin, { sign: true }),
      why: p => `Five cost ${cr(p.price * 5)}, and ${cr(takings)} came in`,
      say: p => `All five are paid for, with ${cr(p.expand.margin)} left. The fifth guest has not been served yet, so this is still a plan.`,
    },
    {
      state: 'grown', name: 'Growth achieved', when: 'A later count shows one more served',
      why: () => 'A later count shows five served',
      say: () => 'The fifth guest was served, and somebody else counted afterwards. The stock and the cash are still there, so now the report may say it grew.',
    },
  ]

  const plan = ({ step, tank, guests }) => {
    const { found, asked, price, seen } = steps[step]
    const { restore, expand, incrementFunded } = gaiap.station({
      free: 10000, receipts: takings, required: tank ? needed : null,
      offers: { delivered: G.range(found).map(() => price), complete: asked }, slots: slots[guests],
    })
    const at = incrementFunded ? seen ? 5 : 4 : { unknown: 0, physicallyShort: 1, drawsCapital: 2, selfMaintaining: 3 }[restore.verdict]
    return { step, tank, guests, found, asked, price, restore, expand, at }
  }
  const only = at => answers.map((_, k) => k === at ? 1 : 0)
  const settle = s => ({ ...s, at: only(plan(s).at) })
  const ride = s => ({ set: settle(s), ms: 1500, ease: t => t })
  const next = s => {
    const { at } = plan(s), step = (s.step + 1) % steps.length
    if (!s.tank) return ['Count the tank', { tank: true }]
    if (at === 0 && s.step > 0) return ['Count the guests', { guests: 'five' }]
    if (at === 3 && s.step === 4) return ['Book a fifth guest', { guests: 'five' }]
    return [steps[step].news, step ? { step } : { step, ...fine }]
  }

  const wide = w => {
    const gap = 62, top = 76, left = 104, sign = 282, end = w - sign
    const y = k => top + k * gap, turn = k => left + k * gap
    return {
      h: y(5) + 32, end, sign, y, size: 11, letters: 16, name: 18, wagon: [52, 28, 4], title: 28, breaks: true,
      text: k => [turn(5) + 36, y(k) - 23], room: end - turn(5) - 40,
      route: k => [[12, top], ...(k ? [[left, top], [turn(k), y(k)]] : []), [end, y(k)]],
      fork: k => left - 12 + k * gap * Math.SQRT2,
    }
  }
  const tall = w => {
    const small = w < 680, breaks = w < 560, gap = small ? 84 : 62, top = breaks ? 120 : 100, x = 14, sign = w < 630 ? 188 : 282, end = w - sign
    const y = k => top + k * gap
    return {
      h: y(5) + 28, end, sign, y, size: 9, letters: small ? 15 : 16, name: small ? 17 : 18, wagon: end > 345 ? [52, 28, 4] : [18, 20, 3], title: 20, breaks,
      text: k => [x + 34, y(k) - (small ? 30 : 20)], room: (small ? w : end) - x - 34,
      route: k => [[x, top - 56], [x, y(k) - 26], [x + 26, y(k)], [end, y(k)]],
      fork: k => k * gap + 30,
    }
  }

  const soft = x => x * x * (3 - 2 * x)
  const journey = (at, lines, set) => {
    const [first, second] = [...at].sort((a, b) => b - a)
    const on = at.indexOf(first), lead = first - second
    const shared = Math.min(...at.map((x, k) => set.fork(k) + Math.max(0, 1 - 4 * x) * set.fork(5)))
    return { on, line: lines[on], head: G.mix(shared - 4, lines[on].long, soft(lead)), there: lead > 0.94 }
  }

  const looks = {
    full: { fill: 'goods', line: 'goods-edge', size: 1.5, ink: 'on-goods' },
    blank: { fill: 'ground', line: 'ink', size: 2, dash: '5 4', ink: 'ink' },
    gone: { fill: 'ground', line: 'short', size: 2, dash: '5 4', ink: 'short' },
    planned: { fill: 'ground', line: 'build', size: 3, ink: 'build' },
    extra: { fill: 'build', ink: 'ground' },
  }
  const load = p => {
    if (!p.tank) return [{ look: 'blank', label: ['how many?'], long: needed }]
    const price = [cr(p.price), amount(p.price)]
    const four = G.range(needed).map(i => i < p.found ? { look: 'full', label: price } : p.asked ? { look: 'gone', label: ['none'] } : { look: 'blank', label: ['?'] })
    const fifth = { 3: p.expand.verdict === 'unknown' && { look: 'blank', label: ['?'] }, 4: { look: 'planned', label: price }, 5: { look: 'extra', label: price } }[p.at]
    return [...four, fifth].filter(Boolean)
  }
  const train = (line, head, wagons, [wide, high, gap]) => {
    let front = head - 9
    return wagons.map(({ look, label, long = 1 }) => {
      const back = front - long * (wide + gap) + gap, span = front - Math.max(0, back)
      const { x, y, angle } = line.at((front - span / 2) / line.long)
      front = back - gap
      if (span <= 0) return null
      const { ink, ...box } = looks[look]
      return h`<g transform="translate(${x} ${y}) rotate(${angle})">${[
        G.box(-span / 2 - 2, -high / 2 - 2, span + 4, high + 4, { r: 6, fill: 'ground' }),
        G.box(-span / 2, -high / 2, span, high, { r: 4, ...box }),
        G.text(0, 0.5, label, { size: wide > 40 ? 15 : 13, weight: 800, at: 'middle', mid: true, tone: ink, room: span - 1 }),
      ]}</g>`
    })
  }

  const platform = (a, k, lit, p, set) => {
    const y = set.y(k), tone = lit ? 'sign-ink' : 'soft', [x, foot] = set.text(k)
    const lines = G.wrap(lit ? a.why(p) : a.when, set.room, set.letters, lit ? 700 : 500)
    return G.group([
      G.text(x, foot - (lines.length - 1) * set.letters * 1.25, lines.join('\n'), { size: set.letters, weight: lit ? 700 : 500, tone: lit ? 'ink' : 'soft' }),
      G.box(set.end, y - 24, set.sign, 48, { r: 4, fill: lit ? 'sign' : 'transparent' }),
      lit && G.rule(set.end, y - 17, set.end + set.sign, y - 17, { tone, size: 2 }),
      G.group(G.loop(a.state, 28, tone), { x: set.end + 8, y: y - 12 }),
      G.text(set.end + 46, y + 2, a.name, { size: set.name, weight: 700, tone, mid: true }),
      lit && a.margin && G.text(set.end + set.sign - 14, y + 2, a.margin(p), { size: set.name, weight: 800, tone, mid: true, at: 'end', room: set.sign - 80 - G.width(a.name, set.name, 700) }),
    ], { k: a.state, tap: `go:${k}`, label: `${lines.join(' ')}: ${a.name}. Show such a plan` })
  }

  G.figure('verdicts', {
    claim: 'Can the station go on? Six answers, and one is unknown',
    rule: ['505'],
    state: settle({ step: 0, ...fine }),
    draw(s, v) {
      const set = v.w < 1090 ? tall(v.w) : wide(v.w), p = plan(v.now)
      const lines = answers.map((_, k) => G.path(set.route(k)))
      const { on, line, head, there } = journey(v.now.at[p.at] ? s.at : only(p.at), lines, set)
      const goods = p.tank ? 'four units of water' : 'the water used'
      return {
        h: set.h,
        body: [
          lines.map(({ d }) => G.shape(d, { line: 'rule', size: set.size - 3 })),
          G.shape(line.d, { line: 'ink', size: set.size, dash: `${head} 9999`, cap: 'butt' }),
          G.text(0, set.title, `Tomorrow: buy back ${goods}${set.breaks ? '\n' : ' '}with the ${cr(takings)} that came in`, { size: set.letters, weight: 700 }),
          train(line, head, load(p), set.wagon),
          G.dot(...set.route(0)[0], 9, { line: 'ink', size: 4.5 }),
          answers.map((a, k) => platform(a, k, there && k === on && k === p.at, p, set)),
        ],
      }
    },
    say: s => answers[plan(s).at].say(plan(s)),
    tap: { go: (now, k) => ride({ step: Number(k), ...fine }) },
    press: { next: now => ride({ ...now, ...next(now)[1] }) },
    pick: {
      tank: (now, tank) => ride({ ...now, tank }),
      guests: (now, guests) => ride({ ...now, guests, step: guests === 'five' ? now.step : Math.min(4, now.step) }),
    },
    controls: s => [
      { kind: 'press', name: 'next', label: next(s)[0] },
      { kind: 'switch', key: 'tank', label: 'The tank was counted' },
      { kind: 'choice', key: 'guests', label: 'Guests tomorrow', options: [['five', 'Five'], ['maybe', 'Four or five'], ['none', 'Not counted']] },
    ],
    table: s => ({
      head: ['One fact at a time', 'For sale', 'Left after four', 'Left after five', 'Answer'],
      rows: steps.map(({ news }, step) => {
        const p = plan({ ...s, step })
        const left = (r, n) => r.verdict === 'physicallyShort' ? `${G.word(n - p.found)} short` : r.margin == null ? 'not known' : cr(r.margin, { sign: true })
        return [step ? news : 'Three found so far', `${p.found}${p.asked ? '' : ' or more'} at ${cr(p.price)}`, left(p.restore, needed), left(p.expand, needed + 1), answers[p.at].name]
      }),
    }),
  })
}
