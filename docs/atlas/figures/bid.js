{
  const { G } = globalThis
  const { gaiap, h, cr, amount, word } = G

  const spare = 10
  const bid = { depth: 10, price: 200 }
  const sell = lots => gaiap.answer({ bid: { ...bid, lots } })
  const alone = sell([spare]), both = sell([spare, spare])
  const promised = alone.gross * 2
  const split = s => sell([spare - Math.round(s.at), spare]).fills
  const sites = ['Aurora', 'Borealis']
  const reading = s => s.aurora && s.borealis ? null : s.aurora ? 0 : 1

  const plan = v => {
    const tight = v.w < 600
    const gap = tight ? 8 : 12
    const unit = (v.w - gap) / (spare * 2)
    const wheel = unit > 26 ? Math.min(7, unit * 0.13) : 0
    const high = G.clamp(unit, 34, 58), lift = tight ? 36 : 42, top = tight ? 72 : 60
    const deck = top + high + wheel * 1.55
    return { tight, unit, wheel, high, lift, top, deck, ground: deck + lift, long: spare * unit + gap, size: tight ? 15 : 17, x: k => k * unit + (k < spare ? 0 : gap) }
  }

  const wagon = (x, y, { unit, high, wheel }) => {
    const side = Math.min(5, unit * 0.12), wide = unit - side, axle = y + high + wheel * 0.55
    return [
      wheel > 0 && [0.27, 0.73].map(t => [G.dot(x + unit * t, axle, wheel, { fill: 'ink' }), G.dot(x + unit * t, axle, wheel * 0.38, { fill: 'ground' })]),
      G.box(x + side / 2, y, wide, high, { r: Math.min(9, wide / 4), fill: 'goods' }),
      G.icon('water', x + unit / 2, y + high / 2, Math.min(high * 0.46, wide * 0.8), { tone: 'on-goods' }),
    ]
  }

  G.figure('bid', {
    claim: 'One buyer cannot save two warehouses',
    rule: ['401'],
    state: { at: 5, aurora: 1, borealis: 1 },
    draw(s, v) {
      const p = plan(v)
      const { x, unit, size, ground, tight } = p
      const from = s.at * unit
      const cover = k => G.clamp((Math.min(x(k) + unit, from + p.long) - Math.max(x(k), from)) / unit, 0, 1)
      const result = `all ten sold, ${cr(alone.gross)}`
      const train = (name, i) => G.group([
        tight && G.text(x(i * spare), p.top - 40, `${name}’s report`, { size, weight: 700 }),
        G.span(x(i * spare), x(i * spare) + spare * unit, p.top - 14, { label: tight ? result : `${name}’s report: ${result}`, at: 'start', size }),
        G.range(spare, i * spare).map(k => wagon(x(k), p.top + p.lift * (1 - cover(k)), p)),
      ], { fade: [s.aurora, s.borealis][i] })
      const stranded = (sold, i) => {
        const n = spare - sold, room = n * unit
        return n > 0 && G.text(i ? v.w - room / 2 : room / 2, ground + 27, [`${word(n)} unsold`, word(n)], { size, weight: 700, at: 'middle', tone: 'short', room })
      }
      return {
        h: ground + 40,
        body: [
          sites.map(train),
          h`<g style="display:block;touch-action:pan-y"${G.hooks({ grab: 'buyer', label: 'Units the buyer takes from Borealis', now: Math.round(v.now.at), low: 0, high: spare })}>${[
            G.box(from, p.deck, p.long, p.lift, { fill: 'trade' }),
            G.knob(from + p.long / 2, p.deck + p.lift / 2, { r: tight ? 13 : 16 }),
          ]}</g>`,
          G.rule(0, ground, v.w, ground, { tone: 'ink', size: 3 }),
          G.text(from + p.long / 2, ground + 27, [`One buyer: ${word(bid.depth)} at ${cr(bid.price)} each, ${cr(both.gross)}`, `One buyer, ${cr(both.gross)}`], { size, weight: 700, at: 'middle', room: p.long }),
          reading(v.now) == null && split(v.now).map(stranded),
        ],
      }
    },
    grab: { buyer: (s, p, _, v) => ({ at: G.clamp(p.began.at + p.dx / plan(v).unit, 0, spare), aurora: 1, borealis: 1 }) },
    drop: { buyer: s => ({ set: { at: Math.round(s.at) }, ms: 160 }) },
    nudge: { buyer: (s, { by }) => ({ at: G.clamp(s.at + by, 0, spare), aurora: 1, borealis: 1 }) },
    say(s) {
      const [a, b] = split(s).map(n => n ? word(n) : 'none')
      return [
        'Aurora has ten units to spare and knows a buyer who wants ten. Read alone, this report is right.',
        'Borealis has ten units to spare and knows a buyer who wants ten. It is the same buyer, and nothing in this report says so.',
      ][reading(s)] ?? `The buyer takes ten in all: ${a} from Aurora and ${b} from Borealis. Slide the platform anywhere and ten units still stand on the ground.`
    },
    sign: s => reading(s) == null
      ? { state: 'short', word: 'Half sold', figure: `${amount(both.gross)} of ${cr(promised)}`, note: 'The same buyer, counted twice.' }
      : { state: 'holds', word: 'All ten sold', figure: cr(alone.gross), note: `${sites[reading(s)]}’s report, read alone.` },
    tries: [
      { name: 'Aurora', set: { at: 0, aurora: 1, borealis: 0 } },
      { name: 'Borealis', set: { at: 10, aurora: 0, borealis: 1 } },
      { name: 'Both', set: { at: 5, aurora: 1, borealis: 1 } },
    ],
    table(s) {
      const sold = split(s), told = G.sum(alone.fills)
      const line = (name, units, says, takes) => [name, String(units), ...[says, takes].map(n => `${n} sold, ${cr(n * bid.price)}`), String(units - takes)]
      return {
        head: ['', 'To spare', 'The report says', 'The buyer takes', 'Left over'],
        rows: [...sites.map((name, i) => line(name, spare, told, sold[i])), line('Together', spare * 2, told * 2, G.sum(sold))],
      }
    },
  })
}
