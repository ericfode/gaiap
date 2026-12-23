{
  const { G } = globalThis
  const { gaiap, h, cr, amount } = G

  const units = 4, price = 1400
  const yesterday = gaiap.run(gaiap.books(), [{ capital: { amount: 20000 } }, { buy: { units: 10, landed: 10000 } }, { service: { units, collected: 5200 } }])
  const takings = yesterday.revenue, old = yesterday.used, profit = gaiap.earnings(yesterday)
  const fresh = units * price
  const left = s => gaiap.surplus([gaiap.step({ collections: takings, recurring: old - s.back, replacement: s.paid })])

  const ways = {
    once: { back: old, paid: fresh },
    twice: { back: 0, paid: fresh },
    never: { back: old, paid: 0 },
  }
  const gap = -left(ways.once)
  const readings = {
    once: {
      say: `Water that had cost ${amount(old)} brought in ${amount(takings)}, so yesterday earned ${amount(profit)}. The same four units now cost ${amount(fresh)}, so the same ${amount(takings)} falls ${amount(gap)} short.`,
      sign: { state: 'draws', word: 'Runs down', note: `${amount(profit)} + ${amount(old)} − ${amount(fresh)}, so ${amount(gap)} must come from savings.` },
    },
    twice: {
      say: `The ${amount(profit)} is what was left after paying for yesterday’s water. Take the new water off it as well and the same four units are paid for twice, so a gap of ${amount(gap)} looks like ${amount(-left(ways.twice))}.`,
      sign: { state: 'refused', word: 'Wrong answer', note: `${amount(profit)} − ${amount(fresh)}. Water charged twice.` },
    },
    never: {
      say: `Put the ${amount(old)} back, stop there, and all ${amount(takings)} looks free to spend. The tank is still four units short and nobody has paid for them.`,
      sign: { state: 'refused', word: 'Wrong answer', note: `${amount(profit)} + ${amount(old)}. New water forgotten.` },
    },
  }

  const plan = v => {
    const tight = v.w < 620
    const high = tight ? 42 : 56, lane = tight ? 14 : 20, top = tight ? 44 : 50
    const low = left(ways.twice)
    const px = (v.w - (tight ? 15 : 26)) / (takings - low)
    return {
      tight, high, lane, size: tight ? 15 : 18, big: tight ? 18 : 28, bend: tight ? 13 : 22,
      x: centi => (centi - low) * px,
      row: i => top + i * (high + lane),
    }
  }

  const cell = (p, from, to, y, each, { fill, tone, line, fade }) => {
    const x = p.x(from) + 1.5, wide = p.x(to) - p.x(from) - 3
    const label = wide > (p.tight ? 24 : 60)
    return wide > 0 && G.group([
      line ? G.box(x + 1.5, y + 1.5, wide - 3, p.high - 3, { r: 5, fill: 'ground', line, dash: '6 6', size: 3 }) : G.box(x, y, wide, p.high, { r: 5, fill }),
      label && !p.tight && G.icon('water', x + wide / 2 - 16, y + p.high / 2, 22, { tone }),
      label && G.text(x + wide / 2 + (p.tight ? 0 : 12), y + p.high / 2, amount(each), { size: p.size, weight: 800, at: 'middle', mid: true, tone }),
    ], { fade })
  }
  const looks = {
    old: { fill: 'soft', tone: 'ground' },
    fresh: { fill: 'goods', tone: 'on-goods' },
    unpaid: { line: 'soft', tone: 'soft' },
  }
  const four = (p, end, each, y, look, from = -Infinity, until = end) => G.range(units).map(i => {
    const to = end - i * each
    return cell(p, Math.max(from, to - each), Math.min(until, to), y, each, look)
  })

  const route = (p, s) => {
    const upper = p.row(1) - p.lane / 2, lower = p.row(2) - p.lane / 2
    const kept = p.x(profit + s.back), turn = kept + p.bend * s.back / old
    const path = G.path([[p.x(profit), upper], ...s.back ? [[turn, upper]] : [], [turn, lower], [p.x(left(s)), lower]], { r: p.bend })
    const out = kept - p.x(profit), home = kept - p.x(left(s))
    const seen = out + home + (path.long - out - home) * G.clamp(s.paid / 400, 0, 1)
    const head = path.at(seen / path.long), size = p.tight ? 4 : 5, long = p.tight ? 11 : 15
    return [
      G.shape(path.d, { line: 'ink', size, dash: `${Math.max(0, seen - long + 2)} 9999`, cap: 'butt' }),
      seen > long && h`<path d="M0 0L${-long} ${-long * 0.6}V${long * 0.6}Z" transform="translate(${head.x} ${head.y}) rotate(${head.angle})" fill="var(--ink)"/>`,
      G.dot(p.x(profit), upper, p.tight ? 5 : 7, { line: 'ink', size: p.tight ? 3 : 4 }),
    ]
  }
  const answer = (p, x, i, question, text, tone) => [
    G.text(x, p.row(i) + p.high / 2 - (p.tight ? 12 : 17), question, { size: p.tight ? 14 : 16, weight: 600, at: 'end', mid: true, tone: 'soft', room: x }),
    G.text(x, p.row(i) + p.high / 2 + (p.tight ? 8 : 9), text, { size: p.big, weight: 800, at: 'end', mid: true, tone }),
  ]

  G.figure('walk', {
    claim: 'A station can earn 12 and still be 4 short',
    rule: ['502', '503'],
    state: { water: 'once', ...ways.once },
    draw(s, v) {
      const p = plan(v)
      const result = left(s), kept = profit + s.back, zero = p.x(0), end = p.x(takings)
      const short = Math.max(0, -result)
      const wide = p.x(0) - p.x(-short)
      const missing = `Gap ${cr(G.snap(short, 100))}`
      const inside = G.width(missing, p.big, 800) + 24 < wide
      const under = p.row(2) + p.high + 9
      const again = G.fit([`−${amount(fresh)} to buy the same four units again`, `−${amount(fresh)} to buy the same again`], p.x(profit + v.now.back), p.size, 700)
      return {
        h: p.row(2) + p.high + 40,
        body: [
          G.box(zero, p.row(0), p.x(profit) - zero - 1.5, p.high, { fill: 'ink' }),
          four(p, takings, old / units, p.row(0), looks.old),
          G.span(p.x(profit), end, p.row(0) - 9, { label: `${v.now.back ? '+' : ''}${amount(old)} already spent on the old water`, size: p.size, at: 'end' }),
          G.box(zero, p.row(1), end - zero, p.high, { fill: 'trade' }),
          G.text((p.x(profit) + end) / 2, p.row(1) + p.high / 2, `Guests paid ${cr(takings)}`, { size: p.size, weight: 700, at: 'middle', mid: true, tone: 'ground' }),
          short > 0 && G.box(zero - wide, p.row(1), wide, p.high, { fill: 'short' }),
          G.rule(zero, p.row(0) - 9, zero, p.row(1) + p.high, { size: 4, tone: 'ink' }),
          s.paid < fresh && four(p, takings, price, p.row(2), { ...looks.unpaid, fade: s.back / old }, -Infinity, takings - s.paid),
          four(p, takings, old / units, p.row(2), looks.old, kept),
          four(p, kept, price, p.row(2), looks.fresh, result),
          route(p, s),
          answer(p, zero - 14, 0, ['What did yesterday earn?', 'Yesterday'], `Profit ${cr(profit)}`),
          inside ? G.text(zero - wide / 2, p.row(1) + p.high / 2, missing, { size: p.big, weight: 800, at: 'middle', mid: true, tone: 'ground' })
            : answer(p, zero - wide - 14, 1, ['Can it pay for tomorrow?', 'Tomorrow'], result < 0 ? missing : `${cr(G.snap(result, 100))} to spare`, result < 0 ? 'short' : 'ink'),
          v.now.paid ? G.group(G.span(p.x(result), p.x(kept), under, { side: 'below', label: again, size: p.size, at: 'end' }), { fade: G.clamp(s.paid * 2 / fresh, 0, 1) })
            : G.span(p.x(takings - fresh), end, under, { side: 'below', label: 'Nobody has paid for these', size: p.size, at: 'end' }),
          !v.now.back && G.span(p.x(kept) + 3, end, under, { side: 'below', label: `${amount(old)} charged again`, size: p.size, at: 'end' }),
        ],
      }
    },
    pick: {
      water: (now, way) => [
        { set: { water: way, back: 0, paid: 0 }, ms: 350 },
        ...ways[way].back ? [{ set: { back: old }, ms: 900 }] : [],
        ...ways[way].paid ? [{ set: { paid: fresh }, ms: 1200 }] : [],
      ],
    },
    say: s => readings[s.water].say,
    sign: s => ({ ...readings[s.water].sign, figure: cr(left(s), { sign: true }) }),
    controls: [{ kind: 'choice', key: 'water', label: 'Charge tomorrow for water', options: [['once', 'Once'], ['twice', 'Twice'], ['never', 'Never']] }],
    table: () => ({
      head: ['', 'Charged once', 'Charged twice', 'Never charged'],
      rows: [
        ['Profit', ...Object.values(ways).map(() => cr(profit))],
        ['Water used yesterday, put back', ...Object.values(ways).map(way => cr(way.back, { sign: true }))],
        ['The same four units tomorrow', ...Object.values(ways).map(way => cr(-way.paid))],
        ['Left for tomorrow', ...Object.values(ways).map(way => cr(left(way), { sign: true }))],
      ],
    }),
  })
}
