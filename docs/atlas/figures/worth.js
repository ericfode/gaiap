{
  const { G } = globalThis
  const { gaiap, cr, word, capital } = G

  const units = 10, party = 4
  const each = { paid: 1000, fare: 1300, bid: 800, quote: 1400 }
  const held = gaiap.run(gaiap.books(), [{ capital: { amount: units * each.paid } }, { buy: { units, landed: units * each.paid } }])
  const [sold] = gaiap.fills(6, [units])
  const takings = stock => stock >= party ? party * each.fare : 0
  const paid = held.basis, usual = units * each.fare, ready = sold * each.bid
  const anew = gaiap.costOf({ delivered: G.range(units).map(() => each.quote) }, units)
  const next = takings(party) - takings(party - 1)

  const answers = [
    {
      ask: 'What did we pay for them?', covers: units, value: paid,
      place: 'Balance sheet', into: 'on the balance sheet', note: 'What is still tied up in the water.',
      say: `We paid ${cr(each.paid)} each, so ${cr(paid)} stays on the balance sheet until the water is used or sold. Pick another question and the same ten units go there.`,
    },
    {
      ask: 'What do they usually bring in?', covers: units, value: usual,
      place: 'Check for losses', into: 'in the check for losses', note: 'More than we paid, so no loss to record.',
      say: `Guests usually pay ${cr(each.fare)} a unit and nothing more has to be spent, so ${cr(usual)}. If this ever fell below the ${cr(paid)} we paid, the difference would be a loss.`,
    },
    {
      ask: 'What can we get by the deadline?', covers: sold, value: ready, more: `${word(units - sold)} unsold`,
      place: 'Ready cash', into: 'in the list of ready cash', note: `${capital(word(sold))} find a buyer in time. ${capital(word(units - sold))} do not.`,
      say: `Vega will take ${word(sold)} in time, at ${cr(each.bid)} each after haulage. That is ${cr(ready)}. The other ${word(units - sold)} have no buyer, and the report has to say so.`,
    },
    {
      ask: 'What would ten new ones cost?', covers: units, value: anew,
      place: 'Restocking plan', into: 'in the restocking plan', note: 'What it takes to fill the tank again.',
      say: `Sellers ask ${cr(each.quote)} each, delivered, so ten new ones cost ${cr(anew)}. That is a bill for tomorrow. The water we already hold earned nothing from it.`,
    },
    {
      ask: 'Where does the next one help most?', covers: 1, value: next, more: 'at Borealis',
      place: 'Planning notes', into: 'in the planning notes', note: 'If takings are the goal.',
      say: `Borealis has water for ${word(party - 1)}, and a party of ${word(party)} who come together or not at all. One more unit there brings in ${cr(next)}. At Aurora it would sit in the tank.`,
    },
  ]
  const total = G.sum(answers, a => a.value)

  const plan = v => {
    const tight = v.narrow
    const look = tight
      ? { size: 15, big: 19, small: 14, step: 80, high: 30, aside: 10, parked: 11, amount: 13, below: 33, dash: '3 3', line: 2 }
      : { size: 17, big: 23, small: 15, step: 88, high: 40, aside: 14, parked: 30, amount: 14, below: 39, dash: '6 6', line: 3 }
    const place = answer => tight ? answer.place : answer.into
    const placed = answer => G.width(place(answer), look.small, 700)
    const px = Math.min(...answers.map(a => (v.w - look.aside - placed(a)) / a.value))
    const rows = answers.map((answer, i) => {
      const y = 46 + i * look.step, end = answer.value * px, aside = end + look.aside
      const said = cr(answer.value, { sign: v.now.sum > 0 && i > 0 }), words = aside + G.width(said, look.big, 800) + 8
      const park = Math.max(words + G.width(answer.more ?? '', look.size, 500), aside + placed(answer)) + 14
      return { ...answer, i, y, end, aside, said, words, park, label: place(answer), each: end / answer.covers, parked: Math.min(look.parked, (v.w - park) / (units - answer.covers)) }
    })
    return { ...look, rows, w: v.w, end: rows.at(-1).y + look.high + 22 }
  }

  const seat = ({ covers, each, park, parked, y }, k) => k < covers ? { x: k * each, y, w: each } : { x: park + (k - covers) * parked, y, w: parked }

  const wagon = ({ x, y, w }, { high }, look) => {
    const gap = Math.min(4, w * 0.12)
    return G.box(x + gap / 2, y + 7, w - gap, high, { r: Math.min(8, w / 4), ...look })
  }
  const water = (spot, p) => [
    wagon(spot, p, { fill: 'goods' }),
    G.icon('water', spot.x + spot.w / 2, spot.y + 7 + p.high / 2, Math.min(p.high * 0.58, spot.w * 0.8), { tone: 'on-goods' }),
  ]

  const ruler = (row, p, { asked, empty }) => {
    const seats = G.range(row.covers).map(k => seat(row, k))
    return G.group([
      G.box(0, row.y - 28, p.w, p.step - 4, { fill: 'transparent' }),
      G.span(0, row.end, row.y, { label: row.ask, at: 'start', size: p.size }),
      empty ? seats.map(spot => wagon(spot, p, { fill: 'ground', line: 'short', dash: p.dash, size: p.line })) : G.group(seats.map(spot => water(spot, p)), { fade: 0.28 }),
      G.text(row.aside, row.y + p.amount, row.said, { size: p.big, weight: 800, mid: true }),
      row.more && G.text(row.words, row.y + p.amount, row.more, { size: p.size, mid: true }),
      G.text(row.aside, row.y + p.below, row.label, { size: p.small, weight: asked ? 700 : 500, tone: asked ? 'ink' : 'soft', mid: true }),
    ], { tap: `ask:${row.i}`, label: `${row.ask}, ${cr(row.value)}` })
  }

  const hop = (from, ask, sum, ms) => [{ set: { from, ask, go: 0, sum }, ms: 0 }, { set: { go: 1 }, ms: from === ask ? 0 : ms }]
  const lap = adding => answers.flatMap((_, i) => hop(i, (i + 1) % answers.length, adding * (i + 1), 540))

  G.figure('worth', {
    claim: 'The same water has five prices, one for each question',
    rule: ['400'],
    state: { ask: 0, from: 0, go: 1, sum: 0 },
    enter: () => lap(0),
    draw(s, v) {
      const p = plan(v)
      const from = p.rows[Math.round(s.from)], to = p.rows[Math.round(s.ask)], here = s.go < 0.5 ? from : to
      return {
        h: p.end,
        body: [
          p.rows.map(row => ruler(row, p, { asked: row === here && !v.now.sum, empty: s.sum > row.i && row !== here })),
          G.range(units).map(k => G.group(water(G.mix(seat(from, k), seat(to, k), s.go), p), { k: `unit-${k}` })),
        ],
      }
    },
    tap: { ask: (now, i) => hop(now.ask, Number(i), 0, 700) },
    press: { add: now => now.sum ? { sum: 0 } : [...hop(now.ask, 0, 0, 500), ...lap(1)] },
    say: s => s.sum ? `To reach ${cr(total)} the same ten units would have to be in five places at once. Every answer is true on its own page, and none is added to another.` : answers[s.ask].say,
    sign: s => s.sum
      ? { state: 'refused', word: 'Refused', figure: cr(total), note: 'The same water, counted five times.' }
      : { state: 'holds', word: answers[s.ask].place, figure: cr(answers[s.ask].value), note: answers[s.ask].note },
    controls: s => [{ kind: 'press', name: 'add', label: s.sum ? 'Take the sum back' : 'Add them up' }],
    table: () => ({
      head: ['Question', 'Made of', 'Answer', 'Where it belongs'],
      rows: answers.map(a => [a.ask, `${a.covers} at ${cr(a.value / a.covers)}`, cr(a.value), a.place]),
    }),
  })
}
