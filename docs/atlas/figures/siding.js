{
  const { G } = globalThis
  const { gaiap, cr, amount, count } = G

  const key = eventId => ({ source: 'till', epoch: 1, eventId })
  const mystery = (eventId, tick, event) => ({ key: key(eventId), effective: tick, observed: tick, admitted: tick, event })
  const today = 14
  const opening = gaiap.run(gaiap.books(), [{ capital: { amount: 20000 } }, { buy: { units: 10, landed: 10000 } }, { service: { units: 4, collected: 5200 } }])
  const items = { in: mystery('in', 3, { unidentifiedIn: { amount: 10000 } }), out: mystery('out', 9, { unidentifiedOut: { amount: 10000 } }) }
  const journal = gaiap.admitAll(Object.values(items))
  const held = k => Object.values(items[k].event)[0].amount
  const facts = {
    in: { name: `Came in on tick ${items.in.effective}`, wants: 'Dock office wants the receipt' },
    out: { name: `Went out on tick ${items.out.effective}`, wants: 'Treasurer wants the bill' },
  }
  const gross = G.sum(Object.keys(items), held)
  const age = k => `Open for ${count(today - items[k].effective, 'tick')}`
  const fares = { short: { tick: 3, amount: 9000 }, late: { tick: 12, amount: 10000 }, right: { tick: 3, amount: 10000 } }
  const slips = Object.keys(fares)

  const offer = (k, onto) => onto === 'out' ? { refused: 'A fare is money that came in' } : gaiap.admit(journal, {
    key: key(`fare-${k}`), effective: fares[k].tick, observed: today, admitted: today, event: { identifyRevenue: { original: items[onto].key, amount: fares[k].amount } },
  })
  const settled = offer('right', 'in').journal
  const books = s => gaiap.summary(gaiap.close(opening, s.done ? settled : journal, { economic: today, knowledge: today }))

  const plan = v => {
    const phone = v.w < 560, side = v.w >= 900
    const load = phone ? v.w * 0.275 : side ? Math.min(300, v.w * 0.263) : 190, deep = phone ? 36 : 44, r = phone ? 34 : 66
    const main = phone ? 44 : 50, yard = main + (phone ? 72 : 116), x = phone ? 12 : 16
    const bend = x + load + r * 0.42, end = v.w - 16, px = load / 10000
    const spot = { in: x, out: bend + deep * 1.21 + 4 }
    const profit = gaiap.earnings(opening) * px, dock = end - 16 - profit
    const ramp = [[bend, yard], [bend + yard - main, main]]
    const tray = side ? { x: v.w - load - 2, y: 126 } : { x, y: yard + (phone ? 146 : 124) }
    return {
      phone, side, load, deep, r, main, yard, px, ramp, end, spot, profit, dock, tray, buffer: spot.out + load + 16,
      way: G.path([[x, yard], ...ramp, [end, main]], { r }), middle: (spot.in + spot.out + load) / 2, high: side ? 296 : tray.y + 66,
      slip: i => side ? [tray.x, tray.y + 14 + i * 52] : [tray.x + G.sum(slips.slice(0, i), k => fares[k].amount * px + 18), tray.y + 14],
    }
  }

  const caught = 0.12
  const tilted = (spot, body) => G.h`<g transform="translate(${spot.x} ${spot.y}) rotate(${spot.angle})">${body}</g>`
  const stretch = (way, from, to) => `M${G.range(25).map(i => way.at((from + (to - from) * i / 24) / way.long)).map(p => `${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join('L')}`

  const known = (at, done) => {
    const from = G.clamp((done - caught) / (1 - caught), 0, 1) * (at.way.long - (at.end - at.dock) - 3 - at.load), to = from + at.load
    return G.group([
      G.shape(stretch(at.way, from - 3, to + 3), { line: 'ground', size: at.deep + 6, cap: 'butt' }),
      G.shape(stretch(at.way, from, to), { line: 'trade', size: at.deep, cap: 'butt' }),
      tilted(at.way.at((from + to) / 2 / at.way.long), G.text(0, 1, cr(held('in')), { size: at.phone ? 16 : 22, weight: 800, tone: 'ground', at: 'middle', mid: true })),
    ], { fade: G.clamp(done / caught, 0, 1) })
  }

  const unknown = (at, s, k, from, to) => {
    const half = at.deep / 2, nose = Math.min(half, to - from), [tail, neck, tip] = k === 'in' ? [from, to - nose, to] : [to, from + nose, from]
    return to - from > 4 && G.group([
      G.shape(`M${tail} ${at.yard - half}H${neck}L${tip} ${at.yard}L${neck} ${at.yard + half}H${tail}Z`, { fill: 'zone', line: 'ink', dash: '7 6', size: 3, cap: 'butt' }),
      !(k === 'in' && s.done > 0) && G.text((tail + neck) / 2, at.yard + 1, `? ${cr(held(k))}`, { size: at.phone ? 16 : 22, weight: 800, at: 'middle', mid: true, room: to - from - nose - 8, tone: s.onto === k && s.tried === 'short' ? 'short' : 'ink' }),
    ], { k: `item-${k}`, tap: `lay:${k}`, label: `${facts[k].name}, ${cr(held(k))} unexplained` })
  }

  const story = s => {
    const b = books(s), fare = fares[s.tried]
    if (s.net) return s.done ? 'One item is left, so the net hides nothing. It takes two mysteries to hide each other.'
      : `${cr(held('in'))} in less ${cr(held('out'))} out is ${amount(b.unexplained)}, so the siding looks empty. Both mysteries are still there, and now nobody looks for the papers.`
    if (s.tried && s.onto === 'out') return `A fare is money that came in, and this wagon went out. It needs a bill from tick ${items.out.effective}, and nobody has found one.`
    if (s.tried === 'short') return `This receipt is for ${cr(fare.amount)} and the wagon holds ${cr(held('in'))}. The last ${cr(held('in') - fare.amount)} would still be a mystery, so the wagon stays.`
    if (s.tried === 'late') return `This fare was paid on tick ${fare.tick}. It cannot explain money that was already here on tick ${items.in.effective}.`
    if (s.held) return 'Now choose the wagon that this receipt explains.'
    if (s.done) return `It was a guest’s fare, so the ${cr(held('in'))} joins the profit, which is now ${cr(b.earnings)}. The other ${cr(held('out'))} is as much a mystery as before.`
    return `${cr(held('in'))} came in, ${cr(held('out'))} went out, and nobody knows why. Cash is back where it was, yet ${cr(gross)} has no explanation.`
  }

  const verdict = s => {
    const b = books(s)
    if (s.tried) return { state: 'refused', word: 'Refused', note: `${offer(s.tried, s.onto).refused}.` }
    return { state: 'unknown', word: 'Unexplained', figure: cr(b.grossUnexplained), note: s.done ? 'One open item. Profit leaves it out.' : s.net ? 'Both items are still open.' : 'Two open items. Profit counts neither.' }
  }

  const tag = (at, s, k, fade) => {
    const x = at.spot[k], y = at.yard + at.deep / 2 + 25, wide = k === 'in' ? at.spot.out - x - 14 : (at.side ? at.tray.x - 30 : at.end + 14) - x
    const wrong = s.tried && s.onto === k && s.tried !== 'short'
    return G.group([
      G.text(x, y, facts[k].name, { size: at.phone ? 15 : 17, weight: 700, tone: wrong ? 'short' : 'ink' }),
      G.text(x, y + 20, `${age(k)}\n${facts[k].wants}`, { size: at.phone ? 14 : 15, wrap: wide, tone: 'soft' }),
    ], { fade })
  }

  const slip = (at, s, k, i, live) => {
    const { tick, amount: value } = fares[k], lifted = s.held === k
    const [left, top] = at.slip(i), x = left + (lifted ? s.dx : 0), y = top + (lifted ? s.dy : 0), wide = value * at.px
    const when = { size: at.phone ? 14 : 16, weight: 600, tone: s.tried === k && k === 'late' ? 'short' : 'ink', mid: true }
    return G.group([
      G.ticket(x, y, wide, 46, { size: 2.5 }),
      G.text(x + 14, y + (at.phone ? 15 : 24), cr(value), { size: at.phone ? 15 : 17, weight: 800, mid: true, tone: s.tried === k && k === 'short' ? 'short' : 'ink' }),
      at.phone ? G.text(x + 14, y + 33, `tick ${tick}`, when) : G.text(x + 88, y + 24, `tick ${tick}`, when),
    ], { k: `slip-${k}`, fade: live ? 1 : 0.3, ...live && { grab: `slip:${k}`, tap: `lift:${k}`, on: lifted, label: `${cr(value)}, tick ${tick}: a receipt` } })
  }

  const land = (at, k, lane) => {
    const [x, y] = at.slip(slips.indexOf(k))
    return { held: k, dx: at.spot[lane] - x, dy: at.yard - 23 - y }
  }
  const lack = (at, s) => {
    const value = fares[s.tried].amount, left = held(s.onto) - value, { dx, dy } = land(at, s.held, s.onto)
    return left > 0 && Math.hypot(s.dx - dx, s.dy - dy) < 1 && [
      G.box(at.spot[s.onto] + value * at.px, at.yard - 23, left * at.px, 46, { fill: 'short' }),
      G.text(at.spot[s.onto] + (value + left / 2) * at.px, at.yard + 1, amount(left), { size: 15, weight: 800, tone: 'ground', at: 'middle', mid: true, room: left * at.px - 4 }),
    ]
  }

  const home = [{ set: { dx: 0, dy: 0 }, ms: 420 }, { set: { held: '' }, ms: 0 }]
  const under = (at, now, k) => Object.keys(items).find(lane => {
    const { dx, dy } = land(at, k, lane)
    return Math.abs(now.dx - dx) < at.load * 0.6 && Math.abs(now.dy - dy) < 46
  })
  const drop = (k, lane) => offer(k, lane).refused ? { tried: k, onto: lane } : { tried: '', onto: '', done: 1 }
  const lay = (now, k, lane, v) => {
    if (!k || (lane === 'in' && now.done)) return home
    const there = land(plan(v), k, lane), result = drop(k, lane)
    return result.done ? [{ set: there, ms: 160 }, { set: {}, ms: 240 }, { set: { done: caught }, ms: 260 }, { set: { held: '', dx: 0, dy: 0 }, ms: 0 }, { set: result, ms: 1600 }]
      : [{ set: { ...there, ...result }, ms: 160 }, { set: {}, ms: 1100 }, ...home]
  }
  const lift = (now, k) => now.held === k ? home : { held: k, dx: -14, dy: 0, tried: '', onto: '' }

  G.figure('siding', {
    claim: 'Two unexplained amounts do not cancel each other',
    rule: ['203', '805'],
    state: { net: false, merge: 0, held: '', dx: 0, dy: 0, tried: '', onto: '', done: 0 },
    draw(s, v) {
      const at = plan(v), b = books(v.now)
      const free = G.clamp(s.done / caught, 0, 1), merge = s.merge * (1 - free), stay = G.clamp(1 - merge * 2.5, 0, 1), sum = (1 - free) * G.clamp(4 - merge * 5, 0, 1)
      const near = merge * (at.middle - at.spot.in), inner = at.spot.in + near, outer = at.spot.out + at.load - near
      return {
        h: at.high,
        body: [
          G.track([[at.ramp[1][0] + 40, at.main], [at.end, at.main]], { size: 11 }),
          G.track([[4, at.yard], [at.buffer, at.yard]], { tone: 'ink', style: 'hidden', size: 9 }),
          [4, at.buffer].map(x => G.rule(x, at.yard - 13, x, at.yard + 13, { tone: 'ink', size: 6, cap: 'round' })),
          s.done > 0 && G.track([[at.ramp[0][0] - 12, at.yard], ...at.ramp, [at.ramp[1][0] + 60, at.main]], { size: 11, r: at.r, fade: free }),
          G.box(at.dock - 3, at.main - at.deep / 2 - 3, at.profit + 6, at.deep + 6, { fill: 'ground' }),
          G.box(at.dock, at.main - at.deep / 2, at.profit, at.deep, { fill: 'trade' }),
          G.text(at.dock + at.profit / 2, at.main + 1, amount(gaiap.earnings(opening)), { size: 16, weight: 800, tone: 'ground', at: 'middle', mid: true, room: at.profit - 4 }),
          G.stop(at.end, at.main, { r: 12 }),
          G.text(v.w - 2, at.main - at.deep / 2 - 9, `Profit ${cr(books({ done: s.done > 0.97 }).earnings)}`, { size: at.phone ? 16 : 18, weight: 800, at: 'end' }),
          sum > 0 && G.group([
            G.span(inner, outer, at.yard - at.deep / 2 - 12),
            G.text(at.middle, at.yard - at.deep / 2 - 21, `${cr(gross)} nobody can explain`, { size: at.phone ? 15 : 17, weight: 700, at: 'middle', fade: stay }),
          ], { fade: sum }),
          merge > 0 && G.text(at.middle, at.yard - at.deep / 2 - 6, `Net ${cr(b.unexplained)}`, { size: at.phone ? 22 : 28, weight: 800, at: 'middle', fade: G.clamp(merge * 5 - 4, 0, 1) }),
          tag(at, s, 'in', (1 - free) * stay), tag(at, s, 'out', stay),
          s.done < caught && unknown(at, s, 'in', inner, Math.min(at.middle, inner + at.load)),
          unknown(at, s, 'out', Math.max(at.middle, outer - at.load), outer),
          G.text(at.tray.x, at.tray.y, ['Pick a fare receipt, then its wagon', 'Pick a receipt, then a wagon'], { weight: 700, room: v.w - at.tray.x, fade: s.net ? 0.3 : 1 }),
          slips.map((k, i) => !(k === 'right' && s.done >= caught) && slip(at, s, k, i, !s.net)),
          s.done > 0 && known(at, s.done),
          s.held && s.tried && lack(at, s),
        ],
      }
    },
    grab: { slip: (now, p, k) => ({ held: k, dx: p.dx, dy: p.dy, tried: '', onto: '' }) },
    drop: {
      slip(now, p, k, v) {
        if (now.held !== k || Math.hypot(now.dx, now.dy) < 6) return lift(p.began, k)
        const lane = under(plan(v), now, k)
        return lane ? lay(now, k, lane, v) : home
      },
    },
    tap: { lift, lay: (now, lane, v) => lay(now, now.held, lane, v) },
    pick: { net: (now, net) => ({ set: { net, merge: net ? 1 : 0, held: '', dx: 0, dy: 0, tried: '', onto: '' }, ms: 1000 }) },
    say: story,
    sign: verdict,
    controls: [{ kind: 'switch', key: 'net', label: 'Show only the net' }],
    table: s => {
      const b = books(s)
      return { head: ['', 'cr'], rows: [['Came in, unexplained', amount(b.pendingIn)], ['Went out, unexplained', amount(b.pendingOut)], ['Both together', amount(b.grossUnexplained)], ['Net', amount(b.unexplained)], ['Open items', String(b.openItems)], ['Profit', amount(b.earnings)], ['Cash', amount(b.cash)]] }
    },
  })
}
