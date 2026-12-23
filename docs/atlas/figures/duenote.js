{
  const { G } = globalThis
  const { gaiap, h, cr, amount } = G

  const unit = 1000, needed = 4, takings = 5200, water = needed * unit
  const borrowed = 5000, repaid = 3000, coupon = 250, couponPaid = 100, dividends = 200
  const loan = borrowed - repaid, interest = coupon - couponPaid, owed = loan + interest
  const books = gaiap.run(gaiap.books(), [{ capital: { amount: 10000 } }, { loan: { principal: borrowed } }, { buy: { units: 10, landed: 10 * unit } }, { service: { units: needed, collected: takings } }])
  const free = books.cash - repaid - couponPaid - dividends
  const test = (units, due) => gaiap.assess(null, [], free, [gaiap.step({ collections: takings }), gaiap.step({ replacement: units * unit, mandatory: due })])
  const reading = s => ({ due: owed - s.hidden, ...test(needed, owed - s.hidden), grows: test(needed + 1, owed - s.hidden).verdict === 'selfMaintaining' })

  const frame = v => {
    const tight = v.w < 620
    const r = tight ? 14 : 18, high = tight ? 50 : 72, top = tight ? 48 : 58
    const px = (v.w - r * 2 - (tight ? 8 : 40)) / (water + owed)
    return { tight, r, high, top, second: top + high + 6, size: tight ? 15 : 19, big: tight ? 18 : 26, x: centi => centi * px }
  }

  const bar = (p, from, to, y, fill, text = [], tone = 'ground', until = to) => [
    G.box(p.x(from) + 1, y, p.x(to) - p.x(from) - 2, p.high, { fill }),
    G.text((p.x(from) + p.x(until)) / 2, y + p.high / 2, text, { size: p.size, weight: 700, at: 'middle', mid: true, tone, room: p.x(until) - p.x(from) - 12 }),
  ]

  const touchable = body => h`<g style="display:block;touch-action:none">${body}</g>`
  const cloth = (p, due) => {
    const from = p.x(water + due) + 2, to = p.x(water + owed) + p.r * 2 + 7, wide = to - from
    const top = p.second - 4, hem = p.second + p.high + 8, middle = p.second + p.high * 0.42
    const pleats = 9, pleat = wide / pleats
    return [
      G.group([
        G.shape(`M${from} ${top}H${to}V${hem}${`q${-pleat / 2} 10 ${-pleat} 0`.repeat(pleats)}Z`, { fill: 'zone', line: 'ink', size: 2.5 }),
        G.range(pleats - 1, 1).map(i => G.rule(from + pleat * i, top + 1, from + pleat * i, hem, { size: 2 })),
        G.text(from + p.r * 2 + 9, middle, ['The loan is left out', 'Loan left out'], { size: p.size, weight: 700, mid: true, room: wide - p.r * 2 - 18, halo: 'zone' }),
      ]),
      touchable(G.knob(from + p.r + 2, middle, { r: p.r, grab: 'cloth', label: 'Pull the cloth off the loan', now: due ? 1 : 0, low: 0, high: 1 })),
    ]
  }

  const outcome = (p, margin) => {
    const rolling = `${cr(Math.abs(margin % 50 ? G.snap(margin, 100) : margin))} ${margin < 0 ? 'short' : 'left over'}`
    const [from, to] = [p.x(takings - margin), p.x(takings)].sort((a, b) => a - b)
    return G.span(from, to, p.top - 10, { label: rolling, size: p.big, weight: 800, at: 'end', tone: margin < 0 ? 'short' : 'ink' })
  }

  G.figure('duenote', {
    claim: 'Forget the loan and the station looks healthy',
    rule: ['310', '504', '903'],
    state: { hidden: owed },
    draw(s, v) {
      const p = frame(v), { due, margin } = reading(s)
      const named = G.fit(`Loan past due, ${cr(loan)}`, p.x(takings - water) - 12, p.size, 700)
      const under = { size: p.tight ? 15 : 17, weight: 600, at: 'end', fade: G.clamp((due - loan) / interest, 0, 1) }
      const page = [
        outcome(p, margin),
        bar(p, 0, takings, p.top, 'trade', [`Guests paid ${cr(takings)}`]),
        margin < 0 && bar(p, takings, takings - margin, p.top, 'short'),
        bar(p, 0, water, p.second, 'goods', [`Four units of water, ${cr(water)}`, `Water, ${cr(water)}`], 'on-goods'),
        bar(p, water, water + loan, p.second, 'fund', due < takings - water ? [] : named, 'ground', takings),
        bar(p, water + loan, water + owed, p.second, 'fund'),
        under.fade > 0.4 && G.text(p.x(water + owed), p.second + p.high + (p.tight ? 24 : 28), named ? `and ${cr(interest)} of interest` : `Loan of ${amount(loan)} and ${amount(interest)} interest, past due`, under),
        G.rule(p.x(takings), p.top - 3, p.x(takings), p.second + p.high + 3, { tone: 'ink', size: p.tight ? 4 : 5 }),
      ]
      return { h: p.second + p.high + (p.tight ? 34 : 38), body: [G.group(page), cloth(p, due)] }
    },
    grab: { cloth: (now, { began, dx }, _, v) => ({ hidden: G.clamp(began.hidden - dx / frame(v).x(1), 0, owed) }) },
    drop: { cloth: now => ({ hidden: now.hidden > owed / 2 ? owed : 0 }) },
    nudge: { cloth: (now, { by }) => ({ hidden: by > 0 ? 0 : owed }) },
    pick: { hidden: (now, hide) => ({ hidden: hide ? owed : 0 }) },
    say: s => s.hidden
      ? `The page adds up: ${amount(takings)} came in, ${amount(water)} buys the water again, ${amount(takings - water)} is left. Pull the cloth aside to see the loan it leaves out.`
      : `The lender is owed ${amount(loan)} and ${amount(interest)} of interest, both past due. After the water and the lender, the station is ${cr(-reading(s).margin)} short.`,
    sign: s => {
      const { margin, verdict, grows } = reading(s), figure = cr(margin % 50 ? G.snap(margin, 100) : margin, { sign: true })
      if (verdict === 'drawsCapital') return { state: 'draws', word: 'Runs down', figure, note: `${figure.slice(1)} must come from savings.` }
      if (grows) return { state: 'funded', word: 'Pays for one more', figure, note: 'Enough for a fifth unit, says the page without the loan.' }
      return { state: 'holds', word: 'Can do it again', figure, note: 'So says the page without the loan.' }
    },
    controls: [{ kind: 'switch', key: 'hidden', label: 'Leave out the loan' }],
    table: () => ({
      head: ['', 'Loan left out', 'Loan included'],
      rows: [
        ['Guests paid', cr(takings), cr(takings)],
        ['Four units of water', cr(-water), cr(-water)],
        ['Loan past due', 'missing', cr(-loan)],
        ['Interest past due', 'missing', cr(-interest)],
        ['Left', cr(test(needed, 0).margin, { sign: true }), cr(test(needed, owed).margin)],
      ],
    }),
  })
}
