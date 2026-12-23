{
  const { G } = globalThis
  const { gaiap, cr, count, word } = G

  const market = { buyers: 4, stock: 8, price: 100, haul: 40 }
  const upkeep = { left: 400, repair: 300 }
  const pay = 800
  const venture = { rights: 1000, duties: 200 }
  const bank = { all: 5000, loan: 1000, people: 3, each: 1000 }
  const pool = { start: 600, premium: 100, cover: 400 }
  const fleet = { ships: 8, ready: 5 }
  const work = 4

  const opening = n => G.capital(word(n))
  const sold = gaiap.fills(market.buyers, [market.stock])[0]
  const late = profit => (profit - upkeep.left) / upkeep.repair
  const half = venture.rights - venture.duties
  const wanted = bank.people * bank.each
  const till = lent => bank.all - lent
  const kept = cover => pool.start + pool.premium * cover / pool.cover
  const missing = (free, claims) => gaiap.bridge(free, claims.map(mandatory => gaiap.step({ mandatory })))
  const unpaid = lent => missing(till(lent), G.range(bank.people).map(() => bank.each))
  const uncovered = cover => missing(kept(cover), G.range(cover / pool.cover).map(() => pool.cover))

  const trades = {
    merchant: {
      name: 'Merchant', grip: 'Bids on the board', low: market.buyers, high: market.stock, step: 1, each: 1,
      icon: i => i < market.buyers ? 'person' : 'flag', load: i => i < market.buyers && 'trade',
      ground: () => sold,
      claim: n => `${n} bids on the board`, more: () => `, ${cr(market.price)} each`,
      truth: () => `${sold} from other people`,
      gap: n => n > sold && `${n - sold} from the merchant`,
      sign: () => ({ state: 'holds', word: 'Can be sold', figure: cr(sold * market.price - market.haul), note: `${opening(sold)} at ${cr(market.price)}, less ${cr(market.haul)} of haulage.` }),
      say: n => n === sold ? `All ${word(sold)} bids come from other people. ${opening(market.stock)} units are for sale, so ${word(market.stock - sold)} of them have no buyer yet.`
        : n === market.stock ? `The board now shows a bid for all ${word(n)} units. ${opening(n - sold)} of the bids are the merchant's own, and ${word(market.stock - sold)} units still have no buyer.`
        : `Selling to its own bids brings the merchant nothing. ${opening(market.stock)} units are for sale, and only ${word(sold)} of them have a buyer.`,
    },
    station: {
      name: 'Station', grip: 'Profit today', low: upkeep.left, high: upkeep.left + 4 * upkeep.repair, step: upkeep.repair, first: upkeep.left, each: upkeep.repair,
      icon: i => i ? 'wrench' : 'station', load: i => !i && 'ink', tag: i => cr(i ? upkeep.repair : upkeep.left),
      ground: () => upkeep.left,
      claim: x => `${cr(x)} of profit`,
      truth: () => `${cr(upkeep.left)} after repairs`,
      gap: x => x > upkeep.left && [`${count(late(x), 'repair')} put off, and still due`, `${count(late(x), 'repair')} put off`],
      sign: x => ({ state: late(x) ? 'draws' : 'holds', word: 'Repairs due', figure: cr(x - upkeep.left), note: late(x) ? 'Put off, and listed in the report.' : 'All done and paid for.' }),
      say: x => late(x) ? `Each repair costs ${cr(upkeep.repair)}, and each one that is put off makes today look that much better. The machine still needs it.`
        : `Every repair is done and paid for. The ${cr(upkeep.left)} that is left is really left.`,
    },
    carrier: {
      name: 'Carrier', grip: 'Value of the cargo', low: 3000, high: 15000, step: 500, each: Infinity,
      icon: () => 'parcel', load: () => 'goods',
      ground: () => pay,
      claim: x => [`${cr(x)} of cargo aboard`, `${cr(x)} of cargo`],
      truth: () => `${cr(pay)} of pay`,
      gap: () => ['The cargo belongs to someone else', 'Belongs to someone else'],
      sign: x => ({ state: 'holds', word: 'Held for others', figure: cr(x), note: 'Kept apart from what the carrier owns.' }),
      say: () => `Kestrel gets ${cr(pay)} for delivering this lot, whatever it is worth. A more valuable lot only raises the cost of losing it.`,
    },
    venture: {
      name: 'Joint venture', grip: 'Listed in the report', low: half, high: half * 3, step: half, each: half,
      icon: () => 'works', load: i => !i && 'ink', tag: i => [`${['Half the refinery', 'Our stake', 'What we paid in'][i]}, ${cr(half)}`, cr(half)],
      ground: () => half,
      claim: x => `${cr(x)} in the report`,
      truth: () => `${cr(half)} owned`,
      gap: x => x > half && (x > half * 2 ? [`The same ${cr(half)} under two more names`, `The same ${cr(half)} twice more`] : [`The same ${cr(half)} under another name`, `The same ${cr(half)} again`]),
      sign: x => x > half ? { state: 'refused', word: 'Listed again', figure: cr(x - half), note: 'One share gets one line in the books.' }
        : { state: 'holds', word: 'Listed once', figure: cr(half), note: `${cr(venture.rights)} of rights less ${cr(venture.duties)} of duties.` },
      say: x => x === half ? `Half of the refinery, less half of its debts, is worth ${cr(half)}. It is listed once, and that is right.`
        : x === half * 2 ? `Half of the refinery is worth ${cr(half)} after debts. The stake in the venture is that same half, so the report counts it twice.`
        : `These are ${word(x / half)} names for one half of a refinery. Pick one for the books and use the others to check it.`,
    },
    lender: {
      name: 'Lender', grip: 'Lent out', low: bank.loan, high: bank.all, step: 100, each: bank.loan,
      icon: () => 'hand', load: () => 'fund', tag: () => cr(bank.loan),
      ground: till, need: () => wanted,
      claim: x => `${cr(x)} lent out`, more: () => ', earning interest',
      truth: x => `${cr(till(x))} in the till`,
      gap: () => [`${cr(wanted)} is wanted back today`, `${cr(wanted)} wanted today`, `${cr(wanted)} wanted`, `${cr(wanted)} due`],
      sign: x => unpaid(x) ? { state: 'short', word: 'Short today', figure: cr(unpaid(x)), note: `${cr(wanted)} wanted back, ${cr(till(x))} in the till.` }
        : { state: 'holds', word: 'Can pay today', figure: cr(wanted), note: 'Everyone who asks gets paid.' },
      say: x => !unpaid(x) ? `${opening(bank.people)} people want ${cr(bank.each)} each back today, and the till can pay them. Lend out more than ${cr(bank.all - wanted)} and the till runs short.`
        : !till(x) ? `Everything is lent out and earns interest. ${opening(bank.people)} people want their money back today, and nobody gets any.`
        : `${opening(bank.people)} people want ${cr(bank.each)} each back today. A loan cannot pay any of them until it is collected or sold.`,
    },
    insurer: {
      name: 'Insurer', grip: 'Coverage sold', low: pool.cover, high: pool.cover * 5, step: pool.cover, each: pool.cover, above: 20,
      icon: () => 'ship', tag: () => cr(pool.cover),
      ground: kept, need: x => x,
      claim: x => [`${cr(x)} of coverage sold`, `${cr(x)} of coverage`], more: x => x > pool.cover ? ', all hit by one raid' : ', hit by one raid',
      truth: x => `${cr(kept(x))} in the pool`,
      lack: x => uncovered(x) > 0 && `${cr(uncovered(x))} short`,
      sign: x => uncovered(x) ? { state: 'short', word: 'Short after a raid', figure: cr(uncovered(x)), note: `${cr(x)} claimed at once, ${cr(kept(x))} in the pool.` }
        : { state: 'holds', word: 'Can pay a raid', figure: cr(x), note: `${cr(kept(x))} is in the pool.` },
      say: x => x === pool.cover ? 'One ship is insured, and the pool can pay for it. Sell the same coverage to the rest of its convoy and look again.'
        : x === pool.cover * 2 ? 'One raid could take both ships, and the pool could just pay. Insure one more ship in the same convoy and look again.'
        : x === pool.cover * 3 ? `The pool can pay for any one of these ships twice over. They fly together, so one raid brings all ${word(x / pool.cover)} claims on the same day.`
        : `Each new policy brought ${cr(pool.premium)} into the pool and put ${cr(pool.cover)} more in the way of the same raid.`,
    },
    defense: {
      name: 'Defense force', grip: 'Damage said to be prevented', low: 20000, high: 200000, step: 10000, each: Infinity, estimate: true,
      icon: () => 'burst',
      ground: () => 0,
      claim: x => [`${cr(x)} of damage prevented`, `${cr(x)} prevented`],
      truth: () => `${cr(0)} earned`,
      sign: x => ({ state: 'refused', word: 'Not income', figure: cr(x), note: 'It is an estimate, and nobody paid it.' }),
      say: () => `Nobody can check the size of a raid that never came. Ships can be counted, and only ${word(fleet.ready)} of the ${word(fleet.ships)} passed inspection.`,
    },
    operator: {
      name: 'Agent operator', grip: 'Hours on duty', low: work, high: 12, step: 1, each: 1,
      icon: () => 'clock', load: i => i < work && 'ink',
      ground: () => work,
      claim: n => `${count(n, 'hour')} on duty`,
      truth: () => `${count(work, 'hour')} of work`,
      gap: n => n > work && [`${count(n - work, 'hour')} of waiting, and ${n - work === 1 ? 'it counts' : 'they count'}`, `${count(n - work, 'hour')} of waiting`],
      sign: n => ({ state: 'holds', word: 'Idle time', figure: count(n - work, 'hour'), note: n > work ? 'Waiting is part of what the job cost.' : 'Every hour had work in it.' }),
      say: n => n === work ? 'Every hour on duty was an hour of work. Nothing was spent on waiting.'
        : `The agents were on duty for ${word(n)} hours and had work for ${word(work)}. Every hour of waiting adds to the cost of that work.`,
    },
  }
  const ids = Object.keys(trades)
  const shown = { merchant: 6, station: 1000, carrier: 9000, venture: 1600, lender: 4000, insurer: 1200, defense: 150000, operator: 9 }
  const fair = { merchant: sold, station: upkeep.left, carrier: pay, venture: half, lender: bank.all / 2, insurer: pool.cover * 2, defense: 0, operator: work }

  const round = ({ low }, x, step) => low + G.snap(x - low, step)
  const told = (id, x) => G.clamp(round(trades[id], x, trades[id].step), trades[id].low, trades[id].high)
  const passing = (id, x) => round(trades[id], x, trades[id].each === Infinity ? 100 : trades[id].step)
  const after = id => ids[(ids.indexOf(id) + 1) % ids.length]
  const full = text => [text].flat()[0]

  const looks = {
    tile: { name: 18, text: 15, weight: 500, space: 13, high: 36, r: 4, gap: 5, line: 2, deep: 14, tag: 13, beside: 0 },
    wideTile: { name: 20, text: 17, weight: 500, space: 14, high: 44, r: 4.5, gap: 6, line: 2.25, deep: 17, tag: 13, beside: 0 },
    stage: { name: 22, text: 16, weight: 600, space: 20, high: 58, r: 5.5, gap: 5, line: 2.5, deep: 38, tag: 14, knob: 15, rod: 9 },
    wideStage: { name: 26, text: 19, weight: 600, space: 22, high: 96, r: 9, gap: 7, line: 3, deep: 44, tag: 18, knob: 18, rod: 16 },
  }
  const place = f => {
    const nameY = f.name * 0.78, claimY = nameY + f.text * 1.6, top = claimY + f.space
    const floor = top + f.high + f.r * 1.5 + 2, mid = floor + f.deep / 2, below = floor + f.deep + f.text * 1.35
    return { ...f, nameY, claimY, top, floor, mid, truthY: G.mix(below, mid + f.text * 0.35, f.beside), foot: below + f.text * 0.3 }
  }
  const yard = (f, { w }) => {
    const { deep } = looks.tile, wide = w >= 640, px = wide ? Math.min(60, (w - 260) / fleet.ships) : 38, high = px * 0.72
    const top = f.floor + f.deep + 16, floor = top + high + 8, foot = floor + deep + (wide ? 0 : 26)
    return { ...looks.tile, px, top, high, floor, foot, words: wide ? [fleet.ships * px + 14, top + high / 2 + 6] : [0, foot - 4] }
  }
  const lift = 16
  const tile = (v, i) => {
    const look = v.wide ? looks.wideTile : looks.tile, cols = v.w >= 640 ? 4 : 2, between = v.wide ? 40 : 22
    const w = (v.w - between * (cols - 1)) / cols, { foot } = place(look), rise = foot + (v.wide ? 50 : cols > 2 ? 34 : 18)
    return { ...look, x: i % cols * (w + between), y: lift + Math.floor(i / cols) * rise, w, px: w / v.now[ids[i]], all: lift + rise * (ids.length / cols - 1) + foot + 12 }
  }
  const stage = (v, id) => {
    const { high, estimate, above = 0 } = trades[id], base = v.narrow ? looks.stage : looks.wideStage
    const look = { ...base, space: base.space + above, beside: estimate ? 1 : 0 }, f = place(look), y = lift + 20 - above
    const px = (v.w - look.knob * 2 - look.rod - 6) / high
    return { ...look, x: 0, y, w: v.w, px, rest: { px, text: look.text, tag: look.tag }, all: y + (estimate ? yard(f, v) : f).foot + 16 }
  }

  const couple = ({ first, each }, x) => {
    const cars = []
    let from = 0
    while (from < x - 0.001) {
      const size = cars.length ? each : first ?? each, left = x - from
      cars.push({ from, wide: Math.min(size, left), whole: left >= size - 0.001 })
      from += size
    }
    return cars
  }
  const wheel = (x, y, r) => [G.dot(x, y, r, { fill: 'ink' }), G.dot(x, y, r * 0.38, { fill: 'ground' })]
  const wagon = (t, f, near) => ({ from, wide, whole }, i) => {
    const w = wide * f.px, gap = Math.min(f.gap, w * 0.12), x = from * f.px + gap / 2, room = w - gap, mid = x + room / 2
    const fill = t.load?.(i), tone = fill === 'goods' ? 'on-goods' : fill ? 'ground' : 'ink', r = f.high * 0.13
    const axle = Math.min(room * 0.24, f.high * 0.42), low = f.top + f.high + f.r * 0.5
    const size = Math.min(f.high * 0.48, room - f.line * 2 - 2)
    const tag = near > 0 && whole && t.tag && G.fit(t.tag(i), wide * f.rest.px - f.gap - 12, f.rest.tag, 800)
    return [
      room > f.r * 5 ? [wheel(x + axle, low, f.r), wheel(x + room - axle, low, f.r)] : room > f.r * 3 && wheel(mid, low, f.r),
      fill ? G.box(x, f.top, room, f.high, { r, fill })
        : G.box(x + f.line / 2, f.top + f.line / 2, Math.max(0, room - f.line), f.high - f.line, { r, fill: 'ground', line: 'ink', size: f.line, dash: t.estimate && '7 6' }),
      size > 7 && G.icon(t.icon(i), mid, f.top + f.high * (t.tag ? 0.5 - 0.12 * near : 0.5), size, { tone }),
      tag && G.text(mid, f.top + f.high * 0.84, tag, { size: f.tag, weight: 800, at: 'middle', tone, fade: near }),
    ]
  }
  const platform = (y, wide, f) => G.box(0, y, Math.max(f.line, wide), f.deep, { fill: 'ink' })

  const people = f => G.range(bank.people).map(i => G.icon('person', (i + 0.5) * bank.each * f.px, f.mid, f.deep * 0.58, { tone: 'ground' }))
  const raid = (f, { x }) => {
    const y = f.top - 19, middle = i => (i + 0.5) * pool.cover * f.px, hit = Math.max(1, Math.round(x / pool.cover)), size = Math.min(28, f.high * 0.4)
    return [
      G.rule(size / 2, y, middle(hit - 1) + 1.5, y, { tone: 'ink', size: 3 }),
      G.range(hit).map(i => G.arrow([[middle(i), y], [middle(i), f.top - 9]], { size: 3, head: 11 })),
      G.icon('burst', size / 2, y, size),
    ]
  }
  const readiness = (f, { v }) => {
    const here = yard(f, v), [left, line] = here.words, exist = `${fleet.ships} ships exist, `
    const ships = { each: 1, icon: () => 'ship', load: i => i < fleet.ready && 'ink' }
    return [
      couple(ships, fleet.ships).map(wagon(ships, here, 0)),
      platform(here.floor, fleet.ready * here.px, here),
      G.text(left, line, exist, { size: f.text, weight: f.weight, tone: 'soft' }),
      G.text(left + G.width(exist, f.text, f.weight), line, `${fleet.ready} are ready`, { size: f.text, weight: 800 }),
    ]
  }
  const marks = { lender: people, insurer: raid, defense: readiness }

  const detail = (id, { x, now, claim, f, v }) => {
    const t = trades[id], size = f.text, ground = t.ground(x) * f.px, end = Math.max(ground, (t.need?.(x) ?? 0) * f.px)
    const lack = t.lack?.(now), fits = lack && G.width(lack, size, 800) < end - ground - 20
    const beside = t.gap?.(now) || !fits && lack, room = v.w - 14 - end * f.rest.px / f.px
    return [
      t.more && G.text(G.width(claim, size, f.weight), f.claimY, t.more(now), { size, weight: f.weight, tone: 'soft' }),
      end > ground + 1 && G.box(ground + 2, f.floor, end - ground - 2, f.deep, { fill: 'short' }),
      marks[id]?.(f, { x, v }),
      fits && G.text((end + ground) / 2, f.mid, lack, { size, weight: 800, mid: true, at: 'middle', tone: 'ground' }),
      beside && G.text(end + 14, f.mid, G.fit(beside, room, f.rest.text - 1, 600), { size: size - 1, weight: 600, mid: true, tone: lack ? 'short' : 'ink' }),
    ]
  }
  const scene = (id, s, v, look, near) => {
    const t = trades[id], x = s[id], last = told(id, v.now[id]), now = near ? last : passing(id, x), f = place(look)
    const wording = [t.claim(last)].flat().findIndex(text => G.width(text, f.text, f.weight) <= f.w)
    const claim = [t.claim(now)].flat()[wording]
    return G.group([
      G.text(0, f.nameY, t.name, { size: f.name, weight: 800 }),
      G.text(0, f.claimY, claim, { size: f.text, weight: f.weight, tone: 'soft' }),
      couple(t, x).map(wagon(t, f, near)),
      platform(f.floor, t.ground(x) * f.px, f),
      G.text(14 * f.beside, f.truthY, t.truth(now), { size: f.text, weight: 800 }),
      near > 0 && G.group(detail(id, { x, now, claim, f, v }), { fade: near }),
    ], { x: f.x, y: f.y })
  }

  const door = (id, v, look) => {
    const f = place(look), t = trades[id], now = told(id, v.now[id])
    return G.group(G.box(f.x - 8, f.y, f.w + 16, f.foot + 4, { fill: 'transparent' }), { tap: `open:${id}`, label: `${t.name}: ${full(t.claim(now))}, ${t.truth(now)}` })
  }
  const handle = (id, x, look) => {
    const t = trades[id], f = place(look), end = f.x + x * f.px, y = f.y + f.top + f.high / 2, scale = t.high >= 100 ? 100 : 1
    return [
      G.knob(end + f.rod + f.knob, y, { r: f.knob, grab: `pull:${id}`, label: t.grip, now: told(id, x) / scale, low: t.low / scale, high: t.high / scale }),
      G.rule(end - f.gap / 2, y, end + f.rod, y, { tone: 'ink', size: 4 }),
    ]
  }

  const scrollBack = () => {
    const drawing = document.querySelector('[data-k="participants"]').closest('.fig-draw')
    const behavior = matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'
    if (drawing.getBoundingClientRect().top < 0) drawing.scrollIntoView({ behavior })
  }

  G.figure('participants', {
    claim: 'What each trade likes to show, and what it can count on',
    rule: ['701', '702', '703', '704', '705', '706', '707', '708'],
    state: { open: 'operator', zoom: 0, ...shown },
    enter: () => [{ set: fair, ms: 450 }, { set: fair, ms: 450 }, { set: shown, ms: 1600 }],
    draw(s, v) {
      const { open } = v.now, near = G.clamp(s.zoom * 3 - 2, 0, 1), far = G.clamp(1 - s.zoom * 6, 0, 1)
      const small = ids.map((id, i) => tile(v, i)), large = stage(v, open)
      const here = G.mix(small[ids.indexOf(open)], large, G.clamp(s.zoom * 1.2 - 0.2, 0, 1))
      const scenes = ids.map((id, i) => id === open ? G.group(scene(id, s, v, here, near)) : G.group(far && scene(id, s, v, small[i], 0), { fade: far }))
      const handles = ids.map((id, i) => near ? G.group(id === open && handle(id, s[id], here), { fade: near }) : G.group(door(id, v, small[i])))
      return { h: here.all, body: G.group([scenes, handles], { k: v.id }) }
    },
    tap: {
      open: (now, id) => {
        scrollBack()
        return { set: { open: id, zoom: 1 }, ms: 600 }
      },
    },
    press: {
      next: now => {
        scrollBack()
        return now.zoom
          ? [{ set: { open: after(now.open), zoom: 0.75 }, ms: 0 }, { set: { zoom: 1 }, ms: 350 }]
          : { set: { open: after(now.open), zoom: 1 }, ms: 600 }
      },
      all: () => ({ set: { zoom: 0 }, ms: 500 }),
    },
    grab: { pull: (now, { dx, began }, id, v) => ({ [id]: G.clamp(began[id] + dx / stage(v, id).px, trades[id].low, trades[id].high) }) },
    drop: { pull: (now, p, id) => ({ [id]: told(id, now[id]) }) },
    nudge: { pull: (now, { by }, id) => ({ [id]: told(id, now[id] + by * trades[id].step) }) },
    say: now => now.zoom ? trades[now.open].say(told(now.open, now[now.open])) : 'Each train is the number a trade likes to show, and the ground under it is what that trade can count on. Open one and pull its train longer.',
    sign: now => now.zoom ? trades[now.open].sign(told(now.open, now[now.open])) : null,
    controls: now => [
      { kind: 'press', name: 'next', label: now.zoom || after(now.open) !== 'merchant' ? `Next: ${trades[after(now.open)].name}` : 'Start with the merchant' },
      now.zoom > 0 && { kind: 'press', name: 'all', label: 'All eight' },
    ],
    table: now => ({
      head: ['', 'Likes to show', 'Can count on', 'The books say'],
      rows: ids.map(id => {
        const t = trades[id], x = told(id, now[id]), { word, figure } = t.sign(x)
        return [t.name, full(t.claim(x)), t.truth(x), `${word}, ${figure}`]
      }),
    }),
  })
}
