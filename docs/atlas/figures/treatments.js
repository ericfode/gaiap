{
  const { G } = globalThis
  const { gaiap, h, cr, amount } = G

  const stocked = gaiap.run(gaiap.books(), [{ capital: { amount: 20000 } }, { buy: { units: 10, landed: 10000 } }])
  const [price, cost, fee] = gaiap.moves(stocked, { sale: { units: 4, gross: 6000, fee: 200 } }).credits.map(m => m.amount)
  const asked = 10000, filled = gaiap.release(asked, 10, 6)
  const [paid, hauling] = [9000, 1000]
  const [ore, work] = [3000, 1000]
  const [held, brings] = [10000, 7000]
  const hull = 40000, worn = gaiap.release(hull, 200, 50)
  const carried = gaiap.deliver({ basis: 6000, price: 9000, freight: 800 }).carrierReceipt
  const [borrowed, repaid] = [5000, 3000]
  const [gift, tax, scouting] = [2000, 300, 600]

  const column = { Buyer: 0, Sender: 0, Lender: 0, Member: 0, Cash: 1, Locked: 2, Job: 2, Stock: 3, Ship: 3, Receiver: 4, Gone: 5 }
  const leg = (from, to, amount, word, look) => ({ from, to, amount, word, lane: 0, tone: 'trade', ...look })
  const events = [
    {
      name: 'A sale', row: 'External sale or service', verdict: 'Earned', note: 'What came in, less what is gone.',
      legs: [leg('Buyer', 'Cash', price, 'Price'), leg('Stock', 'Gone', cost, ['What it cost', 'Its cost']), leg('Cash', 'Gone', fee, 'Agent’s fee', { lane: 1 })],
      say: `The buyer pays ${cr(price)}, and the stock that leaves had cost ${cr(cost)}. The agent’s ${cr(fee)} is shown on its own line, so the price stays visible.`,
    },
    {
      name: 'An order', row: 'Listing, partial fill or cancellation', verdict: 'Nothing earned', note: 'A fee already charged would stay charged.',
      legs: [leg('Cash', 'Locked', asked, ['Ten ordered', 'Ordered'], { tone: 'ink' }), leg('Locked', 'Stock', filled, ['Six arrive', 'Arrive']), leg('Locked', 'Cash', asked - filled, ['Four canceled', 'Canceled'], { lane: 1, tone: 'ink' })],
      say: `Asking for ten locks ${cr(asked)}. Only the six that arrive turn ${cr(filled)} into stock, and canceling the rest frees ${cr(asked - filled)}.`,
    },
    {
      name: 'A purchase', row: 'Purchase, mining or fabrication', verdict: 'Nothing earned', note: 'It becomes a cost when it is used or sold.',
      legs: [leg('Cash', 'Stock', paid, 'Price'), leg('Cash', 'Stock', hauling, 'Hauling', { lane: 1 })],
      say: `The price of ${cr(paid)} and ${cr(hauling)} of hauling both go into the stock, which stands at ${cr(paid + hauling)}. Ore we mine is treated the same way, with its fuel and labor.`,
    },
    {
      name: 'A job underway', row: 'Work in progress', verdict: 'Nothing earned', note: 'A forecast moves nothing.',
      legs: [leg('Stock', 'Job', ore, 'Three ore', { lane: 1 }), leg('Cash', 'Job', work, ['Power and labor', 'Work']), leg('Job', 'Stock', ore + work, ['One plate, later', 'Later'], { planned: true })],
      say: `${cr(ore)} of ore and ${cr(work)} of power and labor wait in the job. The plate they will make is only planned, so its line is hollow and nothing has arrived.`,
    },
    {
      name: 'A price drop', row: 'Sale stock, operating reserves', verdict: 'A loss', note: 'A rise above its cost would earn nothing until we sell.',
      legs: [leg('Stock', 'Gone', held - brings, 'Value lost')],
      say: `Stock that cost ${cr(held)} will now bring in only ${cr(brings)}, so ${cr(held - brings)} is gone today. Supplies we mean to use ourselves keep their cost.`,
    },
    {
      name: 'A lost ship', row: 'Ships, stations and facilities', verdict: 'A loss', note: 'An insurance payout counts once it is agreed.',
      legs: [leg('Cash', 'Ship', hull, 'Bought', { tone: 'build' }), leg('Ship', 'Gone', worn, '50 trips', { before: true }), leg('Ship', 'Gone', hull - worn, 'Lost', { lane: 1 })],
      say: `The ship cost ${cr(hull)}, and 50 trips had used up ${cr(worn)} of that. On the day it is lost, the other ${cr(hull - worn)} is gone.`,
    },
    {
      name: 'A parcel', row: 'Freight and insurance', verdict: 'Earned', note: 'This is before what the trip cost us.',
      legs: [leg('Sender', 'Receiver', 0, 'Never ours', { lane: 1, tone: 'goods', load: 'Parcel' }), leg('Sender', 'Cash', carried, 'Fee')],
      say: `We carry the parcel and never own it, so its value stays out of our books. The ${cr(carried)} fee is ours once the parcel is delivered.`,
    },
    {
      name: 'A loan', row: 'Loans, deposits and guarantees', verdict: 'Nothing earned', note: `We still owe ${cr(borrowed - repaid)}. Interest on it is a cost.`,
      legs: [leg('Lender', 'Cash', borrowed, ['Borrowed', 'Loan'], { tone: 'fund' }), leg('Cash', 'Lender', repaid, ['Paid back', 'Back'], { lane: 1, tone: 'fund' })],
      say: `We borrow ${cr(borrowed)} and pay back ${cr(repaid)}. A loan is cash and a debt at the same time, so neither trip earns or costs anything.`,
    },
    {
      name: 'A gift and a tax', row: 'Tax, gifts and treasury', verdict: 'A cost', note: 'Tax paid in advance stays ours until it applies.',
      legs: [leg('Member', 'Cash', gift, 'Gift', { tone: 'fund' }), leg('Cash', 'Gone', tax, 'Tax')],
      say: `A member’s ${cr(gift)} is funding, and we earned none of it. The ${cr(tax)} of tax is a cost on the day we come to owe it, even if we pay it later.`,
    },
    {
      name: 'A discovery', row: 'Access, alliances and discoveries', verdict: 'A cost', note: 'Only a right we paid for and control stays ours.',
      legs: [leg('Cash', 'Gone', scouting, ['Scouting trip', 'Scouting'])],
      say: `The scouting trip cost ${cr(scouting)}, and that is gone. Nobody controls what it found, so the find is told in words beside the books.`,
    },
  ]
  const total = legs => G.sum(legs.filter(l => !l.before), l => l.amount)
  const earned = ({ legs }) => total(legs.filter(l => l.to === 'Cash' && l.tone === 'trade')) - total(legs.filter(l => l.to === 'Gone'))

  const phone = { slim: true, from: 16, to: 16, parts: [0, 0.289, 0.503, 0.717, 0.906, 1], left: 0.138, right: 0.786, top: 34, shut: 42, open: 152, line: 29, first: 66, gap: 47, r: 8, size: 9, plate: 14, high: 22, pad: 8, nose: 6, word: 13, stop: 14 }
  const desk = { from: 222, to: 30, parts: [0, 0.21, 0.385, 0.56, 0.84, 1], left: 0.105, right: 0.645, top: 36, shut: 33, open: 138, line: 16.5, first: 46, gap: 50, r: 10, size: 11, plate: 16, high: 26, pad: 16, nose: 7, word: 15, stop: 16, long: true }
  const tablet = { ...desk, from: 170, parts: [0, 0.26, 0.42, 0.58, 0.86, 1], left: 0.125, right: 0.66, pad: 12, word: 14, long: false }
  const plan = w => {
    const size = w < 620 ? phone : w < 900 ? tablet : desk
    const x = part => Math.round(size.from + part * (w - size.from - size.to))
    return { ...size, w, at: size.parts.map(x), left: x(size.left), right: x(size.right) }
  }
  const layout = (s, p) => {
    let y = p.top
    return events.map((event, i) => {
      const open = i === s.kind ? s.open : i === s.was ? 1 - s.open : 0
      const high = p.shut + (p.open - p.shut) * open, two = event.legs.some(l => l.lane), start = y
      const lane = n => start + G.mix(p.line + (two ? n * 7 - 3.5 : 0), p.first + (two ? n : 0.5) * p.gap, open)
      y += high
      return { event, i, y: start, open, high, lane, stops: stops(event, lane), chosen: i === s.kind, ready: open === 1 }
    })
  }
  const stops = ({ legs }, lane) => Object.keys(column).map(name => {
    const lanes = legs.filter(l => l.from === name || l.to === name).map(l => lane(l.lane))
    return lanes.length && { name, top: Math.min(...lanes), low: Math.max(...lanes) }
  }).filter(Boolean)

  const connector = (k, row, p) => {
    const stop = row.stops.find(({ name }) => column[name] === k)
    const skip = stop ? (stop.top - row.y) * row.open : 0
    return G.rule(p.at[k], row.y + skip, p.at[k], row.y + row.high, { tone: 'rule', size: 4 })
  }
  const band = ({ event, y, open }, p) => p.slim && G.box(G.mix(8, 3, open), y + 3, G.mix(G.width(event.name, 16, 600) + 9, p.w - 6, open), G.mix(19, 30, open), { fill: 'ground' })
  const label = (x, y, text, p, margin = 9) => {
    const half = G.width(text, p.stop, 700) / 2 + margin
    return G.text(G.clamp(x, half, p.w - half), y, text, { size: p.stop, weight: 700, at: 'middle' })
  }
  const plate = (x, y, text, { tone, planned, back }, p) => {
    const half = (G.width(text, p.plate, 800) + p.pad) / 2, m = p.high / 2, way = back ? -1 : 1
    const d = `M${x - way * half} ${y - m}V${y + m}H${x + way * half}L${x + way * (half + p.nose)} ${y}L${x + way * half} ${y - m}Z`
    return [
      G.shape(d, { fill: 'ground', line: 'ground', size: 6 }),
      G.shape(d, { fill: planned ? 'ground' : tone, line: tone, size: 2.5 }),
      G.text(x, y, text, { size: p.plate, weight: 800, at: 'middle', mid: true, tone: planned ? 'ink' : tone === 'goods' ? 'on-goods' : 'ground' }),
    ]
  }

  const track = (l, y, done, p) => {
    const from = p.at[column[l.from]], to = p.at[column[l.to]]
    const line = (end, size) => G.track([[from, y], [end, y]], { tone: l.tone, size, cap: 'butt', style: l.planned ? 'planned' : 'open' })
    return [line(to, 4), done > 0 && line(l.planned ? to : from + (to - from) * done, p.size)]
  }
  const smooth = t => t * t * (3 - 2 * t)
  const rest = (from, to, p) => {
    if (to === 5) return (p.right + p.at[5] - p.r / 2) / 2
    if (to === 0) return (p.at[0] + p.r + p.left) / 2
    if (to === 1 && from === 0) return (p.left + p.at[1] - p.r) / 2
    return (p.at[from] + p.at[to]) / 2
  }
  const cargo = (l, y, done, p) => {
    if (!done) return null
    const from = column[l.from], to = column[l.to], end = rest(from, to, p), x = l.planned ? end : p.at[from] + (end - p.at[from]) * done
    return G.group([
      plate(x, y, l.load ?? (p.long ? cr(l.amount) : amount(l.amount)), { ...l, back: to < from }, p),
      G.text(x, y + p.high / 2 + p.word + 2, [l.word].flat().at(p.long ? 0 : -1), { size: p.word, weight: 600, at: 'middle' }),
    ], { fade: Math.min(1, done * 4) })
  }
  const corridor = (row, p) => row.event.legs.filter(l => l.load).map(l => {
    const y = row.lane(l.lane), over = G.mix(4, p.high / 2 + 6, row.open), under = G.mix(7, p.high / 2 + p.word + 10, row.open)
    return G.box(p.left - 1, y - over, p.right - p.left + 2, over + under, { fill: 'ground' })
  })

  const title = ({ event, y, open, chosen, ready }, p) => [
    G.text(12, y + G.mix(p.slim ? 17 : p.line + 5.5, p.slim ? 25 : 28, open), event.name, { size: 16, weight: chosen ? 800 : 600 }),
    ready && (p.slim
      ? G.text(p.w - 12, y + 25, event.row, { size: 13, tone: 'soft', at: 'end' })
      : G.text(12, y + 48, event.row, { size: 14, tone: 'soft', wrap: p.at[0] - 52 })),
  ]
  const line = (row, s, p) => {
    const { event, i, y, open, high, lane, chosen, ready } = row
    const done = n => ready ? smooth(G.clamp(s.ride - n, 0, 1)) : 0
    return G.group([
      G.box(0, y, p.w, high, { fill: 'transparent', k: chosen ? null : 'shade' }),
      title(row, p),
      event.legs.map((l, n) => track(l, lane(l.lane), done(n), p)),
      row.stops.map(({ name, top, low }) => [
        G.stop(p.at[column[name]], (top + low) / 2, { r: G.mix(4.5, p.r, open), tall: low - top, size: G.mix(2.5, 4.5, open) }),
        ready && label(p.at[column[name]], top - p.r - 7, name, p),
      ]),
      event.legs.map((l, n) => cargo(l, lane(l.lane), done(n), p)),
      chosen && G.box(1.5, y + 1.5, p.w - 3, high - 3, { r: 6, fill: 'transparent', line: 'ink', size: 3, fade: open }),
    ], { tap: `kind:${i}`, label: event.name })
  }

  const hover = G.raw('<style>@media (hover: hover) { [data-k="events"] > g:hover > [data-k="shade"] { fill: var(--rule); fill-opacity: 0.4 } }</style>')
  const draw = (s, v) => {
    const p = plan(v.w), rows = layout(s, p), end = rows.at(-1).y + rows.at(-1).high
    const area = { size: p.stop, weight: 700, tone: 'soft' }
    return {
      h: end + 8,
      body: [
        G.zone(p.left, 4, p.right - p.left, end + 2, { cut: 22 }),
        [1, 5].map(k => rows.map(row => connector(k, row, p))),
        rows.map(row => [corridor(row, p), band(row, p)]),
        p.slim ? G.text(0, 26, 'Others', area) : G.text(p.at[0], 26, 'Others', { ...area, at: 'middle' }),
        G.text(p.right - 22, 26, 'Ours', { ...area, at: 'end' }),
        label(p.at[1], 26, 'Cash', p, 0), label(p.at[5], 26, 'Gone', p, 0),
        hover, h`<g data-k="events">${rows.map(row => line(row, s, p))}</g>`,
      ],
    }
  }

  const run = (now, kind) => {
    const legs = events[kind].legs.length, same = kind === now.kind
    return [
      { set: { was: now.kind, kind, open: same ? 1 : 0, ride: 0 }, ms: 0 },
      { set: { open: 1 }, ms: same ? 0 : 380 },
      { set: { ride: legs }, ms: 850 * legs, ease: t => t },
    ]
  }

  G.figure('treatments', {
    claim: 'Ten kinds of event, ten short journeys',
    rule: ['300'],
    state: { kind: 5, was: 5, open: 1, ride: 3 },
    draw,
    tap: { kind: (now, i) => run(now, Number(i)) },
    press: { again: now => run(now, now.kind), next: now => run(now, (now.kind + 1) % events.length) },
    enter: now => run(now, now.kind),
    controls: [{ kind: 'press', name: 'again', label: 'Run it again' }, { kind: 'press', name: 'next', label: 'Next event' }],
    say: s => events[s.kind].say,
    sign: s => {
      const event = events[s.kind], change = earned(event)
      return { state: change > 0 ? 'grown' : change < 0 ? 'draws' : 'holds', word: event.verdict, figure: cr(change, { sign: true }), note: event.note }
    },
    table: () => ({
      head: ['Event', 'What moves, cr', 'Profit, cr'],
      rows: events.map(event => [event.name, event.legs.map(l => `${l.from} to ${l.to}${l.amount ? ` ${amount(l.amount)}` : ''}${l.planned ? ' if it is finished' : ''}`).join(', '), amount(earned(event), { sign: true })]),
    }),
  })
}
