{
  const { G } = globalThis
  const { gaiap, h, cr, amount } = G
  const takings = 5200, needed = 4, old = 1000

  const offers = s => ({ delivered: G.range(s.onSale).map(() => Math.round(s.price)), complete: s.known })
  const result = s => gaiap.station({
    free: 10000, receipts: takings, required: s.counted ? needed : null, offers: offers(s), slots: s.guests == null ? 'unknown' : { exactCount: { quantity: s.guests } },
  })
  const reading = s => {
    const { restore, expand, incrementFunded } = result(s)
    const cost = s.price * needed
    if (restore.verdict === 'unknown') return s.counted
      ? { state: 'unknown', word: 'Unknown', note: 'The list of sellers is incomplete.', say: `Only ${G.word(s.onSale)} are on the list, and nobody has checked every seller. The rule is to say so and leave the answer open.` }
      : { state: 'unknown', word: 'Unknown', note: 'The tank has no reliable count.', say: 'Nobody knows how much water was used, so nobody can say what restoring it costs. A missing count is never read as zero.' }
    if (restore.verdict === 'physicallyShort') return { state: 'short', word: 'Physically short', figure: `${needed - s.onSale} unit`, note: 'More cash would not help.', say: `Every seller has been checked and only ${G.word(s.onSale)} units exist. Four are needed. The station is one short at any price.` }
    if (restore.verdict === 'drawsCapital') return { state: 'draws', word: 'Draws on capital', figure: cr(restore.margin), note: `${cr(-restore.margin)} must come from savings.`, say: `Four more units cost ${cr(cost)}. The takings were ${cr(takings)}. The station can restock, but only by spending ${cr(-restore.margin)} of its savings.` }
    if (incrementFunded) return { state: 'funded', word: 'Growth funded', figure: cr(expand.margin, { sign: true }), note: 'Four restocked, a fifth paid for.', say: `Four cost ${cr(cost)} and a fifth costs ${cr(s.price)}. The same takings pay for all five${expand.margin ? ` and leave ${cr(expand.margin)}` : ' exactly'}. Report growth only after the fifth guest is served.` }
    return { state: 'holds', word: 'Self-maintaining', figure: cr(restore.margin, { sign: restore.margin > 0 }), note: restore.margin ? 'Restocked, with a little left.' : 'Restocked, with nothing left.', say: restore.margin
      ? `Four more units cost ${cr(cost)}, so ${cr(restore.margin)} is left over. A fifth unit costs ${cr(s.price)}, which is more than that.`
      : `Four more units cost exactly what came in. The station can stand still, and that is all it can do.` }
  }

  const wheel = (x, y, r) => [G.dot(x, y, r, { fill: 'ink' }), G.dot(x, y, r * 0.38, { fill: 'ground' })]
  const wagon = (x, y, w, high, { style = 'full', label, r, icon }) => {
    const gap = Math.min(7, w * 0.08)
    const x0 = x + gap / 2, wide = w - gap
    const look = {
      full: { fill: 'goods' },
      extra: { fill: 'build' },
      ghost: { fill: 'ground', line: 'rule', dash: '6 6', size: 3 },
      missing: { fill: 'ground', line: 'short', dash: '6 6', size: 3 },
      blank: { fill: 'zone', line: 'ink', dash: '6 6', size: 3 },
    }[style]
    const dark = style === 'full' ? '#121518' : style === 'extra' ? 'ground' : style === 'missing' ? 'short' : 'soft'
    const text = G.width(label, r > 6 ? 19 : 14, 800) < wide - 6
    return [
      style !== 'ghost' && [wheel(x0 + Math.min(wide * 0.24, 34), y + high + r * 0.55, r), wheel(x0 + wide - Math.min(wide * 0.24, 34), y + high + r * 0.55, r)],
      G.box(x0, y, wide, high, { r: Math.min(10, wide / 4), ...look }),
      wide > 24 && G.icon(icon, x0 + wide / 2, y + high * (text ? 0.36 : 0.5), Math.min(high * 0.42, wide * 0.62, 34), { tone: dark }),
      text && G.text(x0 + wide / 2, y + high * 0.84, label, { size: r > 6 ? 19 : 14, weight: 800, at: 'middle', tone: dark }),
    ]
  }

  G.figure('train', {
    claim: 'The station earned 12 credits. Can it do the same again tomorrow?',
    rule: ['504', '505'],
    state: { price: 1400, onSale: 5, known: true, counted: true, guests: 5 },
    draw(s, v) {
      const top = v.narrow ? 58 : 64
      const high = v.narrow ? 62 : 104, r = v.narrow ? 5 : 9
      const most = 7400
      const px = v.w / most
      const X = centi => centi * px
      const rail = top + high + r * 1.6 + 5
      const count = Math.min(needed, v.now.onSale)
      const train = s.price * needed
      const { restore, incrementFunded } = result(v.now)
      const priced = v.now.counted && (v.now.known || v.now.onSale >= needed)
      const fits = train <= takings
      const over = Math.max(0, train - takings)
      const wagons = G.range(needed).map(i =>
        wagon(X(s.price * i), top, X(s.price), high, {
          r, icon: 'water', label: amount(v.now.price),
          style: !v.now.counted ? 'blank' : i < count ? 'full' : v.now.known ? 'missing' : 'blank',
        }))
      const seat = X(train)
      const fifth = v.now.counted && v.now.onSale > needed && seat + X(s.price) <= v.w + 1
        ? G.group(wagon(seat, top, X(s.price), high, { r, icon: 'water', label: amount(v.now.price), style: incrementFunded ? 'extra' : 'ghost' }), { k: 'fifth' }) : h`<g data-k="fifth"></g>`
      const slab = rail + 5
      const deep = v.narrow ? 44 : 56
      const label = !v.now.counted ? 'Four more units, count missing'
        : restore.verdict === 'physicallyShort' ? 'Four needed, three exist'
        : G.fit([`Tomorrow: four more at ${cr(v.now.price)} each is ${cr(v.now.price * needed)}`, `Four at ${cr(v.now.price)} each is ${cr(v.now.price * needed)}`], v.w, 15, 700)
      const end = X(takings)
      return {
        h: slab + deep + (v.narrow ? 50 : 54),
        body: [
          G.span(0, Math.max(seat, 60), top - 14, { label, at: 'start', size: v.narrow ? 15 : 19, weight: 700 }),
          G.track([[0, rail], [v.w + 80, rail]], { tone: 'trade', size: v.narrow ? 8 : 12, cap: 'butt' }),
          wagons, fifth,
          G.box(0, slab, X(4000) - 1.5, deep, { fill: 'soft' }),
          G.box(X(4000) + 1.5, slab, X(1200) - 1.5, deep, { fill: 'ink' }),
          G.rule(end, top - 6, end, slab + deep, { tone: 'ink', size: 4 }),
          G.text(X(2000), slab + deep / 2, ['Water used yesterday, 40 cr', 'Water used, 40 cr'], { size: v.narrow ? 15 : 18, weight: 700, at: 'middle', tone: 'ground', mid: true, room: X(4000) - 20 }),
          G.text(X(4600), slab + deep / 2, ['Earned 12 cr', '12 cr', '12'], { size: v.narrow ? 15 : 18, weight: 800, at: 'middle', tone: 'ground', mid: true, room: X(1200) - 16 }),
          G.span(0, end, slab + deep + 12, { side: 'below', label: `Yesterday: ${cr(takings)} came in${v.narrow ? '' : '. This part is closed and never moves.'}`, at: 'start', size: v.narrow ? 15 : 17, weight: 700 }),
          priced && restore.verdict !== 'physicallyShort' && over > 0 && [
            G.box(end + 3, slab, Math.max(0, X(over) - 3), deep, { fill: 'short' }),
            X(over) > 60 ? G.text(end + X(over) / 2, slab + deep / 2, cr(over), { size: 18, weight: 800, at: 'middle', mid: true, tone: 'ground' })
              : G.text(end + X(over) + 8, slab + deep / 2, v.narrow ? cr(over) : [`${cr(over)} from savings`, cr(over)], { size: v.narrow ? 15 : 17, weight: 800, tone: 'short', mid: true, room: v.w - end - X(over) - 8 }),
          ],
          priced && fits && restore.verdict !== 'physicallyShort' && incrementFunded === false && takings - train > 0 && X(takings - train) > 30
            && G.text((seat + end) / 2, top + high / 2, amount(takings - v.now.price * needed), { size: 17, weight: 800, at: 'middle', mid: true, tone: 'soft', halo: true }),
          v.now.counted && [
            G.rule(seat, top - 6, seat, top + high + 4, { tone: 'ink', size: 3 }),
            G.knob(seat, top + high / 2, { r: v.narrow ? 15 : 18, grab: 'end', label: 'Price of one unit tomorrow', said: cr(v.now.price), now: v.now.price / 100, low: 6, high: 18 }),
          ],
        ],
      }
    },
    grab: { end: (s, p, _, v) => ({ price: G.clamp(G.snap(p.x / v.w * 7400 / needed, 10), 600, 1800) }) },
    nudge: { end: (s, { by }) => ({ price: G.clamp(s.price + by * 10, 600, 1800) }) },
    say: s => reading(s).say,
    sign: reading,
    table: s => {
      const { restore } = result(s), left = { unknown: 'unknown', physicallyShort: 'cannot restock' }[restore.verdict] ?? cr(restore.margin)
      return { head: ['', 'Units', 'Each', 'In all'], rows: [
        ['Came in yesterday', '', '', cr(takings)],
        ['Water used yesterday', needed, cr(old), cr(needed * old)],
        ['Water to restock', s.counted ? needed : 'not counted', cr(s.price), s.counted ? cr(s.price * needed) : 'unknown'],
        ['Left after restocking', '', '', left],
        ['A fifth unit', 1, cr(s.price), cr(s.price)],
        ['On sale', s.known ? s.onSale : `${s.onSale} found so far`, '', ''],
      ] }
    },
    controls: s => [s.counted && { kind: 'range', key: 'price', label: 'Water tomorrow, delivered', min: 600, max: 1800, step: 10, show: x => cr(x) }],
    tries: [
      ['14 cr', { price: 1400 }], ['13 cr', { price: 1300 }], ['12 cr', { price: 1200 }], ['10.40 cr', { price: 1040 }], ['10 cr', { price: 1000 }],
      ['Three exist', { price: 800, onSale: 3 }], ['Three found so far', { price: 800, onSale: 3, known: false }], ['Tank not counted', { price: 1200, counted: false }],
    ].map(([name, set]) => ({ name, set: { onSale: 5, known: true, counted: true, ...set } })),
  })
}
