{
  const { G } = globalThis
  const { gaiap, cr, amount, count, word } = G

  const trade = events => gaiap.run(gaiap.books(), events.filter(event => Object.values(event)[0].amount !== 0))
  const earned = cost => gaiap.earnings(trade([{ capital: { amount: 10000 } }, { buy: { units: 4, landed: cost } }, { sale: { units: 4, gross: 6000, fee: 200 } }]))
  const unexplained = moved => gaiap.summary(trade([{ capital: { amount: 5800 } }, { unidentifiedIn: { amount: moved } }, { unidentifiedOut: { amount: moved } }])).grossUnexplained
  const left = bill => gaiap.surplus([gaiap.step({ collections: 5200, replacement: 4000, mandatory: bill })])
  const served = taken => G.sum(gaiap.fills(5 - taken, [1, 1, 1, 1, 1]))
  const covered = pledged => gaiap.fills(6000, [pledged, 5000])[1]
  const water = value => ({ value, icon: 'water', label: amount(value), tone: 'goods' })

  const pairs = [
    {
      name: 'Profit', ask: 'What did this sale earn?', scale: 6200, limit: 6000,
      seen: { caption: 'Four units sold at 15 cr, and even the fee of 2 cr', floors: [G.range(4).map(() => water(1500))] },
      hidden: { name: 'What the water had cost', show: cr, either: 4000, or: 6000, high: 6000, step: 100, edge: [0, 1] },
      story: cost => [
        { value: cost, label: [`It had cost ${cr(cost)}`, `Cost ${amount(cost)}`, amount(cost)], tone: 'soft' },
        { value: 200, label: ['Fee 2', '2'], tone: 'soft' },
        { value: earned(cost), label: amount(earned(cost)) },
      ],
      answer: cost => earned(cost) < 0 ? ['Loss', cr(-earned(cost)), 'short'] : ['Profit', cr(earned(cost)), 'ink'],
      say: cost => `If the water had cost ${cr(cost)}, this sale ${earned(cost) ? `${earned(cost) < 0 ? 'lost' : 'earned'} ${amount(Math.abs(earned(cost)))}` : 'only broke even'}. The street shows 60 coming in, whatever the cost was.`,
    },
    {
      name: 'A quiet day', ask: 'How much is unexplained?', scale: 20000, limit: 20000,
      seen: { caption: 'Suppose cash at dawn and dusk were public', facts: 'Cash of 58 cr at dawn and at dusk', floors: [[{ value: 5800, label: ['Dawn 58', '58'], tone: 'sign-ink' }, { value: 5800, label: ['Dusk 58', '58'], tone: 'sign-ink' }]] },
      hidden: { name: 'What came in and went out again', show: cr, either: 0, or: 10000, high: 10000, step: 100, edge: [0, 2] },
      story: moved => [
        { value: moved, label: [`${cr(moved)} came in`, `${amount(moved)} in`, amount(moved)], style: 'open' },
        { value: moved, label: [`${cr(moved)} went out`, `${amount(moved)} out`, amount(moved)], style: 'open' },
      ],
      answer: moved => ['Unexplained', cr(unexplained(moved)), moved ? 'open' : 'ink'],
      say: moved => `Cash of 58 at dawn and 58 at dusk looks quiet. In between, ${amount(moved)} came in and ${amount(moved)} went out, and nobody can say why.`,
    },
    {
      name: 'Enough money', ask: 'What is left after every bill?', scale: 6000, limit: 5200,
      seen: { caption: 'Guests paid 52 cr, and four new units cost 40 cr', floors: [[{ value: 5200, label: 'Guests paid 52 cr', tone: 'trade' }], G.range(4).map(() => water(1000))] },
      hidden: { name: 'A private bill that falls due', show: cr, either: 0, or: 2000, high: 2000, step: 100, edge: [4000, 1] },
      story: bill => [
        { value: 4000, label: 'Four new units, 40 cr', tone: 'goods' },
        { value: bill, label: ['A private bill', `Bill ${amount(bill)}`, amount(bill)], tone: 'soft' },
        { value: left(bill), label: amount(left(bill)) },
      ],
      answer: bill => left(bill) < 0 ? ['Short by', cr(-left(bill)), 'short'] : ['Left over', cr(left(bill)), 'ink'],
      say: bill => `After restocking, 12 of the 52 is left. A private bill of ${amount(bill)} ${left(bill) < 0 ? `leaves the station ${amount(-left(bill))} short` : left(bill) ? `leaves ${amount(left(bill))} of it` : 'takes all of it'}, and no public page mentions the bill.`,
    },
    {
      name: 'A fifth guest', ask: 'Can all five guests be served?', scale: 5, limit: 5,
      seen: { caption: 'Five guests waiting and five units on offer', floors: [G.range(5).map(() => ({ value: 1, icon: 'person', tone: 'sign-ink' })), G.range(5).map(() => ({ value: 1, icon: 'water', tone: 'goods' }))] },
      hidden: { name: 'Room on the ship already promised', show: String, either: 0, or: 2, high: 5, step: 1, edge: [5, -1] },
      story: taken => [
        { value: 5 - taken, label: [`Room on the ship for ${count(5 - taken, 'unit')}`, `Room for ${5 - taken}`, String(5 - taken)] },
        { value: taken, label: [`${taken} promised elsewhere`, `${taken} promised`, String(taken)], tone: 'soft' },
      ],
      answer: taken => ['Guests served', `${served(taken)} of 5`, taken ? 'short' : 'ink'],
      say: taken => `Guests and units are in plain sight. The ship has promised ${taken === 5 ? 'all its room' : `room for ${word(taken)} of its five units`} to somebody else, and no public page says so.`,
    },
    {
      name: 'Whose goods', ask: 'Do they own what is stored there?', scale: 10, limit: 10,
      seen: { caption: 'The faction lists this station as its own', floors: [[{ value: 10, icon: 'station', label: 'Aurora station', tone: 'sign-ink' }]] },
      hidden: { name: 'Units held for a customer', show: String, either: 0, or: 10, high: 10, step: 1, edge: [10, -1] },
      story: held => [
        { value: 10 - held, label: [`${count(10 - held, 'unit')} of their own`, `${10 - held} own`, `${10 - held}`], tone: 'goods' },
        { value: held, label: [`${count(held, 'unit')} held for a customer`, `${held} held`, `${held}`], tone: 'goods-edge', style: 'open' },
      ],
      answer: held => ['They own', `${10 - held} of 10`, held ? 'open' : 'ink'],
      say: held => `The list shows who runs the station. It does not show who owns the ten units inside, and here ${held === 10 ? 'all ten' : word(held)} ${held === 1 ? 'belongs' : 'belong'} to a customer.`,
    },
    {
      name: 'First in line', ask: 'Does the new lender come first?', scale: 6000, limit: 6000,
      seen: { caption: 'An offer to lenders, with a ship as security', facts: 'A loan of 50 cr wanted, a ship worth 60 cr as security', floors: [[{ value: 5000, label: 'Wants to borrow 50 cr', tone: 'fund' }], [{ value: 6000, icon: 'ship', label: 'A ship worth 60 cr', tone: 'sign-ink' }]] },
      hidden: { name: 'Pledged earlier to somebody else', show: cr, either: 0, or: 4000, high: 6000, step: 100, edge: [0, 1] },
      story: pledged => [
        { value: pledged, label: [`Pledged earlier, ${cr(pledged)}`, `Pledged ${amount(pledged)}`, amount(pledged)], tone: 'soft' },
        { value: covered(pledged), label: [`Covers ${amount(covered(pledged))} of the 50`, `Covers ${amount(covered(pledged))}`, amount(covered(pledged))], tone: 'fund' },
        { value: 1000 - pledged, label: ['Spare 10', amount(1000 - pledged)], style: 'open' },
      ],
      answer: pledged => ['Lender comes', pledged ? 'second' : 'first', covered(pledged) < 5000 ? 'short' : 'ink'],
      say: pledged => `The offer reads the same either way. If ${amount(pledged)} of the ship is already pledged to somebody else, ${covered(pledged) < 5000 ? `${pledged < 6000 ? `only ${amount(covered(pledged))}` : 'nothing'} stands behind the new loan of 50` : 'the new lender waits behind them'}.`,
    },
  ]
  const agree = ({ answer, hidden }, value) => String(answer(hidden.either)) === String(answer(value))

  const plan = (pair, { w }) => {
    const roomy = w >= 900
    const [from, to] = roomy ? [190, w - 200] : [20, w - 20]
    const [sky, row, bar, all] = roomy ? [128, 100, 54, 362] : [162, 100, 44, 396]
    const px = (to - from) / pair.scale
    return { roomy, w, px, sky, row, bar, all, x: units => from + units * px, top: i => sky + row * i + (roomy ? 26 : 42) }
  }

  const light = ({ tone, icon, label }, x, y, wide, high, large) => {
    const ink = ['goods', 'sign-ink'].includes(tone) ? 'on-goods' : 'ground', size = high < 40 ? 15 : large
    const text = label && G.fit(label, wide - (icon ? 46 : 16), size, 800)
    const long = text ? G.width(text, size, 800) + (icon ? 8 : 0) : 0, mark = icon ? Math.min(24, high - 8) : 0
    const start = x + (wide - long - mark) / 2
    return [
      G.box(x + 4, y, wide - 8, high, { r: 3, fill: tone }),
      icon && G.icon(icon, start + mark / 2, y + high / 2, mark, { tone: ink }),
      text && G.text(start + long + mark, y + high / 2, text, { size, weight: 800, at: 'end', mid: true, tone: ink }),
    ]
  }

  const street = ({ caption, floors }, set) => {
    const wide = Math.max(...floors.map(floor => G.sum(floor, part => part.value))) * set.px
    const tall = 88, top = set.sky - 4 - tall, high = (tall - 8) / floors.length - 4
    return G.group([
      G.text(0, set.roomy ? 34 : 28, 'Everyone sees', { size: set.roomy ? 24 : 19, weight: 700 }),
      G.text(0, set.roomy ? 60 : 52, caption, { size: 15, tone: 'soft', wrap: set.roomy ? 174 : set.w }),
      G.box(set.x(0), top, wide, tall, { r: 4, fill: 'sign' }),
      floors.map((floor, i) => floor.map((part, j) =>
        light(part, set.x(G.sum(floor.slice(0, j), before => before.value)), top + 6 + i * (high + 4), part.value * set.px, high, set.roomy ? 18 : 16))),
      G.rule(0, set.sky, set.w, set.sky, { tone: 'ink', size: 8 }),
    ], { k: 'street' })
  }

  const beyond = (parts, limit) => {
    let from = 0
    return parts.map(part => ({ ...part, value: Math.max(0, part.value) })).flatMap(part => {
      const inside = G.clamp(limit - from, 0, part.value)
      from += part.value
      return [{ ...part, value: inside }, { value: part.value - inside, tone: 'short' }]
    })
  }

  const outcome = ([name, value, look], top, set) => {
    if (!set.roomy) return G.text(set.w - 20, top - 12, `${name} ${value}`, { size: 18, weight: 800, at: 'end', tone: look === 'short' ? 'short' : 'ink' })
    const open = look === 'open', tone = open ? 'ink' : 'ground', x = set.w - 172
    return [
      G.box(x, top - 6, 156, set.bar + 12, { r: 5, fill: open ? 'ground' : look, line: open && 'ink', dash: open && '6 5' }),
      G.text(x + 78, top + 19, name, { size: 16, weight: 600, at: 'middle', tone }),
      G.text(x + 78, top + 46, value, { size: 25, weight: 800, at: 'middle', tone }),
    ]
  }

  const story = (pair, hidden, title, top, set) => {
    const parts = beyond(pair.story(hidden), pair.limit), size = set.roomy ? 17 : 15
    return [
      G.text(20, set.roomy ? top + set.bar / 2 : top - 12, title, { size: set.roomy ? 24 : 19, weight: 800, mid: set.roomy }),
      parts.some(part => part.value > 0)
        ? G.strip(set.x(0), top, set.px, set.bar, parts, { size }).body
        : G.text(set.x(0) + 14, top + set.bar / 2, 'Nothing moved', { size, weight: 700, mid: true, tone: 'soft' }),
      outcome(pair.answer(hidden), top, set),
    ]
  }

  const handle = ({ hidden }, now, top, set) => {
    const [start, slope] = hidden.edge, x = set.x(start + slope * now), y = top + set.bar + 20
    return [
      G.rule(x, top - 4, x, y, { tone: 'ink', size: 4 }),
      G.knob(x, y, { r: 17, grab: 'hidden', label: hidden.name, said: hidden.show(now), now, low: 0, high: hidden.high }),
    ]
  }

  const change = (now, value) => {
    const { step, high } = pairs[now.pair].hidden
    return { hidden: now.hidden.map((old, i) => i === now.pair ? G.clamp(G.snap(value, step), 0, high) : old) }
  }

  G.figure('twins', {
    claim: 'Two different stories can look the same from outside',
    rule: ['904', '1102'],
    state: { pair: 0, hidden: pairs.map(({ hidden }) => hidden.or) },
    draw(s, v) {
      const pair = pairs[v.now.pair], set = plan(pair, v), { either, step } = pair.hidden
      const parted = 1 - Math.min(1, Math.abs(v.now.pair - s.pair))
      const hidden = G.snap(G.mix(either, s.hidden[v.now.pair], parted), step)
      return {
        h: set.all,
        body: [
          street(pair.seen, set),
          G.box(0, set.sky + 4, v.w, set.all - set.sky - 4, { fill: 'zone' }),
          G.rule(0, set.sky + set.row, v.w, set.sky + set.row, { size: 2 }),
          G.group(story(pair, either, 'Either', set.top(0), set)),
          G.group(story(pair, hidden, 'Or', set.top(1), set)),
          handle(pair, hidden, set.top(1), set),
        ],
      }
    },
    grab: {
      hidden: (now, p, _, v) => {
        const pair = pairs[now.pair], set = plan(pair, v), [start, slope] = pair.hidden.edge
        return change(now, ((p.x - set.x(0)) / set.px - start) / slope)
      },
    },
    nudge: {
      hidden: (now, { by }) => {
        const { step, edge } = pairs[now.pair].hidden
        return change(now, now.hidden[now.pair] + by * step * Math.sign(edge[1]))
      },
    },
    enter: now => [{ set: { pair: now.pair - 1 }, ms: 0 }, { set: { pair: now.pair }, ms: 1800 }],
    say(now) {
      const pair = pairs[now.pair], hidden = now.hidden[now.pair]
      return agree(pair, hidden)
        ? 'These two stories now give the same answer, and that settles nothing. The street answers a question only when every story that fits it agrees.'
        : pair.say(hidden)
    },
    sign(now) {
      const pair = pairs[now.pair]
      return { state: 'unknown', word: pair.ask, note: agree(pair, now.hidden[now.pair]) ? 'Still open. Other stories would differ.' : 'The street fits both answers.' }
    },
    tries: pairs.map(({ name }, pair) => ({ name, set: { pair }, ms: 1500 })),
    table(now) {
      const { ask, seen, hidden, answer } = pairs[now.pair], both = [hidden.either, now.hidden[now.pair]]
      return {
        head: ['', 'Either', 'Or'],
        rows: [
          ['Everyone sees', ...both.map(() => seen.facts ?? seen.caption)],
          [hidden.name, ...both.map(value => hidden.show(value))],
          [ask, ...both.map(value => answer(value).slice(0, 2).join(' '))],
        ],
      }
    },
  })
}
