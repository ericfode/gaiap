{
  const { G } = globalThis
  const { gaiap, cr, amount, word, capital } = G

  const price = 1000, ordered = 10, filled = 6, fee = 300, most = 3
  const paid = filled * price
  const entry = (eventId, tick, event) => ({ key: { source: 'market', epoch: 1, eventId }, effective: tick, observed: tick, admitted: tick, event })
  const receipt = entry('71', 5, { buy: { units: filled, landed: paid } })
  const journal = gaiap.admitAll([
    entry('7-accepted', 2, { restrictCash: { amount: ordered * price } }),
    entry('71-escrow', 5, { freeCash: { amount: paid } }), receipt,
    entry('7-canceled', 9, { freeCash: { amount: ordered * price - paid } }),
  ])
  const opening = gaiap.run(gaiap.books(), [{ capital: { amount: 20000 } }])
  const books = [1, 2, 5, 9].map(tick => gaiap.close(opening, journal, { economic: tick, knowledge: tick }))
  const cells = opening.cash / price
  const locked = cr(books[1].restricted), freed = cr(books[3].cash - books[2].cash), came = word(books[2].units)
  const steps = [
    { name: 'Asked', status: 'Asked', say: `The station asks Vega for ${word(ordered)} units of water at ${cr(price)} each, market fee included. Nothing is locked and nothing has moved.`, note: 'A request only shows what the station wants.' },
    { name: 'Accepted', status: 'Accepted', say: `Vega accepts, and ${locked} is locked so that it cannot be spent twice. The station still owns the same ${cr(gaiap.netAssets(books[1]))}, and no water.`, note: `${locked} is locked, and it is still ours.` },
    { name: `${capital(came)} arrive`, status: `${capital(came)} of ${word(ordered)} filled`, say: `${capital(came)} units arrive, and only now does something change hands. ${cr(paid)} goes out, ${cr(fee)} of it a market fee, and the water is ours.`, note: `${cr(paid)} went out and ${came} units came in.` },
    { name: 'Rest canceled', status: 'Rest canceled', say: `The rest is canceled, the gate lifts and ${freed} is free again. The ${cr(fee)} fee on the ${came} that came stays charged.`, note: `The ${freed} that was still locked is free again.` },
  ]

  const plan = v => {
    const tight = !v.wide, cell = v.w / cells, deep = 38, slip = v.w / 4 - 23
    const theirs = tight ? 126 : 42, ours = theirs + deep + (tight ? 58 : 60), foot = ours + deep
    return {
      tight, cell, deep, theirs, ours, foot, zone: foot + (tight ? 48 : 38), X: i => i * cell,
      papers: tight ? [[1, v.w / 2 - 6], [v.w / 2 + 6, v.w / 2 - 22]] : [[1, slip], [slip + 20, slip]], top: tight ? 2 : 10, high: tight ? 76 : 88,
    }
  }

  const tile = (at, x, y, wide, look) => G.box(x + 2, y, wide - 4, at.deep, { r: 5, ...look })
  const cash = (at, x, y, wide) => tile(at, x, y, wide, { fill: 'ink' })
  const crate = (at, x, y, wide) => [
    tile(at, x, y, wide, { fill: 'goods', line: 'goods-edge', size: 1.5 }),
    G.icon('water', x + wide / 2, y + at.deep / 2, Math.min(24, wide * 0.72), { tone: 'on-goods' }),
  ]
  const purse = (at, gate) => G.range(cells - filled).map(i => {
    const give = i === ordered || i === ordered - 1 ? gate * 4 : 0
    return cash(at, at.X(i) + (i === ordered ? give : 0), at.ours, at.cell - give)
  })
  const swap = (at, i, t) => {
    const x = at.X(cells - filled + i), part = Math.min(0.5, Math.sin(Math.PI * t) * 0.64), wide = at.cell * (1 - part)
    return [cash(at, x, G.mix(at.ours, at.theirs, t), wide), crate(at, x + at.cell * part, G.mix(at.theirs, at.ours, t), wide)]
  }

  const gate = (at, t) => {
    const x = at.X(ordered), lift = (t - 1) * 46, top = at.ours - (at.tight ? 14 : 18) + lift, end = at.foot + 9 + lift
    return G.group([G.rule(x, top, x, end, { tone: 'ink', size: 5, cap: 'round' }), G.dot(x, top, at.tight ? 14 : 17, { fill: 'ink' }), G.icon('lock', x, top - 1, at.tight ? 15 : 18, { tone: 'ground' })], { fade: t })
  }

  const paper = (at, i, lines, { shift = 0, fade, blank } = {}) => {
    const [x, wide] = at.papers[i]
    return G.group([
      G.ticket(x + shift, at.top + shift, wide, at.high, { size: 2.5, line: blank ? 'soft' : 'ink' }),
      !blank && lines.map((line, n) => G.text(x + (at.tight ? 15 : 18), at.top + (at.tight ? 23 : 28) + n * (at.tight ? 21 : 24), line, { size: n ? at.tight ? 14 : 15 : 17, weight: n === 1 ? 500 : 700, room: wide - 26 })),
    ], { fade })
  }

  const inside = (at, b) => {
    const free = b.cash / price, locked = b.restricted / price
    return [[0, free, 'Free', b.cash], [free, free + locked, 'Locked', b.restricted], [cells - b.units, cells, at.tight ? 'Water' : 'Water at cost,', b.basis]]
      .filter(([from, to]) => to > from)
      .map(([from, to, name, value]) => G.text((at.X(from) + at.X(to)) / 2, at.foot + (at.tight ? 20 : 25), `${name}${at.tight ? '\n' : ' '}${cr(value)}`, { size: at.tight ? 14 : 17, weight: 700, at: 'middle' }))
  }

  const outside = (at, b, moved) => {
    const left = word(ordered - b.units), whose = [`Vega’s ${left} units of water`, `Vega’s ${left} units`]
    const middle = (at.X(ordered + ordered - filled) + at.X(cells)) / 2, late = G.clamp(moved * 4 - 3, 0, 1), look = { size: at.tight ? 14 : 16, weight: 700 }
    return [
      at.tight ? G.text(at.X(ordered) - 10, at.theirs + at.deep / 2, whose, { ...look, at: 'end', mid: true, room: at.X(ordered) - 11 })
        : G.text(at.X(ordered) + 2, at.theirs - 12, whose, { ...look, room: at.X(ordered - filled) }),
      b.units > 0 && (at.tight
        ? [G.text(middle, at.theirs - 9, `Paid ${cr(paid)}`, { ...look, at: 'middle', fade: late }), G.text(middle, at.theirs + at.deep + 17, `${cr(fee)} is a fee`, { ...look, weight: 500, at: 'middle', fade: late })]
        : G.text(middle, at.theirs - 12, `Paid ${cr(paid)}, ${cr(fee)} of it a market fee`, { ...look, at: 'middle', fade: late })),
    ]
  }

  const seen = n => [`Seen ${n === 2 ? 'twice' : `${word(n)} times`}, counted once`, `Seen ${n}, counted 1`]
  const copies = (at, again) => G.range(Math.ceil(again), 1).reverse().map(n => {
    const t = G.clamp(again - n + 1, 0, 1)
    return paper(at, 1, [], { blank: true, shift: n * 5 - (1 - t) * 40, fade: t })
  })

  G.figure('evidence', {
    claim: 'An order counts only for what has arrived',
    rule: ['201', '300'],
    state: { at: 1, gate: 1, moved: 0, again: 0 },
    draw(s, v) {
      const at = plan(v), stage = s.moved > 0.5 ? s.gate > 0.5 ? 2 : 3 : s.gate > 0.5 ? 1 : 0, b = books[stage]
      return {
        h: at.zone + 36,
        body: [
          G.box(0, at.ours - 24, v.w, at.zone - at.ours + 24, { fill: 'zone', r: 6 }),
          G.range(ordered - filled).map(i => crate(at, at.X(ordered + i), at.theirs, at.cell)),
          purse(at, s.gate), G.range(filled).map(i => swap(at, i, s.moved)),
          s.gate > 0 && gate(at, s.gate),
          inside(at, b), outside(at, b, s.moved),
          G.span(1, v.w - 1, at.zone + 9, { side: 'below', label: `Ours, ${cr(gaiap.netAssets(b))}`, size: at.tight ? 15 : 17 }),
          paper(at, 0, ['Order 7', [`${capital(word(ordered))} units of water, ${cr(price)} each`, `${capital(word(ordered))} water, ${cr(price)} each`, `${capital(word(ordered))} water`], steps[stage].status]),
          s.moved > 0 && [
            copies(at, s.again),
            paper(at, 1, ['Receipt 71', [`${capital(came)} units of water, ${cr(paid)}`, `${capital(came)} water, ${cr(paid)}`], v.now.again ? seen(v.now.again + 1) : 'Counted once'], { fade: s.moved }),
          ],
        ],
      }
    },
    pick: { at: (now, at) => ({ set: { at, gate: at === 1 || at === 2 ? 1 : 0, moved: at > 1 ? 1 : 0, again: 0 }, ms: at === 2 ? 1100 : 600 }) },
    press: { again: now => ({ again: now.again + 1 }) },
    say: s => s.again ? `Receipt 71 comes in ${s.again === 1 ? 'a second time' : 'yet again'} with the same number, so it is the same event. It counts once, and nothing moves.` : steps[s.at].say,
    sign: s => s.again && gaiap.admit(journal, receipt).repeat
      ? { state: 'holds', word: 'Already seen', figure: cr(0), note: 'Receipt 71 is in the books once.' }
      : { state: 'holds', word: s.at === 2 ? `${capital(came)} changed hands` : 'Nothing changed hands', note: steps[s.at].note },
    controls: s => [
      { kind: 'steps', key: 'at', label: 'The order', names: steps.map(step => step.name) },
      { kind: 'press', name: 'again', label: 'The same receipt arrives again', off: s.at < 2 || s.again >= most },
    ],
    table: () => ({
      head: ['', 'Free cash', 'Locked cash', 'Water at cost', 'Ours in all'],
      rows: steps.map(({ name }, i) => [name, ...[books[i].cash, books[i].restricted, books[i].basis, gaiap.netAssets(books[i])].map(amount)]),
    }),
  })
}
