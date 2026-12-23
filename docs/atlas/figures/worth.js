{
  const { G } = globalThis
  const { cr, amount } = G

  const usual = 750, careful = 0.8
  const goods = [
    { name: 'Ore at Foundry', brief: 'Ore', one: 'ore', most: 400, paid: 200, books: [['Fuel', 100]], gets: [['Fuel', 100]], full: [['Bought from others', 200]], how: 'Digging takes 1.00 in fuel and 0.20 hours. With those hours it is 2.50, so buying at 2.00 is the cheaper way.' },
    { name: 'Plate at Foundry', brief: 'Plate', one: 'plate', most: 1000, paid: 700, books: [['Ore', 200], ['Fee', 100]], gets: [['Ore', 200], ['Fee', 100]], full: [['Ore, bought', 400], ['Fee', 100]], how: 'Two ore and the fee of the smelter.' },
    { name: 'Plate at Aurora', brief: 'Plate at Aurora', one: 'plate', most: 1600, bid: 1200, books: [['Ore', 200], ['Fee', 100], ['Fuel', 200]], gets: [['Ore', 200], ['Fee', 100], ['Fuel', 200]], full: [['Ore, bought', 400], ['Fee', 100], ['Fuel', 200], ['Ship hours', 0.4 * usual]], how: 'The hauler needs 0.40 hours for a plate, and its usual hour is worth 7.50.' },
  ]
  const total = pieces => G.sum(pieces, ([, value]) => value)
  const facts = s => {
    const good = goods[Math.round(s.good)], offer = G.snap(s.offer, 10), brings = good.bid ? offer : Math.round(offer * careful)
    const gets = total(good.gets), full = total(good.full)
    return { good, offer, brings, gets, full, books: total(good.books), zone: brings <= gets ? 0 : brings <= full ? 1 : 2 }
  }

  const plan = v => {
    const tight = v.narrow, size = tight ? 14 : 16, high = tight ? 34 : 44, step = high + size + (tight ? 32 : 36)
    return { w: v.w, tight, size, high, big: tight ? 18 : 24, top: size + 16, row: i => size + 16 + i * step, end: size + 16 + 3 * step + high, left: tight ? 10 : 14 }
  }
  const tones = { Fuel: 'goods', Ore: 'goods', 'Ore, bought': 'goods', Fee: 'goods', 'Bought from others': 'goods', 'Ship hours': 'trade' }
  const bar = (pieces, y, X, p, look = {}) => {
    let at = 0
    return pieces.map(([name, value]) => {
      const x = X(at), wide = X(at + value) - x
      at += value
      const tone = tones[name], ink = look.fill ? 'ground' : tone === 'trade' ? 'ground' : 'on-goods'
      return [
        G.box(x + 1, y, Math.max(1, wide - 2), p.high, { r: 3, fill: look.fill ?? tone }),
        G.text(x + wide / 2, y + p.high / 2, [`${name} ${amount(value)}`, name, amount(value)], { size: p.size, weight: 700, at: 'middle', mid: true, tone: ink, room: wide - 10 }),
      ]
    })
  }

  const zones = [
    { state: 'short', word: 'Leave it', near: f => [`Below ${amount(f.gets)}: nobody flies`, 'Nobody flies'] },
    { state: 'holds', word: 'For idle ships only', near: f => [`Up to ${amount(f.full)}: idle ships`, 'Idle ships'] },
    { state: 'funded', word: 'Worth a ship', near: f => [`Above ${amount(f.full)}: any ship`, 'Any ship'] },
  ]
  const tell = s => {
    const f = facts(s), { good, brings, gets, full, zone } = f
    const from = good.bid ? `Vega bids ${cr(f.offer)} for a plate.` : `Others paid ${cr(f.offer)}. A fifth comes off, to be careful.`
    return `${from} ${[
      `That does not even cover the ${cr(gets)} it takes to have one here.`,
      `That covers the ${cr(gets)} it takes, but not the ship hours. A ship that has work earns more there.`,
      `That covers everything, ship hours too, and is ${cr(brings - full)} better than what the ship usually does.`,
    ][zone]} The books still say ${cr(f.books)}.`
  }

  const set = good => ({ good, offer: goods[good].bid ?? goods[good].paid })
  G.figure('worth', {
    claim: 'Your books say what a plate cost. Is it worth a ship?',
    rule: ['403', '404'],
    state: set(2),
    draw(s, v) {
      const p = plan(v), f = facts(s), { good } = f, X = value => p.left + value / good.most * (v.w - p.left - (p.tight ? 16 : 22))
      const heads = [
        [['In the books: what it cost', 'What it cost'], f.books],
        [['gets: what it takes to have one more here', 'gets: to have one more here'], f.gets],
        [['full: the same, and the ship hours', 'full: with ship hours'], f.full],
        [good.bid ? ['brings: what a buyer pays here', 'brings: a buyer pays'] : ['brings: what others paid, less a fifth', 'brings: paid, less a fifth'], f.brings],
      ]
      const base = p.row(3), end = X(f.brings), cut = X(f.offer), foot = base + p.high + 12, marks = [0, f.gets, f.full, good.most]
      const spot = zones.map((_, i) => [X(marks[i]), X(marks[i + 1])])
      return {
        h: foot + (p.tight ? 48 : 56),
        body: [
          [f.gets, f.full].map((value, i) => G.range(4 - i - 1, i + 1).map(row => G.rule(X(value), row === i + 1 ? p.row(row) : p.row(row) - 6, X(value), row === 3 ? foot + 8 : p.row(row) + p.high + (p.tight ? 5 : 10), { tone: 'ink', size: 2, dash: '4 4' }))),
          heads.map(([words, value], i) => [
            G.text(p.left, p.row(i) - 10, words, { size: p.size, weight: 700, room: v.w - 90 }),
            G.text(v.w - 2, p.row(i) - 10, cr(G.snap(value, 1)), { size: p.size + 2, weight: 800, at: 'end' }),
          ]),
          bar(good.books, p.row(0), X, p, { fill: 'soft' }), bar(good.gets, p.row(1), X, p), bar(good.full, p.row(2), X, p),
          G.box(p.left, base, Math.max(1, end - p.left), p.high, { r: 3, fill: f.zone ? 'build' : 'short' }),
          !good.bid && G.box(end + 1, base + 1, Math.max(1, cut - end - 2), p.high - 2, { fill: 'none', line: 'soft', dash: '4 4' }),
          spot.map(([from, to], i) => [
            G.box(from + 1, foot, to - from - 2, 8, { fill: i === f.zone ? 'ink' : 'rule' }),
            i === f.zone && G.text(G.clamp((from + to) / 2, 60, v.w - 60), foot + 30, zones[i].near(f), { size: p.size, weight: 700, at: 'middle', room: 2 * Math.min(G.clamp((from + to) / 2, 60, v.w - 60), v.w - G.clamp((from + to) / 2, 60, v.w - 60)) }),
          ]),
          G.knob(cut, base + p.high / 2, { r: p.tight ? 15 : 18, grab: 'offer', label: good.bid ? 'What Vega bids for one plate' : 'What others paid for one', said: cr(f.offer), now: f.offer / 100, low: 0, high: good.most / 100 }),
        ],
      }
    },
    grab: { offer: (s, p, _, v) => ({ offer: G.clamp(G.snap((p.x - plan(v).left) / (v.w - plan(v).left - (v.narrow ? 16 : 22)) * facts(s).good.most, 10), 0, facts(s).good.most) }) },
    nudge: { offer: (s, { by }) => ({ offer: G.clamp(s.offer + by * 10, 0, facts(s).good.most) }) },
    pick: { good: (_, good) => ({ set: set(good), ms: 0 }) },
    say: tell,
    sign: s => {
      const f = facts(s), { state, word } = zones[f.zone], left = f.brings - [f.gets, f.gets, f.full][f.zone]
      return { state, word, figure: cr(left, { sign: true }), note: ['What one unit would lose.', 'More than it takes, less than usual.', `For each ${f.good.one}, above what the ship usually makes.`][f.zone] }
    },
    controls: [{ kind: 'choice', key: 'good', label: 'What and where', quiet: true, options: goods.map(({ brief }, i) => [i, brief]) }],
    table: () => ({
      head: ['One unit', 'In the books', 'gets', 'brings', 'full', 'How full is reached'],
      rows: goods.map((good, i) => {
        const f = facts(set(i))
        return [good.name, cr(f.books), cr(f.gets), cr(f.brings), cr(f.full), good.how]
      }),
    }),
  })
}
