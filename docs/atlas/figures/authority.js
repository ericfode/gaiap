{
  const { G } = globalThis
  const { gaiap, h, cr, count } = G
  const used = 4, takings = 5200, price = 1000, valued = 1400, target = 10

  const before = gaiap.run(gaiap.books(), [{ capital: { amount: 20000 } }, { buy: { units: 10, landed: 10000 } }, { service: { units: used, collected: takings } }])
  const { incrementFunded } = gaiap.station({
    free: before.cash, receipts: takings, required: used,
    offers: { delivered: G.range(used + 1).map(() => price), complete: true }, slots: { exactCount: { quantity: used + 1 } },
  })
  const ordered = used + Number(incrementFunded)
  const after = gaiap.post(before, { buy: { units: ordered, landed: ordered * price } })
  const spent = before.cash - after.cash

  const papers = [
    { name: 'The report', says: `we can afford ${G.word(ordered)}`, say: `The report says the station can afford ${G.word(ordered)} units. That helps somebody decide, but the report itself cannot spend a credit.` },
    { name: 'A budget', says: `${cr(spent)} for water`, say: `The budget sets aside ${cr(spent)} for water. Until somebody orders and a seller delivers, the cash is untouched and the tank holds ${G.word(before.units)} units.` },
    { name: 'A target', says: `${G.word(target)} units`, say: `The target is ${G.word(target)} units in the tank. Writing that down delivered nothing, and the tank still holds ${G.word(before.units)}.` },
    { name: 'Our own price', says: `${cr(valued)} a unit`, say: `We value our own water at ${cr(valued)} a unit. Nobody outside has bought any at that price, so there is no sale and no new cash.` },
    { name: 'A model\u2019s score', says: '93 out of 100', say: 'A model gives the station 93 points out of 100. Points are an opinion, and they add no cash and no water.' },
    { name: 'A house rule', says: 'stock counts as sold', say: 'Our own house rule cannot bend the standard. A change counts once it is published with its scope, the game version it starts in and a worked example.' },
  ]
  const only = k => papers.map((_, i) => i === k ? 1 : 0)

  const spring = 26, give = 16
  const wide = w => {
    const left = Math.round(w * (w < 800 ? 0.54 : 0.48)), y = 96
    return {
      h: 194, long: 176, high: 56, deep: 176, size: 12, stop: left - 40, spot: along => [along, y], zone: [left, 8, w - left, 176], ours: [w - 16, 172],
      paper: [0, 40], knob: [-88, 0], text: [8, -10], cash: [G.mix(left, w, 0.24), y], water: [G.mix(left, w, 0.76), y],
    }
  }
  const tall = w => {
    const x = Math.round(w * 0.26), y = 318
    return {
      down: true, h: 390, long: 172, high: 70, deep: 70, size: 10, stop: 212, spot: along => [x, along], zone: [0, 244, w, 142], ours: [w - 16, 374],
      paper: [x + 26, 14], knob: [0, -35], text: [0, -2], cash: [x, y], water: [w - x, y],
    }
  }
  const layout = v => {
    const set = v.w < 620 ? tall(v.w) : wide(v.w)
    return { ...set, first: set.deep / 2 + 24, last: set.stop - spring - set.deep / 2 }
  }

  const arrive = (t, { first, last }) => t < 0.8 ? G.mix(first, last, t / 0.8)
    : last + Math.min(give, (last - first) * 0.08) * Math.sin(Math.PI * (t - 0.8) / 0.2)
  const slide = (from, by, { first, last }, limit) => ({ push: G.clamp(from + by, first - last, limit) })

  const buffer = ([x, y], gap, down) => h`<g transform="translate(${x} ${y}) rotate(${down ? 90 : 0})">${[
    G.box(0, -32, 10, 64, { r: 2, fill: 'short' }),
    [-16, 16].map(at => [G.box(4 - gap, at - 3, gap, 6, { fill: 'short' }), G.box(-gap, at - 9, 6, 18, { r: 2, fill: 'short' })]),
  ]}</g>`

  const payment = ({ x, y }) => [
    G.box(x - 30, y - 14, 60, 28, { r: 7, fill: 'zone' }),
    G.box(x - 28, y - 12, 56, 24, { r: 5, fill: 'trade' }),
    G.text(x, y, cr(spent), { size: 14, weight: 800, tone: 'ground', at: 'middle', mid: true }),
  ]
  const place = ([x, y], name, value) => [
    G.stop(x, y, { r: 13, size: 5 }),
    G.text(x, y - 27, name, { size: 16, weight: 700, at: 'middle' }),
    G.text(x, y + 42, value, { size: 19, weight: 800, at: 'middle' }),
  ]

  G.figure('authority', {
    claim: 'A report can advise, but it cannot spend',
    rule: ['802', '1001'],
    state: { paper: 0, at: only(0), push: 0, trip: 0 },
    draw(s, v) {
      const set = layout(v), paper = papers[v.now.paper], { long, high, first, last } = set
      const along = Math.max(first, arrive(s.at[v.now.paper], set) + s.push), [x, y] = set.spot(along)
      const real = G.path([set.cash, set.water]), clear = 44 / real.long, middle = real.at(0.5)
      const [tx, ty] = set.text, [kx, ky] = set.knob
      return {
        h: set.h,
        body: [
          G.zone(...set.zone),
          G.text(...set.ours, 'Ours', { size: 15, weight: 700, tone: 'soft', at: 'end' }),
          G.track([set.spot(0), set.spot(set.stop)], { tone: 'ink', size: set.size, style: 'planned', cap: 'butt' }),
          buffer(set.spot(set.stop), Math.min(spring, set.stop - along - set.deep / 2), set.down),
          G.text(...set.paper, 'On paper', { size: 15, weight: 700, tone: 'soft' }),
          G.track([set.cash, set.water], { tone: 'trade', size: set.size }),
          G.gate(middle.x, middle.y, { long: 36, open: !!v.now.trip }),
          !v.now.trip && G.text(middle.x, middle.y - 27, ['needs an order', 'no order'], { size: 14, weight: 600, tone: 'soft', at: 'middle', room: set.down ? v.w : 2 * (Math.abs(set.water[0] - middle.x) - G.width('Water', 16, 700) / 2 - 7) }),
          s.trip > 0 && s.trip < 1 && payment(real.at(G.mix(clear, 1 - clear, s.trip))),
          place(set.cash, 'Cash', cr((v.now.trip ? after : before).cash)),
          place(set.water, 'Water', count((s.trip === 1 ? after : before).units, 'unit')),
          G.group([
            G.box(x - long / 2, y - high / 2, long, high, { r: 7, fill: 'ground', line: 'ink', size: 3 }),
            G.text(x + tx, y + ty, paper.name, { size: 16, weight: 700, at: 'middle', mid: true }),
            G.text(x + tx, y + ty + 22, paper.says, { size: 15, at: 'middle', mid: true }),
            G.knob(x + kx, y + ky, { r: 15, way: set.down ? 'v' : 'h' }),
          ], { grab: 'push', label: `Push toward cash: ${paper.name}`, now: Math.round(100 * Math.min(1, (along - first) / (last - first))), low: 0, high: 100 }),
        ],
      }
    },
    grab: { push: (now, p, _, v) => slide(p.began.push, layout(v).down ? p.dy : p.dx, layout(v), give) },
    drop: { push: now => now.push > 0 && { set: { push: 0 }, ms: 260 } },
    nudge: { push: (now, { dx, dy }, _, v) => slide(now.push, (dx - dy) * 24, layout(v), 0) },
    press: { order: now => now.trip ? { set: { trip: 0 }, ms: 0 } : { set: { trip: 1 }, ms: 1300 } },
    say: s => s.trip
      ? `Somebody with the right to spend ordered ${G.word(ordered)} units at ${cr(price)} each. Now ${cr(spent)} has left cash and the tank holds ${G.word(after.units)} units, so there is something to report.`
      : papers[s.paper].say,
    sign: s => s.trip
      ? { state: 'holds', word: 'It happened', figure: cr(-spent), note: 'An order opened the gate.' }
      : { state: 'refused', word: 'Refused', note: 'Nothing moved.' },
    controls: s => [{ kind: 'press', name: 'order', label: s.trip ? 'Start again' : `Order ${G.word(ordered)} units for ${cr(spent)}` }],
    tries: papers.map(({ name }, paper) => ({ name, set: { paper, at: only(paper), push: 0, trip: 0 }, ms: 900 })),
    table: () => ({
      head: ['Sent toward cash', 'It says', 'Credits moved'],
      rows: [...papers.map(({ name, says }) => [name, says, cr(0)]), ['An order from somebody with the right to spend', `${G.word(ordered)} units at ${cr(price)}`, cr(spent)]],
    }),
  })
}
