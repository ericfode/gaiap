{
  const { G } = globalThis
  const { gaiap, cr, amount, count } = G

  const events = [
    { name: 'Owners pay in', event: { capital: { amount: 20000 } }, say: 'Owners put in 200 cr. It leaves their stop and arrives at cash. That is funding, and none of it was earned.' },
    { name: 'Buy ten water', event: { buy: { units: 10, landed: 10000 } }, say: 'Ten units cost 100 cr. The credits ride from cash to water, and the units ride in from the seller. Nothing was gained or lost.' },
    { name: 'Serve four guests', event: { service: { units: 4, collected: 5200 } }, say: 'Four guests pay 52 cr. Four units that cost 40 cr are used up. The 12 cr between those two trains is the profit.' },
    { name: 'A surprise', event: { unidentifiedIn: { amount: 900 } }, say: 'Another 9 cr turns up and nobody knows why. It counts as cash, but it waits on a siding and stays out of profit.' },
    { name: 'Explained', event: { identifyRevenue: { amount: 900 } }, say: 'It was a late fare. The siding empties and the 9 cr joins the sales. Cash does not move a second time.' },
  ]
  const names = ['Empty', ...events.map(e => e.name)]
  const books = G.range(events.length + 1).map(n => gaiap.run(gaiap.books(), events.slice(0, n).map(e => e.event)))
  const moves = events.map((e, i) => gaiap.moves(books[i], e.event))
  const line = {
    'owners-cash': 'owners-cash', 'customers-cash': 'customers-cash', 'cash-stores': 'cash-water', 'stores-used': 'water-used',
    'unknownIn-cash': 'unknown-cash', 'customers-unknownIn': 'customers-unknown', 'sellers-stores': 'sellers-water',
  }
  const goods = { 'stores-used': 'units-used' }

  const whole = b => Object.fromEntries(Object.entries(b).map(([k, x]) => [k, k === 'units' ? Math.round(x) : G.snap(x, 100)]))

  const wide = w => {
    const [a, b, c, d] = [0.1, 0.36, 0.62, 0.88].map(x => Math.round(x * w))
    return {
      high: 356, size: 12, label: w < 760 ? 15 : 17, zone: [b - 84, 76, c - b + 190, 194],
      at: { owners: [a, 60], customers: [a, 170], unknown: [a, 280], cash: [b, 170], water: [c, 170], used: [d, 170], sellers: [Math.min(b + (c - b) * 0.36, c - 170), 326] },
      lower: 40,
      via: {
        'owners-cash': [[b - 130, 60], [b - 20, 170]], 'unknown-cash': [[b - 130, 280], [b - 20, 170]],
        'sellers-water': [[c - 146, 326], [c - 30, 210]],
      },
      side: { owners: 'n', customers: 'n', unknown: 's', cash: 'n', water: 'n', used: 'n', sellers: 'w' },
    }
  }
  const tall = w => {
    const m = Math.round(w * 0.44)
    return {
      high: 494, size: 9, label: 15, zone: [6, 138, w - 12, 224],
      at: { owners: [Math.round(w * 0.13), 54], customers: [m, 54], unknown: [Math.round(w * 0.84), 54], cash: [m, 196], water: [m, 308], used: [m, 440], sellers: [Math.round(w * 0.9), 404] },
      lower: 36, upright: true,
      via: {
        'owners-cash': [[Math.round(w * 0.13), 84], [m, 84 + m - Math.round(w * 0.13)]], 'unknown-cash': [[Math.round(w * 0.84), 78], [m, 78 + Math.round(w * 0.84) - m]],
        'sellers-water': [[Math.round(w * 0.9), 380], [m + 36 + 40, 308]],
      },
      side: { owners: 'n', customers: 'n', unknown: 'n', cash: 'w', water: 'w', used: 'w', sellers: 's' },
    }
  }

  const plan = (s, v) => {
    const at = Math.round(s.at)
    const set = v.w < 620 ? tall(v.w) : wide(v.w)
    const settled = G.clamp(s.ride * 1.6 - 0.6, 0, 1)
    const b = settled < 1 ? whole(G.mix(books[Math.max(0, at - 1)], books[at], settled)) : books[at]
    const spot = Object.fromEntries(Object.entries(set.at).map(([k, [x, y]]) => [k, { x, y }]))
    const pair = k => set.upright ? { x: spot[k].x + set.lower, y: spot[k].y } : { x: spot[k].x, y: spot[k].y + set.lower }
    const dim = (...ends) => s.look && !ends.includes(s.look) ? 0.16 : 1
    const used = at > 3 || at === 3 && settled === 1 ? 4 : at === 3 ? 10 - b.units : 0
    const long = set.upright ? { wide: set.lower } : { tall: set.lower }
    const mid = k => ({ x: (spot[k].x + pair(k).x) / 2, y: (spot[k].y + pair(k).y) / 2 })
    const net = G.net({
      size: set.size, label: set.label,
      stops: {
        owners: { ...spot.owners, name: 'Owners', side: set.side.owners, tap: 'look:owners' },
        customers: { ...spot.customers, name: 'Guests', side: set.side.customers, tap: 'look:customers' },
        unknown: { ...spot.unknown, name: 'No idea', side: set.side.unknown, tone: b.pendingIn > 0 ? 'ink' : 'soft', quiet: !b.pendingIn, value: b.pendingIn > 0 ? cr(b.pendingIn) : null, tap: 'look:unknown' },
        cash: { ...spot.cash, name: 'Cash', value: cr(b.cash), side: set.side.cash, r: 13, size: 5, tap: 'look:cash', halo: 'zone' },
        water: { ...mid('water'), ...long, name: 'Water', value: cr(b.basis), also: count(b.units, 'unit'), side: set.side.water, r: 13, size: 5, tap: 'look:water', halo: 'zone' },
        used: { ...mid('used'), ...long, name: 'Used', value: cr(b.used), also: count(used, 'unit'), side: set.side.used, r: 13, size: 5, tap: 'look:used' },
        sellers: { ...spot.sellers, name: 'Sellers', side: set.side.sellers, tap: 'look:sellers' },
        unitsWater: { ...pair('water'), bare: true }, unitsUsed: { ...pair('used'), bare: true }, cashIn: { ...spot.cash, bare: true },
        waterIn: { ...spot.water, bare: true }, usedIn: { ...spot.used, bare: true },
      },
      tracks: [
        { k: 'owners-cash', from: 'owners', via: set.via['owners-cash'], to: 'cashIn', tone: 'fund', fade: dim('owners', 'cash') },
        { k: 'unknown-cash', from: 'unknown', via: set.via['unknown-cash'], to: 'cashIn', tone: 'ink', style: 'hidden', fade: dim('unknown', 'cash') },
        { k: 'customers-unknown', from: 'customers', to: 'unknown', tone: 'ink', style: 'loose', fade: s.look ? dim('customers', 'unknown') : at === 5 ? 1 : 0 },
        { k: 'customers-cash', from: 'customers', to: 'cashIn', tone: 'trade', fade: dim('customers', 'cash') },
        { k: 'cash-water', from: 'cashIn', to: 'waterIn', tone: 'trade', fade: dim('cash', 'water') },
        { k: 'water-used', from: 'waterIn', to: 'usedIn', tone: 'trade', fade: dim('water', 'used') },
        { k: 'sellers-water', from: 'sellers', via: set.via['sellers-water'], to: 'unitsWater', tone: 'goods', fade: dim('sellers', 'water') },
        { k: 'units-used', from: 'unitsWater', to: 'unitsUsed', tone: 'goods', fade: dim('water', 'used') },
      ],
      trains: !at || s.look ? [] : [
        ...moves[at - 1].credits.map(m => ({ on: line[`${m.from}-${m.to}`], t: s.ride, label: cr(m.amount), long: 34, high: 18 })),
        ...moves[at - 1].goods.map(m => ({ on: goods[`${m.from}-${m.to}`] ?? line[`${m.from}-${m.to}`], t: s.ride, label: count(m.amount, 'unit'), long: 34, high: 18 })),
      ],
    })
    return { set, net, b, spot }
  }

  const bars = (b, v, top, tight) => {
    const px = v.w / 26100, high = tight ? 34 : 38, second = top + high + 34
    const size = tight ? 14 : 16
    const part = (name, value, look) => ({ value, label: [`${name} ${amount(value)}`, amount(value)], ...look })
    return [
      G.text(0, top - 8, `Came in, ${cr(gaiap.cameIn(b))}`, { size: 16, weight: 700 }),
      G.strip(0, top, px, high, [
        part('Owners', b.contributions, { tone: 'fund' }), part('Guests', b.revenue, { tone: 'trade' }), part('No idea', b.pendingIn, { style: 'open' }),
      ], { size }).body,
      G.text(0, second - 8, `Still here ${amount(gaiap.stillHere(b))}, and gone ${amount(gaiap.gone(b))}`, { size: 16, weight: 700 }),
      G.strip(0, second, px, high, [
        part('Cash', b.cash, {}), part('Water', b.basis, { tone: 'goods' }), part('Used', b.used, { tone: 'soft' }),
      ], { size }).body,
    ]
  }

  const stops = {
    owners: ['The owners', (b, n) => n >= 1 && ['out 200']],
    customers: ['Guests', (b, n) => [n >= 3 && 'out 52', n >= 5 && 'out 9']],
    unknown: ['The siding', (b, n) => [n >= 4 && 'out 9', n >= 5 && 'in 9 from guests']],
    cash: ['Cash', (b, n) => [n >= 1 && 'in 200 from owners', n >= 2 && 'out 100 for water', n >= 3 && 'in 52 from guests', n >= 4 && 'in 9 from the siding']],
    water: ['Water', (b, n) => [n >= 2 && 'in 100 for ten units', n >= 3 && 'out 40 for four']],
    used: ['Used', (b, n) => [n >= 3 && 'in 40 for four units']],
    sellers: ['Sellers', (b, n) => [n >= 2 && 'ten units out']],
  }
  const left = { cash: b => `, which leaves ${cr(b.cash)}`, water: b => `, which leaves ${cr(b.basis)} in ${count(b.units, 'unit')}`, used: b => `, so ${cr(b.used)} is gone` }

  G.figure('map', {
    claim: 'Every credit leaves one stop and arrives at another',
    rule: ['103', '103.2'],
    state: { at: 3, ride: 1, look: '', nowhere: 0 },
    draw(s, v) {
      const { set, net, b, spot } = plan(s, v)
      const tight = v.w < 620
      const [x, y, w, high] = set.zone
      const drop = tight ? [[v.w - 18, 170], [v.w - 18, 196], [spot.cash.x + 15, 196]] : [[spot.cash.x + 92, 104], [spot.cash.x + 92, 126], [spot.cash.x + 50, 168], [spot.cash.x + 16, 168]]
      return {
        h: set.high + (tight ? 142 : 150),
        body: [
          G.zone(x, y, w, high, {}),
          G.text(tight ? x + w - 14 : x + w - 16, y + high - 12, 'Ours', { size: 15, weight: 700, tone: 'soft', at: 'end' }),
          net.body,
          s.nowhere > 0 && G.group([
            G.track(drop, { tone: 'short', size: set.size - 3, style: 'loose', cap: 'round' }),
            G.icon('cross', drop[0][0], drop[0][1] - 14, 20, { tone: 'short' }),
          ], { fade: s.nowhere, k: 'nowhere' }),
          bars(b, v, set.high + 26, tight),
        ],
      }
    },
    tap: { look: (now, k) => ({ look: now.look === k ? '' : k, nowhere: 0 }) },
    press: { nowhere: now => ({ look: '', nowhere: now.nowhere ? 0 : 1 }) },
    pick: {
      at: (now, to) => to > now.at
        ? G.range(to - now.at, now.at + 1).flatMap(at => [{ set: { at, ride: 0, look: '', nowhere: 0 }, ms: 0 }, { set: { ride: 1 }, ms: 1100 }])
        : { at: to, ride: 1, look: '', nowhere: 0 },
    },
    say(s) {
      if (s.nowhere) return 'Fifty credits with no stop behind them. The books refuse this entry, because an arrival without a departure is a mistake or a lie.'
      if (!s.look) return s.at ? events[s.at - 1].say : 'Nothing has happened yet. Every stop reads zero. Press the arrow to send the first train.'
      const [name, list] = stops[s.look]
      const seen = [list(books[s.at], s.at)].flat().filter(Boolean)
      return seen.length ? `${name}: ${G.list(seen)}${left[s.look]?.(books[s.at]) ?? ''}.` : `${name}: no train has stopped here yet.`
    },
    sign: s => s.nowhere
      ? { state: 'refused', word: 'Refused', note: 'Nothing arrives without leaving somewhere.' }
      : { state: 'holds', word: 'It balances', figure: `${amount(gaiap.cameIn(books[s.at]))} = ${amount(gaiap.stillHere(books[s.at]) + gaiap.gone(books[s.at]))}`, note: 'Came in equals still here plus gone.' },
    controls: s => [
      { kind: 'steps', key: 'at', label: 'Events', names },
      { kind: 'press', name: 'nowhere', label: s.nowhere ? 'Take it back' : 'Add 50 cr from nowhere' },
    ],
    table: s => ({
      head: ['', 'Came in', 'Still here', 'Gone', 'Net income'],
      rows: names.slice(0, s.at + 1).map((name, i) => [name, cr(gaiap.cameIn(books[i])), cr(gaiap.stillHere(books[i])), cr(gaiap.gone(books[i])), cr(gaiap.earnings(books[i]))]),
    }),
  })
}
