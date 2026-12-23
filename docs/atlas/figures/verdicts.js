{
  const { G } = globalThis
  const { h, cr, amount } = G
  const before = 70000, fair = 500, ship = 70000, matters = 1000
  const more = { hours: 35000, use: 15000 }
  const cases = [
    { counted: false, hauler: 'own', fuel: 500 }, { counted: true, hauler: 'none', fuel: 1400 }, { counted: true, hauler: 'none', fuel: 800 }, { counted: true, hauler: 'none', fuel: 500 },
    { counted: true, hauler: 'none', fuel: 300 }, { counted: true, hauler: 'loan', fuel: 500 }, { counted: true, hauler: 'own', fuel: 500 },
  ]
  const events = ['Nobody counted', 'Fuel at 14 cr', 'Fuel at 8 cr', 'Nothing changed', 'Fuel at 3 cr', 'A ship on a loan', 'A ship from last week\u2019s 700']

  const plan = ({ counted, hauler, fuel }) => {
    const flies = hauler !== 'none', burned = flies ? 120 : 80, prices = (fair - fuel) * burned, hours = flies ? more.hours : 0, use = flies ? more.use : 0
    const left = before + hours + use + prices, change = left - before, better = change - prices
    const at = !counted ? 0 : left <= 0 ? 1 : change <= -matters ? 2 : change < matters ? 3 : better < matters ? 4 : hauler === 'loan' ? 5 : 6
    return { counted, hauler, fuel, flies, burned, prices, hours, use, left, change, better, at }
  }
  const signed = value => cr(value, { sign: true })
  const answers = [
    { state: 'unknown', name: 'Unknown', when: 'Nobody counted, or there is no week before', why: () => 'Nobody counted this week', say: () => 'Without a count nobody knows what was left over. A guess would only sound like an answer, so count the purses and the shelves first.' },
    { state: 'short', name: 'Runs down', when: 'Nothing is left over', margin: p => cr(p.left), why: p => `Fuel at ${cr(p.fuel)} eats all of it`, say: () => 'The next week has to be paid from savings or old stock. End what costs more than it brings, before anything else.' },
    { state: 'draws', name: 'Slows', when: 'Less than the week before', margin: p => signed(p.change), why: p => `${cr(-p.change)} less than last week`, say: p => p.flies ? `The new ship brings ${cr(p.better)} more, and dearer fuel takes ${cr(-p.prices)}. Look for cheaper fuel or a shorter way.` : `The same work, and fuel costs ${cr(-p.prices)} more. Look for cheaper fuel or a shorter way.` },
    { state: 'holds', name: 'Stands', when: 'About the same as the week before', margin: p => cr(p.left), why: () => 'The same work at the same prices', say: () => 'It can go on like this for ever and will not grow. Find what holds it back: ships, goods, buyers, credits or places.' },
    { state: 'refused', name: 'Lifted', when: 'More, but only the prices moved', margin: p => signed(p.change), why: p => `Cheaper fuel saved ${cr(p.prices)}`, say: () => 'The faction did nothing better, fuel was cheap. Keep the credits, and buy no ship on it: prices come back.' },
    { state: 'funded', name: 'Pushed', when: 'More, but others paid for it', margin: p => signed(p.change), why: p => `A loan bought the ship, ${cr(p.better)} of ${cr(ship)} is back`, say: p => `The new ship brings ${cr(p.better)} more a week, and it was bought with a loan of ${cr(ship)}. Let it earn its price before you add another.` },
    { state: 'grown', name: 'Turns', when: 'More, and last week paid for it', margin: p => signed(p.change), why: () => 'Last week bought the ship that made it', say: p => `The ${cr(before)} left over last week bought a hauler, and the hauler brings ${cr(p.better)} more a week. Now put what is left over where buyers still wait.` },
  ]
  const only = at => answers.map((_, k) => k === at ? 1 : 0)
  const settle = s => ({ ...s, at: only(plan(s).at) })
  const ride = s => ({ set: settle(s), ms: 1500, ease: t => t })

  const last = answers.length - 1
  const wide = w => {
    const gap = 56, top = 70, left = 104, sign = 282, end = w - sign
    const y = k => top + k * gap, turn = k => left + k * gap
    return {
      h: y(last) + 32, end, sign, y, size: 11, letters: 16, name: 18, wagon: [52, 28, 4], title: 28, breaks: true,
      text: k => [turn(last) + 34, y(k) - 21], room: end - turn(last) - 38,
      route: k => [[12, top], ...(k ? [[left, top], [turn(k), y(k)]] : []), [end, y(k)]],
      fork: k => left - 12 + k * gap * Math.SQRT2,
    }
  }
  const tall = w => {
    const small = w < 680, breaks = w < 560, gap = small ? 84 : 62, top = breaks ? 120 : 100, x = 14, sign = w < 630 ? 188 : 282, end = w - sign
    const y = k => top + k * gap
    return {
      h: y(last) + 28, end, sign, y, size: 9, letters: small ? 15 : 16, name: small ? 17 : 18, wagon: end > 345 ? [52, 28, 4] : [18, 20, 3], title: 20, breaks,
      text: k => [x + 34, y(k) - (small ? 30 : 20)], room: (small ? w : end) - x - 34,
      route: k => [[x, top - 56], [x, y(k) - 26], [x + 26, y(k)], [end, y(k)]],
      fork: k => k * gap + 30,
    }
  }

  const soft = x => x * x * (3 - 2 * x)
  const journey = (at, lines, set) => {
    const [first, second] = [...at].sort((a, b) => b - a)
    const on = at.indexOf(first), lead = first - second
    const shared = Math.min(...at.map((x, k) => set.fork(k) + Math.max(0, 1 - 4 * x) * set.fork(last)))
    return { on, line: lines[on], head: G.mix(shared - 4, lines[on].long, soft(lead)), there: lead > 0.94 }
  }

  const looks = {
    full: { fill: 'trade', ink: 'ground' },
    blank: { fill: 'ground', line: 'ink', size: 2, dash: '5 4', ink: 'ink' },
    gone: { fill: 'ground', line: 'short', size: 2, dash: '5 4', ink: 'short' },
    price: { fill: 'goods', line: 'goods-edge', size: 1.5, ink: 'on-goods' },
    extra: { fill: 'build', ink: 'ground' },
    loan: { fill: 'fund', ink: 'ground' },
  }
  const load = p => {
    if (!p.counted) return [{ look: 'blank', label: ['how much?', '?'], long: 2 }]
    if (p.left <= 0) return [{ look: 'gone', label: [amount(p.left)], long: 2 }]
    const part = (look, value) => value && { look, label: [amount(value, { sign: true })] }
    return [
      { look: 'full', label: [amount(Math.min(before, p.left))], long: 2 }, part('extra', p.better),
      part(p.prices > 0 ? 'price' : 'gone', p.prices), p.hauler === 'loan' && { look: 'loan', label: ['loan'] },
    ].filter(Boolean)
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
    claim: 'Does it grow by itself? The first answer that fits counts',
    rule: ['502', '504', '505', '506'],
    state: settle(cases[last]),
    draw(s, v) {
      const set = v.w < 1090 ? tall(v.w) : wide(v.w), p = plan(v.now)
      const lines = answers.map((_, k) => G.path(set.route(k)))
      const { on, line, head, there } = journey(v.now.at[p.at] ? s.at : only(p.at), lines, set)
      return {
        h: set.h,
        body: [
          lines.map(({ d }) => G.shape(d, { line: 'rule', size: set.size - 3 })),
          G.shape(line.d, { line: 'ink', size: set.size, dash: `${head} 9999`, cap: 'butt' }),
          G.text(0, set.title, `Left over: ${cr(before)} last week,${set.breaks && v.w < 560 ? '\n' : ' '}${p.counted ? cr(p.left) : 'nobody knows'} this week`, { size: set.letters, weight: 700 }),
          train(line, head, load(p), set.wagon),
          G.dot(...set.route(0)[0], 9, { line: 'ink', size: 4.5 }),
          answers.map((a, k) => platform(a, k, there && k === on && k === p.at, p, set)),
        ],
      }
    },
    say: s => answers[plan(s).at].say(plan(s)),
    tap: { go: (now, k) => ride(cases[k]) },
    pick: {
      counted: (now, counted) => ride({ ...now, counted }),
      hauler: (now, hauler) => ride({ ...now, hauler }),
      fuel: (now, fuel) => ({ set: settle({ ...now, fuel }), ms: 0 }),
    },
    controls: [
      { kind: 'choice', key: 'hauler', label: 'New hauler, 700 cr', options: [['none', 'None'], ['own', 'Last week paid'], ['loan', 'A loan paid']] },
      { kind: 'range', key: 'fuel', label: 'One fuel, 5 cr last week', min: 200, max: 1600, step: 50, show: x => cr(x) },
      { kind: 'switch', key: 'counted', label: 'Purses and shelves were counted' },
    ],
    table: () => ({
      head: ['What happened', 'Left over', 'Against last week', 'New ship', 'Prices', 'Answer'],
      rows: cases.map((one, i) => {
        const p = plan(one)
        return p.counted ? [events[i], cr(p.left), signed(p.change), signed(p.better), signed(p.prices), answers[p.at].name] : [events[i], 'not known', '', '', '', answers[p.at].name]
      }),
    }),
  })
}
