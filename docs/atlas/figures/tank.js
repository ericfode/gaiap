{
  const { G } = globalThis
  const { gaiap, cr, count } = G

  const first = { units: 10, landed: 10000 }, second = { units: 5, landed: 8000 }, places = first.units + second.units
  const trail = [{ capital: { amount: 20000 } }, { buy: first }, { buy: second }, { service: { units: 4, collected: 5200 } }]
  const [ten, fifteen, eleven] = [2, 3, 4].map(n => gaiap.run(gaiap.books(), trail.slice(0, n)))
  const pair = gaiap.run(gaiap.books(), [{ capital: { amount: 5 } }, { buy: { units: 2, landed: 5 } }])
  const single = gaiap.post(pair, { service: { units: 1, collected: 0 } })
  const each = b => b.basis / b.units
  const taken = places - eleven.units, over = (second.landed / second.units - each(fifteen)) * second.units

  const paid = `${cr(first.landed)} paid, then ${cr(second.landed)} paid.`
  const steps = [
    { name: 'Ten at 10 cr', tank: ten, quote: 1600, note: 'What was paid for ten units.', say: `Ten units were bought for ${cr(each(ten))} each. Each carries what was paid for it, ten blocks of 1 cr, so the tank holds ${cr(ten.basis)}.` },
    { name: 'Five more at 16 cr', tank: fifteen, quote: 1600, note: paid, say: `Five more arrive at today’s price, 16 cr each with delivery. Their ${cr(second.landed)} of cost comes in with them.` },
    { name: 'They level out', tank: fifteen, quote: 1800, note: paid, say: `Mixed water cannot be told apart, so its cost spreads evenly to ${cr(each(fifteen))} each. This is the moving average, and all ${cr(fifteen.basis)} is still there.` },
    { name: 'Use four', tank: eleven, quote: 1800, note: `${cr(fifteen.basis)} paid, less ${cr(eleven.used)} used.`, say: `Four units are used, and each takes its ${cr(each(fifteen))} along. So ${cr(eleven.used)} leaves with them and ${cr(eleven.basis)} stays with the other eleven.` },
    { name: 'An odd coin', tank: single, quote: 1800, note: `${cr(pair.basis)} paid, less ${cr(single.used)} used.`, say: `Two units cost ${cr(pair.basis)} together, and 0.01 cr is the smallest coin. The first to leave takes ${cr(single.used)}, so the last keeps the ${cr(single.basis)} that remains.` },
  ]
  const asked = s => {
    const { tank } = steps[Math.round(s.at)], quote = cr(s.quote)
    return s.quote > each(tank) ? `Today’s price is ${quote}. The tank only knows what was paid, so its water stays at ${cr(tank.basis)}.`
      : s.quote < each(tank) ? `Even at ${quote} today, water kept for guests stays at what it cost while it is fit to use. Only stock kept for sale is marked down when prices fall.`
      : `Today’s price is ${quote}, which happens to be what this water cost on average. The tank still holds ${cr(tank.basis)}.`
  }

  const stacks = [
    [{ col: 0, cols: first.units, cost: first.landed }],
    [{ col: 0, cols: first.units, cost: first.landed }, { col: first.units, cols: second.units, cost: second.landed }],
    [{ col: 0, cols: places, cost: fifteen.basis }],
    [{ col: 0, cols: eleven.units, cost: eleven.basis }, { cols: taken, cost: eleven.used, used: true }],
  ]

  const phase = (t, from, to) => G.clamp((t - from) / (to - from), 0, 1)
  const place = v => {
    const tight = v.w < 620, brick = tight ? 14 : 15, left = 7
    const unit = Math.min(50, Math.floor((v.w - (tight ? 56 : 186)) / (places + taken) * 2) / 2)
    const rail = left + places * unit + (tight ? 27 : 36)
    return { wide: v.w, tight, unit, brick, left, rail, floor: (tight ? 46 : 26) + 22 * brick, tall: tight ? 26 : 40, out: rail + (tight ? 22 : 142) }
  }
  const close = (at, v) => {
    const unit = at.tight ? 88 : Math.min(200, v.w * 0.2)
    return { ...at, unit, brick: at.tight ? 52 : 66, out: at.out + (at.unit * taken - unit) }
  }
  const X = (at, col) => at.left + col * at.unit
  const Y = (at, row) => at.floor - row * at.brick

  const wall = (at, x, row, cols, rows, tone) => {
    const gap = at.tight ? 2 : 3, top = Y(at, row + rows), high = rows * at.brick, wide = cols * at.unit
    const columns = G.range(cols).map(i => `M${x + i * at.unit + gap / 2} ${top}h${at.unit - gap}v${high}h${gap - at.unit}z`).join('')
    const seams = G.range(Math.ceil(rows)).map(i => `M${x} ${Y(at, row + i)}h${wide}`).join('')
    return [G.box(x, top, wide, high, { fill: 'ground' }), G.shape(columns, { fill: tone }), G.shape(seams, { line: 'ground', size: 1.5, cap: 'butt' })]
  }
  const drops = (at, x, cols, tone) => G.range(cols).map(i => G.icon('water', x + (i + 0.5) * at.unit, at.floor + at.tall / 2 + 4, at.tight ? 13 : 24, { tone: tone === 'goods' ? 'ink' : tone }))
  const load = (at, x, cols, rows, tone = 'goods') => [wall(at, x, 0, cols, rows, tone), drops(at, x, cols, tone)]
  const carry = (at, x, t, cols, rows, body) => {
    const grey = phase(t, 0.92, 1), lift = Math.min(phase(t, 0, 0.15), phase(1 - t, 0.08, 0.2))
    return G.group([grey < 1 && body, grey > 0 && load(at, x, cols, rows * grey, 'soft')], { x: (at.out - x) * phase(t, 0.12, 0.84), y: -lift * at.tall * 1.2 })
  }

  const basin = (at, cols, beside) => {
    const a = X(at, 0) - 4, b = X(at, cols) + 4, y = at.floor + 6, low = at.floor + at.tall + 6
    return [
      G.box(at.out, y, beside * at.unit, at.tall, { r: 8 }),
      G.shape(`M${a} ${y}V${low - 8}q0 8 8 8H${b - 8}q8 0 8 -8V${y}`, { fill: 'zone', line: 'ink', size: at.tight ? 4 : 6 }),
    ]
  }
  const water = (s, at) => {
    const level = each(fifteen) / 100, x = X(at, first.units), slab = level - each(ten) / 100
    const pour = phase(s.at, 0, 1), mix = phase(s.at, 1, 2), use = phase(s.at, 2, 3)
    const slide = phase(mix, 0, 0.62), fall = phase(mix, 0.62, 1) ** 2
    if (use) return [
      load(at, X(at, 0), eleven.units, level), wall(at, X(at, eleven.units), 0, taken, level, 'zone'),
      carry(at, X(at, eleven.units), use, taken, level, load(at, X(at, eleven.units), taken, level)),
    ]
    return [
      load(at, X(at, 0), first.units, each(ten) / 100),
      pour > 0 && G.group([
        load(at, x, second.units, level),
        [1, 2].map(i => G.group(wall(at, x, level + (i - 1) * slab, second.units, slab, 'goods'), { x: -i * second.units * slide * at.unit, y: i * slab * fall * at.brick })),
      ], { x: 0, y: -(1 - pour) * 5 * at.brick, fade: phase(pour, 0, 0.5) }),
    ]
  }
  const penny = (at, x, row, tone = 'on-goods') => G.text(x + at.unit / 2, Y(at, row + 0.5), cr(1), { size: at.tight ? 16 : 20, weight: 700, at: 'middle', mid: true, tone })
  const share = (s, at, y) => {
    const sum = `${each(pair) / 100} cr`, whole = `An even share would be ${sum}`, look = { size: at.tight ? 14 : 16, weight: 600, tone: 'soft' }
    if (at.out - X(at, 2) > G.width(whole, look.size, look.weight) + 60) return G.text(X(at, 2) + 30, y - 9, whole, look)
    return G.text(X(at, 0) + 2, y - 9 - look.size * 1.25, `Even share\n${sum}`, { ...look, fade: phase(s.at, 3.96, 4) })
  }
  const coins = (s, at) => {
    const even = single.basis, odd = X(at, 0.5) + phase(s.at, 3.6, 3.72) * at.unit / 2, x = X(at, 1), y = Y(at, each(pair))
    const pile = x => [load(at, x, 1, even), G.range(even).map(row => penny(at, x, row))]
    return [
      s.at > 3.75 && wall(at, x, 0, 1, single.used, 'zone'),
      G.rule(X(at, 0), y, at.out + at.unit, y, { tone: 'soft', size: 2, dash: '5 5' }), share(s, at, y), pile(X(at, 0)),
      carry(at, x, phase(s.at, 3.75, 4), 1, single.used, [pile(x), wall(at, odd, even, 1, single.used - even, 'goods'), penny(at, odd, even)]),
    ]
  }

  const plate = (at, x, cols, row, rows, text, { size, weight = 600, tone, fill }) => {
    const room = (wide, all) => Math.min(all, wide + (all - wide) % 2), lines = text.split('\n').length
    const across = room(Math.ceil((G.width(text, size, weight) + 10) / at.unit), cols), high = room(Math.ceil(size * (lines * 1.25 - 0.25) / at.brick), rows)
    const gap = at.tight ? 2 : 3, middle = x + cols * at.unit / 2, centre = Y(at, row + rows / 2)
    return [
      G.box(middle - (across * at.unit - gap) / 2, centre - high * at.brick / 2 + 0.75, across * at.unit - gap, high * at.brick - 1.5, { fill }),
      G.text(middle, centre, text, { size, weight, at: 'middle', mid: true, tone }),
    ]
  }
  const below = (at, x, cols, text, tone) => {
    const size = at.tight ? 14 : 16, middle = Math.min(x + cols * at.unit / 2, at.wide - G.width(text, size, 600) / 2)
    return G.text(middle, at.floor + at.tall + (at.tight ? 27 : 32), text, { size, weight: 600, at: 'middle', tone })
  }
  const label = (at, { col, cols, cost, used }) => {
    const x = used ? at.out : X(at, col), rows = cost / cols / 100
    return [
      !used && G.text(x + 2, Y(at, rows) - 9, `${cr(cost / cols)} each`, { size: at.tight ? 14 : 16, weight: 700, halo: true }),
      plate(at, x, cols, 0, rows, cr(cost), { size: at.tight ? 19 : 28, weight: 800, tone: used ? 'ground' : 'on-goods', fill: used ? 'soft' : 'goods' }),
      below(at, x, cols, used ? `${cols} used` : count(cols, 'unit')),
    ]
  }
  const shares = at => [
    below(at, X(at, 0), 1, `${count(single.units, 'unit')}, ${cr(single.basis)}`), below(at, at.out, 1, `${pair.units - single.units} used, ${cr(single.used)}`),
    G.range(single.used).map(row => penny(at, at.out, row, 'ground')),
  ]
  const ghost = at => wall(at, X(at, first.units), each(fifteen) / 100, second.units, over / second.units / 100, 'zone')
  const moved = at => {
    const level = each(fifteen) / 100, high = over / second.units / 100, deep = over / first.units / 100
    const text = { size: at.tight ? 14 : 16 }, from = X(at, first.units)
    const gone = G.fit([`${cr(over)} taken from here`, `${cr(over)} taken`], second.units * at.unit - 10, text.size, 600) ?? `${cr(over)}\ntaken`
    return [
      plate(at, from, second.units, level, high, gone, { ...text, tone: 'soft', fill: 'zone' }),
      G.box(from + 1, Y(at, level + high), second.units * at.unit - 2, high * at.brick - 3, { fill: 'none', line: 'soft', dash: '5 5' }),
      plate(at, X(at, 0), first.units, level - deep, deep, `${cr(over)} added here`, { ...text, tone: 'on-goods', fill: 'goods' }),
      G.box(X(at, 0) + 2, Y(at, level) + 1, first.units * at.unit - 4, deep * at.brick - 2, { fill: 'none', line: 'ink' }),
    ]
  }

  const rail = at => G.rule(at.rail, Y(at, 22), at.rail, Y(at, 4), { size: 4, cap: 'round' })
  const quoted = (s, at) => G.rule(at.left + 2, Y(at, s.quote / 100), at.rail, Y(at, s.quote / 100), { tone: 'ink', size: 3, dash: '0.1 7.9', cap: 'round' })
  const market = (s, v, at) => {
    const y = Y(at, s.quote / 100), price = cr(G.snap(s.quote, 100))
    return [
      at.tight ? G.text(v.w - 2, 18, `Today’s price ${price}`, { weight: 700, at: 'end' })
        : [G.text(at.rail + 28, y - 4, 'Today’s price', { weight: 600 }), G.text(at.rail + 28, y + 18, price, { size: 20, weight: 800 })],
      G.knob(at.rail, y, { r: at.tight ? 15 : 18, way: 'v', grab: 'quote', label: 'Today’s price of one unit', now: v.now.quote / 100, low: 4, high: 22 }),
    ]
  }

  const price = x => ({ quote: G.clamp(G.snap(x, 100), 400, 2200), asked: true })
  const onward = at => at === 4 ? [{ set: { at: 3.6, asked: false }, ms: 900 }, { set: {}, ms: 600 }, { set: stand(4), ms: 1100 }]
    : [{ set: { at, asked: false, ...(at === 1 && { quote: steps[1].quote }) }, ms: 1500 }, { set: { quote: steps[at].quote }, ms: 500 }]
  const stand = at => ({ at, quote: steps[at].quote, asked: false })

  G.figure('tank', {
    claim: 'Water in the tank is worth what it cost',
    rule: ['300', '400', '103'],
    state: stand(2),
    draw(s, v) {
      const at = place(v), near = close(at, v), step = Math.round(s.at), main = 1 - phase(s.at, 3, 3.3)
      return {
        h: at.floor + at.tall + (at.tight ? 38 : 44),
        body: [
          G.group(main ? [
            rail(at), basin(at, places, taken),
            s.at > 1 && !v.now.asked && G.group(ghost(at), { fade: 1 - phase(s.at, 2, 2.1) }), water(s, at), quoted(s, at),
          ] : [basin(near, 2, 1), coins(s, near)], { fade: main || phase(s.at, 3.3, 3.6) }),
          G.group([
            step === 4 ? shares(near) : stacks[step].map(stack => label(at, stack)),
            step < 3 && below(at, at.out, taken, '0 used', 'soft'),
            step === 2 && !v.now.asked && moved(at),
          ], { fade: 1 - phase(Math.abs(s.at - step), 0, 0.02) }),
          main > 0 && G.group(market(s, v, at), { fade: main }),
        ],
      }
    },
    grab: { quote: (now, p, _, v) => price((place(v).floor - p.y) / place(v).brick * 100) },
    nudge: { quote: (now, { by }) => price(now.quote + by * 100) },
    pick: { at: (now, to) => to > now.at ? [{ set: stand(to - 1), ms: to - now.at > 1 ? 420 : 0 }, ...onward(to)] : stand(to) },
    enter: () => [{ set: stand(1), ms: 0 }, { set: { at: 1 }, ms: 700 }, ...onward(2)],
    say: s => s.asked ? asked(s) : steps[Math.round(s.at)].say,
    sign: s => ({ state: 'holds', word: 'The tank holds', figure: cr(steps[Math.round(s.at)].tank.basis), note: s.asked ? 'The same as before the price moved.' : steps[Math.round(s.at)].note }),
    controls: [{ kind: 'steps', key: 'at', label: 'Events', names: steps.map(step => step.name) }],
    table: () => ({
      head: ['', 'Units left', 'Paid', 'In the tank', 'Used'],
      rows: steps.map(({ name, tank }) => [name, String(tank.units), cr(tank.basis + tank.used), cr(tank.basis), cr(tank.used)]),
    }),
  })
}
