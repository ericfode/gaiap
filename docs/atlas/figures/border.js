{
  const { G } = globalThis
  const { gaiap, cr, amount } = G

  const terms = { basis: 6000, price: 9000, freight: 800 }
  const sale = gaiap.deliver(terms)
  const paid = gaiap.settle(sale)
  const group = gaiap.consolidate(terms.basis, sale)
  const [cost, price, trip, spend, profit, stock] = [terms.basis, terms.price, terms.freight, terms.basis + terms.freight, sale.sellerEarnings, group.inventory].map(value => cr(value))

  const looks = [{ tone: 'goods' }, { tone: 'ink' }, { style: 'open' }]
  const water = (value, name = 'Water') => ({ look: 0, value, name })
  const cash = (value, name = 'Cash') => ({ look: 1, value, name })
  const promise = (value, name) => ({ look: 2, value, name })
  const spent = [water(terms.basis), cash(terms.freight, 'Freight')]
  const moving = [water(terms.basis, 'Water, on its way'), cash(terms.freight, 'Locked')]

  const books = {
    aurora: {
      name: 'Aurora', label: 'Aurora alone', edge: [0, 1, 0, 1], lit: [1, 1, 1],
      put: [spent, spent, spent], has: [moving, [promise(sale.sellerClaim, 'Borealis owes')], [cash(paid.sellerCashChange + terms.freight)]],
      note: ['Nothing is sold yet.', `Sold for ${price}, after putting in ${spend}.`, `The same ${profit} as at delivery.`],
      say: [
        `The water has left, and it still belongs to Aurora until Borealis accepts it. ${trip} is locked away for the carrier.`,
        `Borealis accepted the water and owes ${price}. The water had cost ${cost} and the trip ${trip}, so Aurora earned ${profit} before any cash came.`,
        `The ${price} arrives and settles what Borealis owed. It earns nothing more, because the ${profit} was already earned at delivery.`,
      ],
    },
    borealis: {
      name: 'Borealis', label: 'Borealis alone', edge: [1, 2, 0, 1], lit: [1, 1, 0],
      put: [[], [promise(sale.buyerDuty, 'Owed to Aurora')], [cash(-paid.buyerCashChange)]], has: [[], [water(sale.buyerInventory)], [water(sale.buyerInventory)]],
      note: ['Nothing has arrived yet.', 'It has the water and owes the price.', 'It swapped cash for water.'],
      say: [
        `Borealis has promised to pay ${price} when the water arrives. It has no water yet, and owes nothing yet.`,
        `Borealis has the water and owes ${price} for it. Buying something earns nothing.`,
        `Borealis paid ${price} and has water that cost it ${price}. Buying something earns nothing.`,
      ],
    },
    lantern: {
      name: 'Lantern', label: 'Lantern, both stations', edge: [0, 2, 0, 1], lit: [0, 0, 1],
      put: [spent, spent, spent], has: [moving, [water(group.inventory)], [water(group.inventory)]],
      note: ['Its own water, between its own stations.', `It still has the water, now at ${stock}.`, `It still has the water, now at ${stock}.`],
      say: [
        `Lantern owns both stations. Its water is on the way from one to the other, and ${trip} is locked away for the carrier.`,
        `The water arrived, and it is still Lantern’s. The ${trip} trip was needed to get it there, so the water now counts as ${stock}.`,
        `Aurora alone would report a profit of ${profit}. Lantern owns both stations, so the ${price} only changed pockets and nothing was earned.`,
      ],
    },
    kestrel: {
      name: 'Kestrel', label: 'Kestrel alone', edge: [0.55, 1.62, 1.14, 2], lit: [0, 0, 1],
      put: [[], [], []], has: [[], [cash(sale.carrierReceipt)], [cash(sale.carrierReceipt)]],
      note: ['The package is not its own.', 'Before its own fuel and wages.', 'Before its own fuel and wages.'],
      say: [
        'Kestrel carries one package that belongs to somebody else. It lists the package as held, and has earned nothing yet.',
        `Kestrel delivered and got its ${trip}. The water never appears among the things it owns.`,
        `Borealis paid Aurora, and that changes nothing for Kestrel. Its ${trip} came with the delivery.`,
      ],
    },
  }
  const total = parts => G.sum(parts, part => part.value)
  const earned = (who, at) => total(books[who].has[at]) - total(books[who].put[at])

  const parked = [[0.3, 0, 0], [1, 0, 1], [1, 1, 1]]
  const crossed = [[false, false, false], [true, false, true], [true, true, true]]
  const lengths = parts => looks.map((_, look) => total(parts.filter(part => part.look === look)))
  const view = (who, at) => ({ who, at, edge: books[who].edge, lit: books[who].lit, parked: parked[at], put: lengths(books[who].put[at]), has: lengths(books[who].has[at]) })

  const plan = w => {
    const tight = w < 760
    const half = (w - 22) / 2
    const aurora = tight ? 0.29 : Math.max(0.44, 178 / half)
    const lanes = tight ? { money: 112, goods: 152, floor: 216, docks: [41, 68, 41] } : { money: 84, goods: 124, floor: 196, docks: [41, 41, 41] }
    const x = u => 2 + u * half
    const y = u => u <= 1 ? G.mix(24, lanes.floor, u) : G.mix(lanes.floor, lanes.floor + 92, u - 1)
    return { ...lanes, tight, x, y, unit: px => (px - 2) / half, aurora, borealis: 2 - aurora, carrier: lanes.floor + 53, bars: lanes.floor + 138, px: w / (tight ? 9000 : 10400) }
  }
  const lines = ({ x, money, goods, carrier, aurora, borealis }) => [
    G.path([[x(aurora), goods], [x(borealis), goods]]),
    G.path([[x(borealis), money], [x(aurora), money]]),
    G.path([[x(aurora), goods], [x(aurora), carrier], [x(1), carrier]], { r: 26 }),
  ]

  const crossing = (path, [left, right, top, bottom]) => {
    const inside = t => {
      const { x, y } = path.at(t)
      return x > left && x < right && y > top && y < bottom
    }
    const step = G.range(48, 1).find(i => inside(i / 48) !== inside(0))
    if (step == null) return null
    let low = (step - 1) / 48, high = step / 48
    for (const _ of G.range(10)) {
      const t = (low + high) / 2
      if (inside(t) === inside(0)) low = t
      else high = t
    }
    return path.at(low)
  }

  const ride = (path, part, dock) => (33 + part * (path.long - 33 - dock)) / path.long

  const wagon = ({ x, y }) => [
    G.box(x - 21, y - 15, 42, 30, { r: 7, fill: 'ground' }),
    G.box(x - 18, y - 12, 36, 24, { r: 5, fill: 'goods', line: 'ink', size: 2.5 }),
    G.icon('water', x, y, 16, { tone: 'on-goods' }),
  ]

  const shipment = (s, at, set) => {
    const [goods, money, freight] = lines(set)
    const fade = i => 0.28 + 0.72 * s.lit[i]
    const long = { long: 36, high: 20 }
    const spots = [goods, money, freight].map((path, i) => ride(path, s.parked[i], set.docks[i]))
    const fee = freight.at(spots[2])
    const beside = fee.angle > 45
    const locked = at === 0
    return [
      G.group([
        G.track(money.points, { size: 11, style: at === 2 ? 'open' : 'planned' }),
        s.parked[1] > 0 && G.train(money, spots[1], { ...long, label: cr(terms.price) }),
      ], { fade: fade(1) }),
      G.group([G.track(goods.points, { tone: 'goods', size: 11 }), wagon(goods.at(spots[0]))], { fade: fade(0) }),
      G.group([
        G.track(freight.points, { size: 11, r: 26, style: locked ? 'planned' : 'open' }),
        G.train(freight, spots[2], { ...long, long: locked ? 24 : 36 }),
        locked && G.gate(freight.points[0][0], set.floor - 8, { upright: false, long: 32 }),
        G.text(...beside ? [fee.x + 22, fee.y + 5] : [fee.x, fee.y - 17], cr(terms.freight), { size: 14, weight: 700, at: beside ? 'start' : 'middle' }),
      ], { fade: fade(2) }),
    ]
  }

  const station = (who, spot, set, alone) => {
    const { name } = books[who]
    const above = set.tight && spot.tall
    const end = !above && who === 'aurora'
    const [x, y, down] = above ? [spot.x, set.money - 69, 24] : [spot.x + (end ? -26 : 26), spot.y, 19]
    const at = above ? 'middle' : end ? 'end' : 'start'
    return G.group([
      G.stop(spot.x, spot.y, { r: 13, tall: spot.tall, size: 5, tap: `around:${who}`, label: `Draw the border around ${name}` }),
      G.text(x, y, name, { size: 17, weight: 700, at, mid: true }),
      alone != null && G.text(x, y + down, `alone, it${above ? '\n' : ' '}earned ${cr(alone)}`, { size: above ? 14 : 15, tone: 'soft', at, mid: !above, lead: 1.2 }),
    ])
  }

  const border = ({ who, edge: [l, r, t, b] }, { x, y, floor }) => {
    const name = `${books[who].name}’s books`
    const [side, at] = l > 0 ? ['left', x(l)] : ['right', x(r)]
    return {
      under: [
        G.zone(x(l), y(t), x(r) - x(l), y(b) - y(t), { cut: 18, line: 'ink', size: 3 }),
        G.box(x(l) + 18, y(t) - 22, G.width(name, 14, 700) + 22, 23, { fill: 'ink' }),
        G.text(x(l) + 29, y(t) - 5.5, name, { size: 14, weight: 700, tone: 'ground' }),
      ],
      over: t < 0.01 && G.knob(at, floor - 32, { r: 16, grab: `edge:${side}`, label: 'Side of the border', now: r - l, low: 1, high: 2 }),
    }
  }

  const bar = (title, values, parts, top, { px, tight }) => [
    G.text(0, top - 8, parts.length ? `${title} ${cr(total(parts))}` : `${title} nothing`, { size: 16, weight: 700 }),
    G.strip(0, top, px, 38, values.map((value, look) => {
      const part = parts.find(part => part.look === look)
      return { ...looks[look], value, label: part && [`${part.name} ${amount(part.value)}`, amount(part.value)] }
    }), { size: tight ? 14 : 16 }).body,
  ]

  const compare = (s, at, set) => {
    const { who } = s
    const [from, to] = [s.put, s.has].map(values => G.sum(values) * set.px)
    const second = set.bars + 74
    const label = `Net income ${cr(earned(who, at))}`
    return [
      bar('Put in', s.put, books[who].put[at], set.bars, set),
      bar('Has now', s.has, books[who].has[at], second, set),
      from > 0 && to > from + 1 && (s.has[2] > 0 ? G.rule(from, second, from, second + 38, { tone: 'ink', size: 2, dash: '5 4' }) : G.rule(from, second, from, second + 38, { tone: 'ground', size: 3 })),
      earned(who, at) > 0 && (from > 110
        ? G.span(from, Math.max(to, from), second - 9, { label, size: 16, at: set.tight ? 'end' : 'middle' })
        : G.text(to + 12, second + 19, label, { size: 16, weight: 700, mid: true })),
    ]
  }

  G.figure('border', {
    claim: 'Which stations you count changes the profit',
    rule: ['101', '308', '317'],
    state: view('lantern', 2),
    enter: ({ at }) => [{ set: view('aurora', at), ms: 0 }, { set: view('aurora', at), ms: 900 }, { set: view('lantern', at), ms: 1100 }],
    draw(s, v) {
      const set = plan(v.w)
      const { at } = v.now
      const { x, y, money, goods } = set
      const { under, over } = border(s, set)
      const [l, r, t, b] = s.edge
      const cuts = lines(set).map((path, i) => crossed[at][i] && crossing(path, [x(l), x(r), y(t), y(b)])).filter(Boolean)
      const alone = name => s.who === 'lantern' && at ? earned(name, at) : null
      const pair = { y: (money + goods) / 2, tall: goods - money }
      return {
        h: set.bars + 114,
        body: [
          under, shipment(s, at, set), G.group(cuts.map(cut => G.dot(cut.x, cut.y, 8, { line: 'ink', size: 4 }))),
          station('aurora', { x: x(set.aurora), ...pair }, set, alone('aurora')),
          station('borealis', { x: x(set.borealis), ...pair }, set, alone('borealis')),
          station('kestrel', { x: x(1), y: set.carrier }, set),
          over, compare(s, at, set),
        ],
      }
    },
    grab: {
      edge: (now, p, side, v) => {
        const set = plan(v.w)
        const u = set.unit(p.x)
        return side === 'left'
          ? { ...view(u < set.aurora ? 'lantern' : 'borealis', now.at), edge: [G.clamp(u, 0, 1), 2, 0, 1] }
          : { ...view(u > set.borealis ? 'lantern' : 'aurora', now.at), edge: [0, G.clamp(u, 1, 2), 0, 1] }
      },
    },
    nudge: { edge: (now, { by }, side) => view((side === 'left') === by < 0 ? 'lantern' : side === 'left' ? 'borealis' : 'aurora', now.at) },
    drop: { edge: now => view(now.who, now.at) },
    tap: { around: (now, who) => ({ set: view(now.who === who ? 'lantern' : who, now.at), ms: 800 }) },
    pick: {
      who: (now, who) => ({ set: view(who, now.at), ms: 800 }),
      at: (now, at) => ({ set: view(now.who, at), ms: 1000 }),
    },
    say: now => books[now.who].say[now.at],
    sign: now => ({ state: 'holds', word: `${books[now.who].name} earned`, figure: cr(earned(now.who, now.at)), note: books[now.who].note[now.at] }),
    controls: [
      { kind: 'choice', key: 'who', label: 'Draw the border around', options: [['aurora', 'Aurora'], ['borealis', 'Borealis'], ['lantern', 'Both'], ['kestrel', 'Kestrel']] },
      { kind: 'steps', key: 'at', label: 'Steps', names: ['Departure', 'Delivery', 'Payment'] },
    ],
    table: now => ({
      head: ['Border around', 'Put in', 'Has now', 'Net income'],
      rows: Object.entries(books).map(([who, { label, put, has }]) => [label, cr(total(put[now.at])), cr(total(has[now.at])), cr(earned(who, now.at))]),
    }),
  })
}
