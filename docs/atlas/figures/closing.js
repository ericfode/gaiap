{
  const { G } = globalThis
  const { gaiap, cr, amount } = G
  const used = 4, bought = 10, landed = 10000, price = 1400, onTime = 5200, tardy = 900

  const report = fares => {
    const books = gaiap.run(gaiap.books(), [{ capital: { amount: 20000 } }, { buy: { units: bought, landed } }, { service: { units: used, collected: fares } }])
    const { restore } = gaiap.station({
      free: 10000, receipts: fares, required: used,
      offers: { delivered: G.range(bought).map(() => price), complete: true }, slots: { exactCount: { quantity: used } },
    })
    return { ...books, profit: gaiap.earnings(books), after: restore.margin, left: gaiap.cameIn(books), right: gaiap.stillHere(books) + gaiap.gone(books) }
  }
  const first = report(onTime), second = report(onTime + tardy)

  const evidence = [
    { name: ['Guest', 'receipts'], shows: r => cr(r.revenue), lost: 'the receipts' },
    { name: ['Tank', 'count'], shows: r => [`${used} used, ${r.units} left`, `${r.units} left`], lost: 'the tank count' },
    { name: ['Water', 'bill'], shows: () => [`${cr(landed / bought)} a unit`, `${cr(landed / bought)} each`, cr(landed / bought)], lost: 'the water bill' },
    { name: ['Sellers\u2019', 'prices'], shows: () => [`${cr(price)} a unit`, `${cr(price)} each`, cr(price)], lost: 'the sellers\u2019 prices' },
  ]
  const lines = [
    { name: 'The sums add up', value: r => `${amount(r.left)} = ${amount(r.right)}`, was: r => amount(r.left), needs: [], tone: 'ink', rests: 'the arithmetic' },
    { name: 'Takings', value: r => cr(r.revenue), needs: [0], tone: 'trade' },
    { name: 'Takings after restocking', value: r => cr(r.after, { sign: true }), needs: [0, 1, 3], tone: 'trade' },
    { name: 'Profit', value: r => cr(r.profit), needs: [0, 1, 2], tone: 'ink' },
    { name: 'Water left', value: r => cr(r.basis), needs: [1, 2], tone: 'goods' },
    { name: 'The author signed it', value: () => 'signed', needs: [], tone: 'ink', rests: 'the author\u2019s word' },
    { name: 'Somebody else checked it', value: () => 'checked', needs: [], tone: 'ink', rests: 'an outsider\u2019s word', outside: true },
  ]
  const figures = lines.filter(line => line.needs.length)
  const users = k => lines.flatMap(({ needs }, i) => needs.includes(k) ? [i] : [])
  const lost = s => evidence.filter((_, k) => !s.open[k])
  const running = s => figures.filter(({ needs }) => needs.every(k => s.open[k]))

  const top = 8
  const wide = w => {
    const left = 206, right = w - (w < 800 ? 114 : 140), col = (right - left) / 4
    const broad = Math.min(156, col - 10), one = broad > 130, high = one ? 50 : 62
    return {
      left, right, broad, one, high, size: 9, r: 11, end: 8, letters: 16,
      x: k => left + col * (k + 0.5), y: i => top + high + 40 + i * 46 + (i > 0 ? 8 : 0) + (i > 4 ? 8 : 0),
      name: y => [0, y, { mid: true }], value: (y, old) => [right + 20, old ? y - 8 : y, { mid: true }], was: y => [right + 20, y + 11, { mid: true }],
    }
  }
  const tall = w => {
    const broad = (w - 20) / 4
    return {
      small: true, left: 0, right: w - 9, broad, high: 62, size: 7, r: 9, end: 6.5, letters: 15,
      x: k => 1 + broad / 2 + k * (broad + 6), y: i => top + 108 + i * 50 + (i > 0 ? 8 : 0) + (i > 4 ? 8 : 0),
      name: y => [0, y - 17, {}], value: y => [w, y - 17, { at: 'end' }], was: (y, now) => [w - G.width(now, 16, 800) - 10, y - 17, { at: 'end' }],
    }
  }

  const column = (k, here, set) => {
    const { x, y, broad, high } = set, from = top + high + 6
    return G.box(x(k) - broad / 2, from, broad, y(6) + 18 - from, { r: 8, ...here ? { fill: 'zone' } : { fill: 'ground', line: 'rule', dash: '5 4' } })
  }
  const through = open => Math.max(0, open * 1.5 - 0.5)
  const row = (line, i, s, v, set) => {
    const { x, y, left, right, letters } = set
    const runs = line.outside ? v.now.checked : line.needs.every(k => s.open[k] === 1)
    const reach = runs ? right : line.outside ? left : Math.min(...line.needs.map(k => G.mix(x(k), right, through(s.open[k]))))
    const value = line.value(v.now.late ? second : first), old = v.now.late && line.value(first) !== value
    const [nx, ny, no] = set.name(y(i)), [vx, vy, vo] = set.value(y(i), old), [wx, wy, wo] = set.was(y(i), value)
    return [
      G.text(nx, ny, line.name, { size: letters, weight: 700, ...no }),
      !runs && G.rule(reach, y(i), right, y(i), { tone: 'rule', size: 5, dash: '0 11', cap: 'round' }),
      reach > left && G.track([[left, y(i)], [reach, y(i)]], { tone: line.tone, size: set.size, cap: 'butt' }),
      G.dot(right, y(i), set.end, { line: runs ? 'ink' : 'soft', size: 4, fill: 'ground' }),
      G.text(vx, vy, runs ? value : line.outside ? 'nobody yet' : 'unknown', { size: letters + 1, weight: runs ? 800 : 500, tone: runs ? 'ink' : 'soft', ...vo }),
      old && G.text(wx, wy, `was ${(line.was ?? line.value)(first)}`, { size: 14, tone: 'soft', ...wo }),
    ]
  }
  const ticket = (e, k, v, set) => {
    const { x, y, broad, high, r, one } = set
    const here = v.now.open[k], rows = users(k)
    const look = { r, fill: 'ground', line: 'ink', size: 4, dash: here ? null : '6 5' }
    const from = x(k) - broad / 2, mid = top + high / 2
    return G.group([
      G.box(from, 0, broad, y(6) + 14, { fill: 'transparent' }),
      here ? G.ticket(from, top, broad, high) : G.box(from, top, broad, high, { r: 4, fill: 'ground', line: 'ink', dash: '5 4' }),
      G.text(x(k), mid - (one ? 8 : 7), e.name.join(one ? ' ' : '\n'), { size: one ? 15 : 14, weight: 700, at: 'middle', mid: true, lead: 1.15 }),
      G.text(x(k), mid + (one ? 12 : 19), here ? e.shows(v.now.late ? second : first) : 'missing', { size: one ? 14 : 13, weight: here ? 500 : 800, at: 'middle', mid: true, room: broad - 8 }),
      set.small
        ? rows.map(i => G.box(x(k) - r, y(i) - r, r * 2, r * 2, look))
        : G.box(x(k) - r, y(rows[0]) - r, r * 2, y(rows.at(-1)) - y(rows[0]) + r * 2, look),
    ], { tap: `evidence:${k}`, label: `${e.name.join(' ')}, ${here ? `${[e.shows(v.now.late ? second : first)].flat()[0]}, in hand` : 'missing'}` })
  }

  const stories = [
    `Without the receipts, nobody can say that ${cr(onTime)} came from guests. Takings, profit and restocking stop, and the water in the tank still stands.`,
    'Nobody counted the tank, so the books hold a guess. The sums add up with the guess in them, and three of the four figures stop.',
    'The bill says what the water cost, so profit and the water left stop. Restocking keeps running, because it uses the new price.',
    'Nobody asked the sellers, so nobody can say what restocking leaves. Everything about yesterday still stands.',
  ]
  const tell = s => {
    const gone = lost(s)
    if (s.late) return `A fare of ${cr(tardy)} turned up after closing, and the sums had given no warning. The report is published again as restated, and the first one is kept.`
    if (!gone.length) return s.checked
      ? 'Every figure has its evidence, and somebody else has checked it. Those are two separate claims, and now the report can make both.'
      : 'Every figure has its evidence, so the report can close. Nobody outside has checked it yet, and that is a separate claim.'
    if (s.checked) return `Somebody else checked it, and ${G.list(gone.map(e => e.lost))} ${gone.length > 1 ? 'are' : 'is'} still missing. A review can confirm a gap, but it cannot fill one.`
    if (gone.length === evidence.length) return 'There is no evidence at all, yet the sums add up and the author has signed. Neither of those says that a figure is true.'
    if (gone.length === 1) return stories[s.open.indexOf(0)]
    const still = running(s).length, all = G.word(figures.length)
    return `The report lacks ${G.list(gone.map(e => e.lost))}, so ${still ? `${G.word(figures.length - still)} of the ${all}` : `all ${all}`} figures stop. The sums add up all the same.`
  }

  G.figure('closing', {
    claim: 'Sums that add up do not prove the books',
    rule: ['801', '804'],
    state: { open: [1, 0, 1, 1], checked: false, late: 0 },
    draw(s, v) {
      const set = v.w < 700 ? tall(v.w) : wide(v.w)
      return {
        h: set.y(6) + 26,
        body: [
          !set.small && [G.text(0, 32, 'Evidence', { size: 16, weight: 700 }), G.text(0, 52, 'Tap a ticket to lose or find it', { size: 14, tone: 'soft' }), evidence.map((_, k) => column(k, v.now.open[k], set))],
          lines.map((line, i) => row(line, i, s, v, set)),
          evidence.map((e, k) => ticket(e, k, v, set)),
        ],
      }
    },
    tap: { evidence: (now, k) => ({ set: { open: now.open.map((x, i) => i === Number(k) ? 1 - x : x), late: 0 }, ms: 700 }) },
    say: tell,
    sign: s => {
      const figure = `${running(s).length} of ${figures.length}`
      if (s.late) return { state: 'holds', word: 'Restated', figure, note: 'The first version stays on file.' }
      return lost(s).length ? { state: 'unknown', word: 'Provisional', figure, note: 'Figures with all their evidence.' }
        : { state: 'holds', word: 'Closed', figure, note: 'Final until new evidence comes.' }
    },
    controls: [{ kind: 'switch', key: 'checked', label: 'An outsider checked the report' }],
    tries: [
      ['Tank not counted', [1, 0, 1, 1]], ['Water bill lost', [1, 1, 0, 1]], ['Nothing in hand', [0, 0, 0, 0]], ['All in hand', [1, 1, 1, 1]], ['A late fare turns up', [1, 1, 1, 1], 1],
    ].map(([name, open, late = 0]) => ({ name, set: { open, late }, ms: 700 })),
    table: s => ({
      head: ['In the report', 'Value', 'It rests on', 'Missing'],
      rows: lines.map(({ name, value, needs, rests, outside }) => {
        const absent = outside && !s.checked ? ['the check'] : needs.filter(k => !s.open[k]).map(k => evidence[k].lost)
        return [
          name,
          absent.length ? outside ? 'nobody yet' : 'unknown' : value(s.late ? second : first),
          rests ?? G.list(needs.map(k => evidence[k].lost)),
          absent.length ? G.list(absent) : 'nothing',
        ]
      }),
    }),
  })
}
