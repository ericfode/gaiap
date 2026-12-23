{
  const { G } = globalThis
  const { h, cr, amount, count, word, capital } = G

  const open = { units: 8, price: 1000 }
  const most = { units: 13, price: 1700 }
  const orders = ['Amount first', 'Price first']

  const facts = s => {
    const units = Math.round(s.units), price = G.snap(s.price, 100)
    const more = units - open.units, dearer = price - open.price
    const before = open.units * open.price, after = units * price
    const strips = { amount: more * open.price, price: open.units * dearer }, corner = more * dearer
    return {
      units, price, more, dearer, before, after, corner, strips, change: after - before,
      parts: [{ amount: strips.amount, price: strips.price + corner }, { amount: strips.amount + corner, price: strips.price }],
    }
  }
  const winner = ({ amount: a, price: p }) => a === p ? 'Half each' : a > p ? 'The amount' : 'The price'

  const plan = v => {
    const tight = v.narrow
    const loose = tight ? 10 : 14, top = tight ? 46 : 38
    const ux = Math.min(56, (v.w - loose - 20) / most.units), py = tight ? 15 : 16
    const floor = top + most.price / 100 * py + loose
    const bars = { x: tight ? 0 : 126, y: floor + 52, head: tight ? 22 : 0, thick: tight ? 32 : 36 }
    return {
      w: v.w, loose, floor, tight, bars, ux, py, size: tight ? 15 : 17, title: tight ? 25 : 12, knob: tight ? 15 : 18,
      px: (v.w - bars.x) / (most.units * most.price - open.units * open.price),
      X: units => units * ux, Y: price => floor - price / 100 * py,
    }
  }

  const inks = { zone: 'ink', goods: 'on-goods', trade: 'ground' }
  const piece = (x, y, w, high, tone) => G.box(x, y, w, high, { fill: tone })
  const outlined = (x, y, w, high, tone) => w > 0 && high > 0 && G.box(x + 1.5, y + 1.5, Math.max(0.1, w - 3), Math.max(0.1, high - 3), { fill: tone, line: 'ink', size: 3 })
  const inside = (x, y, w, high, tone, wordings, size, clear = 0) => {
    const text = wordings.find(wording => {
      const lines = wording.split('\n')
      const aside = w - Math.max(...lines.map(line => G.width(line, size, 700))), above = high - lines.length * size * 1.25
      return aside >= 12 && above > 0 && (aside >= clear * 2 || above >= clear * 2)
    })
    return text && G.text(x + w / 2, y + high / 2, text, { size, weight: 700, at: 'middle', mid: true, tone: inks[tone] })
  }
  const named = (title, value) => [`${title}, ${cr(value)}`, `${title}\n${cr(value)}`, cr(value), amount(value)]

  const handle = (x, y, r, o) => h`<g style="display:block"${G.hooks(o)}>${[
    G.dot(x, y, Math.max(24, r + 6), { fill: 'transparent' }),
    G.dot(x, y, r, { fill: 'ground', line: 'ink', size: 4 }),
    [0, 90, 180, 270].map(turn => h`<g transform="translate(${x} ${y}) rotate(${turn})">${G.shape(`M0 0H${r * 0.5}M${r * 0.32} ${-r * 0.2}L${r * 0.52} 0 ${r * 0.32} ${r * 0.2}`, { line: 'ink', size: 2 })}</g>`),
  ]}</g>`

  const answer = (f, i, { w, bars, tight, size, px }, asked) => {
    const { x, head, thick } = bars, { amount: a, price: p } = f.parts[i], owner = i ? 'goods' : 'trade'
    const y = bars.y + i * (head + thick + 8), bar = y + head
    const left = x + f.strips.amount * px, right = left + f.corner * px, end = x + f.change * px
    const label = (at, spot, title, value, room, tone) => G.text(spot, bar + thick / 2, [`${title} ${amount(value)}`, amount(value)], { size, weight: 700, at, mid: true, room: room - 18, tone })
    return G.group([
      G.box(0, y - 4, w, head + thick + 8, { fill: 'transparent' }),
      G.text(0, y + (tight ? head / 2 : thick / 2), orders[i], { size: size - 1, weight: asked ? 800 : 500, mid: true }),
      piece(x, bar, left - x, thick, 'goods'),
      piece(right, bar, end - right, thick, 'trade'),
      outlined(left, bar, right - left, thick, owner),
      a > 0 && label('start', x + 10, 'Amount', a, left - x, 'on-goods'),
      p > 0 && label('end', end - 10, 'Price', p, end - right, 'ground'),
    ], { tap: `order:${i}`, label: `${orders[i]}: amount ${cr(a)}, price ${cr(p)}` })
  }

  G.figure('bridge', {
    claim: 'Was it the price or the amount?',
    rule: ['402'],
    layout: 'split',
    state: { units: 12, price: 1500, order: 0 },
    draw(s, v) {
      const p = plan(v), f = facts(v.now)
      const { X, Y, loose, floor, size, title, bars, px, knob } = p
      const side = X(open.units), old = Y(open.price), wide = X(s.units) - side, high = old - Y(s.price), roof = Y(s.price) - loose
      const lift = Math.sin(Math.PI * G.clamp(s.order, 0, 1)) * loose * 1.6, seam = 3
      const corner = [side + loose * s.order + lift + seam * (1 - s.order), roof + loose * s.order - lift, wide - seam * (1 - s.order), high - seam * s.order, s.order < 0.5 ? 'trade' : 'goods']
      const before = [0, old, side, floor - old, 'zone'], dearer = [0, roof, side, high, 'trade'], more = [side + loose, old, wide, floor - old, 'goods']
      const start = `Before: ${count(open.units, 'unit')}`, quote = `quoted at ${cr(open.price)}`
      return {
        h: bars.y + 2 * (bars.head + bars.thick) + 12,
        body: [
          G.text(0, roof - title, `Now: ${count(f.units, 'unit')} quoted at ${cr(f.price)}, ${cr(f.after)}`, { size, weight: 700 }),
          G.group([
            [before, dearer, more].map(spot => piece(...spot)),
            outlined(...corner),
            inside(...before, [`${start} ${quote}, ${cr(f.before)}`, `${start}\n${quote}\n${cr(f.before)}`], size),
            f.dearer > 0 && inside(...dearer, named('Higher price', f.strips.price), size),
            f.more > 0 && inside(...more, named('More units', f.strips.amount), size),
            f.corner > 0 && inside(...corner, named('The corner', f.corner), size, knob + 2),
          ]),
          handle(corner[0] + corner[2], corner[1], knob, {
            grab: 'corner', label: 'Value now. Left and right change the units, up and down the price',
            now: f.after / 100, low: f.before / 100, high: most.units * most.price / 100,
          }),
          G.group(f.change > 0 && G.span(bars.x, bars.x + f.change * px, bars.y - 12, { label: `${cr(f.change)} more, either way`, at: 'start', size })),
          orders.map((_, i) => answer(f, i, p, v.now.order === i)),
        ],
      }
    },
    grab: {
      corner: (s, p, _, v) => {
        const { ux, py } = plan(v)
        return {
          units: G.clamp(p.began.units + p.dx / ux, open.units, most.units),
          price: G.clamp(p.began.price - p.dy / py * 100, open.price, most.price),
        }
      },
    },
    drop: { corner: s => ({ set: { units: Math.round(s.units), price: G.snap(s.price, 100) }, ms: 140 }) },
    nudge: { corner: (s, { dx, dy }) => ({ units: G.clamp(s.units + dx, open.units, most.units), price: G.clamp(s.price + dy * 100, open.price, most.price) }) },
    tap: { order: (s, i) => ({ set: { order: Number(i) }, ms: 800 }) },
    pick: { order: (s, i) => ({ set: { order: i }, ms: 800 }) },
    say(s) {
      const f = facts(s), [byAmount, byPrice] = f.parts, many = f.more > 1
      if (!f.change) return 'Nothing has moved. Drag the corner out to add units, to raise the price, or both.'
      if (!f.dearer) return `${capital(word(f.more))} more ${many ? 'units add' : 'unit adds'} ${cr(f.change)}. The price stood still, so there is no corner and the order makes no difference.`
      if (!f.more) return `The price rose on the same ${word(open.units)} units and added ${cr(f.change)}. No units came in, so there is no corner and the order makes no difference.`
      return s.order
        ? `The higher price on the old ${word(open.units)} units adds ${cr(byPrice.price)}. ${capital(word(f.more))} more at the new price ${many ? 'add' : 'adds'} ${cr(byPrice.amount)}. Counted last, the amount gets the corner. The rule is the other way round, so that two reports can be compared.`
        : `${capital(word(f.more))} more ${many ? 'units at the old price add' : 'unit at the old price adds'} ${cr(byAmount.amount)}. The higher price on all ${word(f.units)} adds ${cr(byAmount.price)}. Counted last, the price gets the corner. That is the rule.`
    },
    sign(s) {
      const { parts, corner, change } = facts(s)
      const { amount: a, price: p } = parts[s.order]
      if (!change) return { state: 'holds', word: 'No change', figure: cr(0) }
      return { state: 'holds', word: winner(parts[s.order]), figure: `${amount(Math.max(a, p))} to ${amount(Math.min(a, p))}`, note: corner ? s.order ? 'With the price first, against the rule.' : 'With the amount first, as the rule says.' : 'Whichever is counted first.' }
    },
    controls: [{ kind: 'choice', key: 'order', label: 'Count first', options: [[0, 'The amount'], [1, 'The price']] }],
    table(s) {
      const f = facts(s)
      const shares = f.parts.map(({ amount: a, price: p }) => `amount ${amount(a)}, price ${amount(p)}`)
      return {
        head: ['', 'Made of', 'Value', ...orders],
        rows: [
          ['Before', open.units, open.price, '', ''],
          ['More units', f.more, open.price, 'amount', 'amount'],
          ['Higher price', open.units, f.dearer, 'price', 'price'],
          ['The corner', f.more, f.dearer, 'price', 'amount'],
          ['Now', f.units, f.price, ...shares],
        ].map(([name, units, each, ...owners]) => [name, `${units} at ${cr(each)}`, cr(units * each), ...owners]),
      }
    },
  })
}
